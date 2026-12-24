"""Tone King Imperial MKII X's renderer for learn, and Phase A1's check of it (unit U1 of the tk-groundwork plan; every rule,
table, schema and signature is learn/board_tk.py's, named `T` here).

    $MAIN -m learn.tk_render recipe             # opens the plugin once, no render; writes recipe-3.json, prints its sha256.
                                                # It hashes this code (CODE): run it after the last merge that edits it
    $MAIN -m learn.tk_render factory            # reads X's factory presets; writes factory.json, prints its sha256
    $MAIN -m learn.tk_render check [--rerun]    # A1 (TKR): about 140 renders, only once its seals are on main
    $MAIN -m learn.tk_render check --recheck    # A1 once more, on the offline server; prints what Phase B waits for

**The server is Tone King's own** (`SERVER`; its header explains it). A new instance's start, a change of the amp's channel and
switching the post-FX section off each make X mute itself until its main thread has finished. The server tells the plugin that it
renders offline, before it allocates, so the plugin finishes inside its own render calls: one state write, no repeats, no
main-loop turns, no waits (2026-12-24; the ledger's phase_board_tk_amend_7). Morgan's bounded server does not, and is not
edited: Morgan's sealed render path holds its hash. No Tone King render may go through it.

**Not ready is not silent** (SILENCE_RULE). The server renders only once the plugin has sounded on a quiet tone. If it never does, that
is the plugin's or the server's fault, whatever the settings: `board_tk.NotReady`. A render that then is exact zeros is the settings' own
silence.

**A render.** `TkRenderer` holds one isolating process of that server. Each
render, the priming one too, sends all 97 controls in X's own keys, whatever state the plugin starts in, plays 1.5 s of
silence first and cuts it off, and returns the two channels' mean. The manifest's other 14 keys (board_tk's NEVER: the name,
two IR file paths, 11 the pack marks read-only) are not sent and stay as the plugin starts; `unsent` names them, and A1's
record and log list them, with the values the plugin starts them at (`starting_values`).

**What the orchestrator sees before A2** (`before_a2`, beside the TKR cell, never deciding it): an output gain that did not
move the level as asked (or was not measured), and a key that leaves the space, its move having left the score against the
recording where it was, although it changed the sound (`apart`), each "orchestrator: hold A2" (`hold_a2`: A2 refuses until it
is recorded as seen); the HF compensation, not tested with the attenuation on; and the keys that went silent when moved.

**Never run a separation beside A1.** The separation jobs' own check for renders (local_objective.RENDERS) does not know this
command, so they would not wait for it. A1 waits for a separation that already runs; whoever launches A1 keeps new ones off
until it ends (the orchestrator, with the ML session).

**The seals.** Each command prints its file's sha256 under the field board_tk.SEAL_FIELDS gives it in the ledger.

Standard library at import (CI has no numpy). Tests: tests/test_tk_render.py (stand-ins, zero renders).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import html
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk as T  # noqa: E402

SR = 48000
FACTORY_FOLDERS = ("Neural DSP", "Artists")        # MIC_RULE's two folders; User is never opened
DEFAULT = "Default"
_, SEAL_FACTORY = T.SEAL_FIELDS[T.KEY_RECIPE]
(SEAL_RECIPE,) = T.SEAL_FIELDS[T.KEY_RECIPE_3]
SEALED_IN = {"recipe": T.KEY_RECIPE_3, "factory": T.KEY_RECIPE}    # the two earlier recipes' hashes stay in their keys, unused
SERVER = PLUGIN_ROOT / "learn" / "au_render_server_offline.swift"
NOT_READY = "render failed: NOT READY"             # SERVER's error, as AudioUnitRenderer hands it on: the plugin never sounded
LEAD_ZEROS = 1280                                  # the exact zeros every render of SERVER starts with (measured 2026-12-24)
*_, SEAL_A1 = T.SEAL_FIELDS[T.KEY_CHECK]
ZERO_RUN = SR // 100                               # 10 ms: masx-only-plan's tk-arms bound on leading zeros
GATE_CLEAR_DB = 6.0                                # this far over the threshold, the input has opened the gate
IMPULSE_S, IMPULSE_AT, IMPULSE_WITHIN = 1.0, 0.5, 0.1    # the latency's input, the impulse's place, where its answer may start
IMPULSE_CLEAR, ARRIVAL_SHARE = 10.0, 0.1           # peak over the noise before it; the arrival's share of the peak
NULL_FLOOR_DB = -300.0                             # `db` of two bit-identical renders (JSON holds no -inf)
HF_COMP = T.group_keys("amp, both channels")[1]
GAIN_STEP_DB, GAIN_NEAR_DB = -6.0, 0.5             # A1's output gain reading: the step asked for, how near the level must come
PROBE_TIMEOUT_S = 120.0                            # renderer_au.REPLY_TIMEOUT_S: the plugin's own start
LOG_TAIL = 1500                                    # the characters of a server's log that a failure keeps
CODE = ("match/renderer_au.py", "packs/layout.py", "learn/tk_render.py")   # what else turns settings into a render
STATE_STARTS = dict(zip(T.TKR_STATES, (("clean", "rhythm"), ("crunch", "rhythm"), ("crunch", "lead"))))


def _sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _stop(why):
    if why:
        raise SystemExit(why)


def _write_once(path, rec, name):
    """The record in place, whole or not at all, never over another one."""
    _stop("; ".join(T.record_problems(name, rec)))
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(rec, indent=1, allow_nan=False) + "\n")
    try:
        os.link(tmp, path)
    except FileExistsError:
        raise SystemExit(f"{path.name} is written once") from None
    finally:
        tmp.unlink()
    return rec


def _sealed(name, field, data, entry):
    """The stored record and its sha256, its file the one its key (SEALED_IN) sealed under `field`."""
    path = T.path_of(name, data)
    if not path.exists():
        raise SystemExit(f"there is no {path.name}")
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    entry, key = T.board_entry() if entry is None else entry, SEALED_IN[name]
    if sha != ((entry or {}).get(key) or {}).get(field):
        raise SystemExit(f"{path.name} is not the one {key} sealed ({field})")
    return json.loads(raw), sha


# --- the presets -----------------------------------------------------------------------------------------------------------

def _pack():
    from packs.loader import load_pack

    return load_pack(T.PACK)


def _controls():
    """The keys a settings dict holds: every manifest key that is not NEVER."""
    return {k for g in T.GROUPS if g[1] != T.NEVER for k in g[2]}


def _whole(settings, what):
    off = sorted(_controls() ^ set(settings))
    if off:
        raise ValueError(f"{what}: not a whole preset, {len(off)} keys missing or unknown: {', '.join(off[:5])}")


def factory_root(root=None):
    """X's preset folder."""
    if root is not None:
        return pathlib.Path(root)
    from learn import morgan_edition as ME

    return ME.PRESETS_ROOT / _pack().display_name


