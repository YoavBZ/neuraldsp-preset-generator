"""brd-clear's stop test, unit U2: the steps R1, R2 and R3 (ledger `board` `phase_board_clear_rank`, `_twog`,
`_record`; the names, songs, caps, reads and outcome table are `learn/board_clear.py`'s; the inputs are
`learn/clear_inputs.py`'s).

    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets port                  # zero renders: the ranking error proved
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets dry                   # zero renders: every song's inputs
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets rank                  # R1, one process
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets rank-read             # zero renders, once
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets control               # one stored search repeated, one process
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets twog --shard 0/2      # R2, at most two chains
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets twog-read             # zero renders, once
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets record --shard 0/2    # R3, at most two chains
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets read                  # zero renders, once: the outcome
    $MAIN -m learn.clear_settle --data-dir ~/ndsp-presets status                # progress and renders, never a score

Everything is written under `<data>/board-clear/` (never under its `inputs/`); every stored file is only read.

- **The order is code.** A step refuses until the one before is read and its stop did not fire; a read refuses until its
  step is complete. No render step prints a score; a read prints pooled numbers only, never a song's.
- **The guards** (every step but `port`, `dry` and `status`): the route branch's ledger holds the three phases equal to
  `board_clear.declaration`, HEAD is on that branch with nothing uncommitted under the code folders. Before a render
  step: free disk, the render processes machine-wide, no separation, the licence service's port count (read only). Before
  each song: the disk again, its input files against check.json.
- **The wiring of the true-guitar arms** (`arm_checks`, the audit's `tdi.py` `checks`): the product's carrier check with
  the loudness step only and the placement reading exempt, every other check kept. A refusal or a fallback is kept with
  its reason: in R2 the song is read both without it and with the settings model's stored score in its place (E14); in R3
  its arm is not read, and R2's outcome stands (E13).
- **R1** (`rank_song`): the start and six drawn presets (`draw`, the audit's) through each guitar, in one renderer a
  song after one warm-up. A preset's number is its J0 against the stem, its truth the J0 of its true-guitar render
  against the true guitar track (the true guitar already moved by its delay, so at lag 0). The start through today's
  guitar must give the stored search's start value.
- **R2, R3** (`search_song`): the product's own `do_search` in a copy of the stored search's folder with the arm's
  guitar, then the finals through the true DI (`board_realamp_run.render_card` and `judge_amp`, the stored opponents'
  own scorer).
- **Booking**: every render is counted by the renderer itself, one file an attempt (`Book`); a search reserves its need
  before it starts, under a lock; a cap refusal pauses and is reported, it is no fault. A crashed attempt keeps what it
  rendered, and the step resumes where it stopped.

Standard library at import.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

from learn import board_clear as C

SCHEMA = "board-clear-settle-1"
LEAD = 12000                                         # the 0.25-s lead-in (board_dyn.LEAD; a test holds them equal)
CODE_DIRS = ("learn", "analysis", "packs", "match", "format", "scripts")
MODEL_ENTRY = ("board-realamp", "entries", "brd-model")      # the settings model's stored scores and clips (brda-1's)
BUILT_SET = {"real": "brda-1", "made": "brdd-1"}     # board_tame_built's sets: an R3 song's stored song and truth
OPPONENT_ROW, UNTRIMMED_ROW = "trim-0.05", "shipped"         # board-tame's rows
HELD, SEEN = "B", "A"                                # the half no search saw, and the searched one

read_json = C.read_json


# --- files --------------------------------------------------------------------------------------------------------------

def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def path(data, *parts):
    """A file of the run; never one of U1's."""
    p = C.root(data).joinpath(*parts)
    if C.inputs_dir(data) in (p, *p.parents):
        raise SystemExit(f"{p}: U1's inputs are read only")
    return p


def save(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")
    tmp.replace(p)
    return obj


@contextlib.contextmanager
def held(p, wait=True, busy="another process holds it"):
    """A file lock, freed when the process ends."""
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            raise SystemExit(f"{p.name}: {busy}") from None
        yield


# --- the booking --------------------------------------------------------------------------------------------------------

def alive(pid):
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def booked(attempts, is_alive=alive):
    """(Pure.) The renders of a list of attempts: a finished or dead one counts what it rendered, a running one at least
    what it reserved."""
    return sum(a["renders"] if a["done"] or not is_alive(a["pid"]) else max(a["need"], a["renders"]) for a in attempts)


def cap_refusal(used, used_all, need, cap, cap_all=C.CAP_ALL):
    """(Pure.) Why the next song may not start, or None."""
    if used + need > cap or used_all + need > cap_all:
        return (f"CAP REFUSED: {used} of {cap} used in this phase and {used_all} of {cap_all} in all, {need} more needed: "
                "paused, report to the coordinator (not CLE-fault)")
    return None


class Book:
    """Every render of the run: one small file an attempt under book/<phase>/."""

    def __init__(self, data=None):
        self.data, self.n = data, 0

    def attempts(self, phase):
        d = path(self.data, "book", phase)
        return [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))] if d.exists() else []

    def used(self, phase=None):
        return sum(booked(self.attempts(p)) for p in ((phase,) if phase else C.PHASES))

    def open(self, phase, step, tag, need):
        """Reserve `need` renders, or refuse at a cap. -> an Attempt."""
        with held(path(self.data, "book", "lock")):
            why = cap_refusal(self.used(phase), self.used(), need, C.CAPS[phase])
            if why:
                raise SystemExit(why)
            self.n += 1
            name = f"{step}-{tag}-{time.strftime('%m%d%H%M%S')}-{os.getpid()}-{self.n}.json"
            return Attempt(path(self.data, "book", phase, name),
                           {"step": step, "tag": tag, "need": need, "renders": 0, "done": False, "pid": os.getpid()})


class Attempt:
    def __init__(self, p, rec):
        self.p, self.rec = p, save(p, rec)

    def tick(self):
        self.rec["renders"] += 1
        save(self.p, self.rec)

    def close(self):
        save(self.p, {**self.rec, "done": True})


class Counted:
    """A renderer factory that books each render before it is made."""

    def __init__(self, make, attempt):
        self.make, self.attempt = make, attempt

    def __call__(self):
        return _Renderer(self.make(), self.attempt)


class _Renderer:
    def __init__(self, rr, attempt):
        self._rr, self._attempt = rr, attempt

    def render(self, *a, **k):
        self._attempt.tick()
        return self._rr.render(*a, **k)

    def close(self):
        self._rr.close()

    def __getattr__(self, k):
        return getattr(self._rr, k)


# --- the machine --------------------------------------------------------------------------------------------------------

def licence_ports():
    """The licence service's port count, read only (`top`), or None when it can't be read."""
    best = None
    for pid in subprocess.run(["pgrep", "-f", "licenseDaemon"], capture_output=True, text=True).stdout.split():
        out = subprocess.run(["top", "-l", "1", "-pid", pid, "-stats", "pid,ports"], capture_output=True, text=True).stdout
        m = re.findall(rf"^{pid}\s+(\d+)", out, re.M)
        if m:
            best = max(best or 0, int(m[-1]))
    return best


def render_servers():
    """Plugin render servers running on the whole machine, by the program's own name."""
    out = subprocess.run(["ps", "-axo", "comm="], capture_output=True, text=True).stdout.splitlines()
    return sum("au_render_server" in os.path.basename(c.strip()) for c in out)


def launch_refusal(free_gb, need_gb, ports, servers):
    """(Pure.) Why a render step may not start, or None."""
    if free_gb < C.START_FREE_GB or free_gb - need_gb < C.STOP_FREE_GB:
        return (f"DISK GUARD: {free_gb:.1f} GB free, {need_gb:.2f} GB needed; a step starts at {C.START_FREE_GB:.0f} GB or "
                f"more and must leave {C.STOP_FREE_GB:.0f}")
    if ports is None:
        return "the licence service's port count could not be read: no render before it is"
    if ports > C.PORTS_MAX:
        return f"the licence service holds {ports} ports, over {C.PORTS_MAX}: refused; tell the user"
    if servers >= C.SERVERS_MAX:
        return f"{servers} render processes run on this machine already: refused (at most {C.SERVERS_MAX})"
    return None


