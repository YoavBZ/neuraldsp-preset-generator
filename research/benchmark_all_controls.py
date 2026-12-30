#!/usr/bin/env python3
"""Does `match` get closer to a known target when it tries every active control? The read's runner.

Off the board: `match`'s preset against a known target preset, by the score (J0, `analysis/aligned.py`), never by ear and
never song to preset. Two arms from one checkout and one store per pair: `now-300` (today's search, the passes off, 300
renders) and `all-ctl` (the passes on, at `match`'s own default budget).

    PY=.venv/bin/python; R=~/ndsp-presets/runs/match-all-controls
    $PY research/benchmark_all_controls.py draw --out $R                  # zero renders; prints the pair list's sha256
    $PY research/benchmark_all_controls.py cost --out $R                  # zero renders; what each step takes
    # the hash and the total go into one row of docs/dev-test-ledger.json before anything renders
    $PY -u research/benchmark_all_controls.py run --step smoke --out $R   # 3 pairs, one per amp, and their checks
    $PY -u research/benchmark_all_controls.py read --out $R               # the smoke pairs through the read riffs
    $PY -u research/benchmark_all_controls.py run --step read --out $R    # 3 more pairs
    $PY -u research/benchmark_all_controls.py read --out $R               # the declared rule at 6 pairs
    # MXC-six-more stops here. Only with the user's own yes to six more pairs:
    $PY -u research/benchmark_all_controls.py run --step extension --user-agreed-to-six-more --out $R
    $PY -u research/benchmark_all_controls.py read --user-agreed-to-six-more --out $R     # the declared rule at 12 pairs
    $PY research/benchmark_all_controls.py page --out $R                  # zero renders; only for pairs 0.10 or more apart

Launch `run` and `read` with `setopt no_bg_nice` and caffeinate, one at a time, and no other render job beside them
unless ML has given the slot. Both resume: a finished arm or riff is not rendered again.

**The pairs.** Morgan X factory presets (`Artists`, `Neural DSP`; nothing from `User`, no file with `key` or `private` in
its name). Per amp, a seeded shuffle cut into (target, start) pairs with no preset in two pairs, so the target is
reachable with the amp held. Pair 1 of each amp is the smoke, 2 the read, 3 and 4 the extension.

**The guitars.** The search hears the first 4 s of the `chords-mid` riff. The read uses `line` and `chords-high`, whole,
which no search hears.

**The score.** Per pair, ln(J0 of all-ctl / J0 of now-300), the mean over the two read riffs. Below 0 is closer. A riff the
judge refuses is reported with its reason and leaves its pair unscored; the rule then gives no decision.

**What is counted.** Every render: the trials in the pair's store, those `match` makes outside its budget, its silence
checks, the paired reference and the read's own. The smoke and the read share one total (RENDER_TOTAL), which counts from
the renders used before them. A pair starts only when the most it can take fits in what is left, worked out from the
budget `match` prints for that start (`match.search.passes_budget`); it is worked out again before all-ctl, from the
settings the calculated step gave. The total is hard: a watcher stops the runner's own child when it is reached. The
extension's cost comes on top. The licence daemon's port count is read, never more.

Local files hold preset names and settings. `public` in results.json holds what may leave this machine: pair ids, hashes
and scores.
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
import random
import shutil
import signal
import sqlite3
import statistics
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
for _path in (PLUGIN_ROOT / "scripts", PLUGIN_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

FACTORY = pathlib.Path("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X")
FACTORY_FOLDERS = ("Artists", "Neural DSP")
NEVER_IN_A_NAME = ("key", "private")
PACK = "morgan"
AMPS = ("pr12", "sw50r", "ac20")
DRAW_SEED = 20261227
PAGE_SEED = 20261228
STEP_OF_PAIR = ("smoke", "read", "extension", "extension")   # an amp's pairs 1 to 4; the rest are spare
STEPS = ("smoke", "read", "extension")
SEARCH_RIFF, SEARCH_S = "chords-mid", 4.0
READ_RIFFS = ("line", "chords-high")
ARMS = ("now-300", "all-ctl")                                # in this order: the second reuses the first one's scores
PROFILE, SEED = "paired-v2", "0"

# Renders. One total for the smoke and the read, granted by the ML session on 2026-12-27; the extension is on top of it.
RENDER_TOTAL = 5100
USED_BEFORE = 97                                             # of it: the gate checks and their repeat, the cab stereo check
READ_SPECS = 8                                               # presets through each read riff, at most
OUTSIDE_BOUND = 6                    # `match`'s renders outside its budget: template (again without its tremolo), probe, 3 reports
NOW_OWN = (14, 29)                                           # now-300's renders that all-ctl does not take over: usual, most
WEAK_SHARE = 0.45                                            # of the knobs, estimated: known only after a screen
STORE = "trials.sqlite3"

# The licence daemon: read, never touched. learn/render_job.py's limit; macOS killed the daemon near 267,000.
MAX_PORTS = 235000
FIRST_PORT_RATE = 59 / 25                                    # ports a render, measured 2026-12-26 on the match server
OTHER_RENDERERS = 2                                          # of the machine's three, those that may run beside this one
WATCH_S = 30.0
WATCH_MARGIN = 50                                            # renders a child can make between two looks (0.67 s each)

T_95 = {5: 2.015048, 11: 1.795885}                           # Student's t, one-sided 95%: a 90% interval at 6 and 12 pairs
FURTHER = 0.10                                               # a pair this much further counts against shipping
NOT_AS_IS = 0.05                                             # a mean this much further at 12 pairs does not ship
APART = 0.10                                                 # the smallest gap worth a listening card
MAX_CARDS = 6

# The passes on the synthetic chain, before any plugin render (unit A, 2026-12-27). Said beside the pairs, whatever they say.
SYNTHETIC = {"mean": 0.020, "interval_90": [-0.15, 0.19], "cases": 11, "says": "undecided"}

# The coverage row's words (`match/search.py`).
NOT_TRIED, ECHO_NOT_FOUND = "not tried", "switched on, echo time not found"
STATUSES = ("searched", "line-searched", "flipped", "options tried", "tried inside another change",
            "tried, no change in the sound", ECHO_NOT_FOUND, NOT_TRIED)

# What a mono judge cannot hear, or hears badly (J0 folds both sides to mono). The search's `spatial` term can.
MONO_BLIND = (
    "cabParameters/leftCabPan", "cabParameters/rightCabPan", "cabParameters/leftCabStereo", "cabParameters/rightCabStereo",
    "delay/delayPingPong", "delay/delayWidth", "parameters/doublerSpread")

# What makes a preset or a score. The smoke pairs count only while none of it changes.
CODE = ("analysis", "format", "match", "packs", "scripts", "samples/riffs", "research/benchmark_all_controls.py")
CODE_SUFFIXES = {".py", ".json", ".swift", ".flac"}


class Stop(SystemExit):
    """The run ends here, with the reason; nothing is lost."""


# --- the declared rule (pure) --------------------------------------------------------------------------------------------

def _tidy(x):
    """Sums of decimal scores land a few 1e-17 off; a mean of exactly 0 and a gap of exactly 0.10 have to be exact."""
    return round(float(x), 9) + 0.0


def interval(scores):
    """(mean, low, high): the 90% t interval over 6 or 12 pairs."""
    xs = [_tidy(x) for x in scores]
    mean = statistics.fmean(xs)
    half = T_95[len(xs) - 1] * statistics.stdev(xs) / math.sqrt(len(xs))
    return _tidy(mean), _tidy(mean - half), _tidy(mean + half)


def outcome(scores):
    """The rule declared before any run. scores: {pair id: ln(all-ctl / now-300), or None when unscored}.

    At 6 pairs: a mean at or under 0 with at most one pair further by 0.10 or more ships; anything else asks for 6 more.
    At 12: an interval wholly above 0, or a mean at +0.05 or more, does not ship as is; anything else ships, "level by
    the score". Any unscored pair: no decision, because the rule is declared for 6 and 12 scored pairs only."""
    if len(scores) not in (6, 12):
        raise ValueError(f"the rule is declared for 6 or 12 pairs, not {len(scores)}")
    unscored = sorted(p for p, s in scores.items() if s is None)
    if unscored:
        return {"code": "MXC-unscored", "ship": None, "pairs": len(scores), "unscored": unscored,
                "says": f"no decision: {', '.join(unscored)} could not be scored. Stop and ask."}
    mean, low, high = interval(scores.values())
    further = sorted(p for p, s in scores.items() if _tidy(s) >= FURTHER)
    got = {"pairs": len(scores), "mean": mean, "interval_90": [low, high], "further_by_0.10": further,
           "median": _tidy(statistics.median(scores.values())),
           "closer": sum(_tidy(s) < 0 for s in scores.values()), "tie": sum(_tidy(s) == 0 for s in scores.values()),
           "further": sum(_tidy(s) > 0 for s in scores.values())}
    if len(scores) == 6:
        if mean <= 0 and len(further) <= 1:
            return {**got, "code": "MXC-ships", "ship": True, "says": "ships at 6 pairs, by the score"}
        return {**got, "code": "MXC-six-more", "ship": None, "says": "6 pairs do not settle it: 6 more"}
    if low > 0 or mean >= NOT_AS_IS:
        return {**got, "code": "MXC-not-as-is", "ship": False,
                "says": "does not ship as is, by the score: cut back to 'stop after pass n'"}
    return {**got, "code": "MXC-level", "ship": True, "says": "ships: level by the score"}