def _parsed(path):
    """(the structured preset, {"module/key": stored} in the pack's names, tags dropped) of an X file."""
    from format.parser import parse_file
    from format.structured import build
    from packs import layout
    from packs.loader import detect_pack

    preset, pack = build(parse_file(str(path))), _pack()
    if getattr(detect_pack(preset.file_header), "pack_id", None) != T.PACK:
        raise SystemExit(f"{pathlib.Path(path).name} is not a {pack.display_name} preset")
    return preset, dict(layout.canonical_items(pack, [(layout.path_of(*k), p.value) for k, p in preset.by_path.items()]))


def read_preset(path):
    """-> S of an X preset file, NEVER keys left out; a file without every other key is refused."""
    _, got = _parsed(path)
    out = {k: v for k, v in got.items() if k not in T.keys_of(T.NEVER)}
    try:
        _whole(out, pathlib.Path(path).name)
    except ValueError as e:
        raise SystemExit(str(e)) from None
    return out


def write_preset(settings, out, name, template):
    """S onto a copy of `template` (an X file), its stored name `name`. -> the file's sha256. Parsed back equal to S before
    it is put in place; never over another file. A name X would not accept is refused, not changed."""
    from format.structured import set_parameter
    from format.writer import write_file
    from packs import preset_names

    out = pathlib.Path(out)
    why = preset_names.problems(name, _pack().preset_name_rule)
    if why:
        raise SystemExit(f"{name!r} is no preset name on X: {'; '.join(why)}")
    if out.exists():
        raise SystemExit(f"{out.name} exists: never overwritten")
    _whole(settings, name)
    preset, held = _parsed(template)
    missing = sorted(set(settings) - set(held))
    if missing:
        raise SystemExit(f"the template has no {', '.join(missing[:5])}")
    for k, v in settings.items():
        set_parameter(preset, *k.rsplit("/", 1), str(v))
    set_parameter(preset, "", "name", name)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.name}.{os.getpid()}.tmp")
    try:
        write_file(str(tmp), preset.tokens)
        if read_preset(tmp) != {k: str(v) for k, v in settings.items()} or _parsed(tmp)[1].get("/name") != name:
            raise SystemExit(f"{out.name} does not parse back to its settings")
        os.link(tmp, out)
    except FileExistsError:
        raise SystemExit(f"{out.name} exists: never overwritten") from None
    finally:
        tmp.unlink(missing_ok=True)
    return _sha(out)


def factory_doc(root=None):
    """-> the factory record from X's preset folder: the two factory folders and Default.xml, read only. `left_out`: how
    many of the pack's mics (the custom-IR slot aside) the short list leaves."""
    root = factory_root(root)
    paths = [root / f"{DEFAULT}.xml"] + sorted(p for d in FACTORY_FOLDERS for p in (root / d).rglob("*.xml"))
    if len(paths) < 2 or not paths[0].exists():
        raise SystemExit("X's factory presets are not installed")
    presets = [read_preset(p) for p in paths]
    lists = {s: T.mic_short_list(presets, s) for s in T.MIC_KEYS}
    mics = {s: set(_pack().parameters[k].members) - {T.CUSTOM_IR} for s, k in T.MIC_KEYS.items()}
    return {"schema": T.SCHEMAS["factory"][0], "files": {p.relative_to(root).as_posix(): _sha(p) for p in paths},
            "lists": lists, "left_out": {s: len(mics[s] - set(lists[s])) for s in lists},
            "neutral": T.neutral_of(presets[0])}


