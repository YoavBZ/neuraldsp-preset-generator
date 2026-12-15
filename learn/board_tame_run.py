"""brd-tame's Phase 2 runner (ledger `board` `phase_board_tame`; the rules in `learn/board_tame.py`): brd-tame and
brd-tame-lock on the 5 released songs' stored product runs (`auditions/product-2026-12-08/<tag>/`, read only).

    $MAIN -m learn.board_tame_run plan --data-dir ~/ndsp-presets                      # zero renders: plan.json, once
    $MAIN -u -m learn.board_tame_run levels --shard k/3 --data-dir ~/ndsp-presets     # 8 a song: brd-model and Product
                                                                                      # on the 2 live stock DIs
    $MAIN -u -m learn.board_tame_run trim --which tame --shard k/3 --data-dir ~/ndsp-presets   # the trim-back
    $MAIN -u -m learn.board_tame_run lock --shard k/3 --data-dir ~/ndsp-presets       # the locked search (~265 a song)
    $MAIN -u -m learn.board_tame_run trim --which lock --shard k/3 --data-dir ~/ndsp-presets
    $MAIN -m learn.board_tame_run status --data-dir ~/ndsp-presets                    # zero renders: the records' hashes

`--set released-2` (2026-12-13; `board_tame.SONG_SETS`): the same steps on the 6 more released songs, their product
runs under `auditions/product-2026-12-13/`, their records under <data>/board-tame/released-2/ (plan.json its own);
`lock` and `trim --which lock` refuse there (brd-tame-lock dropped from brdu-1). Without `--set`: the 5 sealed songs,
every path and record as before.

Every step refuses unless origin/main's ledger holds `phase_board_tame`, HEAD is on origin/main with no uncommitted
change under learn/ or scripts/, the renderer reports the decided render path (`phase_product_render_path`, the
released runs' own), and the stock and model data equal plan.json's (`product_stock.stock_refusal`). Before each song's
renders: the disk guard (15 GB) and the machine check (no separation beside, a render slot, at most 3 render servers).
Writes go under <data>/board-tame/released/ only; the product folders are hashed at `plan` and re-checked per song.

**trim** (per song and entry): the stored search replayed (`board_tame.replay`, strict: its trials and answer must
reproduce), the answer in the product's shipped form (`ship`: the inert time effects reset, brd-model's gate), then
in ONE renderer process primed with the answer: the answer (its value within START_TOL of the record's fresh final,
else the song refuses "reference"; one rerun), the trim-back (`board_tame.trim_back`, EPS, the search's bound, the level
condition on brd-model's live-stock wanted gain), the inert tidy; then the result rendered fresh (unusable: the shipped
answer stands), the loudness step on the 2 live stock DIs (4 renders); a level miss goes back once with the measured
excess, then falls back to brd-model's preset ("level"). -> trim.json and presets/<entry>.json.

**lock**: `board_search_run.stage` from brd-model's preset (`choose_start`), brda-1's arguments, through
`board_tame.locked_stage` (step 1 on `LockSpace`, step 2's dims less `locked_keys(amp)`); its start reference (2 renders) in its
own folder; a technical start miss rerun once; refused if any locked key moved (B4) or a time effect is on.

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

from learn import board_tame as T  # noqa: E402  (stdlib at import)

SCHEMA_PLAN = "board-tame-plan-1"
WHICH = {"tame": T.TAME, "lock": T.TAME_LOCK}
PRODUCT_FILES = ("search.json", "route.json", "preset.json", "start.json", "carrier.npy", "carrier.json",
                 "rebuilt.npy", "rebuild.json", "window.npz", "window.json")
REFERENCE_RERUNS = 1                              # a reference miss is rerun once in a new process (TECHNICAL)


# --- the song set (`board_tame.SONG_SETS`; `--set`, default `released`: the 5 sealed songs, unchanged) ----------------

_SET = {"name": T.DEFAULT_SET}


def use_set(name):
    """Every path, the plan, the status and the page follow song set `name` from here on. -> its spec."""
    if name not in T.SONG_SETS:
        raise SystemExit(f"unknown song set {name!r} (one of {sorted(T.SONG_SETS)})")
    _SET["name"] = name
    return T.SONG_SETS[name]


def set_name():
    return _SET["name"]


def song_set():
    return T.SONG_SETS[_SET["name"]]


def lock_refusal(spec=None):
    """(Pure.) Why the locked search may not run on this song set (brd-tame-lock dropped from brdu-1 for later
    sets), or None."""
    spec = song_set() if spec is None else spec
    return None if spec.get("lock") else f"song set {set_name()!r}: brd-tame-lock is not made (dropped from brdu-1)"


# --- paths and guarded writes ----------------------------------------------------------------------------------------------

def released_root(data=None):
    return T.root(data) / set_name()


def song_dir(t, data=None):
    return released_root(data) / t


def entry_dir(t, which, data=None):
    return song_dir(t, data) / which


def product_dir(t, data=None):
    return T.data_root(data) / song_set()["dir"] / t


def plan_path(data=None):
    return released_root(data) / "plan.json"


def preset_path(t, entry, data=None):
    return song_dir(t, data) / "presets" / f"{entry}.json"


def write_refusal(p, data=None):
    """(Pure on paths.) Writes go under <data>/board-tame/ only: why not, or None."""
    p = pathlib.Path(p).expanduser().resolve()
    mine = T.root(data).resolve()
    if p != mine and mine not in p.parents:
        return f"{p}: writes go under {mine} only"
    return None


def save_once(p, obj, data=None):
    why = write_refusal(p, data)
    if why:
        raise SystemExit(why)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    tmp.replace(p)
    return obj


read = T.read_json
file_sha = T.file_sha


# --- the guards ----------------------------------------------------------------------------------------------------------------

def declared_refusal(entry):
    """(Pure.) Why no step may run: origin/main's ledger must hold the declaration."""
    if not isinstance((entry or {}).get(T.KEY), dict):
        return f"origin/main's ledger has no {T.KEY}: the declaration PR merges first"
    return None


