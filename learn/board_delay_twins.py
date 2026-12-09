"""brd-delay's twins (unit U3; `docs/board-plan.md`, section "brd-delay"; ledger `board` `phase_board_delay`,
`phase_board_delay_twins`): Phase 2, wet and dry twins of the same performance from the stem-pairs bank's recipes,
rendered on X (TWIN_RULE).

    $MAIN -m learn.board_delay_twins draw [--batch K] [--dry-run] --data-dir ~/ndsp-presets   # zero renders, sealed next
    $MAIN -u -m learn.board_delay_twins render [--batch K] [--shard k/3] --data-dir ~/ndsp-presets   # 4 renders a twin
    $MSST -u -m learn.board_delay_twins separate [--batch K] --device mps --data-dir ~/ndsp-presets   # 2 a twin, after
    $MAIN -m learn.board_delay_twins report --data-dir ~/ndsp-presets   # the curve per batch and DLT_TABLE's cell

A twin is a bank pair (a DI window, a dry label preset of another DI file, a bank backing section, the mix draws) with a
drawn delay block: its dry form is the label preset (with the drawn reverb module where drawn), its wet form the same
plus the delay block. Both forms render through `board_fx_build.render_doc` (a fresh process, one silent prime, the kept
render at 0 s) on X, mix by `stem_pairs.mix_of` with the pair's own recipe and separate with X-LANCE. The two forms
differ only in the delay block (`forms_of`, tested). Batches 0 and 1 are the first round (B3; one draw file, sealed as
phase_board_delay_twins); a later batch K (DLT-more) is its own draw file, sealed as phase_board_delay_twins_b<K>.

The leak rule (B7): no twin's DI window is a DI file of the four pool roots (folds 0 and 2) or of the held-out set, and
no twin's backing session is a pool session; pool DI files used only as label sources are counted beside (N5).
Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_delay as D  # noqa: E402  (stdlib at import)
from learn import board_fx as F  # noqa: E402  (stdlib at import)

FORMS = ("dry", "wet")
KINDS = ("factory", "uniform")
PER_BATCH = {"factory": {"shipped": 50, "reduced": 50}, "uniform": 100}
REVERB_PER_BATCH = 50                    # twins with a factory reverb module on both forms (N3)
REVERB_SPLIT = {("factory", "shipped"): 12, ("factory", "reduced"): 13, ("uniform", None): 25}
UNIFORM = {"time_ms": (60.0, 800.0), "mix": (0.04, 0.60), "feedback": (0.0, 0.60)}   # time log-uniform; the others flat
REPEAT_FIRST = 2                         # the first two twins of a draw render their wet form twice: bit-exact
MIN_TIME_MS = 60.0                       # N3: a wet twin's true time lies in echo_asym.LAG_MS (60 to 800 ms)
RENDERS_PER_TWIN = 4                     # 2 forms x render_doc's 2 (one silent prime, the kept render)


def twins_root(data=None):
    return D.part_root("twins", data)


def draw_path(batch=None, data=None):
    """The first round's draw (batches 0 and 1) or a later batch's."""
    return twins_root(data) / ("draw.json" if batch is None or batch < D.FIRST_ROUND else f"draw-b{batch}.json")


def twin_key(batch=None):
    """The ledger key that seals a batch's draw."""
    return D.KEY_TWINS if batch is None or batch < D.FIRST_ROUND else f"{D.KEY_TWINS}_b{batch}"


# --- the factory split (TWIN_RULE factory_split) ----------------------------------------------------------------------------------

def factory_split(factory, held_out_files, seed=D.SEED_TWINS):
    """(Pure apart from `random`.) The delay-on factory files less brd-fx's page draw's files, shuffled by seed and
    halved: (the twins' files, the fresh page's files), each sorted."""
    files = sorted(f for f, s in factory.items() if "delay" in F.effects_on(s) and f not in set(held_out_files))
    rng = random.Random(f"{seed}|factory-split")
    rng.shuffle(files)
    h = len(files) // 2
    return sorted(files[:h]), sorted(files[h:])


