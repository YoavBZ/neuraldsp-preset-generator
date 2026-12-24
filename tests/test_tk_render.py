"""Tone King X's renderer and Phase A1's check (learn/tk_render.py; unit U1 of the tk-groundwork plan), on stand-ins: no
plugin, no render, no installed preset. Every preset value here is made up."""

import json
import math
import os
import pathlib
import re
import shutil
import sys
import types

import pytest

from learn import board_tk as T
from learn import tk_render as R

REPO = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = json.loads((REPO / "packs" / T.PACK / "manifest.json").read_text())["parameters"]
CLEAN, CRUNCH, LEAD = T.TKR_STATES
NEVER_HELD = {"cabParameters/cabStereo": "false", "toneKingEQ/toneKingEQActive": "true"}


def k(key):
    return tuple(key.rsplit("/", 1))


# --- stand-ins ------------------------------------------------------------------------------------------------------------------

def x_file(path, settings, name="Stub"):
    """A file in X's layout, built here."""
    from tests.test_toneking_x import _text
    from tests.test_valuetree import _write

    mods = {}
    for key, v in sorted({**settings, **NEVER_HELD}.items()):
        mods.setdefault(key.rsplit("/", 1)[0], []).append((key.rsplit("/", 1)[1], _text(v)))
    app = ("appModel", [("selectedAmp", _text("false"))], [("subModels", [], [(m, p, []) for m, p in mods.items()])])
    tags = ("tags", [], [("tag", [("value", _text(t))], []) for t in ("one", "two")])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"toneking" + _write(("", [("version", _text("0.3.2")), ("name", _text(name))], [app, tags])))
    return path


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """X's preset folder as a stand-in: Default.xml, the starts of both classes and channels, and a User folder that must
    never be opened."""
    root = tmp_path / "presets"
    x_file(root / "Default.xml", T.stub_settings())
    for i, cls in enumerate(T.CLASSES):
        for ch in T.CHANNELS:
            x_file(root / f"{T.start_name(cls, ch)}.xml", T.stub_settings(ch, **{T.EQ_BANDS[1]: str(1 + 6 * i)}))
    for m in ("5", "8"):
        x_file(root / "Neural DSP" / f"Mic {m}.xml", T.stub_settings(**{key: m for key in T.MIC_KEYS.values()}))
    (root / "User").mkdir()
    (root / "User" / "Mine.xml").write_text("not a preset: reading this fails")
    monkeypatch.setattr(R, "factory_root", lambda r=None: pathlib.Path(r or root))
    return root


class FakeAU:
    """AudioUnitRenderer's surface that TkRenderer uses. play(x32, edits) -> (frames, 2)."""

    def __init__(self, pack_id, **kw):
        self.pack_id, self.kw, self.isolate, self._process, self.asked, self.closed = pack_id, kw, kw.get("isolate"), None, [], False
        self.version, self.triple = "1.0.0", {"type": "aumf", "subtype": "NTKX", "manufacturer": "NDSP"}

    def render(self, x32, settings):
        self._process = self._process or object()
        self.asked.append((x32, settings["edits"]))
        return types.SimpleNamespace(audio=self.play(x32, settings["edits"]))

    def play(self, x32, edits):
        import numpy as np

        return np.stack([x32, 0.5 * x32], axis=1)

    def metadata(self):
        return types.SimpleNamespace(plugin_version=self.version)

    def _au_triple(self):
        return self.triple

    def close(self):
        self.closed = True


@pytest.fixture
def au(monkeypatch, folder):
    """The renderer class with the Audio Unit and the server's build taken out."""
    pytest.importorskip("numpy")
    from learn import morgan_edition as ME

    monkeypatch.setattr(R, "_au_class", lambda: FakeAU)
    monkeypatch.setattr(R, "build_server", lambda d: pathlib.Path(d) / "server")
    monkeypatch.setattr(ME, "build_bounded_server", lambda d: pytest.fail("the shared server was built"))


# --- what the coordinator's spec asks ---------------------------------------------------------------------------------------------

def test_the_module_is_u1s():
    assert T.signature_problems(R) == [] and T.guard_problems(R) == []


def test_no_second_table_and_no_private_rule():
    """The module names no control but the two it reads for the gate's rule and the output's name, and holds no mic index."""
    src = (REPO / "learn" / "tk_render.py").read_text()
    assert {key for key in MANIFEST if key in src and key.count("/") and not key.startswith("/")} <= {"parameters/inputGain"}
    assert R.TkRenderer.__init__.__defaults__ == (None, T.PREROLL_S) and set(R.STATE_STARTS) == set(T.TKR_STATES)
    assert R._controls() == set(T.stub_settings()) == set(MANIFEST) - set(T.keys_of(T.NEVER))


def test_the_seals_fields_are_board_tks():
    assert (R.SEAL_RECIPE, R.SEAL_FACTORY, R.SEAL_A1) == ("recipe_sha256", "factory_sha256", "a1_sha256")


def test_nothing_private_is_in_the_module():
    src = (REPO / "learn" / "tk_render.py").read_text()
    assert "/Users/" not in src and not any(T.start_name(c, ch) in src for c in T.CLASSES for ch in T.CHANNELS)


# --- the presets ------------------------------------------------------------------------------------------------------------------

def test_a_preset_is_read_whole_and_without_the_never_keys(folder, tmp_path):
    assert R.read_preset(folder / "Default.xml") == T.stub_settings()
    short = {key: v for key, v in T.stub_settings().items() if key != T.OUTPUT}
    with pytest.raises(SystemExit, match="outputGain"):
        R.read_preset(x_file(tmp_path / "short.xml", short))
    with pytest.raises(SystemExit, match="not a Tone King"):
        R.read_preset(REPO / "samples" / "Example_Clean_PR12.xml")


def test_a_written_preset_parses_back_and_is_never_overwritten(folder, tmp_path, monkeypatch):
    s, out = T.stub_settings("lead", **{T.OUTPUT: "-3.25"}), tmp_path / "out" / "A.xml"
    sha = R.write_preset(s, out, "Letter A", folder / "Default.xml")
    assert sha == R._sha(out) and R.read_preset(out) == s and R._parsed(out)[1]["/name"] == "Letter A"
    with pytest.raises(SystemExit, match="never overwritten"):
        R.write_preset(s, out, "Letter A", folder / "Default.xml")
    assert R._sha(out) == sha
    with pytest.raises(SystemExit, match="no preset name"):
        R.write_preset(s, tmp_path / "out" / "B.xml", "B: ?", folder / "Default.xml")
    with pytest.raises(ValueError, match="whole"):
        R.write_preset({T.OUTPUT: "0"}, tmp_path / "out" / "B.xml", "Letter B", folder / "Default.xml")
    real = R.read_preset
    monkeypatch.setattr(R, "read_preset", lambda p: {**real(p), T.OUTPUT: "9"})
    with pytest.raises(SystemExit, match="parse back"):
        R.write_preset(s, tmp_path / "out" / "B.xml", "Letter B", folder / "Default.xml")
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["A.xml"]           # a refused file leaves nothing


def test_the_factory_record_from_a_stub_folder(tmp_path):
    """MIC_RULE: the commonest with that side's cab on, ties to the lower index, the custom slot never; User never opened."""
    root = tmp_path / "X"
    mics = ["9", "9", "9", "4", "4", "12", "3", "7", T.CUSTOM_IR, T.CUSTOM_IR, T.CUSTOM_IR, T.CUSTOM_IR]
    x_file(root / "Default.xml", T.stub_settings(**{T.CAB_ON["left"]: "false", T.CAB_ON["right"]: "false"}))
    for i, m in enumerate(mics):
        x_file(root / ("Neural DSP" if i % 2 else "Artists/Someone") / f"P{i:02d}.xml",
               T.stub_settings(**{T.MIC_KEYS["left"]: m, T.MIC_KEYS["right"]: m, T.CAB_ON["right"]: str(m == "7").lower()}))
    x_file(root / "User" / "Mine.xml", T.stub_settings(**{T.MIC_KEYS["left"]: "1"}))
    doc = R.factory_doc(root)
    assert T.record_problems("factory", doc) == [] and doc["lists"] == {"left": ["9", "4", "3", "7"], "right": ["7"]}
    assert doc["left_out"] == {"left": 12, "right": 15} and len(doc["files"]) == 1 + len(mics)
    assert not any("User" in f for f in doc["files"]) and set(doc["neutral"]) == set(T.SEARCHED)
    with pytest.raises(SystemExit, match="not installed"):
        R.factory_doc(tmp_path / "nowhere")


def test_the_starts_come_from_the_folder(folder):
    name, s = R.factory_start("crunch", "lead")
    assert name == T.start_name("crunch", "lead") and T.channel_of(s) == "lead" and s[T.EQ_BANDS[1]] == "7"


# --- the table's rules, as X ---------------------------------------------------------------------------------------------------------

def test_the_dims_are_the_tables():
    pytest.importorskip("numpy")
    from learn.knob_ceiling import Dim

    f = T.stub_factory()
    for ch, n in T.STEP1_DIMS.items():
        x = T.to_x(T.stub_settings(ch))
        dims = R.step_dims("1", x, f)
        assert len(dims) == n and all(type(d) is Dim for d in dims) and [d.name for d in dims] == list(T.step1_keys(T.to_s(x)))
        assert len(R.step_dims("1", x, f, dropped=(T.EQ_BANDS[0],))) == n - 1
    mic = R.step_dims("2B", x, f)[0]
    assert mic.name == T.MIC_KEYS["left"] and mic.values == T.mic_values(f["lists"]["left"], T.to_s(x)[mic.name])