def code_refusal(on_main, dirty):
    """(Pure.) Why this code may not render: HEAD must be on origin/main, with nothing uncommitted under learn/ or
    scripts/ (`dirty`: git status --porcelain)."""
    if not on_main:
        return "HEAD is not on origin/main: run the merged code"
    if str(dirty).strip():
        return f"uncommitted changes under learn/ or scripts/: {str(dirty).strip().splitlines()[:3]}"
    return None


def code_state():
    """(on_main, dirty, head) from git (a fetch first)."""
    from learn import board as B

    B.git("fetch", "-q", "origin", "main")
    head = B.git("rev-parse", "HEAD").stdout.strip()
    on = B.git("merge-base", "--is-ancestor", "HEAD", "origin/main").returncode == 0
    dirty = B.git("status", "--porcelain", "--", "learn", "scripts").stdout
    return on, dirty, head


def guard(entry=None, code=None):
    """The run's refusals (the declaration, the code). -> (entry, head)."""
    from learn import product_parity as PP

    entry = PP.main_entry() if entry is None else entry
    why = declared_refusal(entry)
    if why:
        raise SystemExit(why)
    on, dirty, head = code_state() if code is None else code
    why = code_refusal(on, dirty)
    if why:
        raise SystemExit(why)
    return entry, head


def song_refusal(t, plan, now_files, now_stock):
    """(Pure.) Why song t's inputs are not plan.json's, or None: every product file's sha256 and the stock record."""
    from learn import product_stock as S

    want = plan["songs"][t]["files"]
    bad = sorted(f for f in set(want) | set(now_files) if want.get(f) != now_files.get(f))
    if bad:
        return f"{t}: the product folder changed since the plan ({bad})"
    return S.stock_refusal(plan["stock"], now_stock)


def product_files(t, data=None):
    d = product_dir(t, data)
    return {f: file_sha(d / f) for f in PRODUCT_FILES if (d / f).exists()}


# --- the plan (zero renders) -----------------------------------------------------------------------------------------------------