def write_factory(data=None, root=None):
    """-> `factory_doc`'s record, written once."""
    T.require_phase("C0")
    return _write_once(T.path_of("factory", data), factory_doc(root), "factory")


def load_factory(data=None, entry=None):
    """-> the stored factory record, the one KEY_RECIPE sealed."""
    return _sealed("factory", SEAL_FACTORY, data, entry)[0]


def factory_start(cls, channel, root=None):
    """-> (`start_name`'s name, its settings as stored)."""
    name = T.start_name(cls, channel)
    return name, read_preset(factory_root(root) / f"{name}.xml")


# --- the table's rules, for X ----------------------------------------------------------------------------------------------

def step_dims(step, x, factory, dropped=()):
    """-> [knob_ceiling.Dim] of board_tk.space for X `x`."""
    from learn import scratch_search as SS

    return [SS.dim_of(d) for d in T.space(step, T.to_s(x), factory["lists"], dropped)]


def make_canon(factory):
    """-> canon(X) -> X."""
    return lambda x: T.to_x(T.canon(T.to_s(x), factory["neutral"]))


def choose_start(settings, factory):
    """-> board_tk.choose_start's answer, the start as X."""
    form, start, changes = T.choose_start(settings, factory["neutral"])
    return form, None if start is None else T.to_x(start), changes


# --- the renderer ----------------------------------------------------------------------------------------------------------

def edits_of(x):
    """(Pure.) The edits of X `x`: every control, sorted by key, whatever the plugin starts with. The order changes nothing: the
    server writes them all into one copy of the starting state, which the plugin then loads whole; it is fixed so that equal
    settings give equal commands. A settings dict that is not a whole preset is refused."""
    _whole(T.to_s(x), "a render's settings")
    return [[m, k, str(v)] for (m, k), v in sorted(x.items())]


def unsent(params=None):
    """The manifest keys no render sends, with why: {key: text}. A control the pack can write that is neither the name nor a
    file path must be sent: one that is not stops everything. params: the pack's (a test's own)."""
    params = _pack().parameters if params is None else params
    out = {}
    for key in sorted(set(params) - _controls()):
        spec = params[key]
        if spec.writable and spec.kind not in ("string", "path"):
            raise SystemExit(f"{key} is a control that no render sends: board_tk's table has no place for it")
        out[key] = ("read-only in the pack. " + (spec.note or "")).strip() if not spec.writable else {
            "string": "the preset's name", "path": "an IR file, never played: the custom-IR mic slot is refused"}[spec.kind]
    return out


def sounds_from(di32, settings):
    """The sample from which the plugin must be sounding, or None when the settings can keep it quiet: the input's first
    nonzero sample; with the gate on, the end of the first 10 ms the input spends GATE_CLEAR_DB over the threshold
    (an input gain below 0 counted, one above it not)."""
    import numpy as np

    di = np.abs(np.asarray(di32, np.float64))
    if not T.is_on(settings, T.GATE[0]):
        return int(np.argmax(di > 0)) if di.any() else None
    n = len(di) // ZERO_RUN
    rms = np.sqrt(np.mean(np.square(di[:n * ZERO_RUN].reshape(n, ZERO_RUN)), axis=1)) if n else np.zeros(0)
    over = float(settings[T.GATE[1]]) + GATE_CLEAR_DB - min(float(settings["parameters/inputGain"]), 0.0)
    loud = np.flatnonzero(rms > 10 ** (over / 20))
    return None if not len(loud) else int(loud[0] + 1) * ZERO_RUN


def muted_until(di32, y, settings):
    """The render's first nonzero sample when it comes more than ZERO_RUN after `sounds_from`: the plugin was still muted
    past the pre-roll. Else None (a wholly silent render is SILENCE_RULE's)."""
    import numpy as np

    due, live = sounds_from(di32, settings), np.flatnonzero(y)
    return int(live[0]) if due is not None and len(live) and live[0] > due + ZERO_RUN else None


def _au_class():
    """`AudioUnitRenderer` with X's stored strings sent as they are and few DI files kept (knob_ceiling's two changes)."""
    from learn import knob_ceiling as K
    from match.renderer_au import AudioUnitError, AudioUnitRenderer

    class _R(AudioUnitRenderer):
        def _state_command(self, settings):
            if not self._xml_state:
                raise AudioUnitError("the plugin's state is not XML: the server would ignore every edit")
            return {"edits": [{"module": m, "key": k, "value": v} for m, k, v in settings["edits"]]}

        def _di_file(self, di):
            path = super()._di_file(di)
            K.keep_recent_dis(self._di_files, path)
            return path

    return _R


@contextlib.contextmanager
def _server_said(au):
    """A RuntimeError raised inside keeps its type and gains the last lines of the server's log, which `close` deletes."""
    try:
        yield
    except RuntimeError as e:
        try:
            said = (au._workdir / "server.log").read_text(errors="replace").strip()[-LOG_TAIL:]
        except (AttributeError, OSError):          # no server was started
            said = ""
        if not said:
            raise
        raise type(e)(f"{e}\nThe end of server.log: {said}") from e


