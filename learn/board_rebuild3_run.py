"""brdr-3's run (ledger `board` `phase_board_rebuild_page3`, `_draw`, `_models`, `_preview`, `_plan`, `_stop`, `_entry`,
`phase_board_read_brdr-3`, `_outcome`; the rules in `learn/board_rebuild3.py`): the fresh clean songs drawn, built,
separated and given brd-model's preset, a zero-render preview sealed as the gate, then brd-rebuild's steps unchanged
(`learn/board_rebuild2_run.py`'s, through page 3's adapter `Page3`).

    $MAIN -m learn.board_rebuild3_run draw --data-dir ~/ndsp-presets            # zero renders, once; then seal _draw
    $MAIN -u -m learn.board_rebuild3_run build --shard k/3 --data-dir ~/ndsp-presets   # 2 + 4 renders a song
    $MAIN -u -m learn.board_rebuild3_run separate --data-dir ~/ndsp-presets      # X-LANCE (MSST venv, MPS), never beside
    $MAIN -u -m learn.board_rebuild3_run model --data-dir ~/ndsp-presets         # answers, render, pick (the product's)
    $MAIN -m learn.board_rebuild3_run models --data-dir ~/ndsp-presets           # zero renders; then seal _models
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_rebuild3_run preview --data-dir ~/ndsp-presets   # both folds, CPU
    $MAIN -m learn.board_rebuild3_run preview-gate --data-dir ~/ndsp-presets     # zero renders; then seal _preview
    ... then the shared steps, as brdr-2's: folds, rebuild-di, carriers, plan (seal _plan), search --first 2, search
    k/3, answers (seal _entry), render k/3, score, hold, page (seal phase_board_read_brdr-3), read, outcome:
    $MAIN -m learn.board_rebuild3_run <step> ... --data-dir ~/ndsp-presets

Every file lives under <data>/board-clean3/ (the screen's layout); the page, its key, hold.json and read.json under
<board root>/reads/brdr-3/. No numpy or torch at import.
"""

from __future__ import annotations

import argparse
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
from learn import board_rebuild2_run as P2  # noqa: E402
from learn import board_rebuild3 as R3  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import board_search as S  # noqa: E402
from learn import carrier_placement as CP  # noqa: E402

save_once, read_json = R.save_once, R.read_json


# --- paths -----------------------------------------------------------------------------------------------------------------

# Every path takes the page (`pg`: page 3's `PAGE3` by default; brdr-4's `Page4` passes its own root and keys).

def _page(pg):
    return pg or PAGE3


def draw_path(data=None, pg=None):
    return _page(pg).screen_root(data) / "draw.json"


def model_dir(t, data=None, pg=None):
    return _page(pg).screen_root(data) / "screen" / t / "model"


def models_path(data=None, pg=None):
    return _page(pg).work_root(data) / "models.json"


def preview_dir(t, data=None, pg=None):
    return _page(pg).work_root(data) / "preview" / t


def preview_file(t, fold, data=None, pg=None):
    return preview_dir(t, data, pg) / f"rebuilt-f{fold}.npy"


def preview_record_path(data=None, pg=None):
    return _page(pg).work_root(data) / "preview-record.json"


def preview_path(data=None, pg=None):
    return _page(pg).work_root(data) / "preview.json"


def _pg(ctx):
    return getattr(ctx, "pg", None) or PAGE3


def k3_path(data=None):
    return R.d0_dir(data) / "k3.json"


# --- the draw (zero renders) ------------------------------------------------------------------------------------------------------

DRAW_TRIES = 2000


