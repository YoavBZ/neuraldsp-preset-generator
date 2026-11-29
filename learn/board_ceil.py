"""brd-ceil, the board's ceiling (U5 of `docs/board-plan.md`; ledger `board` `phase_board_ceil`): on every self-built
song, `scratch_search.run_part` unchanged (C2's label search, 200 evaluations, then C1b's rooms and mics stages; about
263 renders a song) from Cen, with the song's true DI as the dry guitar, against the song's true guitar track
(amendment 3: `truth/<tag>`, never a separated stem) with everything outside half A set to zeros, on the true preset's
amp and class. A ceiling may know the amp and is given the true DI; it is never a product candidate. No half-way preset
(amendment 1).

    $MAIN -u -m learn.board_ceil start                          # each song's start reference (2 renders a song)
    $MAIN -u -m learn.board_ceil search --shard 0/1 --first 2   # the first two songs, checked, before the rest
    $MAIN -u -m learn.board_ceil search --shard k/3             # k = 0, 1, 2; `--rerun` reruns a technical refusal once
    $MAIN -m learn.board_ceil answers                           # zero renders: brd-ceil's entry; its hashes printed

- **The start reference** is the exact first evaluation step 1 asks for (`scratch_notes.first_evaluation`, which must
  be run_part's priming `sx1(start)`), in its own fresh primed process through the true DI, judged on half A against
  the blanked truth as run_part judges. `run_part` then refuses a song whose first evaluation is not within
  START_TOL (0.005 in ln) of it (`scratch_search.start_check`).
- **The blank.** The search process is handed the truth with every sample outside half A's window set to zero
  (`scratch_search.blank_plan`), checked on the array before any render (`blank_refusal`).
- **A refused song** is reported with its reason, never dropped: `answers` refuses while any song is refused or a
  technical refusal waits for its one rerun (`scratch_search.with_reruns`).
- **Beside, recorded:** on a crunch song where brd-now's amp is the truth's, whether brd-now's preset equals Cen (the
  search's start), as the plan's section 2 expects.

Working files live under the board root: ceil/start/<tag>.json, ceil/search/<tag>.json (reruns in ceil/search-rerun/),
ceil/answers.json. The pure parts (the part record, the blank's refusal, the gating of `--first`, the answers' report)
are tested in tests/test_board_ceil.py, numpy behind importorskip.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time

from learn import board as BD
from learn import board_build as BB

DRY = "true"                       # the dry guitar: the song's true DI
REF = "truth"                      # the reference: the song's true guitar track (amendment 3)
FIRST = 2                          # `--first 2` runs before the rest
ABOUT = ("the true-DI search preset: C2's label search from Cen through the song's true DI against its true guitar "
         "(half A), on the true preset's amp; a ceiling")


def ceil_dir(root=None):
    return BD._r(root) / "ceil"


def start_path(t, root=None):
    return ceil_dir(root) / "start" / f"{t}.json"


def search_path(t, root=None):
    return ceil_dir(root) / "search" / f"{t}.json"


def answers_path(root=None):
    return ceil_dir(root) / "answers.json"


# --- pure ----------------------------------------------------------------------------------------------------------------

def part_of(t, truth_preset, cen):
    """(Pure.) `run_part`'s part record for one song: half A searched, B held, lag 0 (the truth is a render of the same
    DI), Cen on the truth's amp and class as the start."""
    return {"pkey": t, "amp": truth_preset["amp"], "cls": truth_preset["cls"], "search": BD.SEARCH_HALF,
            "held": BD.HELD_HALF, "lag": 0, "cen": {"select": cen["select"], "settings": dict(cen["settings"])}}


def select_refusal(truth_preset, cen):
    """(Pure.) Cen and the true preset must select the same amp (the search runs on the truth's amp)."""
    if truth_preset["select"] != cen["select"]:
        return f"Cen selects {cen['select']}, the true preset {truth_preset['select']}: not the truth's amp"
    return None


def first_refusal(first_tags, records):
    """(Pure.) The rest waits for `--first`: each first song searched, its start check passed. records: {tag: search
    record or None}. -> why, or None."""
    for t in first_tags:
        r = records.get(t)
        if r is None:
            return f"run `search --first {len(first_tags)}` first: {t} is not searched"
        if "start" in (r.get("refused") or {}):
            return f"{t} refused at its start check ({r['refused']['start']}): look before the rest"
    return None


def answers_report(recs, status, tags):
    """(Pure.) The answers' report: refused songs with their reasons, reruns, fallbacks. -> (report, why not or None)."""
    refused = {t: recs[t]["refused"] for t in tags if "refused" in recs[t]}
    rep = {"songs": len(tags), "refused": refused, "reruns": dict(sorted(status.items())),
           "fallbacks": {t: recs[t].get("fallback") for t in tags if recs[t].get("fallback")},
           "renders": sum(int(recs[t].get("renders") or 0) for t in tags)}
    if refused:
        return rep, (f"{len(refused)} songs refused, each with its reason ({refused}); brd-ceil needs one preset a live "
                     "self-built song: to the orchestrator")
    return rep, None