def reverb_files(factory, twin_files):
    """(Pure.) The twins' files with reverb on (the reverb-on-both-sides modules come from them)."""
    return sorted(f for f in twin_files if "reverb" in F.effects_on(factory[f]))


# --- the leak rule (B7, N5) ------------------------------------------------------------------------------------------------------

def leak_hits(twins, pool_dis, pool_sessions):
    """(Pure.) B7: each twin whose DI window is a pool DI file (four roots, folds 0 and 2: the held-out set's and every
    page tier's) or whose backing session is a pool session. -> ([hits], N5's label-source overlap count)."""
    dis = {D.di_name(d) for d in pool_dis}
    ses = {D.session_name(s) for s in pool_sessions}
    hits, labels = [], 0
    for t in twins:
        if D.di_name(t["di"]) in dis:
            hits.append(f"{t['twin']}: its DI window is a pool DI file")
        if D.session_name(t["session"]) in ses:
            hits.append(f"{t['twin']}: its backing session is a pool session")
        if D.di_name(t.get("label_cluster")) in dis:
            labels += 1
    return hits, labels


# --- the draw (zero renders) ------------------------------------------------------------------------------------------------------

def uniform_block(base, rng):
    """(Pure apart from `rng`.) A uniform draw on a factory delay module's keys: time log-uniform, mix and feedback
    flat (UNIFORM), sync off and FIXED."""
    lo, hi = UNIFORM["time_ms"]
    out = dict(base)
    out["delay/delayTime"] = F.fmt(math.exp(rng.uniform(math.log(lo), math.log(hi))))
    out["delay/delayMix"] = F.fmt(rng.uniform(*UNIFORM["mix"]))
    out["delay/delayFeedback"] = F.fmt(rng.uniform(*UNIFORM["feedback"]))
    out["delay/delayActive"] = "true"
    out.update(F.FIXED["delay"])
    return out


def batch_slots(batch, seed=D.SEED_TWINS):
    """(Pure apart from `random`.) A batch's 200 (kind, level, reverb) slots in seeded order: 100 factory (50 shipped,
    50 reduced), 100 uniform; 50 carry reverb on both forms (REVERB_SPLIT: 12 shipped, 13 reduced, 25 uniform)."""
    slots = []
    for (kind, level), n in ((("factory", "shipped"), PER_BATCH["factory"]["shipped"]),
                             (("factory", "reduced"), PER_BATCH["factory"]["reduced"]),
                             (("uniform", None), PER_BATCH["uniform"])):
        k = REVERB_SPLIT[(kind, level)]
        slots += [(kind, level, True)] * k + [(kind, level, False)] * (n - k)
    random.Random(f"{seed}|slots|{batch}").shuffle(slots)
    return slots