def test_the_eq_start_rule_and_the_canonical_form():
    f, band, hpf = T.stub_factory(), T.EQ_BANDS[3], T.EQ_KEYS[9]
    off = T.stub_settings(**{T.EQ_SWITCH: "false", band: "7", hpf: "90"})
    form, x, _ = R.choose_start(off, f)
    assert form in T.START_FORMS and (x[k(T.EQ_SWITCH)], x[k(band)], x[k(hpf)]) == ("true", "0", "20")
    on = R.choose_start({**off, T.EQ_SWITCH: "true"}, f)[1]
    assert (on[k(band)], on[k(hpf)]) == ("7", "90")
    assert all(x[k(key)] == v for key, v in T.DRY_OFF.items()) and R.make_canon(f)(x) == x
    assert R.choose_start({**off, "ampParameters/sectionActive": "false"}, f)[:2] == (None, None)


# --- the renderer -------------------------------------------------------------------------------------------------------------------

X0 = T.to_x(T.stub_settings())


def test_every_control_is_sent_in_one_order():
    edits = R.edits_of(X0)
    assert {f"{m}/{key}": v for m, key, v in edits} == T.stub_settings() and len(edits) == 97 == len(T.stub_settings())
    assert [*k(T.OUTPUT), "-3.5"] in R.edits_of({**X0, k(T.OUTPUT): "-3.5"})        # the stand-in preset's own is 0
    assert edits == sorted(edits) == R.edits_of(dict(reversed(list(X0.items()))))
    for bad in ({k(T.OUTPUT): "0"}, {**X0, ("parameters", "unknown"): "1"}, {**X0, ("cabParameters", "cabStereo"): "true"}):
        with pytest.raises(ValueError, match="whole"):
            R.edits_of(bad)


def test_what_is_not_sent_is_named():
    from packs.loader import ParamSpec, load_pack

    got = R.unsent()
    assert set(got) == set(T.keys_of(T.NEVER)) == set(MANIFEST) - set(T.stub_settings()) and all(got.values())
    can = {key for key in got if MANIFEST[key].get("writable", True)}
    assert can == {"/name", "cabParameters/leftChosenIRFilePath", "cabParameters/rightChosenIRFilePath"}
    params = dict(load_pack(T.PACK).parameters)
    with pytest.raises(SystemExit, match="drive1/drive1New"):
        R.unsent({**params, "drive1/drive1New": ParamSpec("drive1", "drive1New", "rotation")})


def test_a_render_is_prerolled_cut_and_folded(au):
    import numpy as np

    r, di = R.TkRenderer(), np.arange(1, 2001, dtype=np.float32) / 2000
    x = {**X0, k(T.EQ_BANDS[0]): "3.5"}
    y = r.render(di, "ignored", x)
    asked, edits = r.r.asked[0]
    pre = int(T.PREROLL_S * R.SR)
    assert len(asked) == pre + 2000 and not asked[:pre].any() and (asked[pre:] == di).all() and asked.dtype == np.float32
    assert edits == R.edits_of(x) and r.renders == 1
    assert y.dtype == np.float64 and y.shape == di.shape and np.allclose(y, 0.75 * di, atol=1e-7)
    assert r.r.pack_id == T.PACK and r.r.kw["isolate"] is True and r.r.kw["process_policy"] == "reuse"
    built = r._bin_dir
    assert built.is_dir()
    r.close()
    assert r.r.closed and not built.exists()


def test_the_audio_unit_gets_the_stored_strings():
    pytest.importorskip("numpy")
    from match.renderer_au import AudioUnitRenderer

    r = R._au_class()(T.PACK, process_policy="reuse", isolate=True, binary=pathlib.Path("never-run"))
    try:
        assert isinstance(r, AudioUnitRenderer) and r.change_warmup_s == 0 and r._process is None
        with pytest.raises(RuntimeError, match="not XML"):
            r._state_command({"edits": []})
        r._xml_state = True
        assert r._state_command({"edits": [["drive1", "drive1Active", "true"]]}) == {
            "edits": [{"module": "drive1", "key": "drive1Active", "value": "true"}]}
    finally:
        r.close()


FAKE_SERVER = """#!{python}
import json, sys
import numpy as np
import soundfile as sf
boot = json.load(open({boot!r}))
print(json.dumps({{"ready": True, "xml_state": True, "version": "1.0.0"}}), flush=True)
for line in sys.stdin:
    c = json.loads(line)
    if c.get("quit"):
        break
    state, bad = dict(boot), None                  # each command edits the starting state, as the real server does
    for e in c["edits"]:
        key = e["module"] + "/" + e["key"]
        bad = bad or (None if key in state else "no " + e["key"] + " attribute on <" + e["module"] + ">")
        state[key] = e["value"]
    if bad:
        print(json.dumps({{"ok": False, "error": bad}}), flush=True)
        continue
    with open({log!r}, "a") as fh:
        fh.write(json.dumps({{"command": c, "state": state}}) + "\\n")
    x, sr = sf.read(c["input"], dtype="float32")
    y = np.concatenate([x, np.zeros(-len(x) % 512, np.float32)])
    sf.write(c["out"], np.stack([y, 0.5 * y], axis=1), sr, subtype="FLOAT")
    print(json.dumps({{"ok": True}}), flush=True)
"""


@pytest.fixture
def server(tmp_path):
    """A stand-in plugin process that starts with `boot`, another value than any test asks for in every key."""
    pytest.importorskip("soundfile")
    log, boot, path = tmp_path / "commands", tmp_path / "boot.json", tmp_path / "server"
    boot.write_text(json.dumps({key: "as it started" for key in MANIFEST}))
    path.write_text(FAKE_SERVER.format(python=sys.executable, log=str(log), boot=str(boot)))
    path.chmod(0o755)
    return types.SimpleNamespace(path=path, boot=boot, seen=lambda: [json.loads(line) for line in log.read_text().splitlines()])


@pytest.mark.parametrize("mode", ["reuse", "fresh"])
def test_a_plugin_that_starts_in_another_state_ends_in_the_settings_asked(server, mode):
    """Through the real `AudioUnitRenderer`: every render of a session, the priming ones too, plays exactly its settings."""
    np = pytest.importorskip("numpy")
    di = np.linspace(0.1, 0.5, 3000, dtype=np.float32)
    asked = [T.to_x(T.stub_settings("lead", **{T.EQ_BANDS[0]: "3.5", T.DRIVES[0]: "true", T.OUTPUT: "-3.5"})), X0]
    session = R.open_session(lambda: R.TkRenderer(binary=server.path), di, X0, mode)
    try:
        for x in asked:
            y = session.render(x)
            assert y.shape == di.shape and np.allclose(y, 0.75 * di, atol=1e-6)
    finally:
        session.close()
    want = [X0, *asked] if mode == "reuse" else [asked[0]] * 2 + [asked[1]] * 2
    seen = server.seen()
    assert len(seen) == len(want)
    for got, x in zip(seen, want):
        state = got["state"]
        assert {key: state[key] for key in T.to_s(x)} == T.to_s(x)
        assert {key for key, v in state.items() if v == "as it started"} == set(R.unsent())
        assert got["command"]["isolate"] is True and got["command"]["amplitude"] == 1.0
        assert not {"selectAmp", "warmup", "state", "gateOff"} & set(got["command"])


def test_a_control_the_plugin_does_not_have_stops_the_render(server):
    np = pytest.importorskip("numpy")
    boot = json.loads(server.boot.read_text())
    del boot[T.PHASE]
    server.boot.write_text(json.dumps(boot))
    r = R.TkRenderer(binary=server.path)
    try:
        with pytest.raises(RuntimeError, match="no rightCabPhase attribute"):
            r.render(np.ones(600, np.float32), T.SELECT, X0)
    finally:
        r.close()


def test_a_failure_keeps_the_end_of_the_servers_log(server, tmp_path, monkeypatch):
    """`close` deletes server.log, so a crash, a refused render, a silent start and a server that never came up all carry its
    last lines in their text."""
    np = pytest.importorskip("numpy")
    from match.renderer_au import AudioUnitError

    di, whole = np.ones(600, np.float32), server.path.read_text()
    last = 'print("the plugin gave up", file=sys.stderr, flush=True)'

    def fails(source, kind, work=lambda r: r.render(di, T.SELECT, X0)):
        server.path.write_text(source)
        r = R.TkRenderer(binary=server.path)
        folder = r.r._workdir
        try:
            with pytest.raises(kind) as e:
                work(r)
        finally:
            r.close()
        assert type(e.value) is kind and "the plugin gave up" in str(e.value) and not folder.exists()
        return str(e.value)
    crash = whole.replace("    c = json.loads(line)\n", f"    {last}\n    sys.exit(3)\n")
    assert "stopped replying" in fails(crash, AudioUnitError)
    assert len(fails(crash.replace("the plugin gave up", "x" * 9000 + " the plugin gave up"), AudioUnitError)) < 2 * R.LOG_TAIL
    fails(whole.replace("np.stack([y, 0.5 * y]", "np.stack([0 * y, 0 * y]").replace("for line in sys.stdin", last + "\nfor line in sys.stdin"),
          T.Silent)
    never = whole.replace("boot = json", f"{last}\nsys.exit(1)\nboot = json")
    fails(never, AudioUnitError, R.recipe_of)                    # `new_renderer` and `write_recipe` start it there
    r = R.TkRenderer(binary=server.path)
    with pytest.raises(AudioUnitError) as e, R._server_said(r.r):
        raise AudioUnitError("before any server")
    r.close()
    assert str(e.value) == "before any server"


