"""brd-dial's DRT (the plan's A4): does the pilot's dial net transfer from plugin renders to real amps? Zero renders,
about 200 separations (`board_dial.DRT_DECISIONS`, the orchestrator's technical calls of 2026-12-17; ledger
phase_board_dial_freeze_amend). The labelled real-amp units (BKS's 40 parts on 3 amps, a seeded draw of about 80 GOAT
and 80 cap1 parts) in a pilot backing, separated by the product's X-LANCE call, read by the held-out crossed cells'
5-seed ensembles against Cen, per (unit, amp) row on its own C2 or C2r label.

    MAIN=$HOME/projects/neuraldsp-preset-generator/.venv/bin/python
    MSST=~/ndsp-presets/tools/msst-venv/bin/python
    $MAIN -m learn.dial_drt draw --data-dir D            # -> realamp/draw.json (once; seal phase_board_dial_realamp_draw)
    $MAIN -m learn.dial_drt mix --data-dir D             # each part's real-amp section in its sealed backing and mix
    $MSST -u -m learn.dial_drt separate --data-dir D     # X-LANCE at batch 1 (one MPS job, never beside a render)
    $MAIN -m learn.dial_drt features --data-dir D        # the fans' features (stem and mix mels, loudness, lag)
    $MSST -m learn.dial_drt read --data-dir D            # -> realamp/drt.json (once; seal phase_board_dial_realamp)
    $MAIN -m learn.dial_drt outcome --data-dir D         # after the report's seal and audit -> realamp/outcome.json
                                                         #    (once; seal phase_board_dial_realamp_outcome)

Every step refuses unless origin/main's ledger holds the pilot's amendment (`dial_fans.guard_amend`), the freeze's
amendment equal to `board_dial.freeze_amend()`, and the pilot's sealed report and outcome with a cell where DRT applies;
every step after the draw also needs the draw's seal. Writes go under <data>/board-dial/realamp/ only. Standard library at
import. Tests: tests/test_dial_drt.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import time

from learn import board_dial as D

SCHEMA = {k: f"dial-drt-{k}-1" for k in ("draw", "record", "outcome")}
DRT_CELLS_FROM = ("DHR-wide", "DHR-drive-grow", "DHR-drive-freeze")   # the DHR cells whose then is DRT


def drt_root(data=None):
    return D.root(data) / "realamp"


def drt_paths(data=None):
    r = drt_root(data)
    return {"root": r, "draw": r / "draw.json", "mix": r / "mix", "stems": r / "stems", "features": r / "features",
            "rows": r / "rows", "preds": r / "preds", "record": r / "drt.json"}


# --- the pure parts -----------------------------------------------------------------------------------------------------------

def h12(key):
    return hashlib.sha256(str(key).encode()).hexdigest()[:12]


def session_of(di):
    """(Pure.) A DI file's recording session in the comparable names: its folder (a multitrack's), else itself (a GOAT
    item)."""
    return di.rsplit("/", 1)[0] if di.lower().endswith(".wav") else di


def player_of(set_, prt):
    """(Pure.) A part's player in comparable names (F1): a cap1 DI's GOAT player (its `player` field), else the unit's
    band (GOAT's 'GOAT playerN', BKS's band); `full_controls_c3r.player_of`'s rule."""
    if set_ == "cap1":
        pl = prt.get("player")
        return D.norm_band(f"GOAT {pl}" if pl and not str(pl).startswith("GOAT ") else pl)
    return D.norm_band(prt.get("band"))


def group_players(windows):
    """(Pure.) {group: {comparable player names}} of the bank pool's windows (a window's player, else its band)."""
    out = {}
    for w in windows:
        out.setdefault(w["group"], set()).add(D.norm_band(w.get("player") or w.get("band")))
    return out


