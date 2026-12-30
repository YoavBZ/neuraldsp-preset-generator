"""T-C's census (C1; the next-tracks plan's C1 as amended; ledger `board` `phase_board_realamp`, sealed as
`phase_board_realamp_census`). Zero renders, zero downloads, CPU only.

    $MAIN -m learn.board_realamp_run census --data-dir ~/ndsp-presets [--workers 4]
    $MAIN -m learn.board_realamp_run seal --data-dir ~/ndsp-presets      # the ledger row (hashes and counts only)

Reads the stored catalogues and crop records (the label table, held-out sets 1 to 3, sets 4 and 5), the session audio
on disk (frame powers only, cached under <data>/board-realamp/census-cache), D0's K3 folds, C3r's training rows
(brd-model's) and the sealed lists; writes <data>/board-realamp/census.json once. Rules: `learn/board_realamp.py`.
census.json stays private (titles, bands, paths); the ledger gets its sha256 and counts.

C2 (the next-tracks plan's C2 as amended; declared as `phase_board_realamp_c2`): intake, build, scope, the entries'
steps, the cards, the page and the read brda-1. Each step refuses until the one before it is sealed on origin/board:

    $MAIN -m learn.board_realamp_run intake --data-dir D [--tier set45] [--allow-released]  # zero renders; seal _intake
    $MAIN -m learn.board_realamp_run build --data-dir D          # zero renders (CPU): the Songs; seal _build
    $MAIN -m learn.board_realamp_run scope --data-dir D          # the Song-only page; then scope-answers --answers F,
                                                                 # seal _scope
    $MAIN -u -m learn.board_realamp_run separate --data-dir D    # X-LANCE (MSST venv, MPS), never beside renders
    $MAIN -u -m learn.board_realamp_run model --data-dir D       # brd-model by the product path (6 renders a song)
    $MAIN -m learn.board_realamp_run models --data-dir D         # zero renders; seal _models
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_realamp_run rebuild-di --data-dir D   # C′ by the song's fold, CPU
    $MAIN -m learn.board_realamp_run carriers --data-dir D       # the board's carrier rule; zero renders
    $MAIN -m learn.board_realamp_run plan --data-dir D           # zero renders; seal _plan
    $MAIN -u -m learn.board_realamp_run search --first 2 --data-dir D; then search --shard k/3  (k = 0, 1, 2)
    $MAIN -m learn.board_realamp_run answers --data-dir D        # zero renders; seal _entry
    $MAIN -u -m learn.board_realamp_run render --shard k/3 --data-dir D   # the cards: 2 renders a song and entry
    $MAIN -m learn.board_realamp_run score --data-dir D; page --data-dir D (seal phase_board_read_brda-1);
    read --answers F --data-dir D; outcome --data-dir D"""

import argparse
import hashlib
import json
import os
import pathlib
import time

from learn import board as B
from learn import board_realamp as RA
from learn import board_rebuild as RB
from learn import carrier_placement as CP

REPO = B.REPO
ROOT_DIR = "board-realamp"
CENSUS = "census.json"
CACHE_DIR = "census-cache"
SCHEMA = "board-realamp-census-1"
LABEL_PARTS = REPO / "docs" / "label-table-parts.json"
SETS_DOCS = {3: REPO / "docs" / "validation-set3.json", 4: REPO / "docs" / "validation-set4.json",
             5: REPO / "docs" / "validation-set5.json"}
CATALOGUE_12 = REPO / "docs" / "validation-datasets.json"
CONFIRM_PREP = "references/validation-crops-confirm/prep.json"      # held-out sets 1 and 2: the kept parts
DATASET_ROOTS = ("references/datasets", "references/datasets-set3", "references/datasets-set4",
                 "references/datasets-set5")
K3 = "board-rebuild/d0/k3.json"
CTL = "learn/direc-sep/models-ctl-f{f}"
FIT_LOG = "learn/direc-sep/fit-ctl-f{f}.log"
LENDER_DRAWS = ("board-screen/draw.json", "board-clean3/draw.json")
R1_EXTRA_TITLES = ("Autumn Leaves",)    # the cardcheck real song outside board version 2


def root(data=None):
    return pathlib.Path(data or B.DATA).expanduser() / ROOT_DIR


def census_path(data=None):
    return root(data) / CENSUS


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


# --- the parts -------------------------------------------------------------------------------------------------------

def _set_parts(n):
    d = json.loads(SETS_DOCS[n].read_text())
    ps = d["parts"]
    return d, (list(ps.values()) if isinstance(ps, dict) else ps)


def gather(data):
    """Every candidate part of the three tiers, from the stored catalogues and crop records. -> [part]."""
    data = pathlib.Path(data).expanduser()
    out = []
    lab = json.loads(LABEL_PARTS.read_text())["parts"]
    for k, v in sorted(lab.items()):
        out.append({"id": k, "tier": "label", "set": v["set"], "band": v["band"], "cls": v["gain_class"],
                    "same_take": True, "same_take_from": "the label table: a waveform-passing DI/amp pair",
                    "lag": {"judge_lag_samples": v.get("judge_lag")}, "crop": v["crop"], "report_only": False})
    prep = json.loads((data / CONFIRM_PREP).read_text())
    for k, v in sorted(prep.items()):
        out.append({"id": k, "tier": "held13", "set": v["set"], "band": v["band"], "cls": v["gain_class"],
                    "same_take": bool(v["waveform_pass"]), "same_take_from": "the set-4 confirmation's waveform test",
                    "lag": {"lag_samples": v.get("lag_samples"), "judge_lag_samples": v.get("judge_lag_samples")},
                    "crop": v["crop"], "report_only": False})
    for n in (3, 4, 5):
        d, ps = _set_parts(n)
        croot = pathlib.Path(os.path.expanduser(d["crops_root"]))
        for p in ps:
            if n == 3 and p.get("split") != "held_out":
                continue                                     # set 3's development parts are the label table's
            out.append({"id": p["slug"], "tier": "held13" if n == 3 else "set45", "set": n, "band": p["band"],
                        "cls": p["gain_class"], "same_take": p.get("pairing_test") in ("waveform", "envelope+waveform"),
                        "same_take_from": f"set {n}'s {p.get('pairing_test')} test (a kept part)",
                        "lag": {"lag_samples": p.get("lag_samples"), "judge_lag_samples": p.get("judge_lag_samples")},
                        "crop": str(croot / p["slug"]), "report_only": p.get("scope") == "report_only"})
    for p in out:
        rec = json.loads((pathlib.Path(p["crop"]) / "record.json").read_text())
        p["record_sha256"] = sha_file(pathlib.Path(p["crop"]) / "record.json")
        p["source"] = rec["source"]
        p["title"] = rec["song"]
        p["part"] = rec["part"]
        p["genre"] = rec.get("genre")
        verified = rec.get("verified_source_sha256") or {}
        di = (rec.get("pairing") or {}).get("di") or next(iter(verified), None)
        vocals = set(rec.get("vocal_tracks") or [])
        p["no_mix"] = bool(rec.get("mix_absent")) or not [m for m in rec.get("included_mix_tracks") or []
                                                           if m not in vocals]
        p["files"] = {"di": di, "amps": list(rec.get("removed_own_amp_tracks") or []),
                      "vocals": list(rec.get("vocal_tracks") or []),
                      "mix": list(rec.get("included_mix_tracks") or []), "verified": verified}
    return out


def wav_index(data):
    """{file name lower-cased: [paths]} of every WAV or FLAC under the dataset roots (names only are read)."""
    idx = {}
    for r in DATASET_ROOTS:
        base = pathlib.Path(data).expanduser() / r
        for dp, _, fs in os.walk(base):
            for f in fs:
                if f.lower().endswith((".wav", ".flac")):
                    idx.setdefault(f.lower(), []).append(os.path.join(dp, f))
    return idx


def resolve(p, idx, hashes):
    """The part's session folder, found by its DI's relative path and checked by the crop record's sha256 of the DI
    and of its own amp tracks. Sets p["session_dir"], p["files_ok"], p["file_sha256"]."""
    rel = p["files"]["di"]
    p["session_dir"], p["files_ok"], p["file_sha256"] = None, False, {}
    if not rel:
        p["files_why"] = "no DI named"
        return
    want = p["files"]["verified"].get(rel)
    cands = [c for c in idx.get(rel.rsplit("/", 1)[-1].lower(), []) if c.replace("\\", "/").endswith("/" + rel)]
    for c in sorted(cands):
        h = hashes.get(c) or sha_file(c)
        hashes[c] = h
        if want is None or h == want:
            p["session_dir"] = c[: -len(rel)].rstrip("/")
            p["file_sha256"]["di"] = h
            break
    if p["session_dir"] is None:
        p["files_why"] = f"the DI is not on disk with its recorded sha256 ({len(cands)} candidates)"
        return
    bad = []
    for a in p["files"]["amps"]:
        f = os.path.join(p["session_dir"], a)
        if not os.path.exists(f):
            bad.append(a)
            continue
        h = hashes.get(f) or sha_file(f)
        hashes[f] = h
        p["file_sha256"][a] = h
        if p["files"]["verified"].get(a) not in (None, h):
            bad.append(a)
    missing = [v for v in p["files"]["vocals"] + p["files"]["mix"]
               if not os.path.exists(os.path.join(p["session_dir"], v))]
    p["files_ok"] = not bad and not missing and bool(p["files"]["amps"])
    if not p["files_ok"]:
        p["files_why"] = f"amp tracks off their record: {bad}; missing tracks: {missing[:3]}"


# --- frame powers (cached) -------------------------------------------------------------------------------------------

def _power_job(args):
    path, out = args
    import numpy as np
    import soundfile as sf

    if os.path.exists(out):
        return path, out
    info = sf.info(path)
    fr = int(round(RA.FRAME_S * info.samplerate))
    pw = []
    for block in sf.blocks(path, blocksize=fr * 600, dtype="float32", always_2d=True):
        x = block.mean(axis=1)
        k = len(x) // fr
        if k:
            pw.append((x[: k * fr].reshape(k, fr).astype(np.float64) ** 2).mean(axis=1))
    arr = np.concatenate(pw) if pw else np.zeros(0)
    tmp = out + ".tmp.npy"
    np.save(tmp, arr.astype(np.float64))
    os.replace(tmp, out)
    return path, out