def held_in(blob, keys):
    """(Pure.) The values a plugin's state holds for `keys`, found as the server finds what it edits: {key: text, or None for
    one that is not there}. A key without a module that the first element lacks is looked for in the whole document."""
    at = blob.find(b"<?xml")
    if at < 0:
        raise ValueError("the plugin's state is not XML")
    doc, out = blob[at:].rstrip(b"\0").decode("utf-8", "replace"), {}
    for full in keys:
        module, key = full.rsplit("/", 1)
        tag = re.search(rf"<{re.escape(module)}(?=[\s/>])[^>]*>" if module else r"<[A-Za-z_][^>]*>", doc)
        value = rf'(?<=\s){re.escape(key)}="([^"]*)"'
        got = re.search(value, tag.group()) if tag else None
        got = got or (None if module else re.search(value, doc))
        out[full] = html.unescape(got.group(1)) if got else None
    return out


def starting_values(keys):
    """-> ({key: what the plugin starts it at}, None), or ({}, why it could not be read): `au_probe dumpraw`'s state, no
    render. It opens the plugin in a process of its own, so only inside a render slot; that process may crash or hang (it is
    then stopped), which is no fault of A1's."""
    from match.renderer_au import PROBE_SOURCE

    au = _au_class()(T.PACK)
    try:
        binary, prefix, triple = au._workdir / "au_probe", au._workdir / "base", au._au_triple()
        au._compile(PROBE_SOURCE, binary)
        done = subprocess.run([str(binary), triple["type"], triple["subtype"], triple["manufacturer"], "dumpraw", str(prefix)],
                              capture_output=True, text=True, errors="replace", timeout=PROBE_TIMEOUT_S)
        if done.returncode:
            raise RuntimeError(f"au_probe ended with status {done.returncode}: {done.stderr.strip()[-LOG_TAIL:]}")
        return held_in(prefix.with_suffix(".jucePluginState.bin").read_bytes(), keys), None
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
        return {}, f"{type(e).__name__}: {e}"
    finally:
        au.close()


def build_server(directory):
    """Compiles Tone King's own server (SERVER) into `directory` -> the binary."""
    from match.renderer_au import AudioUnitError

    if str(PLUGIN_ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))
    from _swift import compile_swift

    output = pathlib.Path(directory) / SERVER.stem
    built, error = compile_swift(SERVER, output)
    if built is None or built.returncode != 0:
        raise AudioUnitError(f"could not build {SERVER.name}:\n{error}")
    return output


class TkRenderer:
    """One reused, isolating process of Tone King X. binary: a server already built; its source is then unknown, so
    `check_recipe` refuses it."""

    def __init__(self, binary=None, preroll_s=T.PREROLL_S):
        self.preroll_s, self.renders, self._heard_in = float(preroll_s), 0, None
        if round(self.preroll_s * SR) < LEAD_ZEROS:
            raise ValueError(f"a pre-roll of {self.preroll_s:g} s: every render starts with {LEAD_ZEROS} zero samples, which must fall inside it")
        self.server_sha256 = _sha(SERVER) if binary is None else None
        self._bin_dir = None
        try:
            if binary is None:
                self._bin_dir = pathlib.Path(tempfile.mkdtemp(prefix="au-offline-tkx-"))
                binary = build_server(self._bin_dir)
            self.r = _au_class()(T.PACK, process_policy="reuse", isolate=True, binary=binary)
        except BaseException:
            self._drop_binary()
            raise

    def _drop_binary(self):
        if self._bin_dir is not None:
            shutil.rmtree(self._bin_dir, ignore_errors=True)
            self._bin_dir = None

    def render(self, di32, select, x):
        edits = edits_of(x)
        self.renders += 1
        try:
            with _server_said(self.r):
                return self._played(di32, edits, T.to_s(x))
        except RuntimeError as e:
            if NOT_READY not in str(e):
                raise
            raise T.NotReady(f"the plugin or its server failed, whatever the settings: {e}") from e

    def memory_mb(self):
        """The plugin process's memory now, or None: it cannot be read, or there is no process."""
        pid = getattr(self.r._process, "pid", None)
        try:
            return int(subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout) / 1024 if pid else None
        except (OSError, ValueError):
            return None

    def _played(self, di32, edits, settings):
        import numpy as np

        pre = round(self.preroll_s * SR)
        audio = self.r.render(np.concatenate([np.zeros(pre, np.float32), np.asarray(di32, np.float32)]), {"edits": edits}).audio
        y = np.asarray(audio, np.float64)
        y = (y.mean(axis=1) if y.ndim == 2 else y)[pre:]
        if len(y) != len(di32):
            raise RuntimeError(f"the render holds {len(y)} samples past the pre-roll, the input {len(di32)}")
        first, self._heard_in = self.r._process is not self._heard_in, self.r._process
        T.heard(di32, y, first)
        late = muted_until(di32, y, settings)
        if late is not None:
            raise RuntimeError(f"exact zeros until {1000 * late / SR:.0f} ms past the pre-roll: the plugin was still muted")
        return y

    def close(self):
        try:
            self.r.close()
        finally:
            self._drop_binary()


def open_session(make, di32, prime, mode="reuse"):
    """-> board_tk.Session, as it is."""
    return T.Session(make, di32, prime, mode)


# --- the recipe ------------------------------------------------------------------------------------------------------------