def test_silence_stops_a_process_only_on_its_first_render(au, monkeypatch):
    import numpy as np

    di, level = np.ones(2000, np.float32), {"v": 0.0}
    monkeypatch.setattr(FakeAU, "play", lambda self, x32, edits: level["v"] * np.stack([x32, x32], axis=1))
    r = R.TkRenderer()
    with pytest.raises(T.Silent):
        r.render(di, 0, X0)
    assert r.renders == 1
    r, level["v"] = R.TkRenderer(), 1.0
    r.render(di, 0, X0)
    level["v"] = 0.0
    assert not r.render(di, 0, X0).any()                  # later: returned, the judge says inf
    r.r._process = None                                          # a process that was started again has a first render too
    with pytest.raises(T.Silent):
        r.render(di, 0, X0)


def asleep(server, when="True"):
    """The stand-in server refuses each command for which `when` holds, in our server's own words."""
    said = re.search(r'NOT READY: [^"\\\\]*', code_of(R.SERVER)).group()
    server.path.write_text(server.path.read_text().replace("    x, sr = sf.read", f"    if {when}:\n        print(json.dumps(dict(ok=False, "
                           f"error={said!r})), flush=True)\n        continue\n    x, sr = sf.read"))


def test_a_plugin_that_never_sounded_is_not_ready_and_never_silent(server):
    """Through the real `AudioUnitRenderer`, on a process's first render and on a later one: an exception of its own."""
    np = pytest.importorskip("numpy")
    from match.renderer_au import AudioUnitError

    asleep(server, 'state["parameters/outputGain"] == "-3.5"')
    di, bad = np.ones(600, np.float32), {**X0, k(T.OUTPUT): "-3.5"}
    assert not issubclass(T.NotReady, (RuntimeError, T.SilentTrial)) and issubclass(T.NotReady, SystemExit)
    r = R.TkRenderer(binary=server.path)
    try:
        for _ in range(2):
            with pytest.raises(T.NotReady, match="whatever the settings") as e:
                r.render(di, 0, bad)
            assert isinstance(e.value.__cause__, AudioUnitError)
            assert r.render(di, 0, X0).any()                                      # the process answers the next command
        assert r.renders == 4 and r.memory_mb() > 1
    finally:
        r.close()
    for mode in ("reuse", "fresh"):
        with pytest.raises(T.NotReady):
            R.open_session(lambda: R.TkRenderer(binary=server.path), di, bad, mode).render(bad)
    lines = []
    stopping = T.silence_stops(lambda: R.TkRenderer(binary=server.path), lines.append)()
    with pytest.raises(T.NotReady):
        stopping.render(di, 0, bad)
    stopping.close()
    assert len(lines) == 1 and lines[0].startswith("NOT READY: render 1, settings " + T.settings_sha(T.to_s(bad)))


def test_ready_and_then_zeros_are_the_settings_own_silence(server):
    np = pytest.importorskip("numpy")
    server.path.write_text(server.path.read_text().replace("np.stack([y, 0.5 * y]", 'np.stack([y, 0.5 * y] if state["parameters/outputGain"] != "-3.5" else [0 * y] * 2'))
    di, silent = np.ones(600, np.float32), {**X0, k(T.OUTPUT): "-3.5"}
    r = R.TkRenderer(binary=server.path)
    try:
        with pytest.raises(T.Silent, match="the settings themselves are silent"):
            r.render(di, 0, silent)
        assert r.render(di, 0, X0).any() and not r.render(di, 0, silent).any()
    finally:
        r.close()
    stopping = T.silence_stops(lambda: R.TkRenderer(binary=server.path), lambda line: None)()
    with pytest.raises(T.SilentTrial, match="SILENT RENDER: 1 of 1"):             # a process's first render too
        stopping.render(di, 0, silent)
    stopping.close()


def test_the_pre_roll_must_cover_the_zeros_every_render_starts_with(au, monkeypatch):
    monkeypatch.setattr(R, "build_server", lambda d: pytest.fail("a server was built"))
    for short in (0, 0.02, (R.LEAD_ZEROS - 1) / R.SR):
        with pytest.raises(ValueError, match="zero samples"):
            R.TkRenderer(preroll_s=short)
        with pytest.raises(ValueError, match="zero samples"):
            R.TkRenderer(binary="a server", preroll_s=short)
    R.TkRenderer(binary="a server", preroll_s=R.LEAD_ZEROS / R.SR)
    assert T.PREROLL_S * R.SR > 50 * R.LEAD_ZEROS and "1,280" in R.SERVER.read_text()


def test_a_crash_and_a_muted_start_are_runtime_errors(au, monkeypatch):
    import numpy as np
    from match.renderer_au import AudioUnitError

    assert issubclass(AudioUnitError, RuntimeError)
    di, pre, zeros = np.ones(R.SR, np.float32), int(T.PREROLL_S * R.SR), {"n": 0}

    def play(self, x32, edits):
        y = np.stack([x32, x32], axis=1)
        y[:pre + zeros["n"]] = 0
        return y
    monkeypatch.setattr(FakeAU, "play", play)
    r = R.TkRenderer()
    for zeros["n"] in (0, T.MORGAN_LATENCY, R.ZERO_RUN):
        r.render(di, 0, X0)
    zeros["n"] = R.ZERO_RUN + 1
    with pytest.raises(RuntimeError, match="muted"):
        r.render(di, 0, X0)
    monkeypatch.setattr(FakeAU, "play", lambda self, x32, edits: np.ones((pre + 10, 2)))
    with pytest.raises(RuntimeError, match="samples"):
        r.render(di, 0, X0)


def test_a_closed_gate_is_not_a_muted_start():
    np = pytest.importorskip("numpy")
    di = np.full(R.SR, 1e-4, np.float32)                         # -80 dBFS, then a note at -20
    di[24000:] = 0.1
    y = np.where(np.arange(R.SR) < 24100, 0.0, 1.0)
    s = T.stub_settings()
    assert R.muted_until(di, y, s) == 24100                      # no gate: nothing explains the zeros
    gate = {**s, T.GATE[0]: "true", T.GATE[1]: "-60", "parameters/inputGain": "0"}
    assert R.muted_until(di, y, gate) is None
    assert R.muted_until(di, y, {**gate, T.GATE[1]: "-96"}) == 24100    # the input was over the threshold all along
    assert R.muted_until(di, y, {**gate, T.GATE[1]: "0"}) is None        # a gate that never opens explains any of it
    assert R.muted_until(di, np.zeros(R.SR), s) is None                  # silence is the other rule's


def test_a_session_in_both_modes(au, monkeypatch):
    import numpy as np

    made = []

    def make():
        made.append(R.TkRenderer())
        return made[-1]
    di = np.ones(600, np.float32)
    x = {**X0, k(T.EQ_BANDS[0]): "1"}
    s = R.open_session(make, di, x)
    assert type(s) is T.Session and s.render(x).all() and s.render(x).all()
    s.close()
    assert [r.renders for r in made] == [3] and made[0].r.closed
    made.clear()
    s = R.open_session(make, di, x, "fresh")
    s.render(x), s.render(x)
    assert [r.renders for r in made] == [2, 2] and s.renders == 4 and all(r.r.closed for r in made)


# --- the recipe and the seals ---------------------------------------------------------------------------------------------------------

@pytest.fixture
def sealed(tmp_path, monkeypatch, folder):
    """The draw, the recipe, the factory record and a ledger entry that seals them, under a test's own data root."""
    monkeypatch.setattr(R, "_ENTRY", None)
    data, book = tmp_path / "data", {}
    T.stub_draw(data)
    monkeypatch.setattr(T, "board_entry", lambda: book.get("entry"))
    book["entry"] = T.stub_entry("C0")
    R.write_factory(data)
    T.path_of("recipe", data).write_text(json.dumps({
        "schema": "tk-recipe-1", "bundle": "Tone King Imperial MKII X.component", "plugin_version": "1.0.0", "server_sha256": "s",
        "isolate": True, "preroll_s": 1.5, "average_sha256": "a"}))
    book["entry"] = {**T.stub_entry("A1", data), T.KEY_RECIPE: {"recipe_sha256": "the first", R.SEAL_FACTORY: R._sha(T.path_of(
        "factory", data))}, T.KEY_RECIPE_3: {R.SEAL_RECIPE: R._sha(T.path_of("recipe", data))}}
    return types.SimpleNamespace(data=data, book=book)