def parts_of(units, labels, players):
    """(Pure.) DRT's parts: each labelled (unit, amp) row of DRT_SETS grouped by unit. units: read_units's rows; labels:
    {(unit, amp): {"output_key", ...}}; players: group_players's. -> [{"id", "unit", "set", "di", "session", "band",
    "player", "groups", "cls", "bases", "rows": [{"amp", "label"}], "audio": {"sd", "track", "start_s"}}] by id."""
    by = {}
    for u in units:
        if u["set"] not in D.DRT_SETS or (u["unit"], u["amp"]) not in labels:
            continue
        prt = u["prt"]
        pl = player_of(u["set"], prt)
        p = by.setdefault(u["unit"], {"id": h12(f"drt|{u['unit']}"), "unit": u["unit"], "set": u["set"],
                                      "di": prt["di"], "session": session_of(prt["di"]), "band": prt.get("band"),
                                      "player": pl, "groups": D.player_groups(pl, players),
                                      "cls": prt.get("cls"), "rows": [],
                                      "audio": {"sd": prt["sd"], "track": prt["track"], "start_s": prt["start_s"]}})
        p["rows"].append({"amp": u["amp"], "label": labels[(u["unit"], u["amp"])]["output_key"]})
    out = []
    for p in by.values():
        p["rows"].sort(key=lambda r: D.AMPS.index(r["amp"]))
        p["bases"] = sorted(D.capture_bases(r["label"] for r in p["rows"]))
        out.append(p)
    return sorted(out, key=lambda p: p["id"])


def cell_infos(rows, backing_session):
    """(Pure.) DRT_HELD_RULE's training side of each crossed cell. rows: the pilot's example table (with folds);
    backing_session: {example id: its backing's session}. -> {"g|f": drt_cell_info}."""
    by = {r["id"]: r for r in rows}
    out = {}
    for g, f in D.PHASE0_CELLS:
        tr, _ = D.pilot_split(rows, g, f)
        out[f"{g}|{f}"] = D.drt_cell_info([{"di": by[i]["di"], "centre": by[i]["centre"],
                                            "backing_session": backing_session[i]} for i in tr], g)
    return out


def backing_pool(examples, sections):
    """(Pure.) The pilot's backing sections by player group: {group: [{"sid", "session", "band", "start_s"}]} (each
    once, sorted)."""
    out = {}
    for e in examples:
        b = e["backing"]
        out.setdefault(e["group"], {})[b["sid"]] = {k: b[k] for k in ("sid", "session", "band", "start_s")}
    return {g: [v[k] for k in sorted(v)] for g, v in sorted(out.items())}


def part_draw(p, infos, pool, seed=D.DIAL_SEED):
    """(Pure.) One drawn part's backing and mix (DRT_DECISIONS 3): a player group whose backings keep a cell holding
    the part out (a seeded choice when both do), a section of it outside the part's own session and band, the fan
    mix rule's draws; then the cells that hold it out by all three. -> the part with "backing", the mix keys and
    "held"."""
    from learn import board_retrain as T

    rng = random.Random(f"{seed}|drt|{p['id']}")
    groups = D.drt_backing_groups(p, infos)
    if not groups:
        raise SystemExit(f"{p['unit']}: no cell holds it out")
    g = rng.choice(groups)
    secs = [s for s in pool.get(g, []) if T.backing_out({"session": p["session"], "band": p["band"]}, s) is None]
    if not secs:
        raise SystemExit(f"{p['unit']}: no backing of group {g} outside its own session or band")
    sec = rng.choice(secs)
    mix = {"g2r_db": rng.uniform(*T.MIX["g2r_db"]), "mid_lufs": rng.uniform(*T.MIX["mid_lufs"]),
           "mastered": rng.random() < T.MIX["master_p"], "pan": rng.uniform(*T.MIX["pan"])}
    q = dict(p, backing=dict(sec, group=g), **mix)
    q["held"] = D.drt_held_cells({**q, "backing_session": sec["session"]}, infos)
    if not q["held"]:
        raise SystemExit(f"{p['unit']}: no cell holds it out with its backing")
    return q