def twin_draw(pairs, batch, factory, twin_files, tempos, used_windows=(), label_ok=None, seed=D.SEED_TWINS,
              n=D.BATCH, tables=None):
    """(Pure apart from `random` and the pack's enums.) One batch's twins. pairs: the bank's usable pairs
    ({"id", "window", "di", "session", "sid", "label_key", "label_cluster"}); tempos: {sid: bpm or None}; used_windows:
    windows earlier batches took (a new window first; a reuse is recorded); label_ok(label_key) -> why not, or None.
    -> [twin]."""
    rng = random.Random(f"{seed}|batch|{batch}")
    cand = sorted(pairs, key=lambda p: p["id"])
    rng.shuffle(cand)
    used = set(used_windows)
    fresh = [p for p in cand if p["window"] not in used]
    order, seen = [], set()
    for p in fresh + [p for p in cand if p["window"] in used]:
        if p["window"] in seen:
            continue
        if label_ok is not None and label_ok(p["label_key"]):
            continue
        seen.add(p["window"])
        order.append(p)
        if len(order) == n:
            break
    if len(order) < n:
        raise SystemExit(f"twin batch {batch}: {len(order)} usable pairs on distinct windows, {n} needed")
    rv_files = reverb_files(factory, twin_files)
    out = []
    for j, (p, (kind, level, rv)) in enumerate(zip(order, batch_slots(batch, seed))):
        r = random.Random(f"{seed}|twin|{batch}|{p['id']}")
        files = list(twin_files)
        r.shuffle(files)                                       # the twin's seeded order of factory files
        file, skipped = files[0], 0
        if kind == "factory":
            for file in files:                                 # N3: a resolved time under 60 ms takes the next file
                blk = F.block_settings(factory[file], ("delay",), level, tempos.get(p["sid"]), tables)
                if float(blk["delay/delayTime"]) >= MIN_TIME_MS:
                    break
                skipped += 1
            else:
                raise SystemExit(f"twin {p['id']}: no twin factory file resolves to {MIN_TIME_MS} ms or more")
        else:
            base = {k: str(v) for k, v in factory[file].items() if k.startswith("delay/")}
            blk = uniform_block(base, r)
        rblk = None
        rfile = None
        if rv:
            rfile = r.choice(rv_files)
            rblk = F.block_settings(factory[rfile], ("reverb",), "shipped", tempos.get(p["sid"]), tables)
        out.append({"twin": B.tag(f"dl-twin|{batch}|{p['id']}", seed), "index": batch * n + j, "batch": batch,
                    "pair": p["id"], "window": p["window"], "di": p["di"], "session": p["session"], "sid": p["sid"],
                    "label_key": p["label_key"], "label_cluster": p.get("label_cluster"), "kind": kind,
                    "level": level, "file": file, "delay": blk, "reverb_file": rfile, "reverb": rblk,
                    "window_reused": p["window"] in used, "short_files_skipped": skipped})
    return out


def forms_of(dry_settings, delay_block, reverb_block=None):
    """(Pure.) A twin's two settings: dry = the label preset (with the reverb module on where drawn), wet = dry plus
    the delay block. Refuses a label with a time effect on or missing a block key."""
    dry = F.wet_settings(dry_settings, reverb_block) if reverb_block else dict(dry_settings)
    if not reverb_block and F.effects_on(dry):
        raise SystemExit(f"the label has time effects on: {F.effects_on(dry)}")
    miss = sorted(k for k in delay_block if k not in dry)
    if miss:
        raise SystemExit(f"the delay block holds keys the label lacks: {miss}")
    wet = dict(dry)
    wet.update(delay_block)
    wet[F.SECTION_KEY] = "true"
    return dry, wet


def forms_differ_only_in_delay(dry, wet):
    """(Pure.) The keys where two settings differ, outside the delay module and the effects section's switch."""
    keys = set(dry) | set(wet)
    return sorted(k for k in keys if dry.get(k) != wet.get(k) and not k.startswith("delay/") and k != F.SECTION_KEY)


def draw_doc(twins, pool_dis, pool_sessions, factory_files, held_files):
    """(Pure.) A batch draw's file body with its leak test (refused on any hit) and counts."""
    hits, labels = leak_hits(twins, pool_dis, pool_sessions)
    if hits:
        raise SystemExit(f"the twin draw leaks (B7): {hits[:5]}")
    return {"schema": D.SCHEMAS["twin-draw"], "seed": D.SEED_TWINS, "rule": D.TWIN_RULE, "twins": twins,
            "counts": {"twins": len(twins), "by_kind": {k: sum(1 for t in twins if t["kind"] == k) for k in KINDS},
                       "by_level": {lv: sum(1 for t in twins if t["level"] == lv) for lv in F.LEVELS},
                       "reverb": sum(1 for t in twins if t["reverb"]),
                       "windows_reused": sum(1 for t in twins if t["window_reused"]),
                       "short_files_skipped": sum(t.get("short_files_skipped", 0) for t in twins),
                       "sessions": sorted({t["session"] for t in twins})},
            "leak": {"hits": hits, "label_source_overlap": labels, "pool_dis": len(set(pool_dis)),
                     "pool_sessions": len(set(pool_sessions))},
            "factory": {"twin_files": factory_files, "held_out_files_left_out": len(set(held_files))},
            "renders": RENDERS_PER_TWIN * len(twins), "separations": 2 * len(twins)}