def test_the_recipe_is_written_once_and_holds_the_renderer(tmp_path, monkeypatch, au):
    from learn import confirm_run as CR
    from learn import morgan_edition as ME

    avg, waited = tmp_path / "avg.npy", []
    avg.write_bytes(b"avg")
    real = R.TkRenderer
    monkeypatch.setattr(R, "_launch", lambda log: waited.append("launch"))
    monkeypatch.setattr(R, "TkRenderer", lambda *a, **kw: waited.append("open") or real(*a, **kw))
    monkeypatch.setattr(CR, "AVERAGE", avg)
    monkeypatch.setattr(T, "board_entry", lambda: None)
    with pytest.raises(SystemExit, match=T.KEY):
        R.write_recipe(tmp_path)
    assert waited == []
    monkeypatch.setattr(T, "board_entry", lambda: T.stub_entry("C0"))
    rec = R.write_recipe(tmp_path)
    assert waited == ["launch", "open"]                          # LAUNCH_RULE, then the plugin
    assert rec == json.loads(T.path_of("recipe", tmp_path).read_text()) and T.record_problems("recipe", rec) == []
    assert rec["bundle"] == "Tone King Imperial MKII X.component" and rec["server_sha256"] == R._sha(R.SERVER) != ME.server_sha256()
    assert T.path_of("recipe", tmp_path).name == "recipe-3.json" and not any(
        T.path_of(n, tmp_path).exists() for n in ("recipe_first", "recipe_second"))
    assert (rec["plugin_version"], rec["isolate"], rec["preroll_s"]) == ("1.0.0", True, T.PREROLL_S)
    with pytest.raises(SystemExit, match="written once"):
        R.write_recipe(tmp_path)
    assert waited == ["launch", "open"]
    assert rec["code_sha256"] == {f: R._sha(REPO / f) for f in (
        "match/renderer_au.py", "packs/layout.py", "learn/tk_render.py")}

    entry = {T.KEY_RECIPE_3: {R.SEAL_RECIPE: R._sha(T.path_of("recipe", tmp_path))}}
    R.check_recipe(R.TkRenderer(), tmp_path, entry)

    def refused(match, change=lambda rr: None, entry=entry, rr=None):
        rr = rr or R.TkRenderer()
        change(rr)
        with pytest.raises(SystemExit, match=match):
            R.check_recipe(rr, tmp_path, entry)
    refused("isolating", lambda rr: setattr(rr.r, "isolate", False))
    refused("plugin_version", lambda rr: setattr(rr.r, "version", "1.0.1"))
    refused("bundle", lambda rr: setattr(rr.r, "triple", dict(ME.X_AUDIO_UNIT)))
    refused("server_sha256", rr=R.TkRenderer(binary="another server"))
    refused("preroll_s", rr=R.TkRenderer(preroll_s=0.5))
    refused("sealed", entry={T.KEY_RECIPE_3: {R.SEAL_RECIPE: "0"}})
    for old in ("phase_board_tk_recipe", "phase_board_tk_recipe_2"):              # the earlier recipes' keys open nothing
        refused("sealed", entry={old: entry[T.KEY_RECIPE_3]})
    refused("server_sha256", lambda rr: setattr(rr, "server_sha256", ME.server_sha256()))
    refused("sealed", entry=T.stub_entry("A1"))
    sha = R._sha
    for f in R.CODE:
        monkeypatch.setattr(R, "_sha", lambda p, f=f: "edited" if pathlib.Path(p) == REPO / f else sha(p))
        refused(f"{f} is another file")
    monkeypatch.setattr(R, "_sha", sha)
    got = R.recipe_of(R.TkRenderer())
    assert R.recipe_refusal(rec, got) is None
    assert "another file" in R.recipe_refusal({n: v for n, v in rec.items() if n != "code_sha256"}, got)
    avg.write_bytes(b"another")
    refused("average_sha256")


# --- Tone King's own server (2026-12-24) -----------------------------------------------------------------------------------------------

SHARED = REPO / "learn" / "au_render_server_bounded.swift"
SHARED_SHA = "a4bff5118236e81b088c9f33cb945fd9fd770a92c5a327d00aa7a3653a2dfd3c"     # Morgan's sealed render path (phase_product_render_path)


def test_the_shared_server_is_untouched_and_tone_king_has_one_server():
    from learn import morgan_edition as ME

    assert R._sha(SHARED) == SHARED_SHA == ME.server_sha256() and ME.BOUNDED_SERVER_SOURCE == SHARED != R.SERVER
    assert [p.name for p in sorted((REPO / "learn").glob("*.swift"))] == [R.SERVER.name.replace("offline", "bounded"), R.SERVER.name]


def code_of(path):
    """A Swift file without its comments: what a comment says is no proof."""
    return re.sub(r"[ \t]*//[^\n]*", "", path.read_text())


def body_of(src, head):
    """The text of the top-level function that starts with `head`."""
    at = src.index(head)
    return src[at:src.index("\n}\n", at)]


def test_the_server_says_it_renders_offline_before_it_allocates():
    """The cause of the silent renders, read from the source: every instance is told so before its first allocation, once, and
    nothing turns it off again."""
    ours = code_of(R.SERVER)
    made = body_of(ours, "func open() -> AUAudioUnit {")
    assert made.index("made.isRenderingOffline = true") < made.index("return made") and "allocateRenderResources" not in made
    assert re.findall(r"isRenderingOffline\s*=\s*(\w+)", ours) == ["true"]
    assert ours.count("AUAudioUnit.instantiate(") == made.count("AUAudioUnit.instantiate(") == 1
    assert re.findall(r"\bunit(?:: AUAudioUnit!)? = (\S+)", ours) == ["open()", "nil", "open()"]
    assert ours.index("unit: AUAudioUnit! = open()") < ours.index("allocateRenderResources()")


def test_a_state_is_written_once_and_nothing_waits_or_repeats():
    ours = code_of(R.SERVER)
    load = body_of(ours, "func load(")
    assert ours.count("fullState = ") == 1 and "CFRunLoop" not in ours and "STATE_WRITES" not in ours and "PRIME" not in ours
    steps = ["unit.deallocateRenderResources()", "unit.fullState = state", "unit.allocateRenderResources()", "for block in 1...READY_LIMIT",
             "unit.renderBlock(", "if sounds {", "unit.deallocateRenderResources()", "unit.allocateRenderResources()", "unit.reset()",
             "return .sounds(block)", "return .notReady"]
    at = -1
    for step in steps:
        at = load.index(step, at + 1)
    loop = ours[ours.index("while let line = readLine("):]
    new, loaded, played = loop.index("unit = open()"), loop.index("switch load(state)"), loop.index("while rendered < total")
    assert new < loaded < played and loop.count("load(state)") == 1
    told = loop[loop.index("case .notReady:"):played]                             # a plugin that never sounded is never rendered
    assert told.index("NOT READY: ") < told.index("continue") < told.index("}") and R.NOT_READY == "render failed: NOT READY"


@pytest.mark.skipif(sys.platform != "darwin" or shutil.which("swiftc") is None, reason="needs swiftc on macOS")
def test_our_server_compiles(tmp_path):
    binary = R.build_server(tmp_path)
    assert binary.exists() and binary.stat().st_size > 0


PLUGIN = pathlib.Path("/Library/Audio/Plug-Ins/Components/Tone King Imperial MKII X.component")


@pytest.mark.skipif(not PLUGIN.exists() or shutil.which("swiftc") is None or not os.environ.get("TK_PLUGIN_TESTS"),
                    reason="renders on the installed plugin: set TK_PLUGIN_TESTS=1, with no other render running")
def test_a_channel_change_with_the_effects_section_off_sounds_on_the_first_render():
    """The state that stayed silent on both earlier servers, as a process's first render and straight after the plugin's own state.
    3 renders."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    di = (0.1 * np.sin(2 * np.pi * 220 * np.arange(R.SR // 2) / R.SR)).astype(np.float32)

    def edits(channel, section):
        return {"edits": [["ampParameters", "ampChannel", channel], ["postFXParameters", "sectionActive", section]]}
    for before in ((), (("false", "true"),)):
        r = R.TkRenderer()
        try:
            for state in (*before, ("true", "false")):
                assert np.any(r.r.render(di, edits(*state)).audio), (before, state)
        finally:
            r.close()


@pytest.fixture
def built(monkeypatch, folder):
    """The renderer with the Audio Unit taken out but its server's build left in. -> the sources compiled."""
    pytest.importorskip("numpy")
    sys.path.insert(0, str(REPO / "scripts"))
    import _swift
    from match import renderer_au

    sources = []

    def compile_swift(source, output):
        sources.append(pathlib.Path(source))
        pathlib.Path(output).write_text("binary")
        return types.SimpleNamespace(returncode=0), None
    monkeypatch.setattr(_swift, "compile_swift", compile_swift)
    monkeypatch.setattr(R, "_au_class", lambda: FakeAU)
    monkeypatch.setattr(renderer_au.AudioUnitRenderer, "__init__", lambda *a, **kw: pytest.fail("another renderer was opened"))
    return sources