def frame_powers(paths, cache, workers):
    """{path: 100-ms frame powers} for every path, computed once (CPU workers) and cached by path, size and mtime."""
    import numpy as np
    from concurrent.futures import ProcessPoolExecutor

    cache.mkdir(parents=True, exist_ok=True)
    jobs = []
    for p in sorted(set(paths)):
        st = os.stat(p)
        key = hashlib.sha1(f"{p}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()
        jobs.append((p, str(cache / f"{key}.npy")))
    todo = [j for j in jobs if not os.path.exists(j[1])]
    if todo:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for i, _ in enumerate(ex.map(_power_job, todo, chunksize=4), 1):
                if i % 200 == 0:
                    print(f"  frame powers: {i}/{len(todo)}", flush=True)
    return {p: np.load(o) for p, o in jobs}


# --- seen_by, sealed lists, folds ------------------------------------------------------------------------------------

REAL_AMP_SETS = ("bks", "panel")       # C3r's units whose labels come from a real amp or reamp track of their DI


def brd_model_rows():
    """brd-model's training rows (C3r-all, the full run, `board.MODEL_INPUT_LUFS`' run): the DI keys of units labelled
    from a real amp or reamp track of that DI (bks, panel: "a label of its take"), the DI keys of the others (a capture
    or GOAT row through that DI: seen, not its take) and the session tokens of all."""
    from learn import full_controls_c3r as R

    st = R.state()
    tr = R.split(st["entries"], None, False, "all")[0]
    take, other = set(), set()
    for e in tr:
        for i in e["ids"]:
            if i[0] == "di":
                (take if e.get("set") in REAL_AMP_SETS else other).add(i[1])
    return {"take": {RA.di_key(d) for d in take}, "other": {RA.di_key(d) for d in other},
            "sessions": {RA.session_token(d) for d in take | other},
            "run": f"C3r-all (k None, arm all): {len(tr)} training entries; real-amp label sets {list(REAL_AMP_SETS)}",
            "state_sha256": st["sha256"]}


def released_why(p):
    """`cc_pool.refuse_test` on the part's band, session folder, crop and id: the user's rule of 2026-10-28 (released
    into training: never a test again, nor any material of their bands). -> the refusal, or None."""
    from learn import cc_pool as CC

    for x in (p["band"], p.get("session_dir") or "", os.path.basename(str(p["crop"])), p["id"]):
        if not x:
            continue
        try:
            CC.refuse_test(x)
        except ValueError as e:
            return str(e)
    return None


def sealed_lists(data):
    """The board's sealed lists in matching form (as `board.inventory` builds them)."""
    from learn import full_controls_c3r as R
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    pf = P.out_dir()
    plan = json.loads((pf / "ladder" / "ear" / "plan.json").read_text())
    sit2 = {p["unit"] for p in plan["sittings"]["2"]}
    units = {u["unit"]: u for u in R.read_units(R.state())}
    sit2_dis = {RA.di_key(units[u]["prt"]["di"]) for u in sit2 if u in units and units[u]["prt"].get("di")}
    fdraw = json.loads((pf / "fs" / "fresh" / "draw.json").read_text())
    funits = json.loads((pf / "fs" / "fresh" / "units.json").read_text())
    fresh = set(fdraw["rule"]["files"]) | set(fdraw.get("di_files") or []) | \
        {p["di"] for p in fdraw.get("parts") or [] if p.get("di")} | {u["di"] for u in funits["units"].values()}
    inv = json.loads(PS.INVENTORY.read_text())
    board = json.loads(B.board_json(B.board_root(data)).read_text())
    titles = {RA.norm(s.get("title")) for s in board["songs"] if s["kind"] == "real"} | \
        {RA.norm(t) for t in R1_EXTRA_TITLES}
    return {"V-real": set(P.VREAL_BANDS), "NS": {"bands": {"Adam Buckley", "The Maybe Next Years"},
                                                  "sessions": {RA.session_token(s) for s in P.NS_SESSIONS}},
            "reserve": {RA.di_key(d) for d in PS.stage_f_dis(inv)}, "route-3 fresh draw": {RA.di_key(d) for d in fresh},
            "ladder-ear sitting 2": sit2_dis, "R1": titles,
            "sizes": {"V-real": len(P.VREAL_BANDS), "reserve": len(PS.stage_f_dis(inv)), "route-3 fresh draw":
                      len(fresh), "ladder-ear sitting 2": len(sit2), "R1": len(titles)}}


def lender_sessions(data):
    """The session tokens of every built song's lender (the board, the screen and page 3's draws)."""
    data = pathlib.Path(data).expanduser()
    out = set()
    b = B.board_json(B.board_root(data))
    if b.exists():
        out |= {RA.session_token((s.get("seen_by") or {}).get("lender_session") or "")
                for s in json.loads(b.read_text())["songs"] if s["kind"] == "built"}
    for d in LENDER_DRAWS:
        p = data / d
        if p.exists():
            out |= {RA.session_token((s.get("lender") or {}).get("session") or "")
                    for s in json.loads(p.read_text()).get("songs") or []}
    return {t for t in out if t}


def held_out_uses():
    """[(test id, set number or None, all its parts?, [normalised session names])] over the validation catalogues'
    held_out_uses that were tests (the release into training is not a test use)."""
    out = []
    for n, d in [(None, CATALOGUE_12)] + list(SETS_DOCS.items()):
        for u in json.loads(d.read_text()).get("held_out_uses") or []:
            if "released" in str(u.get("kind") or ""):
                continue
            names = set()
            for k in ("sessions", "scored_sessions", "heard", "parts"):
                v = u.get(k)
                if isinstance(v, list):
                    names |= {RA.norm(str(s).split("/")[1] if "/" in str(s) else s) for s in v}
            whole = any(isinstance(u.get(k), str) and "all" in u.get(k) for k in ("sessions", "parts"))
            out.append((u.get("test_id"), n, whole, sorted(x for x in names if len(x) >= 4)))
    return out


def uses_of(p, uses):
    """The earlier held-out test uses that name a part's session or song (or all of its set's parts)."""
    t, s = RA.norm(p["title"]), p["session"]
    return sorted({tid for tid, n, whole, names in uses
                   if (whole and n == p["set"]) or any(x == t or x == s or (len(x) >= 6 and x in s) for x in names)})


def fold_evidence(data):
    """Amendment 6: the pinned nets' sha256 on disk, and the fit records' check that no ctl-stage checkpoint was
    chosen on its own held-out bands (the separator-validation and library bands per fold), with the log lines."""
    data = pathlib.Path(data).expanduser()
    k3 = json.loads((data / K3).read_text())
    band_of_part = {k: v["band"] for k, v in k3["parts"].items()}
    lab = json.loads(LABEL_PARTS.read_text())["parts"]
    band_of_part.update({k: v["band"] for k, v in lab.items()})
    configs, out = {}, {"folds": {}}
    for f in (0, 1, 2, 3):
        c = json.loads((data / CTL.format(f=f) / "config.json").read_text())
        sep = c.get("sep") or {}
        configs[f] = {"sep": {kind: [{"band": band_of_part.get(e.split("|")[0], "?")} for e in sep.get(kind) or []]
                              for kind in ("train", "val")}}
        log = (data / FIT_LOG.format(f=f)).read_text().splitlines()
        net = data / CTL.format(f=f) / f"fold{f}.pt"
        best = data / CTL.format(f=f) / f"fold{f}-best.pt"
        out["folds"][str(f)] = {
            "net_sha256": sha_file(net), "pinned": RB.pinned_net(f), "equals_best": sha_file(net) == sha_file(best),
            "sep_val_bands": sorted({e["band"] for e in configs[f]["sep"]["val"]}),
            "own_fold_bands": sorted(b for b, x in k3["fold_of_band"].items() if x == f),
            "resume": os.path.basename(os.path.dirname(c.get("resume") or "")) + "/" + os.path.basename(
                c.get("resume") or ""),
            "log": [ln for ln in log if "separator validation on" in ln or "final =" in ln or "stopped at" in ln]}
    out["problems"] = RA.fold_record_problems(configs, k3["fold_of_band"])
    out["pinned_match"] = all(v["net_sha256"] == v["pinned"] for v in out["folds"].values())
    out["base"] = ("the C′ base nets (models-cprime-f*) ran a fixed schedule (5,150 then 23,100 steps; "
                   "docs/cprime-folds-results.md) and saved their last weights: `direc.fit` picks a best checkpoint "
                   "only with a separator validation, which the base runs had none of")
    out["ctl"] = ("the ctl stage scored only the separator-validation bands, never its own fold's (`direc.fit` asserts "
                  "it), and chose step 0, its start, on every fold")
    return out, k3


# --- the census ------------------------------------------------------------------------------------------------------

def census(data, workers=4, log=print):
    """The census body (writes nothing)."""
    t0 = time.time()
    from learn import fresh_world as FW

    data = pathlib.Path(data).expanduser()
    parts = gather(data)
    log(f"parts: {len(parts)} ({ {t: sum(p['tier'] == t for p in parts) for t in RA.TIERS} })")
    folds_ev, k3 = fold_evidence(data)
    lists = sealed_lists(data)
    bm = brd_model_rows()
    lenders = lender_sessions(data)
    uses = held_out_uses()
    idx = wav_index(data)
    hashes = {}
    log("resolving every part's session folder and hashing its DI and amp tracks")
    for p in parts:
        resolve(p, idx, hashes)
    for p in parts:
        full = os.path.join(p["session_dir"], p["files"]["di"]) if p["session_dir"] else (p["files"]["di"] or "")
        sess = RA.session_token(full) or RA.norm(p["title"])
        p["session"] = sess
        p["di_key"] = [sess, str(p["files"]["di"] or "").rsplit("/", 1)[-1].lower()]
        p["sealed"] = RA.sealed_hits(p, lists)
        p["released"] = released_why(p)
        p["band_out"] = p["band"] in B.OUT_BANDS
        p["metal"] = p["band"] in FW.METAL_BANDS or "metal" in str(p.get("genre") or "").lower()
        p["left_out"] = RA.LEFT_OUT.get(sess)
        p["folds"] = RA.leak_free_folds(p["band"], k3["fold_of_band"])
        p["fold_group"] = RA.fold_group(p["folds"])
        p["brd_model_take"] = tuple(p["di_key"]) in bm["take"]
        p["seen_by"] = {"brd_model": ("a label of this take" if p["brd_model_take"] else
                                      "its DI, through a capture or another amp" if tuple(p["di_key"]) in bm["other"]
                                      else "its session's other parts" if sess in bm["sessions"] else None),
                        "separator": ("its source is a re-host of RawStems, X-LANCE's training data"
                                      if p["source"] == "hf-rawstems" else
                                      "unknown (X-LANCE trained on MoisesDB and RawStems; RawStems re-hosts "
                                      "Cambridge-MT sessions; membership not listed)"),
                        "board_lender_session": sess in lenders,
                        "held_out_test_uses": uses_of(p, uses),
                        "label_table": p["tier"] == "label",
                        "cprime_training_band": p["band"] in k3["fold_of_band"]}
        p["windows"] = None
    pre = [p for p in parts if not RA.verdict({**p, "released": None, "files_ok": True,
                                                "windows": {"di_active": [1], "silent": [1]}})]
    log(f"parts through the non-audio rules (the released ones too, for the count beside): {len(pre)}")
    need = set()
    for p in pre:
        if p["files_ok"]:
            sd = p["session_dir"]
            need |= {os.path.join(sd, f) for f in [p["files"]["di"]] + p["files"]["vocals"] + p["files"]["mix"]
                     + p["files"]["amps"]}
    log(f"frame powers for {len(need)} files ({workers} CPU workers)")
    pw = frame_powers(need, root(data) / CACHE_DIR, workers)
    for p in pre:
        if not p["files_ok"]:
            continue
        sd = p["session_dir"]
        dpw = pw[os.path.join(sd, p["files"]["di"])]
        fit = RA.fit_to(len(dpw))                      # short stems zero-padded, long ones cut (the crops' policy)
        voc = [RA.frame_db(fit(pw[os.path.join(sd, v)])) for v in p["files"]["vocals"]]
        band_files = [os.path.join(sd, m) for m in p["files"]["mix"] if m not in set(p["files"]["vocals"])]
        band = RA.frame_db(sum(fit(pw[f]) for f in band_files))
        w = RA.windows(RA.frame_db(dpw), voc, band)
        p["windows"] = {"di_active": len(w["di_active"]), "silent": len(w["silent"]),
                        "picked_s": RA.pick_window(w["silent"]), "picked_if_vocals_left_to_ear_s":
                        RA.pick_window(w["di_active"]), "frames": w["frames"], "vocal_tracks": len(voc)}
        p["bleed_db"] = RA.session_bleed_db(sum(fit(pw[os.path.join(sd, a)]) for a in p["files"]["amps"]), dpw)
    for p in parts:
        p["reasons"] = RA.verdict(p)
    kept_with = set(RA.cap_sessions([p for p in parts if not p["reasons"]])[0])
    for p in parts:
        p["kept"] = p["id"] in kept_with
    counts = RA.count_rows(parts, True)
    counts_old = RA.count_rows(parts, False)
    ear = [{**p, "windows": {**(p["windows"] or {}), "silent": (p["windows"] or {}).get("di_active")}}
           if p.get("windows") else p for p in parts]
    counts_ear = RA.count_rows(ear, True)
    counts_rel = RA.count_rows([{**p, "released": None} for p in parts], True)
    power ={s: B.census_power({c: row["by_class"][c] for c in RA.CLASSES}) for s, row in counts.items()}
    power_old = {s: B.census_power({c: row["by_class"][c] for c in RA.CLASSES}) for s, row in counts_old.items()}
    power_fold2 = {s: B.census_power({c: row["fold2_only_row"][c] for c in RA.CLASSES}) for s, row in counts.items()}
    power_ear = {s: B.census_power({c: row["by_class"][c] for c in RA.CLASSES}) for s, row in counts_ear.items()}
    power_rel = {s: B.census_power({c: row["by_class"][c] for c in RA.CLASSES}) for s, row in counts_rel.items()}
    body = {"schema": SCHEMA, "date": time.strftime("%Y-%m-%d"), "commit": B.head_commit(),
            "rules": {"tiers": RA.TIER_WORDS, "vocal": RA.VOCAL_RULE, "reasons": list(RA.REASONS),
                      "group_max": B.GROUP_MAX, "left_out": RA.LEFT_OUT, "free_sources": list(RA.FREE_SOURCES)},
            "sealed_list_sizes": lists["sizes"], "brd_model": {k: bm[k] for k in ("run", "state_sha256")},
            "fold_evidence": folds_ev,
            "counts": counts, "counts_without_folds_1_3": counts_old,
            "counts_if_vocals_left_to_the_scope_page": counts_ear,
            "counts_if_released_bands_were_allowed": counts_rel,
            "by_tier": RA.by_tier(parts), "reasons": RA.reason_counts(parts),
            "sealed_overlap_of_counted": sum(bool(p["sealed"]) for p in parts if p["kept"]),
            "power": power, "power_without_folds_1_3": power_old, "power_fold2_only_row": power_fold2,
            "power_if_vocals_left_to_the_scope_page": power_ear,
            "power_if_released_bands_were_allowed": power_rel,
            "parts": [_public_part(p) for p in sorted(parts, key=lambda x: (RA.TIERS.index(x["tier"]), x["id"]))],
            "renders": 0, "downloads": 0, "runtime_s": round(time.time() - t0, 1)}
    return body


PUBLIC_DROP = ("files", "crop", "session_dir")


def _public_part(p):
    """A part's census row (private file: titles and bands are kept; paths are reduced to names and hashes)."""
    out = {k: v for k, v in p.items() if k not in PUBLIC_DROP}
    out["files"] = {"di": p["files"]["di"], "amps": p["files"]["amps"], "vocals": len(p["files"]["vocals"]),
                    "mix_tracks": len(p["files"]["mix"])}
    out["crop"] = os.path.basename(str(p["crop"]))
    return out


# --- the seal --------------------------------------------------------------------------------------------------------

def seal_row(body, sha):
    """phase_board_realamp_census's row: hashes and counts only (no title, band or path)."""
    def classes(rows):
        return {s: r["by_class"] for s, r in rows.items()}

    ev = body["fold_evidence"]
    return {"sha256": sha, "sealed": f"{body['date']}; zero renders, zero downloads",
            "commit": body["commit"][:12], "schema": body["schema"],
            "counts": classes(body["counts"]), "counts_by_fold": {s: r["by_class_fold"]
                                                                  for s, r in body["counts"].items()},
            "fold2_only_row": {s: r["fold2_only_row"] for s, r in body["counts"].items()},
            "sessions_bands": {s: [r["sessions"], r["bands"]] for s, r in body["counts"].items()},
            "counts_without_folds_1_3": classes(body["counts_without_folds_1_3"]),
            "counts_if_vocals_left_to_the_scope_page": classes(body["counts_if_vocals_left_to_the_scope_page"]),
            "counts_if_released_bands_were_allowed": classes(body["counts_if_released_bands_were_allowed"]),
            "by_tier": body["by_tier"],
            "power": {s: {c: v["power"] for c, v in r.items()} for s, r in body["power"].items()},
            "power_without_folds_1_3": {s: {c: v["power"] for c, v in r.items()}
                                        for s, r in body["power_without_folds_1_3"].items()},
            "power_fold2_only_row": {s: {c: v["power"] for c, v in r.items()}
                                     for s, r in body["power_fold2_only_row"].items()},
            **{k: {s: {c: v["power"] for c, v in r.items()} for s, r in body[k].items()}
               for k in ("power_if_vocals_left_to_the_scope_page", "power_if_released_bands_were_allowed")},
            "power_notes": {s: {c: v["note"] for c, v in r.items()} for s, r in body["power"].items()},
            "reasons_first": {t: r["first"] for t, r in body["reasons"].items()},
            "parts": {t: r["parts"] for t, r in body["reasons"].items()},
            "sealed_overlap_of_counted": body["sealed_overlap_of_counted"],
            "fold_record_check": {"problems": ev["problems"], "pinned_nets_match": ev["pinned_match"],
                                  "nets_real_sha256": {str(k): v for k, v in RB.NETS_REAL.items()},
                                  "re_eq": RB.NETS_REAL_REEQ},
            "set45": "counted in its own tier, unspent: the user's yes first",
            "runtime_s": body["runtime_s"], "renders": 0, "downloads": 0}


def cmd_census(args):
    p = census_path(args.data_dir)
    if p.exists():
        raise SystemExit(f"{p} exists: the census is written once (move it aside to redo)")
    body = census(args.data_dir, args.workers)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(body, indent=1, ensure_ascii=False, default=str) + "\n")
    print(f"CENSUS {p.name}: sha256 {B.file_sha(p)}; {body['runtime_s']} s")
    for s, r in body["counts"].items():
        print(f"  {s:<14} {r['by_class']}  fold groups {r['by_class_fold']}  sessions {r['sessions']}")
    print(json.dumps(seal_row(body, B.file_sha(p)), indent=1))


def cmd_seal(args):
    p = census_path(args.data_dir)
    body = json.loads(p.read_text())
    print(json.dumps({B.KEY_REALAMP_CENSUS: seal_row(body, B.file_sha(p))}, indent=1))