class Machine:
    """What the machine must allow; a rehearsal passes its own."""

    def launch(self, need_gb, data=None):
        from learn import note_replay as NR
        from learn import pretrain_set as PS
        from learn import product_parity as PP
        from learn import product_stock as S

        NR.no_separation_beside()
        why = launch_refusal(PS.free_gb(), need_gb, licence_ports(), render_servers())
        if why:
            raise SystemExit(why)
        plan = read_json(C.data_root(data) / "board-tame" / "trim" / "plan.json")
        why = S.stock_refusal(plan["stock"], S.stock_now(data))
        if why:
            raise SystemExit(f"the opponent was trimmed on other stock guitars: {why}")
        PP.machine_check()                           # holds one of the machine's render slots for this process

    def song(self):
        from learn import pretrain_set as PS

        free = PS.free_gb()
        if free < C.STOP_FREE_GB:
            raise SystemExit(f"DISK GUARD: {free:.1f} GB free, below {C.STOP_FREE_GB:.0f}: stopped, nothing deleted")
        n = licence_ports()
        if n is None or n > C.PORTS_MAX:
            raise SystemExit(f"the licence service's port count is {n} (limit {C.PORTS_MAX}): stopped; tell the user")

    def renderer(self, want):
        from learn import board_realamp_run as RAR
        from learn import cc_build as CB

        return RAR.PathGate(CB.new_renderer, want)


def code_refusal(on_branch, dirty):
    """(Pure.)"""
    if not on_branch:
        return f"HEAD is not on origin/{C.BRANCH}: push it first"
    if str(dirty).strip():
        return f"uncommitted changes under the code folders: {str(dirty).strip().splitlines()[:3]}"
    return None


def branch_state():
    """(E2.) The `board` entry of the route branch's ledger, whether HEAD is on it, what is uncommitted, and HEAD."""
    from learn import board as B

    ref = f"origin/{C.BRANCH}"
    if B.git("fetch", "-q", "origin", C.BRANCH).returncode:
        raise SystemExit(f"{ref} could not be fetched")
    r = B.git("show", f"{ref}:{B.LEDGER_PATH}")
    entry = B.entry_of(r.stdout) if r.returncode == 0 else None
    on = B.git("merge-base", "--is-ancestor", "HEAD", ref).returncode == 0
    return entry, on, B.git("status", "--porcelain", "--", *CODE_DIRS).stdout, B.git("rev-parse", "HEAD").stdout.strip()


def guard(state=None):
    """-> (the ledger's `board` entry, HEAD); refuses on an undeclared or unpushed code."""
    entry, on, dirty, head = branch_state() if state is None else state
    why = C.declared_refusal(entry) or code_refusal(on, dirty)
    if why:
        raise SystemExit(why)
    return entry, head


# --- the audio ----------------------------------------------------------------------------------------------------------

def mono(y):
    import numpy as np

    y = np.asarray(y, np.float64)
    return y.mean(1) if y.ndim == 2 else y


def ten(x):
    """The 10 seconds after the lead-in."""
    return x[LEAD:LEAD + C.SAMPLES]


def array_sha(x):
    import numpy as np

    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()


def exempted(rec):
    """(Pure.) A check record with its placement reading taken as in place; every other field kept."""
    from learn import carrier_placement as CP

    return {**{k: v for k, v in rec.items() if k not in CP.FIELDS}, "placement_ms": 0.0}


def arm_checks(x, gin):
    """The true-guitar arms' carrier check (the audit's `tdi.py` `checks`): the product's loudness-only check with the
    placement reading exempt. -> (carrier float32 or None, the record; `why` the refusal)."""
    import numpy as np

    from learn import board as B
    from learn import board_dyn as D

    car, rec = D.carrier_check(x, gin, "lufs")
    rec = {**rec, "placement_exempt": False}
    if car is None and B.carrier_refusal(exempted(rec)) is None:
        car = np.asarray(D.level_step("lufs")(np.asarray(x, np.float64)), np.float32)
        rec.update(refused_place=rec["why"], why=None, placement_exempt=True)
    return car, rec


def judge(ref, y, dry, lag=0):
    """J0 on both halves. dry: the played guitar's 10 s."""
    import numpy as np

    from learn import knob_ceiling as K

    if not np.isfinite(y).all():
        return {"A": math.inf, "B": math.inf}
    return K.judge(np.asarray(ref, np.float64), np.asarray(y, np.float64), np.asarray(dry, np.float64), int(lag))


def draw(tag, k, settings, specs):
    """Preset h<k> of a song: random moves around `settings` on the search's own controls (`board_clear.DRAW`; the
    audit's draw, move for move). -> settings."""
    import numpy as np

    r = np.random.default_rng([int(tag[:8], 16), k])
    sd = C.DRAW["sd_of_range"] * (0.5 if k % 2 == 0 else 1)
    out, seen = dict(settings), set()
    for d in specs:
        n = d["module"] + "/" + d["key"]
        u, z, v = r.random(), r.normal(), r.random()
        if n in seen or n not in out or "gate" in n:
            continue
        seen.add(n)
        old = out[n]
        if d["kind"] in ("cont", "log") and u < C.DRAW["move_chance"]:
            f, g = (math.log, math.exp) if d["kind"] == "log" else (float, float)
            lo, hi = f(d["lo"]), f(d["hi"])
            out[n] = "%.6g" % g(min(hi, max(lo, f(float(old)) + z * sd * (hi - lo))))
        elif d["kind"] == "switch" and u < C.DRAW["flip_chance"]:
            out[n] = "false" if str(old).lower() == "true" else "true"
        elif d["kind"] == "cat" and u < C.DRAW["flip_chance"]:
            q = [x for x in d["values"] if x != old]
            out[n] = q[int(v * len(q))]
    cabs = [str(out.get(f"cabParameters/{s}CabActive")).lower() for s in ("left", "right")]
    if "true" not in cabs:
        out["cabParameters/leftCabActive"] = "true"
    return out


# --- the run ------------------------------------------------------------------------------------------------------------

