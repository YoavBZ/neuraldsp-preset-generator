"""The fine-tune's dev row, unit T6 (`docs/prior-tune-plan.md`; ledger `preset-ladder` `phase_scratch_tune_devrow`,
then the seals `phase_scratch_tune_dev_build` and `phase_scratch_tune_dev_answers` on the route branch): `ld-tuned`'s
short row, `ld-rec`'s size (the 23 dev parts, 51 searches each, about 1,311 renders), on `ld-stem`'s input (the stored
stem clips, `in/ld-stem`), the gate's setting, seed slot 0; D_dev = G50(ld-tuned) - G50(ld-stem) per part, stem against
stem. -> PF/fs/tune/dev-row/read.json (`D_dev`), which `prior_tune read` takes.

    $MAIN -m learn.tune_devrow build                       # zero renders; its sha256 -> phase_scratch_tune_dev_build
    $MAIN -m learn.tune_devrow start --shard 0/3           # 2 renders a part
    $MAIN -m learn.tune_devrow search --shard 0/3 [--first 2] [--rerun]   # 51 renders a part
    $MAIN -m learn.tune_devrow answers                     # zero renders; its sha256 -> phase_scratch_tune_dev_answers
    $MAIN -m learn.tune_devrow score --shard 0/3 [--rerun] # 4 renders a part
    $MAIN -m learn.tune_devrow read                        # zero renders, once

**It mirrors the stored `ld-stem` row exactly** (`scratch_loudar`'s `cmd_start`, `cmd_search`, `cmd_answers`,
`cmd_score` and `read_body`'s intent-to-treat G50): the same shared steps (`scratch_codec.start_value`,
`short_search`, `short_answers`, `codec_g50`; `scratch_search.score_row_part`, `with_reruns`, `rerun_refusal`,
`itt_values`; `scratch_loudar.deciding_stop`, `bp_rows`), the same guards (`scratch_loudar.require_loudar`,
`require_slots`, `require_control`; `scratch_codec.render_guards`, `disk_guard`, `shard_of`), the same draw, C3r state,
references (`xlnoG@-3`, `scratch_search.load_ref_blank`), mic lists, renderer and checkpoint. Only the dry guitar, its
sha256, the name, the ledger line and the paths differ (tests/test_prior_tune.py holds this in a fake world).

**The dry guitar** (`build`) is the chosen checkpoint's seed-slot-0 screen clips (`prior_tune screen`, LOUDAR through
`tuned_run` on `in/ld-stem`), each measured (`song_bank.measure`) and placed (`scratch_loudar.place`) as `ld-stem` was
built (`prior_tune.floor_guitar`). Its inputs' sha256 must equal `in/ld-stem`'s (in.json), the run record's prior the
sealed kept checkpoint's, its setting the gate's and its seeds `loudar_run.seeds(0, j)`.

**Guards.** Every command: the route branch's code and keys (`prior_tune.require_route` on this module, prior_tune's
files and the render modules), main's `ld-stem` row (`scratch_loudar.require_loudar` with `phase_scratch_loudar_dry`
and its answers key), and the floors' state: `phase_scratch_tune_kept` sealed and `pt_code` waiting for this row (no
anomaly; the chosen checkpoint's floor reads better; call 5). `start` and `search` need the build's seal, `score` the
answers' seal. Records are written once; tags only in the logs.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import time

from learn import prior_tune as PT
from learn import scratch_codec as SC
from learn import scratch_loudar as SL
from learn import scratch_search as S

NAME = "ld-tuned"
COMPARATOR = "ld-stem"
ROW = "fs-tune-dev"
KEY_DEV = PT.KEY + "_devrow"                  # T6's declaration
KEY_DEV_BUILD = PT.KEY + "_dev_build"         # seal: build.json's sha256
KEY_DEV_ANSWERS = PT.KEY + "_dev_answers"     # seal: answers.json's sha256 (before any score)
SLOT = 0
DEV_FILES = PT.GUARDED_FILES + PT.RENDER_FILES + ("learn/tune_devrow.py", "learn/scratch_codec.py",
                                                 "learn/scratch_notes.py")


# --- paths ----------------------------------------------------------------------------------------------------------------

def dev_dir(data_dir=None):
    return PT.tune_dir(data_dir) / "dev-row"


def build_path(data_dir=None):
    return dev_dir(data_dir) / "build.json"


def rt_path(pk, data_dir=None):
    return dev_dir(data_dir) / "rt" / f"{pk}.npy"


def start_path(pk, data_dir=None):
    return dev_dir(data_dir) / "start" / f"{pk}.json"


def search_path(pk, data_dir=None):
    return dev_dir(data_dir) / "search" / f"{pk}.json"


def answers_path(data_dir=None):
    return dev_dir(data_dir) / "answers.json"


def score_path(pk, data_dir=None):
    return dev_dir(data_dir) / "score" / f"{pk}.json"


def read_path(data_dir=None):
    return dev_dir(data_dir) / "read.json"


# --- the pure rules -------------------------------------------------------------------------------------------------------

def dev_parts(draw):
    """(Pure.) The 23 dev parts (BKS and the panel), by key."""
    return sorted((p for p in draw["parts"] if p["set"] in PT.DEV_SETS), key=lambda p: p["pkey"])


def input_refusal(in_parts, run_parts, keys, chosen_sha, run_rec):
    """(Pure.) Why the screen run cannot be the dev row's input, or None: every key's input (in.json's ld-stem entry)
    present, the run record's prior the chosen kept checkpoint's, the gate's setting, seed slot 0, and its seeds
    `loudar_run.seeds(0, j)` with j the key's index in in.json's sorted keys."""
    all_keys = sorted(in_parts)
    if (run_rec.get("checkpoint") or {}).get("sha256") != chosen_sha:
        return "the screen run's prior is not the chosen kept checkpoint"
    if run_rec.get("setting") != PT.SETTING or run_rec.get("seed_slot") != SLOT:
        return "the screen run is not the gate's setting at seed slot 0"
    for k in keys:
        if k not in in_parts:
            return f"{PT.tag(k)}: not in in.json's ld-stem clips"
        if k not in run_parts:
            return f"{PT.tag(k)}: not in the screen run"
        if run_parts[k].get("seeds") != PT.LR.seeds(SLOT, all_keys.index(k)):
            return f"{PT.tag(k)}: the screen run's seeds are not ld-stem's"
    return None


def d_dev_values(g_tuned, g_stem):
    """(Pure.) D_dev per part: G50(ld-tuned) - G50(ld-stem) where both hold a value (`scratch_codec.paired`)."""
    return {k: g_tuned[k] - g_stem[k] for k in g_tuned if g_tuned.get(k) is not None and g_stem.get(k) is not None}


# --- guards ---------------------------------------------------------------------------------------------------------------

def require_dev(data_dir, *seals):
    """The route branch (`prior_tune.require_route`, which runs `route_guard.check` on DEV_FILES: the pinned
    declaration, the pinned blobs, the sealed values unchanged), main's ld-stem row, and the floors' state (call 5);
    `seals` the dev row's seals that must be on the route branch. -> (route entry, main entry, chosen steps)."""
    m = PT.require_route(DEV_FILES)
    for k in seals:
        if not isinstance(m.get(k), dict):
            raise SystemExit(f"{PT.ROUTE_REF} holds no {k}: push the seal commit first")
    mm = SL.require_loudar(SL.PHASE_DRY, SL.phase_answers(COMPARATOR))
    _, _, _, diffs, anomaly = PT.floor_state(data_dir, m)
    code = PT.pt_code(anomaly, diffs, None)
    why = PT.dev_row_refusal(code)
    if why:
        raise SystemExit(why)
    return m, mm, code["chosen"]


def require_build(m, data_dir):
    p = build_path(data_dir)
    if not p.exists():
        raise SystemExit("no dev-row build.json (run `build` first)")
    why = PT.seal_refusal(m, KEY_DEV_BUILD, {"sha256": S.file_sha(p)})
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


def parts_of(draw, build):
    return SL.parts_of(draw, build, NAME)


def load_dry(pk, build, data_dir):
    """The dev row's dry guitar, refused unless its sha256 (`npy_sha`) is the sealed build's. -> (float32, sha256)."""
    import numpy as np

    x32 = np.load(rt_path(pk, data_dir)).astype(np.float32)
    sha = S.npy_sha(x32)
    want = build["names"][NAME][pk]["sha256"]
    if sha != want:
        raise SystemExit(f"{PT.tag(pk)}: {NAME}'s dry guitar is not the sealed build's")
    return x32, sha


# --- the commands ---------------------------------------------------------------------------------------------------------

def cmd_build(a):
    """The dry guitar (zero renders): the chosen checkpoint's slot-0 screen clips, measured and placed as ld-stem's;
    the inputs checked against in.json -> dev-row/rt/, build.json (its sha256 -> phase_scratch_tune_dev_build)."""
    import numpy as np

    from learn import pipeline_fix as P

    m, _, chosen = require_dev(a.data_dir)
    S.never_overwrite(build_path(a.data_dir))
    draw = S.require_draw()
    parts = dev_parts(draw)
    in_rec = json.loads(SL.in_json().read_text())
    stem_build = S.require_hash(SL.PHASE_DRY, SL.build_path())
    if stem_build.get("in_json_sha256") not in (None, S.file_sha(SL.in_json())):
        raise SystemExit("in.json is not the one ld-stem's build read")
    od = PT.screen_dir(a.data_dir, chosen, SLOT)
    runs = sorted(od.glob("run-*.json"))
    if len(runs) != 1:
        raise SystemExit(f"{len(runs)} screen run records for ck-{chosen} slot {SLOT}, not 1")
    run = json.loads(runs[0].read_text())
    keys = [p["pkey"] for p in parts]
    why = input_refusal(in_rec["names"][COMPARATOR]["parts"], run["parts"], keys, PT.kept_shas(m)[chosen], run)
    if why:
        raise SystemExit(why)
    out = {}
    for p in parts:
        y, sha = PT.floor_guitar(f"ck-{chosen}", p, SLOT, None, a.data_dir)
        if len(y) != SL.SECTION or not np.isfinite(y).all():
            raise SystemExit(f"{PT.tag(p['pkey'])}: not finite or not {SL.SECTION} samples")
        f = rt_path(p["pkey"], a.data_dir)
        S.never_overwrite(f)
        f.parent.mkdir(parents=True, exist_ok=True)
        np.save(f, y)
        out[p["pkey"]] = {"sha256": sha, "set": p["set"], "clip_sha256": run["parts"][p["pkey"]]["sha256"],
                          "input_sha256": in_rec["names"][COMPARATOR]["parts"][p["pkey"]]["sha256"]}
    P.save(build_path(a.data_dir), {"plan": PT.PLAN, "ledger": f"{PT.LEDGER_ID} {KEY_DEV}", "chosen": chosen,
                                    "chosen_sha256": PT.kept_shas(m)[chosen], "slot": SLOT, "setting": PT.SETTING,
                                    "in_json_sha256": S.file_sha(SL.in_json()),
                                    "screen_run_sha256": S.file_sha(runs[0]), "names": {NAME: out},
                                    "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"DEV-ROW BUILD: {len(out)} guitars from ck-{chosen}; sha256 {S.file_sha(build_path(a.data_dir))} -> push "
          f"{KEY_DEV_BUILD} on {PT.ROUTE_BRANCH}")


def cmd_start(a):
    """The start reads (2 renders a part): `scratch_codec.start_value`, as `scratch_loudar.cmd_start`."""
    m, _, _ = require_dev(a.data_dir, KEY_DEV_BUILD)
    build = require_build(m, a.data_dir)
    SL.require_slots()
    from learn import cc_build as CB
    from learn import note_replay as NR

    draw = S.require_draw()
    sd = NR.Stored()
    SC.render_guards(draw, sd)
    total = 0
    for p in SC.shard_of(parts_of(draw, build), a.shard):
        if start_path(p["pkey"], a.data_dir).exists():
            continue
        SC.disk_guard()
        x32, sha = load_dry(p["pkey"], build, a.data_dir)
        _, used = SC.start_value(p, NAME, x32, S.load_ref_blank(sd, p, SL.REF), CB.new_renderer,
                                 start_path(p["pkey"], a.data_dir), sha)
        total += used
    print(f"DEV-ROW START DONE {a.shard[0]}/{a.shard[1]}: {total} renders")


def cmd_search(a):
    """One shard of the short searches (51 renders a part), as `scratch_loudar.cmd_search`."""
    m, _, _ = require_dev(a.data_dir, KEY_DEV_BUILD)
    build = require_build(m, a.data_dir)
    SL.require_slots()
    SL.require_control()
    from learn import cc_build as CB
    from learn import full_controls_c1b as C
    from learn import note_replay as NR
    from learn import pipeline_fix as P

    draw = S.require_draw()
    sd = NR.Stored()
    SC.render_guards(draw, sd)
    mine = SC.shard_of(parts_of(draw, build), a.shard)
    if a.first:
        mine = mine[:a.first]
    lists = C.mic_lists()
    total, t0 = 0, time.time()
    for p in mine:
        out = search_path(p["pkey"], a.data_dir)
        if getattr(a, "rerun", False):
            if not out.exists() or not S.refused_record(json.loads(out.read_text())):
                continue
            out = S.rerun_path(out)
        if out.exists():
            continue
        SC.disk_guard()
        x32, sha = load_dry(p["pkey"], build, a.data_dir)
        sp = start_path(p["pkey"], a.data_dir)
        if not sp.exists() or json.loads(sp.read_text())["dry_sha256"] != sha:
            raise SystemExit(f"{PT.tag(p['pkey'])}: no {NAME} start value for this dry guitar (run `start` first)")
        rec = SC.short_search(p, NAME, x32, sha, S.load_ref_blank(sd, p, SL.REF), CB.new_renderer, lists,
                              json.loads(sp.read_text())["value"])
        rec["ledger"] = f"{PT.LEDGER_ID} {KEY_DEV}"
        S.never_overwrite(out)
        P.save(out, rec)
        total += rec.get("renders", 0)
    print(f"DEV-ROW SEARCH DONE {a.shard[0]}/{a.shard[1]}: {total} renders in {time.time() - t0:.0f} s")


def cmd_answers(a):
    """The short answers (zero renders), as `scratch_loudar.cmd_answers` -> answers.json (its sha256 ->
    phase_scratch_tune_dev_answers before `score`)."""
    m, _, _ = require_dev(a.data_dir, KEY_DEV_BUILD)
    build = require_build(m, a.data_dir)
    S.never_overwrite(answers_path(a.data_dir))
    from learn import pipeline_fix as P

    draw = S.require_draw()
    parts = parts_of(draw, build)
    for p in parts:
        if not search_path(p["pkey"], a.data_dir).exists():
            raise SystemExit(f"{PT.tag(p['pkey'])}: not searched")
    recs, used, reruns = S.with_reruns([p["pkey"] for p in parts], lambda k: search_path(k, a.data_dir))
    why = S.rerun_refusal(reruns)
    if why:
        raise SystemExit(why)
    shas = {k: v["sha256"] for k, v in build["names"][NAME].items()}
    ans, refused, _ = SC.short_answers(parts, recs, shas, lambda k: S.file_sha(used[k]))
    sets_of = {p["pkey"]: p["set"] for p in parts}
    dec, beside, stop = SL.deciding_stop(refused, sets_of)
    out = {"plan": PT.PLAN, "row": ROW, "dry": NAME, "ref": S.REF_NAME[SL.REF], "checkpoint": SC.CHECKPOINT,
           "draw_sha256": S.file_sha(S.draw_path()), "build_sha256": S.file_sha(build_path(a.data_dir)),
           "renders": sum(r.get("renders", 0) for r in recs.values()), "refused": refused,
           "refused_deciding": dec, "refused_beside": beside, "stopped": stop, "reruns": reruns,
           "refusal_report": S.refusal_report(refused, sets_of, SL.DECIDING), "parts": ans,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    P.save(answers_path(a.data_dir), out)
    print(f"DEV-ROW ANSWERS: {len(ans)} parts, {len(refused)} refused; reruns {reruns}; sha256 "
          f"{S.file_sha(answers_path(a.data_dir))} -> push {KEY_DEV_ANSWERS} on {PT.ROUTE_BRANCH} before `score`")


def require_answers(m, data_dir):
    p = answers_path(data_dir)
    if not p.exists():
        raise SystemExit(f"no answers for {NAME}")
    why = PT.seal_refusal(m, KEY_DEV_ANSWERS, {"sha256": S.file_sha(p)})
    if why:
        raise SystemExit(f"{why} (the answers' hash must be sealed before this step)")
    return json.loads(p.read_text())


def cmd_score(a):
    """One shard of the score (4 renders a part), as `scratch_loudar.cmd_score`."""
    m, _, _ = require_dev(a.data_dir, KEY_DEV_BUILD, KEY_DEV_ANSWERS)
    require_build(m, a.data_dir)
    SL.require_slots()
    ans = require_answers(m, a.data_dir)
    if ans.get("stopped"):
        raise SystemExit(f"{NAME}'s answers were written stopped: nothing is scored")
    from learn import cc_build as CB
    from learn import note_replay as NR
    from learn import pipeline_fix as P

    draw = S.require_draw()
    sd = NR.Stored()
    SC.render_guards(draw, sd)
    sha = S.file_sha(answers_path(a.data_dir))
    total = 0
    for p in SC.shard_of([q for q in draw["parts"] if q["pkey"] in ans["parts"]], a.shard):
        out = score_path(p["pkey"], a.data_dir)
        if getattr(a, "rerun", False):
            if not out.exists() or json.loads(out.read_text())["scoring_control_ok"]:
                continue
            out = S.rerun_path(out)
        if out.exists():
            continue
        SC.disk_guard()
        rec, used = S.score_row_part(p, ans["parts"][p["pkey"]], ans["parts"], ROW, sha, sd, CB.new_renderer)
        total += used
        P.save(out, rec)
    print(f"DEV-ROW SCORE DONE {a.shard[0]}/{a.shard[1]}: {total} renders")


def g50_itt(draw, ans, answers_sha, score_file):
    """`read_body`'s intent-to-treat G50: `codec_g50`, a refused part read at Cen (`itt_values`), passing-only beside.
    -> (itt {pkey: G50}, passing {pkey: G50}, refused, replaced, control misses)."""
    per, refused, replaced, miss = SC.codec_g50(draw, ans, answers_sha, score_file)
    g = {k: x for k, x in S.itt_values(per, refused).items() if x is not None}
    return g, {k: x for k, x in per.items() if x is not None}, refused, replaced, miss


def cmd_read(a):
    """D_dev (zero renders), once: G50(ld-tuned) - G50(ld-stem) per part on the 23, both intent-to-treat as
    `read_body`, pooled on BKS+panel by `scratch_loudar.bp_rows` -> dev-row/read.json (`D_dev`: the pooled interval;
    its paired_reading; the passing-only read and the per-set rows beside)."""
    m, mm, chosen = require_dev(a.data_dir, KEY_DEV_BUILD, KEY_DEV_ANSWERS)
    require_build(m, a.data_dir)
    S.never_overwrite(read_path(a.data_dir))
    from learn import note_replay as NR
    from learn import pipeline_fix as P

    draw = S.require_draw()
    sd = NR.Stored()
    keys = {p["pkey"] for p in dev_parts(draw)}
    ans = require_answers(m, a.data_dir)
    gt, gt_pass, ref_t, rep_t, miss_t = g50_itt(draw, ans, S.file_sha(answers_path(a.data_dir)),
                                                 lambda k: score_path(k, a.data_dir))
    ans_s = SL.require_answers(mm, COMPARATOR)
    gs, gs_pass, ref_s, _, _ = g50_itt(draw, ans_s, S.file_sha(SL.answers_path(COMPARATOR)),
                                       lambda k: SL.score_path(COMPARATOR, k))
    gt = {k: v for k, v in gt.items() if k in keys}
    gs = {k: v for k, v in gs.items() if k in keys}
    d = d_dev_values(gt, gs)
    rows = {"D_dev": SL.bp_rows(sd, draw, d), "G50_tuned": SL.bp_rows(sd, draw, gt),
            "G50_stem": SL.bp_rows(sd, draw, gs)}
    if ref_t or ref_s:
        rows["passing_only"] = {"D_dev": SL.bp_rows(sd, draw, d_dev_values(gt_pass, gs_pass))}
    iv = (rows["D_dev"] or {}).get("bp")
    out = {"plan": PT.PLAN, "ledger": f"{PT.LEDGER_ID} {KEY_DEV}", "chosen": chosen, "parts": len(d),
           "D_dev": iv, "D_dev_reading": PT.paired_reading(iv), "rows": rows,
           "refused": {"ld-tuned": sorted(PT.tag(k) for k in ref_t), "ld-stem": sorted(PT.tag(k) for k in ref_s)},
           "nonfinite_replaced": sorted(PT.tag(k) for k in rep_t), "scoring_control_misses": len(miss_t),
           "answers_sha256": S.file_sha(answers_path(a.data_dir)),
           "comparator_answers_sha256": S.file_sha(SL.answers_path(COMPARATOR)),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    P.save(read_path(a.data_dir), out)
    print(f"DEV-ROW READ: D_dev {iv} ({(out['D_dev_reading'] or {}).get('reading')}) on {len(d)} parts; then "
          "`prior_tune read`")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    cmds = {"build": cmd_build, "start": cmd_start, "search": cmd_search, "answers": cmd_answers,
            "score": cmd_score, "read": cmd_read}
    for name in cmds:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(PT.DATA))
        if name in ("start", "search", "score"):
            p.add_argument("--shard", type=PT.parse_shard, default=(0, 1))
        if name in ("search", "score"):
            p.add_argument("--rerun", action="store_true")
        if name == "search":
            p.add_argument("--first", type=int, default=None)
    a = ap.parse_args(argv)
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
