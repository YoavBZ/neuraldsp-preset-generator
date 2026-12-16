"""brd-one's two search checks, the runner (SRCH_RUNNER; ledger `board` `phase_board_one` declares them under
`search_checks`, `phase_board_one_srch` seals their records, `phase_board_one_srch_outcome` their read; the rules and
tables in `learn/board_one.py`: DRIVE_RULE, DRIVE_READ, DRV_TABLE, CUT_RULE, CUT_READ, SCUT_TABLE, SEARCH_TABLE).

    $MAIN -m learn.board_one_srch plan --data-dir ~/ndsp-presets                   # zero renders: plan.json, once
    $MAIN -u -m learn.board_one_srch drive --shard k/3 --data-dir ~/ndsp-presets   # DRV: the stage, trims, the score
    $MAIN -u -m learn.board_one_srch cut --shard k/3 --data-dir ~/ndsp-presets     # SCUT: the trim at 100, the score
    $MAIN -m learn.board_one_srch records --data-dir ~/ndsp-presets                # zero renders: records.json, once
    $MAIN -m learn.board_one_srch summary --data-dir ~/ndsp-presets                # zero renders: the raw numbers
    ... the raw hand-back, the audit, records.json's sha256 sealed under phase_board_one_srch on origin/main, then:
    $MAIN -m learn.board_one_srch outcome --data-dir ~/ndsp-presets                # zero renders: outcome.json, once

Every step refuses unless origin/main's ledger holds `phase_board_one` equal to `board_one.declaration()` and HEAD is
on origin/main with nothing uncommitted under learn/ or scripts/; every step after `plan` also needs HEAD to be
plan.json's commit. Render steps check the decided render path (`board_tame_run.path_gate`), the stock and model data
and each song's stored files against plan.json, the disk guard (15 GB) and the machine check (no separation beside, a
render slot, at most 3 render servers). Writes go under <data>/board-one/srch/ only, each record once; the stored runs
are read only. A coded stop of one check (stop-drv.json, stop-scut.json) halts that check's steps; the other goes on.

**DRV** (`drive/<set>/<tag>/`; the 21 built crunch songs: brdd-1's 13, `board_one.BRDR1_CRUNCH`'s 8): on the song's
stored carrier and stem with the search's judge (J0, half A) in one renderer process primed with the stored answer:
the stored answer as the reference (within START_TOL of the record's fresh final, one rerun, else a reference miss:
the song is dropped from the deciding interval and counted, and its drive rows are the stored answer); then
`drive_stage` (the incumbent and each drive pedal flipped, the three drive controls re-tuned at a quarter, then an
eighth) and `drive_fine` (the incumbent, eighth steps only); then brd-tame's steps at 0.05 (`board_tame_run.trim_rung`)
on the drive answer and, for brdr-1, on the stored answer (brdd-1's stored-trim is TMK's sealed trim-0.05 preset, the
same steps on the same record). Score: the rows `ROWS_DRV` through the true DI on half B (lag 0, `board.judge_truth`),
2 renders a distinct preset; the control (the stored answer) within SCORE_TOL of its stored J0, else dropped.

**SCUT** (`cut/<set>/<tag>/`; TMK's 32 songs): the stored search replayed (strict, zero renders); step 1's best among
its first 100 evaluations (the stored checkpoint, checked against the replay); brd-model's gate (`board_tame_run.ship`);
the reference (that state within START_TOL of its stored step-1 value, one rerun, else a reference miss); brd-tame's
steps at 0.05 along the replayed path up to that state, over step 1's searched dims less the gate. Score: control,
shipped (TMK's trim-0.05 preset, sha256 checked against phase_board_tame_trim_records) and srch-cut, as DRV's.

Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_one as O  # noqa: E402  (stdlib at import)

SCHEMA = {k: f"board-one-srch-{k}-1" for k in ("plan", "drive", "cut", "score", "records", "outcome", "stop",
                                               "preset")}
SRCH_DIR = "srch"
CHECKS = ("drv", "scut")
DRV_SETS = ("brdd-1", "brdr-1")
SCUT_SETS = ("brda-1", "brdd-1")
CUT_CHECKPOINT = O.CUT_BUDGET                       # step 1's stored checkpoint at evaluation 100
STEPS = (0.25, 0.125)                               # the drive stage's steps, in unit space: a quarter, then an eighth
FINE_STEPS = (0.125,)                               # srch-drive-fine: the eighth only, no flip
DRIVE_PEDALS = (("drive1", "drive1Active", "drive1Drive"), ("drive2", "drive2Active", "drive2Gain"))
CONTROL = "control"
SHIPPED = "shipped"                                 # SCUT's base: TMK's trim-0.05 preset (product 0.7.140)
ROWS_DRV = (CONTROL, O.ROW_STORED_FORM, O.ROW_DRIVE, O.ROW_DRIVE_FINE, O.ROW_DRIVE_TRIM, O.ROW_STORED_TRIM)
ROWS_SCUT = (CONTROL, SHIPPED, O.ROW_CUT)
STOPS = {"drv": ("the plan's stored files or replay are not the stored run's", "a score that is not finite",
                 "a silent render"),
         "scut": ("the plan's stored files, replay or checkpoint are not the stored run's",
                  "a score that is not finite", "a silent render")}
RULES = {                                          # declared in plan.json before any render (the PR #731 review, F4)
    "reference_miss": ("a reference miss (the stored state, DRV's stored answer or SCUT's state at evaluation 100, not "
                       "within START_TOL of its stored search-half value after one rerun) is dropped from the deciding "
                       "interval and counted, its rows the stored answer (B2's and TMK's failed-measurement rule)"),
    "control_first": ("the control (the entry preset through the true DI, 2 renders) is rendered first, before any "
                      "search render; a control off its stored J0 by more than SCORE_TOL drops the song (the declared "
                      "rule) and its stage, trims and reference are not run, its rows the stored answer (DRV) or "
                      "TMK's shipped preset (SCUT); nothing from the true DI enters the search's choices"),
    "drops_reported": "drops are reported by cause (control, reference) and by set",
    "unsealed": ("brdr-1's entries/brd-rebuild/score.json (the control's stored J0) has no ledger seal of its own: its "
                 "sha256 is pinned in plan.json only; the brdr-1 plan and the brd-rebuild entry are checked against "
                 "phase_board_rebuild_plan and the entry's seal"),
    "beside_phase0": "drive and cut refuse while any PID in <data>/board-one/check/pids.txt is alive",
}
RENDERS_EXPECTED = {"drv": "about 200 to 400 a song (reference 2, stage about 40, level 4, one or two trims of 53 to "
                           "172, the score 2 a distinct preset): about 4k to 8k on 21 songs, above the declared 1.0k "
                           "because the trim-back beside row (the PR #730 review's finding 5) was added",
                    "scut": "about 70 to 180 a song: about 2.2k to 5.8k on 32 songs",
                    "note": "expectations, not limits; every hand-back reports the renders used"}


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# --- the paths and the write guard ---------------------------------------------------------------------------------------

def sroot(data=None):
    return O.data_root(data) / O.ROOT_DIR / SRCH_DIR


def plan_path(data=None):
    return sroot(data) / "plan.json"


def stop_path(check, data=None):
    return sroot(data) / f"stop-{check}.json"


def records_path(data=None):
    return sroot(data) / "records.json"


def outcome_path(data=None):
    return sroot(data) / "outcome.json"


def song_dir(check, s, t, data=None):
    return sroot(data) / ("drive" if check == "drv" else "cut") / s / t


def run_path(check, s, t, data=None):
    return song_dir(check, s, t, data) / ("drive.json" if check == "drv" else "cut.json")


def control_path(check, s, t, data=None):
    return song_dir(check, s, t, data) / "control.json"


def score_path(check, s, t, data=None):
    return song_dir(check, s, t, data) / "score.json"


def preset_path(check, s, t, row, data=None):
    return song_dir(check, s, t, data) / "presets" / f"{row}.json"


def write_refusal(p, data=None):
    """(Pure.) Every write lands under <data>/board-one/srch/."""
    try:
        pathlib.Path(p).resolve().relative_to(sroot(data).resolve())
    except ValueError:
        return f"{p} is outside {sroot(data)}: refused"
    return None


def save_once(p, obj, data=None):
    why = write_refusal(p, data)
    if why:
        raise SystemExit(why)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")
    tmp.replace(p)
    return p


def preset_sha(doc):
    from learn import board as B

    return hashlib.sha256(B.preset_bytes(B.preset_doc(int(doc["select"]), doc["settings"]))).hexdigest()


def save_same(p, doc, data=None):
    """A preset file written once, or left when it already holds the same preset (a resumed run finds its own)."""
    p = pathlib.Path(p)
    if p.exists():
        if preset_sha(read(p)) != preset_sha(doc):
            raise SystemExit(f"{p} holds another preset: refused")
        return p
    return save_once(p, doc, data)


class PlanProblem(Exception):
    """A plan-time problem of one check: the check is marked stopped in plan.json; the other goes on (F7)."""

    def __init__(self, reason, detail):
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = reason, detail


def mark_stop(check, reason, detail=None, data=None):
    """stop-<check>.json, once (no exit)."""
    p = stop_path(check, data)
    if not p.exists():
        save_once(p, {"schema": SCHEMA["stop"], "check": check, "reason": reason, "detail": detail,
                      "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)


def stop(check, reason, detail=None, data=None):
    """A coded stop of one check (`STOPS`): stop-<check>.json, once, then SystemExit."""
    mark_stop(check, reason, detail, data)
    raise SystemExit(f"STOPPED ({check}): {reason}: {detail}")


# --- never beside Phase 0 (F8) -------------------------------------------------------------------------------------------------

def phase0_pids_path(data=None):
    return O.data_root(data) / O.ROOT_DIR / O.CHECK_DIR / "pids.txt"


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def phase0_refusal(data=None, alive=None):
    """Why drive and cut may not render now: a PID listed in Phase 0's pids.txt (the first number of a line) is alive.
    A reused PID refuses too (the safe side)."""
    p = phase0_pids_path(data)
    if not p.exists():
        return None
    live = []
    for line in p.read_text().splitlines():
        tok = (line.split() or [""])[0]
        if tok.isdigit() and (alive or pid_alive)(int(tok)):
            live.append(int(tok))
    return f"Phase 0 is running (PIDs {sorted(set(live))} in {p}): not beside it" if live else None


def halt_if_stopped(check, data=None):
    if stop_path(check, data).exists():
        raise SystemExit(f"{stop_path(check, data)} exists: {check} is stopped; no new work")


# --- the drive stage (pure apart from `evaluate`) -------------------------------------------------------------------------------

def drive_dims(amp, pedals_on):
    """The three drive controls of one pedal state: input gain (C1a's range), the amp's level knob
    (`board_tame.LOCK_KNOB`) and the gain of each drive pedal that is on, in that order. -> [knob_ceiling.Dim]."""
    from learn import board_tame as T
    from learn import full_controls as F
    from learn.knob_ceiling import Dim

    m, k = T.LOCK_KNOB[amp].split("/")
    dims = [Dim("parameters", "inputGain", "cont", *F.GAIN_DB), Dim(m, k, "cont")]
    dims += [Dim(mod, gain, "cont") for mod, _, gain in DRIVE_PEDALS if mod in pedals_on]
    return dims


def is_on(settings, mod, switch):
    return str(settings.get(f"{mod}/{switch}", "false")).lower() in ("true", "1")


def pedal_states(answer):
    """(Pure.) The incumbent, then each drive pedal flipped. -> [(name, settings {"module/key": stored})]."""
    out = [("incumbent", dict(answer))]
    for mod, switch, _ in DRIVE_PEDALS:
        x = dict(answer)
        x[f"{mod}/{switch}"] = "false" if is_on(answer, mod, switch) else "true"
        out.append((mod, x))
    return out


def retune(evaluate, x, dims, steps, bound, log):
    """(Pure apart from `evaluate`.) A fixed-order coordinate pass per step: each dim tried at +-step in unit space,
    the best usable improvement on that dim taken at once. `log` collects every evaluation. -> (settings, value)."""
    from learn import knob_ceiling as K
    from learn import scratch_search as SS

    def ev(y):
        e = evaluate(y)
        log.append({"settings": dict(y), "value": e["value"], "peak_dbfs": e.get("peak_dbfs")})
        return e["value"] if not SS.usable(e["value"], e.get("peak_dbfs"), bound) else math.inf

    cur = dict(x)
    best = ev(cur)
    for step in steps:
        for d in dims:
            u = d.to_unit(cur.get(d.name, d.lo))
            cands = []
            for sgn in (step, -step):                    # +step first: the declared order, and the tie-break (F5)
                v = K.fmt(d.from_unit(u + sgn))
                if v != cur.get(d.name) and v not in cands:
                    cands.append(v)
            got = []
            for v in cands:
                y = dict(cur)
                y[d.name] = v
                got.append((ev(y), v))
            if got:
                v_best, v = min(got, key=lambda p: p[0])  # the first of equal values: +step
                if v_best < best:
                    best, cur = v_best, {**cur, d.name: v}
    return cur, best


def drive_stage(evaluate, answer, amp, bound):
    """(Pure apart from `evaluate(settings) -> {"value", "peak_dbfs"}`.) DRIVE_RULE: for the incumbent and each drive
    pedal flipped, the switch set and the three drive controls re-tuned at a quarter, then an eighth; the best usable
    state over all three by the search's judge, the incumbent on a tie. Beside, srch-drive-fine: the incumbent only,
    the eighth only. -> {"answer", "fine", "flip", "states", "evals"}."""
    from learn import scratch_search as SS

    log, states = [], []
    for name, x in pedal_states(answer):
        on = [mod for mod, sw, _ in DRIVE_PEDALS if is_on(x, mod, sw)]
        got, v = retune(evaluate, x, drive_dims(amp, on), STEPS, bound, log)
        states.append({"state": name, "settings": got, "value": v})
    vals = [{"value": s["value"], "peak_dbfs": None} for s in states]
    i = SS.best_index(vals, None)
    i = 0 if i is None else i
    fine_log = []
    fine, _ = retune(evaluate, dict(answer), drive_dims(amp, [m for m, sw, _ in DRIVE_PEDALS if is_on(answer, m, sw)]),
                     FINE_STEPS, bound, fine_log)
    return {"answer": states[i]["settings"], "flip": None if i == 0 else states[i]["state"], "fine": fine,
            "states": [{"state": s["state"], "value": s["value"]} for s in states], "evals": log + fine_log}


# --- the cut's state at evaluation 100 (pure apart from the replay) ---------------------------------------------------------

def cut_state(rec, rp):
    """(Pure.) Step 1's best among its first `CUT_CHECKPOINT` evaluations, from the replay, checked against the stored
    checkpoint; the replayed path up to it; step 1's dims less the gate. -> {"index", "settings", "value", "path",
    "specs"} or raises ValueError."""
    from learn import board_tame as T
    from learn import full_controls as F
    from learn import local_objective as LO
    from learn import scratch_search as SS

    s1 = rp["step1"]
    bound = rec["step1"]["bound"]
    evals = [{"value": v, "peak_dbfs": p} for v, p in zip(s1["values"], s1["peaks"])]
    i = SS.best_index(evals, bound, CUT_CHECKPOINT)
    cp = (rec.get("checkpoints") or rec["step1"].get("checkpoints") or {}).get(str(CUT_CHECKPOINT))
    if i is None or cp is None or cp["index"] != i:
        raise ValueError(f"the checkpoint at {CUT_CHECKPOINT} is not the replay's best ({i}, {cp and cp['index']})")
    st = LO.sdict(s1["x"][i])
    if st != cp["settings"]:
        raise ValueError("the checkpoint's settings are not the replay's")
    path = [LO.sdict(s1["x"][j]) for n, j in s1["accepted"] if n <= CUT_CHECKPOINT and j <= i]
    if not path or path[-1] != st:
        path.append(st)
    gate = {"/".join(k) for k in F.GATE_KEYS}
    specs = [d for d in s1["dims"] if f"{d['module']}/{d['key']}" not in gate]
    return {"index": i, "settings": st, "value": s1["values"][i], "path": path, "path_values": T.path_values(path),
            "specs": specs}


# --- the reads (pure) ---------------------------------------------------------------------------------------------------------

def deciding(s):
    return bool(s["control_ok"]) and not s.get("reference_miss")


def lns(songs, row, base, keep=deciding, half="B"):
    from learn import board_tame as T

    return {t: T.ln_of(s["j0"][row][half], s["j0"][base][half]) for t, s in sorted(songs.items()) if keep(s)}


def dropped(songs):
    """(Pure.) The drops by cause: a failed control first, then a reference miss."""
    return {"control": sorted(t for t, s in songs.items() if not s["control_ok"]),
            "reference": sorted(t for t, s in songs.items() if s["control_ok"] and s.get("reference_miss"))}


def dropped_by_set(songs):
    return {st: dropped({t: s for t, s in songs.items() if s["set"] == st})
            for st in sorted({s["set"] for s in songs.values()})}


def drv_read(songs, tq=None, stopped=False):
    """(Pure.) DRV. songs: {tag: {"set", "control_ok", "reference_miss", "flip", "j0": {row: {"A", "B"}}}}.
    Deciding: ln(J0_B srch-drive / J0_B stored-form) over the deciding songs, the 90% t interval, DRV_TABLE.
    Beside: the trim rows, the fine row, half A, by set, the flips, the jackknife. -> {"code", "read", "d", ...}."""
    from learn import product_stock as S

    if stopped:
        return {"code": O.B_code(O.drv_state(None, stopped=True), O.DRV_TABLE)}
    d = lns(songs, O.ROW_DRIVE, O.ROW_STORED_FORM)
    r = S.interval(list(d.values()), tq)
    code = O.B_code(O.drv_state(r), O.DRV_TABLE)

    def one(dd):
        x = S.interval(list(dd.values()), tq)
        return {"d": dd, "read": x, "code": O.B_code(O.drv_state(x), O.DRV_TABLE)}
    jk = {t: O.B_code(O.drv_state(S.interval([v for k, v in d.items() if k != t], tq)), O.DRV_TABLE) for t in d}
    return {"code": code, "read": r, "d": d,
            "dropped": dropped(songs), "dropped_by_set": dropped_by_set(songs),
            "beside": {"trimmed": one(lns(songs, O.ROW_DRIVE_TRIM, O.ROW_STORED_TRIM)),
                       "fine": one(lns(songs, O.ROW_DRIVE_FINE, O.ROW_STORED_FORM)),
                       "half_A": one(lns(songs, O.ROW_DRIVE, O.ROW_STORED_FORM, half="A")),
                       "by_set": {st: one({t: v for t, v in d.items() if songs[t]["set"] == st}) for st in DRV_SETS},
                       "flips": {t: s.get("flip") for t, s in sorted(songs.items()) if s.get("flip")},
                       "jackknife": {"codes": jk, "same": all(c == code for c in jk.values())},
                       "carriers": O.DRIVE_CARRIERS}}


def scut_read(songs, tq=None, stopped=False):
    """(Pure.) SCUT: per class TMK's code (`board_tame.tmk_code`) on the 90% t interval of ln(J0_B srch-cut / J0_B
    shipped) over the class's deciding songs; SCUT_TABLE on the two. songs: {tag: {"cls", "control_ok",
    "reference_miss", "j0"}}. -> {"code", "classes": {cls: {"code", "read", "d"}}, ...}."""
    from learn import board_tame as T
    from learn import product_stock as S

    if stopped:
        return {"code": O.B_code(O.scut_state(None, stopped=True), O.SCUT_TABLE)}
    classes = {}
    for cls in O.CLASSES:
        mine = {t: s for t, s in songs.items() if s["cls"] == cls}
        d = lns(mine, O.ROW_CUT, SHIPPED)
        r = S.interval(list(d.values()), tq)
        classes[cls] = {"songs": len(mine), "d": d, "read": r, "code": T.tmk_code(r),
                        "against_stored": lns(mine, O.ROW_CUT, CONTROL), "dropped": dropped(mine),
                        "dropped_by_set": dropped_by_set(mine)}
    state = {"stopped": False, **{c: classes[c]["code"] for c in O.CLASSES}}
    return {"code": O.B_code(state, O.SCUT_TABLE), "classes": classes}


# --- the stored runs (read only) ---------------------------------------------------------------------------------------------

def brdr1_root(data=None):
    return O.data_root(data) / "board"


def brdr1_plan_path(data=None):
    return brdr1_root(data) / "rebuild" / "plan.json"


def brdr1_record_path(t, data=None):
    return brdr1_root(data) / "rebuild" / "runs" / t / "search.json"


def brdr1_entry_dir(data=None):
    return brdr1_root(data) / "entries" / "brd-rebuild"


def stored(s, t, data=None):
    """One song's stored paths: (record, entry preset, entry score, stored plan, brd-model's preset or None for
    brdr-1, whose start doc comes from its own loader)."""
    from learn import board_tame_built as TB

    if s == "brdr-1":
        e = brdr1_entry_dir(data)
        return {"search.json": brdr1_record_path(t, data), "entry_preset": e / "presets" / f"{t}.json",
                "entry_score": e / "score.json", "stored_plan": brdr1_plan_path(data)}
    return {"search.json": TB.record_path(s, t, data), "entry_preset": TB.entry_preset_path(s, t, data),
            "entry_score": TB.entry_score_path(s, data), "stored_plan": TB.stored_plan_path(s, data),
            "model_preset": TB.model_preset_path(s, t, data)}


def stored_files(s, t, data=None):
    return {k: file_sha(p) for k, p in stored(s, t, data).items()}


def set_order(s, data=None):
    """The check's songs of set s: brdr-1 `board_one.BRDR1_CRUNCH` (each crunch in its sealed plan, with a carrier and a
    record), the others their stored plan's order (`board_tame_built.set_songs`)."""
    from learn import board_tame_built as TB

    if s != "brdr-1":
        return list(TB.set_songs(s, data))
    plan = read(brdr1_plan_path(data))
    out = []
    for t in O.BRDR1_CRUNCH:
        sp = (plan or {}).get("songs", {}).get(t) or {}
        if sp.get("cls") != "crunch" or not sp.get("carrier") or not brdr1_record_path(t, data).exists():
            raise SystemExit(f"brdr-1 {t}: not a searched crunch song of the first board's sealed plan")
        out.append(t)
    return out