def now_equals_start(now_doc, cen, truth_preset):
    """(Pure.) Section 2's expectation on a crunch song: brd-now on the truth's amp equals Cen (the search's start).
    -> True / False, or None where it does not apply (a clean song, or brd-now on another amp)."""
    if truth_preset["cls"] != "crunch" or now_doc is None or now_doc["select"] != truth_preset["select"]:
        return None
    return now_doc["select"] == cen["select"] and now_doc["settings"] == cen["settings"]


# --- numpy ----------------------------------------------------------------------------------------------------------------

def blank_truth(truth):
    """The truth with every sample outside half A's search window set to zeros (`scratch_search.blank_plan`)."""
    import numpy as np

    from analysis.aligned import SAMPLE_RATE

    from learn import knob_ceiling as K
    from learn import scratch_search as S

    ref = np.array(truth, np.float64)
    for lo, hi in S.blank_plan(len(ref), BD.SEARCH_HALF, K.R.HALVES, SAMPLE_RATE):
        ref[lo:hi] = 0.0
    return ref


def blank_refusal(ref):
    """Why the array handed to the search is not half A alone, or None: zeros outside the window, sound inside."""
    import numpy as np

    from analysis.aligned import SAMPLE_RATE

    from learn import knob_ceiling as K
    from learn import scratch_search as S

    lo, hi = S.search_window(BD.SEARCH_HALF, K.R.HALVES, SAMPLE_RATE)
    if np.any(ref[:lo]) or np.any(ref[hi:]):
        return "the search's reference holds samples outside half A"
    if not np.any(ref[lo:hi]):
        return "the search's reference is silent on half A"
    return None


def inputs(t, root):
    """One song's search inputs: the part, the true DI (its sha256 the build's), the blanked truth (checked)."""
    import numpy as np

    from learn import scratch_search as S

    parts = BD.song_parts(t, root)
    tp = parts["truth_preset"]
    cen = BD.cen_preset(tp["amp"], tp["cls"])
    why = select_refusal(tp, cen)
    if why:
        raise SystemExit(f"{t}: {why}")
    di32 = np.asarray(parts["di"], np.float32)
    sha = parts["place"]["files"]["truth/di"]
    if S.npy_sha(di32) != sha:
        raise SystemExit(f"{t}: the true DI loaded is not the build's")
    ref = blank_truth(parts["truth"])
    why = blank_refusal(ref)
    if why:
        raise SystemExit(f"{t}: {why}")
    return part_of(t, tp, cen), di32, ref, sha, cen, tp