def test_the_default_renderer_runs_our_server_only(built, monkeypatch, tmp_path):
    from learn import confirm_run as CR

    avg = tmp_path / "avg.npy"
    avg.write_bytes(b"avg")
    monkeypatch.setattr(CR, "AVERAGE", avg)
    monkeypatch.setattr(R, "_ENTRY", None)
    rec = R.recipe_of(R.TkRenderer())
    path = T.path_of("recipe", tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(rec))
    monkeypatch.setattr(T, "board_entry", lambda: {T.KEY_RECIPE_3: {R.SEAL_RECIPE: R._sha(path)}})
    rr = R.new_renderer(tmp_path)
    assert built == [R.SERVER] * 2 and rec["server_sha256"] == R._sha(R.SERVER)
    assert pathlib.Path(rr.r.kw["binary"]).name == R.SERVER.stem and pathlib.Path(rr.r.kw["binary"]).exists()
    rr.close()
    assert not pathlib.Path(rr.r.kw["binary"]).parent.exists()


def test_a1_renders_through_the_default_renderer_only(sealed, built, monkeypatch):
    T.install_stubs(monkeypatch, "tk_route", "tk_fit")
    opened = []
    monkeypatch.setattr(R, "_launch", lambda log: lambda: None)
    monkeypatch.setattr(R, "starting_values", lambda keys: ({}, None))
    monkeypatch.setattr(R, "check_recipe", lambda rr, data, entry: opened.append(rr))
    rec = R.check(sealed.data, log=lambda m: None)
    assert opened and all(isinstance(rr, R.TkRenderer) for rr in opened) and rec["renders"] == sum(rr.renders for rr in opened)
    assert set(built) == {R.SERVER} and len(built) == len(opened)


def test_no_tone_king_module_names_another_renderer():
    """A1, A2, the search and the fits have one way to the plugin: `new_renderer`."""
    others = ("AudioUnitRenderer(", "EditionRenderer", "renderer_class", "build_bounded_server", "au_render_server_bounded", "K.Renderer",
              "knob_ceiling.Renderer", "ToneKingRenderer", "server_sha256()")
    for name in ("tk_render", "tk_route", "tk_fit"):
        src = (REPO / "learn" / f"{name}.py").read_text()
        assert [o for o in others if o in src] == [], name
        assert len(re.findall(r"\bTkRenderer\(", src)) == (2 if name == "tk_render" else 0)     # new_renderer and write_recipe


def test_morgans_recipe_check_is_another_one(monkeypatch, au, tmp_path):
    """A Tone King renderer never passes as Morgan's: direct_stems.check_recipe is as it was."""
    from learn import direct_stems as DS
    from learn import pretrain_set as PS

    monkeypatch.setattr(PS, "OUT", tmp_path)
    with pytest.raises(SystemExit):
        DS.check_recipe(R.TkRenderer())


def test_the_default_make_checks_every_renderer_and_reads_the_ledger_once(sealed, au, monkeypatch):
    reads, checked = [], []
    monkeypatch.setattr(T, "board_entry", lambda: reads.append(1) or sealed.book["entry"])
    monkeypatch.setattr(R, "check_recipe", lambda rr, data, entry: checked.append((rr, data, entry)))
    a, b = R.new_renderer(), R.new_renderer()
    assert len(reads) == 1 and [c[0] for c in checked] == [a, b] and checked[0][2] is sealed.book["entry"]
    made = []
    monkeypatch.setattr(R, "check_recipe", lambda rr, data, entry: made.append(rr) or R._stop("not the recipe"))
    with pytest.raises(SystemExit, match="not the recipe"):
        R.new_renderer()
    assert made[0].r.closed


def test_the_factory_record_is_written_once_and_read_sealed(sealed):
    f = R.load_factory(sealed.data)
    assert f == R.factory_doc()
    with pytest.raises(SystemExit, match="written once"):
        R.write_factory(sealed.data)
    T.path_of("factory", sealed.data).write_text(json.dumps({**f, "left_out": {}}))
    with pytest.raises(SystemExit, match="sealed"):
        R.load_factory(sealed.data)
    sealed.book["entry"] = None
    with pytest.raises(SystemExit, match=T.KEY):
        R.write_factory(sealed.data / "other")


# --- the latency -------------------------------------------------------------------------------------------------------------------

def test_the_latency_is_the_impulses_first_arrival():
    np = pytest.importorskip("numpy")
    y = np.full(48000, 1e-4)
    y[24000 + 57:24000 + 70] = np.linspace(0.2, 1.0, 13)
    assert R.arrival(y, 24000) == (57, 69) and R.arrival(-y, 24000) == (57, 69)
    with pytest.raises(RuntimeError, match="stand out"):
        R.arrival(np.full(48000, 0.1), 24000)
    with pytest.raises(RuntimeError, match="stand out"):
        R.arrival(np.zeros(48000), 24000)
    for bad in (np.nan, np.inf):
        for at in (100, 24060):
            z = y.copy()
            z[at] = bad
            with pytest.raises(RuntimeError, match="NaN or infinity"):
                R.arrival(z, 24000)


class Plugin:
    """A made-up plugin for A1: a delay, and every render scaled by `gain(settings)` and its output gain in dB (`out`: how
    much of it is heard); `carry` adds the last setting's."""

    def __init__(self, gain, delay=60, carry=0.0, out=1.0):
        self.gain, self.delay, self.carry, self.last, self.renders, self.closed, self.calls = gain, delay, carry, None, 0, False, []
        self.out = out

    def render(self, di32, select, x):
        import numpy as np

        s = T.to_s(x)
        g, self.renders = self.gain(s, self.renders), self.renders + 1
        self.calls.append(s)
        g, self.last = g + (self.carry and self.carry * abs((g if self.last is None else self.last) - g)), g
        g = g * 10 ** (self.out * float(s[T.OUTPUT]) / 20)
        y = g * np.concatenate([np.zeros(self.delay), np.asarray(di32, np.float64)])[:len(di32)]
        return T.heard(di32, y, self.renders == 1)

    def close(self):
        self.closed = True


def place(key, v):
    """A searched key's value on 0 to 1."""
    kind, lo, hi, vals = T.SPEC[key]
    if kind == "switch":
        return float(v == "true")
    if kind == "cat":
        return int(v) / 5
    return math.log(float(v) / lo) / math.log(hi / lo) if kind == "log" else (float(v) - lo) / (hi - lo)


def hears_all(s, n=0, but=()):
    """A gain that every searched key moves by enough for `stub_judge`, except those in `but`."""
    base = T.stub_settings()
    return 0.3 * math.exp(sum(0.06 * (place(key, s[key]) - place(key, base[key])) for key in T.SEARCHED if key not in but))


def test_the_latency_is_read_through_the_gateless_start(sealed):
    pytest.importorskip("numpy")
    made = []

    def make():
        made.append(Plugin(hears_all, delay=61))
        return made[-1]
    start = {**R._start_of(CLEAN, R.load_factory(sealed.data)), k(T.GATE[0]): "true"}
    assert R._latency(make, start) == (61, 61) and [p.renders for p in made] == [2]
    assert {s[T.GATE[0]] for s in made[0].calls} == {"false"}


# --- A1 ------------------------------------------------------------------------------------------------------------------------------

@pytest.fixture
def a1(sealed, monkeypatch):
    """check() on U2's and U3's stand-ins and a made-up plugin. -> run(gain, delay, carry, rerun) and what it opened."""
    pytest.importorskip("numpy")
    stubs = T.install_stubs(monkeypatch, "tk_route", "tk_fit")
    opened, lags = [], []
    judge = stubs["tk_route"].half_judge
    monkeypatch.setattr(stubs["tk_route"], "half_judge", lambda x32, ref, lag, latency: lags.append(latency) or judge(
        x32, ref, lag, latency))

    def run(gain=hears_all, rerun=False, **kw):
        opened.clear()

        def make():
            opened.append(Plugin(gain, **kw))
            return opened[-1]
        return R.check(sealed.data, make=make, rerun=rerun, log=lambda line: None)
    return types.SimpleNamespace(run=run, opened=opened, lags=lags, data=sealed.data, book=sealed.book)


def starts_of(data):
    return {s: T.to_s(R._start_of(s, R.load_factory(data))) for s in T.TKR_STATES}


def test_a1s_record_from_made_up_renders(a1):
    rec = a1.run()
    assert T.record_problems("a1", rec) == [] and rec == json.loads(T.path_of("a1", a1.data).read_text())
    assert R.a1_code(rec) == "TKR-ok" and rec["failures"] == [] and rec["latency"] == 60 and set(a1.lags) == {60}
    assert [r["state"] for r in rec["fresh"]] == list(T.TKR_STATES) == [r["state"] for r in rec["reuse"]]
    assert all(r["ln"] == 0 and r["bit_exact"] and r["db"] == R.NULL_FLOOR_DB for r in rec["fresh"])
    assert sorted(r["key"] for r in rec["keys"]) == sorted(T.SEARCHED) and all(r["moved"] for r in rec["keys"])
    draw = json.loads(T.path_of("draw", a1.data).read_text())
    assert rec["units"] == T.a1_units(draw) and rec["draw_sha256"] == R._sha(T.path_of("draw", a1.data))
    assert rec["recipe_sha256"] == a1.book["entry"][T.KEY_RECIPE_3][R.SEAL_RECIPE]
    starts = starts_of(a1.data)
    plan = T.move_plan(starts, R.load_factory(a1.data)["lists"])
    assert rec["renders"] == T.a1_renders(plan, starts) == sum(p.renders for p in a1.opened)
    assert all(p.closed for p in a1.opened) and set(rec["seconds_per_render"]) == {"reuse", "fresh"}
    assert R.load_config(a1.data) == {"code": "TKR-ok", "mode": "reuse", "latency": 60, "dropped": []}
    assert rec["not_sent"] == R.unsent() and rec["not_sent_start"]["values"] == {} and rec["not_sent_start"]["error"]
    assert rec["output_gain"]["asked_db"] == -6 == round(rec["output_gain"]["db"], 9)
    assert (rec["hold_a2"], rec["before_a2"]) == (False, [])