def draw_doc(parts, infos, pool, seed=D.DIAL_SEED):
    """(Pure.) draw.json's body: every part's eligibility (a cell holds it out by DI file and label, and some group's
    backings keep one), the drawn parts (`board_dial.drt_pick_parts`) with their backings, mixes and held cells, and
    the counts."""
    elig = [dict(p, eligible=bool(D.drt_held_cells(p, infos, backing=False)) and bool(D.drt_backing_groups(p, infos)))
            for p in parts]
    pick = set(D.drt_pick_parts(elig, seed=seed))
    drawn = [part_draw(p, infos, pool, seed) for p in elig if p["id"] in pick]
    by_set = {s: {"parts": sum(p["set"] == s for p in elig), "eligible": sum(p["set"] == s and p["eligible"]
                                                                              for p in elig),
                  "drawn": sum(p["set"] == s for p in drawn), "rows": sum(len(p["rows"]) for p in drawn
                                                                            if p["set"] == s),
                  "held_by_one_cell": sum(p["set"] == s and len(p["held"]) == 1 for p in drawn),
                  "held_by_more": sum(p["set"] == s and len(p["held"]) > 1 for p in drawn)}
              for s in D.DRT_SETS}
    return {"schema": SCHEMA["draw"], "key": D.KEY_REALAMP_DRAW, "rule": D.DRT_HELD_RULE, "decisions": D.DRT_DECISIONS,
            "by": D.DRT_BY, "parts": drawn, "counts": by_set,
            "held_cells": {c: sum(c in p["held"] for p in drawn) for c in sorted(infos)},
            "separations": len(drawn), "renders": 0}


def combine(readouts):
    """(Pure.) DRT_READ_RULE: the held cells' readouts of one row averaged: knob medians and switch probabilities by
    mean, a mic by the most common pick (a tie: the smaller index), p(crunch) by mean."""
    def mean(xs):
        return sum(xs) / len(xs)
    out = {"cont": {}, "sw": {}, "cat": {}, "cls_p": mean([r["cls_p"] for r in readouts])}
    for k in readouts[0]["cont"]:
        out["cont"][k] = mean([r["cont"][k] for r in readouts])
    for k in readouts[0]["sw"]:
        out["sw"][k] = mean([r["sw"][k] for r in readouts])
    for k in readouts[0]["cat"]:
        votes = [r["cat"][k] for r in readouts]
        out["cat"][k] = min(set(votes), key=lambda v: (-votes.count(v), v))
    return out


def held_ids(cells_train, held):
    """(Pure.) Cen's training ids for a part: the union of its held cells' training ids, sorted."""
    return sorted({i for c in held for i in cells_train[c]})


# --- the guards -----------------------------------------------------------------------------------------------------------------

def guard(data=None, entry=None, draw=True):
    """The pilot's amendment, the freeze's amendment equal to this code's, the pilot's sealed report and outcome with a
    cell whose then is DRT; draw: the draw's seal too. -> (the ledger entry, the pilot's read paths, its outcome)."""
    from learn import board as B
    from learn import dial_fans as DF
    from learn import dial_read as R
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    DF.guard_amend(data, e)
    got = (e or {}).get(D.KEY_FREEZE_AMEND)
    if got is None:
        raise SystemExit(f"origin/main's ledger has no {D.KEY_FREEZE_AMEND}: merge DRT's amendment first")
    if got != D.freeze_amend():
        raise SystemExit(f"origin/main's {D.KEY_FREEZE_AMEND} is not this code's: the code moved after the seal")
    rp = R.sealed_pilot(data, e)
    why = PP.seal_refusal(e, D.KEY_PILOT_OUT, B.file_sha(rp["outcome"]) if rp["outcome"].exists() else "none")
    if why:
        raise SystemExit(why)
    out = json.loads(rp["outcome"].read_text())
    if out["code"] not in DRT_CELLS_FROM:
        raise SystemExit(f"the pilot's cell {out['code']} does not lead to DRT")
    if draw:
        p = drt_paths(data)["draw"]
        why = PP.seal_refusal(e, D.KEY_REALAMP_DRAW, B.file_sha(p) if p.exists() else "none")
        if why:
            raise SystemExit(why)
    return e, rp, out


