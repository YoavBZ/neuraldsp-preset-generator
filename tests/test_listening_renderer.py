"""The listening tools' renderer (scripts/_listening_renderer.py): Tone King X's server, its pre-roll and what a plugin that is
not ready looks like. A stand-in answers for the server: no plugin, no server process, no render."""

from __future__ import annotations

import json
import pathlib
import shutil
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import _cli  # noqa: E402
import _listening_renderer as LR  # noqa: E402
from match import renderer_au  # noqa: E402

RATE = 48000
SETTINGS = {"toneking_x": {"ampParameters/ampChannel": "Lead"}, "morgan": {"selectedAmp": "PR12"}}
NOT_READY = "NOT READY: no sound in 94 blocks after the state was written"      # the server's own words


# --- the server ---------------------------------------------------------------------------------------------------

@pytest.mark.skipif(not (ROOT / "learn" / "tk_render.py").exists(), reason="this install has no learn/")
def test_the_server_is_learns_byte_for_byte():
    from learn import tk_render

    assert LR.TONE_KING_X_SERVER.read_bytes() == tk_render.SERVER.read_bytes()
    assert (LR.LEAD_ZEROS, LR.NOT_READY) == (tk_render.LEAD_ZEROS, tk_render.NOT_READY)


def test_the_server_says_not_ready_and_how_long_it_opens_silent():
    """The two facts the tools rely on, in the words of the file that ships."""
    text = LR.TONE_KING_X_SERVER.read_text()
    assert '\\"error\\":\\"NOT READY: ' in text and LR.NOT_READY == "render failed: NOT READY"
    assert f"every render starts with {LR.LEAD_ZEROS:,} exact zeros" in text
    assert "made.isRenderingOffline = true" in text


@pytest.mark.skipif(sys.platform != "darwin" or shutil.which("swiftc") is None, reason="needs swiftc on macOS")
def test_the_server_compiles(tmp_path):
    """Built, never run."""
    from _swift import compile_swift

    built, error = compile_swift(LR.TONE_KING_X_SERVER, tmp_path / "server")
    assert built is not None and built.returncode == 0, error


# --- the helper ---------------------------------------------------------------------------------------------------

@pytest.fixture
def compiled(monkeypatch):
    """The compile step as a stand-in, and any process start a failure. -> the sources built, with where."""
    built = []

    def build(self, source, output):
        built.append((source, output))
        output.write_bytes(b"binary")

    monkeypatch.setattr(renderer_au.AudioUnitRenderer, "_compile", build)
    monkeypatch.setattr(renderer_au.subprocess, "Popen", lambda *a, **kw: pytest.fail("a server was started"))
    return built


def test_tone_king_x_gets_its_own_server_and_close_removes_it(compiled):
    made = LR.listening_renderer("toneking_x")
    ((source, binary),) = compiled
    assert source == LR.TONE_KING_X_SERVER and made._binary == binary and binary.parent == made._workdir
    assert made.pack_id == "toneking_x" and made.process_policy == "fresh"
    assert "isolate=true;process=fresh" in made._quality_identity()
    assert binary.exists()
    made.close()
    assert not binary.parent.exists()


@pytest.mark.parametrize("fault", [renderer_au.AudioUnitError("no build"), KeyboardInterrupt()])
def test_a_build_that_fails_leaves_nothing_behind(monkeypatch, fault):
    folders = []

    def fail(self, source, output):
        folders.append(self._workdir)
        output.write_bytes(b"half")
        raise fault

    monkeypatch.setattr(renderer_au.AudioUnitRenderer, "_compile", fail)
    with pytest.raises(type(fault)):
        LR.listening_renderer("toneking_x")
    assert len(folders) == 1 and not folders[0].exists()


def test_every_other_pack_gets_the_call_it_always_had(monkeypatch):
    calls = []
    monkeypatch.setattr(renderer_au, "AudioUnitRenderer", lambda *a, **kw: calls.append((a, kw)) or "renderer")
    assert LR.listening_renderer("morgan") == "renderer"
    assert calls == [(("morgan",), {"process_policy": "fresh"})]


def test_a_preroll_must_hold_the_opening_zeros_on_tone_king_x_only():
    LR.check_preroll("toneking_x", LR.LEAD_ZEROS / RATE)
    for short in (0.0, (LR.LEAD_ZEROS - 1) / RATE):
        with pytest.raises(ValueError, match="too short for Tone King X"):
            LR.check_preroll("toneking_x", short)
        LR.check_preroll("morgan", short)


FAULTS = {"not ready": f"render failed: {NOT_READY}",
          "no render": "render failed: the plugin did not render after its state was written: -10863",
          "hung": "the render server did not reply within 120 s, so it was stopped",
          "dead": "the render server stopped replying (exit status -11)"}