class Settle:
    """The steps on one data root. `machine`, `state`, `lists`, `parts`: a rehearsal's own (the machine and renderer, the
    branch state, the microphone lists, a song's true DI and guitar track)."""

    def __init__(self, data=None, machine=None, state=None, lists=None, parts=None, log=print):
        self.data, self.machine, self.state, self.log = data, machine or Machine(), state, log
        self._lists, self._parts, self.book, self._check = lists, parts, Book(data), None

    # --- the stored material (read only) -------------------------------------------------------------------------------

    def check(self):
        """U1's check.json, refused unless every known answer holds."""
        if self._check is None:
            c = read_json(C.check_path(self.data))
            if not c or c.get("ok") is not True or not c.get("files"):
                raise SystemExit(f"{C.check_path(self.data)}: U1's inputs are not checked and ok")
            self._check = c
        return self._check

    def verify(self, d, need):
        """Every file `need` under the input folder `d` is there and is the one check.json names."""
        files, root = self.check()["files"], C.inputs_dir(self.data)
        for n in need:
            p = pathlib.Path(d) / n
            want = files.get(str(p.relative_to(root)))
            if want is None:
                raise SystemExit(f"{p.relative_to(root)} is not in check.json")
            if not p.exists() or file_sha(p) != want:
                raise SystemExit(f"{p.relative_to(root)} is not the file check.json names")

    def verify_song(self, tag, folders, record=False):
        base = (C.record_dir if record else C.song_dir)(tag, self.data)
        self.verify(base, ["true.npy", "guitars.json"] + (["sum.npy"] if (base / "sum.npy").exists() else []))
        for f in folders:
            self.verify(f, C.FOLDER_FILES + ("folder.json",))
            if read_json(C.folder_json(f)).get("matched") is not True:
                raise SystemExit(f"{f}: its files did not match the stored ones")

    def usable(self, tags, record=False):
        """The songs whose second guitar passed the timing check; the others are left out and said."""
        return [t for t in tags if (read_json(C.guitars_path(t, self.data, record)) or {}).get("usable") is True]

    def parts(self, tag):
        """-> (the true DI as stored, the true guitar track, the lag between them)."""
        if self._parts is not None:
            return self._parts(tag)
        from learn import board as B
        from learn import board_realamp_run as RAR
        from learn import board_tame_built as TB

        if tag in C.SONGS:
            p = RAR.card_parts(tag, RAR.root(self.data))
            return p["di"], p["amp"], int(p["place"]["lag"])
        p = B.song_parts(tag, TB.stored_root(BUILT_SET["made"], self.data))
        return p["di"], p["truth"], 0

    def lists(self):
        if self._lists is None:
            from learn import product_rebuild as PR

            self._lists = PR.default_lists()
        return self._lists

    def guitar10(self, tag, which, record=False):
        """true.npy or sum.npy as U1 wrote it (float32, 10 s, already moved), its place checked for the true one."""
        import numpy as np

        x = np.load((C.true_path if which == "true" else C.sum_path)(tag, self.data, record))
        if x.shape != (C.SAMPLES,) or x.dtype != np.float32:
            raise SystemExit(f"{tag}: {which}.npy is {x.dtype} {x.shape}")
        if which == "true":
            di, _, lag = self.parts(tag)
            if not np.array_equal(x, ten(np.roll(np.asarray(di, np.float64), lag)).astype(np.float32)):
                raise SystemExit(f"{tag}: true.npy is not the true DI moved by its delay")
        return x

    def carrier_of(self, x10, stem):
        from learn import board_rebuild_run as R

        return arm_checks(R.silence_plus(x10), R.silence_plus(stem))

    def begin(self, step, folders=0, clips=0):
        """The guards of a render step. -> (the renderer factory, HEAD)."""
        from learn import product_parity as PP

        entry, head = guard(self.state)
        self.machine.launch((folders * C.FOLDER_MB + clips * C.CLIP_MB) / 1000, self.data)
        return self.machine.renderer(PP.wanted_path(entry)), head

    def stage(self, name):
        """A read's stored body, or refuse."""
        r = read_json(path(self.data, name, "read.json"))
        if r is None:
            raise SystemExit(f"{name} is not read yet (`{name}-read` first)")
        return r

    # --- port: the ranking error, the draw and the start value proved on the audit's stored files -----------------------

    def port(self):
        """Zero renders: the audit's 5 songs. My ranking errors against its stored table, my draw against its stored
        presets, the start's score against each stored start.json. -> port.json's body."""
        import numpy as np

        from learn import board_ceil as BCE
        from learn import board_rebuild as RB
        from learn import board_search_run as BSR
        from learn import product_rebuild as PR

        made, ver = self.made(), C.data_root(self.data) / "runs" / "flow-audit" / "verify-wk4b"
        want = read_json(ver / "f_read.json")["held"]
        table, worst, draws, starts = {}, 0.0, True, 0.0
        for t in C.RECORD_ONEG_T:
            di, g, lag = self.parts(t)
            folder = {a: made / "songs" / t / a / "work" for a in ("ALL", "ALL-G")}
            stem = {a: PR.stem_of(d) for a, d in folder.items()}
            car = {a: ten(np.load(d / "carrier.npy").astype(np.float64)) for a, d in folder.items()}

            def clip(n, where=ver / "clips"):
                return ten_or(np.load(where / f"{n}.npy").astype(np.float64))
            names = [n for n in C.PRESETS]
            ys = {"true": {n: clip(f"{t}-{n}-true") if n != "start" else clip(f"{t}-ALL-model", made / "kept")
                           for n in names},
                  "reb": {n: clip(f"{t}-{n}-reb") if n != "start" else clip(f"{t}-ALL-model-rebuilt", made / "kept")
                          for n in names},
                  "rebG": {n: clip(f"{t}-{n}-rebG") for n in names}}
            truth = [judge(g, ys["true"][n], ten(di), lag)[HELD] for n in names]
            row = table[t] = {}
            for a, guitar, dry, l in (("ALL", "reb", car["ALL"], 0), ("ALL-G", "rebG", car["ALL-G"], 0),
                                      ("ALL", "true", ten(di), lag), ("ALL-G", "true", ten(di), lag)):
                js = [judge(stem[a], ys[guitar][n], dry, l) for n in names]
                for h in (SEEN, HELD):
                    got, old = C.rank_error([j[h] for j in js], truth), want[t]["cells"][f"{a}|{guitar}|{h}"]
                    row[f"{a}|{guitar}|{h}"] = [got["err"], old["err"]]
                    worst = max(worst, abs(got["err"] - old["err"]), abs(got["lost"] - old["lost"]),
                                abs(got["right"] - old["right"]), abs(got["of"] - old["of"]))
            pre, sr = read_json(folder["ALL"] / "preset.json"), read_json(folder["ALL"] / "search.json")
            old = read_json(ver / f"presets-{t}.json")
            draws &= all(draw(t, k, pre["settings"], sr["searched_dims"]) == old[f"h{k}"] for k in range(1, 7))
            x32 = np.load(folder["ALL"] / "carrier.npy").astype(np.float32)
            v = BSR.j0_judge(x32, BCE.blank_truth(stem["ALL"]), RB.LAG, SEEN)(
                np.concatenate([np.zeros(LEAD), ys["reb"]["start"]]))[0]
            starts = max(starts, abs(math.log(v / read_json(folder["ALL"] / "start.json")["value"])))
        cells = list(next(iter(table.values())))
        body = {"schema": SCHEMA, "songs": list(table), "table": table, "worst": worst, "draws_equal": bool(draws),
                "start_worst_ln": starts, "tolerance": C.PORT_TOL,
                "means": {c: [math.fsum(r[c][i] for r in table.values()) / len(table) for i in (0, 1)] for c in cells},
                "ok": bool(worst <= C.PORT_TOL and draws and starts <= C.CONTROL_TOL), "renders": 0}
        save(path(self.data, "port.json"), body)
        self.log(f"PORT: {'ok' if body['ok'] else 'FAILED'}: ranking errors within {worst:.1e} of the audit's table on "
                 f"{len(table)} songs, the drawn presets {'equal' if draws else 'NOT equal'}, the start values within "
                 f"{starts:.1e} in ln")
        for c, (a, b) in body["means"].items():
            self.log(f"  {c:12s} mean error {a:.6f}, stored {b:.6f}")
        return body

    def made(self):
        return C.data_root(self.data) / "runs" / "flow-audit" / "whole-known"

    # --- R1 -------------------------------------------------------------------------------------------------------------

    def rank_inputs(self, tag):
        """One song's guitars, presets and references, every hash checked; a refused guitar is None with its record."""
        import numpy as np

        from learn import board as B
        from learn import board_ceil as BCE
        from learn import board_rebuild as RB
        from learn import board_search_run as BSR
        from learn import product_rebuild as PR
        from learn import scratch_search as SS

        f = C.folder(tag, self.data)
        self.verify_song(tag, [f])
        pre, sr, start = (read_json(f / n) for n in ("preset.json", "search.json", "start.json"))
        stem = PR.stem_of(f)
        today = np.load(f / "carrier.npy").astype(np.float32)
        if not (SS.npy_sha(today) == sr["carrier_sha256"] == start["input_sha256"]):
            raise SystemExit(f"{tag}: today's guitar is not the one the stored search used")
        if dict(pre["settings"]) != dict(sr["start_settings"]) or int(pre["select"]) != int(sr["select"]):
            raise SystemExit(f"{tag}: the start preset is not the stored search's")
        cars, recs = {"today": today}, {"today": {"stored": True}}
        for w in ("true", "sum") if tag in C.SECOND_DRY else ("true",):
            cars[w], recs[w] = self.carrier_of(self.guitar10(tag, w), stem)
        if tag in C.ONE_GUITAR and not np.array_equal(self.guitar10(tag, "sum"), self.guitar10(tag, "true")):
            raise SystemExit(f"{tag}: one guitar in the session, but the dry sum is not the true guitar")
        presets = {"start": dict(pre["settings"])}
        for k in range(1, len(C.PRESETS)):
            presets[f"h{k}"] = draw(tag, k, pre["settings"], sr["searched_dims"])
        if any(B.time_effects_on(s) for s in presets.values()):
            raise SystemExit(f"{tag}: a preset has a time effect on")
        _, guitar, _ = self.parts(tag)
        return {"select": int(pre["select"]), "presets": presets, "carriers": cars, "stem": stem, "guitar": guitar,
                "records": recs, "start_value": start["value"], "start_sha256": start["render_sha256"],
                "start_judge": BSR.j0_judge(today, BCE.blank_truth(stem), RB.LAG, SEEN),
                "shas": {w: SS.npy_sha(c) for w, c in cars.items() if c is not None}, "stem_sha256": SS.npy_sha(stem)}

    def rank_song(self, tag, make, head):
        import numpy as np

        from learn import audibility_measure as AM
        from learn import local_objective as LO

        out, rows_p = path(self.data, "rank", f"{tag}.json"), path(self.data, "rank", f"{tag}.rows.jsonl")
        if out.exists():
            return
        x = self.rank_inputs(tag)
        void = {w: r["why"] for w, r in x["records"].items() if x["carriers"][w] is None}
        rows = [json.loads(s) for s in rows_p.read_text().splitlines()] if rows_p.exists() else []
        if any(r["carrier"] != x["shas"][r["guitar"]] for r in rows):
            raise SystemExit(f"{tag}: the rows so far were rendered through other guitars")
        todo = [j for j in C.rank_jobs(tag) if j[1] not in void and j not in {(r["preset"], r["guitar"]) for r in rows}]
        if todo:
            at = self.book.open(C.PHASE_RANK, "rank", tag, C.WARM_UPS + len(todo))
            rr = Counted(make, at)()
            try:
                rr.render(x["carriers"]["today"], x["select"], LO.tdict(x["presets"]["start"]))      # the warm-up
                for p, w in todo:
                    c = x["carriers"][w]
                    y = mono(rr.render(c, x["select"], LO.tdict(x["presets"][p])))
                    kept = ten(y)
                    ok = bool(np.isfinite(kept).all() and np.any(kept))
                    r = {"preset": p, "guitar": w, "carrier": x["shas"][w], "sha256": AM.audio_sha(kept), "sounds": ok,
                         "stem": judge(x["stem"], kept, ten(c)) if ok else None}
                    if w == "true":
                        r["truth"] = judge(x["guitar"], kept, ten(c)) if ok else None
                    if (p, w) == ("start", "today"):
                        r["start_value"] = x["start_judge"](y)[0]
                    rows.append(r)
                    rows_p.parent.mkdir(parents=True, exist_ok=True)
                    with open(rows_p, "a") as f:
                        f.write(json.dumps(r) + "\n")
            finally:
                rr.close()
                at.close()
        s = next((r for r in rows if (r["preset"], r["guitar"]) == ("start", "today")), None)
        ln = math.log(s["start_value"] / x["start_value"]) if s and C.finite(s["start_value"]) else None
        save(out, {"schema": SCHEMA, "tag": tag, "rows": rows, "void": void, "commit": head,
                   "checks": x["records"], "carriers": x["shas"], "stem_sha256": x["stem_sha256"],
                   "start_control": {"ln": ln, "bit_exact": bool(s and s["sha256"] == x["start_sha256"])}})
        self.log(f"RANK {tag}: {len(rows)} presets through a guitar" + (f"; VOID {void}" if void else ""))

    def rank(self):
        if not (read_json(path(self.data, "port.json")) or {}).get("ok"):
            raise SystemExit("the ranking error is not proved yet (`port` first)")
        self.check()
        songs = self.usable(C.SONGS)
        with held(path(self.data, "locks", "rank"), wait=False, busy="R1 runs as one process"):
            make, head = self.begin("rank")
            for t in songs:
                self.machine.song()
                self.rank_song(t, make, head)
        self.log(f"RANK DONE: {len(songs)} songs, {self.book.used(C.PHASE_RANK)} renders of {C.CAPS[C.PHASE_RANK]}")

    def rank_errors(self, rec):
        """(Pure.) A song's ranking errors, on each half: over the presets scored through every guitar."""
        tag, by = rec["tag"], {(r["preset"], r["guitar"]): r for r in rec["rows"]}

        def scored(r):
            return r["sounds"] and all(C.finite(v) for k in ("stem", "truth") for v in r.get(k, {}).values())
        ps = [p for p in C.PRESETS if all(scored(by[(p, w)]) for w in C.GUITARS if (p, w) in by)]
        truth = [by[(p, "true")]["truth"][HELD] for p in ps]
        out = {}
        for w in C.GUITARS:
            src = w if (C.PRESETS[0], w) in by else "true"                          # one guitar: the sum is the true one
            if src != w and tag in C.SECOND_DRY:
                raise SystemExit(f"{tag}: no renders through the dry sum")
            out[w] = {h: C.rank_error([by[(p, src)]["stem"][h] for p in ps], truth) for h in (SEEN, HELD)}
        return out

    def input_faults(self, tags, record=False):
        return C.input_faults({t: read_json(C.guitars_path(t, self.data, record)) for t in tags}, tags)

    def rank_read(self):
        """R1's read, once. -> rank/read.json's body."""
        out = path(self.data, "rank", "read.json")
        if out.exists():
            return self.show(read_json(out))
        _, head = guard(self.state)
        songs = self.usable(C.SONGS)
        recs = {t: read_json(path(self.data, "rank", f"{t}.json")) for t in songs}
        miss = [t for t, r in recs.items() if r is None]
        if miss or not songs:
            raise SystemExit(f"REFUSED: R1 is not complete: {len(miss)} of {len(songs)} songs missing")
        faults = self.input_faults(songs)
        for t, r in recs.items():
            faults += [f"{t}: the {w} guitar was refused: {why}" for w, why in r["void"].items()]
            ln = r["start_control"]["ln"]
            if ln is None or abs(ln) > C.CONTROL_TOL:
                faults.append(f"{t}: the start through today's guitar does not give the stored start value")
        body = {"schema": SCHEMA, "step": "rank", "commit": head, "limits": list(C.LIMITS), "left_out": [t for t in C.SONGS if t not in songs],
                "faults": faults, "renders": self.book.used(C.PHASE_RANK),
                "start_control": {"worst_ln": max((abs(r["start_control"]["ln"]) for r in recs.values()
                                                   if r["start_control"]["ln"] is not None), default=None),
                                  "bit_exact": sum(r["start_control"]["bit_exact"] for r in recs.values()),
                                  "songs": len(recs)}}
        if not faults:
            errs = {t: self.rank_errors(r) for t, r in recs.items()}
            body["presets_left_out"] = sum(len(C.PRESETS) - e["today"][SEEN]["presets"] for e in errs.values())
            body["r1"] = C.r1_read({t: {w: e[w][SEEN]["err"] for w in C.GUITARS} for t, e in errs.items()})
            body["beside"] = {"number on the unseen half": C.r1_read(
                {t: {w: e[w][HELD]["err"] for w in C.GUITARS} for t, e in errs.items()})}
            body["songs"] = errs
        body["code"] = C.outcome(faults, body.get("r1"))
        return self.show(save(out, body))

    # --- the searches (the control, R2, R3) -----------------------------------------------------------------------------

    def prepare(self, work, folder, guitar=None):
        """An arm's search folder: the stored search's stem and start, with today's guitar (guitar None) or the given
        10 s, as the audit's `tdi.py` `prep` made it. Built aside, then moved into place."""
        import numpy as np

        from learn import product_rebuild as PR

        work, folder = pathlib.Path(work), pathlib.Path(folder)
        if work.exists():
            return
        tmp = work.with_name(work.name + f".{os.getpid()}.tmp")
        tmp.mkdir(parents=True)
        for n in C.FOLDER_INPUTS + (C.FOLDER_GUITAR if guitar is None else ()):
            shutil.copy2(folder / n, tmp / n)
        if guitar is not None:
            np.save(tmp / "rebuilt.npy", np.asarray(guitar, np.float32))
            save(tmp / "rebuild.json", {**read_json(folder / "rebuild.json"), "di_sha256": file_sha(tmp / "rebuilt.npy"),
                                        "board_clear": "a true guitar in place of the rebuilt one"})
            cls = read_json(tmp / "preset.json")["cls"]
            PR.do_carrier(tmp, carrier_checks=arm_checks, levelling=PR.LEVELLING[cls])
        tmp.rename(work)

    def search_record(self, work):
        """The search's own record in a finished folder (the technical rerun's when there was one)."""
        re_ = read_json(pathlib.Path(work) / "search-rerun.json")
        return re_ or read_json(pathlib.Path(work) / "search.json")

    def product_search(self, work, make):
        from learn import product_rebuild as PR

        return PR.do_search(work, data=self.data, make=make, lists=self.lists(), log=lambda m: None,
                            carrier_checks=arm_checks)

    def same_search(self, rec, stored):
        """What of the arm's search differs from the stored one's start and settings of the search (nothing should). Step 2's
        controls follow from step 1's best preset (which cabs are on), so only step 1's are compared."""
        keys = ("start_settings", "select", "amp", "budget", "tolerance", "step1_search", "lag")
        out = [k for k in keys if rec.get(k) != stored.get(k)]
        a, b = rec["step1"]["searched_keys"], stored["step1"]["searched_keys"]
        n = len(b)
        if a != b or (rec["fallback"] != "start" and rec["searched_dims"][:n] != stored["searched_dims"][:n]):
            out.append("step 1's controls")
        return out

    def docs(self, work):
        """The scored presets of a finished search: the trimmed final, the answer as shipped without the trim, and the
        best within the first 100 trials in the same form."""
        from learn import board as B
        from learn import product_rebuild as PR

        r, rec, pre = read_json(work / "route.json"), self.search_record(work), read_json(work / "preset.json")
        sel = int(rec["answer"]["select"])
        cp = rec["step1"]["checkpoints"][C.CHECKPOINT]["settings"]
        return {"trim": B.preset_doc(int(r["select"]), r["settings"]),
                "untrimmed": B.preset_doc(sel, PR.shipped(rec["answer"]["settings"], pre)[0]),
                "cp100": B.preset_doc(sel, PR.shipped(cp, pre)[0])}

    def off_home(self, name):
        """A guitar no search used (its DI) for the plugin-made songs' beside rows."""
        import numpy as np

        root, tag = C.OFF_HOME[name]
        return np.load(C.data_root(self.data) / root / "truth" / tag / "di.npy")

    def raw_di(self, tag):
        import numpy as np

        return np.load(C.data_root(self.data) / "board-own" / "rawdi-check" / "out" / "raw-di" / f"{tag}.npy")

    def score_rows(self, tag):
        """{row: (which preset, the DI, the reference, the scored guitar's 10 s, the lag)} of a song's finals."""
        import numpy as np

        di, g, lag = self.parts(tag)
        out = {r: (r, di, g, ten(di), lag) for r in ("trim", "untrimmed", "cp100")}
        if tag in C.SONGS:
            out["raw"] = ("trim", self.raw_di(tag), g, ten(di), lag)
        else:
            for o in C.OFF_HOME:
                x = self.off_home(o)
                ref = np.load(self.made() / "kept" / f"{tag}-true-{o}.npy").astype(np.float64)
                out[o] = ("trim", x, ref, ten(x), 0)
        return out

    def search_song(self, phase, step, tag, arm, folder, guitar, opponent, out, work, make, head):
        """One arm's song: the folder, the search, the finals' scores. Every part resumes; `out` says "complete" last."""
        import numpy as np

        from learn import audibility_measure as AM
        from learn import board_realamp_run as RAR
        from learn import product_rebuild as PR

        rec = read_json(out) or {"schema": SCHEMA, "tag": tag, "arm": arm, "rows": {}, "complete": False}
        if rec["complete"]:
            return rec
        x = self.guitar10(tag, guitar, record=phase == C.PHASE_RECORD)
        self.prepare(work, folder, x)
        cj, rb = read_json(work / "carrier.json"), read_json(work / "rebuild.json")
        want, chk = self.carrier_of(x, PR.stem_of(work))
        rec.update(commit=head, guitar=guitar, wiring=chk, inputs={
            "guitar_file_sha256": file_sha((C.true_path if guitar == "true" else C.sum_path)(
                tag, self.data, phase == C.PHASE_RECORD)), "stem_sha256": rb["stem_sha256"],
            "carrier_sha256": cj["carrier_sha256"], "window_sha256": file_sha(work / "window.npz"),
            "start_file_sha256": file_sha(work / "preset.json"), "folder_window_sha256": file_sha(folder / "window.npz")})
        if want is not None and not np.array_equal(want, np.load(work / "carrier.npy")):
            raise SystemExit(f"{tag}: the folder's carrier is not this arm's")
        at = self.book.open(phase, step, tag, C.NEED["search"])
        mk = Counted(make, at)
        try:
            r = self.product_search(work, mk)
            rec.update(route=r["route"], reason=r["reason"])
            if r["route"] != "rebuild":
                rec.update(void=PR.reason_text(r["reason"]), complete=True)
                return save(out, rec)
            rec["search_differs"] = self.same_search(self.search_record(work), opponent)
            save(out, rec)
            docs = self.docs(work)
            for row, (which, di, ref, dry, lag) in self.score_rows(tag).items():
                if row in rec["rows"]:
                    continue
                y, _ = RAR.render_card(di, docs[which], mk)
                if not np.isfinite(y).all() or not np.any(y):
                    raise SystemExit(f"{tag} {arm} {row}: silent or non-finite")
                clip = path(self.data, "kept", f"{step}-{arm}-{tag}-{row}.npy")
                clip.parent.mkdir(parents=True, exist_ok=True)
                np.save(clip, y.astype(np.float32))
                rec["rows"][row] = {"j0": judge(ref, y, dry, lag), "preset_sha256": PR.preset_sha(docs[which]),
                                    "render_sha256": AM.audio_sha(y), "di_sha256": array_sha(di)}
                save(out, rec)
            rec["complete"] = True
            return save(out, rec)
        finally:
            at.close()
            self.log(f"{step.upper()} {arm} {tag}: {at.rec['renders']} renders, "
                     f"{'VOID ' + str(rec.get('void')) if rec.get('void') else rec.get('route') or 'not searched'}, "
                     f"{'complete' if rec['complete'] else 'NOT complete'}")

    def control(self):
        """R2's control: the declared song's stored search repeated from its folder, today's guitar and all."""
        out, tag = path(self.data, "control.json"), C.CONTROL_SONG
        old = read_json(out)
        if old is not None:
            self.log(f"CONTROL: done already: {'ok' if old['ok'] else 'FAILED'}")
            return old
        if self.stage("rank")["code"] is not None:
            raise SystemExit(f"R1 read {self.stage('rank')['code']}: R2 does not run")
        with held(path(self.data, "locks", "control"), wait=False, busy="the control runs as one process"):
            f = C.folder(tag, self.data)
            self.verify_song(tag, [f])
            make, head = self.begin("control", folders=1)
            work = path(self.data, "control", tag)
            self.prepare(work, f)
            at = self.book.open(C.PHASE_TWOG, "control", tag, C.NEED["control"])
            try:
                r = self.product_search(work, Counted(make, at))
            finally:
                at.close()
            rec, stored = self.search_record(work), read_json(f / "search.json")
            trim = read_json(self.trim_dir(tag) / "trim.json")["rungs"][OPPONENT_ROW]
            ln = {"search": ratio(final_of(rec), final_of(stored)),
                  "trim": ratio(last_final(r.get("tame")), last_final(trim))}
            ok = r["route"] == "rebuild" and all(v is not None and abs(v) <= C.CONTROL_TOL for v in ln.values())
            body = save(out, {"schema": SCHEMA, "tag": tag, "ok": ok, "ln": ln, "route": r["route"], "reason": r["reason"],
                              "search_differs": self.same_search(rec, stored), "commit": head,
                              "renders": at.rec["renders"]})
        self.log(f"CONTROL {tag}: {'ok' if ok else 'FAILED: stop, to the coordinator'}; ln search {ln['search']}, trim "
                 f"{ln['trim']}; {at.rec['renders']} renders")
        return body

    def trim_dir(self, tag):
        return C.data_root(self.data) / "board-tame" / "trim" / BUILT_SET["real"] / tag

    @contextlib.contextmanager
    def chain(self, shard):
        """One of the machine's two search chains; the shard's songs, never two processes on one song."""
        k, n = shard
        if not (0 <= k < n <= C.SEARCH_CHAINS):
            raise SystemExit(f"--shard {k}/{n}: at most {C.SEARCH_CHAINS} chains")
        with held(path(self.data, "locks", f"chain-{k}"), wait=False, busy="this chain runs already"):
            if n < C.SEARCH_CHAINS:
                with held(path(self.data, "locks", "chain-1"), wait=False, busy="a second chain runs: use --shard 0/2"):
                    yield
            else:
                yield

    def twog(self, shard=(0, 1)):
        c = read_json(path(self.data, "control.json"))
        if self.stage("rank")["code"] is not None:
            raise SystemExit(f"R1 read {self.stage('rank')['code']}: R2 does not run")
        if not c or not c["ok"]:
            raise SystemExit("R2's control is not run" if not c else "R2's control failed: stop, to the coordinator")
        songs = self.usable(C.SONGS)[shard[0]::shard[1]]
        with self.chain(shard):
            make, head = self.begin("twog", folders=len(songs), clips=4 * len(songs))
            for t in songs:
                self.machine.song()
                f = C.folder(t, self.data)
                self.verify_song(t, [f])
                rec = self.search_song(C.PHASE_TWOG, "twog", t, C.TWOG, f, "sum", read_json(f / "search.json"),
                                       path(self.data, "twog", f"{t}.json"), path(self.data, "twog", t), make, head)
                ranked = read_json(path(self.data, "rank", f"{t}.json"))["carriers"]
                if not rec.get("void") and rec["inputs"]["carrier_sha256"] != ranked.get("sum", ranked["true"]):
                    raise SystemExit(f"{t}: R2's dry sum is not the one R1 ranked with")
        self.log(f"TWOG DONE {shard[0]}/{shard[1]}: {len(songs)} songs; {self.book.used(C.PHASE_TWOG)} renders of "
                 f"{C.CAPS[C.PHASE_TWOG]} booked in this phase")

    def dry(self):
        """Zero renders: every song's inputs loaded and checked, every arm's guitar through its carrier check, the presets
        drawn, the stored opponents found, the settings model's stored score proved on its clip. -> the renders each step is expected to make."""
        ok, left = self.usable(C.SONGS), []
        for t in C.SONGS:
            if t not in ok:
                left.append(t)
                continue
            x = self.rank_inputs(t)
            bad = {w: r["why"] for w, r in x["records"].items() if x["carriers"][w] is None}
            ex = [w for w, r in x["records"].items() if r.get("placement_exempt")]
            self.opponent(t)
            self.model_score(t, prove=True)
            self.log(f"DRY {t}: {len(x['carriers'])} guitars, {len(x['presets'])} presets"
                     + (f"; REFUSED {bad}" if bad else "") + (f"; placement exempt for {', '.join(ex)}" if ex else ""))
        for arm, tags in ((C.ONEG_T, C.RECORD_ONEG_T), (C.TWOG, self.usable(C.RECORD_TWOG, record=True))):
            for t in tags:
                from learn import product_rebuild as PR

                f = C.record_folder(arm, t, self.data)
                self.verify_song(t, [f], record=True)
                car, r = self.carrier_of(self.guitar10(t, "true" if arm == C.ONEG_T else "sum", record=True), PR.stem_of(f))
                self.record_opponent(t)
                self.log(f"DRY R3 {arm} {t}: " + (f"REFUSED {r['why']}" if car is None else "its guitar passes")
                         + ("; placement exempt" if r["placement_exempt"] else ""))
        n = sum(C.rank_need(t) for t in ok)
        self.log(f"DRY DONE: {len(ok)} songs, left out {left or 'none'}; the settings model's stored score holds on all of them; "
                 f"expected renders: rank {n}")
        return {"songs": ok, "left_out": left, "rank_renders": n}

    # --- the stored opponents -------------------------------------------------------------------------------------------

    def opponent(self, tag):
        """R2's: the stored product search's own scores (board-tame's rows; the raw row, the raw-guitar check's)."""
        s = read_json(self.trim_dir(tag) / "score.json")
        raw = read_json(C.data_root(self.data) / "board-own" / "rawdi-check" / "out" / "jobs" / f"raw-{tag}-shipped.json")
        if not s["control"]["ok"] or raw["preset_sha256"] != s["rows"][OPPONENT_ROW]["preset_sha256"]:
            raise SystemExit(f"{tag}: the stored opponent's scores are not of one preset")
        return {"trim": s["rows"][OPPONENT_ROW]["j0"], "untrimmed": s["rows"][UNTRIMMED_ROW]["j0"], "raw": raw["j0"]}

    def model_score(self, tag, prove=False):
        """(E14) The stored score of the settings model's preset, what the product ships when it refuses a search: by the
        opponent's scorer, through the same true guitar. Refused unless it is of the preset in this song's folder and of the
        opponent's render path. prove: its stored clip must give it again (zero renders)."""
        import numpy as np

        from learn import board as B
        from learn import product_rebuild as PR

        root = C.data_root(self.data).joinpath(*MODEL_ENTRY)
        sc, theirs = read_json(root / "score.json"), read_json(root.with_name("brd-rebuild") / "score.json")
        r = ((sc or {}).get("songs") or {}).get(tag)
        if r is None or not all(C.finite((r.get("j0_by_half") or {}).get(h)) for h in (SEEN, HELD)):
            raise SystemExit(f"{tag}: the settings model's score is not stored on both halves")
        pre = PR.model_preset(C.folder(tag, self.data))
        if PR.preset_sha(B.preset_doc(int(pre["select"]), pre["settings"])) != r["preset_sha256"]:
            raise SystemExit(f"{tag}: the settings model's stored score is of another preset")
        if sc.get("render_path") != (theirs or {}).get("render_path"):
            raise SystemExit("the settings model's scores and the opponent's are of two render paths")
        if prove:
            di, g, lag = self.parts(tag)
            y = np.roll(ten_or(np.load(root / "clips" / f"{tag}-alone.npy").astype(np.float64)), -lag)     # kept moved by lag
            j = judge(g, y, ten(di), lag)
            if any(abs(math.log(j[h] / r["j0_by_half"][h])) > C.CONTROL_TOL for h in (SEEN, HELD)):
                raise SystemExit(f"{tag}: the settings model's stored clip does not give its stored score")
        return r["j0_by_half"]

    def record_opponent(self, tag):
        """R3's: the record search's stored scores, and `ONEG`'s where it ran. The untrimmed row is the audit's kept clip
        of it, scored here."""
        import numpy as np

        a, made = C.RECORD_SEARCH[tag], self.made()
        s, di = read_json(made / "scores.json"), array_sha(self.parts(tag)[0])
        main = s[f"{tag}|{a}|tame"]
        if main["di_sha256"] != di:
            raise SystemExit(f"{tag}: the record search was scored through another DI")
        d, g, lag = self.parts(tag)
        clip = np.load(C.data_root(self.data) / "runs" / "flow-audit" / "verify-wk4b" / "clips" /
                       f"{tag}-search-untrimmed-true.npy")
        out = {"record": {"trim": main["j0"], "untrimmed": judge(g, ten_or(clip.astype(np.float64)), ten(d), lag)}}
        if f"{tag}|{a}|tame|raw" in s:
            out["record"]["raw"] = s[f"{tag}|{a}|tame|raw"]["j0"]
        for o in C.OFF_HOME if tag not in C.SONGS else ():
            out["record"][o] = read_json(made / "tdi" / f"{tag}.json")["rows"][o]["search"]
        if tag in C.RECORD_ONEG_T:
            r = read_json(made / "oneg" / f"{tag}.json")["rows"]
            out["oneg"] = {"trim": r["card"]["j0"], **({"raw": r["raw"]["j0"]} if "raw" in r else {}),
                           **{o: r[o]["oneg"] for o in C.OFF_HOME if o in r}}
        return out

    # --- the reads ------------------------------------------------------------------------------------------------------

    def arm_faults(self, name, recs):
        """Why a finished arm is incomplete: a void song, or a search that was not the stored one's."""
        out = [f"{name} {t}: {r['void']}" for t, r in recs.items() if r.get("void")]
        out += [f"{name} {t}: {k} has no score" for t, r in recs.items() for k, v in r["rows"].items()
                if not all(C.finite(x) for x in v["j0"].values())]
        return out + [f"{name} {t}: not the stored search's {r['search_differs']}" for t, r in recs.items()
                      if r.get("search_differs")]

    def control_faults(self):
        c = read_json(path(self.data, "control.json"))
        return [] if c is None or c["ok"] else ["R2's control did not give the stored finals"]

    def twog_read(self):
        """R2's read, once: the outcome as far as R2 decides it (R3's flags not read yet)."""
        out = path(self.data, "twog", "read.json")
        if out.exists():
            return self.show(read_json(out))
        _, head = guard(self.state)
        r1 = self.stage("rank")
        if r1["code"] is not None:
            raise SystemExit(f"R1 read {r1['code']}: there is no R2 to read")
        if read_json(path(self.data, "control.json")) is None:
            raise SystemExit("REFUSED: R2's control is not run")
        songs = self.usable(C.SONGS)
        recs = {t: read_json(path(self.data, "twog", f"{t}.json")) for t in songs}
        miss = [t for t, r in recs.items() if not (r and r["complete"])]
        if miss:
            raise SystemExit(f"REFUSED: R2 is not complete: {len(miss)} of {len(songs)} songs missing")
        refused = {t: r for t, r in recs.items() if r.get("void") and r.get("reason") in C.REFUSALS}
        done = {t: r for t, r in recs.items() if t not in refused}
        faults = self.control_faults() + self.input_faults(songs) + self.arm_faults(C.TWOG, done)
        body = {"schema": SCHEMA, "step": "twog", "commit": head, "faults": faults, "opponent": C.OPPONENT,
                "left_out": [t for t in C.SONGS if t not in songs], "renders": self.book.used(C.PHASE_TWOG),
                "refused": {t: r["void"] for t, r in refused.items()}, "limits": list(C.LIMITS)}
        if not faults:
            opp = {t: self.opponent(t) for t in songs}
            j = {t: {k: v["j0"] for k, v in r["rows"].items()} for t, r in done.items()}

            def ln(row, other=None, h=HELD):
                return {t: ratio(j[t][row][h], (opp[t] if other is None else j[t])[other or row][h]) for t in done}
            d = ln("trim")
            body["r2"] = C.r2_read(d, {
                "the untrimmed finals": ln("untrimmed"), "through the guitar as recorded": ln("raw"),
                "the searched half": ln("trim", h=SEEN), "the arm's trim against its untrimmed final": ln("trim", "untrimmed"),
                "the arm's untrimmed final against its trial 100": ln("untrimmed", "cp100"),
                "the opponent's trim against its untrimmed final": {
                    t: ratio(opp[t]["trim"][HELD], opp[t]["untrimmed"][HELD]) for t in songs}})
            body["songs"] = {t: {"twog": j.get(t), "opponent": opp[t]} for t in songs}
            if refused:
                model = {t: self.model_score(t) for t in refused}
                body["r2_in_place"] = C.r2_read(d | {t: ratio(m[HELD], opp[t]["trim"][HELD]) for t, m in model.items()})
                for t, m in model.items():
                    body["songs"][t]["model"] = m
        reads = body.get("r2"), body.get("r2_in_place")
        body["code"] = C.outcome(faults, r1.get("r1"), *reads)
        body["flags"] = C.flags(body["code"], reads[0], in_place=reads[1])
        return self.show(save(out, body))

    def record_jobs(self):
        """R3's (arm, tag) after R2's outcome; a TWOG song whose added guitar failed the timing check is left out."""
        ok = set(self.usable(C.RECORD_TWOG, record=True))
        tags = {C.ONEG_T: C.RECORD_ONEG_T, C.TWOG: [t for t in C.RECORD_TWOG if t in ok]}
        return [(a, t) for a in C.record_arms(self.stage("twog")["code"]) for t in tags[a]]

    def record_path(self, arm, tag):
        return path(self.data, "record", arm, f"{tag}.json")

    def record(self, shard=(0, 1)):
        jobs = self.record_jobs()
        if not jobs:
            raise SystemExit(f"R2 read {self.stage('twog')['code']}: R3 does not run")
        jobs = jobs[shard[0]::shard[1]]
        with self.chain(shard):
            make, head = self.begin("record", folders=len(jobs), clips=5 * len(jobs))
            for arm, t in jobs:
                self.machine.song()
                f = C.record_folder(arm, t, self.data)
                self.verify_song(t, [f], record=True)
                opp = read_json(self.made() / "songs" / t / C.RECORD_SEARCH[t] / "work" / "search.json")
                self.search_song(C.PHASE_RECORD, "record", t, arm, f, "true" if arm == C.ONEG_T else "sum", opp,
                                 self.record_path(arm, t), self.record_path(arm, t).with_suffix(""), make, head)
        self.log(f"RECORD DONE {shard[0]}/{shard[1]}: {len(jobs)} searches; {self.book.used(C.PHASE_RECORD)} renders of "
                 f"{C.CAPS[C.PHASE_RECORD]} booked in this phase")

    def record_part(self):
        """R3's numbers from its complete records. -> (r3, its own faults by arm, the body's parts); an arm with a fault or a
        refused search is not read (E13)."""
        jobs = self.record_jobs()
        recs = {(a, t): read_json(self.record_path(a, t)) for a, t in jobs}
        miss = [k for k, r in recs.items() if not (r and r["complete"])]
        if miss:
            raise SystemExit(f"REFUSED: R3 is not complete: {len(miss)} of {len(jobs)} searches missing")
        faults = {a: self.arm_faults(a, {t: r for (b, t), r in recs.items() if b == a}) for a in (C.ONEG_T, C.TWOG)}
        faults[C.TWOG] += self.input_faults([t for a, t in jobs if a == C.TWOG], record=True)
        faults = {a: f for a, f in faults.items() if f}
        recs = {k: r for k, r in recs.items() if k[0] not in faults}
        opp = {t: self.record_opponent(t) for t in dict.fromkeys(t for _, t in recs)}

        def ln(arm, against, row="trim", h=HELD):
            out = {}
            for (a, t), r in recs.items():
                o = opp[t].get(against, {})
                rows = C.OFF_HOME if row == "off home" else (row,)
                if a == arm and all(k in r["rows"] and k in o for k in rows):
                    out[t] = math.fsum(ratio(r["rows"][k]["j0"][h], o[k][h]) for k in rows) / len(rows)
            return out
        arms = (C.ONEG_T, C.TWOG)
        beside = {f"{a} against the record search, the untrimmed finals": ln(a, "record", "untrimmed") for a in arms}
        beside |= {f"{a} against the record search, the searched half": ln(a, "record", h=SEEN) for a in arms}
        beside |= {f"{a}'s trim against its untrimmed final": {
            t: ratio(r["rows"]["trim"]["j0"][HELD], r["rows"]["untrimmed"]["j0"][HELD])
            for (b, t), r in recs.items() if b == a} for a in arms}
        beside |= {f"{a}'s untrimmed final against its trial 100": {
            t: ratio(r["rows"]["untrimmed"]["j0"][HELD], r["rows"]["cp100"]["j0"][HELD])
            for (b, t), r in recs.items() if b == a} for a in arms}
        r3 = C.r3_read(ln(C.ONEG_T, "record"), ln(C.ONEG_T, "oneg"), ln(C.TWOG, "record"), beside)
        # These rows exist on part of the songs only: kept, never printed.
        rows = {f"{a} against {o}, {n}": C.by_group(ln(a, o, row)) for a in arms for o in ("record", "oneg")
                for n, row in (("through the guitar as recorded", "raw"), ("through two guitars no search used", "off home"))}
        cls = {t: read_json(self.record_path(a, t).with_suffix("") / "preset.json")["cls"] for a, t in recs}
        split = {a: {c: C.interval([v for t, v in ln(a, "record").items() if cls[t] == c]) for c in sorted(set(cls.values()))}
                 for a in arms}
        return r3, faults, {"diagnostic": {"by_class": split, "rows": rows}, "record_songs": {
            f"{a}|{t}": {"rows": {k: v["j0"] for k, v in r["rows"].items()}, "opponents": opp[t]}
            for (a, t), r in recs.items()}}

    def read(self):
        """The final read, once: the declared outcome, its flags and what they block."""
        out = path(self.data, "read.json")
        if out.exists():
            return self.show(read_json(out))
        _, head = guard(self.state)
        r1, control = self.stage("rank"), read_json(path(self.data, "control.json"))
        faults, r2, r3, r3_faults, more = list(r1["faults"]), None, None, {}, {}
        if r1["code"] is None and control and not control["ok"]:
            faults += self.control_faults()
        elif r1["code"] is None:
            r2 = self.stage("twog")
            faults += r2["faults"]
            if not faults:
                r3, r3_faults, more = self.record_part()
        reads = (r2 or {}).get("r2"), (r2 or {}).get("r2_in_place")
        code = C.outcome(faults, r1.get("r1"), *reads)
        fl = C.flags(code, reads[0], r3, in_place=reads[1])
        body = {"schema": SCHEMA, "step": "read", "commit": head, "code": code, "faults": faults, "flags": fl,
                "left_out": r1["left_out"], "training_question": {
                    "may_be_asked_after_U4_and_U5": not C.training_blocks(code, fl, r3),
                    "blocked_by": C.training_blocks(code, fl, r3)},
                "opponent": C.OPPONENT, "r1": r1.get("r1"), "r2": reads[0], "r2_in_place": reads[1],
                "refused": (r2 or {}).get("refused") or {}, "r3": r3, "r3_faults": r3_faults, "limits": list(C.LIMITS), "renders": self.book.used(), **more}
        return self.show(save(out, body))

    # --- what is printed (pooled numbers only) --------------------------------------------------------------------------

    def show(self, b):
        for line in report(b):
            self.log(line)
        return b

    def status(self):
        """Progress and renders; no score."""
        songs = self.usable(C.SONGS)
        done = (lambda *p: (read_json(path(self.data, *p)) or {}).get("complete") is True)
        out = {"port": bool((read_json(path(self.data, "port.json")) or {}).get("ok")),
               "songs": len(songs), "rank": sum(path(self.data, "rank", f"{t}.json").exists() for t in songs),
               "rank_read": path(self.data, "rank", "read.json").exists(),
               "control": (read_json(path(self.data, "control.json")) or {}).get("ok"),
               "twog": sum(done("twog", f"{t}.json") for t in songs),
               "twog_read": path(self.data, "twog", "read.json").exists(),
               "record": {a: sum(done("record", a, f"{t}.json") for t in ts) for a, ts in (
                   (C.ONEG_T, C.RECORD_ONEG_T), (C.TWOG, C.RECORD_TWOG))},
               "read": path(self.data, "read.json").exists(),
               "renders": {p: [self.book.used(p), C.CAPS[p]] for p in C.PHASES}, "all": [self.book.used(), C.CAP_ALL]}
        self.log(json.dumps(out, indent=1))
        return out