# --- disk loaders (zero renders) -----------------------------------------------------------------------------------------------

def bank_rows():
    """The bank's usable pairs as twin_draw takes them, and the bank root."""
    from learn import board_delay_screen as SC

    pairs, root = SC.bank_pairs()
    out = []
    for r in pairs:
        p = r["pair"]
        out.append({"id": p["id"], "window": p["window"], "di": r["di"], "session": r["session"],
                    "sid": p["backing"]["sid"], "label_key": p["label"]["key"], "label_cluster": p["label"]["cluster"],
                    "label_sha": p["label"]["sha"], "recipe": p})
    return out, root


def held_out_files(data=None):
    """The factory files brd-fx's page draw used (only the file names are read: TWIN_RULE factory_split)."""
    d = json.loads((F.part_root("page", data) / "draw.json").read_text())
    return sorted({s["file"] for s in d["songs"] if s.get("file")})


def label_check(labs):
    """label_ok for twin_draw: a label is refused when it is missing or has a time effect on."""
    def ok(key):
        lb = labs.get(key)
        if lb is None:
            return "missing"
        return "time effects on" if F.effects_on(lb["settings"]) else None
    return ok


def tempos_of(rows, root):
    import numpy as np

    from learn import stem_pairs as SP

    pth = SP.paths(root)
    out = {}
    for sid in sorted({r["sid"] for r in rows}):
        out[sid] = F.tempo_of(np.load(pth["bank"] / f"{sid}.npy"))
    return out


def earlier_windows(batch, data=None):
    """The windows every earlier batch's draw took."""
    used = set()
    for p in [draw_path(None, data)] + [draw_path(k, data) for k in range(D.FIRST_ROUND, batch)]:
        if p.exists() and batch >= D.FIRST_ROUND:
            used |= {t["window"] for t in json.loads(p.read_text())["twins"]}
    return used