def recipe_of(rr):
    """The recipe record a renderer renders by (starts its process for the plugin's version; no render)."""
    from learn import confirm_run as CR

    pack, triple = _pack(), rr.r._au_triple()
    own = all(triple.get(k) == pack.audio_unit[k] for k in ("type", "subtype", "manufacturer"))
    with _server_said(rr.r):
        version = rr.r.metadata().plugin_version
    return {"schema": T.SCHEMAS["recipe"][0],
            "bundle": f"{pack.display_name}.component" if own else " ".join(str(v) for v in triple.values()),
            "plugin_version": version, "server_sha256": getattr(rr, "server_sha256", None),
            "isolate": rr.r.isolate is True, "preroll_s": getattr(rr, "preroll_s", None), "average_sha256": _sha(CR.AVERAGE),
            "code_sha256": {f: _sha(PLUGIN_ROOT / f) for f in CODE}}


def recipe_refusal(recipe, got):
    """(Pure.) Why a renderer (`recipe_of`) does not render by the recipe, or None."""
    if got["isolate"] is not True:
        return "the renderer is not isolating renders"
    off = [f"{k} {got.get(k)!r}, not {recipe.get(k)!r}" for k in T.SCHEMAS["recipe"][1] if got.get(k) != recipe.get(k)]
    was, now = recipe.get("code_sha256") or {}, got.get("code_sha256") or {}
    off += [f"{f} is another file" for f in CODE if not now.get(f) or now[f] != was.get(f)]
    return f"not the sealed Tone King recipe: {'; '.join(off)}" if off else None


def write_recipe(data=None):
    """-> the recipe record of `TkRenderer` as it is, written once. It opens the plugin (no render), so LAUNCH_RULE comes
    first."""
    T.require_phase("C0")
    path = T.path_of("recipe", data)
    _stop(f"{path.name} is written once" if path.exists() else None)
    _launch(print)
    rr = TkRenderer()
    try:
        rec = recipe_of(rr)
    finally:
        rr.close()
    if not rec["isolate"] or rec["plugin_version"] in (None, "unknown"):
        raise SystemExit(f"nothing to seal: isolating {rec['isolate']}, plugin version {rec['plugin_version']}")
    return _write_once(path, rec, "recipe")


def check_recipe(rr, data=None, entry=None):
    """Refuses a renderer that is not the sealed recipe's: another plugin, version, server, pre-roll, average or CODE, or
    one that does not isolate; and a recipe file that is not KEY_RECIPE_3's. Morgan's own check is direct_stems.check_recipe."""
    _stop(recipe_refusal(_sealed("recipe", SEAL_RECIPE, data, entry)[0], recipe_of(rr)))


_ENTRY = None                                      # the ledger entry `new_renderer` read: fresh mode opens hundreds


def new_renderer(data=None):
    """-> TkRenderer, recipe checked: the default `make`. The ledger is read once a process, the recipe checked each time."""
    global _ENTRY
    if _ENTRY is None:
        _ENTRY = T.board_entry()
    rr = TkRenderer()
    try:
        check_recipe(rr, data, _ENTRY)
    except BaseException:
        rr.close()
        raise
    return rr


# --- the latency -----------------------------------------------------------------------------------------------------------

def _finite(y):
    """`y`, or RuntimeError. Only A1's: in a search the judge scores such a render as the worst and goes on."""
    import numpy as np

    if not np.isfinite(y).all():
        raise RuntimeError("the render holds NaN or infinity")
    return y


def arrival(y, at):
    """(numpy.) An impulse at sample `at` in render `y` -> (latency, peak): the samples to its first arrival, where it reaches
    ARRIVAL_SHARE of the peak (a cab's response peaks later than it arrives), and to the peak. RuntimeError when it does not
    stand out."""
    import numpy as np

    a = np.abs(_finite(np.asarray(y, np.float64)))
    noise, after = float(a[:at].max()), a[at:at + round(IMPULSE_WITHIN * SR)]
    top = float(after.max())
    if top <= IMPULSE_CLEAR * noise:
        raise RuntimeError("the latency's impulse does not stand out of the render")
    return int(np.argmax(after >= ARRIVAL_SHARE * top)), int(np.argmax(after))


def _latency(make, start):
    """`arrival` through X `start` with its gate off (a gate would answer an impulse late), one fresh render."""
    import numpy as np

    di32, at = np.zeros(round(IMPULSE_S * SR), np.float32), round(IMPULSE_AT * SR)
    di32[at] = 1.0
    x = {**start, tuple(T.GATE[0].rsplit("/", 1)): "false"}
    return arrival(open_session(make, di32, x, "fresh").render(x), at)


def measure_latency(make):
    """-> samples: an impulse through the dry clean Rhythm start."""
    return _latency(make, _start_of(T.TKR_STATES[0], load_factory()))[0]


# --- Phase A1 --------------------------------------------------------------------------------------------------------------

def _start_of(state, factory):
    """One A1 state's start, as X."""
    name, given = factory_start(*STATE_STARTS[state])
    _stop(T.start_refusal(given))
    start = choose_start(given, factory)[1]
    if start is None:
        raise SystemExit(f"{name}: no start form keeps its sound")
    return start