def test_a1_names_what_it_does_not_send_and_refuses_an_unknown_control(a1, monkeypatch):
    lines = []
    R.check(a1.data, make=lambda: Plugin(hears_all), log=lines.append)
    assert any(line.startswith("not sent") and all(key in line for key in T.keys_of(T.NEVER)) for line in lines)
    T.path_of("a1", a1.data).unlink()
    monkeypatch.setattr(R, "unsent", lambda: R._stop("a control that no render sends"))
    with pytest.raises(SystemExit, match="no render sends"):
        a1.run()
    assert a1.opened == [] and T.last_record("a1", a1.data) is None


def test_a1_renders_in_the_declared_form(a1):
    """Fresh: the same settings twice in a process of its own. Reused: the state, another state, the state again."""
    a1.run()
    starts = starts_of(a1.data)
    assert [p.calls for p in a1.opened[1:7]] == [[starts[s]] * 2 for s in T.TKR_STATES for _ in range(2)]
    quieter = {**starts[LEAD], T.OUTPUT: f"{float(starts[LEAD][T.OUTPUT]) - 6:g}"}      # the output gain's reading
    assert [p.calls for p in a1.opened[7:10]] == [
        [starts[CLEAN], starts[CRUNCH], starts[CLEAN]], [starts[CRUNCH], quieter, starts[CRUNCH]],
        [starts[LEAD], starts[CLEAN], starts[LEAD]]]
    assert all(len(p.calls) == 2 and p.calls[0] == p.calls[1] for p in a1.opened[10:])


def test_a_key_the_judge_does_not_hear_is_dropped(a1):
    """Dropped: J0 does not move. Moved and dropped are read apart: one is the plugin's, the other the judge's."""
    quiet, deaf = T.EQ_BANDS[4], T.PHASE

    def gain(s, n):
        return hears_all(s, but=(quiet, deaf)) * (1 + 1e-5 * (s[quiet] != starts[CLEAN][quiet]))
    starts = starts_of(a1.data)
    rec = a1.run(gain)
    by = {r["key"]: r for r in rec["keys"]}
    assert by[quiet]["moved"] and 0 < abs(by[quiet]["ln"]) <= T.SEARCH_TOL and by[quiet]["db"] > R.NULL_FLOOR_DB
    assert not by[deaf]["moved"] and by[deaf]["ln"] == 0 and by[deaf]["db"] == R.NULL_FLOOR_DB
    assert R.a1_code(rec) == "TKR-ok" and R.load_config(a1.data)["dropped"] == sorted([quiet, deaf])
    assert 0 < by[quiet]["apart"] <= T.SEARCH_TOL and by[deaf]["apart"] == 0          # neither changed the sound: no hold
    assert rec["hold_a2"] is False and R.dropped_apart(rec) == {}


