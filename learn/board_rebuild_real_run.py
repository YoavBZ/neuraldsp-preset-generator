"""brd-rebuild on the board's real songs, for the user's own A/B in the plugin (the real-song plan's Phase 2 entry; ledger
`board` `phase_board_rebuild_real_presets`). Not a board read: cardcheck-1 read BRDK-flips by the score, and the user
agreed (2026-12-05) that a C′ real card is unfair, so the user hears these presets directly in the plugin.

    $MAIN -m learn.board_rebuild_real_run plan --data-dir D               # zero renders, once
    $MAIN -u -m learn.board_rebuild_real_run search --shard k/3 --data-dir D   # renders; k = 0, 1, 2
    $MAIN -m learn.board_rebuild_real_run answers --data-dir D            # zero renders: the presets, once
    $MAIN -m learn.board_rebuild_real_run install --data-dir D            # the user's plugin folders (local files)

The entry is brd-rebuild unchanged, on each real song of board version 2:
- **carrier:** fold 2's C′ rebuild of the excerpt's X-LANCE stem, levelled and checked: cardcheck-1's own card
  (`<board root>/cardsets/cprime-xlance/songs/<tag>/`, place.json pinned by cardsets.json; the rebuild equals D0's
  saved fold-2 file exactly);
- **target:** that stem (the sealed excerpt's), blanked outside half A (`board_ceil.blank_truth`);
- **search:** brd-ceil's aligned J0 search, brd-rebuild's staging unchanged (`board_search_run.stage`, the J0 judge on
  the carrier against the blanked stem, lag 0, START_TOL, budget 200, then rooms and mics and EQ);
- **start:** brd-model's sealed preset (its entry.json's sha256 the ledger's), on brd-model's amp.

Files under <data>/board-realread/brd-rebuild/ (written once): plan.json, runs/<tag>/{start,search}.json,
presets/<tag>.json (the board preset) and presets/<tag>.xml (the plugin file: brd-model's sealed XML as the template,
every searched setting applied), answers.json. No title or path goes to git. No numpy or torch at import.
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
from learn import board_cardcheck as K  # noqa: E402
from learn import board_cardcheck_run as KR  # noqa: E402
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import board_search_run as BSR  # noqa: E402

save_once, read_json = R.save_once, R.read_json
KEY = "phase_board_rebuild_real_presets"
ROOT_DIR = "board-realread"              # under the data root (the plan's Phase 2 page root)
SCHEMAS = {"plan": "board-rebuild-real-plan-1", "run": "board-rebuild-real-run-1",
           "answers": "board-rebuild-real-answers-1", "install": "board-rebuild-real-install-1"}
PLUGIN_DIRS = ("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X/User",
               "/Library/Audio/Presets/Neural DSP/Morgan Amps Suite/User")   # X first; the original too (an
#                                                                            original-template file: installing.md)
NAME_EXTRA = {"cd46415907dd": " (Felder outro 1)"}                          # Hotel California's lead, named


def work(data=None):
    return R.data_root(data) / ROOT_DIR / RB.REBUILD


def plan_path(data=None):
    return work(data) / "plan.json"


def run_dir(t, data=None):
    return work(data) / "runs" / t


def search_path(t, data=None):
    return run_dir(t, data) / "search.json"


def start_path(t, data=None):
    return run_dir(t, data) / "start.json"


def preset_out(t, data=None, ext="json"):
    return work(data) / "presets" / f"{t}.{ext}"


def answers_path(data=None):
    return work(data) / "answers.json"


# --- the plan (zero renders) -------------------------------------------------------------------------------------------------

def real_tags(board):
    return sorted(s["tag"] for s in board["songs"] if s["kind"] == "real" and s["status"] == "open")


def model_entry_checked(ctx):
    """brd-model's board entry: its entry.json's sha256 the ledger's seal; every preset by entry.json's sha256.
    -> (entry, {tag: preset doc with its amp})."""
    e, sha, _ = B.load_entry(B.MODEL, ctx.root)
    why = B.entry_seal_refusal(ctx.ledger(), e, sha)
    if why:
        raise SystemExit(why)
    return e, {t: json.loads(B.preset_path(B.MODEL, t, ctx.root).read_text()) for t in e["presets"]}


def do_plan(ctx):
    """plan.json (zero renders), once: per real song the carrier (cardcheck-1's card, its place.json pinned), the
    stem's and carrier's sha256, brd-model's preset (the start, by sha256) and amp. -> (plan, sha256)."""
    from learn import scratch_search as SS

    ctx.code_check()
    out = plan_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the plan is written once")
    cs = KR.cardsets_doc(ctx)
    e, docs = model_entry_checked(ctx)
    croot = K.cardset_root(K.OWN, ctx.data)
    songs = {}
    for t in real_tags(ctx.load_board()):
        cid = KR.card_id(t, K.OWN)
        if not (cs["cards"].get(cid) or {}).get("passes"):
            raise SystemExit(f"{t}: no passing C′ card: stop, for the orchestrator")
        parts = KR.card_parts(t, croot, cs["places"][cid])
        pl = parts["place"]
        if pl["fold"] != K.REAL_FOLD or pl["recipe"] != K.RECIPE_XLANCE:
            raise SystemExit(f"{t}: the card is not fold {K.REAL_FOLD} {K.RECIPE_XLANCE}")
        if pl["sealed"]["stem"] != B.file_sha(B.song_dir(t, ctx.root) / B.SONG_FILES["stem"]):
            raise SystemExit(f"{t}: the card's stem is not the sealed excerpt's")
        d = docs[t]
        songs[t] = {"amp": d["amp"], "select": int(d["select"]), "start_sha256": e["presets"][t],
                    "stem_sha256": SS.npy_sha(parts["stem"]), "carrier_sha256": SS.npy_sha(parts["carrier"]),
                    "place_sha256": cs["places"][cid], "carrier_check": pl["carrier"], "fold": pl["fold"],
                    "rebuild_sha256": pl["rebuild_sha256"]}
    doc = {"schema": SCHEMAS["plan"], "entry": RB.REBUILD, "commit": ctx.commit(), "order": sorted(songs),
           "songs": songs, "cardsets_sha256": B.file_sha(KR.cardsets_json(ctx.data)),
           "search_rule": RB.SEARCH_RULE, "lag": RB.LAG, "half": B.SEARCH_HALF, "budget": SS.BUDGET,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def plan_doc(ctx):
    p = plan_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: run `plan` first")
    doc = json.loads(p.read_text())
    doc["sha256"] = B.file_sha(p)
    return doc


# --- the search (renders) -------------------------------------------------------------------------------------------------------

def song_inputs(ctx, t, plan):
    """One song's search inputs, every hash the plan's: (part, carrier, the stem blanked outside half A, brd-model's
    preset doc, the stem)."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import scratch_search as SS

    sr = plan["songs"][t]
    parts = KR.card_parts(t, K.cardset_root(K.OWN, ctx.data), sr["place_sha256"])
    x32 = np.asarray(parts["carrier"], np.float32)
    stem = np.asarray(parts["stem"], np.float64)
    if SS.npy_sha(x32) != sr["carrier_sha256"] or SS.npy_sha(parts["stem"]) != sr["stem_sha256"]:
        raise SystemExit(f"{t}: the carrier or stem is not the plan's")
    p = B.preset_path(B.MODEL, t, ctx.root)
    if B.file_sha(p) != sr["start_sha256"]:
        raise SystemExit(f"{t}: brd-model's preset is not the plan's start")
    pre = json.loads(p.read_text())
    doc = {**B.preset_doc(int(pre["select"]), pre["settings"]), "amp": pre["amp"]}
    ref = BCE.blank_truth(stem)
    why = BCE.blank_refusal(ref)
    if why:
        raise SystemExit(f"{t}: {why}")
    return {"pkey": t, "amp": sr["amp"], "select": sr["select"]}, x32, ref, doc, stem


def start_reference(ctx, t, plan, part, x32, judge, start, stem):
    """The start's reference render (2 renders, once) with the lag estimate beside (`board_rebuild2_run`'s)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import scratch_search as SS

    path = start_path(t, ctx.data)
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
    if not np.isfinite(y).all():
        raise SystemExit(f"{t}: the start render is not finite: stop")
    v, pk, rsha = judge(y, xs)
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    lag, err = None, None
    try:
        from analysis.aligned import estimate_lag

        lag = int(estimate_lag(np.asarray(stem, np.float64), [y[trim[0]:trim[1]]]))
    except Exception as ex:                       # noqa: BLE001  (beside only)
        err = repr(ex)[:300]
    save_once(path, {"tag": t, "plan_sha256": plan["sha256"], "input_sha256": sha, "value": v, "peak_dbfs": pk,
                     "render_sha256": rsha, "renders": 2, "lag_estimate": lag, "lag_error": err,
                     "lag_flagged": RB.lag_flag(lag), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return v, 2, lag


def search_song(ctx, t, plan):
    """One song's search (`board_rebuild2_run.search_song`'s steps): `board_search_run.stage` with the J0 judge on the
    carrier against the blanked stem, lag 0, START_TOL, budget 200. -> the record, written once."""
    import math

    from learn import scratch_search as SS

    out = search_path(t, ctx.data)
    part, x32, ref, start_doc, stem = song_inputs(ctx, t, plan)
    base = {"schema": SCHEMAS["run"], "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": SS.npy_sha(x32),
            "fold": plan["songs"][t]["fold"], "lag": RB.LAG}
    form, start, bad = BSR.choose_start(start_doc["settings"], part["amp"])
    if form is None:
        rec = {**base, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    sref, used, lag = start_reference(ctx, t, plan, part, x32, judge, start, stem)
    if not (isinstance(sref, (int, float)) and math.isfinite(sref)):
        raise SystemExit(f"{t}: the start's J0 is not finite ({sref}): stop")
    rec = BSR.stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, SS.START_TOL, log=ctx.log,
                    budget=SS.BUDGET)
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad, "start_renders": used, "lag_estimate": lag,
           "lag_flagged": RB.lag_flag(lag)}
    save_once(out, rec)
    return rec


def do_search(ctx, shard=(0, 1)):
    """One shard of the searches (renders); a song with search.json is done. -> renders."""
    plan = plan_doc(ctx)
    ctx.code_check()
    ctx.machine_check()
    total, t0 = 0, time.time()
    for t in R.mine(plan["order"], shard):
        if search_path(t, ctx.data).exists():
            continue
        ctx.disk_guard()
        rec = search_song(ctx, t, plan)
        n = int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
        total += n
        ctx.log(f"{t}: {n} renders; refused {rec.get('refused')}; lag estimate {rec.get('lag_estimate')}"
                f"{' FLAGGED' if rec.get('lag_flagged') else ''}; {time.time() - t0:.0f} s")
    ctx.log(f"SEARCH SHARD {shard[0]}/{shard[1]} DONE: {total} renders in {time.time() - t0:.0f} s")
    return total


# --- the presets (zero renders) -------------------------------------------------------------------------------------------------

def xml_with(template, settings, select, out, name):
    """A plugin preset file: `template` (brd-model's sealed XML, made from the original plugin's factory start) with
    every board setting applied (`scripts/model_preset.write_preset`'s steps) and its name set. -> changes."""
    from format.parser import parse_file
    from format.structured import build, set_parameter
    from format.writer import write_file

    preset = build(parse_file(str(template)))
    amp = preset.by_path.get(("", "selectedAmp"))
    if amp is None or int(float(amp.value)) != int(select):
        raise SystemExit(f"{template.name} plays amp {amp and amp.value}, the answer's {select}")
    changes = []
    for path, value in sorted(settings.items()):
        module, _, key = path.rpartition("/")
        param = preset.by_path.get((module, key))
        if param is None:
            raise SystemExit(f"{path} is not in {template.name}")
        if str(value) != param.value:
            changes.append((path, param.value, str(value)))
            set_parameter(preset, module, key, str(value))
    if name:
        k = next((k for k in ("name", "presetNameProp") if ("", k) in preset.by_path), None)
        if k:
            set_parameter(preset, "", k, str(name))
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise SystemExit(f"{out} exists: never overwritten")
    write_file(str(out), preset.tokens)
    return changes


def do_answers(ctx):
    """brd-rebuild's real presets (zero renders), once: the searched answer per song (brd-model's preset where the
    search refused, named) as a board preset and a plugin XML. -> (report, sha256)."""
    plan = plan_doc(ctx)
    out = answers_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the answers are written once")
    songs, total = {}, 0
    for t in plan["order"]:
        rec = read_json(search_path(t, ctx.data))
        if rec is None:
            raise SystemExit(f"{t}: not searched")
        if rec.get("plan_sha256") != plan["sha256"]:
            raise SystemExit(f"{t}: searched under another plan")
        p = B.preset_path(B.MODEL, t, ctx.root)
        if B.file_sha(p) != plan["songs"][t]["start_sha256"]:
            raise SystemExit(f"{t}: brd-model's preset is not the plan's start")
        pre = json.loads(p.read_text())
        why = R.refusal_reason(rec)
        ans = pre if why else rec["answer"]
        doc = B.preset_doc(int(ans["select"]), ans["settings"])
        on = B.time_effects_on(doc["settings"])
        if on:
            raise SystemExit(f"{t}: time effects on {on}: stop, for the orchestrator")
        jp = preset_out(t, ctx.data)
        if jp.exists():
            raise SystemExit(f"{jp} exists: never overwritten")
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_bytes(B.preset_bytes(doc))
        xp = preset_out(t, ctx.data, "xml")
        changes = xml_with(B.entry_dir(B.MODEL, ctx.root) / "presets" / f"{t}.xml", doc["settings"], doc["select"], xp,
                           None)
        n = int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
        total += n
        songs[t] = {"preset_sha256": B.file_sha(jp), "xml_sha256": B.file_sha(xp), "fallback": why, "renders": n,
                    "start_value": (((rec.get("step1") or {}).get("start")) or {}).get("value"),
                    "final": (rec.get("final_fresh") or {}).get("value"), "lag_estimate": rec.get("lag_estimate"),
                    "lag_flagged": rec.get("lag_flagged"), "moved": R.moved(doc["settings"], pre["settings"]),
                    "xml_changes_from_model": len(changes), "amp": pre["amp"]}
    shas = {t: s["preset_sha256"] for t, s in songs.items()}
    rep = {"schema": SCHEMAS["answers"], "plan_sha256": plan["sha256"], "songs": songs, "renders": total,
           "presets_sha256": hashlib.sha256(json.dumps(shas, sort_keys=True).encode()).hexdigest(),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, rep)
    return rep, B.file_sha(out)


# --- install (the user's plugin folders; local files only) ----------------------------------------------------------------------

def file_name(title, t, which):
    """(Pure.) "<Title> - Rebuild.xml" / "<Title> - Model.xml", Hotel California's lead named."""
    return f"{title}{NAME_EXTRA.get(t, '')} - {which}.xml"


def install_plan(board, dirs=PLUGIN_DIRS):
    """(Pure apart from `exists`.) [(tag, which, folder, file name)] for every real song and both presets."""
    out = []
    for s in sorted((x for x in board["songs"] if x["kind"] == "real" and x["status"] == "open"), key=lambda x: x["tag"]):
        for which in ("Rebuild", "Model"):
            for d in dirs:
                out.append((s["tag"], which, d, file_name(s["title"], s["tag"], which)))
    return out


def do_install(ctx, dirs=PLUGIN_DIRS):
    """Both presets per real song into each plugin user folder, named for the browser; nothing is overwritten (every
    name is checked first, and one taken name refuses the lot). -> {path: sha256}."""
    rep = read_json(answers_path(ctx.data))
    if rep is None:
        raise SystemExit("answers.json is missing: `answers` first")
    board = ctx.load_board()
    todo = install_plan(board, dirs)
    taken = [str(pathlib.Path(d) / n) for _, _, d, n in todo if (pathlib.Path(d) / n).exists()]
    if taken:
        raise SystemExit(f"names taken, nothing written: {taken}")
    for d in sorted({d for _, _, d, _ in todo}):
        if not pathlib.Path(d).is_dir():
            raise SystemExit(f"{d} is not a folder")
    titles = {s["tag"]: s["title"] for s in board["songs"]}
    written = {}
    for t, which, d, n in todo:
        if which == "Rebuild":
            doc = json.loads(preset_out(t, ctx.data).read_text())
            if B.file_sha(preset_out(t, ctx.data)) != rep["songs"][t]["preset_sha256"]:
                raise SystemExit(f"{t}: the preset is not answers.json's")
        else:
            e = json.loads(B.entry_json(B.MODEL, ctx.root).read_text())
            if B.file_sha(B.preset_path(B.MODEL, t, ctx.root)) != e["presets"][t]:
                raise SystemExit(f"{t}: brd-model's preset is not its entry's")
            doc = json.loads(B.preset_path(B.MODEL, t, ctx.root).read_text())
        out = pathlib.Path(d) / n
        xml_with(B.entry_dir(B.MODEL, ctx.root) / "presets" / f"{t}.xml", doc["settings"], doc["select"], out,
                 n.removesuffix(".xml"))
        written[str(out)] = B.file_sha(out)
        ctx.log(f"{titles[t]} {which}: {out}")
    p = work(ctx.data) / "install.json"
    p.write_text(json.dumps({"schema": SCHEMAS["install"], "files": written,
                             "time": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1, ensure_ascii=False) + "\n")
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_rebuild_real_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "search", "answers", "install"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "search":
            p.add_argument("--shard", default="0/1")
    a = ap.parse_args(argv)
    ctx = R.Ctx(a.data_dir)
    if a.cmd == "plan":
        doc, sha = do_plan(ctx)
        print(f"PLAN DONE: {len(doc['songs'])} songs; plan.json sha256 {sha}")
    elif a.cmd == "search":
        k, n = (int(x) for x in a.shard.split("/"))
        do_search(ctx, (k, n))
    elif a.cmd == "answers":
        rep, sha = do_answers(ctx)
        print(f"ANSWERS DONE: {rep['renders']} renders; presets_sha256 {rep['presets_sha256']}; answers.json {sha}")
        for t, s in rep["songs"].items():
            print(f"  {t}: preset {s['preset_sha256']}; fallback {s['fallback']}; moved {s['moved']}; "
                  f"J0 {s['start_value']} -> {s['final']}")
    else:
        for path, sha in do_install(ctx).items():
            print(f"{sha}  {path}")


if __name__ == "__main__":
    main()