def sealed_draw(data=None, entry=None):
    guard(data, entry)
    return json.loads(drt_paths(data)["draw"].read_text())


def pilot_side(data=None, entry=None):
    """The pilot's example table (folds), its backing sessions and centres, and each crossed cell's training ids."""
    from learn import dial_fans as DF
    from learn import dial_read as R

    rows, loader, cents = R.fan_inputs(D.PILOT_PART, data, entry)
    dr = DF.sealed_draw(D.PILOT_PART, data, entry)
    bs = {e["id"]: e["backing"]["session"] for e in dr["examples"]}
    train = {f"{g}|{f}": D.pilot_split(rows, g, f)[0] for g, f in D.PHASE0_CELLS}
    return rows, loader, cents, dr, bs, train


# --- the commands ---------------------------------------------------------------------------------------------------------------

def cmd_draw(a):
    """draw.json once (zero renders, zero separations); prints its sha256 for phase_board_dial_realamp_draw."""
    from learn import board as B
    from learn import dial_read as R
    from learn import full_controls_c3r as C3R
    from learn import ladder_ear as LE

    from learn import dial_fans as DF

    guard(a.data_dir, draw=False)
    rows, _, _, dr, bs, _ = pilot_side(a.data_dir)
    st = C3R.state()
    pool, _, _, _ = DF.bank_files(a.data_dir)
    parts = parts_of(C3R.read_units(st), LE.labels(st), group_players(pool["windows"]))
    doc = draw_doc(parts, cell_infos(rows, bs), backing_pool(dr["examples"], dr.get("sections") or {}))
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    p = drt_paths(a.data_dir)["draw"]
    R.write_once(p, doc)
    print(f"DRT DRAW: {doc['counts']}; for the ledger's {D.KEY_REALAMP_DRAW}: {{\"sha256\": \"{B.file_sha(p)}\"}}")


def cmd_mix(a):
    """Each drawn part's real-amp section (pipeline_fix.real_amp_track) in its sealed backing (the pilot's bank array)
    and mix (stem_pairs.mix_of), stored as FLAC (resumable)."""
    import numpy as np

    from learn import dial_fans as DF
    from learn import pipeline_fix as P
    from learn import stem_pairs as SP

    doc = sealed_draw(a.data_dir)
    pth = drt_paths(a.data_dir)
    bank = DF.fan_paths(D.PILOT_PART, a.data_dir)["bank"]
    done = DF.rows_by_id(pth["rows"], "mix")
    for p in doc["parts"]:
        if p["id"] in done:
            continue
        DF.disk_guard()
        y = np.asarray(P.real_amp_track(p["audio"]["sd"], p["audio"]["track"], p["audio"]["start_s"]), np.float64)
        if len(y) < SP.N_SEC:
            raise SystemExit(f"{p['unit']}: {len(y)} samples, under {SP.N_SEC}")
        mid, gains = SP.mix_of(y, np.load(bank / f"{p['backing']['sid']}.npy"),
                               {"id": p["id"], **{m: p[m] for m in DF.MIX_KEYS}})
        dec, scale = DF.flac_write(pth["mix"] / f"{p['id']}.flac", mid)
        DF.append_fan_row(pth["rows"] / "mix.jsonl", {"id": p["id"], "mix_sha256": SP.mid_sha(dec), "mix_scale": scale,
                                                       "gains": gains, "track_lufs": DF.render_lufs(y[:SP.N_SEC])[0]})
    print(f"DRT MIX DONE: {len(doc['parts'])} parts", flush=True)