def log_ratio(a, b):
    """ln(a / b) of two judged distances, or None where one is missing or only one is exactly 0."""
    if a is None or b is None:
        return None
    if a == b:
        return 0.0
    return math.log(a / b) if a > 0 and b > 0 else None


def pair_score(judged, first="all-ctl", second="now-300"):
    """Mean over the read riffs of ln(first / second), or None if either riff has none.
    judged: {riff: {preset: {"distance": J0 or None, "reason": why not}}}."""
    got = [log_ratio(judged[r][first]["distance"], judged[r][second]["distance"]) for r in READ_RIFFS]
    return None if None in got else _tidy(statistics.fmean(got))


# --- the draw (zero renders) ---------------------------------------------------------------------------------------------

def _sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    return _sha(pathlib.Path(path).read_bytes())


def canon(document):
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def factory_files(root):
    """[(name under `root`, path)]: the factory folders' presets, less any whose name could be a key or private file."""
    root = pathlib.Path(root)
    out = []
    for folder in FACTORY_FOLDERS:
        for path in sorted((root / folder).rglob("*.xml")):
            name = path.relative_to(root).as_posix()
            if not any(word in name.lower() for word in NEVER_IN_A_NAME):
                out.append((name, path))
    return out


def cut_pairs(by_amp, seed=DRAW_SEED):
    """{amp: [preset record]} -> [pair], each amp shuffled and cut into disjoint (target, start) pairs (pure).
    An amp's order depends on its own presets and the seed only."""
    pairs = []
    for amp in sorted(by_amp):
        order = sorted(by_amp[amp], key=lambda r: r["name"])
        random.Random(f"{seed}:{amp}").shuffle(order)
        for i in range(len(order) // 2):
            pairs.append({"id": f"{amp}-{i + 1}", "amp": amp,
                          "step": STEP_OF_PAIR[i] if i < len(STEP_OF_PAIR) else "spare",
                          "target": order[2 * i], "start": order[2 * i + 1]})
    return pairs


def preset_values(path, amp=None):
    """(the space, the preset's values) as `match` reads a template."""
    from match import space as space_module
    from match_preset import _seed_from_template

    space = space_module.build(PACK, amp=amp)
    return space, _seed_from_template(pathlib.Path(path), space, PACK)[0]


def riff(name):
    """(samples, sample rate) of a shipped riff, its bytes checked against riffs.json."""
    import soundfile as sf

    entry = json.loads((PLUGIN_ROOT / "samples/riffs/riffs.json").read_text())["riffs"][name]
    path = PLUGIN_ROOT / "samples/riffs" / entry["file"]
    if file_sha(path) != entry["sha256"]:
        raise Stop(f"the riff {name} is not the one riffs.json records")
    samples, rate = sf.read(str(path), dtype="float32", always_2d=False)
    return samples, rate


def make_draw(root):
    """The pair list. No path of this machine is in it, so its hash is the same wherever the presets are."""
    from match import invert
    from match.renderer import canonical_settings

    by_amp, seen, repeated = {a: [] for a in AMPS}, set(), 0
    for name, path in factory_files(root):
        _, values = preset_values(path)
        amp, sound = invert.selected_signal_path(PACK, values), canonical_settings(values)
        if sound in seen:                       # one sound under two names could be its own start
            repeated += 1
            continue
        seen.add(sound)
        by_amp[amp].append({"name": name, "sha256": file_sha(path)})
    riffs = json.loads((PLUGIN_ROOT / "samples/riffs/riffs.json").read_text())["riffs"]
    return {"schema": "match-all-controls-draw-1", "seed": DRAW_SEED, "folders": list(FACTORY_FOLDERS),
            "left_out_by_name": list(NEVER_IN_A_NAME), "same_sound_left_out": repeated,
            "presets": {a: len(v) for a, v in by_amp.items()},
            "search": {"riff": SEARCH_RIFF, "seconds": SEARCH_S, "sha256": riffs[SEARCH_RIFF]["sha256"]},
            "read": {r: riffs[r]["sha256"] for r in READ_RIFFS}, "pairs": cut_pairs(by_amp)}


def write_once(path, document):
    path = pathlib.Path(path)
    text = json.dumps(document, indent=1, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text() != text:
            raise Stop(f"{path} exists and differs: it is written once")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def save(path, document):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n")
    tmp.replace(path)


# --- what may run: renders, code, ports ----------------------------------------------------------------------------------

def code_id(root=PLUGIN_ROOT):
    """One hash over everything in CODE."""
    digest = hashlib.sha256()
    for name in CODE:
        top = root / name
        for path in ([top] if top.is_file() else sorted(p for p in top.rglob("*") if p.suffix in CODE_SUFFIXES)):
            digest.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def same_code(ids, now):
    """Why these pairs cannot be read together, or None. ids: {pair id: its code's hash}."""
    other = sorted(p for p, i in ids.items() if i != now)
    if other:
        return (f"{', '.join(other)} ran on other code than this checkout, so they do not count. Running them again, or "
                f"their amp's spare pairs, costs renders above the cap: ask first")
    return None


def store_rows(store):
    """(trials, silent trials) in a pair's store: every render `match` counted against its budget."""
    if not pathlib.Path(store).exists():
        return 0, 0
    db = sqlite3.connect(f"file:{store}?mode=ro", uri=True, timeout=30)
    try:
        return tuple(int(x) for x in db.execute("SELECT COUNT(*), COALESCE(SUM(silent), 0) FROM trials").fetchone())
    except sqlite3.OperationalError as e:
        if "no such table" in str(e):           # created, and not written yet
            return 0, 0
        raise
    finally:
        db.close()


class Ledger:
    """A pair's renders, append-only. A command that did not finish is charged at its most."""

    def __init__(self, folder):
        self.path, self.store = folder / "renders.jsonl", folder / "match" / STORE

    def add(self, **row):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as handle:
            handle.write(json.dumps({**row, "at": time.strftime("%F %T")}) + "\n")

    def rows(self):
        return [json.loads(line) for line in self.path.read_text().splitlines()] if self.path.exists() else []

    def spent(self):
        rows = self.rows()
        ended = {r["n"] for r in rows if r["event"] == "end"}
        total, silent = store_rows(self.store)
        for r in rows:
            if r["event"] in ("end", "render"):
                total += r["renders"]
            elif r["n"] not in ended:           # cut off: its own outside renders, and two checks per silent setting
                total += OUTSIDE_BOUND + 2 * (silent - r["silent"])
        return total


def render_refusal(need, left, what):
    if need > left:
        return f"{what}: up to {need} renders are needed and {max(0, left)} are left"
    return None


def pair_cost(budget):
    """{"expected", "most"}: every render of one pair (pure). budget: `match.search.passes_budget` of its start."""
    weak, most = budget["parts"]["weak knobs"], budget["automatic_most"]
    usual = most - weak + round(WEAK_SHARE * weak)
    around = 1 + OUTSIDE_BOUND + 2 * READ_SPECS             # the reference, all-ctl's own outside renders, the read
    return {"expected": usual + around + NOW_OWN[0], "most": most + around + NOW_OWN[1]}


def port_refusal(ports, rate, renders):
    """Why `renders` more may not start, or None (pure). ports: (pid, count) as learn/render_job.daemon reads them."""
    pid, count = ports
    if pid is None or count is None:
        return "the licence daemon's port count cannot be read"
    if count > MAX_PORTS:
        return f"the licence daemon holds {count} ports, over {MAX_PORTS}: the Mac needs a restart first"
    if count + rate * renders > MAX_PORTS:
        return (f"the licence daemon holds {count} ports and {renders} renders at {rate:.2f} each would pass {MAX_PORTS}: "
                f"the Mac needs a restart first")
    return None


class Ports:
    """The daemon's port count and the growth this run measures. It is only ever read."""

    def __init__(self, reader=None):
        if reader is None:
            from learn.render_job import daemon as reader
        self.read, self.first, self.renders = reader, None, 0

    def rate(self, now):
        """Ports a render since this process began, never under the rate measured before it."""
        if self.first is None or self.renders < 25:
            return FIRST_PORT_RATE
        return max(FIRST_PORT_RATE, (now[1] - self.first[1]) / self.renders)

    def check(self, renders):
        now = self.read()
        if self.first is None:
            self.first = now
        why = port_refusal(now, FIRST_PORT_RATE, 0) or self.changed(now) or port_refusal(now, self.rate(now), renders)
        if why:
            raise Stop(why)
        return now

    def changed(self, now):
        if self.first and now[0] != self.first[0]:
            return f"the licence daemon restarted (pid {self.first[0]} to {now[0]})"
        return None


def machine_refusal():
    """Disk and render slots, both only read."""
    from learn.board import DISK_GUARD_GB
    from learn.pretrain_set import free_gb

    if free_gb() < DISK_GUARD_GB:
        return f"DISK GUARD: free disk below {DISK_GUARD_GB:.0f} GB"
    others = subprocess.run(["pgrep", "-f", "au_render_server"], capture_output=True, text=True).stdout.split()
    if len(others) > OTHER_RENDERERS:
        return f"{len(others)} render processes are running: no free slot"
    return None


# --- one run's settings --------------------------------------------------------------------------------------------------

class _Specs:
    """The controls the plugin is driven with, without starting it."""

    def __init__(self, specs):
        self._specs = specs

    def parameter_specs(self):
        return self._specs


STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


@contextlib.contextmanager
def on_stop_signals(handler):
    """`handler` for every signal that ends the runner. A script's `&` job ignores SIGINT and hands that on to what it
    starts; with a handler set, neither the runner nor its child does. SIGHUP stays ignored under nohup."""
    before = {}
    for number in STOP_SIGNALS:
        if number != signal.SIGHUP or signal.getsignal(number) is not signal.SIG_IGN:
            before[number] = signal.signal(number, handler)
    try:
        yield
    finally:
        for number, old in before.items():
            signal.signal(number, old)


def interrupted(signum, frame):
    """The first stop signal unwinds the runner as Ctrl-C does; later ones must not cut that short."""
    for number in STOP_SIGNALS:
        signal.signal(number, signal.SIG_IGN)
    raise KeyboardInterrupt


def wait_for_group(group):
    """Until no process of this group is left. Signal 0 only asks; nothing is killed here."""
    started, said = time.monotonic(), False
    while True:
        try:
            os.killpg(group, 0)
        except ProcessLookupError:
            return
        except PermissionError:                 # macOS says this of a group whose last process is not reaped yet
            pass
        if not said and time.monotonic() - started > 15:
            said = True
            print(f"still running after the stop: process group {group}. The folder stays locked until it ends.",
                  file=sys.stderr, flush=True)
        time.sleep(0.05)


class Context:
    """Where a run writes, what it renders with, and how it starts a command."""

    def __init__(self, out, factory=FACTORY, renderer="swift", ports=None, match_command=None, now_budget="300"):
        self.out, self.factory = pathlib.Path(out).expanduser().resolve(), pathlib.Path(factory)
        self.renderer, self.now_budget, self._specs = renderer, now_budget, None
        self.ports = ports if ports is not None else (Ports() if renderer == "swift" else None)
        self.match_command = match_command or [str(PLUGIN_ROOT / "scripts/match_preset.py")]
        self.code = code_id()

    def folder(self, pair):
        return self.out / "pairs" / pair["id"]

    def preset(self, record):
        path = self.factory / record["name"]
        if file_sha(path) != record["sha256"]:
            raise Stop(f"{record['name']} is not the preset that was drawn")
        return path

    def budget(self, pair, settings=None):
        """What `match` prints before all-ctl renders: from the start as stored, or from the settings given."""
        from match import search

        if not hasattr(search, "passes_budget"):
            raise Stop("this checkout's match has no passes yet, so what a pair needs is not known")
        if self._specs is None:
            from match_preset import _renderer
            from packs.loader import load_pack

            writable = {(s.module, s.key): s for s in load_pack(PACK).parameters.values() if s.writable}
            self._specs = (_Specs(writable) if self.renderer == "swift" else _renderer(self.renderer, PACK))
        space, values = preset_values(self.preset(pair["start"]))
        return search.passes_budget(self._specs, space, values if settings is None else settings, trim=True)

    def ready(self, renders):
        """Refuse before `renders` more, or go on. Nothing to check on the synthetic chain."""
        if self.renderer != "swift":
            return
        why = machine_refusal()
        if why:
            raise Stop(why)
        self.ports.check(renders)

    def search_di(self):
        """The first 4 s of the search's riff."""
        import soundfile as sf

        path = self.out / "search-di.wav"
        if not path.exists():
            samples, rate = riff(SEARCH_RIFF)
            self.out.mkdir(parents=True, exist_ok=True)
            sf.write(str(path), samples[:round(SEARCH_S * rate)], rate, subtype="FLOAT")
        return path

    def child(self, argv, log, over=None):
        """Run one command. `over()` says why it must stop, asked every WATCH_S; only this child is ever signalled, once,
        with the SIGINT `match` closes its render server on. A stop signal to the runner is passed on in the same way, and
        the runner goes on only when the child and all it started are gone."""
        self.out.mkdir(parents=True, exist_ok=True)
        child, why, stopped, told = None, None, [], []

        def end():
            if child is not None and not told:
                told.append(True)
                child.send_signal(signal.SIGINT)

        def stop(signum, frame):                # noted, never raised here: nothing may cut the wait for the child short
            stopped.append(signum)
            end()

        with log.open("a") as handle, on_stop_signals(stop):
            # Its own group: what `match` starts can be counted, and a terminal's Ctrl-C reaches it once, through here.
            child = subprocess.Popen([sys.executable, *map(str, argv)], cwd=PLUGIN_ROOT, stdout=handle,
                                     stderr=subprocess.STDOUT, start_new_session=True)
            try:
                if stopped:
                    end()
                with (self.out / "pids.jsonl").open("a") as pids:
                    pids.write(json.dumps({"runner": os.getpid(), "child": child.pid, "log": log.name}) + "\n")
                while child.poll() is None:
                    try:
                        child.wait(WATCH_S)
                    except subprocess.TimeoutExpired:
                        why = over() if over and not stopped else None
                        if why:
                            break
            finally:
                if child.poll() is None:
                    end()
                    child.wait()
                if told:
                    wait_for_group(child.pid)
        if stopped:
            raise KeyboardInterrupt
        if why:
            raise Stop(why)
        if child.returncode:
            raise Stop(f"{pathlib.Path(argv[0]).name} ended with {child.returncode}; see {log}")


def load_draw(out):
    path = pathlib.Path(out).expanduser() / "draw.json"
    if not path.exists():
        raise Stop(f"{path} is missing: draw first")
    draw = json.loads(path.read_text())
    return draw, _sha(canon(draw).encode())


def seal_refusal(sha, ledger=PLUGIN_ROOT / "docs/dev-test-ledger.json"):
    """The pair list and the render total have to be declared together, in one row."""
    rows = [r for r in json.loads(pathlib.Path(ledger).read_text()).values()
            if isinstance(r, dict) and r.get("pair_list_sha256") == sha]
    if not rows:
        return f"no ledger row has the pair list's sha256 {sha}: declare it before anything renders"
    if not any(r.get("render_total") == RENDER_TOTAL for r in rows):
        return f"the ledger row of this pair list does not state the render total of {RENDER_TOTAL}"
    return None


def pairs_of(draw, steps):
    return [p for s in steps for p in draw["pairs"] if p["step"] == s]


def spent_on(ctx, draw, steps):
    return sum(Ledger(ctx.folder(p)).spent() for p in pairs_of(draw, steps))


def steps_cost(ctx, draw, steps):
    """{"expected", "most"} of these steps' pairs, before the calculated step."""
    costs = [pair_cost(ctx.budget(p)) for p in pairs_of(draw, steps)]
    return {k: sum(c[k] for c in costs) for k in ("expected", "most")}


def renders_left(ctx, draw, step):
    """left(): what this step may still render. The smoke and the read share the total; the extension has its own cost."""
    if step == "extension":
        cap = steps_cost(ctx, draw, ["extension"])["most"]
        return lambda: cap - spent_on(ctx, draw, ["extension"])
    return lambda: RENDER_TOTAL - USED_BEFORE - spent_on(ctx, draw, STEPS[:2])


def unread(ctx, draw, steps):
    """Renders kept back for the pairs that have run and still have to be read."""
    return 2 * READ_SPECS * sum(finished(ctx, p) and not (ctx.folder(p) / "read.json").exists() for p in pairs_of(draw, steps))


def used_up(left, margin=0):
    """Why nothing more may render, or None. margin: what could render before the next look."""
    return None if left is None or left() > margin else "the renders agreed for this are used up"


# --- the arms ------------------------------------------------------------------------------------------------------------

def arm_argv(ctx, pair, arm):
    """The skill's paired command. Both arms share one folder, so the second takes the first one's scores from it."""
    folder = ctx.folder(pair)
    reference = folder / "reference.wav"
    argv = [*ctx.match_command, "--template", ctx.preset(pair["start"]), "--reference", reference,
            "--reference-mode", "paired_di", "--probe-di", ctx.search_di(),
            "--paired-provenance", f"{reference}.paired.json", "--loss-profile", PROFILE, "--pack", PACK,
            "--renderer", ctx.renderer, "--seed", SEED, "--out-dir", folder / "match",
            "--run-id", f"{arm}-{len(Ledger(folder).rows())}"]
    return argv + (["--passes", "off", "--budget", ctx.now_budget] if arm == "now-300" else ["--passes", "on"])


def keep(folder, arm):
    """Copy an arm's answer out of the shared folder: the next one overwrites it."""
    kept = folder / arm
    kept.mkdir(exist_ok=True)
    names = ["summary.json", "match-1.json", "report.html"]
    if arm == "all-ctl":
        names += [p.name for p in stage_files(folder / "match")]
    for name in names:
        shutil.copyfile(folder / "match" / name, kept / name)


def stage_files(folder):
    found = {p: p.stem.split("-")[1] for p in folder.glob("stage-*.json")}
    return sorted((p for p, n in found.items() if n.isdigit()), key=lambda p: int(found[p]))


def calculated_settings(summary):
    """{(module, key): value} the search started from, after the calculated step."""
    settings = summary["search"]["starting_settings"]
    return {tuple(k.rpartition("/")[::2]): v for k, v in settings.items()}


def stage_number(path):
    return int(pathlib.Path(path).stem.split("-")[1])


def run_pair(ctx, pair, left=None):
    """The paired reference and both arms. left() -> the renders still allowed; None: no limit."""
    folder = ctx.folder(pair)
    folder.mkdir(parents=True, exist_ok=True)
    ledger = Ledger(folder)
    done = folder / "arms.json"
    arms = json.loads(done.read_text()) if done.exists() else {}
    if arms and same_code({pair["id"]: arms["code"]}, ctx.code):
        raise Stop(same_code({pair["id"]: arms["code"]}, ctx.code))

    need = pair_cost(ctx.budget(pair))["most"]

    def over():
        ports = ctx.ports.read() if ctx.ports else None
        return used_up(left, WATCH_MARGIN) or (ports and (port_refusal(ports, 0, 0) or ctx.ports.changed(ports)))

    def measured(what, argv):
        n, before = len(ledger.rows()), store_rows(ledger.store)
        ctx.ready(max(0, need - ledger.spent()))
        ports, spent, started = ctx.ports.read() if ctx.ports else None, ledger.spent(), time.time()
        ledger.add(event="start", n=n, what=what, silent=before[1])
        ctx.child(argv, folder / f"{what}.log", over)
        return n, before, ports, spent, started

    if not (folder / "reference.wav.paired.json").exists():
        n, _, _, spent, _ = measured("reference", [
            PLUGIN_ROOT / "scripts/render_paired_reference.py", "--preset", ctx.preset(pair["target"]), "--probe-di",
            ctx.search_di(), "--out", folder / "reference.wav", "--pack", PACK, "--renderer", ctx.renderer, "--force"])
        ledger.add(event="end", n=n, what="reference", renders=1)
    for arm in ARMS:
        if arm in arms:
            continue
        for stale in stage_files(folder / "match"):     # a cut-off attempt's; this command writes its own
            aside = folder / f"cut-off-{len(ledger.rows())}"
            aside.mkdir(exist_ok=True)
            stale.replace(aside / stale.name)
        planned = None
        if arm == "all-ctl":                    # the calculated step can wake a section, and with it more controls
            first = json.loads((folder / "now-300/summary.json").read_text())
            planned = ctx.budget(pair, calculated_settings(first))
            need = pair_cost(planned)["most"]
            why = render_refusal(max(0, need - ledger.spent()), left(), f"{pair['id']} all-ctl") if left else None
            if why:
                raise Stop(why)
        n, before, ports, spent, started = measured(arm, arm_argv(ctx, pair, arm))
        summary = json.loads((folder / "match/summary.json").read_text())
        count = summary["command_accounting"]
        ledger.add(event="end", n=n, what=arm,
                   renders=count["outside_budget_renders"] + count.get("silence_check_renders", 0))
        rendered = ledger.spent() - spent
        entry = {"renders": rendered, "store_rows": store_rows(ledger.store)[0] - before[0],
                 "seconds": round(time.time() - started, 1), "ports_before": ports and ports[1]}
        if planned:
            entry["budget"] = {k: planned[k] for k in ("automatic_least", "automatic_most")}
        if ctx.ports:
            entry["ports_after"] = ctx.ports.read()[1]
            ctx.ports.renders += rendered
        keep(folder, arm)
        arms.update({"code": ctx.code, arm: entry})
        save(done, arms)
    return arms


# --- the smoke's checks (pure) -------------------------------------------------------------------------------------------

def coverage_rows(summary):
    """[(control, row)] whether the coverage is a mapping or a list of rows that name their path."""
    coverage = (summary.get("search") or {}).get("coverage") or {}
    return list(coverage.items()) if isinstance(coverage, dict) else [(r.get("path"), r) for r in coverage]


def snapshot_names(summary):
    """{n: the stage it follows} for the states `match` wrote as stage-n.json: 'stop after pass n'. There are fewer of
    them than stages (the screen, the output level and the re-rank have none), so only the snapshot's own word pairs them."""
    return {int(s["stop_after_pass"]): s["stage"] for s in summary["search"].get("snapshots") or []}


def arm_problems(summary, rows, controls=None, planned=None):
    """What is wrong with one arm's accounting and coverage; [] when nothing is. rows: the trials it added to the store.
    controls: every control's path, for the arm that reports its coverage. planned: the range `match` gave its budget."""
    search = summary["search"]
    counted = search["accounting"]
    spent = counted["renders"] + counted["cache_hits"]
    out = []
    if counted["renders"] != rows:
        out.append(f"it says {counted['renders']} renders and its store gained {rows}")
    if spent > search["budget"]:
        out.append(f"it spent {spent} of a budget of {search['budget']}")
    if planned and not planned["automatic_least"] <= search["budget"] <= planned["automatic_most"]:
        out.append(f"its budget of {search['budget']} is outside the {planned['automatic_least']} to "
                   f"{planned['automatic_most']} it was planned at")
    if controls is None:
        return out
    stages = search.get("stages") or []
    if not stages:
        out.append("it reports no stages")
    elif sum(s["renders"] for s in stages) != spent:
        out.append(f"its stages sum to {sum(s['renders'] for s in stages)}, not the {spent} it spent")
    unknown = set(snapshot_names(summary).values()) - {s.get("name") for s in stages}
    if unknown:
        out.append(f"its snapshots name no stage of it: {sorted(unknown)}")
    covered = [str(p).lstrip("/") for p, _ in coverage_rows(summary)]
    wanted = {c.lstrip("/") for c in controls}
    out += [f"{len(covered) - len(set(covered))} controls have two coverage rows"] * (len(covered) != len(set(covered)))
    if wanted - set(covered):
        out.append(f"{len(wanted - set(covered))} controls have no coverage row")
    if set(covered) - wanted:
        out.append(f"{len(set(covered) - wanted)} coverage rows name no control")
    words = {str(r.get("status")) for _, r in coverage_rows(summary)} - set(STATUSES)
    if words:
        out.append(f"coverage rows with a status that is not declared: {sorted(words)}")
    silent = [p for p, r in coverage_rows(summary)
              if r.get("status") in (NOT_TRIED, ECHO_NOT_FOUND) and not r.get("reason")]
    if silent:
        out.append(f"{len(silent)} controls were not tried, or not found, and no reason is given")
    return out


def status_counts(summary):
    """{status: rows}, and how many rows say neither kept nor refused (`kept` None: nothing there to keep)."""
    rows = [r for _, r in coverage_rows(summary)]
    counts = {s: sum(r.get("status") == s for r in rows) for s in STATUSES}
    return {**{s: n for s, n in counts.items() if n}, "kept": sum(r.get("kept") is True for r in rows),
            "neither": sum(r.get("kept") is None for r in rows)}


def all_controls():
    from match import space as space_module

    space = space_module.build(PACK)
    return [d.path for d in space.dimensions] + list(space.excluded)


def pair_problems(ctx, pair):
    folder = ctx.folder(pair)
    path = folder / "arms.json"
    arms = json.loads(path.read_text()) if path.exists() else {}
    out = []
    for arm in ARMS:
        if arm not in arms:
            out.append(f"{pair['id']} {arm}: not finished")
            continue
        summary = json.loads((folder / arm / "summary.json").read_text())
        out += [f"{pair['id']} {arm}: {p}" for p in arm_problems(
            summary, arms[arm]["store_rows"], all_controls() if arm == "all-ctl" else None, arms[arm].get("budget"))]
        if arm == "all-ctl":
            files, names = {stage_number(p) for p in stage_files(folder / arm)}, set(snapshot_names(summary))
            if not files or files != names:
                out.append(f"{pair['id']} {arm}: stage files {sorted(files)} and snapshots {sorted(names)} do not pair")
    return out


# --- the read ------------------------------------------------------------------------------------------------------------

def j0(target, render, di):
    """The board's judge with the board's options and lag 0, over the whole riff: two renders of one performance."""
    from analysis.aligned import aligned_distance
    from learn.phase2_set3 import LATENCY

    got = aligned_distance(target, render, di, lag=0, render_latency=LATENCY, start_s=0.0, end_s=None)
    return {"distance": got.distance, "tonal": got.tonal, "temporal": got.temporal, "reason": got.reason}


def read_presets(ctx, pair):
    """{name: preset file} to render: the target, the start, each arm's answer and all-ctl's state after each stage.
    A spec goes through apply_spec.py, so what is read is the preset a player would load."""
    folder = ctx.folder(pair)
    start = ctx.preset(pair["start"])
    out = {"target": ctx.preset(pair["target"]), "start": start}
    specs = {arm: folder / arm / "match-1.json" for arm in ARMS}
    specs.update({p.stem: p for p in stage_files(folder / "all-ctl")})
    for name, spec in specs.items():
        out[name] = folder / "presets" / f"{name}.xml"
        out[name].parent.mkdir(exist_ok=True)
        ctx.child([PLUGIN_ROOT / "scripts/apply_spec.py", "--template", start, "--spec", spec, "--out", out[name],
                   "--force"], folder / "presets.log")
    return out


def read_pair(ctx, pair, left=None):
    """Every preset of a pair through both read riffs, and J0 against the target -> read.json."""
    import numpy as np

    from _cli import renderer_paths
    from match.renderer import canonical_settings
    from match_preset import _renderer
    from render_paired_reference import _settings

    folder = ctx.folder(pair)
    arms = json.loads((folder / "arms.json").read_text())
    if same_code({pair["id"]: arms["code"]}, ctx.code):
        raise Stop(same_code({pair["id"]: arms["code"]}, ctx.code))
    path = folder / "read.json"
    if path.exists():
        return json.loads(path.read_text())
    ledger, presets = Ledger(folder), read_presets(ctx, pair)
    audio = folder / "read-audio"
    audio.mkdir(exist_ok=True)
    renderer = None
    try:
        ctx.ready(READ_SPECS * len(READ_RIFFS))
        renderer = _renderer(ctx.renderer, PACK)
        supported, rate = renderer_paths(renderer), renderer.metadata().sample_rate
        settings, same_as, values, left_out = {}, {}, {}, []
        for name, preset in presets.items():
            space, values[name] = preset_values(preset)
            chosen = _settings(space, values[name], supported)
            twin = next((n for n, s in settings.items() if canonical_settings(s) == canonical_settings(chosen)), None)
            if twin:                            # the same settings render the same samples
                same_as[name] = twin
            elif len(settings) == READ_SPECS:
                left_out.append(name)
            else:
                settings[name] = chosen
        judged, shas = {}, {}
        for r in READ_RIFFS:
            di, di_rate = riff(r)
            if di_rate != rate:
                raise Stop(f"the riff {r} is at {di_rate} Hz and the renderer at {rate}")
            got = {}
            for name, chosen in settings.items():
                kept = audio / f"{r}-{name}.npy"
                if not kept.exists():
                    why = used_up(left)
                    if why:
                        raise Stop(why)
                    n, checks = len(ledger.rows()), getattr(getattr(renderer, "inner", None), "check_renders", 0)
                    y = np.asarray(renderer.render(di, chosen).audio, np.float32)
                    checks = getattr(getattr(renderer, "inner", None), "check_renders", 0) - checks
                    ledger.add(event="render", n=n, what=f"{r} {name}", renders=1 + checks)
                    if ctx.ports:
                        ctx.ports.renders += 1 + checks
                    with kept.with_suffix(".tmp").open("wb") as handle:
                        np.save(handle, y)
                    kept.with_suffix(".tmp").replace(kept)
                got[name] = np.load(kept)
                shas[f"{r}-{name}"] = _sha(got[name].tobytes())
            judged[r] = {name: j0(got["target"], y, di) for name, y in got.items() if name != "target"}
            judged[r].update({name: judged[r][twin] for name, twin in same_as.items() if twin != "target"})
            for name, twin in same_as.items():
                if twin == "target":            # not judged against itself: nothing is left to hear
                    judged[r][name] = {"distance": 0.0, "tonal": 0.0, "temporal": 0.0, "reason": "the target's settings"}
    finally:
        if hasattr(renderer, "close"):
            renderer.close()
    summaries = {arm: json.loads((folder / arm / "summary.json").read_text()) for arm in ARMS}
    names = snapshot_names(summaries["all-ctl"])
    files = {stage_number(p): p.stem for p in stage_files(folder / "all-ctl")}
    changes = _rows(summaries["all-ctl"], "decisions")
    document = {
        "schema": "match-all-controls-read-1", "id": pair["id"], "amp": pair["amp"], "step": pair["step"],
        "code": ctx.code, "judged": judged, "score": pair_score(judged),
        "unscored": {f"{r} {n}": v["reason"] for r in READ_RIFFS for n, v in judged[r].items() if v["distance"] is None},
        "start_over_now": pair_score(judged, "start", "now-300"),
        "stages": [{"pass": n, "name": names[n], "score": None if f in left_out else pair_score(judged, f)}
                   for n, f in sorted(files.items())],
        "not_rendered": left_out, "same_sound_as": same_as, "render_sha256": shas,
        # The judge folds to mono: what it could not weigh here, and the search's own stereo term beside it.
        "mono_blind_moved": sorted(c for c in MONO_BLIND if _value(values["all-ctl"], c) != _value(values["now-300"], c)),
        "spatial": {"start": summaries["now-300"]["starting_point"]["objectives"].get("spatial"),
                    **{a: s["shortlist"][0]["objectives"].get("spatial") for a, s in summaries.items()}},
        "search_score": {a: s["shortlist"][0]["reference_level_score"] for a, s in summaries.items()},
        "changes": {"tried": len(changes), "kept": sum(d.get("kept") is True for d in changes)},
        "coverage": status_counts(summaries["all-ctl"]),
        "renders": ledger.spent(), "arms": arms}
    save(path, document)
    return document


def _rows(summary, name):
    rows = summary["search"].get(name) or []
    return [r for r in (rows.values() if isinstance(rows, dict) else rows) if isinstance(r, dict)]


def _value(values, control):
    module, key = control.split("/")
    return values.get((module, key))


def stage_table(reads):
    """'Stop after pass n' for each stage every pair has: its score against now-300. Not confirmed: chosen, if chosen, on
    the pairs that rejected the whole."""
    by_pair = [{(s["pass"], s["name"]): s["score"] for s in r["stages"]} for r in reads]
    out = []
    for n, name in sorted(set.intersection(*map(set, by_pair))) if by_pair else ():
        got = [stages[n, name] for stages in by_pair]
        if None in got or len(got) - 1 not in T_95:
            continue
        mean, low, high = interval(got)
        out.append({"stop_after": n, "name": name, "mean": mean, "interval_90": [low, high], "confirmed": False})
    return out


def public_row(read):
    """What may leave this machine about a pair: no preset name, setting or path."""
    return {"id": read["id"], "step": read["step"], "score": read["score"], "start_over_now": read["start_over_now"],
            "stages": [s["score"] for s in read["stages"]], "renders": read["renders"],
            "mono_blind_moved": len(read["mono_blind_moved"]), "spatial": read["spatial"],
            "changes": read["changes"], "coverage": read["coverage"], "unscored": len(read["unscored"]),
            "seconds": {a: read["arms"][a]["seconds"] for a in ARMS}}


# --- the commands --------------------------------------------------------------------------------------------------------

def do_draw(args):
    draw = make_draw(args.factory)
    write_once(args.out / "draw.json", draw)
    sha = _sha(canon(draw).encode())
    count = {s: len(pairs_of(draw, [s])) for s in (*STEPS, "spare")}
    print(f"pairs: {count}; presets per amp: {draw['presets']}; same sound left out: {draw['same_sound_left_out']}")
    print(f"pair list sha256 {sha}")


def do_cost(args):
    ctx = Context(args.out, args.factory)
    draw, _ = load_draw(ctx.out)
    for step in STEPS:
        for p in pairs_of(draw, [step]):
            c = pair_cost(ctx.budget(p))
            print(f"  {p['id']}: about {c['expected']}, at most {c['most']}")
        c = steps_cost(ctx, draw, [step])
        print(f"{step}: about {c['expected']} renders, at most {c['most']}")
    c = steps_cost(ctx, draw, STEPS[:2])
    print(f"smoke and read with the {USED_BEFORE} used before them: about {USED_BEFORE + c['expected']}, at most "
          f"{USED_BEFORE + c['most']}, of {RENDER_TOTAL}. The extension is on top.")


def _sealed(ctx):
    draw, sha = load_draw(ctx.out)
    why = seal_refusal(sha)
    if why:
        raise Stop(why)
    return draw, sha


def extension_refusal(agreed, results):
    if not agreed:
        return (f"six more pairs cost renders on top of the {RENDER_TOTAL} and need the user's own yes: "
                f"--user-agreed-to-six-more says it was given")
    if ((results or {}).get("outcome") or {}).get("code") != "MXC-six-more":
        return "six more pairs run only when the rule at 6 pairs says MXC-six-more"
    return None


def smoke_unread(results):
    """The stop between the two parts: the read starts only after the smoke's own reading is there to look at."""
    if ((results or {}).get("pairs") or 0) < 3:
        return "the smoke has not been read: `read` first, look at it, then this step"
    return None


def six_more_text(outcome, cost, spent):
    """What the user is asked when six pairs do not settle it: the result, the cost, what six more could still show (pure)."""
    mean, high = outcome["mean"], outcome["interval_90"][1]
    now = high - mean
    then = now / T_95[5] * math.sqrt(6) * T_95[11] / math.sqrt(12)
    return [
        "MXC-six-more stops here. Six more pairs need the user's own yes.",
        f"  Result: {mean:+.3f} by the score, 90% interval [{outcome['interval_90'][0]:+.3f}, {high:+.3f}]; closer "
        f"{outcome['closer']}, tie {outcome['tie']}, further {outcome['further']}. Not heard.",
        f"  Cost: about {cost['expected']} renders and at most {cost['most']}, on top of the {spent} used of {RENDER_TOTAL}.",
        f"  What six more could show: with the same spread the interval narrows from +-{now:.3f} to about +-{then:.3f}. It "
        f"ships as level by the score if the six new pairs average under {2 * NOT_AS_IS - mean:+.3f} and the interval of all "
        f"12 is not wholly above 0; otherwise not as is. They cannot confirm a 'stop after pass n'."]


def finished(ctx, pair):
    path = ctx.folder(pair) / "arms.json"
    return path.exists() and set(ARMS) <= set(json.loads(path.read_text()))


def do_run(args):
    ctx = Context(args.out, args.factory)
    draw, _ = _sealed(ctx)
    pairs = pairs_of(draw, [args.step])
    earlier = pairs_of(draw, STEPS[:STEPS.index(args.step)])
    problems = [p for pair in earlier for p in pair_problems(ctx, pair)]
    if problems:
        raise Stop("an earlier step failed its checks:\n  " + "\n  ".join(problems))
    ids = {p["id"]: json.loads((ctx.folder(p) / "arms.json").read_text())["code"] for p in earlier}
    why = same_code(ids, ctx.code)
    results = ctx.out / "results.json"
    results = json.loads(results.read_text()) if results.exists() else None
    if args.step == "read":
        why = why or smoke_unread(results)
    if args.step == "extension":
        why = why or extension_refusal(args.user_agreed, results)
    if why:
        raise Stop(why)
    left = renders_left(ctx, draw, args.step)
    for pair in pairs:
        if not finished(ctx, pair):
            need = max(0, pair_cost(ctx.budget(pair))["most"] - Ledger(ctx.folder(pair)).spent())
            kept_back = unread(ctx, draw, ["extension"] if args.step == "extension" else STEPS[:2])
            why = render_refusal(need, left() - kept_back, pair["id"])
            if why:
                raise Stop(why)
        arms = run_pair(ctx, pair, left)
        print(f"{pair['id']}: " + "; ".join(f"{a} {arms[a]['renders']} renders in {arms[a]['seconds']:.0f} s" for a in ARMS),
              flush=True)
        problems = pair_problems(ctx, pair)
        if problems:
            raise Stop("the checks failed, so nothing more runs:\n  " + "\n  ".join(problems))
    print(f"{args.step}: {spent_on(ctx, draw, [args.step])} renders, {left()} left; every check passed. Stop here and read.")


def results_of(reads, sha, code):
    """The result document of the pairs read so far; the rule only at 6 and 12."""
    scores = {r["id"]: r["score"] for r in reads}
    doc = {"schema": "match-all-controls-results-1", "draw_sha256": sha, "code": code, "pairs": len(reads),
           "by": "the score (J0), not heard; not a board read", "outcome": None, "stop_after": [],
           "synthetic_beside": SYNTHETIC,
           "judge_cannot_hear": list(MONO_BLIND), "public": [public_row(r) for r in reads]}
    if len(reads) in (6, 12):
        doc["outcome"] = outcome(scores)
        if doc["outcome"]["ship"] is not True:
            doc["stop_after"] = stage_table(reads)
    return doc


def do_read(args):
    ctx = Context(args.out, args.factory)
    draw, sha = _sealed(ctx)
    path = ctx.out / "results.json"
    before = json.loads(path.read_text()) if path.exists() else None
    steps = STEPS if args.user_agreed else STEPS[:2]
    ready = [s for s in steps if all(finished(ctx, p) for p in pairs_of(draw, [s]))]
    if not ready:
        raise Stop("no step has finished: run the smoke first")
    pairs = pairs_of(draw, ready)
    problems = [p for pair in pairs for p in pair_problems(ctx, pair)]
    if problems:
        raise Stop("the checks failed, so nothing is read:\n  " + "\n  ".join(problems))
    left = {s: renders_left(ctx, draw, s) for s in ready}
    reads = [read_pair(ctx, pair, left[pair["step"]]) for pair in pairs]
    doc = results_of(reads, sha, ctx.code)
    if before and before["outcome"] and before["pairs"] == doc["pairs"] and before["outcome"] != doc["outcome"]:
        raise Stop("the same pairs now give another outcome: stop and ask")
    save(path, doc)
    save(ctx.out / f"results-{len(reads)}.json", doc)       # the 6-pair reading stays when 12 are read
    for r in reads:
        score = "unscored" if r["score"] is None else f"{r['score']:+.3f}"
        print(f"{r['id']:8} ln(all-ctl / now-300) {score}  renders {r['renders']}  stereo-only controls moved "
              f"{len(r['mono_blind_moved'])}  spatial {r['spatial']}")
        for what, why in r["unscored"].items():
            print(f"         {what}: unscored, {why}")
    if doc["outcome"] is None:
        print(f"{len(reads)} pairs: the rule needs 6. Stop here before the next step.")
        return
    o = doc["outcome"]
    if o["code"] != "MXC-unscored":
        print(f"mean {o['mean']:+.3f}, 90% interval [{o['interval_90'][0]:+.3f}, {o['interval_90'][1]:+.3f}]; closer "
              f"{o['closer']}, tie {o['tie']}, further {o['further']}; further by {FURTHER:.2f} or more: "
              f"{len(o['further_by_0.10'])}")
    print(f"{o['code']}: {o['says']}")
    print(f"Beside it, the synthetic chain: {SYNTHETIC['mean']:+.3f} [{SYNTHETIC['interval_90'][0]:+.2f}, "
          f"{SYNTHETIC['interval_90'][1]:+.2f}], {SYNTHETIC['cases']} cases, {SYNTHETIC['says']}.")
    for s in doc["stop_after"]:
        print(f"  stop after pass {s['stop_after']} ({s['name']}): {s['mean']:+.3f} "
              f"[{s['interval_90'][0]:+.3f}, {s['interval_90'][1]:+.3f}], not confirmed")
    print("The judge folds to mono: it cannot weigh " + ", ".join(MONO_BLIND) + ".")
    if o["code"] == "MXC-six-more":
        print("\n".join(six_more_text(o, steps_cost(ctx, draw, ["extension"]),
                                      USED_BEFORE + spent_on(ctx, draw, STEPS[:2]))))


# --- the listening page (zero renders) -----------------------------------------------------------------------------------

def page_pairs(reads):
    """The pairs worth a card: 0.10 or more apart either way, the largest first, six at most (pure)."""
    apart = [r for r in reads if r["score"] is not None and abs(_tidy(r["score"])) >= APART]
    return sorted(apart, key=lambda r: (-abs(r["score"]), r["id"]))[:MAX_CARDS]


def card_riff(read):
    """The read riff the two answers differ more on."""
    j = read["judged"]
    return max(READ_RIFFS, key=lambda r: abs(log_ratio(j[r]["all-ctl"]["distance"], j[r]["now-300"]["distance"])))


def page_letters(ids, seed=PAGE_SEED):
    """{pair: {"A": arm, "B": arm}}: all-ctl is A on half of the cards, drawn."""
    rng = random.Random(seed)
    first = set(rng.sample(sorted(ids), len(ids) // 2 + (rng.random() < 0.5 if len(ids) % 2 else 0)))
    return {i: dict(zip("AB", ("all-ctl", "now-300") if i in first else ("now-300", "all-ctl"))) for i in ids}


PAGE_INTRO = (
    "<h1>Which one sounds most like the Target?</h1>\n"
    '<p class="intro">{count} cards of about 10 seconds, guitar only, looping. <b>Target</b> is a known tone. A and B are two '
    "attempts to copy it, playing the very same performance. <b>Dry guitar</b> is that performance with no amp. Everything "
    "switches instantly at the same moment: tap a button, or press R, A or B; Space stops. All clips are set to the same "
    "loudness. <b>Headphones, please.</b></p>\n"
    '<p class="intro">Both attempts were made from the first 4 seconds of another guitar part, which is not on this page.</p>\n'
    '<p class="intro">For each card, rank the letters: 1 is closest to the Target. Give them the same rank if you can\'t '
    "tell them apart. Which is which is hidden and shuffled per card. {save}</p>\n{device}\n"
    '<p class="intro" id="loader"></p>')
PAGE_CARD = (("<h3>Recording ", "<h3>Tone "), ("Record (R)</button>", "Target (R)</button>"),
             ("1 closest to the Record", "1 closest to the Target"),
             ("How close is each one to the Record?", "How close is each one to the Target?"),
             ('<button type="button" class="stop"',
              '<button type="button" class="src" data-k="di" aria-pressed="false">Dry guitar</button>'
              '<button type="button" class="stop"'))
PAGE_PLAYER = (('const NAMES = {ref: "the Song",', 'const NAMES = {di: "the dry guitar", ref: "the Target",'),
               ('return ["ref"].concat(it.dataset.letters.split(""))', 'return ["ref", "di"].concat(it.dataset.letters.split(""))'))


def page_parts(items):
    """(head, cards, player): the regular card layout (learn/ladder_ear.py through learn/board_page.py), one button added."""
    from learn import board_page as BP
    from learn import ladder_ear as LE

    cards = LE.cards_html(items, len(items))
    for old, new in PAGE_CARD:
        if cards.count(old) != len(items):
            raise Stop(f"the regular card changed: {old!r}")
        cards = cards.replace(old, new)
    head = PAGE_INTRO.format(count=len(items), save=BP.SAVE_LINE, device=BP.device_html())
    return head, cards, BP._edit(BP.read_js(), PAGE_PLAYER, "the board page's player")


def build_page(ctx, reads, names=()):
    """The page and its private key, from renders the read kept. names: preset names no page may show."""
    import numpy as np

    from learn import board_page as BP

    chosen = page_pairs(reads)
    if not chosen:
        return None
    if (ctx.out / "page").exists():
        raise Stop(f"{ctx.out / 'page'} exists: a page is built once")
    letters = page_letters([r["id"] for r in chosen])
    order = random.Random(PAGE_SEED + 1).sample(chosen, len(chosen))
    items, clips, key = [], {}, []
    for n, r in enumerate(order, 1):
        cid, riff_name = _sha(f"{PAGE_SEED}:{r['id']}".encode())[:8], card_riff(r)
        items.append({"id": cid, "n": n, "letters": {k: [v] for k, v in letters[r["id"]].items()}})
        key.append({"card": n, "id": cid, "pair": r["id"], "riff": riff_name, "letters": letters[r["id"]],
                    "score": r["score"]})

        def clip(name):
            at = ctx.folder(r) / "read-audio" / f"{riff_name}-{r['same_sound_as'].get(name, name)}.npy"
            y = np.load(at).astype(np.float64)
            return y.mean(axis=1) if y.ndim == 2 else y

        group = {"ref": clip("target"), "di": riff(riff_name)[0], **{k: clip(v) for k, v in letters[r["id"]].items()}}
        levelled, _, _, off = BP.level_group(group)
        if off:
            raise Stop(f"card {n}: {off} are off the Target's loudness after levelling")
        clips.update({f"{cid}-{k}": y for k, y in levelled.items()})
    head, cards, js = page_parts(items)
    got = BP.write_pages(ctx.out / "page", head, cards, items, clips, js, "Tone Check",
                         {*ARMS, "match", "factory", "J0", *names})
    text = json.dumps({"schema": "match-all-controls-page-1", "build": got["build"], "cards": key}, indent=1) + "\n"
    (ctx.out / "page-key.json").write_text(text)
    return {"cards": len(items), "build": got["build"], "key_sha256": _sha(text.encode())}


def do_page(args):
    ctx = Context(args.out, args.factory)
    draw, _ = _sealed(ctx)
    results = ctx.out / "results.json"
    code = ((json.loads(results.read_text()) if results.exists() else {}).get("outcome") or {}).get("code")
    if code in (None, "MXC-six-more", "MXC-unscored"):
        raise Stop("the read is not decided yet, so there is no page")
    pairs = [p for p in pairs_of(draw, STEPS) if (ctx.folder(p) / "read.json").exists()]
    names = {pathlib.Path(p[side]["name"]).stem for p in pairs for side in ("target", "start")}
    got = build_page(ctx, [json.loads((ctx.folder(p) / "read.json").read_text()) for p in pairs], names)
    print("no pair is 0.10 or more apart: no sitting, the result stays by the score" if got is None else
          f"{got['cards']} cards, build {got['build']}, key sha256 {got['key_sha256']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = ap.add_subparsers(dest="command", required=True)
    for name, do in (("draw", do_draw), ("cost", do_cost), ("run", do_run), ("read", do_read), ("page", do_page)):
        sub = commands.add_parser(name)
        sub.set_defaults(do=do)
        sub.add_argument("--out", type=lambda s: pathlib.Path(s).expanduser().resolve(), required=True)
        sub.add_argument("--factory", type=pathlib.Path, default=FACTORY)
        if name == "run":
            sub.add_argument("--step", choices=STEPS, required=True)
        if name in ("run", "read"):
            sub.add_argument("--user-agreed-to-six-more", dest="user_agreed", action="store_true",
                             help=f"the extension's 6 pairs too: only with the user's own yes, on top of the {RENDER_TOTAL}")
    args = ap.parse_args()
    if args.out.is_relative_to(PLUGIN_ROOT):
        raise Stop("--out must be outside the repository: it holds preset names and settings")
    args.out.mkdir(parents=True, exist_ok=True)
    with on_stop_signals(interrupted), (args.out / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("another run of this script holds this folder") from None
        args.do(args)


if __name__ == "__main__":
    from _cli import guarded

    guarded(main)
