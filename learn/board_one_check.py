"""brd-one's Phase 0 runner (unit U1 of the released-next plan; ledger `board` `phase_board_one`, `_check`,
`_check_outcome`; the rules and tables in `learn/board_one.py`): the class pick on common stock DIs (CLP, A1, A2) on
the 32 built songs and brdu-1's 11, and sfl-october on brda-1's 19 clean songs (OCL, A3). The drive table, the pairs
check and the level command are cut (A4; the user, 2026-12-16).

    $MAIN -m learn.board_one_check plan --data-dir ~/ndsp-presets                 # zero renders: plan.json, once
    $TORCH_PY -m learn.board_one_check answers --data-dir ~/ndsp-presets          # zero renders: both classes' answers
    $MAIN -u -m learn.board_one_check render --shard k/3 --data-dir ~/ndsp-presets   # CLP: 24 fresh renders a song
    $TORCH_PY -m learn.board_one_check pick --data-dir ~/ndsp-presets             # zero renders: pick.json a song
    $MAIN -u -m learn.board_one_check search --shard k/3 --data-dir ~/ndsp-presets   # OCL: sfl-october, then its score
    $MAIN -m learn.board_one_check records --data-dir ~/ndsp-presets              # zero renders: records.json, once
    $MAIN -m learn.board_one_check summary --data-dir ~/ndsp-presets              # zero renders: the raw numbers
    ... the raw hand-back, the audit, records.json's sha256 sealed under phase_board_one_check on origin/main, then:
    $MAIN -m learn.board_one_check outcome --data-dir ~/ndsp-presets              # zero renders: outcome.json, once

($MAIN is the main venv's python; $TORCH_PY the demucs venv's, where the adopted model runs, as in the product.)

Every step refuses unless origin/main's ledger holds `phase_board_one` equal to `board_one.declaration()`, and HEAD is
on origin/main with nothing uncommitted under learn/ or scripts/; every step after `plan` also needs HEAD to be
plan.json's commit. Render steps check the decided render path (each renderer through `board_realamp_run.PathGate`),
the stock and model data and each song's stored files against plan.json, the disk guard (15 GB) and the machine check
(no separation beside, a render slot, at most 3 render servers). Writes go under <data>/board-one/check/ only, each
record once; the stored runs are read only.

**CLP** (`clp/<set>/<tag>/`): `answers` runs `product_path.cmd_answers` for each class on a copy of the stored window
(`<cls>/window.npz`, its sha256 the plan's); the two answers' stem features must be equal (the pick's premise), else
a coded stop. `render` renders the six candidates through the four stock DIs (`stock_all`) as `product_path.cmd_render`
renders one (`render_one`). `pick` computes `cmd_pick`'s features on each render and `board_one.classify`, then the
picked class's brd-model preset with its matched output gain (`cmd_pick`'s rule on the class's own two DIs). No pick
reads a known or research class: `outcome` reads them after every pick.

**OCL** (`ocl/<tag>/`, a product folder): the stored window and brd-model's stored preset, the song's stored October
C′ DI as `rebuilt.npy` with a `rebuild.json` naming it (its fold the stored plan's); `board_one.chain(.., "lufs")` with
the product's search; then `score`: the control (brda-1's stored answer), shipped (brd-tame Phase 1's trim-0.05 preset:
product 0.7.140 on the same DI), sfl-october and brd-model through the song's true DI (2 renders a distinct preset).
Before any render, `plan` checks that levelling 'rule' on each stored DI gives brda-1's stored carrier bit-exact.

Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_one as O  # noqa: E402  (stdlib at import)
from learn import carrier_placement as CP  # noqa: E402  (stdlib at import)

SCHEMA = {k: f"board-one-check-{k}-1" for k in ("plan", "renders", "pick", "rebuild", "score", "records", "stop",
                                                 "outcome", "preset")}
TMK_RECORDS_SHA = "e9442f75ed292fb0efddf44d9211587304ab3929a99c38fb4cb553faf482ccc7"   # phase_board_tame_trim_records
SHIPPED_RUNG = "trim-0.05"                         # board_tame.rung_row(ENTRY_RUNG): what 0.7.140 ships
OCL_SET = "brda-1"
STORED_FILES = ("window.npz", "window.json", "preset.json", "answers.json")
FEAT_TOL = 1e-6                                    # the two classes' stem features: equal but for float noise


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# --- the paths and the write guard ---------------------------------------------------------------------------------------------

def croot(data=None):
    return O.check_root(data)


def plan_path(data=None):
    return croot(data) / "plan.json"


def stop_path(data=None):
    return croot(data) / "stop.json"


def records_path(data=None):
    return croot(data) / "records.json"


def outcome_path(data=None):
    return croot(data) / "outcome.json"


def clp_dir(s, t, data=None):
    return croot(data) / "clp" / s / t


def answers_path(s, t, cls, data=None):
    return clp_dir(s, t, data) / cls / "answers.json"


def ocl_dir(t, data=None):
    return croot(data) / "ocl" / t


def score_path(t, data=None):
    return ocl_dir(t, data) / "score.json"


def preset_path(t, row, data=None):
    return ocl_dir(t, data) / "presets" / f"{row}.json"


def write_refusal(p, data=None):
    """(Pure.) Every write lands under <data>/board-one/check/."""
    try:
        pathlib.Path(p).resolve().relative_to(croot(data).resolve())
    except ValueError:
        return f"{p} is outside {croot(data)}: refused"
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


def copy_once(src, dst, sha, data=None):
    """A stored file copied into the check folder once, its sha256 the plan's (before and after)."""
    why = write_refusal(dst, data)
    if why:
        raise SystemExit(why)
    dst = pathlib.Path(dst)
    if dst.exists():
        if file_sha(dst) != sha:
            raise SystemExit(f"{dst} is not the planned file")
        return dst
    if file_sha(src) != sha:
        raise SystemExit(f"{src} is not the planned file")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    shutil.copyfile(src, tmp)
    if file_sha(tmp) != sha:
        raise SystemExit(f"{dst}: the copy is not the planned file")
    tmp.replace(dst)
    return dst