# --- small pure parts ---------------------------------------------------------------------------------------------------

def ten_or(y):
    """A kept clip as its 10 s: clips are stored without the lead-in, a longer one is refused."""
    if len(y) != C.SAMPLES:
        raise SystemExit(f"a clip of {len(y)} samples, not {C.SAMPLES}")
    return y


def ratio(a, b):
    """ln(a / b), or None when either has no score."""
    return math.log(a / b) if C.finite(a) and C.finite(b) and a > 0 and b > 0 else None


def final_of(rec):
    return ((rec or {}).get("final_fresh") or {}).get("value")


def last_final(trim):
    """The value of a trim's last fresh final (route.json's `tame`, trim.json's rung)."""
    passes = (trim or {}).get("passes") or [{}]
    return final_of(passes[-1])


def say(r, of="sessions"):
    """An interval in words."""
    if not r or r["mean"] is None:
        return "not read"
    iv = f" [{r['lo90']:+.3f}, {r['hi90']:+.3f}]" if r["lo90"] is not None else ""
    return f"{r['mean']:+.3f}{iv}, {r['below']} of {r['n']} {of} below 0"


def both(read):
    """The deciding interval, by session, and the one by song beside it."""
    return f"{say(C.deciding(read))} (by song, beside: {say(read['by_song'], 'songs')})" if read else "not read"