def relative_db(y, twin):
    """(numpy.) The difference's level against the twin's, NULL_FLOOR_DB when they are bit-identical."""
    import numpy as np

    d, ref = float(np.sqrt(np.mean(np.square(y - twin)))), float(np.sqrt(np.mean(np.square(twin))))
    return max(20 * math.log10(d / ref), NULL_FLOOR_DB) if d > 0 else NULL_FLOOR_DB


def level_db(y, ref):
    """(numpy.) `y`'s level against `ref`'s, None when either is silent or not finite."""
    import numpy as np

    a, b = (float(np.sqrt(np.mean(np.square(v)))) for v in (y, ref))
    return 20 * math.log10(a / b) if math.isfinite(a) and math.isfinite(b) and a > 0 and b > 0 else None


def has_moved(same, db, repeat):
    """(Pure.) TKR_RULE's `moved` of a render that sounds: not bit-identical to its twin and, where the state's fresh
    repeats are not bit-exact, further from it than they are from each other. repeat: the state's `fresh` row."""
    return not same and (repeat["bit_exact"] or db > repeat["db"])


def apart_of(j0, j0_twin):
    """(Pure.) A moved render's J0 against its own twin over the twin's J0 against the recording: how far the move took the sound, on
    the score's own scale (0: not at all). None when it cannot be read."""
    return j0 / j0_twin if math.isfinite(j0) and math.isfinite(j0_twin) and j0_twin > 0 else None


class _A1:
    """A1's renders and readings. `make` is counted through every renderer it opens."""

    def __init__(self, make, starts, units, inputs, guard, log):
        self.starts, self.units, self.inputs, self.guard, self.log = starts, units, inputs, guard, log
        self.opened, self._make, self.spent, self.judges = [], make, {"fresh": [0.0, 0], "reuse": [0.0, 0]}, {}
        self.what = "the latency"

    def make(self):
        self.opened.append(self._make())
        return self.opened[-1]

    @property
    def renders(self):
        return sum(r.renders for r in self.opened)

    def _timed(self, mode, work):
        t, n = time.perf_counter(), self.renders
        try:
            return work()
        finally:
            self.spent[mode][0] += time.perf_counter() - t
            self.spent[mode][1] += self.renders - n

    def seconds(self):
        return {m: s / n if n else None for m, (s, n) in self.spent.items()}

    def fresh(self, state, x):
        """A fresh render (the priming one, then the one kept); zeros when it is silent."""
        import numpy as np

        self.guard()
        di32 = self.inputs[self.units[state]][0]
        try:
            return _finite(self._timed("fresh", lambda: open_session(self.make, di32, x, "fresh").render(x)))
        except T.Silent as e:
            self.log(f"{self.what}: {e}")
            return np.zeros(len(di32))

    def reused(self, state, between):
        """(the render of X `between`, the state's after it) in a process that was primed with the state."""
        self.guard()
        x = self.starts[state]
        session = open_session(self.make, self.inputs[self.units[state]][0], x, "reuse")
        try:
            other, y = self._timed("reuse", lambda: (session.render(between), session.render(x)))
            return other, _finite(y)
        finally:
            session.close()

    def own(self, y):
        """A state's own render: silence is a failure."""
        if not y.any():
            raise RuntimeError("a state's own render is silent")
        return y

    def ln(self, state, y, twin):
        judge = self.judges[self.units[state]]
        try:
            return T.a1_ln(float(judge(y, "A")), float(judge(twin, "A")))
        except ValueError as e:
            raise RuntimeError(str(e)) from None

    def apart(self, state, y, twin, latency):
        """`apart_of` the move from `twin` to `y`; None for a silent render. Beside A1_READING: it decides no cell."""
        from learn import tk_route

        if not y.any():
            return None
        unit = self.units[state]
        between = tk_route.apart_judge(self.inputs[unit][0], latency)
        return apart_of(float(between(y, twin)), float(self.judges[unit](twin, "A")))


def output_step(x):
    """(Pure.) X `x` with its output gain GAIN_STEP_DB away."""
    key = tuple(T.OUTPUT.rsplit("/", 1))
    return {**x, key: f"{float(x[key]) + GAIN_STEP_DB:g}"}