def draw3(units, board_songs, screen_songs, labels, sealed_units=(), tries=DRAW_TRIES):
    """(Pure apart from `random`.) Page 3's draw (`board_rebuild3.DRAW_RULE3`): every eligible clean unit not on a DI file
    of the board's 16 drawn songs or the screen's 20 (`board_screen.screen_pool` for the board's and the out-bands), one
    song a DI file; each song's true preset a stored label of its class from another DI file and player
    (`board.label_fits`), kept by the board's truth-label exclusions (`board_screen.truth_labels`), no label twice, the
    amps as even as the pool allows (each pick the least-used amp first), in `board_screen._order`'s seeded order
    (DRAW_SEED), retried while a song is left without a label. Two songs may share a lender section (the orchestrator's
    "all 12": the board's "no section twice" would cap the page at 10); shared sections are counted. -> draw.json's
    body. Refuses (SystemExit) when no draw is found in `tries` attempts."""
    import random

    from learn import board_screen as SC

    files = {s["cluster"] for s in screen_songs}
    pool, left = SC.screen_pool([u for u in units if u["cluster"] not in files and u["cls"] == "clean"], board_songs)
    trusted, n_out = SC.trusted_labels(labels)
    kept, tcounts = SC.truth_labels(trusted, board_songs, sealed_units)
    keep = {SC._lab_key(lb) for lb in kept}
    byfile = {}
    for u in pool:
        byfile.setdefault(u["cluster"], []).append(u)
    rng = random.Random(R3.DRAW_SEED)
    for attempt in range(1, tries + 1):
        order = SC._order(rng, [us[0] for us in byfile.values()])   # one unit a DI file (each holds one today)
        amps, used, songs = {a: 0 for a in B.AMPS}, set(), []
        for u in order:
            fit = [lb for lb in u["fit"] if SC._lab_key(lb) in keep and SC._lab_key(lb) not in used]
            if not fit:
                break
            rng.shuffle(fit)
            lb = min(fit, key=lambda x: amps[x["amp"]])
            used.add(SC._lab_key(lb))
            amps[lb["amp"]] += 1
            ld = u["lender"]
            songs.append({
                "tag": B.tag(u["unit"], R3.DRAW_SEED), "role": R3.READ3, "unit": u["unit"], "set": u["set"], "cls": "clean",
                "cluster": u["cluster"], "group": u["group"], "who": u["who"], "amp": lb["amp"],
                "label": {k: lb[k] for k in ("unit", "amp", "source", "key", "sha", "cluster", "who")},
                "lender": {k: ld.get(k) for k in ("example", "section", "session", "band")},
                "seen_by": {"models": list(u["models"]), "lender_session": ld["session"],
                            "label_source": f"{lb['source']} label {lb['key']}", "carrier_recipe": B.CARRIER_TRUE}})
        if len(songs) == len(order):
            break
    else:
        raise SystemExit(f"page 3's draw: no draw of {len(byfile)} songs in {tries} attempts (labels {len(keep)})")
    songs = sorted(songs, key=lambda s: s["tag"])
    shown = {((s.get("label") or {}).get("unit"), (s.get("label") or {}).get("amp") or s.get("amp")) for s in
             screen_songs}                       # confound 3 (the amendment): true presets also a screen song's
    count = {}
    for s in songs:
        count[s["lender"]["session"]] = count.get(s["lender"]["session"], 0) + 1
    secs = {}
    for s in songs:
        secs[s["lender"]["section"]] = secs.get(s["lender"]["section"], 0) + 1
    return {"schema": R3.SCHEMAS3["draw"], "page": R3.READ3, "seed": R3.DRAW_SEED, "attempts": attempt,
            "rule": R3.DRAW_RULE3, "need": R3.NEED,
            "pool": {"eligible": len(units), "page3_pool": len(pool), "di_files": len(byfile),
                     "units_per_file": sorted({len(v) for v in byfile.values()})},
            "left_out": left, "truth_label_exclusions": {"a label of Silent Waves or Drowning (by path)": n_out,
                                                         **tcounts},
            "songs": songs, "session_counts": sorted(count.values(), reverse=True),
            "screen_label_overlap": sum((s["label"]["unit"], s["label"]["amp"]) in shown for s in songs),
            "shared_sections": sum(1 for v in secs.values() if v > 1),
            "spread": {"amps": dict(sorted(((f"clean|{a}", n) for a, n in amps.items() if n))),
                       "lender_sessions": dict(sorted(count.items()))},
            "screen_overlap": {"di_files": sorted({s["cluster"] for s in songs} & files),
                               "units": sorted({s["unit"] for s in songs} & {s["unit"] for s in screen_songs})}}