def cmd_separate(a):
    """Each mix through the product's X-LANCE call at batch 1 (`dial_fans.separate_batch` with one mid), the stem as
    FLAC (resumable). One MPS job, never beside a render."""
    from learn import dial_fans as DF
    from learn import direct_stems as DS
    from learn import stem_pairs as SP
    from learn import trusted_data as TD

    doc = sealed_draw(a.data_dir)
    pth = drt_paths(a.data_dir)
    mixes = DF.rows_by_id(pth["rows"], "mix")
    miss = [p["id"] for p in doc["parts"] if p["id"] not in mixes]
    if miss:
        raise SystemExit(f"{len(miss)} parts not mixed yet")
    DF.sep_machine_check()
    sep = DS.stem_separator(TD.SEP, a.device)
    done = DF.rows_by_id(pth["rows"], "sep")
    t0 = time.time()
    todo = [p for p in doc["parts"] if p["id"] not in done]
    for j, p in enumerate(todo):
        DF.disk_guard()
        if j % 25 == 0:
            DF.sep_machine_check()
        mid = DF.flac_read(pth["mix"] / f"{p['id']}.flac", mixes[p["id"]]["mix_scale"])
        s0 = time.time()
        stem = DF.separate_batch(sep, [mid])[0]
        dec, scale = DF.flac_write(pth["stems"] / f"{p['id']}.flac", stem)
        DF.append_fan_row(pth["rows"] / f"sep-{a.device}.jsonl",
                          {"id": p["id"], "batch": 1, "seconds": time.time() - s0, "stem_sha256": SP.mid_sha(dec),
                           "stem_scale": scale, "problems": SP.stem_problems(dec), "mix_sha256": SP.mid_sha(mid)})
    print(f"DRT SEPARATE DONE: {len(todo)} in {time.time() - t0:.0f} s", flush=True)


def cmd_features(a):
    """Each separated part's features as the fans' (`dial_read.window_inputs`: the stem's and the mix's mel halves,
    half loudness, the stem's lag input) -> features/<id>.npz (resumable)."""
    import numpy as np

    from learn import dial_fans as DF
    from learn import dial_read as R

    doc = sealed_draw(a.data_dir)
    pth = drt_paths(a.data_dir)
    mixes, sep = DF.rows_by_id(pth["rows"], "mix"), DF.rows_by_id(pth["rows"], "sep")
    bad = [i for i, r in sep.items() if r["problems"]]
    if bad:
        raise SystemExit(f"stems with problems: {bad[:5]}")
    done = DF.rows_by_id(pth["rows"], "features")
    pth["features"].mkdir(parents=True, exist_ok=True)
    for p in doc["parts"]:
        if p["id"] in done:
            continue
        if p["id"] not in sep:
            raise SystemExit(f"{p['id']} not separated yet")
        stem = DF.flac_read(pth["stems"] / f"{p['id']}.flac", sep[p["id"]]["stem_scale"]).astype(np.float64)
        mix = DF.flac_read(pth["mix"] / f"{p['id']}.flac", mixes[p["id"]]["mix_scale"]).astype(np.float64)
        x, lu, lg = R.window_inputs(stem, mix)
        np.savez(pth["features"] / f"{p['id']}.npz", x=x, lufs=lu, lag=lg)
        DF.append_fan_row(pth["rows"] / "features.jsonl", {"id": p["id"]})
    print(f"DRT FEATURES DONE: {len(doc['parts'])} parts", flush=True)


def truth_of(label_settings, amp):
    """A (unit, amp) row's label in the nets' unit space (`dial_fans.encode_named`)."""
    from learn import dial_fans as DF
    from learn import full_space as F
    from learn import local_objective as LO

    c, cm, s, sm, k, km, _ = F.encode(LO.tdict(label_settings), amp)
    return DF.encode_named(c, cm, s, sm, k, km)


def read_cells(doc, preds, truths, consts):
    """(Pure.) dial_read.gate_set's cells for DRT: one per part (its own Cen, from its held cells), its rows on their
    amps. preds: {row id: combined readout}; truths: {row id: encode_named}; consts: {part id: cell_consts}."""
    cells = {}
    for p in doc["parts"]:
        test = []
        for r in p["rows"]:
            rid = f"{p['id']}|{r['amp']}"
            if rid not in preds:
                continue
            test.append({"id": rid, "di": p["di"], "label": r["label"], "group": p["set"], "render_lufs": None,
                         "cls": p["cls"], "amp": r["amp"], **truths[rid]})
        cells[p["id"]] = {"test": test, "consts": consts[p["id"]], "set": p["set"], "held_n": len(p.get("held") or [])}
    return cells