def start_reference(p, x32, ref_blank, root):
    """The song's start reference (2 renders), written once (`scratch_notes.start_reference`'s rule). -> (value,
    renders used)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import full_controls as F
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import scratch_notes as SN
    from learn import scratch_search as S

    path = start_path(p["pkey"], root)
    sha = S.npy_sha(x32)
    if path.exists():
        rec = json.loads(path.read_text())
        if rec["dry_sha256"] != sha:
            raise SystemExit(f"{path.name}: a start reference for another dry guitar")
        return rec["value"], 0
    xs = SN.first_evaluation(p)
    if xs != LO.tdict(LO.sdict(F.c1a_start(p["cen"]["settings"], p["amp"]))):
        raise SystemExit(f"{p['pkey']}: the first evaluation is not run_part's priming sx1(start)")
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    dj = np.asarray(x32, np.float64)[trim[0]:trim[1]]
    y = np.asarray(AM.fresh_render(CB.new_renderer, x32, p["cen"]["select"], xs, xs), np.float64)[trim[0]:trim[1]]
    v = NR.half_distance(ref_blank, y, dj, p["lag"], p["search"]) if np.isfinite(y).all() else math.inf
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"tag": p["pkey"], "dry": DRY, "ref": REF, "dry_sha256": sha, "value": v,
                                "render_sha256": AM.audio_sha(np.nan_to_num(y)), "renders": 2,
                                "time": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1, default=float) + "\n")
    return v, 2


# --- commands -------------------------------------------------------------------------------------------------------------

def built_tags(board):
    return list(BD.live_tags(board, "built"))


def _mine(tags, shard):
    return BB.mine(tags, shard[0], shard[1], key=lambda t: t)


def cmd_start(args):
    root = BD.board_root(args.data_dir)
    board = BD.load_board(root)
    from learn import local_objective as LO
    from learn import note_replay as NR

    NR.no_separation_beside()
    LO._wait_cap()
    total = 0
    for t in _mine(built_tags(board), args.shard):
        p, x32, ref, _, _, _ = inputs(t, root)
        v, used = start_reference(p, x32, ref, root)
        total += used
        print(f"{t}: start reference {v:.5f} (half A); renders so far {total}", flush=True)
    print(f"BRD-CEIL START DONE: {total} renders", flush=True)


def cmd_search(args):
    """One shard of brd-ceil's searches (renders): the disk guard before every song; each record written once."""
    root = BD.board_root(args.data_dir)
    board = BD.load_board(root)
    from learn import cc_build as CB
    from learn import full_controls_c1b as C
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import scratch_search as S
    from learn import trusted_data as T

    tags = built_tags(board)
    mine = _mine(tags, args.shard)
    if args.first:
        mine = mine[:args.first]
    elif not args.rerun:
        first = sorted(tags)[:FIRST]
        recs = {t: json.loads(search_path(t, root).read_text()) if search_path(t, root).exists() else None
                for t in first}
        why = first_refusal(first, recs)
        if why:
            raise SystemExit(why)
    NR.no_separation_beside()
    lists = C.mic_lists()
    LO._wait_cap()
    total, t0 = 0, time.time()
    for t in mine:
        out = search_path(t, root)
        if args.rerun:
            if not out.exists() or not S.refused_record(json.loads(out.read_text())):
                continue
            out = S.rerun_path(out)
        if out.exists():
            continue
        if PS.free_gb() < T.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {T.DISK_GUARD_GB:.0f} GB")
        p, x32, ref, sha, _, _ = inputs(t, root)
        sref, used = start_reference(p, x32, ref, root)
        out.parent.mkdir(parents=True, exist_ok=True)
        rec = S.search_row_part(p, DRY, REF, x32, ref, CB.new_renderer, lists, out, f"{BD.LEDGER_ID} {BD.KEY}",
                                start_ref=sref, dry_sha256=sha)
        total += rec.get("renders", 0) + used
        if "refused" in rec:
            print(f"{t}: REFUSED {rec['refused']}", flush=True)
        print(f"{t}: {rec.get('renders', 0)} renders; shard total {total} in {time.time() - t0:.0f} s "
              f"({total / max(1, time.time() - t0) * 3600:.0f} an hour)", flush=True)
    print(f"BRD-CEIL SEARCH DONE {args.shard[0]}/{args.shard[1]}: {total} renders in {time.time() - t0:.0f} s",
          flush=True)


def cmd_answers(args):
    """brd-ceil's entry (zero renders): every live self-built song searched, no refusal standing; one preset a song,
    written once through `board.write_entry` (scope built, never a candidate); the report to ceil/answers.json; the
    hashes printed for `phase_board_ceil`."""
    root = BD.board_root(args.data_dir)
    board = BD.load_board(root)
    from learn import scratch_search as S

    tags = built_tags(board)
    miss = [t for t in tags if not search_path(t, root).exists()]
    if miss:
        raise SystemExit(f"{len(miss)} songs not searched: {miss}")
    if answers_path(root).exists():
        raise SystemExit(f"{answers_path(root)} exists: brd-ceil's answers are written once")
    recs, used, status = S.with_reruns(tags, lambda t: search_path(t, root))
    why = S.rerun_refusal(status)
    if why:
        raise SystemExit(why)
    rep, why = answers_report(recs, status, tags)
    if why:
        raise SystemExit(why)
    docs = {t: BD.preset_doc(recs[t]["answer"]["select"], recs[t]["answer"]["settings"]) for t in tags}
    now = None
    if BD.entry_json(BD.NOW, root).exists():
        _, _, now = BD.load_entry(BD.NOW, root)
    beside = {}
    for t in tags:
        tp = BD.song_parts(t, root)["truth_preset"]
        beside[t] = now_equals_start((now or {}).get(t), BD.cen_preset(tp["amp"], tp["cls"]), tp)
    e, sha = BD.write_entry(BD.CEIL, docs, ABOUT, args.commit or BD.head_commit(), "built", False, board, root)
    rep.update({"brd_now_equals_start": beside if now is not None else "brd-now not collected yet",
                "searches": {t: str(used[t]) for t in tags}, "presets_sha256": e["presets_sha256"],
                "entry_sha256": sha, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    answers_path(root).parent.mkdir(parents=True, exist_ok=True)
    answers_path(root).write_text(json.dumps(rep, indent=1, default=str) + "\n")
    print(f"BRD-CEIL ANSWERS: {len(docs)} presets, {rep['renders']} search renders; record in the ledger's "
          f"{BD.KEY_CEIL}: presets_sha256 {e['presets_sha256']}, sha256 {sha} (entry.json)")


def main(argv=None):
    ap =argparse.ArgumentParser(prog="learn.board_ceil", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start")
    p.add_argument("--shard", type=BB.shard, default=(0, 1))
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_start)
    p = sub.add_parser("search")
    p.add_argument("--shard", type=BB.shard, default=(0, 1))
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--rerun", action="store_true")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_search)
    p = sub.add_parser("answers")
    p.add_argument("--commit", default=None)
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_answers)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