def scorer(s, t, data=None):
    """The true-DI scorer (zero renders to build): brdr-1 the first board's built song (lag 0, `judge_truth`), the
    others `board_tame_built.scorer`. -> (the DI, judge(y) -> {"A", "B"})."""
    from learn import board as B
    from learn import board_tame_built as TB

    if s == "brdr-1":
        parts = B.song_parts(t, B.board_root(data))
        return parts["di"], lambda y: B.judge_truth(parts["truth"], y, parts["di"])
    return TB.scorer(s, t, data)


def inputs(s, t, data=None):
    """(part, carrier float32, the stem blanked outside half A, brd-model's doc, the stem), every hash checked by the
    stored run's own loader."""
    from learn import board_tame_built as TB

    if s == "brdr-1":
        from learn import board_rebuild_run as BRR
        from learn import product_parity as PP

        # the first board's own loader; its seals are read from origin/main's ledger (origin/board is gone)
        return BRR.song_inputs(BRR.Ctx(data=data, ledger=PP.main_entry()), t, read(brdr1_plan_path(data)))
    return TB.song_inputs(s, t, data)


def model_pre(s, t, rec, doc, data=None):
    """brd-model's preset as `board_tame_run.ship` reads it: {"cls", "amp", "select", "settings"}."""
    from learn import board_tame_built as TB

    if s == "brdr-1":
        return {"cls": "crunch", "amp": rec["amp"], "select": int(doc["select"]), "settings": dict(doc["settings"])}
    return read(TB.model_preset_path(s, t, data))