def record_doc(doc, cells, preds, pilot_report, after_2b=False, n=1000):
    """(Pure apart from the bootstrap.) drt.json's body: every head's gate (A1, Cen at the predicted class), the DRT
    heads (`board_dial.drt_heads` of the pilot's Holm ship list) with their one-sided p and Holm, the code and the
    removals (`board_dial.drt_record`), the class AUC and BKS alone beside."""
    from learn import dial_read as R

    heads = [h for h in R.all_heads() if h != D.CLASS_HEAD]
    every = R.gate_set(cells, preds, heads, n)
    pilot_ships = pilot_report["every_head"]["holm_preview"]["ships"]
    dh = D.drt_heads(pilot_ships)
    ps = {h: (D.one_sided_p(R.gate_rows_of(cells, preds, h), every[h], D.HOLM_BOOT)
              if every.get(h) and every[h]["ships"] else None) for h in dh}
    rec = D.drt_record(dh, {h: every.get(h) for h in dh}, ps, every, after_2b)
    cls = R.gate_set(cells, preds, [D.CLASS_HEAD], n)[D.CLASS_HEAD]
    bks = {k: v for k, v in cells.items() if v["set"] == D.DRT_FULL_SET}
    one = {k: v for k, v in cells.items() if v.get("held_n") == 1}
    more = {k: v for k, v in cells.items() if (v.get("held_n") or 0) > 1}
    rec.update({"schema": SCHEMA["record"], "key": D.KEY_REALAMP, "every_head": every, "p_one_sided": ps,
                "pilot_ships": list(pilot_ships), "decided_worse": sorted(h for h, g in every.items()
                                                                           if D.decided_worse(g)),
                "beside": {"class_auc": cls, "bks_alone": R.gate_set(bks, preds, dh, n) if bks else {},
                           "held_by_one_cell": R.gate_set(one, preds, dh, n) if one else {},
                           "held_by_more": R.gate_set(more, preds, dh, n) if more else {},
                           "report_only": True},
                "counts": {"parts": len(cells), "rows": sum(len(c["test"]) for c in cells.values()),
                           "by_set": {s: sum(len(c["test"]) for c in cells.values() if c["set"] == s)
                                      for s in D.DRT_SETS}},
                "decisions": D.DRT_DECISIONS, "by": D.DRT_BY, "renders": 0, "separations": len(doc["parts"])})
    return rec