def reflected(a1, key):
    """A gain under which `key`'s move, and only it, takes the render to the other side of what `stub_judge` wants, as far from it."""
    import numpy as np

    from learn import tk_fit

    at, unit = starts_of(a1.data)[CLEAN], T.a1_units(json.loads(T.path_of("draw", a1.data).read_text()))[CLEAN]
    di = np.asarray(tk_fit.unit_inputs(unit)[0], np.float64)
    half = np.concatenate([np.zeros(60), di])[:len(di) // 2] * hears_all(at, but=(key,)) * 10 ** (float(at[T.OUTPUT]) / 20)
    over = (0.75 / math.sqrt(float(np.mean(half ** 2)))) ** 2
    return over, lambda s, n: hears_all(s, but=(key,)) * (over if s[key] != at[key] and T.channel_of(s) == "rhythm" else 1)


def test_a_dropped_key_that_changed_the_sound_holds_a2(a1):
    """N1: the move lands as far from the recording as its twin. The key is dropped by the sealed rule, and A2 is held."""
    key = T.EQ_BANDS[5]
    over, gain = reflected(a1, key)
    renders = T.a1_renders(T.move_plan(starts_of(a1.data), R.load_factory(a1.data)["lists"]), starts_of(a1.data))
    rec = a1.run(gain)
    row = next(r for r in rec["keys"] if r["key"] == key)
    assert abs(row["ln"]) < 1e-9 and row["moved"] and R.load_config(a1.data)["dropped"] == []    # KEY_AMEND_4: it stays
    assert row["apart"] == pytest.approx(abs(math.log(over)) / (0.01 + abs(math.log(over)) / 2), rel=1e-6) and row["apart"] > 1
    assert R.a1_code(rec) == "TKR-ok" and rec["renders"] == renders                   # beside the cell, no render more
    assert rec["hold_a2"] is True and R.dropped_apart(rec) == {key: row["apart"]}
    assert len(rec["before_a2"]) == 1 and rec["before_a2"][0].startswith("orchestrator: hold A2") and key in rec["before_a2"][0]
    path = T.path_of("a1", a1.data)
    assert key in T.hold_refusal(json.loads(path.read_text()), R._sha(path))
    assert all(r["apart"] > T.SEARCH_TOL for r in rec["keys"])                        # each other key's too: relative to its own twin


def test_apart_is_read_against_the_twin_on_the_same_input_at_the_measured_latency(a1, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import tk_fit, tk_route

    real, asked = tk_route.apart_judge, []

    def apart_judge(x32, latency):
        judge = real(x32, latency)
        return lambda y, twin: asked.append((x32, latency, np.array_equal(y, twin))) or judge(y, twin)
    monkeypatch.setattr(tk_route, "apart_judge", apart_judge)
    rec = a1.run(lambda s, n: hears_all(s, but=(T.PHASE,)), delay=71)
    assert len(asked) == len(rec["keys"]) == 53 and {latency for _, latency, _ in asked} == {71} == {rec["latency"]}
    for (x32, _, same), row in zip(asked, rec["keys"]):
        assert np.array_equal(x32, tk_fit.unit_inputs(rec["units"][row["state"]])[0])
        assert same is (row["key"] == T.PHASE) and (row["apart"] == 0) is same


def test_what_a_dropped_key_needs_not_to_hold():
    def rec(ln, apart):
        return {"output_gain": {"asked_db": -6.0, "db": -6.0}, "keys": [{"key": "k", "ln": ln, "apart": apart, "moved": True, "db": -9.0}]}
    tol = T.SEARCH_TOL
    assert not R.holds_a2(rec(tol, tol)) and R.holds_a2(rec(-tol, 1.01 * tol)) and not R.holds_a2(rec(1.01 * tol, 0.5))
    assert R.holds_a2(rec(0.0, None)) and "k not read" in R.before_a2(rec(0.0, None))[0]
    assert not R.holds_a2(rec(None, None))                                            # silent: moved, not dropped
    assert R.apart_of(0.1, 0.5) == 0.2 and R.apart_of(math.inf, 0.5) is R.apart_of(0.1, math.inf) is R.apart_of(0.1, 0.0) is None


def test_a_dead_drive_stops(a1):
    dead = T.KEY_STOP_KEYS[-1]
    rec = a1.run(lambda s, n: hears_all(s, but=(dead,)))
    assert R.a1_code(rec) == "TKR-key-stop"
    with pytest.raises(SystemExit, match="TKR-key-stop"):
        R.load_config(a1.data)


def test_a_carried_setting_makes_every_evaluation_fresh(a1):
    rec = a1.run(carry=2.0)
    assert any(abs(r["ln"]) > T.SEARCH_TOL for r in rec["reuse"]) and all(r["ln"] == 0 for r in rec["fresh"])
    assert R.a1_code(rec) == "TKR-carry" and R.load_config(a1.data)["mode"] == "fresh"


def test_a_moved_key_that_goes_silent_has_moved(a1):
    key = T.CHANNEL_KNOBS["rhythm"][0]
    at = starts_of(a1.data)[CLEAN][key]
    rec = a1.run(lambda s, n: hears_all(s) * (s[key] == at or T.channel_of(s) == "lead"))
    row = next(r for r in rec["keys"] if r["key"] == key)
    assert (row["moved"], row["ln"], row["db"], row["apart"]) == (True, None, None, None) and not rec["hold_a2"]
    assert (row["moved"], row["ln"], row["db"]) == (True, None, None) and R.a1_code(rec) == "TKR-ok"
    assert key not in R.load_config(a1.data)["dropped"]


def test_a_silent_state_or_a_crash_is_a_named_fault_and_one_rerun_follows(a1):
    with pytest.raises(SystemExit, match="follows TKR-fault"):
        a1.run(rerun=True)
    rec = a1.run(lambda s, n: hears_all(s) * (T.channel_of(s) != "lead"))
    assert len(rec["failures"]) == 1 and LEAD in rec["failures"][0] and "silent" in rec["failures"][0] and rec["keys"] == []
    assert R.a1_code(rec) == "TKR-fault" and T.record_problems("a1", rec) == []
    with pytest.raises(SystemExit, match="TKR-fault"):
        R.load_config(a1.data)
    with pytest.raises(SystemExit, match="written once"):
        a1.run()

    def crash(s, n):
        if s[T.PHASE] == "true":
            raise RuntimeError("the server stopped replying")
        return hears_all(s)
    again = a1.run(crash, rerun=True)
    assert "server stopped" in again["failures"][0] and T.PHASE in again["failures"][0] and 0 < len(again["keys"]) < 53
    assert T.last_record("a1", a1.data) == T.path_of("a1_rerun", a1.data) and json.loads(
        T.path_of("a1", a1.data).read_text()) == rec
    with pytest.raises(SystemExit, match="written once"):
        a1.run(rerun=True)


@pytest.mark.parametrize("out, db", [(0.0, 0.0), (0.9, -5.4), (1.1, -6.6)])
def test_an_output_gain_that_is_not_heard_as_asked_holds_a2(a1, out, db):
    """Beside the cell: TKR stays ok, and the orchestrator is told."""
    rec = a1.run(out=out)
    assert R.a1_code(rec) == "TKR-ok" and rec["renders"] == 2 * 6 + 9 + 2 + 106 + 2 * twins_of(a1.data)
    assert math.isclose(rec["output_gain"]["db"], db, abs_tol=1e-9) and rec["hold_a2"] is True
    assert [line for line in rec["before_a2"] if line.startswith("orchestrator: hold A2")] == rec["before_a2"]
    assert R.load_config(a1.data)["code"] == "TKR-ok"


def twins_of(data):
    starts = starts_of(data)
    return (T.a1_renders(T.move_plan(starts, R.load_factory(data)["lists"]), starts) - sum(T.A1_COUNT.values())) // 2


@pytest.mark.parametrize("tkr", ["ok", "drops a key", "carry", "fault"])
def test_the_recheck_has_a_record_of_its_own_and_says_what_phase_b_waits_for(a1, tkr, monkeypatch, capsys):
    """RECHECK_RULE: the sealed records and the searches' configuration are not touched."""
    first = a1.run()
    late = T.path_of("late_check", a1.data)
    late.parent.mkdir(parents=True, exist_ok=True)
    late.write_text(json.dumps({"verdict": "PASS", "key_put_back": {}, "rows": []}))
    e = a1.book["entry"]
    e[T.KEY_READINGS] = {"a1_sha256": R._sha(T.path_of("a1", a1.data)), "late_check_sha256": R._sha(late)}
    e[T.KEY_CHECK] = {"tkr": "TKR-ok", "tks": "TKS-works", "hold_b": None, "a1_sha256": e[T.KEY_READINGS]["a1_sha256"]}
    was = T.search_config(a1.data)
    gain = {"drops a key": lambda s, n: hears_all(s, but=(T.PHASE,)), "fault": lambda s, n: 0.0}.get(tkr, hears_all)
    real = R.check
    monkeypatch.setattr(R, "check", lambda data, recheck: real(data, make=lambda: Plugin(gain, carry=2.0 * (tkr == "carry")), log=lambda m: None, recheck=recheck))
    R.main(["--data-dir", str(a1.data), "check", "--recheck"])
    row = json.loads(capsys.readouterr().out)[T.KEY_RECHECK]
    path = T.path_of("a1_recheck", a1.data)
    assert row == {"tkr": {"carry": "TKR-carry", "fault": "TKR-fault"}.get(tkr, "TKR-ok"), "same_config": tkr == "ok", "a1_sha256": R._sha(path)}
    assert set(row) == set(T.SEAL_FIELDS[T.KEY_RECHECK]) and (T.recheck_refusal({**e, T.KEY_RECHECK: row}) is None) == (tkr == "ok")
    assert T.search_config(a1.data) == was and T.last_record("a1", a1.data) == T.path_of("a1", a1.data)
    assert json.loads(T.path_of("a1", a1.data).read_text()) == first
    with pytest.raises(SystemExit, match="a1-recheck.json is written once"):
        R.main(["--data-dir", str(a1.data), "check", "--recheck"])


def test_a_plugin_that_is_not_ready_fails_a1_on_a_moved_key_too(a1):
    """Not a key that moved: the plugin's fault, by its name (SILENCE_RULE)."""
    key = T.CHANNEL_KNOBS["rhythm"][0]
    at = starts_of(a1.data)[CLEAN][key]

    def gain(s, n):
        if s[key] != at and T.channel_of(s) == "rhythm":
            raise T.NotReady("the plugin did not sound")
        return hears_all(s)
    rec = a1.run(gain)
    assert R.a1_code(rec) == "TKR-fault" and key in rec["failures"][0] and rec["failures"][0].count("NotReady") == 1
    assert key not in [r["key"] for r in rec["keys"]]


def test_a_silent_lead_between_two_states_is_a_fault(a1):
    """A reused process that goes silent when the channel changes (2026-12-24): not a hold on the output gain only."""
    low = f"{float(starts_of(a1.data)[LEAD][T.OUTPUT]) - 6:g}"
    rec = a1.run(lambda s, n: 0.0 if s[T.OUTPUT] == low else hears_all(s))
    assert R.a1_code(rec) == "TKR-fault" and "reused after" in rec["failures"][0] and "silent" in rec["failures"][0]


def test_an_output_gain_that_could_not_be_measured_holds_a2(a1):
    low = f"{float(starts_of(a1.data)[LEAD][T.OUTPUT]) - 6:g}"
    rec = a1.run(lambda s, n: math.nan if s[T.OUTPUT] == low else hears_all(s))
    assert rec["output_gain"]["db"] is None and rec["hold_a2"] is True and "was not measured" in rec["before_a2"][0]
    assert R.a1_code(rec) == "TKR-ok"


def test_the_output_gains_step_is_near_enough_to_half_a_db():
    def hold(db):
        return R.holds_a2({"output_gain": {"asked_db": -6.0, "db": db}, "keys": []})
    assert not hold(-6.49) and not hold(-5.51) and hold(-6.51) and hold(-5.49) and hold(None)


@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_audio_that_is_not_finite_is_a_named_fault(a1, bad):
    """On a moved key, in a reused process and in the latency's render. The record is written: no inf or NaN reaches it."""
    key = T.EQ_BANDS[2]
    at = starts_of(a1.data)[CLEAN][key]
    path = T.path_of("a1", a1.data)
    seen = []

    def once(s, n):                                    # the third render of a process: only a reused one has it
        return bad if n == 2 else hears_all(s)
    for gain, where in ((lambda s, n: bad if s[key] != at else hears_all(s), None), (once, "reused after"),
                        (lambda s, n: bad, "the latency")):
        rec = a1.run(gain)
        assert len(rec["failures"]) == 1 and "NaN or infinity" in rec["failures"][0] and R.a1_code(rec) == "TKR-fault"
        assert where is None or where in rec["failures"][0]
        assert json.loads(path.read_text()) == rec
        seen.append(rec["failures"][0])
        path.unlink()
    assert all(p.closed for p in a1.opened) and len(set(seen)) == 3


def test_a_silent_reused_state_is_a_fault(a1):
    rec = a1.run(lambda s, n: 0.0 if n == 2 else hears_all(s))
    assert "silent" in rec["failures"][0] and "reused after" in rec["failures"][0] and R.a1_code(rec) == "TKR-fault"
    assert len(rec["fresh"]) == 3 and rec["reuse"] == []


def test_silent_moved_keys_and_the_untested_switch_are_shown_before_a2(a1, monkeypatch, capsys):
    """Beside the cell, through the command: a dropped key-stop key, the silent keys, the HF compensation."""
    silent, deaf, hf = T.CHANNEL_KNOBS["rhythm"][0], T.DRIVES[2], "ampParameters/hfComp"
    assert R.HF_COMP == hf
    at = starts_of(a1.data)[CLEAN]
    real = R.check

    def gain(s, n):
        g = hears_all(s, but=(deaf, hf)) * (s[silent] == at[silent] or T.channel_of(s) == "lead")
        return g * (1 + 1e-5 * (s[deaf] != at[deaf]))
    lines = []
    monkeypatch.setattr(R, "check", lambda data, rerun=False: real(data, make=lambda: Plugin(gain), log=lines.append))
    R.main(["--data-dir", str(a1.data), "check"])
    told = json.loads(capsys.readouterr().out)
    rec = json.loads(T.path_of("a1", a1.data).read_text())
    assert told["tkr"] == "TKR-ok" and told["silent"] == [silent] and told["hold_a2"] is False
    assert deaf in told["before_a2"][0] and told["before_a2"][1:] == rec["before_a2"] and len(rec["before_a2"]) == 2
    assert hf in rec["before_a2"][0] and "not tested with attenuation on" in rec["before_a2"][0]
    assert silent in rec["before_a2"][1] and set(rec["before_a2"]) <= set(lines)
    assert any(line.startswith(f"{silent} moved: ") and "the settings themselves are silent" in line for line in lines)
    assert next(r for r in rec["keys"] if r["key"] == hf)["db"] == R.NULL_FLOOR_DB


def test_fresh_repeats_that_differ_are_a_fault(a1):
    count = iter(range(10 ** 6))
    rec = a1.run(lambda s, n: hears_all(s) * (1 + 0.05 * (next(count) % 4 > 1)))
    assert rec["failures"] == [] and any(abs(r["ln"]) > T.SEARCH_TOL for r in rec["fresh"]) and R.a1_code(rec) == "TKR-fault"


def test_a_run_stopped_from_outside_writes_nothing(a1):
    def stop(s, n):
        if T.channel_of(s) == "lead":
            raise SystemExit("DISK GUARD")
        return hears_all(s)
    with pytest.raises(SystemExit, match="DISK"):
        a1.run(stop)
    assert T.last_record("a1", a1.data) is None and all(p.closed for p in a1.opened)
    assert R.a1_code(a1.run()) == "TKR-ok"


def test_what_counts_as_moved():
    exact, loose = {"bit_exact": True, "db": R.NULL_FLOOR_DB}, {"bit_exact": False, "db": -90.0}
    assert not R.has_moved(True, R.NULL_FLOOR_DB, exact) and R.has_moved(False, -140.0, exact)
    assert R.has_moved(False, -80.0, loose) and not R.has_moved(False, -90.0, loose) and not R.has_moved(True, -300.0, loose)


def test_the_difference_in_db():
    np = pytest.importorskip("numpy")
    y = np.ones(100)
    assert R.relative_db(y, y) == R.NULL_FLOOR_DB and math.isclose(R.relative_db(1.1 * y, y), -20, abs_tol=1e-9)


def test_a1_refuses_until_its_seals_are_on_main(a1):
    good = a1.book["entry"]

    def refused(entry, match):
        a1.book["entry"] = entry
        with pytest.raises(SystemExit, match=match):
            a1.run()
        assert a1.opened == [] and T.last_record("a1", a1.data) is None
    refused(None, T.KEY)
    refused({}, T.KEY)
    refused({**good, T.KEY: {**good[T.KEY], "declared": "another"}}, T.KEY)
    for key in (T.KEY_RECIPE, "phase_board_tk_recipe_2", T.KEY_RECIPE_3, T.KEY_FIT_DRAW):
        refused({n: v for n, v in good.items() if n != key}, key)
    for key, field in ((T.KEY_RECIPE_3, R.SEAL_RECIPE), (T.KEY_RECIPE, R.SEAL_FACTORY)):
        refused({**good, key: {**good[key], field: "0"}}, field)
    refused({**good, T.KEY_FIT_DRAW: {"sha256": "0"}}, T.KEY_FIT_DRAW)
    a1.book["entry"] = good
    assert R.a1_code(a1.run()) == "TKR-ok"


def test_the_command_says_no_separation_beside_it(capsys):
    with pytest.raises(SystemExit) as e:
        R.main(["check", "--help"])
    assert e.value.code == 0 and "Never start a separation" in " ".join(capsys.readouterr().out.split())
    assert "Never run a separation beside A1" in R.__doc__


def test_the_command_refuses_too(a1, monkeypatch):
    """`python -m learn.tk_render check`, with no test renderer: nothing is opened, nor the machine waited for."""
    monkeypatch.setattr(R, "TkRenderer", lambda *a, **kw: pytest.fail("the plugin was opened"))
    monkeypatch.setattr(R, "_launch", lambda log: pytest.fail("it waited for a slot"))
    a1.book["entry"] = None
    for argv in (["check"], ["check", "--rerun"], ["recipe"], ["factory"]):
        with pytest.raises(SystemExit, match=T.KEY):
            R.main(["--data-dir", str(a1.data), *argv])


def test_a1_refuses_a_changed_factory_folder(a1, folder):
    x_file(folder / "Artists" / "New" / "One.xml", T.stub_settings())
    with pytest.raises(SystemExit, match="changed"):
        a1.run()
    assert a1.opened == []


def test_the_plugins_own_run_waits_for_the_machine(a1, monkeypatch):
    seen = []
    monkeypatch.setattr(R, "_launch", lambda log: seen.append("launch") or (lambda: seen.append("disk")))
    monkeypatch.setattr(R, "starting_values", lambda keys: seen.append("probe") or ({key: "boot" for key in keys}, None))
    monkeypatch.setattr(R, "new_renderer", lambda data=None: seen.append("open") or Plugin(hears_all))
    rec = R.check(a1.data, log=lambda line: None)
    assert seen[:2] == ["launch", "probe"] and seen.count("launch") == seen.count("probe") == 1 and seen.count("disk") > 53
    assert rec["not_sent_start"] == {"values": {key: "boot" for key in T.keys_of(T.NEVER)}, "error": None}


def test_a_probe_that_fails_is_logged_and_is_no_fault(a1, monkeypatch):
    lines = []
    monkeypatch.setattr(R, "_launch", lambda log: lambda: None)
    monkeypatch.setattr(R, "starting_values", lambda keys: ({}, "TimeoutExpired: 120 s"))
    monkeypatch.setattr(R, "new_renderer", lambda data=None: Plugin(hears_all))
    rec = R.check(a1.data, log=lines.append)
    assert R.a1_code(rec) == "TKR-ok" and rec["failures"] == [] and rec["not_sent_start"] == {
        "values": {}, "error": "TimeoutExpired: 120 s"}
    assert any("not read" in line and "TimeoutExpired" in line for line in lines)


def test_the_launch_waits_for_the_disk_a_separation_and_a_slot(monkeypatch):
    """LAUNCH_RULE's machine part, its body run: each wait is made, and the disk is checked again by what it returns."""
    pytest.importorskip("numpy")
    from learn import board as B
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import pretrain_set as PS

    seen, free = [], {"gb": B.DISK_GUARD_GB}
    monkeypatch.setattr(PS, "free_gb", lambda *a: seen.append("disk") or free["gb"])
    monkeypatch.setattr(LO, "_wait_cap", lambda *a: seen.append("separation"))
    monkeypatch.setattr(DS, "wait_render_slot", lambda cap=None: seen.append(("slot", cap)))
    disk = R._launch(lambda line: seen.append(line))
    assert seen == ["disk", "separation", ("slot", LO.CAP), f"pid {R.os.getpid()}"]
    assert disk() is None
    free["gb"] = B.DISK_GUARD_GB - 0.1
    seen.clear()
    for check in (disk, lambda: R._launch(print)):
        with pytest.raises(SystemExit, match="DISK GUARD"):
            check()
    assert seen == ["disk", "disk"]                              # a full disk waits for nothing


STATE = (b'\x00\x01frame<?xml version="1.0"?><root version="1.0.0" name="A &amp; B"><appModel selectedAmp="0"/>'
         b'<parameters-x gateLocked="no"/><parameters gateLocked="true" outputLockedOld="no"/></root>\x00\x00')


def test_the_starting_values_are_found_as_the_server_finds_what_it_edits():
    keys = ("/name", "/version", "/selectedAmp", "parameters/gateLocked", "parameters/outputLocked", "cabParameters/cabStereo")
    assert R.held_in(STATE, keys) == dict(zip(keys, ("A & B", "1.0.0", "0", "true", None, None)))
    with pytest.raises(ValueError, match="not XML"):
        R.held_in(b"bplist00", keys)


def test_the_starting_values_come_from_a_probe_that_may_fail(tmp_path, monkeypatch):
    """The real class and command, au_probe itself a stand-in: what it is asked, its crash, its hang, a missing file."""
    pytest.importorskip("numpy")
    from match import renderer_au as RA

    body, asked, made = {}, tmp_path / "asked", []

    def build(self, source, output):
        assert source == RA.PROBE_SOURCE
        made.append(self._workdir)
        output.write_text(f"#!{sys.executable}\nimport json, sys, time\njson.dump(sys.argv[1:], open({str(asked)!r}, 'w'))\n"
                          + body["run"])
        output.chmod(0o755)
    monkeypatch.setattr(RA.AudioUnitRenderer, "_compile", build)
    body["run"] = f"open(sys.argv[5] + '.jucePluginState.bin', 'wb').write({STATE!r})\n"
    assert R.starting_values(("/version", "parameters/gateLocked")) == ({"/version": "1.0.0", "parameters/gateLocked": "true"}, None)
    assert json.loads(asked.read_text())[:4] == ["aumf", "NTKX", "NDSP", "dumpraw"]
    for run, why in (("sys.stderr.write('it gave up')\nsys.exit(5)\n", "status 5: it gave up"),
                     ("import os, signal\nos.kill(os.getpid(), signal.SIGSEGV)\n", "status -11"),
                     ("", "FileNotFoundError"), ("time.sleep(60)\n", "TimeoutExpired")):
        body["run"] = run
        monkeypatch.setattr(R, "PROBE_TIMEOUT_S", 1.0 if "sleep" in run else 60.0)
        values, told = R.starting_values(("/version",))
        assert values == {} and why in told
    assert len(made) == 5 and not any(d.exists() for d in made)


def test_the_config_is_the_sealed_records(a1):
    with pytest.raises(SystemExit, match="not run"):
        R.load_config(a1.data)
    a1.run()
    e, sha = a1.book["entry"], R._sha(T.path_of("a1", a1.data))
    assert R.load_config(a1.data, {**e, T.KEY_CHECK: {"tkr": "TKR-ok", R.SEAL_A1: sha}})["mode"] == "reuse"
    for check in ({"tkr": "TKR-ok"}, {R.SEAL_A1: "0"}):
        with pytest.raises(SystemExit, match=T.KEY_CHECK):
            R.load_config(a1.data, {**e, T.KEY_CHECK: check})