# === C2: intake, build, scope, the entries' steps, the cards, the page and the read brda-1 ============================
# The rules: `learn/board_realamp.py` (SONG_RULE, CARD_RULE, READ_RULE; `phase_board_realamp_c2`). Every file lives under
# <data>/board-realamp/ (the screen's layout): intake.json, songs/<tag>/, truth/<tag>/, build.json, scope/, screen/<tag>/
# model/, models.json, work/ (rebuild.json, di/, carriers.json, carriers/, plan.json, runs/<tag>/, answers.json,
# stop.json), entries/<name>/; the page, its key and read.json under <board root>/reads/brda-1/ (the board's
# reads.jsonl). No numpy or torch at import.

SCHEMAS_C2 = {"intake": "board-realamp-intake-1", "place": "board-realamp-place-1", "build": "board-realamp-build-1",
              "scope": "board-realamp-scope-1", "models": "board-realamp-models-1", "rebuild": "board-realamp-di-1",
              "carriers": "board-realamp-carriers-1", "plan": "board-realamp-plan-1", "run": "board-realamp-run-1",
              "stop": "board-realamp-stop-1", "clip": "board-realamp-clip-1", "score": "board-realamp-score-1",
              "read": "board-realamp-read-1"}
MANIFEST = "references/datasets-board-amp/manifest.json"     # downloads (top-up only, each named to the user first)
ABOUT = {B.MODEL: "brd-model on the real-amp songs (brda-1): the product's model path at 0.7.130 (product_path answers, "
                  "render, pick) on the Song alone",
         B.REBUILD: "brd-rebuild on the real-amp clean songs (brda-1): the Song's X-LANCE stem rebuilt by the song's "
                    "leak-free C′ fold, searched as brd-rebuild from brd-model's preset; a fallback keeps brd-model's",
         B.SPLIT: "brd-split on the real-amp crunch songs (brda-1): unit B1's search through the same carrier"}
FIRST = 2


def intake_path(data=None):
    return root(data) / "intake.json"


def build_path(data=None):
    return root(data) / "build.json"


def scope_root(data=None):
    return root(data) / "scope"


def model_dir(t, data=None):
    return root(data) / "screen" / t / "model"


def models_path(data=None):
    return root(data) / "models.json"


def work_root(data=None):
    return root(data) / "work"


def clip_record(name, t, data=None):
    return B.clip_paths(name, t, root(data))


def render_path_now(renderer=None):
    """A renderer's render path (`board_realamp.renderer_path`); with no renderer, this code's `board.RENDER_PATH`
    (labels only: every render step records the path of the renderer it opened, under the gate)."""
    return RA.renderer_path(renderer) if renderer is not None else B.render_path_id(B.RENDER_PATH)


class PathGate:
    """A renderer factory under brda-1's render-path decision (the C2 review's amendment 1): each renderer it opens
    must report the decided path, checked before its first render (a mismatch closes it and refuses); the paths seen
    are kept for the records."""

    def __init__(self, make, want):
        self.make, self.want, self.seen, self.opened = make, want, set(), 0

    def __call__(self):
        rr = self.make()
        got = RA.renderer_path(rr)
        why = RA.path_refusal(got, self.want)
        if why:
            try:
                rr.close()
            finally:
                raise SystemExit(why)
        self.seen.add(got)
        self.opened += 1
        return rr

    def path(self):
        """The one path every renderer reported (refuses none or several)."""
        if len(self.seen) != 1:
            raise SystemExit(f"the renderers reported {sorted(self.seen)}: one path expected")
        return next(iter(self.seen))


def require_path(ctx):
    """The decided render path on origin/board, or refuse (no render step runs without it)."""
    want, why = RA.decided_path(ctx.ledger())
    if why:
        raise SystemExit(why)
    return want


class RealampPage:
    """brda-1's adapter for `board_rebuild2_run`'s helpers (`song_inputs`, `start_reference`, the stop and the plan's
    seal): its keys, schemas, roots and stop."""
    READ, KEY, KEY_PLAN, KEY_STOP, KEY_ENTRY = B.READ_REALAMP, B.KEY_REALAMP, RA.KEY_PLAN, RA.KEY_STOP, RA.KEY_ENTRY
    KEY_READ, KEY_READ_OUT = RA.KEY_READ, RA.KEY_READ_OUT
    SCHEMAS, STOP_REASONS = SCHEMAS_C2, RA.STOP_REASONS
    screen_root, work_root = staticmethod(root), staticmethod(work_root)
    PLACEMENT = CP.ENVELOPE                        # as sealed (`board_rebuild2_run.placement_of`)

    def stop_record(self, reason, numbers, step):
        return {"schema": SCHEMAS_C2["stop"], "code": RA.STOP_CODE, "reason": reason, "numbers": numbers,
                "step": step, "next": "a fault: stop for the orchestrator; nothing later runs until it is sealed"}


PAGE = RealampPage()


def _p2():
    from learn import board_rebuild2_run as P2

    return P2


def _ctx_class():
    P2 = _p2()
    from learn import board_rebuild_run as R

    class Ctx(P2.Ctx):
        """brd-rebuild's run context on brda-1's adapter; the recipe checks folds 1 and 3 by their pins too
        (`board_rebuild_run.net_checked_pinned`)."""

        def __init__(self, *a, **k):
            k.setdefault("pg", PAGE)
            super().__init__(*a, **k)

        def recipe(self, fold, stem):
            if self._recipe is None:
                self._recipe = R.torch_recipe(self.data, net_check=R.net_checked_pinned)
            return self._recipe(fold, stem)

    return Ctx


def make_ctx(data=None, **k):
    return _ctx_class()(data=data, log=k.pop("log", lambda m: print(m, flush=True)), **k)


def save_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")