def stop(part, reason, detail=None, data=None):
    """A coded stop (`board_one.CLP_STOPS`, `OCL_STOPS`): stop.json, once, then SystemExit."""
    p = stop_path(data)
    if not p.exists():
        save_once(p, {"schema": SCHEMA["stop"], "part": part, "reason": reason, "detail": detail,
                      "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
    raise SystemExit(f"STOPPED ({part}): {reason}: {detail}")


# --- the stored inputs (read only) ---------------------------------------------------------------------------------------------

def stored_dir(s, t, data=None):
    """The song's stored model folder: a built song's screen/<tag>/model/, a released song's product run."""
    from learn import board_tame as T
    from learn import board_tame_built as TB

    if s in O.BUILT:
        return TB.model_preset_path(s, t, data).parent
    if s in O.RELEASED_SETS:
        return T.data_root(data) / T.SONG_SETS[s]["dir"] / t
    raise SystemExit(f"no check set {s!r}")


def clp_songs(data=None):
    """[[set, tag]]: brda-1's and brdd-1's searched songs (board_tame_built.set_songs), then brdu-1's 11."""
    from learn import board_tame_built as TB

    out = [[s, t] for s in O.BUILT for t in TB.set_songs(s, data)]
    out += [[s, t] for s, songs in O.released_songs().items() if s in O.RELEASED_SETS for t in songs]
    return out


def stock_all():
    """The four stock DIs, clean's pair then crunch's (`board_tame_run.stock_dis`: a1/plan.json's sections,
    song_bank.measure'd). -> (names, audio, {cls: its two names})."""
    from learn import board_tame_run as TR

    names, audio, own = [], [], {}
    for c in O.CLASSES:
        n, a = TR.stock_dis(c)
        own[c] = list(n)
        names += list(n)
        audio += list(a)
    if len(set(names)) != len(names):
        raise SystemExit(f"the stock DIs repeat: {names}")
    return names, audio, own


def ocl_inputs(t, data=None):
    """brda-1 song t's stored files (read only): {name: path}."""
    from learn import board_tame as T
    from learn import board_tame_built as TB

    md = TB.model_preset_path(OCL_SET, t, data).parent
    return {"window.npz": md / "window.npz", "window.json": md / "window.json", "preset.json": md / "preset.json",
            "rebuilt.npy": T.data_root(data) / T.BUILT_SETS[OCL_SET]["work"] / "di" / f"{t}.npy",
            "entry_preset": TB.entry_preset_path(OCL_SET, t, data),
            "shipped_preset": tmk_root(data) / OCL_SET / t / "presets" / f"{SHIPPED_RUNG}.json"}


def tmk_root(data=None):
    from learn import board_tame_built as TB

    return TB.trim_root(data)


# --- the guards ----------------------------------------------------------------------------------------------------------------

def declared_refusal(entry):
    """(Pure.) Why no step may run: origin/main's ledger must hold phase_board_one equal to this code's declaration."""
    rec = (entry or {}).get(O.KEY)
    if not isinstance(rec, dict):
        return f"origin/main's ledger has no {O.KEY}: the declaration PR merges first"
    want = O.declaration()
    diff = sorted(k for k in set(want) | set(rec) if rec.get(k) != want.get(k))
    return f"{O.KEY} on origin/main is not this code's ({diff})" if diff else None


def guard(entry=None, code=None):
    from learn import board_tame_run as TR
    from learn import product_parity as PP

    entry = PP.main_entry() if entry is None else entry
    why = declared_refusal(entry)
    if why:
        raise SystemExit(why)
    on, dirty, head = TR.code_state() if code is None else code
    why = TR.code_refusal(on, dirty)
    if why:
        raise SystemExit(why)
    return entry, head


def stop_refusal(data=None):
    """A coded stop (stop.json) halts every step that does work: no shard or later step starts or goes on after it."""
    if stop_path(data).exists():
        return f"{stop_path(data)} exists: Phase 0 is stopped ({read(stop_path(data)).get('reason')}); no new work"
    return None


def halt_if_stopped(data=None):
    why = stop_refusal(data)
    if why:
        raise SystemExit(why)


KEY_AMEND = O.KEY_CHECK + "_amend"                 # a code fix during the run: plan commit -> the fixed commit


def amendments(entry, plan):
    """(Pure.) The amendments on origin/main's ledger from plan.json's commit: [{"from", "to", "fix",
    "written_before": {relpath under board-one/check/: sha256}}]."""
    return [a for a in (entry or {}).get(KEY_AMEND) or []
            if isinstance(a, dict) and a.get("from") == plan.get("commit")]


def amended(entry, plan, head):
    """(Pure.) The amendment from plan.json's commit to HEAD (a reviewed fix merged during the run), or None."""
    return next((a for a in amendments(entry, plan) if a.get("to") == head), None)


def commit_refusal(entry, plan, head):
    """(Pure.) Why HEAD may not work on this plan: it must be plan.json's commit while no amendment from it is on main,
    or an amendment's `to` (A1: once amended, the plan's own commit writes nothing more, so the files written before
    the amendment came from the plan's commit and every later one from the fixed commit)."""
    am = amendments(entry, plan)
    if head == plan.get("commit"):
        return (f"plan.json's commit {str(head)[:12]} is amended: run from {[str(a.get('to'))[:12] for a in am]}"
                if am else None)
    if amended(entry, plan, head):
        return None
    return f"HEAD {str(head)[:12]} is not plan.json's commit {str(plan.get('commit'))[:12]} nor an amendment's"


def run_guard(data=None, entry=None, code=None):
    """Every step after `plan`: no coded stop, the guard, then HEAD is plan.json's commit, or the commit a sealed
    amendment (`KEY_AMEND`) names for it. -> plan."""
    from learn import board_tame_run as TR

    halt_if_stopped(data)
    entry, head = guard(entry, code)
    plan = the_plan(data)
    why = commit_refusal(entry, plan, head)
    if why:
        raise SystemExit(why)
    return plan


def records_guard(data=None, entry=None, code=None):
    """`records`' guard (A2): the ledger through `guard` (a missing or changed declaration refuses), then HEAD as
    `commit_refusal` admits. -> origin/main's ledger entry."""
    entry, head = guard(entry, code)
    why = commit_refusal(entry, the_plan(data), head)
    if why:
        raise SystemExit(why)
    return entry


def written_before_refusal(am, data=None):
    """Why an amendment's `written_before` ({relpath: sha256}) is not what is on disk now, or None."""
    wb = am.get("written_before")
    if not isinstance(wb, dict) or not wb:
        return f"the amendment to {str(am.get('to'))[:12]} has no written_before {{relpath: sha256}}"
    bad = sorted(f for f, sha in wb.items() if not (croot(data) / f).exists() or file_sha(croot(data) / f) != sha)
    return f"written_before differs on disk: {bad[:4]}" if bad else None


def records_refusal(entry, sha):
    """(Pure.) The outcome waits for phase_board_one_check to hold records.json's sha256 on origin/main."""
    rec = (entry or {}).get(O.KEY_CHECK)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"origin/main's ledger has no {O.KEY_CHECK} sha256: seal the records first"
    if rec["sha256"] != sha:
        return f"records.json's sha256 {sha[:12]} is not {O.KEY_CHECK}'s {rec['sha256'][:12]}"
    return None


# --- the plan (zero renders) ------------------------------------------------------------------------------------------------------

def rule_repro(di, stem, want_sha):
    """(numpy.) OCL's first stop check: levelling 'rule' on the stored DI (with silence in front, against the stem)
    gives brda-1's stored carrier bit-exact. -> (ok, the sha256 got)."""
    import numpy as np

    from learn import board_dyn as D
    from learn import board_rebuild_run as R
    from learn import scratch_search as SS

    car, _ = D.carrier_check(R.silence_plus(np.asarray(di)), R.silence_plus(np.asarray(stem, np.float64)), "rule",
                             placement=CP.ENVELOPE)
    got = None if car is None else SS.npy_sha(np.asarray(car, np.float32))
    return got == want_sha, got


def tmk_presets(data=None):
    """brd-tame Phase 1's records (read only): records.json checked against its seal's sha256. -> {file: sha256}."""
    p = tmk_root(data) / "records.json"
    if not p.exists() or file_sha(p) != TMK_RECORDS_SHA:
        raise SystemExit(f"{p} is not the sealed phase_board_tame_trim_records ({TMK_RECORDS_SHA[:12]})")
    return read(p)["files"]


OPTIONAL_INPUTS = ("window.json",)


def plan_doc(data=None, entry=None, head=None, stock=None, path_id=None, repro=None, dis=None):
    """plan.json's body: CLP's songs and their stored files' sha256; OCL's songs, their stored files' sha256, the DI's
    fold, the stored carrier's sha256 and the rule reproduction, the control's stored J0 and preset hash, the session;
    the four stock DIs; the stock and model data now; the decided render path; the code commit."""
    import numpy as np

    from learn import board_tame_built as TB
    from learn import product_parity as PP
    from learn import product_stock as S

    want = PP.wanted_path(entry) if path_id is None else path_id
    clp = {"order": clp_songs(data), "songs": {}}
    for s, t in clp["order"]:
        d = stored_dir(s, t, data)
        files = {f: file_sha(d / f) for f in STORED_FILES if (d / f).exists()}
        if "window.npz" not in files or "preset.json" not in files:
            raise SystemExit(f"{s} {t}: the stored folder lacks window.npz or preset.json")
        clp["songs"].setdefault(s, {})[t] = {"files": files}
    stored_plan = read(TB.stored_plan_path(OCL_SET, data))
    sc = read(TB.entry_score_path(OCL_SET, data))
    if sc is None or sc.get("held") != "B" or sc.get("render_path") != want:
        raise SystemExit(f"{OCL_SET}: the entry's score.json is missing, not held on half B, or not on {want!r}")
    tmk = tmk_presets(data)
    sess = S.sessions_of(data)
    ocl = {"order": list(TB.set_songs(OCL_SET, data)), "songs": {}}
    for t in ocl["order"]:
        sp = stored_plan["songs"][t]
        f = ocl_inputs(t, data)
        files = {k: file_sha(p) for k, p in f.items() if p.exists()}
        missing = sorted(set(f) - set(files) - set(OPTIONAL_INPUTS))
        if missing:
            raise SystemExit(f"{OCL_SET} {t}: stored files missing: {missing}")
        if files["rebuilt.npy"] != sp["di_sha256"]:
            stop("ocl", O.OCL_STOPS[2], f"{t}: the stored DI is not the stored plan's", data)
        key = f"{OCL_SET}/{t}/presets/{SHIPPED_RUNG}.json"
        if tmk.get(key) != files["shipped_preset"]:
            stop("ocl", O.OCL_STOPS[2], f"{t}: the shipped preset is not phase_board_tame_trim_records'", data)
        if repro is None:
            stem = np.asarray(np.load(f["window.npz"])["stem"], np.float64)
            ok, got = rule_repro(np.load(f["rebuilt.npy"]), stem, sp["carrier"]["sha256"])
        else:
            ok, got = repro(t)
        if not ok:
            stop("ocl", O.OCL_STOPS[0], f"{t}: rule carrier {str(got)[:12]}, stored {sp['carrier']['sha256'][:12]}",
                 data)
        ocl["songs"][t] = {"files": files, "fold": sp["fold"], "carrier_sha256": sp["carrier"]["sha256"],
                           "rule_repro": True, "control_stored": dict(sc["songs"][t]["j0_by_half"]),
                           "control_sha256": sc["songs"][t]["preset_sha256"], "session": sess.get(t)}
    names, _, own = stock_all() if dis is None else dis
    return {"schema": SCHEMA["plan"], "phase": O.KEY, "commit": head, "render_path": want,
            "stock": S.stock_now(data) if stock is None else stock,
            "dis": {"common": list(names), "own": own}, "clp": clp, "ocl": ocl,
            "stored": {"brda1_plan_sha256": file_sha(TB.stored_plan_path(OCL_SET, data)),
                       "brda1_entry_score_sha256": file_sha(TB.entry_score_path(OCL_SET, data)),
                       "tmk_records_sha256": TMK_RECORDS_SHA},
            "score_tol": O.SCORE_TOL, "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def do_plan(data=None, entry=None, code=None):
    entry, head = guard(entry, code)
    if plan_path(data).exists():
        raise SystemExit(f"{plan_path(data)} exists: written once")
    doc = plan_doc(data, entry, head)
    save_once(plan_path(data), doc, data)
    return doc, file_sha(plan_path(data))


def the_plan(data=None):
    p = plan_path(data)
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    return json.loads(p.read_text())


def mine(order, shard):
    k, n = shard
    return order[k::n]


def song_checks(files_now, files_planned, plan, data=None, renders=True):
    """Before a song's work: its stored files as planned, the stock unchanged; before renders, the disk guard and the
    machine check."""
    from learn import product_parity as PP
    from learn import product_stock as S

    bad = sorted(f for f in set(files_planned) | set(files_now) if files_planned.get(f) != files_now.get(f))
    if bad:
        raise SystemExit(f"the stored files changed since the plan ({bad})")
    why = S.stock_refusal(plan["stock"], S.stock_now(data))
    if why:
        raise SystemExit(why)
    if renders:
        PP.disk_guard()
        PP.machine_check()


def stored_now(s, t, data=None):
    d = stored_dir(s, t, data)
    return {f: file_sha(d / f) for f in STORED_FILES if (d / f).exists()}


# --- CLP: the answers (the torch venv; zero renders) -------------------------------------------------------------------------------

def answers_song(s, t, plan, data=None, run_answers=None):
    """Both classes' answers on copies of the stored window (`product_path.cmd_answers`), once each; the stem features
    equal (else a coded stop). -> {cls: answers.json's body}."""
    from learn import product_path as PA

    run_answers = run_answers or (lambda d, cls: PA.cmd_answers(argparse.Namespace(dir=str(d), cls=cls)))
    want = plan["clp"]["songs"][s][t]["files"]
    out = {}
    for c in O.CLASSES:
        p = answers_path(s, t, c, data)
        if not p.exists():
            copy_once(stored_dir(s, t, data) / "window.npz", p.parent / "window.npz", want["window.npz"], data)
            why = write_refusal(p, data)
            if why:
                raise SystemExit(why)
            run_answers(p.parent, c)
            if not p.exists():
                raise SystemExit(f"{p}: the answers stage wrote nothing")
        out[c] = read(p)
        if out[c].get("cls") != c:
            raise SystemExit(f"{p} holds class {out[c].get('cls')!r}")
    a, b = (out[c]["stem_feat"] for c in O.CLASSES)
    diff = max((abs(x - y) for x, y in zip(a, b)), default=0.0) if len(a) == len(b) else float("inf")
    if diff > FEAT_TOL:
        stop("clp", O.CLP_STOPS[0], f"{s} {t}: max |difference| {diff}", data)
    return out


def do_answers(plan, data=None, log=print, run_answers=None):
    n = 0
    for s, t in plan["clp"]["order"]:
        if all(answers_path(s, t, c, data).exists() for c in O.CLASSES):
            continue
        halt_if_stopped(data)
        song_checks(stored_now(s, t, data), plan["clp"]["songs"][s][t]["files"], plan, data, renders=False)
        answers_song(s, t, plan, data, run_answers)
        n += 1
        log(f"ANSWERS {s} {t}: both classes")
    return n


# --- CLP: the renders (renders) -------------------------------------------------------------------------------------------------

def render_one(make, di, select, settings, model_lufs):
    """One candidate through one stock DI, as `product_path.cmd_render` renders it: fresh and primed, trimmed to the
    judged 10 s, its LUFS, the model-input mel of half A at the model's input gain. -> (lufs, mel uint8, mel lufs)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import direct_existing as DE
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import product_path as PA
    from learn import song_aug as SA

    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    st = LO.tdict(settings)
    y = np.asarray(AM.fresh_render(make, di, select, st, st), np.float64)[trim[0]:trim[1]]
    lufs = float(SA.lufs(y))
    g = DE.inference_gain_db(y, model_lufs)
    m8, _, lu, _ = DS.step4_half(y, y, PA.HALF, g)
    return lufs, m8, lu


def key_of(cls, amp, j):
    return f"{cls}_{amp}_{j}"


def clp_render(s, t, plan, data=None, make=None, log=print, dis=None):
    """The six candidates through the four stock DIs (24 fresh renders, 48 counted with priming), once. ->
    renders.json's body."""
    import numpy as np

    from learn import board_tame_run as TR
    from learn import product_path as PA
    from learn import product_rebuild as PR

    out = clp_dir(s, t, data) / "renders.json"
    if out.exists():
        return read(out)
    names, audio, _ = dis or stock_all()
    if list(names) != plan["dis"]["common"]:
        raise SystemExit(f"the stock DIs {names} are not the plan's {plan['dis']['common']}")
    ans = {c: read(answers_path(s, t, c, data)) for c in O.CLASSES}
    if any(v is None for v in ans.values()):
        raise SystemExit(f"{s} {t}: no answers (`answers` first)")
    mk = make or TR.path_gate(plan)
    arrays, lufs = {}, {c: {} for c in O.CLASSES}
    for c in O.CLASSES:
        for a in PA.AMPS:
            x = ans[c]["answers"][a]
            for j, di in enumerate(audio):
                lu_, m8, lu = render_one(mk, di, x["select"], x["settings"], ans[c]["model_lufs"])
                lufs[c].setdefault(a, []).append(lu_)
                arrays[key_of(c, a, j)] = m8
                arrays[key_of(c, a, j) + "_lufs"] = np.array([lu], np.float32)
    flat = [v for c in lufs for a in lufs[c] for v in lufs[c][a]]
    why = PR.silent_refusal(flat)
    if why:
        stop("clp", O.CLP_STOPS[1], f"{s} {t}: {why}", data)
    npz = clp_dir(s, t, data) / "renders.npz"
    if write_refusal(npz, data):
        raise SystemExit(write_refusal(npz, data))
    tmp = npz.with_name("renders.part.npz")
    np.savez(tmp, **arrays)
    tmp.replace(npz)
    body = {"schema": SCHEMA["renders"], "set": s, "tag": t, "dis": list(names), "lufs": lufs,
            "renders": 2 * len(O.CLASSES) * len(PA.AMPS) * len(audio), "npz_sha256": file_sha(npz),
            "answers_sha256": {c: file_sha(answers_path(s, t, c, data)) for c in O.CLASSES},
            "render_path": plan["render_path"], "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"RENDER {s} {t}: {body['renders']} renders")
    return body


def do_render(plan, shard, data=None, make=None, log=print, checks=None, dis=None):
    total, t0 = 0, time.time()
    dis = dis or stock_all()
    for s, t in mine(plan["clp"]["order"], shard):
        if (clp_dir(s, t, data) / "renders.json").exists():
            continue
        halt_if_stopped(data)
        (checks or (lambda: song_checks(stored_now(s, t, data), plan["clp"]["songs"][s][t]["files"], plan, data)))()
        total += int(clp_render(s, t, plan, data, make, log, dis)["renders"])
        log(f"  shard {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


# --- CLP: the pick (the torch venv; zero renders) ----------------------------------------------------------------------------------

def model_feats():
    """cmd_pick's features of one render (the adopted nets, floored, sw50r's conditioning). -> f(cls, mel, lufs)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import product_path as PA

    nets, _, _ = PA._adopted()

    def f(cls, m8, lu):
        m = np.maximum(m8, PA.FLOOR_U8)
        return PA._feats(nets, DS.model_input(m, m, lu, lu, PA.HALF, PA.EMBED_AMP, cls, "Dstem")[0])
    return f


def clp_pick(s, t, plan, data=None, feats=None, s_table=None):
    """`board_one.classify` on the song's renders, then the picked class's brd-model preset (cmd_pick's form: the amp's
    answer, its output gain matched on the class's own two DIs), once. Reads only this check's files. -> pick.json."""
    import numpy as np

    from learn import board_tame_run as TR
    from learn import loudness_step as L
    from learn import product_path as PA

    out = clp_dir(s, t, data) / "pick.json"
    if out.exists():
        return read(out)
    rj = read(clp_dir(s, t, data) / "renders.json")
    if rj is None:
        raise SystemExit(f"{s} {t}: no renders (`render` first)")
    npz = clp_dir(s, t, data) / "renders.npz"
    if file_sha(npz) != rj["npz_sha256"]:
        raise SystemExit(f"{npz} is not the one renders.json names")
    ans = {c: read(answers_path(s, t, c, data)) for c in O.CLASSES}
    if {c: file_sha(answers_path(s, t, c, data)) for c in O.CLASSES} != rj["answers_sha256"]:
        raise SystemExit(f"{s} {t}: the answers changed since the renders")
    feats = feats or model_feats()
    z = np.load(npz)
    names, own = plan["dis"]["common"], plan["dis"]["own"]
    rf = {c: {a: {names[j]: list(map(float, feats(c, z[key_of(c, a, j)], float(z[key_of(c, a, j) + "_lufs"][0]))))
                  for j in range(len(names))} for a in PA.AMPS} for c in O.CLASSES}
    stem = ans[O.CLASSES[0]]["stem_feat"]
    try:
        res = O.classify(stem, rf, names, own)
    except SystemExit as e:
        stop("clp", O.CLP_STOPS[2], f"{s} {t}: {e}", data)
    own_picks = {c: O.own_amp_pick(stem, rf, c, own[c]) for c in O.CLASSES}
    cls, amp = res["cls"], res["amp"]
    x = ans[cls]["answers"][amp]
    idx = [names.index(n) for n in own[cls]]
    g0 = float(x["settings"][L.OUTPUT])
    tab = s_table or TR.s_table()
    gain, wanted, short = L.matched_gain(g0, tab[amp][cls], [rj["lufs"][cls][amp][i] for i in idx])
    body = {"schema": SCHEMA["pick"], "set": s, "tag": t, "cls": cls, "amp": amp, "margin": res["margin"],
            "tie": res["tie"], "by_cls": res["by_cls"], "dist_common": res["dist"], "dist_own": res["own_dist"],
            "own_picks": {c: {"amp": p[0], "dist": p[1]} for c, p in own_picks.items()},
            "preset": {"amp": amp, "select": x["select"], "settings": L.with_output(x["settings"], gain), "cls": cls,
                       "output_gain": {"from": g0, "to": gain, "wanted": wanted, "shortfall": short}},
            "renders_sha256": file_sha(clp_dir(s, t, data) / "renders.json"),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    return body


def do_pick(plan, data=None, feats=None, log=print):
    n = 0
    for s, t in plan["clp"]["order"]:
        if (clp_dir(s, t, data) / "pick.json").exists():
            continue
        halt_if_stopped(data)
        feats = feats or model_feats()
        p = clp_pick(s, t, plan, data, feats)
        n += 1
        log(f"PICK {s} {t}: written")                  # no class in the log line: the outcome reads it
        del p
    return n


# --- OCL: sfl-october and its score (renders) ----------------------------------------------------------------------------------------

def ocl_prepare(t, plan, data=None):
    """The song's product folder: the stored window (and window.json), brd-model's stored preset, the stored October
    C′ DI as rebuilt.npy, and rebuild.json naming it (zero renders, once). -> the folder."""
    import numpy as np

    from learn import board_rebuild as RB
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    d = ocl_dir(t, data)
    sp = plan["ocl"]["songs"][t]
    f = ocl_inputs(t, data)
    for name in ("window.npz", "window.json", "preset.json", "rebuilt.npy"):
        if name in sp["files"]:
            copy_once(f[name], d / name, sp["files"][name], data)
    rb = d / "rebuild.json"
    if not rb.exists():
        fold = int(sp["fold"])
        net = RB.pinned_net(fold)       # brda-1's held-out fold: NETS (0, 2) or NETS_REAL (1, 3), as brda-1 rebuilt it
        if net is None:
            stop("ocl", O.OCL_STOPS[2], f"{t}: fold {fold} has no pinned C′ net", data)
        stem = np.asarray(np.load(d / "window.npz")["stem"], np.float64)
        reeq = {"re_eq_folds_0_1_3": RB.NETS_REAL_REEQ} if fold in RB.NETS_REAL else {}   # brda-1's record's wording
        save_once(rb, {"schema": PR.SCHEMA_REBUILD, "fold": fold, "net_sha256": net, **reeq,
                       "average_sha256": RB.AVERAGE_SHA, "stem_sha256": SS.npy_sha(stem), "recipe": RB.RECIPE_RULE,
                       "fallback": None, "di_sha256": file_sha(d / "rebuilt.npy"),
                       "source": "brda-1's stored October C′ rebuild (board-realamp/work/di/), its fold the stored "
                                 "plan's; not rebuilt here", "check_schema": SCHEMA["rebuild"]}, data)
    return d


def ocl_docs(t, route, data=None):
    """(Zero renders.) The four rows' preset docs: control (brda-1's stored answer), shipped (trim-0.05), sfl-october
    (route.json's preset) and brd-model."""
    from learn import board as B

    f = ocl_inputs(t, data)

    def doc(p):
        x = read(p)
        return B.preset_doc(int(x["select"]), x["settings"])
    return {O.CONTROL_ROW: doc(f["entry_preset"]), O.SHIPPED_ROW: doc(f["shipped_preset"]),
            O.ROW_OCL: B.preset_doc(int(route["select"]), route["settings"]), O.MODEL_ROW: doc(f["preset.json"])}


def preset_sha(doc):
    from learn import board as B

    return hashlib.sha256(B.preset_bytes(doc)).hexdigest()


def ocl_score(t, plan, route, data=None, make=None, log=print, score_parts=None):
    """The four rows through the song's true DI (2 renders a distinct preset), written once. A J0 that is not finite or
    not positive is a coded stop. -> score.json's body."""
    import math

    from learn import audibility_measure as AM
    from learn import board_realamp_run as RAR
    from learn import board_tame as T
    from learn import board_tame_built as TB
    from learn import board_tame_run as TR

    out = score_path(t, data)
    if out.exists():
        return read(out)
    sp = plan["ocl"]["songs"][t]
    docs = ocl_docs(t, route, data)
    if preset_sha(docs[O.CONTROL_ROW]) != sp["control_sha256"]:
        raise SystemExit(f"{t}: the control is not the preset brda-1's score.json scored")
    for row, d in docs.items():
        save_same(preset_path(t, row, data), {**d, "row": row}, data)
    di, judge = TB.scorer(OCL_SET, t, data) if score_parts is None else score_parts
    mk = make or TR.path_gate(plan)
    by_sha, rows, renders = {}, {}, 0
    for row in O.OCL_ROWS:
        sha = preset_sha(docs[row])
        if sha not in by_sha:
            y, pre_s = RAR.render_card(di, docs[row], mk)
            renders += 2
            j = dict(judge(y))
            if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in j.values()):
                stop("ocl", O.OCL_STOPS[1], f"{t} {row}: {j}", data)
            by_sha[sha] = {"j0": j, "render_sha256": AM.audio_sha(y), "preroll_s": pre_s, "row": row}
        g = by_sha[sha]
        rows[row] = {"preset_sha256": sha, "j0": g["j0"], "render_sha256": g["render_sha256"],
                     "preroll_s": g["preroll_s"], "same_as": None if g["row"] == row else g["row"]}
    stored = sp["control_stored"]
    ln = {h: T.ln_of(rows[O.CONTROL_ROW]["j0"][h], stored[h]) for h in ("A", "B")}
    ok = abs(ln["B"]) <= O.SCORE_TOL
    body = {"schema": SCHEMA["score"], "tag": t, "rows": rows, "control": {"stored": stored, "ln": ln, "ok": ok},
            "route": {"route": route["route"], "reason": route.get("reason"), "levelling": route.get("levelling"),
                      "sha256": file_sha(ocl_dir(t, data) / "route.json")},
            "renders": renders, "render_path": mk.path() if hasattr(mk, "path") else None,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"SCORE {t}: control ln {ln['B']:+.4f} ({'ok' if ok else 'DROPPED'}); {renders} renders")
    return body


def save_same(p, doc, data=None):
    """A preset file written once, or left as it is when it already holds the same preset."""
    p = pathlib.Path(p)
    if p.exists():
        if preset_sha(_bare(read(p))) != preset_sha(_bare(doc)):
            raise SystemExit(f"{p} holds another preset: refused")
        return p
    return save_once(p, doc, data)


def _bare(doc):
    from learn import board as B

    return B.preset_doc(int(doc["select"]), doc["settings"])


def ocl_song(t, plan, data=None, make=None, lists=None, log=print, search=None, chain=None, score_parts=None):
    """One brda-1 song: the folder, brd-one's chain with the LUFS step (the product's search unless `search` is given:
    the seam; the carrier's place by the reading this check was sealed under), then the score. -> renders."""
    from learn import board_tame_run as TR

    d = ocl_prepare(t, plan, data)
    mk = make or TR.path_gate(plan)
    had = (d / "route.json").exists()
    route = (chain or O.chain)(d, "lufs", make=mk, lists=lists, log=log, search=search or O.product_search,
                               placement=CP.ENVELOPE)
    renders = 0 if had else int(route.get("renders") or 0) + int(((route.get("tame") or {}).get("renders")) or 0)
    log(f"CHAIN {t}: {route['route']}{' (' + str(route.get('reason')) + ')' if route.get('reason') else ''}; "
        f"{renders} renders")
    sc = ocl_score(t, plan, route, data, mk, log, score_parts)
    return renders + int(sc["renders"])


def do_search(plan, shard, data=None, make=None, lists=None, log=print, checks=None, **kw):
    total, t0 = 0, time.time()
    for t in mine(plan["ocl"]["order"], shard):
        if score_path(t, data).exists():
            continue
        halt_if_stopped(data)
        f = ocl_inputs(t, data)
        now = {k: file_sha(p) for k, p in f.items() if p.exists()}
        (checks or (lambda: song_checks(now, plan["ocl"]["songs"][t]["files"], plan, data)))()
        total += ocl_song(t, plan, data, make, lists, log, **kw)
        log(f"  shard {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


# --- the records, the summary and the outcome (zero renders) --------------------------------------------------------------------

def record_files(plan, data=None):
    """{relative path: sha256} of every record this check wrote for the plan's songs (inputs copied excluded)."""
    files, miss = {}, []
    for s, t in plan["clp"]["order"]:
        d = clp_dir(s, t, data)
        want = [d / c / "answers.json" for c in O.CLASSES] + [d / "renders.json", d / "renders.npz", d / "pick.json"]
        for p in want:
            if p.exists():
                files[str(p.relative_to(croot(data)))] = file_sha(p)
            else:
                miss.append(str(p.relative_to(croot(data))))
    for t in plan["ocl"]["order"]:
        d = ocl_dir(t, data)
        need = [d / n for n in ("rebuild.json", "carrier.json", "route.json", "score.json")]
        for p in need:
            if not p.exists():
                miss.append(str(p.relative_to(croot(data))))
        for p in sorted([*need, *(d / n for n in ("carrier.npy", "start.json", "search.json", "search-rerun.json")),
                         *sorted((d / "presets").glob("*.json"))]):
            if p.exists():
                files[str(p.relative_to(croot(data)))] = file_sha(p)
    if stop_path(data).exists():
        files["stop.json"] = file_sha(stop_path(data))
    return files, miss


def do_records(data=None, entry=None):
    """records.json, once. `entry` is origin/main's ledger (`records_guard`'s): the amendments from the plan's commit
    are listed, each one's written_before verified on disk first."""
    plan = the_plan(data)
    am = amendments(entry, plan)
    for a in am:
        why = written_before_refusal(a, data)
        if why:
            raise SystemExit(why)
    files, miss = record_files(plan, data)
    if miss and not stop_path(data).exists():
        raise SystemExit(f"{len(miss)} records missing: {miss[:4]}")
    clp_r = sum(int((read(clp_dir(s, t, data) / "renders.json") or {}).get("renders") or 0)
                for s, t in plan["clp"]["order"])
    ocl_r = 0
    for t in plan["ocl"]["order"]:
        r, sc = read(ocl_dir(t, data) / "route.json") or {}, read(score_path(t, data)) or {}
        ocl_r += int(r.get("renders") or 0) + int(((r.get("tame") or {}).get("renders")) or 0) + int(
            sc.get("renders") or 0)
    doc = {"schema": SCHEMA["records"], "plan_sha256": file_sha(plan_path(data)), "files": files,
           "missing": miss, "stopped": stop_path(data).exists(),
           "renders": {"clp": clp_r, "ocl": ocl_r, "all": clp_r + ocl_r},
           "songs": {"clp": len(plan["clp"]["order"]), "ocl": len(plan["ocl"]["order"])},
           "commits": {"plan": plan.get("commit"), "amendments": am},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(records_path(data), doc, data)
    return doc, file_sha(records_path(data))


def records_checked(data=None):
    """records.json against the files now (and against plan.json). -> (plan, records)."""
    if not records_path(data).exists():
        raise SystemExit(f"{records_path(data)}: no records (`records` first)")
    plan, rd = the_plan(data), read(records_path(data))
    if rd["plan_sha256"] != file_sha(plan_path(data)):
        raise SystemExit("records.json was made from another plan.json")
    now, _ = record_files(plan, data)
    if now != rd["files"]:
        moved = sorted(k for k in set(now) | set(rd["files"]) if now.get(k) != rd["files"].get(k))
        raise SystemExit(f"the records changed since records.json: {moved[:4]}")
    return plan, rd


def clp_rows(plan, data=None):
    """(Zero renders; after every pick.) Per song: the pick, the known class (built) or research's (released, from the
    stored preset.json), the margin, the tie, today's own-DI amp pick for research's class against the stored amp, and
    the fresh research-class answers against the stored answers.json."""
    from learn import board_tame as T

    out = {}
    for s, t in plan["clp"]["order"]:
        p = read(clp_dir(s, t, data) / "pick.json")
        d = stored_dir(s, t, data)
        pre, sa = read(d / "preset.json"), read(d / "answers.json")
        research = pre["cls"]
        fresh = read(answers_path(s, t, research, data))
        same = None
        if sa is not None:
            same = all(fresh["answers"][a]["settings"] == sa["answers"][a]["settings"] and
                       fresh["answers"][a]["select"] == sa["answers"][a]["select"] for a in sa["answers"])
        out[t] = {"set": s, "kind": "built" if s in O.BUILT else "released", "pick": p["cls"], "amp": p["amp"],
                  "known": O.BUILT[s]["cls"] if s in O.BUILT else None, "research": research,
                  "flip": p["cls"] != research, "margin": p["margin"], "tie": p["tie"],
                  "title": (T.SONG_SETS[s]["songs"][t] if s in O.RELEASED_SETS else None),
                  "today_amp": {"stored": pre["amp"], "own_pick": p["own_picks"][research]["amp"],
                                "same": pre["amp"] == p["own_picks"][research]["amp"]},
                  "research_answers_reproduced": same}
    return out


def ocl_songs(plan, data=None):
    """(Zero renders.) `board_one.ocl_read`'s input from the score records."""
    out = {}
    for t in plan["ocl"]["order"]:
        sc, r = read(score_path(t, data)), read(ocl_dir(t, data) / "route.json")
        out[t] = {"control_ok": bool(sc["control"]["ok"]), "fallback": r.get("reason") if r["route"] == "model"
                  else None, "j0": {row: sc["rows"][row]["j0"] for row in O.OCL_ROWS}}
    return out


def summary(plan, data=None):
    """(N1's form.) The raw numbers, no code: CLP per song and per known class; OCL per song (each row's J0, the ln
    against shipped on both halves), the fallbacks, the drops; the renders."""
    from learn import board_tame as T

    rows = clp_rows(plan, data)
    built = {c: {"n": sum(1 for r in rows.values() if r["known"] == c),
                 "right": sum(1 for r in rows.values() if r["known"] == c and r["pick"] == c)} for c in O.CLASSES}
    songs = ocl_songs(plan, data)
    ocl = {t: {"control_ok": s["control_ok"], "fallback": s["fallback"],
               "j0_B": {row: s["j0"][row]["B"] for row in O.OCL_ROWS},
               "ln_B": T.ln_of(s["j0"][O.ROW_OCL]["B"], s["j0"][O.SHIPPED_ROW]["B"]),
               "ln_A": T.ln_of(s["j0"][O.ROW_OCL]["A"], s["j0"][O.SHIPPED_ROW]["A"])} for t, s in songs.items()}
    return {"clp": {"built": built, "songs": rows,
                    "released_flips": sorted(t for t, r in rows.items() if r["kind"] == "released" and r["flip"]),
                    "today_amp_same": sum(r["today_amp"]["same"] for r in rows.values()),
                    "research_answers_reproduced": sum(bool(r["research_answers_reproduced"]) for r in rows.values())},
            "ocl": ocl, "renders": read(records_path(data))["renders"]}


def do_summary(data=None):
    plan, _ = records_checked(data)
    if stop_path(data).exists():
        return {"stopped": read(stop_path(data))}
    return summary(plan, data)


def outcome_doc(plan, data=None, sessions=None, tq=None):
    """(Zero renders.) CLP, OCL and the PARTS cell from the records (a stop gives the stopped cells)."""
    st = read(stop_path(data)) if stop_path(data).exists() else None
    out = {"schema": SCHEMA["outcome"], "phase": O.KEY_CHECK_OUT, "stop": st}
    if st and st["part"] == "clp":
        out["clp"] = {"code": O.CLP_STOPPED}
    elif st and not all((clp_dir(s, t, data) / "pick.json").exists() for s, t in plan["clp"]["order"]):
        out["clp"] = {"code": None, "why": "picks incomplete"}                    # a stop while picks were running
    else:
        rows = clp_rows(plan, data)
        r = O.clp_read({t: v["pick"] for t, v in rows.items()},
                       {t: v["known"] for t, v in rows.items() if v["known"]})
        out["clp"] = {"code": O.B_code(r["state"], O.CLP_TABLE), **r, "songs": rows}
    if st and st["part"] == "ocl":
        out["ocl"] = {"code": O.OCL_STOPPED}
    elif st:
        out["ocl"] = {"code": None, "why": "not read: CLP stopped"}
    else:
        out["ocl"] = O.ocl_read(ocl_songs(plan, data), sessions, tq)
    clp_c = out["clp"]["code"] or O.CLP_STOPPED
    ocl_c = out["ocl"]["code"] or O.OCL_STOPPED
    code = O.B_code({"clp": clp_c, "ocl": ocl_c}, O.PARTS_TABLE)
    cell = next(c for c in O.PARTS_TABLE if c["code"] == code)
    out["parts"] = {"code": code, "class_step": cell["class_step"], "levelling": cell["levelling"],
                    "options": O.OPTIONS if cell["levelling"] == "decide" else None, "then": cell["then"],
                    "decision_key": O.KEY_DECISION if cell["levelling"] == "decide" else None}
    return out


def do_outcome(data=None, entry=None, sessions=None, tq=None):
    """The outcome, once (zero renders): refuses before phase_board_one_check holds records.json's sha256 on
    origin/main, and after a read. -> (outcome.json's body, sha256)."""
    from learn import product_parity as PP
    from learn import product_stock as S

    if outcome_path(data).exists():
        raise SystemExit(f"{outcome_path(data)} exists: the outcome is read once")
    entry = PP.main_entry() if entry is None else entry
    why = records_refusal(entry, file_sha(records_path(data)) if records_path(data).exists() else "")
    if why:
        raise SystemExit(why)
    plan, _ = records_checked(data)
    body = {**outcome_doc(plan, data, S.sessions_of(data) if sessions is None else sessions, tq),
            "records_sha256": file_sha(records_path(data)), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(outcome_path(data), body, data)
    return body, file_sha(outcome_path(data))


# --- the command line -------------------------------------------------------------------------------------------------------------

def shard(s):
    a, b = s.split("/")
    return int(a), int(b)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_one_check", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "answers", "render", "pick", "search", "records", "summary", "outcome"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(O.data_root()))
        if name in ("render", "search"):
            p.add_argument("--shard", type=shard, default=(0, 1))
    a = ap.parse_args(argv)
    log = (lambda m: print(m, flush=True))
    t0 = time.time()
    if a.cmd == "plan":
        doc, sha = do_plan(a.data_dir)
        print(f"PLAN DONE: CLP {len(doc['clp']['order'])} songs, OCL {len(doc['ocl']['order'])} songs; plan.json "
              f"sha256 {sha}")
    elif a.cmd in ("answers", "render", "pick", "search"):
        plan = run_guard(a.data_dir)
        if a.cmd == "answers":
            n = do_answers(plan, a.data_dir, log)
            print(f"ANSWERS DONE: {n} songs, {time.time() - t0:.0f} s")
        elif a.cmd == "pick":
            n = do_pick(plan, a.data_dir, log=log)
            print(f"PICK DONE: {n} songs, {time.time() - t0:.0f} s")
        else:
            fn = do_render if a.cmd == "render" else do_search
            n = fn(plan, a.shard, a.data_dir, log=log)
            print(f"{a.cmd.upper()} DONE {a.shard[0]}/{a.shard[1]}: {n} renders, {time.time() - t0:.0f} s")
    elif a.cmd == "records":
        doc, sha = do_records(a.data_dir, records_guard(a.data_dir))
        print(f"RECORDS DONE: {len(doc['files'])} files, {doc['renders']['all']} renders, stopped {doc['stopped']}; "
              f"for {O.KEY_CHECK}: sha256 {sha}")
    elif a.cmd == "summary":
        print(json.dumps(do_summary(a.data_dir), indent=1, default=float))
    else:
        body, sha = do_outcome(a.data_dir)
        print(f"CLP {body['clp']['code']}; OCL {body['ocl']['code']}; PARTS {body['parts']['code']}: "
              f"{body['parts']['then']}")
        print(f"for {O.KEY_CHECK_OUT}: outcome.json sha256 {sha}")


if __name__ == "__main__":
    main()
