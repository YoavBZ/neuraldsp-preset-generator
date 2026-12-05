"""T-C's census (C1; the next-tracks plan's C1 as amended; ledger `board` `phase_board_realamp`, sealed as
`phase_board_realamp_census`). Zero renders, zero downloads, CPU only.

    $MAIN -m learn.board_realamp_run census --data-dir ~/ndsp-presets [--workers 4]
    $MAIN -m learn.board_realamp_run seal --data-dir ~/ndsp-presets      # the ledger row (hashes and counts only)

Reads the stored catalogues and crop records (the label table, held-out sets 1 to 3, sets 4 and 5), the session audio
on disk (frame powers only, cached under <data>/board-realamp/census-cache), D0's K3 folds, C3r's training rows
(brd-model's) and the sealed lists; writes <data>/board-realamp/census.json once. Rules: `learn/board_realamp.py`.
census.json stays private (titles, bands, paths); the ledger gets its sha256 and counts."""

import argparse
import hashlib
import json
import os
import pathlib
import time

from learn import board as B
from learn import board_realamp as RA
from learn import board_rebuild as RB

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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_realamp_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--data-dir", default=None)
    c.add_argument("--workers", type=int, default=4)
    c.set_defaults(fn=cmd_census)
    s = sub.add_parser("seal")
    s.add_argument("--data-dir", default=None)
    s.set_defaults(fn=cmd_seal)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