@pytest.mark.parametrize("fault", FAULTS)
def test_any_plugin_fault_on_tone_king_x_is_put_in_the_plugins_name(capsys, fault):
    with pytest.raises(SystemExit) as stopped, LR.stop_on_plugin_fault("toneking_x", "a.xml"):
        raise renderer_au.AudioUnitError(FAULTS[fault])
    said = capsys.readouterr().err
    assert stopped.value.code == _cli.EXIT_ERROR != 0
    assert said.startswith("error: a.xml was not rendered") and FAULTS[fault] in said
    assert "a fault of the plugin or its render server" in said
    assert ("never started to sound" in said) == (fault == "not ready")


def test_other_packs_and_other_errors_pass_as_they_are():
    for pack_id, error in (("morgan", renderer_au.AudioUnitError(FAULTS["dead"])),
                           ("toneking_x", ValueError("a.xml rendered silence"))):
        with pytest.raises(type(error)) as raised, LR.stop_on_plugin_fault(pack_id, "a.xml"):
            raise error
        assert raised.value is error


def test_the_record_names_the_server_on_tone_king_x_only():
    import hashlib

    assert LR.render_server("morgan") == {}
    assert LR.render_server("toneking_x") == {"render_server": {
        "file": "au_render_server_offline.swift", "sha256": hashlib.sha256(LR.TONE_KING_X_SERVER.read_bytes()).hexdigest()}}


# --- the two tools, through the real AudioUnitRenderer and a stand-in server ---------------------------------------------

class Server:
    """`subprocess.Popen` as a render server: its input played back on both channels behind LEAD_ZEROS exact zeros, times
    `gain`; or, with `error`, that reply ("dies": none, "never comes up": not even the first)."""

    def __init__(self, state, argv):
        self.state, self.lines, self.returncode = state, [{"ready": True, "xml_state": True, "version": "1.0.0"}], None
        self.stdin = self.stdout = self
        state.started.append(argv)
        if state.error == "never comes up":
            self.lines.clear()

    def write(self, text):
        command = json.loads(text)
        if "out" not in command:
            return
        self.state.commands.append(command)
        if self.state.error == "dies":
            return
        if self.state.error:
            self.lines.append({"ok": False, "error": self.state.error})
            return
        import numpy as np
        import soundfile as sf

        x, _ = sf.read(command["input"], dtype="float32")
        y = np.stack([x, x], axis=1) * self.state.gain
        y[:LR.LEAD_ZEROS] = 0.0
        sf.write(command["out"], y, RATE, subtype="FLOAT")
        self.lines.append({"ok": True})

    def readline(self):
        return json.dumps(self.lines.pop(0)) + "\n" if self.lines else ""

    def flush(self):
        pass

    def close(self):
        pass

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.returncode = 0


@pytest.fixture
def server(monkeypatch, tmp_path):
    """-> the stand-in's state; `play(tool, pack, ...)` runs a tool as its command line does."""
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    pytest.importorskip("pyloudnorm")
    import types

    import audition
    import render_listening_guitar as G
    from packs import loader

    state = types.SimpleNamespace(started=[], commands=[], folders=[], error=None, gain=1.0, out=tmp_path / "runs" / "a.wav",
                                  page=tmp_path / "page")

    def build(self, source, output):
        state.folders.append(self._workdir)
        output.write_bytes(source.name.encode())

    monkeypatch.setattr(renderer_au.AudioUnitRenderer, "_compile", build)
    monkeypatch.setattr(renderer_au.subprocess, "Popen", lambda argv, **kw: Server(state, argv))
    monkeypatch.setattr(G, "ROOT", tmp_path)                 # the single-render tool writes under ROOT/runs only
    monkeypatch.setattr(audition, "level_page", lambda *a: None)
    monkeypatch.setattr(audition, "page", lambda record: "")
    monkeypatch.setattr(audition, "write_phone_page", lambda out: None)

    # A DI that opens on an attack: its loudest sample is its first.
    state.di = (0.5 * np.exp(-np.arange(RATE) / 9000.0) * np.cos(np.arange(RATE) * 0.05)).astype(np.float32)
    sf.write(str(tmp_path / "di.wav"), state.di, RATE, subtype="FLOAT")
    preset = tmp_path / "lead.xml"
    preset.write_bytes((ROOT / "samples" / "Example_Clean_PR12.xml").read_bytes())

    def play(tool, pack_id, *more):
        if tool == "audition":                               # it reads a preset only: the made-up settings stand for its own
            pack = loader.load_pack(pack_id)
            monkeypatch.setattr(loader, "detect_pack", lambda header: pack)
            monkeypatch.setattr(G, "_settings_from_preset", lambda *a, **kw: SETTINGS[pack_id])
            argv = ["--song", tmp_path / "di.wav", "--start", "0", "--seconds", "1", "--di", tmp_path / "di.wav",
                    "--out-dir", state.page, "--preset", preset]
            main, written = audition.main, state.page / "raw" / "A-riff-1.wav"
        else:
            (tmp_path / "s.json").write_text(json.dumps(SETTINGS[pack_id]))
            argv = ["--pack", pack_id, "--di", tmp_path / "di.wav", "--settings-json", tmp_path / "s.json", "--out", state.out]
            main, written = G.main, state.out
        monkeypatch.setattr(sys, "argv", [tool, *map(str, argv), *more])
        _cli.guarded(main)
        return sf.read(str(written), dtype="float32")[0]

    state.play = play
    return state