def draw3_refusal(d, board_songs, screen_songs):
    """(Pure.) Why page 3's draw breaks its rule, or None (a fault): clean songs only, distinct DI files, units and true
    presets; no DI file or unit of a board or screen song; each true preset from another DI file and player, on the
    song's amp. Shared lender sections are counted in the draw, not refused."""
    songs = d["songs"]
    if not songs or any(s["cls"] != "clean" for s in songs):
        return "no songs, or a song not clean"
    for field, what in (("cluster", "DI file"), ("unit", "unit"), ("tag", "tag")):
        v = [s[field] for s in songs]
        if len(set(v)) != len(v):
            return f"a {what} twice"
    if len({(s["label"]["unit"], s["label"]["amp"]) for s in songs}) != len(songs):
        return "a true preset twice"
    other = board_songs + screen_songs
    if {s["cluster"] for s in songs} & {s["cluster"] for s in other} or {s["unit"] for s in songs} & {
            s["unit"] for s in other}:
        return "a DI file or unit of a board or screen song"
    for s in songs:
        lb = s["label"]
        if lb["cluster"] == s["cluster"] or lb["who"] == s["who"] or lb["amp"] != s["amp"]:
            return f"{s['tag']}: its true preset is from its own DI file or player, or on another amp"
    return None


def sealed_draws(data):
    """The board's and the screen's draws, each under its seal. -> (board songs, screen songs)."""
    from learn import board_screen as SC

    return SC.board_draw_songs(data), SC.screen_draw_doc(SC.root_of(data))[0]["songs"]