def a1_rows(run, plan, rec, judge_of, log):
    """Fills A1's record in order: the latency, each state fresh twice, each reused after a changed state (the next of the
    three), each key moved. The crunch Lead that the crunch Rhythm is reused after plays with its output gain lowered: both
    play one unit, so its level against the Lead's own render reads the output gain. The first failure is named and ends it:
    the cell is then TKR-fault however much more is rendered."""
    import numpy as np

    first, by_sha, names = {}, {}, list(T.TKR_STATES)
    try:
        rec["latency"], rec["latency_peak"] = _latency(run.make, run.starts[names[0]])
        run.judges = {u: judge_of(u, rec["latency"]) for u in run.inputs}
        for s in names:
            run.what = f"{s}, fresh"
            first[s], again = (run.own(run.fresh(s, run.starts[s])) for _ in range(2))
            by_sha[T.settings_sha(T.to_s(run.starts[s]))] = first[s]
            rec["fresh"].append({"state": s, "ln": run.ln(s, again, first[s]), "db": relative_db(again, first[s]),
                                 "bit_exact": bool(np.array_equal(again, first[s]))})
            log(f"fresh: {rec['fresh'][-1]}")
        for s, other in zip(names, names[1:] + names[:1]):
            run.what = f"{s}, reused after {other}"
            stepped = (s, other) == tuple(names[1:])
            between, y = run.reused(s, output_step(run.starts[other]) if stepped else run.starts[other])
            run.own(between)                       # a state's own render too: silent after a channel change is the fault to find
            if stepped:
                rec["output_gain"]["db"] = level_db(between, first[other])
                log(f"output gain: {rec['output_gain']}")
            run.own(y)
            rec["reuse"].append({"state": s, "ln": run.ln(s, y, first[s]), "db": relative_db(y, first[s]), "after": other})
            log(f"reuse: {rec['reuse'][-1]}")
        repeats = {r["state"]: r for r in rec["fresh"]}
        for m in plan:
            s, sha, run.what = m["state"], T.settings_sha(m["twin"]), f"{m['key']} moved"
            if sha not in by_sha:
                by_sha[sha] = run.fresh(s, T.to_x(m["twin"]))
            twin, y = by_sha[sha], run.fresh(s, T.to_x({**m["twin"], m["key"]: m["to"]}))
            ln, sounds = run.ln(s, y, twin), bool(y.any())
            db = relative_db(y, twin) if sounds else None
            moved = not sounds or has_moved(bool(np.array_equal(y, twin)), db, repeats[s])
            apart = run.apart(s, y, twin, rec["latency"])
            rec["keys"].append({"key": m["key"], "state": s, "to": m["to"], "moved": moved, "ln": ln, "db": db, "apart": apart})
            log(f"{m['key']}: moved {moved}, ln {ln}, {db} dB, apart {apart}")
    except (RuntimeError, T.NotReady) as e:        # T.Silent and every AudioUnitError are RuntimeErrors
        rec["failures"].append(f"{run.what}: {type(e).__name__}: {e}")
        log(f"FAILED {rec['failures'][-1]}")


def _launch(log):
    """LAUNCH_RULE's machine part: no separation beside, a render slot held for this process's life, under three servers on
    the machine, then the disk guard. Asking the ML session is the runner's. -> the guard before each later process."""
    from learn import board as B
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import pretrain_set as PS

    def disk():
        _stop(f"DISK GUARD: under {B.DISK_GUARD_GB:.0f} GB free" if PS.free_gb() < B.DISK_GUARD_GB else None)
    disk()
    LO._wait_cap()
    DS.wait_render_slot(LO.CAP)
    log(f"pid {os.getpid()}")
    return disk


def silent_keys(rec):
    """(Pure.) The keys whose moved render was silent (SILENCE_RULE: moved)."""
    return [r["key"] for r in rec["keys"] if r["db"] is None]


def gain_unheard(rec):
    """(Pure.) Whether the output gain's step was not heard as asked, or not measured."""
    g = rec["output_gain"]
    return g["db"] is None or abs(g["db"] - g["asked_db"]) > GAIN_NEAR_DB


def dropped_apart(rec):
    """(Pure.) {key: `apart`} of the keys INVISIBLE_RULE drops although the move changed the sound: it landed as far from the
    recording as before, which is not the same as not being heard. One whose `apart` was not read counts."""
    return {r["key"]: r["apart"] for r in rec["keys"] if not T.beyond(r["ln"]) and T.beyond(r["apart"])}


def holds_a2(rec):
    """(Pure.) `hold_a2`: A2 waits until the orchestrator has recorded that it saw why (`board_tk.hold_refusal`)."""
    return gain_unheard(rec) or bool(dropped_apart(rec))


def before_a2(rec):
    """(Pure.) -> [text]: what the orchestrator sees before A2, beside `a2_refusal`. None of it changes the cell."""
    g, out = rec["output_gain"], []
    if gain_unheard(rec):
        told = "was not measured" if g["db"] is None else f"moved the level by {g['db']:.2f} dB"
        out.append(f"orchestrator: hold A2. The output gain {told}, asked for {g['asked_db']:g} dB")
    if dropped_apart(rec):
        out.append(f"orchestrator: hold A2. Dropped although the sound changed by more than {T.SEARCH_TOL} of the score (amend the rule "
                   "first): " + ", ".join(f"{k} {'not read' if v is None else f'{v:.3f}'}" for k, v in dropped_apart(rec).items()))
    if any(r["key"] == HF_COMP and not r["moved"] for r in rec["keys"]):
        out.append(f"{HF_COMP}: not tested with attenuation on. It changed nothing without, so it leaves the space untested")
    if silent_keys(rec):
        out.append(f"silent when moved: {', '.join(silent_keys(rec))}. To be expected of a volume, a drive's level, the "
                   "compressor's volume and the gate's threshold; look at any other first")
    return out


def a1_code(rec):
    """(Pure.) The TKR cell of an A1 record."""
    return T.code_of(T.tkr_state(rec), T.TKR_TABLE)