TOOLS = pytest.mark.parametrize("tool", ["audition", "render_listening_guitar"])


@TOOLS
@pytest.mark.parametrize("pack_id, source", [("toneking_x", "au_render_server_offline"), ("morgan", "au_render_server")])
def test_the_attack_is_heard_and_the_right_server_renders(server, tool, pack_id, source):
    """The stand-in opens with the server's zeros; the kept audio starts on the DI's first sample, whole."""
    import numpy as np

    heard = server.play(tool, pack_id)
    np.testing.assert_array_equal(heard[:, 0], server.di)
    assert abs(heard[0, 0]) == abs(heard).max() > 0
    ((binary, *triple),) = [argv[:4] for argv in server.started]
    assert pathlib.Path(binary).name == source and triple[1] == {"toneking_x": "NTKX", "morgan": "MASX"}[pack_id]
    assert len(server.commands) == 1 and not server.folders[0].exists()
    assert ("isolate" in server.commands[0]) == (pack_id == "toneking_x")      # Morgan's command as it was


# What the stand-in does, and what the message must hold: the server's own words, or the renderer's.
FAILS = pytest.mark.parametrize("error, words", [(NOT_READY, "never started to sound"),
                                                 ("the plugin did not render after its state was written: -10863", "did not render"),
                                                 ("dies", "stopped replying"), ("never comes up", "stopped replying")])


@TOOLS
@FAILS
def test_a_plugin_fault_stops_the_tool_and_is_never_a_silent_preset(server, tool, error, words, capsys):
    server.error = error
    with pytest.raises(SystemExit) as stopped:
        server.play(tool, "toneking_x")
    said = capsys.readouterr().err
    assert stopped.value.code == _cli.EXIT_ERROR and words in said and "was not rendered" in said
    assert "rendered silence" not in said and "Traceback" not in said
    assert len(server.started) == 1 and not server.folders[0].exists()         # no second try, nothing left
    assert not server.out.exists() and not (server.page / "index.html").exists()
    if tool == "audition":
        assert json.loads((server.page / "audition.json").read_text())["candidates"] == []


@TOOLS
@FAILS
def test_morgans_faults_reach_the_user_as_before(server, tool, error, words, capsys):
    server.error = error
    with pytest.raises(renderer_au.AudioUnitError):
        server.play(tool, "morgan")
    assert "was not rendered" not in capsys.readouterr().err and not server.folders[0].exists()


def test_the_sidecar_names_the_server_on_tone_king_x_and_morgans_keys_are_as_they_were(server):
    keys = {}
    for pack_id in SETTINGS:
        server.out = server.out.with_name(f"{pack_id}.wav")
        server.play("render_listening_guitar", pack_id)
        keys[pack_id] = json.loads(server.out.with_name(f"{pack_id}.wav.render.json").read_text())
    assert keys["toneking_x"].pop("render_server") == LR.render_server("toneking_x")["render_server"]
    assert set(keys["toneking_x"]) == set(keys["morgan"]) == {
        "schema", "amp_model", "process_policy", "pack", "audio", "di", "render_input", "settings", "preset", "state_source",
        "state_preflight", "applied_settings", "source_warnings", "renderer"}


@TOOLS
def test_exact_zeros_from_a_ready_plugin_stay_the_silence_error_after_one_render(server, tool, capsys):
    server.gain = 0.0
    with pytest.raises(SystemExit) as stopped:
        server.play(tool, "toneking_x")
    said = capsys.readouterr().err
    assert stopped.value.code == _cli.EXIT_ERROR and "rendered silence" in said and "was not rendered" not in said
    assert len(server.commands) == 1 and len(server.started) == 1              # left on auto it would render twice


def test_a_short_preroll_is_refused_before_anything_starts_and_morgans_is_not(server, capsys):
    import numpy as np

    with pytest.raises(SystemExit) as stopped:
        server.play("render_listening_guitar", "toneking_x", "--preroll-s", "0")
    assert stopped.value.code == _cli.EXIT_ERROR and "too short for Tone King X" in capsys.readouterr().err
    assert server.folders == [] and server.started == [] and not server.out.exists()
    heard = server.play("render_listening_guitar", "morgan", "--preroll-s", "0")
    np.testing.assert_array_equal(heard[LR.LEAD_ZEROS:, 0], server.di[LR.LEAD_ZEROS:])


def test_the_page_always_holds_a_long_enough_preroll():
    import audition

    LR.check_preroll("toneking_x", audition.LISTENING_PREROLL_S)