def song_problems(s, t, rec, ep, score_song, pre):
    """(Pure.) Why a stored song is not the run its records say: no answer, the entry preset not the stored answer, or
    not the one its score scored, brd-model's preset of another class."""
    out = []
    if rec.get("refused") or "answer" not in rec or rec.get("fallback") is not None:
        return ["the stored search refused or fell back"]
    if int(ep["select"]) != int(rec["answer"]["select"]) or dict(ep["settings"]) != dict(rec["answer"]["settings"]):
        out.append("the entry's preset is not the stored answer")
    if preset_sha(ep) != (score_song or {}).get("preset_sha256"):
        out.append("the entry's preset is not the one its score scored")
    if pre is not None and pre.get("cls") not in (None, "crunch" if s != "brda-1" else "clean"):
        out.append(f"brd-model's preset is {pre.get('cls')}")
    return out


# --- the guards and the plan (zero renders) ------------------------------------------------------------------------------------

def guard(entry=None, code=None):
    from learn import board_one_check as C

    return C.guard(entry, code)


def run_guard(check=None, data=None, entry=None, code=None):
    from learn import board_tame_run as TR

    if check:
        halt_if_stopped(check, data)
        why = phase0_refusal(data)
        if why:
            raise SystemExit(why)
    _, head = guard(entry, code)
    plan = the_plan(data)
    why = TR.plan_commit_refusal(plan, head)
    if why:
        raise SystemExit(why)
    return plan