def reach(d):
    v = [x for x in d.values() if x is not None]
    return f"{min(v):+.3f} to {max(v):+.3f}" if v else "not read"


def report(b):
    """(Pure.) A read's printed lines: pooled numbers, the code, the flags; never a song's number, never a class."""
    out = [f"{b['step'].upper()}: by the score; ln, 90% t intervals over session means, below 0 is closer"
           + (f"; left out by the timing check: {', '.join(b['left_out'])}" if b.get("left_out") else "")]
    if b["faults"]:
        out += ["FAULT: " + f for f in b["faults"]]
    r1, r2, r3 = b.get("r1"), b.get("r2"), b.get("r3")
    if r1:
        e = r1["error"]
        out += [f"R1, ranking error: today's guitar {e['today']['mean']:.3f}, the true one {e['true']['mean']:.3f}, the dry "
                f"sum {e['sum']['mean']:.3f} ({r1['songs']} songs)",
                f"  dry sum less today's, second-guitar songs: {both(r1['sum']['second'])}",
                f"    all songs: {both(r1['sum']['all'])}",
                f"  true guitar less today's, second-guitar songs: {both(r1['true']['second'])}",
                f"  R1: {'decided worse' if r1['worse'] else 'better' if r1['better'] else 'not decided'}"
                + ("" if r1["worse"] else "; R2 runs, R1 does not decide for the design")]
    if b.get("start_control"):
        s = b["start_control"]
        out.append(f"  control: the start through today's guitar on {s['songs']} songs, worst ln {s['worst_ln']}, "
                   f"{s['bit_exact']} bit for bit")
    if b.get("refused"):
        out += [f"R2: the product refused {len(b['refused'])} search(es); read without the song, then with {C.MODEL} in its "
                "place (E14)"] + [f"  refused {t}: {why}" for t, why in b["refused"].items()]
    for r2, how in ((r2, ", without the refused" if b.get("refused") else ""),
                    (b.get("r2_in_place"), f", {C.MODEL} in place of the refused")):
        if not r2:
            continue
        out += [f"R2, TWOG against {b['opponent']}{how}: {both(r2['all'])}",
                f"  second-guitar songs: {both(r2['second'])}", f"  a loud second guitar: {both(r2['loud'])}",
                f"  one session left out: {reach(r2['all']['session_left_out'])}; one band left out: "
                f"{reach(r2['all']['band_left_out'])}",
                f"  power at {r2['sessions']} sessions: " + ", ".join(
                    f"{p['effect']:+.2f} at a spread of {p['sd']}: {p['power']:.2f}" if p["power"] is not None else "not read"
                    for p in r2["power"]) + f"; sessions needed at this mean and spread: {r2['sessions_needed']}"]
        out += [f"  beside, {k}: {say(v)}" for k, v in r2["beside"].items()]
    for a, why in (b.get("r3_faults") or {}).items():
        out += [f"R3 FAULT, {a} is not read; R2's outcome stands (E13): {w}" for w in why]
    if r3:
        out += [f"R3, ONEG-T against the record search: {both(r3['oneg_t_record'])}",
                f"  ONEG-T against ONEG: {both(r3['oneg_t_oneg'])}",
                f"  TWOG against the record search: {both(r3['twog_record'])}"]
        out += [f"  beside, {k}: {say(v)}" for k, v in r3["beside"].items()]
    if b.get("code"):
        row = next(o for o in C.OUTCOMES if o["code"] == b["code"])
        out.append(f"OUTCOME {b['code']}: {row['when']}. Then: {row['then']}")
    if b.get("flags"):
        out.append("flags: " + "; ".join(f"{k}: {v if v == C.NOT_READ else 'yes' if v else 'no'}" for k, v in b["flags"].items()))
    if b.get("training_question"):
        q = b["training_question"]
        out.append("the training question: " + ("may be asked after U4 and U5" if q["may_be_asked_after_U4_and_U5"]
                                                else "not asked (" + ", ".join(q["blocked_by"]) + ")"))
    out += ["limit: " + x for x in b.get("limits", ())]
    return out + [f"renders: {b['renders']}"]


def shard(s):
    k, n = s.split("/")
    return int(k), int(n)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.clear_settle", description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("port", "dry", "rank", "rank-read", "control", "twog", "twog-read", "record", "read", "status"):
        p = sub.add_parser(name)
        if name in ("twog", "record"):
            p.add_argument("--shard", type=shard, default=(0, 1))
    a = ap.parse_args(argv)
    s = Settle(a.data_dir, log=lambda m: print(m, flush=True))
    f = getattr(s, a.cmd.replace("-", "_"))
    r = f(a.shard) if a.cmd in ("twog", "record") else f()
    if a.cmd in ("port", "control") and not r["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.exit(main())