def check(data=None, make=None, rerun=False, log=print, recheck=False):
    """Phase A1 -> the a1 record (rerun: a1-rerun; recheck: a1-recheck, RECHECK_RULE), written once. A run stopped from outside writes nothing and starts again:
    the record is A1's one cell. make: a test's renderer; the plugin's own waits for the machine first. Never start a
    separation beside it (the module's docstring)."""
    T.require_phase("A1")
    from learn import tk_fit, tk_route

    name, entry, codes = "a1_rerun" if rerun else "a1", T.board_entry(), {}
    for n in ("a1", "a1_rerun"):
        if T.path_of(n, data).exists():
            codes[n] = a1_code(json.loads(T.path_of(n, data).read_text()))
    if recheck:
        name = "a1_recheck"
        _stop(f"{T.path_of(name, data).name} is written once" if T.path_of(name, data).exists() else None)
    else:
        _stop(T.attempt_refusal(name, codes))
    _, recipe_sha = _sealed("recipe", SEAL_RECIPE, data, entry)
    factory, factory_sha = _sealed("factory", SEAL_FACTORY, data, entry)
    draw = T.sealed_draw(data, entry)
    if factory_doc()["files"] != factory["files"]:
        raise SystemExit("X's factory presets changed since factory.json")
    starts = {s: _start_of(s, factory) for s in T.TKR_STATES}
    plain = {s: T.to_s(x) for s, x in starts.items()}
    plan, units = T.move_plan(plain, factory["lists"]), T.a1_units(draw)
    inputs = {u: tk_fit.unit_inputs(u, data) for u in dict.fromkeys(units.values())}
    left = unsent()
    log(f"A1: {T.a1_renders(plan, plain)} renders")
    log(f"not sent, left as the plugin starts: {', '.join(left)}")
    guard = (lambda: None) if make else _launch(log)
    values, why = ({}, "a test's renderer") if make else starting_values(left)
    log(f"the plugin starts them at: {values}" if why is None else f"their starting values were not read: {why}")
    run = _A1(make or (lambda: new_renderer(data)), starts, units, inputs, guard, log)
    rec = {"schema": T.SCHEMAS["a1"][0], "recipe_sha256": recipe_sha, "factory_sha256": factory_sha,
           "draw_sha256": _sha(T.path_of("draw", data)), "units": units, "failures": [], "fresh": [], "reuse": [], "keys": [],
           "latency": None, "latency_peak": None, "not_sent": left,
           "not_sent_start": {"values": values, "error": why}, "output_gain": {"asked_db": GAIN_STEP_DB, "db": None}}
    a1_rows(run, plan, rec, lambda u, latency: tk_route.half_judge(*inputs[u], latency), log)
    rec.update(seconds_per_render=run.seconds(), renders=run.renders, hold_a2=holds_a2(rec), before_a2=before_a2(rec))
    _write_once(T.path_of(name, data), rec, "a1")
    log(f"{a1_code(rec)}: {rec['renders']} renders, latency {rec['latency']} (peak {rec['latency_peak']}), "
        f"{rec['seconds_per_render']} s a render")
    for line in rec["before_a2"]:
        log(line)
    return rec


def load_config(data=None, entry=None):
    """-> board_tk.render_config of A1's last record; once KEY_CHECK is on main, only of the record it sealed."""
    path = T.last_record("a1", data)
    if path is None:
        raise SystemExit("A1 has not run")
    sealed = ((T.board_entry() if entry is None else entry) or {}).get(T.KEY_CHECK)
    if sealed and sealed.get(SEAL_A1) != _sha(path):
        raise SystemExit(f"{path.name} is not the one {T.KEY_CHECK} sealed ({SEAL_A1})")
    return T.render_config(json.loads(path.read_text()))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.tk_render", description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("recipe", "factory"):
        sub.add_parser(c)
    beside = ("Never start a separation while this runs: the separation jobs do not see this command and would not wait for "
              "it. Agree it with the ML session first.")
    c = sub.add_parser("check", help=f"A1, about 140 renders. {beside}", description=f"Phase A1, about 140 renders. {beside}")
    c.add_argument("--rerun", action="store_true", help="once, after TKR-fault")
    c.add_argument("--recheck", action="store_true", help="once, by recipe 3 (board_tk.RECHECK_RULE), into a record of its own")
    a = ap.parse_args(argv)
    if a.cmd == "check" and a.recheck:
        rec = check(a.data_dir, recheck=True)
        print(json.dumps({T.KEY_RECHECK: T.recheck_row(a.data_dir), "failures": rec["failures"], "before_a2": rec["before_a2"]}))
        return
    if a.cmd == "check":
        rec = check(a.data_dir, rerun=a.rerun)
        code = a1_code(rec)
        told = T.a2_refusal(T.render_config(rec)) if code in ("TKR-ok", "TKR-carry") else f"{code}: no search runs"
        print(json.dumps({"tkr": code, SEAL_A1: _sha(T.last_record("a1", a.data_dir)), "failures": rec["failures"],
                          "hold_a2": rec["hold_a2"], "before_a2": ([told] if told else []) + rec["before_a2"],
                          "silent": silent_keys(rec)}))
        return
    write, field = (write_recipe, SEAL_RECIPE) if a.cmd == "recipe" else (write_factory, SEAL_FACTORY)
    write(a.data_dir)
    print(json.dumps({field: _sha(T.path_of(a.cmd, a.data_dir))}))


if __name__ == "__main__":
    main()