def records_refusal(entry, sha):
    rec = (entry or {}).get(O.KEY_SRCH)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"origin/main's ledger has no {O.KEY_SRCH} sha256: seal the records first"
    if rec["sha256"] != sha:
        return f"records.json's sha256 {sha[:12]} is not {O.KEY_SRCH}'s {rec['sha256'][:12]}"
    return None


def plan_song(check, s, t, data=None, lists=None, tmk=None, replay=None):
    """One song's plan entry (zero renders): its stored files, the control's stored J0 and preset hash, the replay's
    check (and SCUT's checkpoint), TMK's shipped preset's sha256 where read."""
    from learn import board_one_check as C
    from learn import board_tame as T

    paths = stored(s, t, data)
    rec, ep, sc = read(paths["search.json"]), read(paths["entry_preset"]), read(paths["entry_score"])
    pre = read(paths["model_preset"]) if "model_preset" in paths else None
    bad = song_problems(s, t, rec, ep, (sc or {}).get("songs", {}).get(t), pre)
    if bad:
        raise PlanProblem(STOPS[check][0], f"{s} {t}: {bad}")
    try:
        rp = (replay or T.replay)(rec, lists)
        cut = cut_state(rec, rp) if check == "scut" else None
    except (T.ReplayMismatch, ValueError) as e:
        raise PlanProblem(STOPS[check][0], f"{s} {t}: {e}")
    out = {"files": stored_files(s, t, data), "amp": rec["amp"], "select": int(rec["answer"]["select"]),
           "control_stored": dict(sc["songs"][t]["j0_by_half"]), "control_sha256": sc["songs"][t]["preset_sha256"],
           "stored_score_render_path": sc.get("render_path")}
    if check == "scut" or (check == "drv" and s == "brdd-1"):
        key = f"{s}/{t}/presets/{C.SHIPPED_RUNG}.json"
        p = C.tmk_root(data) / s / t / "presets" / f"{C.SHIPPED_RUNG}.json"
        if (tmk or {}).get(key) != (file_sha(p) if p.exists() else None):
            raise PlanProblem(STOPS[check][0], f"{s} {t}: TMK's shipped preset is not phase_board_tame_trim_records'")
        out["files"]["tmk_shipped"] = file_sha(p)
    if cut is not None:
        out["cut"] = {"index": cut["index"], "value": cut["value"], "path_states": len(cut["path"]),
                      "specs": len(cut["specs"])}
    return out