def make_draw(batch=None, data=None, dry_run=False, log=print):
    """The first round's draw (batches 0 and 1) or batch K's, written once (zero renders). -> (doc, sha256 or None)."""
    from learn import board_delay_page as PG
    from learn import stem_pairs as SP

    rows, root = bank_rows()
    factory = F.load_factory()
    held = held_out_files(data)
    tw, _ = factory_split(factory, held)
    labs = SP.labels_by_key()
    pool = PG.pool_units(data)
    tempos = tempos_of(rows, root)
    batches = list(range(D.FIRST_ROUND)) if batch is None or batch < D.FIRST_ROUND else [batch]
    used = earlier_windows(batches[0], data)
    twins = []
    for k in batches:
        got = twin_draw(rows, k, factory, tw, tempos, used, label_check(labs))
        used |= {t["window"] for t in got}
        twins += got
    for t in twins:                                          # every twin's two forms made now: a refusal before a seal
        lb = labs[t["label_key"]]
        dry, wet = forms_of(lb["settings"], t["delay"], t["reverb"])
        if forms_differ_only_in_delay(dry, wet):
            raise SystemExit(f"{t['twin']}: the forms differ outside the delay module")
    doc = draw_doc(twins, [u["di"] for u in pool], [u["session"] for u in pool], tw, held)
    doc["batches"] = batches
    doc["label_shas"] = {t["label_key"]: labs[t["label_key"]]["sha"] for t in twins}
    log(f"twins {batches}: {doc['counts']}; leak {doc['leak']}")
    if dry_run:
        return doc, None
    p = draw_path(batches[0], data)
    if p.exists():
        raise SystemExit(f"{p} exists: drawn once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    sha = B.file_sha(p)
    log(f"for the ledger's {twin_key(batches[0])}: sha256 {sha}")
    return doc, sha


def sealed_draw(batch=None, data=None, entry=None):
    """A batch's draw, refused unless its sha256 is its key's on origin/main."""
    from learn import product_parity as PP

    p = draw_path(batch, data)
    if not p.exists():
        raise SystemExit(f"{p}: no draw (`draw` first)")
    why = PP.seal_refusal(PP.main_entry() if entry is None else entry, twin_key(batch), B.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


# --- the renders and the separations ---------------------------------------------------------------------------------------------

def form_paths(twin, form, data=None):
    r = twins_root(data)
    return {"render": r / "renders" / f"{twin}-{form}.npy", "mix": r / "mixes" / f"{twin}-{form}.npy",
            "stem": r / "stems" / f"{twin}-{form}.npy"}


def rows_path(stage, data=None, shard=None):
    s = f"-{shard[0]}of{shard[1]}" if shard else ""
    return twins_root(data) / "rows" / f"{stage}{s}.jsonl"


def save_npy(p, a):
    import numpy as np

    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp.npy")
    np.save(tmp, np.asarray(a, np.float32))
    tmp.replace(p)


def append_row(p, row):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as fh:
        fh.write(json.dumps(row, default=float) + "\n")


def render_twin(t, label, di32, make, render=None, repeat=False):
    """A twin's two forms (4 renders; 6 with `repeat`). label: the label's board preset doc ({"select", "settings"}).
    -> ({form: y float64}, the repeat's record or None)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_fx_build as FB

    render = render or FB.render_doc
    dry, wet = forms_of(label["settings"], t["delay"], t.get("reverb"))
    out = {}
    for form, st in (("dry", dry), ("wet", wet)):
        y = np.asarray(render(make, di32, B.preset_doc(label["select"], st), 0.0), np.float64)
        if not np.isfinite(y).all() or not np.any(y):
            raise SystemExit(f"{t['twin']} {form}: the render is not finite or is silent: a technical stop")
        out[form] = y
    rep = None
    if repeat:
        y2 = np.asarray(render(make, di32, B.preset_doc(label["select"], wet), 0.0), np.float64)
        rep = {"first": AM.audio_sha(out["wet"]), "second": AM.audio_sha(y2),
               "equal": AM.audio_sha(out["wet"]) == AM.audio_sha(y2)}
        if not rep["equal"]:
            raise SystemExit(f"{t['twin']}: the wet form's repeat is not bit-exact: a technical stop")
    return out, rep


def done(stage, data=None):
    d = twins_root(data) / "rows"
    out = set()
    for p in sorted(d.glob(f"{stage}*.jsonl")) if d.exists() else []:
        out |= {json.loads(x)["twin"] for x in p.read_text().splitlines() if x.strip()}
    return out


def do_render(batch=None, shard=(0, 1), data=None, log=print, make=None, render=None):
    """One shard of a draw's renders (4 a twin), resumable; the machine check and the disk guard before each twin."""
    import numpy as np

    from learn import board_build as BB
    from learn import board_fx_build as FB
    from learn import product_parity as PP
    from learn import stem_pairs as SP

    draw = sealed_draw(batch, data)
    make = make or FB.gate()
    labs = SP.labels_by_key()
    root = pathlib.Path(B.DATA) / "learn" / "stem-pairs"
    pth = SP.paths(root)
    first = {t["twin"] for t in draw["twins"][:REPEAT_FIRST]}
    have = done("render", data)
    todo = [t for t in BB.mine(draw["twins"], *shard, key=lambda x: x["twin"]) if t["twin"] not in have]
    t0, n = time.time(), 0
    for t in todo:
        PP.disk_guard()
        PP.machine_check()
        lb = labs.get(t["label_key"])
        if lb is None or lb["sha"] != draw["label_shas"][t["label_key"]]:
            raise SystemExit(f"{t['twin']}: the label is not the drawn one")
        di32 = np.load(pth["windows"] / f"{t['window']}.npy")
        ys, rep = render_twin(t, B.preset_doc(lb["select"], lb["settings"]), di32, make, render,
                              repeat=t["twin"] in first)
        for form, y in ys.items():
            save_npy(form_paths(t["twin"], form, data)["render"], y)
        append_row(rows_path("render", data, shard), {"twin": t["twin"], "repeat": rep,
                                                      "renders": RENDERS_PER_TWIN + (2 if rep else 0),
                                                      "shas": {f: B.file_sha(form_paths(t["twin"], f, data)["render"])
                                                               for f in FORMS}})
        n += 1
        if n % 25 == 1:
            log(f"twins render {shard[0]}/{shard[1]}: {n}/{len(todo)} ({time.time() - t0:.0f} s)")
    log(f"TWINS RENDER {shard[0]}/{shard[1]} DONE: {n} twins in {time.time() - t0:.0f} s")
    return n


def do_separate(batch=None, data=None, device="mps", log=print, sep=None):
    """The mixes and the stems of every rendered twin of a draw (2 separations a twin), after the renders, never beside
    them (the MSST venv)."""
    import numpy as np

    from learn import board_model as BM
    from learn import stem_pairs as SP

    draw = sealed_draw(batch, data)
    rendered = done("render", data)
    have = done("separate", data)
    todo = [t for t in draw["twins"] if t["twin"] in rendered and t["twin"] not in have]
    if not todo:
        log("twins separate: nothing to do")
        return 0
    BM.wait_renders(log)
    if sep is None:
        from learn import direct_stems as DS
        from learn import trusted_data as TD

        sep = DS.stem_separator(TD.SEP, device)
    rows, root = bank_rows()
    recipes = {r["id"]: r["recipe"] for r in rows}
    pth = SP.paths(root)
    t0 = time.time()
    for k, t in enumerate(todo):
        from learn import product_parity as PP

        PP.disk_guard()
        p = recipes[t["pair"]]
        bank = np.load(pth["bank"] / f"{p['backing']['sid']}.npy")
        rec = {"twin": t["twin"]}
        for form in FORMS:
            fp = form_paths(t["twin"], form, data)
            mid, gains = SP.mix_of(np.load(fp["render"]), bank, p)
            stem = np.asarray(sep(np.asarray(mid, np.float64)), np.float32)
            why = SP.stem_problems(stem)
            if why:
                raise SystemExit(f"{t['twin']} {form}: {why}: a technical stop")
            save_npy(fp["mix"], mid)
            save_npy(fp["stem"], stem)
            rec[form] = {"gains": gains, "stem_sha256": B.file_sha(fp["stem"])}
        append_row(rows_path("separate", data), rec)
        if k % 25 == 0:
            log(f"twins separate: {k + 1}/{len(todo)} ({time.time() - t0:.0f} s)")
    log(f"TWINS SEPARATE DONE: {len(todo)} twins in {time.time() - t0:.0f} s")
    return len(todo)


# --- the forms for the screen, and the report ---------------------------------------------------------------------------------------

def built_forms(data=None):
    """Every separated twin form as a screen row's keys (truth from its draw)."""
    seps = done("separate", data)
    out = []
    for p in [draw_path(None, data)] + sorted(twins_root(data).glob("draw-b*.json")):
        if not p.exists():
            continue
        for t in json.loads(p.read_text())["twins"]:
            if t["twin"] not in seps:
                continue
            for form in FORMS:
                wet = form == "wet"
                out.append({"id": f"{t['twin']}-{form}", "source": "twins", "twin": t["twin"], "form": form,
                            "index": t["index"], "batch": t["batch"], "session": t["session"], "di": t["di"],
                            "wet": wet, "kind": t["kind"], "level": t["level"], "reverb": bool(t["reverb"]),
                            "true_ms": float(t["delay"]["delay/delayTime"]) if wet else None,
                            "true_mix": float(t["delay"]["delay/delayMix"]) if wet else None,
                            "true_fb": float(t["delay"]["delay/delayFeedback"]) if wet else None})
    return out


def form_audio(r, data=None):
    import numpy as np

    fp = form_paths(r["twin"], r["form"], data)
    return np.load(fp["stem"]), np.load(fp["mix"])


def batch_check(rows, batch):
    """TWIN_RULE stop_rule: the AUC on the same evaluation rows (every row but `batch`'s twins and later batches'),
    scored leave-one-session-out by a fit without and with `batch`'s twins in every fold's training rows; N3's row
    beside without the reverb-on-both twins. -> {"batch", "with", "without", "without_reverb_twins"}."""
    from learn import board_delay_fit as FIT

    rows = [r for r in rows if r["source"] != "twins" or r["batch"] <= batch]
    ev = [r for r in rows if not (r["source"] == "twins" and r["batch"] == batch)]
    new = [r for r in rows if r["source"] == "twins" and r["batch"] == batch]
    out = {"batch": batch, "rows": len(ev), "added": len(new),
           "with": FIT.auc_interval(ev, FIT.cv_scores(ev, "session", extra=new), "session"),
           "without": FIT.auc_interval(ev, FIT.cv_scores(ev, "session"), "session")}
    ev_nr = [r for r in ev if not (r["source"] == "twins" and r["reverb"])]
    new_nr = [r for r in new if not r["reverb"]]
    out["without_reverb_twins"] = {"with": FIT.auc_rows(ev_nr, FIT.cv_scores(ev_nr, "session", extra=new_nr)),
                                   "without": FIT.auc_rows(ev_nr, FIT.cv_scores(ev_nr, "session"))}
    return out


def transfer_to_twins(rows):
    """B2's transfer row (code review fix 4): a fit on E1e (kept) and the bank alone, read on every twin form."""
    from learn import board_delay_fit as FIT
    from learn import board_delay_screen as SC

    train = [r for r in rows if r["source"] in ("e1e", "bank")]
    twins = [r for r in rows if r["source"] == "twins"]
    if not twins or not any(r["wet"] for r in train) or all(r["wet"] for r in train):
        return None
    weights, _ = FIT.fit_all(train)
    return SC.transfer_row(weights, twins, "fitted on E1e (filtered, original plugin) and the bank; read on the twins "
                                           "(X): beside, never a projection (B2)")


def twin_report_of(rows):
    """(Pure apart from the fits.) Phase 2's evidence from the training rows: each batch's check from the first round
    on, DLT_TABLE's cell on the newest, and B2's transfer row."""
    batches = sorted({r["batch"] for r in rows if r["source"] == "twins"})
    checks = [batch_check(rows, b) for b in batches[D.FIRST_ROUND - 1:]] if len(batches) >= D.FIRST_ROUND else []
    code, state = D.twin_next(len(batches), checks[-1] if checks else None)
    return {"schema": D.SCHEMAS["twin-report"], "batches": batches, "checks": checks,
            "dlt": {"code": code, "state": state}, "transfer_e1e_to_twins": transfer_to_twins(rows)}


def twin_report(data=None):
    """Phase 2's evidence from disk (zero renders)."""
    from learn import board_delay_screen as SC

    return {**twin_report_of(SC.training_rows(data)), "time": time.strftime("%Y-%m-%d %H:%M:%S")}


# --- the command line ---------------------------------------------------------------------------------------------------------

def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_delay_twins", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("draw", "render", "separate", "report"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.add_argument("--batch", type=int, default=None)
        if name == "draw":
            p.add_argument("--dry-run", action="store_true")
        if name == "render":
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "separate":
            p.add_argument("--device", default="mps")
    a = ap.parse_args(argv)
    if a.cmd == "draw":
        make_draw(a.batch, a.data_dir, a.dry_run)
    elif a.cmd == "render":
        do_render(a.batch, a.shard, a.data_dir)
    elif a.cmd == "separate":
        do_separate(a.batch, a.data_dir, a.device)
    else:
        print(json.dumps(twin_report(a.data_dir), indent=1, default=float))


if __name__ == "__main__":
    main()