def read_doc(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def sealed_doc(ctx, path, key, what):
    """A file under its seal on origin/board (field sha256). -> its body."""
    path = pathlib.Path(path)
    why = B.seal_refusal(ctx.ledger(), key, B.file_sha(path) if path.exists() else None)
    if why:
        raise SystemExit(f"{what}: {why}")
    return json.loads(path.read_text())


def declaration_refusal(led):
    """(Pure.) Why C2's steps may not run, or None: origin/board holds phase_board_realamp_c2 and its amendment
    (phase_board_realamp_c2_amend) equal to the code's."""
    for key, body in ((RA.KEY_C2, RA.c2_declaration()), (RA.KEY_C2_AMEND, RA.c2_amend_declaration())):
        d = (led or {}).get(key)
        if not isinstance(d, dict):
            return f"{B.BOARD_REF} has no {key}: the declaration first"
        diff = sorted(k for k, v in body.items() if d.get(k) != v)
        if diff:
            return f"{key} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return None


# --- intake (zero renders) ---------------------------------------------------------------------------------------------

def manifest_check(data):
    """The downloads manifest, verified when present (`board_realamp.manifest_problems`). -> its summary."""
    p = pathlib.Path(data).expanduser() / MANIFEST
    if not p.exists():
        return {"manifest": None, "archives": 0, "downloads": 0}
    m = json.loads(p.read_text())
    base = p.parent

    def sha_of(e, f):
        q = base / RA.archive_folder(e) / f
        return sha_file(q) if q.exists() else None

    bad = RA.manifest_problems(m, sha_of)
    if bad:
        raise SystemExit(f"the downloads manifest does not verify: {bad[:5]}")
    n = len(RA.manifest_entries(m))
    return {"manifest": B.file_sha(p), "archives": n, "downloads": n}


def intake_song(p, live):
    """(Pure.) One chosen census part and its live re-resolution (`resolve` on `gather`'s record) -> intake.json's row.
    Refuses a part whose files are not the census's."""
    if not live.get("files_ok") or live.get("file_sha256") != p.get("file_sha256"):
        raise SystemExit(f"{p['id']}: its files are not the census's (sha256): stop")
    names, named = RA.backing_names(live["files"])
    w = p.get("windows") or {}
    if w.get("picked_s") is None:
        raise SystemExit(f"{p['id']}: no picked window")
    return {"tag": RA.song_tag(p["id"]), "id": p["id"], "tier": p["tier"], "set": p["set"], "cls": p["cls"],
            "entry": RA.ROW_ENTRY[p["cls"]], "band": p["band"], "session": p["session"], "source": p["source"],
            "title": p["title"], "part": p["part"], "folds": list(p["folds"]), "fold": RA.chosen_fold(p["folds"]),
            "lag": RA.measured_lag(p["lag"]), "lag_record": p["lag"], "start_s": float(w["picked_s"]),
            "session_dir": live["session_dir"], "files": live["files"], "file_sha256": live["file_sha256"],
            "record_sha256": p.get("record_sha256"), "backing_tracks": names, "vocal_named_dropped": named,
            "seen_by": p.get("seen_by"), "census_bleed_db": p.get("bleed_db"), "windows": w,
            "released": p.get("released")}


def do_intake(ctx, tiers=RA.DEFAULT_TIERS, allow_released=False):
    """intake.json (zero renders, zero downloads), once: the census (under its seal) read at the chosen tiers, each
    part's files re-resolved and checked against the census's sha256, its tag, fold, lag, window and backing tracks.
    -> (doc, sha256)."""
    out = intake_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the intake is written once")
    why = declaration_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    cen = sealed_doc(ctx, census_path(ctx.data), B.KEY_REALAMP_CENSUS, "the census")
    chosen, dropped = RA.select_parts(cen["parts"], tuple(tiers), allow_released)
    man = manifest_check(ctx.data)
    lives = {(p["tier"], p["id"]): p for p in gather(ctx.data)}
    idx, hashes = wav_index(ctx.data), {}
    songs = {}
    for p in chosen:
        live = lives.get((p["tier"], p["id"]))
        if live is None:
            raise SystemExit(f"{p['id']}: not among the stored records any more: stop")
        resolve(live, idx, hashes)
        row = intake_song(p, live)
        if row["tag"] in songs:
            raise SystemExit(f"{p['id']}: tag {row['tag']} twice")
        songs[row["tag"]] = row
    counts = {c: sum(s["cls"] == c for s in songs.values()) for c in RA.CLASSES}
    doc = {"schema": SCHEMAS_C2["intake"], "commit": ctx.commit(), "census_sha256": B.file_sha(census_path(ctx.data)),
           "tiers": list(tiers), "allow_released": bool(allow_released),
           "flags_note": "tiers beyond the default and released bands are the user's yes (recorded here)",
           "songs": dict(sorted(songs.items())), "dropped_by_session_cap": dropped, "counts": counts,
           "by_fold": {c: {str(f): sum(s["cls"] == c and s["fold"] == f for s in songs.values()) for f in RA.FOLDS}
                       for c in RA.CLASSES},
           "power": B.census_power(counts), "downloads": man, "renders": 0,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def intake_doc(ctx):
    return sealed_doc(ctx, intake_path(ctx.data), RA.KEY_INTAKE, "the intake")


def intake_seal(doc, sha):
    """(Pure.) phase_board_realamp_intake's row: hashes and counts only."""
    return {"sha256": sha, "census_sha256": doc["census_sha256"], "commit": doc["commit"][:12], "tiers": doc["tiers"],
            "allow_released": doc["allow_released"], "counts": doc["counts"], "by_fold": doc["by_fold"],
            "power": {c: v["power"] for c, v in doc["power"].items()},
            "notes": {c: v["note"] for c, v in doc["power"].items()},
            "sessions_capped": sum(len(v) for v in doc["dropped_by_session_cap"].values()),
            "downloads": doc["downloads"]["downloads"], "renders": 0}


# --- the Song (numpy) --------------------------------------------------------------------------------------------------

def realamp_song(amp, tracks, tag):
    """The Song from its parts (numpy; zero renders): the amp sum (mono, float32-exact), the backing tracks [(name,
    [n, 2], channels)] assembled as the board's backings (`preset_ladder.assemble`, no guitar-amp names, the pans seeded
    by the tag), the gains at the board's exposure, the mix before mastering, then the board's master. -> {"song" (the
    mastered mixdown dict), "pre", "backing" [n, 2] (float32-exact), "gtr", "place", "sum_err", "pans", "lg", "lb"}."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    amp = np.asarray(amp, np.float32).astype(np.float64)
    n = len(amp)
    parts = L.assemble(np.zeros(n), np.zeros(n), tracks, set(), RA.LAYOUT, L.backing_rng(tag, seed=RA.REALAMP_SEED),
                       n)
    backing = np.stack([parts["s"][0], parts["s"][1]], 1).astype(np.float32).astype(np.float64)
    lg, lb = float(SA.lufs(amp)), float(SA.lufs(backing.mean(axis=1)))
    gb, _, ga = PS.mix_gains_db(lg, lb, RA.EXPOSURE_DB, 0.0, RA.MIX_LUFS)
    ex = RA.master_example(tag)
    mastered = DS.master_draw(ex)[0]
    place = {"schema": SCHEMAS_C2["place"], "tag": tag, "kind": "realamp", "n": n, "sr": PS.SR,
             "exposure_db": RA.EXPOSURE_DB, "mix_lufs": RA.MIX_LUFS, "layout": RA.LAYOUT,
             "gains_db": {"gb": float(gb), "ga": float(ga)}, "target_lufs": lg, "mastered": bool(mastered),
             "master_example": ex, "mode": "realamp", "pans": parts["pans"]}
    gtr, _ = P.dfix_level(amp, lg, SA.lufs)
    tL, tR = L.place(gtr, 0.0)
    z = (np.zeros(n), np.zeros(n))
    pre = L.mixdown({"t": (tL, tR), "o": z, "a": z, "s": (backing[:, 0], backing[:, 1])}, gb, ga, with_others=False)
    want = 10 ** (ga / 20) * (gtr[:, None] + 10 ** (gb / 20) * backing)
    err = float(max(np.max(np.abs(pre["L"] - want[:, 0])), np.max(np.abs(pre["R"] - want[:, 1]))))
    song = L.master(pre, mastered, DS.master_draw(ex)[1], PS.SR)
    return {"song": song, "pre": pre, "backing": backing, "gtr": gtr, "place": place, "sum_err": err,
            "pans": parts["pans"], "lg": lg, "lb": lb}


def bleed_db(backing_mid, amp, sr=48000, max_ms=RA.BLEED_LAG_MS):
    """The backing's bleed of the amp track (numpy, beside only): the largest least-squares gain of the amp track in
    the backing's mid over lags within +-max_ms, in dB (None for a silent amp track)."""
    import numpy as np

    a, b = np.asarray(amp, np.float64), np.asarray(backing_mid, np.float64)
    e = float(np.dot(a, a))
    if e <= 0:
        return None
    n = len(a) + len(b)
    m = 1 << (n - 1).bit_length()
    xc = np.fft.irfft(np.fft.rfft(b, m) * np.conj(np.fft.rfft(a, m)), m)
    k = int(round(max_ms * sr / 1000))
    best = max(float(np.max(np.abs(xc[:k + 1]))), float(np.max(np.abs(xc[-k:]))) if k else 0.0)
    return round(20 * np.log10(max(best / e, 1e-12)), 2)


def build_song(s, root_dir):
    """One intake song's Song and truth (numpy; zero renders): the DI levelled as every DI, the amp sum, the backing
    tracks, the Song (`realamp_song`), its checks, its files; place.json written last (the resume marker). -> place."""
    import numpy as np
    import soundfile as sf

    from learn import board_build as BB
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import sep_s0 as S0
    from learn import song_aug as SA
    from learn import song_bank as SB

    t, sd = s["tag"], pathlib.Path(s["session_dir"])
    for f in [s["files"]["di"]] + list(s["files"]["amps"]):
        if sha_file(sd / f) != s["file_sha256"].get("di" if f == s["files"]["di"] else f):
            raise SystemExit(f"{t}: {f} is not the intake's file (sha256): stop")
    di32 = SB.measure(PS.section_audio(sd / s["files"]["di"], s["start_s"])).astype(np.float32)
    amp = np.asarray(P.bare_backing(sd, s["files"]["amps"], s["start_s"]), np.float32)
    tracks = [(name, *S0.load_track(sd / name, s["start_s"], PS.SR)) for name in s["backing_tracks"]]
    got = realamp_song(amp, tracks, t)
    if got["sum_err"] > 1e-6:
        raise SystemExit(f"{t}: the mix before mastering is not backing + the placed amp track ({got['sum_err']:.3g})")
    song, place = got["song"], got["place"]
    if not (np.isfinite(song["L"]).all() and np.isfinite(song["R"]).all()):
        raise SystemExit(f"{t}: the Song is not finite: stop")
    sdir, tdir = B.song_dir(t, root_dir), B.truth_dir(t, root_dir)
    sdir.mkdir(parents=True, exist_ok=True)
    tdir.mkdir(parents=True, exist_ok=True)
    np.save(sdir / B.SONG_FILES["backing"], got["backing"].astype(np.float32))
    np.save(tdir / B.TRUTH_FILES["di"], di32)
    np.save(tdir / B.TRUTH_FILES["guitar"], amp)
    rm, _ = BB.place_mix(np.load(tdir / B.TRUTH_FILES["guitar"]), place, np.load(sdir / B.SONG_FILES["backing"]))
    replay = BB.replay_refusal(BB.mid_sha(song), BB.mid_sha(rm))
    if replay:
        raise SystemExit(f"{t}: THE REPLAY CHECK FAILED ({replay}): stop (no Song written)")
    sf.write(str(sdir / B.SONG_FILES["song"]), np.stack([song["L"], song["R"]], 1).astype(np.float32), PS.SR,
             subtype="FLOAT")
    mid = (song["L"] + song["R"]) / 2
    np.save(sdir / B.SONG_FILES["ref"], np.asarray(mid, np.float32))
    pm = (got["pre"]["L"] + got["pre"]["R"]) / 2
    files = {f"songs/{k}": B.file_sha(sdir / B.SONG_FILES[k]) for k in ("song", "ref", "backing")}
    files.update({f"truth/{k}": B.file_sha(tdir / B.TRUTH_FILES[k]) for k in ("di", "guitar")})
    place.update({"cls": s["cls"], "fold": s["fold"], "lag": s["lag"], "start_s": s["start_s"],
                  "backing_tracks": len(s["backing_tracks"]), "vocal_named_dropped": len(s["vocal_named_dropped"]),
                  "checks": {"sum_max_abs": got["sum_err"], "sum_tol": 1e-6, "replay_mid_sha256": BB.mid_sha(rm),
                             "song_mid_sha256": BB.mid_sha(song), "replay_equal": True},
                  "session_balance_db": round(got["lg"] - got["lb"], 2),
                  "target_to_rest_db": float(SA.lufs(got["pre"]["target"]) - SA.lufs(pm - got["pre"]["target"])),
                  "song_mid_lufs": float(SA.lufs(mid)), "backing_bleed_db": bleed_db(got["backing"].mean(axis=1), amp),
                  "census_bleed_db": s.get("census_bleed_db"), "files": files, "renders": 0,
                  "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    (sdir / B.SONG_FILES["place"]).write_text(json.dumps(place, indent=1, default=float) + "\n")
    return place


def song_files_refusal(t, root_dir):
    """Why a real-amp song's files are not its build's, or None (zero renders)."""
    p = B.song_dir(t, root_dir) / B.SONG_FILES["place"]
    if not p.exists():
        return f"{t}: not built"
    place = json.loads(p.read_text())
    now = {}
    for k in ("song", "ref", "backing"):
        f = B.song_dir(t, root_dir) / B.SONG_FILES[k]
        now[f"songs/{k}"] = B.file_sha(f) if f.exists() else None
    for k in ("di", "guitar"):
        f = B.truth_dir(t, root_dir) / B.TRUTH_FILES[k]
        now[f"truth/{k}"] = B.file_sha(f) if f.exists() else None
    want = place.get("files") or {}
    bad = sorted(k for k in want if now.get(k) != want[k])
    return f"{t}: {len(bad)} files differ from the build's record: {bad}" if bad else None


def do_build(ctx):
    """Every intake song's Song and truth (zero renders, CPU), then build.json once. -> (doc, sha256)."""
    out = build_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the build is written once")
    intake = intake_doc(ctx)
    rdir = root(ctx.data)
    for t, s in intake["songs"].items():
        if (B.song_dir(t, rdir) / B.SONG_FILES["place"]).exists():
            continue
        ctx.disk_guard()
        pl = build_song(s, rdir)
        ctx.log(f"{t} {s['cls']}: built; exposure {pl['target_to_rest_db']:.2f} dB; session balance "
                f"{pl['session_balance_db']} dB; backing bleed {pl['backing_bleed_db']} dB; mastered {pl['mastered']}")
    songs = {}
    for t in intake["songs"]:
        why = song_files_refusal(t, rdir)
        if why:
            raise SystemExit(why)
        pp = B.song_dir(t, rdir) / B.SONG_FILES["place"]
        pl = json.loads(pp.read_text())
        songs[t] = {"place_sha256": B.file_sha(pp), "files": pl["files"], "sum_max_abs": pl["checks"]["sum_max_abs"],
                    "target_to_rest_db": pl["target_to_rest_db"], "mastered": pl["mastered"]}
    doc = {"schema": SCHEMAS_C2["build"], "commit": ctx.commit(), "intake_sha256": B.file_sha(intake_path(ctx.data)),
           "rule": RA.SONG_RULE, "songs": songs, "renders": 0, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def build_doc(ctx):
    return sealed_doc(ctx, build_path(ctx.data), RA.KEY_BUILD, "the build")


def build_seal(doc, sha):
    """(Pure.) phase_board_realamp_build's row: hashes and counts only."""
    s = doc["songs"].values()
    return {"sha256": sha, "intake_sha256": doc["intake_sha256"], "commit": doc["commit"][:12], "songs": len(doc["songs"]),
            "mastered": sum(1 for x in s if x["mastered"]),
            "largest_sum_error": max((x["sum_max_abs"] for x in s), default=None), "replay_equal": True, "renders": 0}


# --- the scope page (zero renders) -------------------------------------------------------------------------------------

def scope_intro(count):
    """The scope page's intro, in plain words (each drop says what it means)."""
    from learn import board_page as P

    return ('<h1>Keep or drop: the real-amp songs</h1>\n<p class="intro">'
            f"{count} songs of about 10 seconds, looping. Each card names the song and the guitar part it is about. "
            "<b>Keep</b> a song if that guitar is clearly heard and its tone is one you could judge. Otherwise tap the "
            "reason: <b>singing</b> (a voice sings over any of it); <b>buried</b> (that guitar is hard to hear under "
            "the rest); <b>processed or broken</b> (it sounds processed, glitchy or broken). Only Keep stays in. Tap "
            "Song, or press R; Space stops. All songs are set to the same loudness. <b>Headphones, please.</b> "
            f"{P.SAVE_LINE}</p>\n{P.device_html()}\n" + '<p class="intro" id="loader"></p>')


def scope_heading(it):
    import html as H

    note = f'<p class="who">Note: {H.escape(RA.DOUBLE_NOTE)}.</p>' if it.get("double") else ""
    return f'<h3>Song {it["n"]}: {H.escape(it["title"])}</h3><p class="who">{H.escape(it["part"])}</p>{note}'


def do_scope(ctx):
    """The Song-only scope page (zero renders): one card a built song, the regular layout, the answers Keep, Drop:
    singing, Drop: buried, Drop: processed or broken. -> scope/key.json's body."""
    import random

    import numpy as np

    from learn import board_page as P

    d = scope_root(ctx.data)
    if (d / "key.json").exists():
        raise SystemExit(f"{d / 'key.json'} exists: a rebuild hides the listener's stored answers")
    intake, build = intake_doc(ctx), build_doc(ctx)
    order = sorted(intake["songs"])
    random.Random(f"{RA.REALAMP_SEED}|scope").shuffle(order)
    items, audio, levels = [], {}, {}
    for n, t in enumerate(order, 1):
        why = song_files_refusal(t, root(ctx.data))
        if why or B.file_sha(B.song_dir(t, root(ctx.data)) / B.SONG_FILES["place"]) != build["songs"][t]["place_sha256"]:
            raise SystemExit(f"{t}: the song is not the sealed build's ({why})")
        s = intake["songs"][t]
        lev, info, lufs, _ = P.level_group({"ref": np.load(B.song_dir(t, root(ctx.data)) / B.SONG_FILES["ref"])})
        if lufs["ref"] is None:
            raise SystemExit(f"{t}: the Song has no loudness to level: stop")
        it = {"id": f"a{n}", "n": n, "tag": t, "cls": s["cls"], "title": s["title"], "part": s["part"],
              "double": bool(RA.double_takes(s["part"], s["backing_tracks"]))}
        items.append(it)
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        audio[f"{it['id']}-ref"] = lev["ref"]
    got = P.write_pages(d / "page", scope_intro(len(items)), P.scope_cards_html(items, RA.SCOPE_ANSWERS, scope_heading),
                        items, audio, P.scope_js(), "Keep Or Drop", set(P.LEAK_WORDS), ladder=False)
    key = {"schema": SCHEMAS_C2["scope"], "build": got["build"], "seed": RA.REALAMP_SEED, "items": items,
           "levels": levels, "answers": [v for v, _ in RA.SCOPE_ANSWERS],
           "build_sha256": B.file_sha(build_path(ctx.data)), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / "key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n")
    return key


def do_scope_answers(ctx, answers_file):
    """The scope page's verdicts (zero renders), once: every card answered; only Keep stays in. -> (doc, sha256)."""
    from learn import board_page as P
    from learn import ear_eat as EE

    d = scope_root(ctx.data)
    out = d / "verdicts.json"
    if out.exists():
        raise SystemExit(f"{out} exists: the scope page is read once")
    key = json.loads((d / "key.json").read_text())
    raw = pathlib.Path(answers_file).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{answers_file}: build {ex.get('build')}, this page's is {key['build']}")
    got = P.scope_verdicts(ex["answers"], key["items"], RA.SCOPE_ANSWERS)
    (d / "answers.json").write_text(raw)
    doc = {"schema": SCHEMAS_C2["scope"], "build": key["build"], "key_sha256": B.file_sha(d / "key.json"),
           "verdicts": dict(sorted(got.items())), "keep": sorted(t for t, v in got.items() if v == P.KEEP),
           "drop": sorted(t for t, v in got.items() if v != P.KEEP), "device": ex["answers"].get("device"),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def scope_seal(doc, sha, intake):
    """(Pure.) phase_board_realamp_scope's row: the verdicts' sha256 and the kept counts by class."""
    c = {}
    for v in doc["verdicts"].values():
        c[v] = c.get(v, 0) + 1
    kept = {cls: sum(1 for t in doc["keep"] if intake["songs"][t]["cls"] == cls) for cls in RA.CLASSES}
    return {"sha256": sha, "build": doc["build"], "answers": c, "kept": kept, "power": {
        cls: v["power"] for cls, v in B.census_power(kept).items()}, "renders": 0}


def kept_songs(ctx):
    """The sealed set: the intake's songs the scope page kept (verdicts under phase_board_realamp_scope). -> {tag: row}."""
    intake = intake_doc(ctx)
    v = sealed_doc(ctx, scope_root(ctx.data) / "verdicts.json", RA.KEY_SCOPE, "the scope verdicts")
    return {t: intake["songs"][t] for t in v["keep"]}


def rows_running(ctx):
    """{cls: (runs?, why)}: clean always (when it has songs); crunch only when brdp-1 called it and brd-split's search
    is wired (`split_search_wired`)."""
    called, why = RA.crunch_called(ctx.ledger())
    if called and not split_search_wired():
        called, why = False, why + "; brd-split's search (unit B1) is not wired into brda-1 yet"
    return {"clean": (True, "the clean row runs"), "crunch": (called, why)}


def running_songs(ctx):
    """The kept songs of the rows that run. -> ({tag: row}, rows_running)."""
    rr = rows_running(ctx)
    return {t: s for t, s in kept_songs(ctx).items() if rr[s["cls"]][0]}, rr


def split_search_wired():
    """Is brd-split's search (unit B1, `learn/board_split.py`) available to brda-1's crunch row? Not until B1 merges
    and this hook is wired: the crunch row stays BRDA-none until then."""
    return False


# --- separation and brd-model's presets (the product path) -------------------------------------------------------------

def do_separate(ctx):
    """Each running song separated by X-LANCE as the product does (`product_path separate --start 0` on song.wav), one
    at a time, never beside renders. -> songs separated."""
    from learn import board_model as BM
    from learn import board_screen as SC

    songs, _ = running_songs(ctx)
    done = 0
    for t in sorted(songs):
        why = song_files_refusal(t, root(ctx.data))
        if why:
            raise SystemExit(why)
        md = model_dir(t, ctx.data)
        if (md / "window.json").exists():
            continue
        md.mkdir(parents=True, exist_ok=True)
        BM.wait_renders(ctx.log)
        SC._run([SC.MSST_PY, "-m", "learn.product_path", "separate",
                 B.song_dir(t, root(ctx.data)) / B.SONG_FILES["song"], "--out", md, "--start", "0"], ctx.log)
        done += 1
    return done


def do_model(ctx):
    """brd-model's preset for each separated running song: the product's model path at 0.7.130 (`product_path answers`
    under the demucs venv with the song's class, `render` under this interpreter, `pick` under the demucs venv). -> songs
    done."""
    import sys as _sys

    from learn import board_screen as SC

    songs, _ = running_songs(ctx)
    ctx.code_check()
    want = require_path(ctx)
    done = 0
    for t in sorted(songs):
        md = model_dir(t, ctx.data)
        if not (md / "window.json").exists():
            raise SystemExit(f"{t}: not separated")
        if (md / "preset.json").exists():
            continue
        ctx.disk_guard()
        if not (md / "answers.json").exists():
            SC._run([SC.TORCH_PY, "-m", "learn.product_path", "answers", md, "--cls", songs[t]["cls"]], ctx.log)
        if not (md / "renders.json").exists():
            ctx.machine_check()                     # a render slot (the 3-render rule), no separation beside
            SC._run([_sys.executable, "-m", "learn.board_realamp_run", "model-render", md, "--path", want], ctx.log)
            if not (md / "renders.json").exists() or not (md / "render_path.json").exists():
                raise SystemExit(f"{t}: brd-model's renders did not finish (model-render): stop")
        SC._run([SC.TORCH_PY, "-m", "learn.product_path", "pick", md], ctx.log)
        done += 1
    return done


def model_render(md, want, make=None):
    """brd-model's renders for one song (`product_path render`, unchanged) under the gate: `cc_build.new_renderer`
    wrapped by `PathGate` for this process, then render_path.json beside renders.json. -> its body."""
    from learn import cc_build as CB
    from learn import product_path as PP

    md = pathlib.Path(md)
    out = md / "render_path.json"
    if out.exists() or (md / "renders.json").exists():
        raise SystemExit(f"{md}: brd-model's renders exist already: written once")
    gate = PathGate(make or CB.new_renderer, want)
    real = CB.new_renderer
    CB.new_renderer = gate
    try:
        PP.main(["render", str(md)])
    finally:
        CB.new_renderer = real
    body = {"render_path": gate.path(), "renderers_opened": gate.opened, "decision": want,
            "renders_json_sha256": B.file_sha(md / "renders.json"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body)
    return body


def do_models(ctx):
    """models.json (zero renders), once: each running song's brd-model preset, window, answers and renders sha256, the
    commit, the product files unchanged since 0.7.130, and the render path. -> (doc, sha256)."""
    from learn import board_rebuild2 as R2

    out = models_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    songs, rr = running_songs(ctx)
    ctx.code_check()
    commit = ctx.commit()
    if ctx.guard:
        r = B.git("diff", "--quiet", R2.PRODUCT_COMMIT, commit, "--", *R2.GUARD_FILES)
        if r.returncode != 0:
            raise SystemExit(f"{R2.GUARD_FILES} differ from {R2.PRODUCT_COMMIT[:12]}: not brd-model's recipe")
    rows = {}
    for t in sorted(songs):
        md = model_dir(t, ctx.data)
        files = {n: md / n for n in ("preset.json", "window.npz", "answers.json", "renders.json", "render_path.json")}
        miss = [n for n, f in files.items() if not f.exists()]
        if miss:
            raise SystemExit(f"{t}: {miss} missing (`separate`, then `model`)")
        pre = json.loads(files["preset.json"].read_text())
        rpj = json.loads(files["render_path.json"].read_text())
        if rpj.get("renders_json_sha256") != B.file_sha(files["renders.json"]):
            raise SystemExit(f"{t}: render_path.json is not about these renders")
        rows[t] = {**{n.replace(".", "_") + "_sha256": B.file_sha(f) for n, f in files.items()}, "amp": pre["amp"],
                   "select": pre["select"], "cls": songs[t]["cls"], "render_path": B.render_path_id(
                       rpj["render_path"])}
    paths = sorted({r["render_path"] for r in rows.values()})
    if len(paths) > 1:
        raise SystemExit(f"brd-model's renders sit on more than one render path ({paths}): stop (amendment 1)")
    doc = {"schema": SCHEMAS_C2["models"], "commit": commit, "product_files": list(R2.GUARD_FILES),
           "product_unchanged_since": R2.PRODUCT_COMMIT, "scope_sha256": B.file_sha(scope_root(ctx.data) /
                                                                                   "verdicts.json"),
           "rows": {c: {"runs": v[0], "why": v[1]} for c, v in rr.items()}, "songs": rows,
           "render_path": paths[0] if paths else None, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def models_doc(ctx):
    return sealed_doc(ctx, models_path(ctx.data), RA.KEY_MODELS, "brd-model's presets")


# --- the carriers (CPU forward passes; zero renders) -------------------------------------------------------------------

def stem_of(t, ctx):
    import numpy as np

    p = model_dir(t, ctx.data) / "window.npz"
    return np.asarray(np.load(p)["stem"], np.float64), B.file_sha(p)


def do_rebuild_di(ctx):
    """Each running song's rebuilt DI through its leak-free C′ fold (the demucs venv, CPU, 2 threads; folds 1 and 3 by
    their pins), each written once, then rebuild.json. -> (doc, sha256)."""
    import numpy as np

    from learn import board_rebuild_run as R
    from learn import scratch_search as SS

    P2 = _p2()
    out = P2.rebuild_json(ctx.data, PAGE)
    if out.exists():
        raise SystemExit(f"{out} exists: the rebuilds are written once")
    md, songs = models_doc(ctx), kept_songs(ctx)
    tags = sorted(md["songs"])
    for f in sorted({songs[t]["fold"] for t in tags}):
        R.net_checked_pinned(f, ctx.data)
    R.average_checked(ctx.data)
    rows = {}
    for t in tags:
        ctx.disk_guard()
        f = songs[t]["fold"]
        stem, wsha = stem_of(t, ctx)
        if wsha != md["songs"][t]["window_npz_sha256"]:
            raise SystemExit(f"{t}: the window is not the one models.json names")
        t0 = time.time()
        x = np.asarray(ctx.recipe(f, stem), np.float64)
        if len(x) != len(stem) or not np.isfinite(x).all():
            raise SystemExit(f"{t}: the rebuild is not finite or not the stem's length")
        p = P2.di_path(t, ctx.data, PAGE)
        if p.exists():
            raise SystemExit(f"{p} exists: written once")
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, x)
        rows[t] = {"fold": f, "net_sha256": RB.pinned_net(f), "window_sha256": wsha, "stem_sha256": SS.npy_sha(stem),
                   "di_sha256": B.file_sha(p), "seconds": round(time.time() - t0, 3), **rebuild_stats(x)}
        ctx.log(f"{t}: fold {f}; {rows[t]['seconds']} s")
    doc = {"schema": SCHEMAS_C2["rebuild"], "commit": ctx.commit(), "models_sha256": B.file_sha(models_path(ctx.data)),
           "recipe": RB.RECIPE_RULE, "nets": {str(f): RB.pinned_net(f) for f in RA.FOLDS},
           "re_eq_folds_0_1_3": RB.NETS_REAL_REEQ, "average_sha256": RB.AVERAGE_SHA,
           "versions": getattr(ctx._recipe, "versions", None), "songs": rows,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def rebuild_stats(x):
    """Beside only: a rebuild's loudness (LUFS) and both halves' activity (`ear_vreal.activity`)."""
    import numpy as np

    from learn import ear_vreal as E
    from learn import song_aug as SA

    x = np.asarray(x, np.float64)
    return {"lufs": round(float(SA.lufs(x)), 2), "activity": {h: round(float(v), 3) for h, v in E.activity(x).items()}}


SMOKE_STEM = "board-screen/screen"           # a stored X-LANCE window of a screen song (any; sorted, the first)


def do_fold_smoke(ctx):
    """A CPU smoke check of every pinned C′ fold (zero renders; the demucs venv, OMP_NUM_THREADS=2): each fold's net
    (its pin checked) on one stored stem: finite, the stem's length, loudness and activity, and its correlation with
    fold 2's output. Writes work/fold-smoke.json once. -> its body."""
    import numpy as np

    out = work_root(ctx.data) / "fold-smoke.json"
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    base = pathlib.Path(ctx.data or B.DATA).expanduser() / SMOKE_STEM
    wins = sorted(base.glob("*/model/window.npz"))
    if not wins:
        raise SystemExit(f"no stored window under {SMOKE_STEM}")
    stem = np.asarray(np.load(wins[0])["stem"], np.float64)
    outs, rows = {}, {}
    for f in RA.FOLDS:
        x = np.asarray(ctx.recipe(f, stem), np.float64)
        ok = len(x) == len(stem) and bool(np.isfinite(x).all())
        outs[f] = x
        rows[str(f)] = {"net_sha256": RB.pinned_net(f), "finite_and_length": ok, **(rebuild_stats(x) if ok else {})}
    for f, x in outs.items():
        if rows[str(f)]["finite_and_length"] and rows[str(RA.PRODUCT_FOLD)]["finite_and_length"]:
            rows[str(f)]["corr_with_fold_2"] = round(float(np.corrcoef(x, outs[RA.PRODUCT_FOLD])[0, 1]), 4)
    body = {"stem_sha256": B.file_sha(wins[0]), "folds": rows, "passed": all(r["finite_and_length"] for r in
                                                                            rows.values()),
            "versions": getattr(ctx._recipe, "versions", None), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body)
    return body


def do_carriers(ctx):
    """The carriers (zero renders), once: the board's carrier rule on each rebuilt DI against its stem; a song whose
    carrier fails keeps no carrier (it falls back to brd-model's preset and plays on one letter). -> (doc, sha256)."""
    import numpy as np

    from learn import board_rebuild_run as R
    from learn import scratch_search as SS

    P2 = _p2()
    out = P2.carriers_json(ctx.data, PAGE)
    if out.exists():
        raise SystemExit(f"{out} exists: the carriers are written once")
    rb = read_doc(P2.rebuild_json(ctx.data, PAGE))
    if rb is None or rb.get("models_sha256") != B.file_sha(models_path(ctx.data)):
        raise SystemExit("rebuild.json is missing or not made from the sealed models.json (`rebuild-di` first)")
    rows, cars = {}, {}
    for t, r in sorted(rb["songs"].items()):
        if B.file_sha(P2.di_path(t, ctx.data, PAGE)) != r["di_sha256"]:
            raise SystemExit(f"{t}: the rebuilt DI is not the one rebuild.json names")
        stem, wsha = stem_of(t, ctx)
        if wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: the window is not the one rebuilt")
        car, chk = ctx.carrier_checks(R.silence_plus(np.load(P2.di_path(t, ctx.data, PAGE))), R.silence_plus(stem))
        cars[t] = car
        rows[t] = {"fold": r["fold"], "check": {k: chk.get(k) for k in ("why", "finite", "samples", "activity",
                                                                        "placement_ms")},
                   "carrier_sha256": None if car is None else SS.npy_sha(car)}
    for t, car in cars.items():
        if car is not None:
            p = P2.carrier_path(t, ctx.data, PAGE)
            if p.exists():
                raise SystemExit(f"{p} exists: never overwritten")
            p.parent.mkdir(parents=True, exist_ok=True)
            np.save(p, np.asarray(car, np.float32))
            if SS.npy_sha(np.load(p)) != rows[t]["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
    doc = {"schema": SCHEMAS_C2["carriers"], "commit": ctx.commit(), "rebuild_sha256": B.file_sha(
        P2.rebuild_json(ctx.data, PAGE)), "songs": rows, "fallbacks": sorted(t for t, c in cars.items() if c is None),
        "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- the plan (zero renders) -------------------------------------------------------------------------------------------

def do_plan(ctx):
    """brda-1's run plan (zero renders), written once: per running song its row, start (brd-model's preset), stem,
    fold, carrier or fallback; the first two clean songs with a carrier; the rows and why. -> (plan, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    P2 = _p2()
    P2.require_no_stop(ctx)
    out = P2.plan_path(ctx.data, PAGE)
    if out.exists():
        raise SystemExit(f"{out} exists: the run plan is written once")
    why = declaration_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    ctx.code_check()
    md, songs, build = models_doc(ctx), kept_songs(ctx), build_doc(ctx)
    rb, cj = read_doc(P2.rebuild_json(ctx.data, PAGE)), read_doc(P2.carriers_json(ctx.data, PAGE))
    if rb is None or cj is None or cj.get("rebuild_sha256") != B.file_sha(P2.rebuild_json(ctx.data, PAGE)):
        raise SystemExit("rebuild.json and carriers.json are missing or not one chain (`rebuild-di`, then `carriers`)")
    if rb.get("commit") != ctx.commit() or cj.get("commit") != ctx.commit():
        raise SystemExit("rebuild.json or carriers.json was made at another commit than the plan's")
    tags = sorted(md["songs"])
    rows_now = rows_running(ctx)
    if any(rows_now[c][0] != md["rows"][c]["runs"] for c in RA.CLASSES):
        raise SystemExit(f"the rows that run changed since models.json ({rows_now}): stop and audit")
    plan_songs = {}
    for t in tags:
        s, m, c = songs[t], md["songs"][t], cj["songs"][t]
        stem, wsha = stem_of(t, ctx)
        if wsha != m["window_npz_sha256"] or B.file_sha(model_dir(t, ctx.data) / "preset.json") != m["preset_json_sha256"]:
            raise SystemExit(f"{t}: the window or brd-model's preset is not models.json's")
        car = None
        if c["carrier_sha256"] is not None:
            if SS.npy_sha(np.load(P2.carrier_path(t, ctx.data, PAGE))) != c["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
            car = {"sha256": c["carrier_sha256"], "check": c["check"]}
        doc = P2.model_doc(json.loads((model_dir(t, ctx.data) / "preset.json").read_text()))
        sd = B.song_dir(t, root(ctx.data))
        plan_songs[t] = {"cls": s["cls"], "entry": RA.ROW_ENTRY[s["cls"]], "amp": doc["amp"], "select": doc["select"],
                         "start_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(),
                         "preset_file_sha256": m["preset_json_sha256"],
                         "files": {"window.npz": wsha, "place.json": build["songs"][t]["place_sha256"],
                                   "ref.npy": B.file_sha(sd / B.SONG_FILES["ref"])},
                         "stem_sha256": SS.npy_sha(stem), "fold": s["fold"], "flag": False, "why": None,
                         "di_sha256": rb["songs"][t]["di_sha256"], "carrier": car,
                         "fallback": None if car else RB.FALLBACK_REASONS[0]}
    first = [t for t in tags if plan_songs[t]["carrier"] and plan_songs[t]["cls"] == "clean"][:FIRST]
    plan = {"schema": SCHEMAS_C2["plan"], "read": B.READ_REALAMP, "commit": ctx.commit(),
            "search_rule": RB.SEARCH_RULE, "budgets": {"step1": 200, "rooms": 16, "mics_eq": 48},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "half": B.SEARCH_HALF, "order": tags, "first": first,
            "songs": plan_songs, "rows": {c: {"runs": v[0], "why": v[1]} for c, v in rows_now.items()},
            "inputs": {"models": B.file_sha(models_path(ctx.data)), "build": B.file_sha(build_path(ctx.data)),
                       "scope": B.file_sha(scope_root(ctx.data) / "verdicts.json"),
                       "rebuild": B.file_sha(P2.rebuild_json(ctx.data, PAGE)),
                       "carriers": B.file_sha(P2.carriers_json(ctx.data, PAGE)),
                       "nets": {str(f): RB.pinned_net(f) for f in RA.FOLDS}, "average": RB.AVERAGE_SHA},
            "fallbacks": cj["fallbacks"], "render_path": RA.decided_path(ctx.ledger())[0],
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {RA.KEY_PLAN}"}
    save_once(out, plan)
    return plan, B.file_sha(out)


# --- the searches (renders) --------------------------------------------------------------------------------------------

def search_song(ctx, t, plan, out):
    """One clean song's search: brd-rebuild's (`board_search_run.stage`, the J0 judge on the carrier against the stem
    blanked outside half A, lag 0, START_TOL, budget 200), the record carrying its render path. -> the record."""
    import math

    from learn import board_rebuild as RBM
    from learn import board_search_run as BSR
    from learn import scratch_search as SS

    P2 = _p2()
    sr = plan["songs"][t]
    if sr["cls"] != "clean":
        return split_search_song(ctx, t, plan, out)
    part, x32, ref, start_doc, stem = P2.song_inputs(ctx, t, plan)
    base = {"schema": SCHEMAS_C2["run"], "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": SS.npy_sha(x32),
            "fold": sr["fold"], "flag": False, "lag": RBM.LAG, "entry": sr["entry"],
            "render_path": plan["render_path_decided"]}
    form, start, bad = BSR.choose_start(start_doc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RBM.LAG, B.SEARCH_HALF)
    sref, used, lag = P2.start_reference(ctx, t, plan, part, x32, judge, start, stem)
    if not (isinstance(sref, (int, float)) and math.isfinite(sref)):
        raise SystemExit(f"{t}: the start's J0 is not finite ({sref}): stop")
    rec = BSR.stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, SS.START_TOL, log=ctx.log,
                    budget=SS.BUDGET)
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad, "start_renders": used, "lag_estimate": lag,
           "lag_flagged": RBM.lag_flag(lag)}
    save_once(out, rec)
    return rec


def split_search_song(ctx, t, plan, out):
    """A crunch song's search: brd-split's (unit B1). Not wired until B1 merges; the crunch row stays BRDA-none."""
    raise SystemExit(f"{t}: brd-split's search (unit B1) is not wired into brda-1: the crunch row does not run")


def first_lag_stop(ctx, plan):
    from learn import board_rebuild as RBM

    P2 = _p2()
    bad = {}
    for t in plan["first"]:
        s = read_doc(P2.start_path(t, ctx.data, PAGE))
        if s is not None and RBM.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        rec = {**PAGE.stop_record(RA.STOP_REASONS[0], bad, "search --first 2"),
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        save_once(P2.stop_path(ctx.data, PAGE), rec)
        raise SystemExit(f"{RA.STOP_CODE}: {RA.STOP_REASONS[0]}; for the ledger's {RA.KEY_STOP}: sha256 "
                         f"{B.file_sha(P2.stop_path(ctx.data, PAGE))}")


def do_search(ctx, shard=(0, 1), first=0, rerun=False):
    """One shard of brda-1's searches (renders); each record written once. -> (renders, refused tags)."""
    from learn import board_rebuild_run as R
    from learn import board_search_run as BSR

    P2 = _p2()
    plan, _ = P2.require_plan_seal(ctx)
    ctx.code_check(plan)
    P2.require_no_stop(ctx)
    want = require_path(ctx)
    if not isinstance(ctx.renderer(), PathGate):
        ctx.new_renderer = PathGate(ctx.renderer(), want)
    plan["render_path_decided"] = ctx.new_renderer.want
    todo = R.mine(plan["order"], shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        why = BSR.first_refusal(plan["first"], {t: P2.record_of(ctx, t)[0] for t in plan["first"]})
        if why:
            raise SystemExit(why)
        first_lag_stop(ctx, plan)
    ctx.machine_check()
    total, refused, t0 = 0, [], time.time()
    for t in todo:
        if not plan["songs"][t].get("carrier"):
            continue
        out = P2.search_path(t, ctx.data, PAGE)
        if rerun:
            main_rec = read_doc(out)
            if main_rec is None or not main_rec.get("refused") or P2.rerun_path(t, ctx.data, PAGE).exists():
                continue
            out = P2.rerun_path(t, ctx.data, PAGE)
        if out.exists():
            continue
        ctx.disk_guard()
        rec = search_song(ctx, t, plan, out)
        n = int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
        total += n
        if rec.get("refused"):
            refused.append(t)
        ctx.log(f"{t}: {n} renders; refused {rec.get('refused') and sorted(rec['refused'])}; lag estimate "
                f"{rec.get('lag_estimate')}{' FLAGGED' if rec.get('lag_flagged') else ''}; {time.time() - t0:.0f} s")
    if first:
        first_lag_stop(ctx, plan)
    return total, refused


# --- the entries (zero renders) ----------------------------------------------------------------------------------------

def row_board(songs):
    """(Pure.) A board dict over some real-amp songs, for `board.write_entry`'s refusal (open, real)."""
    return {"songs": [{"tag": t, "kind": "real", "status": "open", "class": s["cls"]} for t, s in sorted(songs.items())]}


def do_answers(ctx):
    """brda-1's entries (zero renders), written once under <data>/board-realamp/entries/: brd-model on every running
    song, and each row's first (brd-rebuild clean, brd-split crunch): the searched answer, or brd-model's preset for a
    fallback; each entry.json with its render path, fallbacks, folds and lag estimates; the move tally. -> report."""
    from learn import board_rebuild_run as R

    P2 = _p2()
    plan, plan_sha = P2.require_plan_seal(ctx)
    ctx.code_check(plan)
    P2.require_no_stop(ctx)
    ap = P2.answers_path(ctx.data, PAGE)
    if ap.exists():
        raise SystemExit(f"{ap} exists: the answers are written once")
    md = models_doc(ctx)
    rroot = root(ctx.data)
    mdocs, firsts, fallbacks, report, paths = {}, {c: {} for c in RA.CLASSES}, {}, {}, {}
    for t in plan["order"]:
        sr = plan["songs"][t]
        if B.file_sha(model_dir(t, ctx.data) / "preset.json") != sr["preset_file_sha256"]:
            raise SystemExit(f"{t}: brd-model's preset is not the plan's start")
        mdocs[t] = P2.model_doc(json.loads((model_dir(t, ctx.data) / "preset.json").read_text()))
        rec, how, why = None, None, sr["fallback"]
        if sr.get("carrier"):
            rec, how = P2.record_of(ctx, t)
            if rec is None:
                raise SystemExit(f"{t}: not searched")
            if rec.get("plan_sha256") != plan_sha:
                raise SystemExit(f"{t}: searched under another plan")
            why = R.refusal_reason(rec)
            if why and how == "first" and any(k in rec["refused"] for k in R.TECHNICAL):
                raise SystemExit(f"{t}: a technical refusal not yet rerun once: `search --rerun` first")
            paths[f"search {t}"] = rec
        doc = (B.preset_doc(mdocs[t]["select"], mdocs[t]["settings"]) if why else
               B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"]))
        if why:
            fallbacks[t] = RB.fallback_record(why, sr["start_sha256"])
        for d in (doc, mdocs[t]):
            on = B.time_effects_on(d["settings"])
            if on:
                raise SystemExit(f"{t}: time effects on {on}: stop, for the orchestrator")
        firsts[sr["cls"]][t] = doc
        report[t] = {"cls": sr["cls"], "entry": sr["entry"], "fold": sr["fold"], "record": how,
                     "fallback": (fallbacks.get(t) or {}).get("reason"),
                     "renders": int((rec or {}).get("renders") or 0) + int((rec or {}).get("start_renders") or 0),
                     "final": ((rec or {}).get("final_fresh") or {}).get("value"),
                     "lag_estimate": (rec or {}).get("lag_estimate"), "lag_flagged": (rec or {}).get("lag_flagged"),
                     "moved": R.moved(doc["settings"], mdocs[t]["settings"]),
                     "tally": RA.move_tally(doc["settings"], mdocs[t]["settings"], mdocs[t]["amp"])}
    why = B.render_path_refusal({**paths, "models.json": md})
    if why:
        raise SystemExit(f"brda-1's entries: {why}: stop (amendment 1)")
    rp = md.get("render_path")
    songs = {t: {"cls": plan["songs"][t]["cls"]} for t in plan["order"]}
    written = {}
    for name, docs in [(B.MODEL, mdocs)] + [(RA.ROW_ENTRY[c], firsts[c]) for c in RA.CLASSES if firsts[c]]:
        brd = row_board({t: songs[t] for t in docs})
        pres = {t: B.preset_doc(d["select"], d["settings"]) for t, d in docs.items()}
        e, _ = B.write_entry(name, pres, ABOUT[name], plan["commit"], "all", True, brd, rroot,
                             rebuilds_di=None if name == B.MODEL else RB.RECIPE)
        full = {**e, "render_path": rp, "read": B.READ_REALAMP}
        if name != B.MODEL:
            full.update({"fallbacks": {t: fallbacks[t] for t in sorted(fallbacks) if t in docs},
                         "folds": {t: plan["songs"][t]["fold"] for t in docs},
                         "lag_samples": {t: report[t]["lag_estimate"] for t in docs}})
        why = B.entry_refusal(full, brd)
        if why:
            raise SystemExit(f"{name}: the entry with its beside fields: {why}")
        B.entry_json(name, rroot).write_text(json.dumps(full, indent=1) + "\n")
        written[name] = {"presets_sha256": full["presets_sha256"], "sha256": B.file_sha(B.entry_json(name, rroot))}
    tallies = {c: RA.tally_rows({t: r["tally"] for t, r in report.items() if r["cls"] == c and not r["fallback"]})
               for c in RA.CLASSES}
    rep = {"schema": SCHEMAS_C2["run"], "plan_sha256": plan_sha, "songs": report, "entries": written,
           "renders": sum(r["renders"] for r in report.values()), "fallbacks": sorted(fallbacks), "tally": tallies,
           "render_path": rp, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(ap, rep)
    return rep


def entries_sealed(ctx):
    """The entries under phase_board_realamp_entry (each entry's presets_sha256 and entry.json sha256). -> {name:
    (entry, docs)}."""
    rec = (ctx.ledger() or {}).get(RA.KEY_ENTRY)
    if not isinstance(rec, dict):
        raise SystemExit(f"{B.BOARD_REF} has no {RA.KEY_ENTRY}: seal the entries first")
    out = {}
    for name, want in sorted((rec.get("entries") or {}).items()):
        e, sha, docs = B.load_entry(name, root(ctx.data))
        if want.get("presets_sha256") != e.get("presets_sha256") or want.get("sha256") != sha:
            raise SystemExit(f"{name}: not the entry {RA.KEY_ENTRY} seals")
        out[name] = (e, docs)
    if B.MODEL not in out:
        raise SystemExit(f"{RA.KEY_ENTRY} seals no brd-model entry")
    return out


# --- the cards (renders) and the score (zero renders) ------------------------------------------------------------------

def shift(y, lag, n=None):
    """(numpy.) A render moved by the measured lag (samples the amp track lags it): out[t] = y[t - lag], zero filled,
    `n` samples (default len(y))."""
    import numpy as np

    y = np.asarray(y, np.float64)
    n = len(y) if n is None else int(n)
    out = np.zeros(n)
    lag = int(lag)
    if lag >= 0:
        k = max(0, min(n - lag, len(y)))
        out[lag:lag + k] = y[:k]
    else:
        k = max(0, min(n, len(y) + lag))
        out[:k] = y[-lag:-lag + k]
    return out


def card_parts(t, root_dir):
    """A real-amp song's stored parts (zero renders), every file the build's."""
    import numpy as np

    why = song_files_refusal(t, root_dir)
    if why:
        raise SystemExit(why)
    sd, td = B.song_dir(t, root_dir), B.truth_dir(t, root_dir)
    return {"place": json.loads((sd / B.SONG_FILES["place"]).read_text()),
            "ref": np.load(sd / B.SONG_FILES["ref"]).astype(np.float64), "backing": np.load(sd / B.SONG_FILES["backing"]),
            "di": np.load(td / B.TRUTH_FILES["di"]), "amp": np.load(td / B.TRUTH_FILES["guitar"]).astype(np.float64)}


def judge_amp(amp, y, di32, lag):
    """J0 against the amp track on both halves at the measured lag (beside only)."""
    import math

    import numpy as np

    from learn import knob_ceiling as K
    from learn import pretrain_set as PS

    dj = np.asarray(di32, np.float64)[int(PS.TRIM_S * PS.SR):int((PS.TRIM_S + PS.SEC_S) * PS.SR)]
    if not np.isfinite(y).all():
        return {"A": math.inf, "B": math.inf}
    return K.judge(np.asarray(amp, np.float64), np.asarray(y, np.float64), dj, int(lag))


def render_card(di32, doc, make):
    """`board.render_preset`'s steps (fresh, primed, R1's preroll when a time effect is on, trimmed, mono) through the
    renderer factory `make` (a `PathGate`). -> (y float64, preroll seconds)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import r1_ear as R1

    pre = R1.pre_s() if B.time_effects_on(doc["settings"]) else 0.0
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    y = np.asarray(R1.render_kept(make, AM, np.asarray(di32, np.float32), doc["select"], LO.tdict(doc["settings"]),
                                  trim, pre), np.float64)
    return (np.mean(y, 1) if y.ndim == 2 else y), pre


def lag_estimate(amp, y, stored):
    """Beside only, zero renders: the card's lag re-estimated on its own render (`estimate_lag`, hinted by the stored
    lag, +-15 ms). -> (samples or None, error or None)."""
    try:
        from analysis.aligned import estimate_lag

        return int(estimate_lag(amp, [y], max_lag_s=0.015, hint=int(stored))), None
    except Exception as ex:                       # noqa: BLE001  (beside only)
        return None, repr(ex)[:200]


def card_song(name, t, doc, root_dir, make, judge=None):
    """One card (2 renders): the preset through the true DI by a renderer from `make` (a `PathGate` under brda-1's
    render-path decision), J0 against the amp track beside, moved by the measured lag, levelled to the amp track and
    placed in the exact backing (`board_build.place_mix`, the Song's place.json); the card and the guitar alone
    level-checked; the clips, then the record (with the renderer's path and the lag re-estimated beside). -> the
    record."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_build as BB

    if not isinstance(make, PathGate):
        raise SystemExit("a card renders only through the render-path gate (amendment 1)")
    parts = card_parts(t, root_dir)
    place = parts["place"]
    y, pre = render_card(parts["di"], doc, make)
    y = np.asarray(y, np.float64)
    n = int(place["n"])
    if len(y) != n or not np.isfinite(y).all():
        raise SystemExit(f"{name} {t}: the render has {len(y)} samples for the Song's {n}, or a non-finite one: stop")
    j0 = (judge or judge_amp)(parts["amp"], y, parts["di"], place["lag"])
    est, est_err = lag_estimate(parts["amp"], y, place["lag"])
    g = shift(y, place["lag"], n)
    rule = B.stored_card_level(name, root_dir)
    held, _ = BB.settle(g, place["target_lufs"], rule)
    mix, gtr = BB.mix_candidate(held, place, parts["backing"])
    lufs, bad = B.level_check(parts["ref"], mix)
    if bad:
        raise SystemExit(f"{name} {t}: after levelling {bad} sit more than 0.5 LU off the Song ({lufs}): stop")
    alone_lufs, bad = B.level_check(parts["amp"], gtr)
    if bad:
        raise SystemExit(f"{name} {t}: the guitar alone sits more than 0.5 LU off the amp track ({alone_lufs}): stop")
    cp, ap, rp = B.clip_paths(name, t, root_dir)
    cp.parent.mkdir(parents=True, exist_ok=True)
    np.save(cp, np.asarray(mix, np.float32))
    np.save(ap, np.asarray(gtr, np.float32))
    rec = {"schema": SCHEMAS_C2["clip"], "entry": name, "tag": t, "kind": "realamp",
           "preset_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(), "render_sha256": AM.audio_sha(y),
           "preroll_s": pre, "time_effects": B.time_effects_on(doc["settings"]), "j0": j0, "lag": place["lag"],
           "levels_lufs": lufs, "alone_levels_lufs": alone_lufs, "card_level": rule, "renders": 2, "lag_estimate": est,
           "lag_estimate_error": est_err, "lag_flagged": est is None or abs(est - int(place["lag"])) > RA.LAG_FLAG,
           "render_path": make.path(), "clip_sha256": B.file_sha(cp), "alone_sha256": B.file_sha(ap),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rp.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


def do_render(ctx, shard=(0, 1), make=None):
    """One shard of the cards (renders): each running song through brd-model and its row's first, 2 renders each,
    every renderer under the render-path gate (`make`: the factory, default `cc_build.new_renderer`). -> renders."""
    from learn import board_rebuild_run as R
    from learn import cc_build as CB

    P2 = _p2()
    P2.require_no_stop(ctx)
    ents = entries_sealed(ctx)
    plan, _ = P2.require_plan_seal(ctx)
    gate = PathGate(make or CB.new_renderer, require_path(ctx))
    ctx.machine_check()
    total, t0 = 0, time.time()
    for t in R.mine(plan["order"], shard):
        for name in (plan["songs"][t]["entry"], B.MODEL):
            if B.clip_paths(name, t, root(ctx.data))[2].exists():
                continue
            ctx.disk_guard()
            rec = card_song(name, t, ents[name][1][t], root(ctx.data), gate)
            total += rec["renders"]
            ctx.log(f"{name} {t}: J0 against the amp track A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}; renders so "
                    f"far {total}")
    ctx.log(f"BRDA-1 RENDER DONE {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


def score_body(entry, recs):
    """(Pure.) An entry's score.json over its real-amp cards: per song J0 against the amp track on half B (held) and
    both halves, by the score, beside only; one render path and every score a number, or refuse."""
    miss = [t for t in entry["presets"] if t not in recs]
    if miss:
        raise SystemExit(f"{entry['name']}: {len(miss)} songs not rendered ({miss[:3]})")
    B.require_scores(entry["name"], {t: recs[t] for t in entry["presets"]})
    paths = sorted({B.render_path_of(r) for r in recs.values()} | {B.render_path_of(entry)})
    if len(paths) > 1:
        raise SystemExit(f"{entry['name']}: its records and entry.json sit on more than one render path ({paths})")
    return {"schema": SCHEMAS_C2["score"], "entry": entry["name"], "presets_sha256": entry["presets_sha256"],
            "held": B.HELD_HALF, "j0_is": f"half {B.HELD_HALF}, against the amp track through the true DI (beside)",
            "songs": {t: {"j0": recs[t]["j0"][B.HELD_HALF], "j0_by_half": dict(recs[t]["j0"]),
                          "preset_sha256": recs[t]["preset_sha256"]} for t in sorted(entry["presets"])},
            "render_path": paths[0]}


def do_score(ctx):
    """Each entry's score.json (zero renders), written once. -> {name: sha256}."""
    out = {}
    for name, (e, _) in entries_sealed(ctx).items():
        p = B.score_json(name, root(ctx.data))
        if p.exists():
            raise SystemExit(f"{p} exists: written once")
        recs = {t: json.loads(B.clip_paths(name, t, root(ctx.data))[2].read_text()) for t in e["presets"]
                if B.clip_paths(name, t, root(ctx.data))[2].exists()}
        p.write_text(json.dumps(score_body(e, recs), indent=1, default=float) + "\n")
        out[name] = B.file_sha(p)
    return out


# --- the page and the read (zero renders) ------------------------------------------------------------------------------

def path_docs(ctx, plan):
    """{label: record} of everything brda-1 plays or was searched on, for `board.render_path_refusal` (amendment 1):
    models.json, each search record, each entry, each clip record and each score."""
    P2 = _p2()
    out = {"models.json": json.loads(models_path(ctx.data).read_text())}
    for t in plan["order"]:
        r = P2.record_of(ctx, t)[0] if plan["songs"][t].get("carrier") else None
        if r is not None:
            out[f"search {t}"] = r
    rroot = root(ctx.data)
    for name in [B.MODEL] + [RA.ROW_ENTRY[c] for c in RA.CLASSES]:
        if not B.entry_json(name, rroot).exists():
            continue
        out[f"{name}/entry.json"] = json.loads(B.entry_json(name, rroot).read_text())
        if B.score_json(name, rroot).exists():
            out[f"{name}/score.json"] = json.loads(B.score_json(name, rroot).read_text())
        for t in plan["order"]:
            rp = B.clip_paths(name, t, rroot)[2]
            if rp.exists():
                out[f"{name}/{t}"] = json.loads(rp.read_text())
    return out


def page_groups(plan, fallbacks, same):
    """(Pure.) Each song's letter groups: one letter where it fell back or its two clips are identical (`same`: {tag:
    bool}), else its row's first and brd-model apart. -> {tag: [tuple of names]}."""
    out = {}
    for t in plan["order"]:
        first = plan["songs"][t]["entry"]
        out[t] = [(first, B.MODEL)] if (t in fallbacks or same.get(t)) else [(first,), (B.MODEL,)]
    return out


def page_words(ctx, songs):
    """What brda-1's page may not show: the board's words (entry names included) and every song's title, band,
    session, part id and tag."""
    from learn import board_page as P

    words = set(P.LEAK_WORDS) | {B.MODEL, B.REBUILD, B.SPLIT}
    try:
        board = B.load_board(ctx.root)
        words |= P.leak_words(board, ctx.root, (B.MODEL, B.REBUILD, B.SPLIT))
    except (SystemExit, OSError, KeyError, ValueError):
        pass
    for t, s in songs.items():
        words |= {t, str(s.get("title") or ""), str(s.get("band") or ""), str(s.get("session") or ""),
                  str(s.get("id") or "")}
    return {w for w in words if len(w) > 3}


def do_page(ctx):
    """Page brda-1 (zero renders): every running song once and 2 repeats, two letters (a fallback on one), blind, the
    regular layout, the letters balanced within class; no hold. The key, the page and reads.jsonl under the board root.
    -> the key."""
    import numpy as np

    from learn import board_page as P

    P2 = _p2()
    rid, broot = B.READ_REALAMP, ctx.root
    kp = B.key_path(rid, broot)
    if kp.exists():
        raise SystemExit(f"{kp} exists: a page is built once")
    P2.require_no_stop(ctx)
    ents = entries_sealed(ctx)
    plan, plan_sha = P2.require_plan_seal(ctx)
    why = B.render_path_refusal(path_docs(ctx, plan))
    if why:
        raise SystemExit(f"{rid}: {why}: stop (amendment 1)")
    kept = kept_songs(ctx)
    rroot = root(ctx.data)
    fb = set()
    for name in {plan["songs"][t]["entry"] for t in plan["order"]}:
        fb |= set((ents[name][0].get("fallbacks") or {}))
    refs, clips, same = {}, {}, {}
    for t in plan["order"]:
        why = song_files_refusal(t, rroot)
        if why or B.file_sha(B.song_dir(t, rroot) / B.SONG_FILES["place"]) != plan["songs"][t]["files"]["place.json"]:
            raise SystemExit(f"{t}: the song's files are not the plan's ({why})")
        first = plan["songs"][t]["entry"]
        clips[t] = {}
        for n in (first, B.MODEL):
            ref, cp = P.clip_paths(t, n, rroot)
            if not cp.exists():
                raise SystemExit(f"{t}: {n}'s card is not rendered")
            refs[t], clips[t][n] = np.load(ref), np.load(cp)
        same[t] = bool(np.array_equal(clips[t][first], clips[t][B.MODEL]))
    groups = page_groups(plan, fb, same)
    songs = [{"tag": t, "kind": "real", "class": plan["songs"][t]["cls"]} for t in plan["order"]]
    names = [B.MODEL] + [RA.ROW_ENTRY[c] for c in RA.CLASSES if any(s["class"] == c for s in songs)]
    items = P.order_items_n(songs, names, groups, B.PAGE_SEED, P.sitting_of(rid))
    audio, levels = {}, {}
    for it in items:
        card = {"ref": refs[it["tag"]], **{L: clips[it["tag"]][grp[0]] for L, grp in it["letters"].items()}}
        lev, info, lufs, off = P.level_group(card)
        if off:
            raise SystemExit(f"{it['tag']}: letters {off} are off the Song's loudness after levelling: stop and audit")
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        for k, y in lev.items():
            audio[f"{it['id']}-{k}"] = y
    shown = [{**it, "n": it["card"]} for it in items]
    got = P.write_pages(B.page_dir(rid, broot), P.intro("read", len(items)), P.cards_html(shown, len(items)), shown,
                        audio, P.read_js(), "Song Tone Check", page_words(ctx, kept))
    rps = {B.render_path_of(d) for d in path_docs(ctx, plan).values()}
    key = {"schema": B.SCHEMAS["key"], "read": rid, "names": names, "rows": {c: list(B.REALAMP_ROWS[c])
                                                                             for c in RA.CLASSES},
           "runs": plan["rows"], "seed": B.PAGE_SEED, "sitting": P.sitting_of(rid), "letters": 2, "build": got["build"],
           "items": items, "levels": levels, "alone": False, "fallbacks": sorted(fb),
           "groups": {t: [list(g) for g in v] for t, v in sorted(groups.items())},
           "balance": P.letter_balance(items, names), "plan_sha256": plan_sha,
           "render_path": sorted(rps)[0] if len(rps) == 1 else None, "roots": {t: "board-realamp" for t in plan["order"]}}
    kp.parent.mkdir(parents=True, exist_ok=True)
    kp.write_text(json.dumps(key, indent=1) + "\n")
    B.append_read({"read": rid, "event": "page", "names": names, "key_sha256": B.file_sha(kp),
                   "page_sha256": got["page_sha256"], "cards": len(items), "first_hearings": P.first_hearings(items)},
                  broot)
    return key


def attach_scores(cards, key, rroot):
    """Each card's J0 by the score (beside): {first: J0 half B, second: ...} and its halves from the entries'
    score.json, the card's own row pair."""
    docs = {}
    for c in cards:
        a, b = B.REALAMP_ROWS[c["cls"]]
        for n in (a, b):
            if n not in docs:
                p = B.score_json(n, rroot)
                docs[n] = json.loads(p.read_text()).get("songs", {}) if p.exists() else {}
        ra, rb = docs[a].get(c["tag"]), docs[b].get(c["tag"])
        if ra and rb:
            c["j0"] = {a: ra["j0"], b: rb["j0"]}
            c["j0_by_half"] = {h: {a: ra["j0_by_half"][h], b: rb["j0_by_half"][h]} for h in ("A", "B")}
    return cards


def board_line(out, cls):
    """(Pure.) A class row's board line: its code, and on BRDA-above or BRDA-below the band agreement (amendment 2;
    no band named)."""
    note = (out.get("bands", {}).get(cls) or {}).get("note_public")
    return f"{out['codes'][cls]}{'; ' + note if note else ''}"


def card_lags(ctx, plan):
    """Beside: each song's stored lag and its cards' re-estimates (zero renders), flagged beyond 1 ms."""
    out = {}
    for t in plan["order"]:
        ests = []
        for name in (plan["songs"][t]["entry"], B.MODEL):
            rp = B.clip_paths(name, t, root(ctx.data))[2]
            if rp.exists():
                r = json.loads(rp.read_text())
                ests.append(r.get("lag_estimate"))
        stored = int(json.loads((B.song_dir(t, root(ctx.data)) / B.SONG_FILES["place"]).read_text())["lag"])
        ok = [e for e in ests if isinstance(e, int)]
        out[t] = {"stored": stored, "estimates": ests,
                  "flagged": (not ok) or any(abs(e - stored) > RA.LAG_FLAG for e in ok)}
    return out


def read_groups(plan, songs, report):
    """(Pure.) The beside rows' song groups: by fold, the fold-2-only row, by source, by tier, by brd-model's view of
    the session, by bleed (the backing's, split at the median), the fallbacks out."""
    tags = [t for t in plan["order"] if not (report.get(t) or {}).get("fallback")]
    g = {}
    for t in tags:
        s = songs[t]
        g.setdefault(f"fold {s['fold']}", []).append(t)
        if s["fold"] == RA.PRODUCT_FOLD:
            g.setdefault("fold-2-only row", []).append(t)
        g.setdefault(f"source {s['source']}", []).append(t)
        g.setdefault(f"tier {s['tier']}", []).append(t)
        seen = ((s.get("seen_by") or {}).get("brd_model")) or "not seen"
        g.setdefault(f"brd-model saw: {seen}", []).append(t)
        if RA.double_takes(s.get("part", ""), s.get("backing_tracks") or []):
            g.setdefault("double of the part in the backing", []).append(t)
    bl = sorted((songs[t].get("backing_bleed_db"), t) for t in tags if songs[t].get("backing_bleed_db") is not None)
    if bl:
        mid = bl[len(bl) // 2][0]
        g["bleed under the median"] = [t for v, t in bl if v < mid]
        g["bleed at or over the median"] = [t for v, t in bl if v >= mid]
    return g


def seen_by_counts(songs, tags):
    """(Pure.) seen_by over the deciding songs: how many each source saw (counts only)."""
    out = {}
    for t in tags:
        for k, v in sorted((songs[t].get("seen_by") or {}).items()):
            if v in (None, False, [], ""):
                continue
            label = f"{k}: {v}" if isinstance(v, str) and k == "brd_model" else k
            out[label] = out.get(label, 0) + 1
    return out


def do_read(ctx, answers_file, sim_draws=B.POWER_DRAWS):
    """brda-1's read (zero renders), once: per class row the deciding row at 90%, coded by BRDA_TABLE; no hold; beside
    the power at the count, the clustered rows, the groups, seen_by, bleed, the tally and the score. -> read.json."""
    from learn import board_page as P
    from learn import ear_eat as EE

    P2 = _p2()
    rid, broot = B.READ_REALAMP, ctx.root
    kp = B.key_path(rid, broot)
    if not kp.exists():
        raise SystemExit(f"{rid}: no key")
    if B.read_json(rid, broot).exists():
        raise SystemExit(f"{rid}: read.json exists: a page is read once")
    why = B.read_once_refusal(B.read_log(broot), rid)
    if why:
        raise SystemExit(why)
    why = B.seal_refusal(ctx.ledger(), RA.KEY_READ, B.file_sha(kp))
    if why:
        raise SystemExit(f"{rid}: {why}")
    key = json.loads(kp.read_text())
    plan, _ = P2.require_plan_seal(ctx)
    why = B.render_path_refusal({"key": key, **path_docs(ctx, plan)})
    if why:
        raise SystemExit(f"{rid}: {why}: stop (amendment 1)")
    raw = pathlib.Path(answers_file).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{answers_file}: build {ex.get('build')}, this page's is {key['build']}")
    answers = ex.get("answers") or {}
    cards = attach_scores(P.read_cards(key, answers, {}), key, root(ctx.data))
    n_first = P.first_hearings(key["items"])
    got, need = B.answered(cards), B.min_read(n_first)
    if got < need:
        B.append_read({"read": rid, "event": "void", "key_sha256": B.file_sha(kp), "first_hearings": n_first,
                       "answered": got, "cant_judge": B.cant_judge(cards), "unanswered": B.unanswered(cards)}, broot)
        raise SystemExit(f"BRDA-void ({rid}): {got} of {n_first} first hearings answered, under {need}: finish the page")
    songs = kept_songs(ctx)
    for t in songs:
        pp = B.song_dir(t, root(ctx.data)) / B.SONG_FILES["place"]
        if pp.exists():
            songs[t] = {**songs[t], "backing_bleed_db": json.loads(pp.read_text()).get("backing_bleed_db")}
    report = json.loads(P2.answers_path(ctx.data, PAGE).read_text())
    runs = {c: bool((key.get("runs") or {}).get(c, {}).get("runs")) for c in RA.CLASSES}
    groups = read_groups(plan, songs, report["songs"])
    clusters = {"band": {t: songs[t]["band"] for t in plan["order"]},
                "session": {t: songs[t]["session"] for t in plan["order"]}}
    out = RA.brda1_outcome(cards, n_first, runs, groups=groups, clusters=clusters, sim_draws=sim_draws,
                           bands={t: songs[t]["band"] for t in plan["order"]})
    dec_tags = {c: sorted({x["tag"] for x in cards if x["cls"] == c and not x.get("repeat")} - set(key["fallbacks"]))
                for c in RA.CLASSES}
    B.answers_path(rid, broot).write_text(raw)
    body = {"schema": SCHEMAS_C2["read"], "read": rid, "build": key["build"], **out,
            "cells": {c: next(x for x in B.BRDA_TABLE if x["code"] == out["codes"][c]) for c in RA.CLASSES},
            "bests": {c: B.brda_row_best(c, out["codes"][c]) for c in RA.CLASSES},
            "deciding_songs": {c: len(v) for c, v in dec_tags.items()},
            "seen_by": {c: seen_by_counts(songs, v) for c, v in dec_tags.items()},
            "bleed": {t: {"backing_db": songs[t].get("backing_bleed_db"), "census_db": songs[t].get("census_bleed_db")}
                      for t in plan["order"]},
            "tally": report.get("tally"), "fallbacks": key["fallbacks"], "rows_run": key.get("runs"),
            "lags": card_lags(ctx, plan),
            "board_lines": {c: board_line(out, c) for c in RA.CLASSES},
            "residuals": RA.READ_RULE["beside"][-1], "key_sha256": B.file_sha(kp),
            "answers_sha256": B.file_sha(B.answers_path(rid, broot)), "device": answers.get("device"),
            "loader": answers.get("_loader"), "first_hearings": n_first, "answered": got,
            "render_path": key.get("render_path"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    B.read_json(rid, broot).write_text(json.dumps(body, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "read", "names": key["names"], "codes": out["codes"],
                   "band_notes": {c: (out["bands"].get(c) or {}).get("note_public") for c in RA.CLASSES},
                   "rows": {c: out["rows"][c] for c in RA.CLASSES}, "key_sha256": body["key_sha256"],
                   "first_hearings": n_first, "answered": got}, broot)
    return body


def outcome_lines(r):
    """(Pure.) brda-1's outcome text per class row: the code, its cell's next, the row, the power at the count, the
    note, and the beside rows (by the score where they say so)."""
    out = []
    for c in RA.CLASSES:
        cell = (r.get("cells") or {}).get(c) or {}
        row = (r.get("rows") or {}).get(c)
        a, b = (r.get("pairs") or {}).get(c, B.REALAMP_ROWS[c])
        out.append(f"{c} row ({a} over {b}): {r['codes'][c]}; {cell.get('then')}")
        if row:
            out.append(f"  heard: share {row.get('share')} (90% {row.get('lo90')} to {row.get('hi90')}) on "
                       f"{row.get('cards')} songs; above/ties/below {row.get('above')}/{row.get('ties')}/"
                       f"{row.get('below')}; closeness gap {row.get('closeness_gap')}; {row.get('reading')}")
            out.append(f"  by the score (beside): ln(J0 first / J0 second) half B {row.get('j0_mean')} "
                       f"[{row.get('j0_lo90')}, {row.get('j0_hi90')}]")
        pw = (r.get("power") or {}).get(c)
        if pw:
            out.append(f"  power at the count ({pw['n']} songs, tie {pw['tie']}): {pw['power']}"
                       f"{'; ' + pw['note'] if pw.get('note') else ''}")
        for name, x in ((r.get("beside") or {}).get(c) or {}).items():
            if x:
                out.append(f"  beside, {name}: share {x.get('share')} [{x.get('lo90')}, {x.get('hi90')}] on "
                           f"{x.get('cards')} songs; {x.get('reading')}")
        bd = (r.get("bands") or {}).get(c)
        if bd:
            if bd.get("note"):
                out.append(f"  band agreement (amendment 2): {bd['note']}")
            out.append("  share by band: " + "; ".join(f"{b} {v['songs']} songs {v['share']:.2f}"
                                                       for b, v in bd["by_band"].items()))
            w, cb = bd.get("without_largest") or {}, bd.get("clustered_by_band") or {}
            out.append(f"  without the largest band ({bd['largest']}, {bd['largest_songs']} of {bd['songs']}): "
                       f"share {w.get('share')} [{w.get('lo90')}, {w.get('hi90')}] on {w.get('cards')} songs; "
                       f"{w.get('reading')}")
            out.append(f"  clustered by band ({bd['bands']} bands): share {cb.get('share')} [{cb.get('lo90')}, "
                       f"{cb.get('hi90')}]; {cb.get('reading')}; power at the band count "
                       f"{bd['power_at_band_count']['power']} beside the song count's")
        t = (r.get("tally") or {}).get(c)
        if t:
            out.append(f"  the move tally (amendment 11): {t}")
    out.append(f"residuals: {r.get('residuals')}")
    return out


def outcome_seal(r, sha):
    """(Pure.) phase_board_read_brda-1_outcome's row: the codes, the rows' counts and shares, the power; no title."""
    return {"read_sha256": sha, "codes": r["codes"], "bests": r.get("bests"),
            "rows": {c: (None if not x else {k: x.get(k) for k in ("cards", "above", "ties", "below", "share", "lo90",
                                                                     "hi90", "reading", "j0_mean", "closeness_gap")})
                     for c, x in (r.get("rows") or {}).items()},
            "power": {c: (None if not p else p["power"]) for c, p in (r.get("power") or {}).items()},
            "notes": r.get("notes"), "deciding_songs": r.get("deciding_songs"), "render_path": r.get("render_path"),
            "board_lines": r.get("board_lines"),
            "bands": {c: (None if not x else {"bands": x["bands"], "largest_songs": x["largest_songs"],
                                               "songs": x["songs"], "agrees": x["agrees"],
                                               "power_at_band_count": x["power_at_band_count"]["power"]})
                      for c, x in (r.get("bands") or {}).items()}}


def do_outcome(ctx):
    rj = B.read_json(B.READ_REALAMP, ctx.root)
    if not rj.exists():
        raise SystemExit(f"{B.READ_REALAMP} is not read yet")
    r = json.loads(rj.read_text())
    return "\n".join(outcome_lines(r)) + "\n" + json.dumps({RA.KEY_READ_OUT: outcome_seal(r, B.file_sha(rj))},
                                                           indent=1)


# --- the command line ----------------------------------------------------------------------------------------------------

C2_STEPS = ("intake", "build", "scope", "scope-answers", "separate", "model", "model-render", "models", "rebuild-di",
            "fold-smoke", "carriers",
            "plan", "search", "answers", "render", "score", "page", "read", "outcome", "declare")


def run_c2(a):
    """One C2 step."""
    if a.cmd == "declare":
        print(json.dumps({RA.KEY_C2: RA.c2_declaration(), RA.KEY_C2_AMEND: RA.c2_amend_declaration()}, indent=1,
                         ensure_ascii=False))
        return
    if a.cmd == "model-render":
        print(f"BRDA-1 MODEL-RENDER: {model_render(a.dir, B.render_path_id(a.path))}")
        return
    ctx = make_ctx(a.data_dir)
    if a.cmd == "intake":
        tiers = tuple(RA.DEFAULT_TIERS) + tuple(t for t in (a.tier or []) if t not in RA.DEFAULT_TIERS)
        doc, sha = do_intake(ctx, tiers, a.allow_released)
        print(f"BRDA-1 INTAKE DONE: {doc['counts']} at tiers {doc['tiers']} (released allowed: {doc['allow_released']})")
        print(json.dumps({RA.KEY_INTAKE: intake_seal(doc, sha)}, indent=1))
    elif a.cmd == "build":
        doc, sha = do_build(ctx)
        print(json.dumps({RA.KEY_BUILD: build_seal(doc, sha)}, indent=1))
    elif a.cmd == "scope":
        key = do_scope(ctx)
        print(f"BRDA-1 SCOPE PAGE DONE: {len(key['items'])} cards, build {key['build']} -> {scope_root(ctx.data)}/page "
              f"(files.json); key sha256 {B.file_sha(scope_root(ctx.data) / 'key.json')}")
    elif a.cmd == "scope-answers":
        doc, sha = do_scope_answers(ctx, a.answers)
        print(json.dumps({RA.KEY_SCOPE: scope_seal(doc, sha, json.loads(intake_path(ctx.data).read_text()))}, indent=1))
    elif a.cmd == "separate":
        print(f"BRDA-1 SEPARATE DONE: {do_separate(ctx)} songs separated")
    elif a.cmd == "model":
        print(f"BRDA-1 MODEL DONE: {do_model(ctx)} songs")
    elif a.cmd == "models":
        doc, sha = do_models(ctx)
        print(f"BRDA-1 MODELS DONE: {len(doc['songs'])} presets at {doc['commit'][:12]}, rows {doc['rows']}; for "
              f"{RA.KEY_MODELS}: sha256 {sha}")
    elif a.cmd == "fold-smoke":
        print(json.dumps(do_fold_smoke(ctx), indent=1))
    elif a.cmd == "rebuild-di":
        doc, sha = do_rebuild_di(ctx)
        print(f"BRDA-1 REBUILD-DI DONE: {len(doc['songs'])} songs; rebuild.json sha256 {sha}")
    elif a.cmd == "carriers":
        doc, sha = do_carriers(ctx)
        print(f"BRDA-1 CARRIERS DONE: fallbacks {len(doc['fallbacks'])}; carriers.json sha256 {sha}")
    elif a.cmd == "plan":
        plan, sha = do_plan(ctx)
        print(f"BRDA-1 PLAN DONE: {len(plan['songs'])} songs ({len(plan['fallbacks'])} fallbacks), rows "
              f"{plan['rows']}; for {RA.KEY_PLAN}: sha256 {sha}, commit {plan['commit']}")
    elif a.cmd == "search":
        n, refused = do_search(ctx, a.shard, a.first, a.rerun)
        print(f"BRDA-1 SEARCH DONE {a.shard[0]}/{a.shard[1]}: {n} renders; refused {refused}", flush=True)
    elif a.cmd == "answers":
        rep = do_answers(ctx)
        print(f"BRDA-1 ANSWERS: fallbacks {len(rep['fallbacks'])}, {rep['renders']} renders, tally {rep['tally']}; for "
              f"{RA.KEY_ENTRY}: {json.dumps({'entries': rep['entries'], 'plan_sha256': rep['plan_sha256']})}")
    elif a.cmd == "render":
        do_render(ctx, a.shard)
    elif a.cmd == "score":
        print(f"BRDA-1 SCORE DONE: {do_score(ctx)}")
    elif a.cmd == "page":
        key = do_page(ctx)
        print(f"BRDA-1 PAGE DONE: build {key['build']}, {len(key['items'])} cards; for {RA.KEY_READ}: key.json sha256 "
              f"{B.file_sha(B.key_path(B.READ_REALAMP, ctx.root))}")
    elif a.cmd == "read":
        out = do_read(ctx, a.answers)
        print(f"BRDA-1 READ DONE: {out['codes']}; read.json sha256 {B.file_sha(B.read_json(B.READ_REALAMP, ctx.root))}")
    elif a.cmd == "outcome":
        print(do_outcome(ctx))


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_realamp_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--data-dir", default=None)
    c.add_argument("--workers", type=int, default=4)
    c.set_defaults(fn=cmd_census)
    s = sub.add_parser("seal")
    s.add_argument("--data-dir", default=None)
    s.set_defaults(fn=cmd_seal)
    for name in C2_STEPS:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "intake":
            p.add_argument("--tier", action="append", choices=list(RA.FLAG_TIERS),
                           help="add a tier beyond the default (the user's yes first)")
            p.add_argument("--allow-released", action="store_true",
                           help="ignore the 2026-10-28 release rule (the user's yes first)")
        if name in ("search", "render"):
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        if name in ("read", "scope-answers"):
            p.add_argument("--answers", required=True)
        if name == "model-render":
            p.add_argument("dir")
            p.add_argument("--path", required=True)
        p.set_defaults(fn=run_c2)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