def brdr1_seals(entry, data=None):
    """(Zero renders; F2.) brdr-1's stored plan against phase_board_rebuild_plan and the brd-rebuild entry against its
    ledger seal, on origin/main's ledger. -> the record for plan.json; raises PlanProblem."""
    from learn import board as B

    want = ((entry or {}).get("phase_board_rebuild_plan") or {}).get("sha256")
    got = file_sha(brdr1_plan_path(data)) if brdr1_plan_path(data).exists() else None
    if not want or got != want:
        raise PlanProblem(STOPS["drv"][0], f"brdr-1's plan.json {str(got)[:12]} is not phase_board_rebuild_plan's "
                                           f"{str(want)[:12]}")
    e, sha, _ = B.load_entry("brd-rebuild", B.board_root(data))
    why = B.entry_seal_refusal(entry, e, sha)
    if why:
        raise PlanProblem(STOPS["drv"][0], f"brd-rebuild's entry: {why}")
    return {"plan_sha256": got, "plan_seal": "phase_board_rebuild_plan", "entry_sha256": sha,
            "entry_presets_sha256": e["presets_sha256"], "entry_seal": B.entry_key("brd-rebuild"),
            "score_sha256": file_sha(brdr1_entry_dir(data) / "score.json"), "score_seal": None}


def check_doc(check, sets, data, entry, lists, tmk, replay):
    """One check's plan part. -> {"order", "songs"[, "brdr1_seals"]}; raises PlanProblem."""
    order, songs, out = [], {}, {}
    if check == "drv":
        out["brdr1_seals"] = brdr1_seals(entry, data)
    for s in sets:
        try:
            tags = set_order(s, data)
        except SystemExit as e:
            raise PlanProblem(STOPS[check][0], str(e))
        for t in tags:
            songs.setdefault(s, {})[t] = plan_song(check, s, t, data, lists, tmk, replay)
            order.append([s, t])
    n = {st: len(songs.get(st, {})) for st in sets}
    want = ({st: v["songs"] for st, v in O.DRIVE_SONGS.items()} if check == "drv"
            else dict(O.declaration()["search_checks"]["cut"]["songs"]))
    if n != want:
        raise PlanProblem(STOPS[check][0], f"songs {n}, declared {want}")
    return {"order": order, "songs": songs, **out}