def cmd_read(a):
    """drt.json once: each part's rows predicted by its held cells' ensembles of the pilot's picked net (p100), Cen from
    those cells' training centres, the gates and DRT's cell. Prints its sha256 for phase_board_dial_realamp."""
    if a.after_2b:                                   # F3: before anything heavy
        raise SystemExit(AFTER_2B_REFUSED)
    import numpy as np
    import torch

    from learn import board as B
    from learn import dial_fans as DF
    from learn import dial_net as N
    from learn import dial_read as R

    doc = sealed_draw(a.data_dir)
    _, rp, _ = guard(a.data_dir)
    pth = drt_paths(a.data_dir)
    feats = DF.rows_by_id(pth["rows"], "features")
    miss = [p["id"] for p in doc["parts"] if p["id"] not in feats]
    if miss:
        raise SystemExit(f"{len(miss)} parts without features")
    rep = json.loads(rp["report"].read_text())
    net = json.loads(rp["pick"].read_text())["net"]
    lag = net == D.NETS[1]
    seeds = json.loads(rp["seeds"].read_text())["seeds"]
    rows, _, cents, _, _, train = pilot_side(a.data_dir)
    from learn import full_controls_c3r as C3R
    from learn import ladder_ear as LE

    labels = {v["output_key"]: v for v in LE.labels(C3R.state()).values()}
    by_cell = {}
    for p in doc["parts"]:
        for c in p["held"]:
            by_cell.setdefault(c, []).append(p)
    raw = {}                                               # {row id: [per held cell readout]}
    for c in sorted(by_cell):
        g, f = c.split("|")
        sts = [torch.load(rp["nets"] / net / "p100" / f"{g}-{f}-s{s}.pt") for s in range(seeds)]
        nets = [N.load(st, lag) for st in sts]
        for p in by_cell[c]:
            z = np.load(pth["features"] / f"{p['id']}.npz")
            by_amp, _ = R.input_calls(nets, lag, z["x"], z["lufs"], z["lag"], [r["amp"] for r in p["rows"]])
            for amp, ro in by_amp.items():
                raw.setdefault(f"{p['id']}|{amp}", []).append(ro)
    preds = {rid: combine(v) for rid, v in raw.items()}
    truths, consts = {}, {}
    for p in doc["parts"]:
        consts[p["id"]] = R.cell_consts(R.cen_rows(rows, held_ids(train, p["held"]), cents))
        for r in p["rows"]:
            truths[f"{p['id']}|{r['amp']}"] = truth_of(labels[r["label"]]["settings"], r["amp"])
    pth["preds"].mkdir(parents=True, exist_ok=True)
    (pth["preds"] / "preds.json").write_text(json.dumps(preds, indent=1, sort_keys=True) + "\n")
    cells = read_cells(doc, preds, truths, consts)
    rec = record_doc(doc, cells, preds, rep, False, R.READ_BOOT)
    rec.update({"net": net, "seeds": seeds, "pilot_report_sha256": B.file_sha(rp["report"]),
                "draw_sha256": B.file_sha(pth["draw"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    R.write_once(pth["record"], rec)
    print(f"DRT READ: {rec['code']}; removed {rec['removed']}; for the ledger's {D.KEY_REALAMP}: {{\"sha256\": "
          f"\"{B.file_sha(pth['record'])}\"}} (the report; its cell takes effect only with {D.KEY_REALAMP_OUT}, after "
          f"the audit)")


AFTER_2B_REFUSED = ("the read after Phase 2b is refused: Phase 2b is not coded yet (its own nets, record and key come "
                    "with it; the PR #745 review's F3)")


def outcome(data=None, entry=None, log=print):
    """DRT_OUTCOME_RULE (F6): outcome.json once, after drt.json's sha256 is origin/main's phase_board_dial_realamp (and
    the audit has read it): the cell, the heads removed and the report's sha256. Its sha256 and code are sealed as
    phase_board_dial_realamp_outcome."""
    from learn import board as B
    from learn import dial_read as R
    from learn import product_parity as PP

    e, _, _ = guard(data, entry)
    pth = drt_paths(data)
    why = PP.seal_refusal(e, D.KEY_REALAMP, B.file_sha(pth["record"]) if pth["record"].exists() else "none")
    if why:
        raise SystemExit(why)
    rec = json.loads(pth["record"].read_text())
    doc = {"schema": SCHEMA["outcome"], "key": D.KEY_REALAMP_OUT, "code": rec["code"], "removed": rec["removed"],
           "then": rec["then"], "report_sha256": B.file_sha(pth["record"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    out = R.drt_outcome_path(data)
    R.write_once(out, doc)
    log(f"DRT OUTCOME: {doc['code']}; for the ledger's {D.KEY_REALAMP_OUT}: {{\"sha256\": \"{B.file_sha(out)}\", "
        f"\"code\": \"{doc['code']}\"}}")
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.dial_drt", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("draw", "mix", "separate", "features", "read", "outcome"):
        p = sub.add_parser(c)
        p.add_argument("--data-dir", default=None)
        if c == "separate":
            p.add_argument("--device", default="mps")
        if c == "read":
            p.add_argument("--after-2b", action="store_true",
                           help="DRT once more after Phase 2b: refused until Phase 2b is coded (F3)")
    a = ap.parse_args(argv)
    if a.cmd == "outcome":
        outcome(a.data_dir)
        return
    {"draw": cmd_draw, "mix": cmd_mix, "separate": cmd_separate, "features": cmd_features, "read": cmd_read}[a.cmd](a)


if __name__ == "__main__":
    main()