def do_draw(ctx):
    """draw.json under page 3's root (zero renders), written once. -> (doc, sha256)."""
    p = draw_path(ctx.data)
    if p.exists():
        raise SystemExit(f"{p} exists: the draw is written once")
    led = ctx.ledger()
    for k in (R3.KEY3, R3.KEY3_AMEND):
        if k not in (led or {}):
            raise SystemExit(f"{B.BOARD_REF} has no {k}: the declaration and its amendment first")
    board_songs, screen_songs = sealed_draws(ctx.data)
    pool, labels, lends, info = B.inventory()
    units, left, _ = B.draw_pool(pool, labels, lends)
    sealed_units = {u["unit"] for u in pool if u["sealed"]}
    d = draw3(units, board_songs, screen_songs, labels, sealed_units)
    why = draw3_refusal(d, board_songs, screen_songs)
    if why:
        raise SystemExit(f"page 3's draw breaks its rule: {why}")
    over = B.drawn_overlap(d["songs"], pool, {u["unit"]: u["sealed"] for u in pool})
    if any(over.values()):
        raise SystemExit(f"a page-3 unit is on a sealed list: {over}")
    d.update({"inventory": info, "board_left_out": left, "drawn_on_sealed_lists": over,
              "ledger": f"{B.LEDGER_ID} {R3.KEY3_DRAW}", "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")
    return d, B.file_sha(p)


def draw_doc(ctx):
    """draw.json under its seal (the page's draw key, page 3's phase_board_rebuild_page3_draw; field draw_sha256)."""
    p = draw_path(ctx.data, _pg(ctx))
    why = B.seal_refusal(ctx.ledger(), _pg(ctx).KEY_DRAW, B.file_sha(p) if p.exists() else None, "draw_sha256")
    if why:
        raise SystemExit(f"{_pg(ctx).READ}'s draw: {why}")
    return json.loads(p.read_text())


# --- build, separate, the model path (renders, a separation) -------------------------------------------------------------------

def do_build(ctx, shard=(0, 1)):
    """One shard of the songs (2 renders: the truth) and each truth control (4), under the draw's seal; place.json the
    song's resume marker. -> (renders, failed controls)."""
    from learn import board_build as BB

    draw = draw_doc(ctx)
    ctx.machine_check()
    units, lab, lends = BB.stored_inputs(draw)
    recipe = BB.Recipe()
    renders, failed = 0, []
    for s in BB.mine(draw["songs"], shard[0], shard[1]):
        ctx.disk_guard()
        t = s["tag"]
        if not BB.place_path(t, ctx.sroot).exists():
            renders += BB.build_song(s, units, lab, lends, recipe, ctx.sroot)["renders"]
        had = B.control_path(t, ctx.sroot).exists()
        ctl = B.truth_control(t, B.song_parts(t, ctx.sroot), ctx.sroot)
        renders += 0 if had else 4
        if not ctl["passed"]:
            failed.append(t)
        ctx.log(f"{t}: built; truth control {'passes' if ctl['passed'] else 'FAILS: ' + ctl['why']}; renders so far "
                f"{renders}")
    return renders, failed


def _run(cmd, ctx):
    from learn import board_screen as SC

    SC._run(cmd, ctx.log)


def do_separate(ctx):
    """Each built song's window separated by X-LANCE as the product does (`product_path separate --start 0`), one at a
    time, never beside renders (`board_model.wait_renders`). -> songs separated."""
    from learn import board_build as BB
    from learn import board_model as BM
    from learn import board_screen as SC

    draw = draw_doc(ctx)
    done = 0
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        t = s["tag"]
        if BB.song_files_refusal(t, ctx.sroot):
            raise SystemExit(f"{t}: not built")
        md = model_dir(t, ctx.data, _pg(ctx))
        if (md / "window.json").exists():
            continue
        md.mkdir(parents=True, exist_ok=True)
        BM.wait_renders(ctx.log)
        _run([SC.MSST_PY, "-m", "learn.product_path", "separate", B.song_dir(t, ctx.sroot) / B.SONG_FILES["song"],
              "--out", md, "--start", "0"], ctx)
        done += 1
    return done


def do_model(ctx):
    """brd-model's preset for each separated song: the product's model path at 0.7.130 (`product_path answers` under
    the demucs venv, `render` under this interpreter, `pick` under the demucs venv), as the screen's transfer start.
    -> songs done."""
    from learn import board_screen as SC

    draw = draw_doc(ctx)
    ctx.code_check()                               # the amendment: the presets made at the commit models.json records
    done = 0
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        md = model_dir(s["tag"], ctx.data, _pg(ctx))
        if not (md / "window.json").exists():
            raise SystemExit(f"{s['tag']}: not separated")
        if (md / "preset.json").exists():
            continue
        ctx.disk_guard()
        if not (md / "answers.json").exists():
            _run([SC.TORCH_PY, "-m", "learn.product_path", "answers", md, "--cls", s["cls"]], ctx)
        if not (md / "renders.json").exists():
            _run([sys.executable, "-m", "learn.product_path", "render", md], ctx)
        _run([SC.TORCH_PY, "-m", "learn.product_path", "pick", md], ctx)
        done += 1
    return done


def do_models(ctx):
    """models.json (zero renders), once: each song's brd-model preset, window, answers and renders sha256, the code
    commit, and product_path.py and model_preset.py unchanged since d0f6f87b. -> (doc, sha256)."""
    out = models_path(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    draw = draw_doc(ctx)
    ctx.code_check()
    commit = ctx.commit()
    if ctx.guard:
        r = B.git("diff", "--quiet", R2.PRODUCT_COMMIT, commit, "--", *R2.GUARD_FILES)
        if r.returncode != 0:
            raise SystemExit(f"{R2.GUARD_FILES} differ from {R2.PRODUCT_COMMIT[:12]}: not brd-model's recipe")
    songs = {}
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        md = model_dir(s["tag"], ctx.data, _pg(ctx))
        files = {n: md / n for n in ("preset.json", "window.npz", "answers.json", "renders.json")}
        miss = [n for n, f in files.items() if not f.exists()]
        if miss:
            raise SystemExit(f"{s['tag']}: {miss} missing (`separate`, then `model`)")
        pre = json.loads(files["preset.json"].read_text())
        songs[s["tag"]] = {**{n.replace(".", "_") + "_sha256": B.file_sha(f) for n, f in files.items()},
                           "amp": pre["amp"], "select": pre["select"]}
    doc = {"schema": _pg(ctx).SCHEMAS["models"], "commit": commit, "product_files": list(R2.GUARD_FILES),
           "product_unchanged_since": R2.PRODUCT_COMMIT, "draw_sha256": B.file_sha(draw_path(ctx.data, _pg(ctx))),
           "songs": songs, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def models_doc(ctx):
    """models.json under its seal (the page's models key, page 3's phase_board_rebuild_page3_models; field sha256)."""
    p = models_path(ctx.data, _pg(ctx))
    why = B.seal_refusal(ctx.ledger(), _pg(ctx).KEY_MODELS, B.file_sha(p) if p.exists() else None)
    if why:
        raise SystemExit(f"{_pg(ctx).READ}'s model presets: {why}")
    return json.loads(p.read_text())


# --- the preview: the gate (zero renders) ------------------------------------------------------------------------------------------

def do_preview(ctx):
    """Both C′ folds rebuilt for every song (the demucs venv, CPU, 2 threads; the pinned nets and average), each
    written once, then preview-record.json. -> (record, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    out = preview_record_path(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    draw = draw_doc(ctx)
    md = models_doc(ctx)
    for f in (0, 2):
        R.net_checked(f, ctx.data)
    R.average_checked(ctx.data)
    songs = {}
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        t = s["tag"]
        ctx.disk_guard()
        stem, wsha = P2.stem_of(t, ctx)
        if wsha != md["songs"][t]["window_npz_sha256"]:
            raise SystemExit(f"{t}: the window is not the one models.json names")
        folds = {}
        for f in (0, 2):
            p = preview_file(t, f, ctx.data, _pg(ctx))
            if p.exists():
                raise SystemExit(f"{p} exists: written once")
            x = np.asarray(ctx.recipe(f, stem), np.float64)
            if len(x) != len(stem) or not np.isfinite(x).all():
                why = R2.no_rebuild_refusal(len(x) == len(stem), False, P2.stem_rms_db(stem))
                if not P2.no_rebuild_allowed(ctx) or why:
                    raise SystemExit(f"{t}: fold {f}'s rebuild is not finite or not the stem's length")
                folds[str(f)] = {"sha256": None, "why": R2.NO_REBUILD}    # brdd-1: the entry's fallback, no file
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            np.save(p, x)
            folds[str(f)] = {"sha256": B.file_sha(p)}
        songs[t] = {"stem_npz_sha256": wsha, "stem_sha256": SS.npy_sha(stem), "folds": folds}
        if any(v["sha256"] is None for v in folds.values()):
            songs[t]["no_rebuild"] = {"stem_rms_db": round(P2.stem_rms_db(stem), 2), "why": R2.NO_REBUILD}
            ctx.log(f"{t}: no rebuild on folds {[k for k, v in folds.items() if v['sha256'] is None]} (the stem at "
                    f"{P2.stem_rms_db(stem):.1f} dB rms): the entry's fallback")
        else:
            ctx.log(f"{t}: folds 0 and 2 rebuilt")
    doc = {"schema": _pg(ctx).SCHEMAS["preview_record"], "commit": ctx.commit(), "models_sha256": B.file_sha(
        models_path(ctx.data, _pg(ctx))), "nets": {str(k): v for k, v in RB.NETS.items()}, "average_sha256": RB.AVERAGE_SHA,
        "versions": getattr(ctx._recipe, "versions", None), "songs": songs, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def k3_doc(ctx):
    p = k3_path(ctx.data)
    if not p.exists() or B.file_sha(p) != R3.K3_SHA:
        raise SystemExit(f"D0's k3.json is missing or not the pinned one ({R3.K3_SHA[:12]})")
    return json.loads(p.read_text())


def do_preview_gate(ctx):
    """preview.json (zero renders), once: per song D0's leak rule extended (`board_rebuild3.leak_row`), the fold rule
    with amendment 1 on the preview's rebuilds, and the board's carrier rule on the chosen fold: the gate the run must
    reproduce. -> (doc, sha256)."""
    out = preview_path(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    draw = draw_doc(ctx)
    k3 = k3_doc(ctx)
    rec = read_json(preview_record_path(ctx.data, _pg(ctx)))
    if rec is None:
        raise SystemExit("no preview-record.json (`preview` first)")
    leak, songs = {}, {}
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        t = s["tag"]
        leak[t] = R3.leak_row(s, k3)
        stem, wsha = P2.stem_of(t, ctx)
        if wsha != rec["songs"][t]["stem_npz_sha256"]:
            raise SystemExit(f"{t}: the window is not the one the preview rebuilt")
        checks = {}
        for f in (0, 2):
            x = preview_rebuild(ctx, rec, t, f)
            if x is None:                                  # brdd-1's no-rebuild fallback
                chk = R2.no_rebuild_check()
            else:
                _, chk = ctx.carrier_checks(R.silence_plus(x), R.silence_plus(stem))
            checks[f] = {k: chk.get(k) for k in ("why", "activity", "placement_ms")}
        pref = RB.preferred_fold(leak[t]["folds_clean_di_and_session"])
        row = RB.fold_choice(leak[t]["folds_clean_di_and_session"], leak[t]["folds_clean_di"],
                             checks[0]["why"] if pref == 0 else None, checks[2]["why"] if pref == 0 else None)
        c = checks[row["fold"]]
        songs[t] = {**row, "check": c, "checks": {str(k): v for k, v in checks.items()},
                    "preview": list(R3.preview_tuple(c))}
    doc = {"schema": _pg(ctx).SCHEMAS["preview"], "k3_sha256": R3.K3_SHA,
           "preview_record_sha256": B.file_sha(preview_record_path(ctx.data, _pg(ctx))),
           "models_sha256": rec["models_sha256"],
           "leak": leak, "songs": songs, "counts": RB.fold_counts({"songs": songs}),
           "fallbacks": sorted(t for t, r in songs.items() if not r["preview"][3]),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def preview_rebuild(ctx, rec, t, fold):
    """A preview rebuild (numpy), refused unless it is the file preview-record.json names."""
    import numpy as np

    p = preview_file(t, fold, ctx.data, _pg(ctx))
    row = (((rec.get("songs") or {}).get(t) or {}).get("folds") or {}).get(str(fold), {})
    want = row.get("sha256")
    if want is None and row.get("why") == R2.NO_REBUILD and P2.no_rebuild_allowed(ctx) and not p.exists():
        return None                                        # brdd-1: no rebuild, the entry's fallback
    if not p.exists() or B.file_sha(p) != want:
        raise SystemExit(f"{t}: the preview's fold-{fold} rebuild is missing or not the one its record names")
    return np.load(p)


def preview_doc(ctx):
    """preview.json under its seal (the page's preview key, page 3's phase_board_rebuild_page3_preview; sha256)."""
    p = preview_path(ctx.data, _pg(ctx))
    why = B.seal_refusal(ctx.ledger(), _pg(ctx).KEY_PREVIEW, B.file_sha(p) if p.exists() else None)
    if why:
        raise SystemExit(f"{_pg(ctx).READ}'s preview: {why}")
    return json.loads(p.read_text())


# --- page 3's adapter for the shared steps ----------------------------------------------------------------------------------

class Page3(P2.Page2):
    """Page 3 (brdr-3) for `board_rebuild2_run`'s steps: its keys and root, the sealed preview as the gate, the sealed
    model presets as the start, the preview's leak rows and rebuilds in place of D0's, no spares, the letters balanced
    within class x session, the pooled clean row across the four pages, and no count stop."""
    READ, KEY, KEY_PLAN, KEY_STOP, KEY_ENTRY = R3.READ3, R3.KEY3, R3.KEY3_PLAN, R3.KEY3_STOP, R3.KEY3_ENTRY
    KEY_READ, KEY_READ_OUT, KEY_DRAW = R3.KEY3_READ, R3.KEY3_READ_OUT, R3.KEY3_DRAW
    KEY_MODELS, KEY_PREVIEW = R3.KEY3_MODELS, R3.KEY3_PREVIEW
    SCHEMAS, SPARES, HOLD_RULE, STOP_REASONS = R3.SCHEMAS3, 0, R3.HOLD_RULE3, R3.STOP_REASONS3
    BALANCE_LETTERS, SESSION_GROUPS, FLAGGED_OUT = True, True, True
    PLACEMENT = CP.ENVELOPE                        # as sealed (`board_rebuild2_run.placement_of`)
    ABOUT_REBUILD = R.ABOUT + "; page 3 (brdr-3): fresh clean songs, under their own root"
    ABOUT_MODEL = ("brd-model on page 3's fresh clean songs: the product's model path at 0.7.130 (product_path answers, "
                   "render, pick), sealed in models.json (phase_board_rebuild_page3_models)")
    screen_root, work_root = staticmethod(R3.root3), staticmethod(R3.work_root)

    def preview(self, ctx):
        return {t: tuple(r["preview"]) for t, r in preview_doc(ctx)["songs"].items()}

    def fallbacks(self, ctx):
        return tuple(preview_doc(ctx)["fallbacks"])

    def fold_counts(self, ctx):
        return preview_doc(ctx)["counts"]

    def carrier_stop(self, checks, preview):
        st = R2.carrier_stop2(checks, preview)
        return None if st is None else {**st, "reason": R3.STOP_REASONS3[0]}

    def entry_stop(self, fallbacks, pinned):
        return R3.entry_stop3(fallbacks, pinned)

    def stop_record(self, reason, numbers, step):
        return R3.stop_record3(reason, numbers, step)

    def declaration(self):
        return R3.declaration3()

    def prior_refusal(self, led):
        o2 = (led or {}).get(B.READ_KEY_PREFIX + "brdr-2_outcome") or {}
        ot = (led or {}).get(B.READ_KEY_PREFIX + "brdt-1_outcome") or {}
        if o2.get("code") != "BRDR-unknown" or not ot.get("code"):
            return "page 3 follows brdr-2's sealed BRDR-unknown and brdt-1's sealed outcome"
        return None

    def model_commit(self, ctx):
        return models_doc(ctx)["commit"]

    def start_presets(self, ctx, tags):
        md = models_doc(ctx)
        out = {}
        for t in tags:
            p = P2.preset_path(t, ctx.sroot)
            if B.file_sha(p) != md["songs"][t]["preset_json_sha256"]:
                raise SystemExit(f"{t}: model/preset.json is not the one models.json seals")
            out[t] = json.loads(p.read_text())
        return out

    def leak_rows(self, ctx):
        return preview_doc(ctx)["leak"]

    def d0_record(self, ctx):
        rec = read_json(preview_record_path(ctx.data, self))
        if rec is None or B.file_sha(preview_record_path(ctx.data, self)) != preview_doc(ctx)["preview_record_sha256"]:
            raise SystemExit("preview-record.json is missing or not the one the sealed preview names")
        return rec["songs"]

    def d0_file(self, ctx, record, t, fold):
        return preview_rebuild(ctx, {"songs": record}, t, fold)

    def fold_sources(self, ctx):
        return {"k3_sha256": R3.K3_SHA, "preview_sha256": B.file_sha(preview_path(ctx.data, self)),
                "preview_record_sha256": B.file_sha(preview_record_path(ctx.data, self))}

    def check_sources(self, ctx):
        k3_doc(ctx)
        self.d0_record(ctx)
        models_doc(ctx)

    def plan_inputs(self, ctx):
        return {"k3": R3.K3_SHA, "preview": B.file_sha(preview_path(ctx.data, self)),
                "preview_record": B.file_sha(preview_record_path(ctx.data, self)),
                "models": B.file_sha(models_path(ctx.data, self))}

    def pooled_cards(self, ctx):
        return pooled_clean_cards(ctx)

    def outcome(self, cards, n_first, **kw):
        return R3.brdr3_outcome(cards, n_first, **kw)

    def outcome_kw(self, ctx, key):
        """The amendment: the flagged songs (the key's, from the entry) out of the deciding row, and confound 3's
        count from the sealed draw."""
        return {"flagged": sorted(key.get("flagged") or []),
                "label_overlap": draw_doc(ctx).get("screen_label_overlap")}


PAGE3 = Page3()


def pooled_clean_cards(ctx):
    """brd-rebuild over brd-model on the clean songs of the three earlier pages (their sealed keys and stored answers):
    brdr-1's deciding cards (its flagged song out), brdr-2's and brdt-1's (one-letter cards leave in the pooled row)."""
    from learn import board_page as P
    from learn import ear_eat as EE

    out = []
    for rid in ("brdr-1", "brdr-2", "brdt-1"):
        kp, ap = B.key_path(rid, ctx.root), B.answers_path(rid, ctx.root)
        if not (kp.exists() and ap.exists()):
            raise SystemExit(f"{rid}: no key or answers for the pooled clean row")
        k = json.loads(kp.read_text())
        a = EE.stored_answers(ap.read_text())["answers"]
        fl = set(k.get("flagged") or [])
        out += [c for c in P.read_cards(k, a, {}) if c["cls"] == "clean" and c["tag"] not in fl]
    return out


# --- the command line -----------------------------------------------------------------------------------------------------------

PRE_STEPS = ("draw", "build", "separate", "model", "models", "preview", "preview-gate")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_rebuild3_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in PRE_STEPS:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name == "build":
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
    P2.add_step_args(sub)
    a = ap.parse_args(argv)
    if a.cmd not in PRE_STEPS:
        return P2.run_step(a, PAGE3)
    ctx = P2.Ctx(data=a.data_dir, log=lambda m: print(m, flush=True), pg=PAGE3)
    if a.cmd == "draw":
        d, sha = do_draw(ctx)
        print(f"BRDR-3 DRAW DONE: {len(d['songs'])} songs, sessions {d['session_counts']} (counts), amps "
              f"{d['spread']['amps']}; for {R3.KEY3_DRAW}: draw_sha256 {sha}")
    elif a.cmd == "build":
        n, failed = do_build(ctx, a.shard)
        print(f"BRDR-3 BUILD DONE {a.shard[0]}/{a.shard[1]}: {n} renders; truth controls failed: {failed or 'none'}")
    elif a.cmd == "separate":
        print(f"BRDR-3 SEPARATE DONE: {do_separate(ctx)} songs separated")
    elif a.cmd == "model":
        print(f"BRDR-3 MODEL DONE: {do_model(ctx)} songs")
    elif a.cmd == "models":
        doc, sha = do_models(ctx)
        print(f"BRDR-3 MODELS DONE: {len(doc['songs'])} presets at {doc['commit'][:12]}; for {R3.KEY3_MODELS}: sha256 {sha}")
    elif a.cmd == "preview":
        doc, sha = do_preview(ctx)
        print(f"BRDR-3 PREVIEW DONE: {len(doc['songs'])} songs, torch {(doc['versions'] or {}).get('torch')}; "
              f"preview-record.json sha256 {sha}")
    elif a.cmd == "preview-gate":
        doc, sha = do_preview_gate(ctx)
        print(f"BRDR-3 PREVIEW GATE DONE: folds {doc['counts']}, fallbacks {len(doc['fallbacks'])}; for {R3.KEY3_PREVIEW}: "
              f"sha256 {sha}")


if __name__ == "__main__":
    main()