def plan_doc(data=None, entry=None, head=None, stock=None, path_id=None, lists=None, tmk=None, replay=None):
    """plan.json's body. A plan-time problem of one check marks that check stopped (`stopped`); the other goes on."""
    from learn import board_one_check as C
    from learn import product_parity as PP
    from learn import product_rebuild as PR
    from learn import product_stock as S

    want = PP.wanted_path(entry) if path_id is None else path_id
    lists = PR.default_lists() if lists is None else lists
    tmk = C.tmk_presets(data) if tmk is None else tmk
    checks = {}
    for check, sets in (("drv", DRV_SETS), ("scut", SCUT_SETS)):
        try:
            checks[check] = check_doc(check, sets, data, entry, lists, tmk, replay)
        except PlanProblem as p:
            checks[check] = {"order": [], "songs": {}, "stopped": {"reason": p.reason, "detail": p.detail}}
    return {"schema": SCHEMA["plan"], "phase": O.KEY, "keys": {"records": O.KEY_SRCH, "outcome": O.KEY_SRCH_OUT},
            "commit": head, "render_path": want, "stock": S.stock_now(data) if stock is None else stock,
            "drv": checks["drv"], "scut": checks["scut"], "rules": RULES, "steps": list(STEPS),
            "fine_steps": list(FINE_STEPS), "checkpoint": CUT_CHECKPOINT, "eps": _eps(), "score_tol": O.SCORE_TOL,
            "tmk_records_sha256": C.TMK_RECORDS_SHA, "renders_expected": RENDERS_EXPECTED,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def _eps():
    from learn import board_tame as T

    return T.EPS


def do_plan(data=None, entry=None, code=None):
    entry, head = guard(entry, code)
    if plan_path(data).exists():
        raise SystemExit(f"{plan_path(data)} exists: written once")
    doc = plan_doc(data, entry, head)
    save_once(plan_path(data), doc, data)
    for check in CHECKS:                                 # F7: only the failing check is stopped
        if doc[check].get("stopped"):
            mark_stop(check, doc[check]["stopped"]["reason"], doc[check]["stopped"]["detail"], data)
    return doc, file_sha(plan_path(data))


def the_plan(data=None):
    p = plan_path(data)
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    return json.loads(p.read_text())


def song_checks(check, s, t, plan, data=None):
    from learn import product_parity as PP
    from learn import product_stock as S

    want = plan[check]["songs"][s][t]["files"]
    now = stored_files(s, t, data)
    if "tmk_shipped" in want:
        from learn import board_one_check as C

        now["tmk_shipped"] = file_sha(C.tmk_root(data) / s / t / "presets" / f"{C.SHIPPED_RUNG}.json")
    bad = sorted(f for f in set(want) | set(now) if want.get(f) != now.get(f))
    if bad:
        raise SystemExit(f"{s} {t}: the stored files changed since the plan ({bad})")
    why = S.stock_refusal(plan["stock"], S.stock_now(data))
    if why:
        raise SystemExit(why)
    PP.disk_guard()
    PP.machine_check()


# --- the reference (renders) --------------------------------------------------------------------------------------------------

def reference(mk, x32, sel, judge, canon, settings, stored_value):
    """The state rendered in a primed process within START_TOL of its stored value, one rerun. -> (cache or None on a
    miss, record, renders)."""
    from learn import board_tame as T
    from learn import board_tame_run as TR
    from learn import scratch_search as SS

    renders, rec = 0, None
    for attempt in range(1 + TR.REFERENCE_RERUNS):
        ev = TR.Evaluator(mk, x32, sel, judge, canon, settings, cache={})
        try:
            e = ev(settings)
        finally:
            renders += ev.renders
            ev.close()
        miss = abs(T.loss(e["value"], stored_value))
        rec = {"value": e["value"], "stored": stored_value, "ln": miss, "attempt": attempt}
        if miss <= SS.START_TOL:
            return ev.cache, rec, renders
    return None, rec, renders


def trim(mk, x32, sel, judge, canon, prime, cache, answer, pre, start, specs, path_vals, bound, model_level, amp,
         finals, louds):
    """brd-tame's steps at 0.05 on `answer` (`board_tame_run.trim_rung`). -> (preset doc, record, renders)."""
    from learn import board as B
    from learn import board_tame as T
    from learn import board_tame_run as TR

    r = TR.trim_rung(mk, x32, sel, judge, canon, prime, cache, TR.ship(answer, pre), start, specs, path_vals, T.EPS,
                     bound, model_level, amp, pre["cls"], finals, louds)
    doc = B.preset_doc(int(pre["select"]), pre["settings"]) if r["result"] is None else B.preset_doc(int(sel),
                                                                                                    r["result"])
    return doc, {"kept": r["kept"], "fallback": r["reason"] if r["result"] is None else None,
                 "renders": r["renders"], "preset_sha256": preset_sha(doc)}, r["renders"]


# --- DRV: one song (renders) ---------------------------------------------------------------------------------------------------

def drive_song(s, t, plan, data=None, make=None, lists=None, log=print, song_inputs=None, stage=None, control_ok=True):
    """One song's drive stage and trims, written once to drive.json with its presets; a failed control (F1) or a
    reference miss runs no stage and no trim, every row the stored answer. -> drive.json's body."""
    from learn import board as B
    from learn import board_one_check as C
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import board_tame as T
    from learn import board_tame_run as TR
    from learn import local_objective as LO
    from learn import product_rebuild as PR

    out = run_path("drv", s, t, data)
    if out.exists():
        return read(out)
    rec = read(stored(s, t, data)["search.json"])
    part, x32, ref, doc, stem = (song_inputs or inputs)(s, t, data)
    pre = model_pre(s, t, rec, doc, data)
    amp, sel = rec["amp"], int(rec["answer"]["select"])
    answer = rec["answer"]["settings"]
    lists = PR.default_lists() if lists is None else lists
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    canon = TR.canon_of(amp)
    mk = make or TR.path_gate(plan)
    bound = rec["step1"]["bound"]
    if control_ok:
        cache, refrec, renders = reference(mk, x32, sel, judge, canon, answer, rec["final_fresh"]["value"])
    else:
        cache, refrec, renders = None, None, 0
    rows, body = {}, {"schema": SCHEMA["drive"], "set": s, "tag": t, "amp": amp, "reference": refrec,
                      "control_drop": not control_ok, "reference_miss": bool(control_ok and cache is None)}
    rows[O.ROW_STORED_FORM] = B.preset_doc(sel, TR.ship(answer, pre))
    if cache is None:
        for row in (O.ROW_DRIVE, O.ROW_DRIVE_FINE, O.ROW_DRIVE_TRIM, O.ROW_STORED_TRIM):
            rows[row] = rows[O.ROW_STORED_FORM]
        body.update(stage=None, trims=None)
    else:
        ev = TR.Evaluator(mk, x32, sel, judge, canon, answer, cache=cache)
        try:
            st = (stage or drive_stage)(ev, answer, amp, bound)
        finally:
            renders += ev.renders
            ev.close()
        rows[O.ROW_DRIVE] = B.preset_doc(sel, TR.ship(st["answer"], pre))
        rows[O.ROW_DRIVE_FINE] = B.preset_doc(sel, TR.ship(st["fine"], pre))
        rp = T.replay(rec, lists)
        start, specs = rec["start_settings"], rec["searched_dims"]
        model_level = TR.loudness(mk, pre["select"], pre["settings"], amp, pre["cls"])
        renders += model_level["renders"]
        finals, louds, trims = {}, {}, {}
        if s == "brdd-1":
            p = read(C.tmk_root(data) / s / t / "presets" / f"{C.SHIPPED_RUNG}.json")
            rows[O.ROW_STORED_TRIM] = B.preset_doc(int(p["select"]), p["settings"])
            trims[O.ROW_STORED_TRIM] = {"from": "TMK's sealed trim-0.05 preset", "renders": 0}
        else:
            s_doc, trims[O.ROW_STORED_TRIM], n = trim(mk, x32, sel, judge, canon, answer, cache, answer, pre, start,
                                                      specs, rp["path_values"], bound, model_level, amp, finals, louds)
            renders += n
            rows[O.ROW_STORED_TRIM] = s_doc
        if st["answer"] == answer:                         # F3: the stage kept the answer: the same trim, no renders
            rows[O.ROW_DRIVE_TRIM] = rows[O.ROW_STORED_TRIM]
            trims[O.ROW_DRIVE_TRIM] = {"from": "stored-trim: the stage kept the answer", "renders": 0}
        else:
            pv = T.path_values(rp["path"] + [st["answer"]])      # the stored path, then the drive answer
            rows[O.ROW_DRIVE_TRIM], trims[O.ROW_DRIVE_TRIM], n = trim(
                mk, x32, sel, judge, canon, st["answer"], cache, st["answer"], pre, start, specs, pv, bound,
                model_level, amp, finals, louds)
            renders += n
        body.update(stage={k: st[k] for k in ("flip", "states")} | {"evaluations": len(st["evals"]),
                                                                     "answer": LO.sdict(LO.tdict(st["answer"])),
                                                                     "fine": st["fine"]},
                    model_level=model_level, trims=trims)
    body.update(presets={row: preset_sha(d) for row, d in rows.items()}, renders=renders,
                time=time.strftime("%Y-%m-%d %H:%M:%S"))
    for row, d in rows.items():
        save_same(preset_path("drv", s, t, row, data), {**d, "amp": amp, "row": row}, data)
    save_once(out, body, data)
    log(f"DRIVE {s} {t}: flip {body['stage'] and body['stage']['flip']}, control "
        f"{'DROPPED' if body['control_drop'] else 'ok'}, reference {'miss' if body['reference_miss'] else 'ok'}; "
        f"{renders} renders")
    return body


# --- SCUT: one song (renders) --------------------------------------------------------------------------------------------------

def cut_song(s, t, plan, data=None, make=None, lists=None, log=print, song_inputs=None, control_ok=True):
    """One song's cut: the state at evaluation 100, its reference and brd-tame's steps at 0.05; a failed control (F1)
    runs no reference and no trim, the row TMK's shipped preset. -> cut.json's body."""
    from learn import board as B
    from learn import board_one_check as C
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import board_tame as T
    from learn import board_tame_run as TR
    from learn import product_rebuild as PR

    out = run_path("scut", s, t, data)
    if out.exists():
        return read(out)
    rec = read(stored(s, t, data)["search.json"])
    part, x32, ref, doc, stem = (song_inputs or inputs)(s, t, data)
    pre = model_pre(s, t, rec, doc, data)
    amp, sel = rec["amp"], int(rec["answer"]["select"])
    lists = PR.default_lists() if lists is None else lists
    cs = cut_state(rec, T.replay(rec, lists))
    if cs["index"] != plan["scut"]["songs"][s][t]["cut"]["index"]:
        raise SystemExit(f"{s} {t}: the state at 100 is not the plan's")
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    canon = TR.canon_of(amp)
    mk = make or TR.path_gate(plan)
    if control_ok:
        cache, refrec, renders = reference(mk, x32, sel, judge, canon, cs["settings"], cs["value"])
    else:
        cache, refrec, renders = None, None, 0
    body = {"schema": SCHEMA["cut"], "set": s, "tag": t, "cls": pre["cls"], "amp": amp,
            "state": {"index": cs["index"], "value": cs["value"], "path_states": len(cs["path"]),
                      "specs": len(cs["specs"])}, "reference": refrec, "control_drop": not control_ok,
            "reference_miss": bool(control_ok and cache is None)}
    if not control_ok:
        p = read(C.tmk_root(data) / s / t / "presets" / f"{C.SHIPPED_RUNG}.json")
        doc_cut = B.preset_doc(int(p["select"]), p["settings"])
        body["trim"] = {"from": "the control dropped: TMK's shipped preset", "renders": 0,
                        "preset_sha256": preset_sha(doc_cut)}
    elif cache is None:
        doc_cut = B.preset_doc(int(pre["select"]), pre["settings"])
        body["trim"] = {"fallback": "reference", "renders": 0, "preset_sha256": preset_sha(doc_cut)}
    else:
        model_level = TR.loudness(mk, pre["select"], pre["settings"], amp, pre["cls"])
        renders += model_level["renders"]
        doc_cut, body["trim"], n = trim(mk, x32, sel, judge, canon, cs["settings"], cache, cs["settings"], pre,
                                        rec["start_settings"], cs["specs"], cs["path_values"], rec["step1"]["bound"],
                                        model_level, amp, {}, {})
        renders += n
        body["model_level"] = model_level
    body.update(renders=renders, time=time.strftime("%Y-%m-%d %H:%M:%S"))
    save_same(preset_path("scut", s, t, O.ROW_CUT, data), {**doc_cut, "amp": amp, "row": O.ROW_CUT}, data)
    save_once(out, body, data)
    log(f"CUT {s} {t}: {body['trim'].get('kept') or body['trim'].get('fallback')}; {renders} renders")
    return body


# --- the score (renders) -----------------------------------------------------------------------------------------------------

def row_docs(check, s, t, data=None):
    """(Zero renders.) The check's rows' preset docs: the control (the entry preset), SCUT's shipped (TMK's), and the
    rows this run wrote."""
    from learn import board as B
    from learn import board_one_check as C

    ep = read(stored(s, t, data)["entry_preset"])
    docs = {CONTROL: B.preset_doc(int(ep["select"]), ep["settings"])}
    rows = ROWS_DRV if check == "drv" else ROWS_SCUT
    for row in rows[1:]:
        if row == SHIPPED:
            p = read(C.tmk_root(data) / s / t / "presets" / f"{C.SHIPPED_RUNG}.json")
        else:
            p = read(preset_path(check, s, t, row, data))
        docs[row] = B.preset_doc(int(p["select"]), p["settings"])
    return docs


def render_row(check, s, t, row, d, di, judge, mk, data=None):
    """One row through the true DI (2 renders), the silent and non-finite stops. -> {"j0", "render_sha256"}."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_realamp_run as RAR

    y, _ = RAR.render_card(di, d, mk)
    if not np.any(np.asarray(y)):
        stop(check, STOPS[check][2], f"{s} {t} {row}", data)
    j = dict(judge(y))
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in j.values()):
        stop(check, STOPS[check][1], f"{s} {t} {row}: {j}", data)
    return {"j0": j, "render_sha256": AM.audio_sha(y)}


def control(check, s, t, plan, data=None, make=None, log=print, score_parts=None):
    """The control first (F1): the entry preset through the true DI, 2 renders, against its stored J0, written once to
    control.json before any search render. Nothing of it reaches the search but the binary drop. -> its body."""
    from learn import board as B
    from learn import board_tame as T
    from learn import board_tame_run as TR

    out = control_path(check, s, t, data)
    if out.exists():
        return read(out)
    sp = plan[check]["songs"][s][t]
    ep = read(stored(s, t, data)["entry_preset"])
    d = B.preset_doc(int(ep["select"]), ep["settings"])
    if preset_sha(d) != sp["control_sha256"]:
        raise SystemExit(f"{s} {t}: the control is not the preset the stored score scored")
    di, judge = scorer(s, t, data) if score_parts is None else score_parts
    got = render_row(check, s, t, CONTROL, d, di, judge, make or TR.path_gate(plan), data)
    stored_j = sp["control_stored"]
    ln = {h: T.ln_of(got["j0"][h], stored_j[h]) for h in ("A", "B")}
    body = {"schema": SCHEMA["score"], "check": check, "set": s, "tag": t, "preset_sha256": preset_sha(d), **got,
            "stored": stored_j, "ln": ln, "ok": abs(ln["B"]) <= O.SCORE_TOL, "renders": 2,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"CONTROL {check} {s} {t}: ln {ln['B']:+.4f} ({'ok' if body['ok'] else 'DROPPED'})")
    return body


def score(check, s, t, plan, data=None, make=None, log=print, score_parts=None):
    """The check's rows through the true DI (2 renders a distinct preset; the control taken from control.json),
    written once. -> score.json's body."""
    from learn import board_tame_run as TR

    out = score_path(check, s, t, data)
    if out.exists():
        return read(out)
    ctl = read(control_path(check, s, t, data))
    if ctl is None:
        raise SystemExit(f"{s} {t}: no control.json (the control runs first)")
    docs = row_docs(check, s, t, data)
    if preset_sha(docs[CONTROL]) != ctl["preset_sha256"]:
        raise SystemExit(f"{s} {t}: the control is not control.json's")
    by_sha = {ctl["preset_sha256"]: {"j0": ctl["j0"], "render_sha256": ctl["render_sha256"], "row": CONTROL}}
    rows, renders, parts, mk = {}, 0, score_parts, None
    for row, d in docs.items():
        sha = preset_sha(d)
        if sha not in by_sha:
            if parts is None:
                parts = scorer(s, t, data)
            mk = mk or make or TR.path_gate(plan)
            by_sha[sha] = {**render_row(check, s, t, row, d, parts[0], parts[1], mk, data), "row": row}
            renders += 2
        g = by_sha[sha]
        rows[row] = {"preset_sha256": sha, "j0": g["j0"], "render_sha256": g["render_sha256"],
                     "same_as": None if g["row"] == row else g["row"]}
    body = {"schema": SCHEMA["score"], "check": check, "set": s, "tag": t, "rows": rows,
            "control": {"stored": ctl["stored"], "ln": ctl["ln"], "ok": ctl["ok"]}, "renders": renders,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"SCORE {check} {s} {t}: control {'ok' if ctl['ok'] else 'DROPPED'}; {renders} renders")
    return body


def do_check(check, plan, shard, data=None, make=None, log=print, checks=None, score_parts=None, alive=None, **kw):
    """One shard of one check's songs: the control first (F1), the run, then the score. Refuses beside Phase 0 (F8).
    -> renders."""
    from learn import board_tame_run as TR

    total, t0 = 0, time.time()
    for s, t in TR.mine(plan[check]["order"], shard):
        if score_path(check, s, t, data).exists():
            continue
        halt_if_stopped(check, data)
        why = phase0_refusal(data, alive)
        if why:
            raise SystemExit(why)
        (checks or (lambda: song_checks(check, s, t, plan, data)))()
        new = not control_path(check, s, t, data).exists()
        ctl = control(check, s, t, plan, data, make=make, log=log, score_parts=score_parts)
        total += 2 if new else 0
        if not run_path(check, s, t, data).exists():
            fn = drive_song if check == "drv" else cut_song
            total += int(fn(s, t, plan, data, make=make, log=log, control_ok=ctl["ok"], **kw)["renders"])
        total += int(score(check, s, t, plan, data, make=make, log=log, score_parts=score_parts)["renders"])
        log(f"  {check} shard {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


# --- the records, the summary and the outcome (zero renders) ------------------------------------------------------------------

def record_files(plan, data=None):
    out, miss = {}, []
    for check in CHECKS:
        if stop_path(check, data).exists():
            out[stop_path(check, data).name] = file_sha(stop_path(check, data))
            continue
        for s, t in plan[check]["order"]:
            for p in (control_path(check, s, t, data), run_path(check, s, t, data), score_path(check, s, t, data)):
                if not p.exists():
                    miss.append(str(p.relative_to(sroot(data))))
                    continue
                out[str(p.relative_to(sroot(data)))] = file_sha(p)
            d = song_dir(check, s, t, data) / "presets"
            for p in sorted(d.glob("*.json")) if d.exists() else ():
                out[str(p.relative_to(sroot(data)))] = file_sha(p)
    if miss:
        raise SystemExit(f"records: {len(miss)} files missing ({miss[:3]}...)")
    return out


def do_records(data=None):
    plan = the_plan(data)
    if records_path(data).exists():
        raise SystemExit(f"{records_path(data)} exists: written once")
    files = record_files(plan, data)
    renders = {c: sum(int((read(sroot(data) / f) or {}).get("renders") or 0) for f in files
                      if f.startswith("drive/" if c == "drv" else "cut/") and not f.split("/")[-2] == "presets")
               for c in CHECKS}
    doc = {"schema": SCHEMA["records"], "phase": O.KEY_SRCH, "plan_sha256": file_sha(plan_path(data)),
           "files": files, "stopped": {c: stop_path(c, data).exists() for c in CHECKS},
           "renders": {**renders, "all": sum(renders.values())}, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(records_path(data), doc, data)
    return doc, file_sha(records_path(data))


def records_checked(data=None):
    plan, doc = the_plan(data), read(records_path(data))
    if doc is None:
        raise SystemExit("no records.json (`records` first)")
    if doc["plan_sha256"] != file_sha(plan_path(data)):
        raise SystemExit("plan.json changed since the records")
    for f, sha in doc["files"].items():
        if file_sha(sroot(data) / f) != sha:
            raise SystemExit(f"{f} changed since the records")
    return plan, doc


def song_rows(check, plan, data=None):
    """(Zero renders.) The reads' input from the records."""
    out = {}
    for s, t in plan[check]["order"]:
        run, sc = read(run_path(check, s, t, data)), read(score_path(check, s, t, data))
        out[t] = {"set": s, "cls": run.get("cls", "crunch"), "control_ok": bool(sc["control"]["ok"]),
                  "reference_miss": bool(run["reference_miss"]),
                  "flip": (run.get("stage") or {}).get("flip"),
                  "j0": {row: v["j0"] for row, v in sc["rows"].items()}}
    return out


def summary(plan, data=None):
    from learn import board_tame as T

    out = {}
    for check, row, base in (("drv", O.ROW_DRIVE, O.ROW_STORED_FORM), ("scut", O.ROW_CUT, SHIPPED)):
        if stop_path(check, data).exists():
            out[check] = {"stopped": read(stop_path(check, data))}
            continue
        rows = song_rows(check, plan, data)
        out[check] = {"songs": {t: {"set": r["set"], "cls": r["cls"], "control_ok": r["control_ok"],
                                    "reference_miss": r["reference_miss"], "flip": r["flip"],
                                    "ln_B": T.ln_of(r["j0"][row]["B"], r["j0"][base]["B"]),
                                    "ln_A": T.ln_of(r["j0"][row]["A"], r["j0"][base]["A"])} for t, r in rows.items()},
                      "dropped": dropped(rows), "dropped_by_set": dropped_by_set(rows)}
    return {**out, "renders": read(records_path(data))["renders"]}


def do_summary(data=None):
    plan, _ = records_checked(data)
    return summary(plan, data)


def outcome_doc(plan, data=None, tq=None):
    drv = drv_read(song_rows("drv", plan, data) if not stop_path("drv", data).exists() else {}, tq,
                   stopped=stop_path("drv", data).exists())
    scut = scut_read(song_rows("scut", plan, data) if not stop_path("scut", data).exists() else {}, tq,
                     stopped=stop_path("scut", data).exists())
    return {"schema": SCHEMA["outcome"], "phase": O.KEY_SRCH_OUT, "drv": drv, "scut": scut,
            "search_if_sealed_before_phase1": O.search_of(drv["code"], scut["code"]),
            "when": O.SEARCH_WHEN}


def do_outcome(data=None, entry=None, tq=None):
    from learn import product_parity as PP

    if outcome_path(data).exists():
        raise SystemExit(f"{outcome_path(data)} exists: the outcome is read once")
    entry = PP.main_entry() if entry is None else entry
    why = records_refusal(entry, file_sha(records_path(data)) if records_path(data).exists() else "")
    if why:
        raise SystemExit(why)
    plan, _ = records_checked(data)
    body = {**outcome_doc(plan, data, tq), "records_sha256": file_sha(records_path(data)),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(outcome_path(data), body, data)
    return body, file_sha(outcome_path(data))


# --- the command line -------------------------------------------------------------------------------------------------------------

def shard(s):
    a, b = s.split("/")
    return int(a), int(b)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_one_srch", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "drive", "cut", "records", "summary", "outcome"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(O.data_root()))
        if name in ("drive", "cut"):
            p.add_argument("--shard", type=shard, default=(0, 1))
    a = ap.parse_args(argv)
    log = (lambda m: print(m, flush=True))
    t0 = time.time()
    if a.cmd == "plan":
        doc, sha = do_plan(a.data_dir)
        print(f"PLAN DONE: DRV {len(doc['drv']['order'])} songs, SCUT {len(doc['scut']['order'])}; sha256 {sha}")
    elif a.cmd in ("drive", "cut"):
        check = "drv" if a.cmd == "drive" else "scut"
        plan = run_guard(check, a.data_dir)
        n = do_check(check, plan, a.shard, a.data_dir, log=log)
        print(f"{a.cmd.upper()} DONE (shard {a.shard[0]}/{a.shard[1]}): {n} renders, {time.time() - t0:.0f} s")
    elif a.cmd == "records":
        run_guard(None, a.data_dir)
        doc, sha = do_records(a.data_dir)
        print(f"RECORDS DONE: {len(doc['files'])} files, renders {doc['renders']}; sha256 {sha}")
    elif a.cmd == "summary":
        print(json.dumps(do_summary(a.data_dir), indent=1, default=float))
    else:
        body, sha = do_outcome(a.data_dir)
        print(f"OUTCOME: DRV {body['drv']['code']}, SCUT {body['scut']['code']}; sha256 {sha}")


if __name__ == "__main__":
    main()