def plan_doc(data=None, entry=None, head=None, stock=None, path_id=None):
    """plan.json's body: per released song its product files' sha256, class, amp, route and the search record's
    render path; the stock and model data now; the decided render path; the code commit."""
    from learn import product_parity as PP
    from learn import product_stock as S

    want = PP.wanted_path(entry) if path_id is None else path_id
    songs = {}
    for t, title in song_set()["songs"].items():
        d = product_dir(t, data)
        route, pre = read(d / "route.json"), read(d / "preset.json")
        if route is None or pre is None:
            raise SystemExit(f"{t}: the product folder lacks route.json or preset.json")
        if route.get("render_path") != want:
            raise SystemExit(f"{t}: the released run rendered on {route.get('render_path')!r}, not {want!r}")
        songs[t] = {"title": title, "cls": pre["cls"], "amp": pre["amp"], "route": route["route"],
                    "files": product_files(t, data), "start_form": route.get("start_form")}
    doc = {"schema": SCHEMA_PLAN, "phase": T.KEY, "songs": songs, "order": list(song_set()["songs"]),
           "render_path": want, "stock": S.stock_now(data) if stock is None else stock, "commit": head, "eps": T.EPS,
           "level_tol_db": T.LEVEL_TOL_DB, "lock_knob": dict(T.LOCK_KNOB), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if set_name() != T.DEFAULT_SET:                    # the 5-song plan's form stays as sealed
        doc.update({"song_set": set_name(), "product_dir": song_set()["dir"], "lock": bool(song_set()["lock"])})
    return doc


def do_plan(data=None, entry=None, code=None):
    entry, head = guard(entry, code)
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


# --- the product's forms (pure apart from the product's own code) ---------------------------------------------------------------

def ship(answer, pre):
    """The answer as the product ships it: `product_rebuild.reset_inert_effects` against brd-model's settings, then
    `model_preset.canonical_gate` (GATE_FROM: brd-model's gate). -> settings {"module/key": stored}."""
    from learn import board_fx_set as FS
    from learn import product_rebuild as PR

    settings, _ = PR.reset_inert_effects(answer, pre["settings"])
    M = FS.model_preset_module()
    settings, _ = M.canonical_gate(settings, pre["settings"], pre["cls"])
    return settings


def product_preset(d):
    """Product's preset (brd-prod as shipped: `board_fx_set.prod_doc`). -> board doc with "amp"."""
    from learn import board_fx_set as FS

    return FS.prod_doc(read(pathlib.Path(d) / "route.json"), read(pathlib.Path(d) / "preset.json"))


def canon_of(amp):
    """The canonical form the trim-back reads keys through: C1a's (pedals, gate) then C1b's (rooms, phase, effects),
    on {"module/key"} settings."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import local_objective as LO

    f1, f2 = F.make_canon(amp), C.make_canon(amp)

    def canon(s):
        return LO.sdict(f2(f1(LO.tdict(s))))
    return canon


def setting_key(settings):
    return json.dumps(sorted(settings.items()))


# --- the live stock and the loudness step (renders) ---------------------------------------------------------------------------

def stock_dis(cls):
    """The class's two live stock DIs, as `product_path.cmd_render` reads them (`song_bank.measure`'d sections)."""
    import numpy as np

    from learn import amp_di_compare as A1
    from learn import pretrain_set as PS
    from learn import song_bank as SB

    stock = json.loads((A1.a1_dir() / "plan.json").read_text())["stock"][cls]
    return [s["di"] for s in stock], [SB.measure(PS.section_audio(s["di_path"], s["start_s"])).astype(np.float32)
                                      for s in stock]


def s_table():
    from learn import pipeline_fix as P

    return json.loads((P.out_dir() / "ls" / "s-table.json").read_text())["table"]


def trim_lufs(y):
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_aug as SA

    a, b = int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR)
    return float(SA.lufs(np.asarray(y, np.float64)[a:b]))


def loudness(make, select, settings, amp, cls, dis=None, table=None):
    """The shipped loudness step (`loudness_step.matched_gain`, `product_path.cmd_pick`'s rule) on the class's two live
    stock DIs (fresh primed trimmed renders, 4). -> {"from", "to", "wanted", "short", "w", "lufs", "renders"}."""
    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import loudness_step as L

    names, dis = stock_dis(cls) if dis is None else dis
    st = LO.tdict(settings)
    lufs = [trim_lufs(AM.fresh_render(make, di, int(select), st, st)) for di in dis]
    g0 = float(settings[L.OUTPUT])
    gain, want, short = L.matched_gain(g0, (table or s_table())[amp][cls], lufs)
    return {"from": g0, "to": gain, "wanted": want, "short": short, "w": g0 + want, "lufs": lufs, "stock": names,
            "renders": 2 * len(dis)}


def level_ok(own, model, tol=T.LEVEL_TOL_DB):
    """(Pure.) The level condition on the stock DIs: the preset's shortfall within brd-model's own plus tol. -> (ok,
    the signed extra dB the carrier check must ask for: 0 when ok)."""
    allow = abs(model["short"]) + tol
    ex = abs(own["short"]) - allow
    if ex <= 0:
        return True, 0.0
    return False, math.copysign(ex, own["short"])


def level_dict(model_level):
    from learn import loudness_step as L

    return {"w_model": model_level["w"], "lo": L.RANGE[0], "hi": L.RANGE[1], "tol": T.LEVEL_TOL_DB, "extra": 0.0}


# --- the levels (8 renders a song) ---------------------------------------------------------------------------------------------

def levels_path(t, data=None):
    return song_dir(t, data) / "levels.json"


def do_levels(plan, tags, data=None, make=None, log=print, checks=None):
    """brd-model's and Product's loudness step on the live stock DIs, per song, once. -> renders."""
    total = 0
    for t in tags:
        if levels_path(t, data).exists():
            continue
        (checks or song_checks)(t, plan, data)
        d = product_dir(t, data)
        pre = read(d / "preset.json")
        prod = product_preset(d)
        mk = make or path_gate(plan)
        dis = stock_dis(pre["cls"])
        tab = s_table()
        lv = {"model": loudness(mk, pre["select"], pre["settings"], pre["amp"], pre["cls"], dis, tab),
              "product": loudness(mk, prod["select"], prod["settings"], pre["amp"], pre["cls"], dis, tab)}
        lv["product"]["fits"] = level_ok(lv["product"], lv["model"])[0]
        renders = lv["model"]["renders"] + lv["product"]["renders"]
        save_once(levels_path(t, data), {"schema": T.SCHEMA["level"], "tag": t, **lv, "renders": renders,
                                         "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
        total += renders
        log(f"LEVELS {t}: model short {lv['model']['short']:+.1f} dB, product short {lv['product']['short']:+.1f} dB "
            f"(fits {lv['product']['fits']}); {renders} renders")
    return total


# --- the render context ------------------------------------------------------------------------------------------------------

def path_gate(plan):
    """A renderer factory under the decided render path (`board_realamp_run.PathGate`)."""
    from learn import board_realamp_run as RAR
    from learn import cc_build as CB

    return RAR.PathGate(CB.new_renderer, plan["render_path"])


def song_checks(t, plan, data=None):
    """Before a song's renders: its inputs as planned, the stock unchanged, the disk guard, the machine check."""
    from learn import product_parity as PP
    from learn import product_stock as S

    why = song_refusal(t, plan, product_files(t, data), S.stock_now(data))
    if why:
        raise SystemExit(why)
    PP.disk_guard()
    PP.machine_check()


class Evaluator:
    """The search's judge in one renderer process: evaluate(settings) -> {"value", "peak_dbfs", "lufs", "sha"},
    cached by the canonical setting (a setting is rendered once); `renders` counts the process's renders, its priming
    included."""

    def __init__(self, make, x32, select, judge, canon, prime, cache=None):
        self.make, self.x32, self.select, self.judge, self.canon = make, x32, int(select), judge, canon
        self.cache = {} if cache is None else cache
        self.renders, self.rr, self.prime = 0, None, prime

    def open(self):
        from learn import local_objective as LO

        self.rr = self.make()
        self.rr.render(self.x32, self.select, LO.tdict(self.prime))
        self.renders += 1

    def close(self):
        if self.rr is not None:
            self.rr.close()
            self.rr = None

    def __call__(self, settings):
        from learn import local_objective as LO

        k = setting_key(self.canon(settings))
        if k in self.cache:
            return self.cache[k]
        if self.rr is None:
            self.open()
        xs = LO.tdict(settings)
        y = self.rr.render(self.x32, self.select, xs)
        self.renders += 1
        v, pk, sha = self.judge(y, xs)
        e = {"value": v, "peak_dbfs": pk, "lufs": trim_lufs(y), "sha": sha}
        self.cache[k] = e
        return e


# --- the trim-back on one song (renders) ------------------------------------------------------------------------------------------

def trim_path(t, which, data=None):
    return entry_dir(t, which, data) / "trim.json"


def search_record_of(t, which, data=None):
    """The search record the entry trims: the product's (tame) or the locked search's (lock); the rerun when there is
    one. -> (record, its file)."""
    d = product_dir(t, data) if which == "tame" else entry_dir(t, which, data)
    for f in ("search-rerun.json", "search.json"):
        if (d / f).exists():
            return read(d / f), d / f
    raise SystemExit(f"{t}: no {which} search record (`lock` first)" if which == "lock" else f"{t}: no search.json")


def trim_song(t, which, plan, data=None, make=None, lists=None, log=print, inputs=None):
    """One song's entry (`which`: tame or lock): the trim-back, the final, the loudness step, the preset. Written once.
    -> trim.json's body."""
    from learn import board as B
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    out = trim_path(t, which, data)
    if out.exists():
        return read(out)
    d = product_dir(t, data)
    pre = read(d / "preset.json")
    amp, cls = pre["amp"], pre["cls"]
    lv = read(levels_path(t, data))
    if lv is None:
        raise SystemExit(f"{t}: no levels.json (`levels` first)")
    rec, rec_file = search_record_of(t, which, data)
    if rec.get("refused") or "answer" not in rec:
        return _save_fallback(t, which, pre, "search_refused", {"record": rec_file.name}, data)
    if which == "lock" and lock_problems(rec, amp):              # N5: the record on disk checked again (B4)
        raise SystemExit(f"{t}: the lock record does not hold the lock: {lock_problems(rec, amp)}")
    part, x32, ref, doc, stem, why = PR.search_inputs(d) if inputs is None else inputs
    if why:
        raise SystemExit(f"{t}: {why}")
    lists = PR.default_lists() if lists is None else lists
    space, lock2 = (T.LockSpace(), T.locked_keys(amp)) if which == "lock" else (None, ())
    rp = T.replay(rec, lists, space=space, step2_lock=lock2)
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    canon = canon_of(amp)
    answer = rec["answer"]["settings"]
    shipped = ship(answer, pre)
    start = rec["start_settings"]
    specs = rec["searched_dims"]
    bound = rec["step1"]["bound"]
    mk = make or path_gate(plan)
    sel = rec["answer"]["select"]
    cache = {}
    renders = 0
    reference = None
    for attempt in range(1 + REFERENCE_RERUNS):
        ev = Evaluator(mk, x32, sel, judge, canon, answer, cache={})
        try:
            e = ev(answer)
        finally:
            renders += ev.renders
            ev.close()
        miss = abs(T.loss(e["value"], rec["final_fresh"]["value"]))
        reference = {"value": e["value"], "stored": rec["final_fresh"]["value"], "ln": miss, "attempt": attempt}
        if miss <= SS.START_TOL:
            cache = ev.cache
            break
    else:
        return _save_fallback(t, which, pre, "reference", {"reference": reference, "renders": renders}, data)
    r = trim_rung(mk, x32, sel, judge, canon, answer, cache, shipped, start, specs, rp["path_values"], T.EPS, bound,
                  lv["model"], amp, cls)
    renders += r["renders"]
    passes, kept, reason, result = r["passes"], r["kept"], r["reason"], r["result"]
    if result is None:
        return _save_fallback(t, which, pre, reason or "level", {"passes": passes, "renders": renders,
                                                                  "reference": reference}, data)
    doc = B.preset_doc(int(sel), result)
    save_once(preset_path(t, WHICH[which], data), {**doc, "amp": amp, "cls": cls, "entry": WHICH[which]}, data)
    body = {"schema": T.SCHEMA["trim"], "tag": t, "which": which, "entry": WHICH[which], "eps": T.EPS,
            "record": {"file": rec_file.name, "sha256": file_sha(rec_file)}, "replay": {
                "answer_matches": rp["answer_matches"], "path_states": len(rp["path"])},
            "reference": reference, "passes": passes, "kept": kept, "fallback": None,
            "final_over_eps": bool(passes[-1]["final_fresh"]["over_eps"]),     # N2: reported, never a stop
            "preset_sha256": PR.preset_sha(doc), "renders": renders, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"TRIM {which} {t}: {len(passes[-1]['trim']['steps'])} steps kept of {len(passes[-1]['trim']['moved'])} moved; "
        f"loss {passes[-1]['final_fresh']['loss']:+.4f}{' OVER EPS (fresh)' if body['final_over_eps'] else ''}; "
        f"level short {passes[-1]['level']['short']:+.1f} dB; "
        f"{renders} renders")
    return body


def trim_rung(mk, x32, sel, judge, canon, prime, cache, shipped, start, specs, path_vals, eps, bound, model_level, amp,
              cls, finals=None, louds=None):
    """One rung of the trim-back after the reference (steps 2 to 8): the trim-back at `eps` in one renderer process
    primed with `prime` (the evaluations cached in `cache` by the canonical setting), the inert tidy, the result rendered
    fresh (unusable: the shipped answer stands), the loudness step on the 2 live stock DIs; a level miss goes back once
    with the measured excess, then falls back ("level"). `finals` and `louds` (Phase 1: dicts shared by a song's
    rungs) keep a setting's fresh render and loudness step so a setting is measured once; None measures every pass.
    -> {"result": the settings with the loudness step's output gain, or None on a fallback; "kept", "reason",
    "passes", "renders"}."""
    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import loudness_step as L
    from learn import scratch_search as SS

    level = level_dict(model_level)
    passes, renders = [], 0
    result, kept, reason = None, None, None
    for attempt in range(2):                      # the second only after a stock-DI level miss (step 8, once)
        ev = Evaluator(mk, x32, sel, judge, canon, prime, cache=cache)
        try:
            tb = T.trim_back(shipped, start, specs, path_vals, ev, eps, bound, level, canon)
            fb = None
        except T.Fallback as f:
            tb, fb = f.record, f.reason
        finally:
            renders += ev.renders
            ev.close()
        if fb:
            passes.append({"trim": _public_trim(tb), "fallback": fb, "level_extra": level["extra"]})
            result, kept, reason = None, "fallback", fb
            break
        res, tidied = T.tidy_inert(tb["result"], start, specs, canon)
        k = setting_key(res)
        if finals is not None and k in finals:
            vf, pkf, shaf = finals[k]
        else:
            xs = LO.tdict(res)
            y = AM.fresh_render(mk, x32, int(sel), xs, xs)
            renders += 2
            vf, pkf, shaf = judge(y, xs)
            if finals is not None:
                finals[k] = (vf, pkf, shaf)
        unusable = SS.usable(vf, pkf, bound)
        if unusable:
            res, kept = shipped, "search_answer"
        else:
            kept = "trim"
        k = setting_key(res)
        if louds is not None and k in louds:
            own = louds[k]
        else:
            own = loudness(mk, sel, res, amp, cls)
            renders += own["renders"]
            if louds is not None:
                louds[k] = own
        ok, extra = level_ok(own, model_level)
        lf = T.loss(vf, tb["v_ref"])
        passes.append({"trim": _public_trim(tb), "tidied": tidied, "final_fresh": {
            "value": vf, "peak_dbfs": pkf, "render_sha256": shaf, "unusable": unusable, "loss": lf,
            "over_eps": bool(lf > eps + SS.START_TOL)}, "kept": kept, "level": own, "level_ok": ok,
            "level_extra": level["extra"]})
        if ok:
            result = L.with_output(res, own["to"])
            break
        level = {**level, "extra": level["extra"] + extra}
    else:
        kept, reason, result = "fallback", "level", None
    return {"result": result, "kept": kept, "reason": reason, "passes": passes, "renders": renders}


def _public_trim(tb):
    """The trim-back's record without the result's full settings (kept in the preset file)."""
    return {k: v for k, v in tb.items() if k != "result"}


def _save_fallback(t, which, pre, reason, extra, data):
    """The entry gives brd-model's preset with `reason`."""
    from learn import board as B
    from learn import product_rebuild as PR

    doc = B.preset_doc(int(pre["select"]), pre["settings"])
    save_once(preset_path(t, WHICH[which], data), {**doc, "amp": pre["amp"], "cls": pre["cls"], "entry": WHICH[which],
                                                   "fallback": reason}, data)
    body = {"schema": T.SCHEMA["trim"], "tag": t, "which": which, "entry": WHICH[which], "eps": T.EPS,
            "kept": "fallback", "fallback": reason, **extra, "preset_sha256": PR.preset_sha(doc),
            "renders": int(extra.get("renders") or 0), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(trim_path(t, which, data), body, data)
    return body


def do_trim(plan, tags, which, data=None, make=None, log=print, checks=None):
    if which == "lock" and lock_refusal():
        raise SystemExit(lock_refusal())
    total = 0
    for t in tags:
        if trim_path(t, which, data).exists():
            continue
        if plan["songs"][t]["route"] != "rebuild" and which == "tame":
            raise SystemExit(f"{t}: the released run took the model route: nothing to trim")
        (checks or song_checks)(t, plan, data)
        total += int(trim_song(t, which, plan, data, make=make, log=log).get("renders") or 0)
    return total


# --- the locked search (renders) ---------------------------------------------------------------------------------------------------

def lock_problems(rec, amp):
    """(Pure.) B4 on a record: every locked key's answer value is the start's, none of them was searched in step 1 or
    step 2, and the record names the lock. -> [why]."""
    out = []
    lock = T.locked_keys(amp)
    if rec.get("space") != T.LOCK_SPACE_NAME:
        out.append(f"the record's space is {rec.get('space')!r}")
    if sorted(rec.get("step2_lock") or []) != sorted(lock):
        out.append("the record's step-2 lock is not the declared one")
    searched = {f"{s['module']}/{s['key']}" for s in rec.get("searched_dims") or []}
    searched |= set((rec.get("step1") or {}).get("searched_keys") or [])
    out += [f"{k} was searched" for k in lock if k in searched]
    if "answer" in rec:
        a, s = rec["answer"]["settings"], rec["start_settings"]
        out += [f"{k} moved: {s.get(k)} -> {a.get(k)}" for k in lock if a.get(k) != s.get(k)]
    return out


def lock_song(t, plan, data=None, make=None, lists=None, log=print, inputs=None):
    """brd-tame-lock's search on one song, its record written once (a technical start miss rerun once). -> record."""
    from learn import board as B
    from learn import board_rebuild as RB
    from learn import board_rebuild_run as R
    from learn import board_search_run as BSR
    from learn import local_objective as LO
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    d = product_dir(t, data)
    ed = entry_dir(t, "lock", data)
    part, x32, ref, doc, stem, why = PR.search_inputs(d) if inputs is None else inputs
    if why:
        raise SystemExit(f"{t}: {why}")
    amp = doc["amp"]
    form, start, bad = BSR.choose_start(doc["settings"], amp)
    if form is None:
        raise SystemExit(f"{t}: both start forms change what sounds ({bad})")
    if form != plan["songs"][t].get("start_form"):
        raise SystemExit(f"{t}: the start form {form} is not the released run's {plan['songs'][t].get('start_form')}")
    lists = PR.default_lists() if lists is None else lists
    mk = make or path_gate(plan)
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    key = {"sha256": hashlib.sha256((SS.npy_sha(x32) + PR.preset_sha(B.preset_doc(part["select"], LO.sdict(start)))
                                       + T.LOCK_SPACE_NAME).encode()).hexdigest()}
    rec = None
    for f, sf in (("search.json", "start.json"), ("search-rerun.json", "start-rerun.json")):
        p = ed / f
        if p.exists():
            rec = read(p)
        else:
            sref, used, lag = R.start_reference(PR._Ctx(mk), t, key, part, x32, judge, start, stem, path=ed / sf)
            base = {"carrier_sha256": SS.npy_sha(x32), "lag": RB.LAG, "start_renders": used, "lag_estimate": lag,
                    "lag_flagged": RB.lag_flag(lag), "entry": T.TAME_LOCK, "start_form": form}
            if not (isinstance(sref, (int, float)) and math.isfinite(sref)):
                rec = {**base, "refused": {"start_score": sref}, "renders": 0}
            else:
                rec = {**base, **T.locked_stage(part, x32, judge, mk, lists, start, sref, SS.START_TOL, log=log,
                                                budget=SS.BUDGET, amp=amp)}
            if "answer" in rec:
                bad = lock_problems(rec, amp)
                if bad:
                    raise SystemExit(f"{t}: the lock did not hold (B4): {bad}")
                on = B.time_effects_on(rec["answer"]["settings"])
                if on:
                    rec["refused"] = {"time_effects": on}
            save_once(p, rec, data)
        if lock_code(rec) != "start_miss":
            return rec
    return rec


def lock_code(rec):
    """(Pure apart from the product's refusal reader.) A lock record's refusal: "time_effects", the product's code
    (`product_rebuild.refusal_code`: start_forms, start_score, start_miss) or None."""
    from learn import product_rebuild as PR

    if ((rec or {}).get("refused") or {}).get("time_effects"):
        return "time_effects"
    return PR.refusal_code(rec)


def lock_done(t, data=None):
    """(Files only.) The song's locked search needs no more renders: a record in force that searched or refused for
    good, or a rerun already made."""
    ed = entry_dir(t, "lock", data)
    first, rerun = read(ed / "search.json"), read(ed / "search-rerun.json")
    if rerun is not None:
        return True
    return first is not None and lock_code(first) != "start_miss"


def do_lock(plan, tags, data=None, make=None, log=print, checks=None):
    why = lock_refusal()
    if why:
        raise SystemExit(why)
    total = 0
    for t in tags:
        if lock_done(t, data):
            continue
        (checks or song_checks)(t, plan, data)
        rec = lock_song(t, plan, data, make=make, log=log)
        total += int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
        log(f"LOCK {t}: {'refused ' + str(sorted(rec['refused'])) if rec.get('refused') else 'searched'}; "
            f"{rec.get('renders')} renders")
    return total


# --- status (zero renders) ------------------------------------------------------------------------------------------------------

def status(data=None):
    """Every Phase-2 record's sha256 and the renders used (the seal's inputs). -> dict."""
    out, renders = {}, 0
    for t in song_set()["songs"]:
        sd = song_dir(t, data)
        files = sorted(p for p in sd.rglob("*.json")) if sd.exists() else []
        out[t] = {str(p.relative_to(sd)): file_sha(p) for p in files}
        for p in files:
            r = read(p) or {}
            renders += int(r.get("renders") or 0) + int(r.get("start_renders") or 0)
    pp = plan_path(data)
    return {"plan_sha256": file_sha(pp) if pp.exists() else None, "files": out, "renders": renders}


# --- the command line ---------------------------------------------------------------------------------------------------------------

def shard(s):
    a, b = s.split("/")
    return int(a), int(b)


def plan_commit_refusal(plan, head):
    """(Pure.) Every Phase-2 record comes from the plan's commit."""
    if plan.get("commit") != head:
        return f"HEAD {str(head)[:12]} is not plan.json's commit {str(plan.get('commit'))[:12]}"
    return None


def _run(a, fn):
    if a.cmd == "lock" or (a.cmd == "trim" and a.which == "lock"):
        why = lock_refusal()
        if why:
            raise SystemExit(why)
    _, head = guard()
    plan = the_plan(a.data_dir)
    why = plan_commit_refusal(plan, head)
    if why:
        raise SystemExit(why)
    tags = mine(plan["order"], a.shard)
    t0 = time.time()
    n = fn(plan, tags)
    print(f"DONE {a.cmd} {a.shard[0]}/{a.shard[1]}: {n} renders, {time.time() - t0:.0f} s (HEAD {head[:12]})",
          flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tame_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "levels", "trim", "lock", "status"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.add_argument("--shard", type=shard, default=(0, 1))
        p.add_argument("--set", choices=sorted(T.SONG_SETS), default=T.DEFAULT_SET,
                       help="the song set (default: the 5 sealed released songs)")
        if name == "trim":
            p.add_argument("--which", choices=sorted(WHICH), required=True)
    a = ap.parse_args(argv)
    use_set(a.set)
    log = (lambda m: print(m, flush=True))
    if a.cmd == "plan":
        doc, sha = do_plan(a.data_dir)
        print(f"PLAN {len(doc['songs'])} songs; sha256 {sha}")
    elif a.cmd == "levels":
        _run(a, lambda plan, tags: do_levels(plan, tags, a.data_dir, log=log))
    elif a.cmd == "trim":
        _run(a, lambda plan, tags: do_trim(plan, tags, a.which, a.data_dir, log=log))
    elif a.cmd == "lock":
        _run(a, lambda plan, tags: do_lock(plan, tags, a.data_dir, log=log))
    else:
        print(json.dumps(status(a.data_dir), indent=1))


if __name__ == "__main__":
    sys.exit(main())
