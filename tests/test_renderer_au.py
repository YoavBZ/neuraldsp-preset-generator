"""The Audio Unit backend's translation layer, without an Audio Unit.

Nothing here starts a plugin: CI cannot, and the parts worth testing are the ones
between a settings dict and the bytes that reach the plugin's state. Those are
where a mistake is silent — a key spelled one way arrives at a control, spelled
another way it is dropped and the plugin renders whatever it booted with, and
both produce audio and a number.

`scripts/audit_manifest.py` is what checks this backend against the running
plugin. It is a script rather than a test precisely because CI can never run it.
"""

from __future__ import annotations

import pathlib

import pytest

from match.renderer_au import AudioUnitError, AudioUnitRenderer


ROOT = pathlib.Path(__file__).resolve().parents[1]


def renderer(pack_id: str = "morgan", **kwargs) -> AudioUnitRenderer:
    """A renderer that will never start a server.

    `_xml_state` is what `_ensure_server` would have learned from the plugin's
    ready line, so setting it here exercises the state path without one.
    """
    made = AudioUnitRenderer(pack_id, **kwargs)
    made._xml_state = True
    # `metadata()` now starts the server to learn the authoritative plugin
    # version. Tests that set that version themselves still went on to launch the
    # installed Audio Unit, contradicting this helper and failing in CI/sandboxes.
    made._ensure_server = lambda: None
    return made


# --- key spellings ----------------------------------------------------------
# Three callers spell the same parameter three ways. A spelling this failed to
# recognise would not raise: the control would simply never be written.

@pytest.mark.parametrize("spelling", [
    "sw50rAmp/sw50rVolume",
    ("sw50rAmp", "sw50rVolume"),
])
def test_module_key_arrives_however_it_is_spelled(spelling):
    command = renderer()._edit_command({spelling: 82.0})
    assert command["edits"] == [
        {"module": "sw50rAmp", "key": "sw50rVolume", "value": "0.82"}
    ]


@pytest.mark.parametrize("spelling", ["selectedAmp", "/selectedAmp", ("", "selectedAmp")])
def test_selected_amp_becomes_the_servers_own_command(spelling):
    """`selectedAmp` is not an attribute of any module element.

    It has to leave as the server's `selectAmp`, and it has to happen for every
    spelling: writing a control on an amp that is not selected is a silent no-op,
    so missing this would put every render on the wrong amp without failing.
    """
    command = renderer()._edit_command({spelling: 2})
    assert command["selectAmp"] == 2
    assert command["edits"] == []


def test_an_enum_arrives_as_its_stored_index_however_it_was_named():
    """`match.invert` emits `/selectedAmp` as a display name, not an index.

    That is what `space.to_spec` and `apply_spec.py` consume, so the backend has
    to accept it. Converting with `int(float(...))` instead of asking the pack
    made every inversion a failed render, and the search reported it as a silent
    render rather than as a value it could not translate.
    """
    by_name = renderer()._edit_command({"/selectedAmp": "SW50R"})
    by_index = renderer()._edit_command({"/selectedAmp": 2})
    assert by_name["selectAmp"] == by_index["selectAmp"] == 2


def test_the_documented_paired_target_reaches_the_real_backend():
    """Its spec is also the settings map used to generate M6's reference audio."""
    import json
    import pathlib

    target = pathlib.Path(__file__).resolve().parents[1] / "docs" / "m6-paired-target.json"
    parameters = json.loads(target.read_text())["parameters"]
    settings = {(item["module"], item["key"]): item["value"] for item in parameters}
    command = renderer()._edit_command(settings)
    assert command["selectAmp"] == 2
    edited = {(item["module"], item["key"]) for item in command["edits"]}
    assert ("sw50rAmp", "sw50rVolume") in edited
    assert ("sw50rEQ", "sw50rEQBand9") in edited


def test_a_parameter_the_pack_does_not_declare_is_refused():
    with pytest.raises(AudioUnitError, match="not a parameter"):
        renderer()._edit_command({"sw50rAmp/sw50rNonesuch": 1.0})


def test_a_key_that_is_not_a_pair_is_refused():
    with pytest.raises(AudioUnitError, match="not a module/key pair"):
        renderer()._edit_command({("a", "b", "c"): 1.0})


# --- values -----------------------------------------------------------------

def test_human_values_are_translated_the_way_the_pack_translates_them():
    """A rotation is a percent; the plugin stores the fraction."""
    command = renderer()._edit_command({
        "sw50rAmp/sw50rVolume": 50.0,          # rotation -> 0.5
        "sw50rAmp/sw50rBright": True,          # switch -> "true"
        "parameters/gateThreshold": -60.0,     # metered -> passes through
    })
    stored = {edit["key"]: edit["value"] for edit in command["edits"]}
    assert stored["sw50rVolume"] == "0.5"
    assert stored["sw50rBright"] == "true"
    assert stored["gateThreshold"] == "-60"


def test_an_illegal_value_is_refused_rather_than_clamped():
    """A backend that quietly clamped would render one thing and report another."""
    with pytest.raises(AudioUnitError):
        renderer()._edit_command({"sw50rAmp/sw50rVolume": 140.0})


def test_pack_warnings_are_collected_once_not_discarded():
    """The pack's rule is that a note with nowhere to go becomes an error.

    A search would turn one warning into several hundred, so they are kept
    uniquely rather than either raised or dropped.
    """
    made = renderer()
    spec = made._pack().parameters["delay/delaySyncNote"]
    assert spec.members, "this test needs a selector to provoke a note"
    for _ in range(3):
        made._stored(made._pack(), spec, 4)
    assert len(made.warnings) == len(set(made.warnings))


# --- what the backend says it is --------------------------------------------

def test_parameter_specs_cover_the_pack_and_exclude_read_only():
    specs = renderer().parameter_specs()
    pack = renderer()._pack()
    assert ("sw50rAmp", "sw50rVolume") in specs
    assert ("", "selectedAmp") in specs
    read_only = [(s.module, s.key) for s in pack.parameters.values() if not s.writable]
    assert read_only, "this test needs at least one read-only parameter to exclude"
    for key in read_only:
        assert key not in specs


def test_the_search_can_see_every_parameter_this_backend_declares():
    """The regression that made this backend necessary to catch.

    `match.search._supported_keys` flattens `(module, key)` to a path and compares
    it against `Dimension.path`. `("", "selectedAmp")` flattens to `/selectedAmp`
    while the dimension is `selectedAmp`, so the amp selector was dropped from
    every render's settings — silently, because writing an unselected amp's
    controls is a no-op rather than an error.
    """
    from match import search, space as space_module

    supported = search._supported_keys(renderer())
    assert "selectedAmp" in supported
    assert "/selectedAmp" not in supported

    space = space_module.build("morgan", amp="sw50r")
    live = {dimension.path for dimension in space.dimensions}
    assert live & supported == live, sorted(live - supported)


def test_metadata_does_not_claim_to_be_reproducible():
    """A reused instance is not a function of its inputs, and the committing rule
    downstream reads exactly this flag."""
    made = renderer()
    made._plugin_version = "1.1.1"
    metadata = made.metadata()
    assert metadata.reproducible is False
    assert metadata.band_noise_db > 0.0
    assert not metadata.resolves_band_difference(metadata.band_noise_db / 2)
    assert metadata.plugin_version == "1.1.1"


def test_fresh_process_metadata_claims_only_what_the_policy_provides():
    made = renderer(process_policy="fresh")
    made._plugin_version = "1.1.1"
    metadata = made.metadata()
    assert metadata.reproducible is True
    assert metadata.band_noise_db == 0.0
    assert "fresh plugin process" in " ".join(metadata.notes)
    assert "process=fresh" in metadata.quality_mode


def test_tone_king_metadata_carries_both_measured_noise_floors():
    fresh = renderer(pack_id="toneking", process_policy="fresh")
    fresh._plugin_version = "1.0.3"
    reused = renderer(pack_id="toneking")
    reused._plugin_version = "1.0.3"

    assert fresh.metadata().reproducible is False
    assert fresh.metadata().band_noise_db == 6.73
    assert reused.metadata().reproducible is False
    assert reused.metadata().band_noise_db == 5.228794


def test_fresh_policy_restarts_before_a_second_render():
    pytest.importorskip("numpy")
    import numpy as np

    made = renderer(process_policy="fresh", isolate=False)
    made._process_has_rendered = True
    restarted = []
    made._restart_server = lambda: restarted.append(True)
    made._one_render = lambda di, settings, frames: np.ones((frames, 1), dtype=np.float32)
    audio = made._render(np.zeros(8, dtype=np.float32), {})
    assert restarted == [True]
    assert audio.shape == (8, 1)


@pytest.mark.parametrize("kwargs, expected", [
    ({"sample_rate": 44100}, "fixed at 48000 Hz"),
    ({"block_size": 1024}, "fixed 512-frame blocks"),
])
def test_the_host_refuses_formats_it_cannot_actually_render(kwargs, expected):
    """Metadata and cache keys must never claim a format the Swift host ignores."""
    with pytest.raises(AudioUnitError, match=expected):
        AudioUnitRenderer("morgan", **kwargs)


def test_every_audio_changing_host_option_is_in_the_cache_identity():
    """The same DI/settings through different host modes is not the same render."""
    base = renderer().metadata().quality_mode
    variants = [
        renderer(amplitude=0.5).metadata().quality_mode,
        renderer(settle_ms=5).metadata().quality_mode,
        renderer(warmup_s=0.25).metadata().quality_mode,
        renderer(isolate=False).metadata().quality_mode,
        renderer(isolate=True).metadata().quality_mode,
        renderer(process_policy="fresh").metadata().quality_mode,
    ]
    assert all(value != base for value in variants)
    assert len(set(variants)) == len(variants)


def test_the_plugin_version_is_in_the_cache_key():
    """Results from two plugin versions are never merged."""
    from match.renderer import cache_key

    made = renderer()
    made._plugin_version = "1.1.1"
    one = cache_key(made.metadata(), "abc", {"sw50rAmp/sw50rVolume": 50.0})
    made._plugin_version = "1.2.0"
    two = cache_key(made.metadata(), "abc", {"sw50rAmp/sw50rVolume": 50.0})
    assert one != two


def test_the_swift_host_sources_ship_with_the_renderer():
    """A wheel containing renderer_au without its compiler inputs cannot render."""
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1]
    project = (root / "pyproject.toml").read_text()
    packages = project.split("packages =", 1)[1].split("\n", 1)[0]
    package_data = project.split("[tool.setuptools.package-data]", 1)[1]
    package_data = package_data.split("\n[", 1)[0]
    assert '"scripts"' in packages
    sources = sorted(p.name for p in (root / "scripts").glob("*.swift"))
    assert "au_render_server.swift" in sources and "au_probe.swift" in sources
    for source in sources:                 # every one ships, not a hand-kept list
        assert f'"{source}"' in package_data, source


def test_a_pack_with_no_audio_unit_is_refused_with_a_reason():
    made = renderer()
    made._pack_cache = _PackWithoutAudioUnit()
    with pytest.raises(AudioUnitError, match="audio_unit"):
        made._au_triple()


class _PackWithoutAudioUnit:
    pack_id = "draft"
    display_name = "Draft"
    audio_unit: dict = {}
    parameters: dict = {}


# --- the server's replies ---------------------------------------------------

def test_a_failed_render_is_reported_with_the_servers_own_reason():
    made = renderer()
    made._process = _FakeServer(['{"ok":false,"error":"no <nope> element"}'])
    with pytest.raises(AudioUnitError, match="no <nope> element"):
        made._exchange({"out": "/tmp/x.wav"})


def test_a_server_that_stopped_replying_is_not_read_as_an_empty_render():
    made = renderer()
    made._process = _FakeServer([""])
    with pytest.raises(AudioUnitError, match="stopped replying"):
        made._exchange({"out": "/tmp/x.wav"})


def test_a_non_json_reply_is_named_rather_than_swallowed():
    made = renderer()
    made._process = _FakeServer(["dyld: Library not loaded\n"])
    with pytest.raises(AudioUnitError, match="not JSON"):
        made._exchange({"out": "/tmp/x.wav"})


def _python_server(code):
    import subprocess
    import sys

    return subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True, bufsize=1)


def test_a_server_that_hangs_is_stopped_and_the_next_render_starts_afresh():
    made = renderer()
    made.reply_timeout_s = 0.5
    made._process_has_rendered = True
    hung = _python_server("import time; time.sleep(60)")
    made._process = hung
    try:
        with pytest.raises(AudioUnitError, match="did not reply within 0.5 s"):
            made._exchange({"out": "/tmp/x.wav"})
        assert hung.poll() is not None, "the hung server was not stopped"
        assert hung.stdin.closed and hung.stdout.closed
        # Forgotten rather than kept as a crash, so `_ensure_server` starts one
        # new instance, and a fresh-policy render does not start a second.
        assert made._process is None and not made._process_has_rendered
    finally:
        _reap(hung)


def test_a_server_that_replies_in_time_is_read_normally():
    made = renderer()
    made.reply_timeout_s = 5.0
    server = _python_server("import sys; sys.stdin.readline(); "
                            "print('{\"ok\":true}', flush=True)")
    made._process = server
    try:
        assert made._exchange({"out": "/tmp/x.wav"}) == {"ok": True}
    finally:
        _reap(server)


def test_a_renders_deadline_grows_with_its_length(tmp_path):
    """A long DI is slow, not hung: its reply may take the base allowance plus
    twice its own audio length (and any warm-up)."""
    np = pytest.importorskip("numpy", reason="needs the analysis extra")
    pytest.importorskip("soundfile", reason="needs the analysis extra")

    from match import renderer_au

    made = renderer(warmup_s=1.0, workdir=tmp_path)
    seen = []

    def exchange(command, timeout=None):
        seen.append(timeout)
        raise AudioUnitError("stop here")

    made._exchange = exchange
    with pytest.raises(AudioUnitError, match="stop here"):
        made._one_render(np.zeros(48000 * 60, dtype=np.float32), {}, 48000 * 60)
    assert seen == [pytest.approx(renderer_au.REPLY_TIMEOUT_S + 2.0 * 61.0)]


def _reap(process):
    process.kill()
    process.wait()
    for stream in (process.stdin, process.stdout):
        if stream is not None and not stream.closed:
            stream.close()


def test_the_reply_timeout_must_be_positive():
    with pytest.raises(AudioUnitError, match="positive"):
        renderer(reply_timeout_s=0)


def test_the_server_escapes_what_it_puts_into_patterns_and_the_state():
    """The render server builds regular expressions from edit names and writes
    values into an XML attribute. Checked in the source, since running it needs
    the plugin: names are validated and escaped, values XML-escaped."""
    source = (ROOT / "scripts" / "au_render_server.swift").read_text()
    assert "NSRegularExpression.escapedPattern(for: module)" in source
    assert "NSRegularExpression.escapedPattern(for: key)" in source
    assert "isXMLName(module, allowEmpty: true), isXMLName(key, allowEmpty: false)" in source
    assert "with: xmlEscaped(value))" in source
    for entity in ("&amp;", "&lt;", "&gt;", "&quot;", "&apos;"):
        assert entity in source
    # Per Unicode scalar, so a quote with a combining mark is still escaped, and
    # every reply is one line of valid JSON.
    assert "for scalar in s.unicodeScalars" in source
    assert ".debugDescription" not in source
    assert "(?=[\\\\s/>])" in source and "(?<=\\\\s)" in source


class _FakeServer:
    """Just enough of `subprocess.Popen` to answer one command."""

    def __init__(self, lines):
        self._lines = list(lines)
        self.returncode = 0
        self.stdin = self
        self.stdout = self
        self.written = []

    def write(self, text):
        self.written.append(text)

    def flush(self):
        pass

    def readline(self):
        return self._lines.pop(0) if self._lines else ""

    def poll(self):
        return None if self._lines else 1


# --- audio in and out -------------------------------------------------------

def test_a_render_shorter_than_its_input_is_not_padded_up():
    """Silence added to the tail would be a measurement of the padding.

    `_read_render` trims to the DI's length and never extends to it, so a short
    render stays visibly short instead of being made to look complete.
    """
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    import tempfile
    import pathlib

    made = renderer()
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "short.wav"
        sf.write(str(path), np.zeros((1000, 2), dtype=np.float32), 48000, subtype="FLOAT")
        audio = made._read_render(path, frames=4096)
    assert audio.shape == (1000, 2)


def test_a_render_at_the_wrong_sample_rate_is_refused():
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    import tempfile
    import pathlib

    made = renderer()
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "wrong.wav"
        sf.write(str(path), np.zeros((512, 2), dtype=np.float32), 44100, subtype="FLOAT")
        with pytest.raises(AudioUnitError, match="44100"):
            made._read_render(path, frames=512)


def test_one_di_is_written_once_however_many_renders_use_it():
    """A search renders hundreds of candidates through one DI."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")

    made = renderer()
    try:
        di = np.zeros(2048, dtype=np.float32)
        first = made._di_file(di)
        assert made._di_file(di) == first
        assert made._di_file(np.ones(2048, dtype=np.float32)) != first
    finally:
        made.close()


# --- the record-state path --------------------------------------------------

def test_a_record_state_pack_rewrites_the_blob_rather_than_editing_xml(tmp_path):
    """Tone King's state is a binary `PARAM` record, not a document.

    The server has nothing to edit in place — it answers `edits` on a non-XML
    plugin with an error — so each render re-writes the plugin's own base blob
    from a pristine copy. The blob here is built by the format's own fixtures
    rather than taken from the plugin, because no plugin state is committed.
    """
    from format.parser import parse
    from format.structured import build
    from tests.test_records import preset, record

    made = AudioUnitRenderer("toneking", workdir=tmp_path)
    made._xml_state = False
    made._base_state = preset(record("ampReverb", 0.25), record("ampTremoloDepth", 0.5))

    command = made._record_command({"/ampReverb": 0.75})
    assert "state" in command and "edits" not in command

    import pathlib

    written = build(parse(pathlib.Path(command["state"]).read_bytes()))
    values = {parameter.key: parameter.value for parameter in written.parameters}
    assert values["ampReverb"] == "0.75", values
    # The parameter that was not asked for keeps the value the plugin booted with.
    assert values["ampTremoloDepth"] == "0.5", values


def test_each_record_render_starts_from_the_plugins_own_state(tmp_path):
    """Two renders in a row must not compose.

    The server's XML path re-edits a pristine document for exactly this reason;
    the record path has to match it, or a search's renders would depend on the
    order they were asked for.
    """
    from format.parser import parse
    from format.structured import build
    from tests.test_records import preset, record

    made = AudioUnitRenderer("toneking", workdir=tmp_path)
    made._xml_state = False
    made._base_state = preset(record("ampReverb", 0.25), record("ampTremoloDepth", 0.5))

    made._record_command({"/ampReverb": 0.75})
    second = made._record_command({"/ampTremoloDepth": 0.1})

    import pathlib

    written = build(parse(pathlib.Path(second["state"]).read_bytes()))
    values = {parameter.key: parameter.value for parameter in written.parameters}
    assert values["ampReverb"] == "0.25", "the first render's edit leaked into the second"
    assert values["ampTremoloDepth"] == "0.1", values


def test_toneking_state_template_is_sent_byte_exact_and_part_of_cache_identity(tmp_path):
    from pathlib import Path
    from match.renderer_preset import ToneKingPresetRenderer
    from tests.test_records import preset, record

    template = tmp_path / "toneking.xml"
    raw = preset(record("ampType", 1), record("ampReverb", .25),
                 record("unmappedAlternate", .75))
    template.write_bytes(raw)
    made = ToneKingPresetRenderer(template, workdir=tmp_path)
    made._xml_state = False
    assert Path(made._state_command({})["state"]).read_bytes() == raw
    made._xml_state = True
    with pytest.raises(AudioUnitError, match="requires record-state"):
        made._state_command({})
    assert Path(made._record_command({})["state"]).read_bytes() == raw
    first_identity = made._quality_identity()
    assert "state_template_sha256=" in first_identity
    assert made._renderer_build().startswith("audio-unit-preset-renderer-")
    assert made._renderer_build() != AudioUnitRenderer("toneking", workdir=tmp_path)._renderer_build()
    with pytest.raises(AudioUnitError, match="does not accept knob edits"):
        made._record_command({"/ampReverb": .5})
    template.write_bytes(preset(record("ampType", 0), record("ampReverb", .25)))
    assert made._quality_identity() == first_identity, "the renderer pins its input bytes"
    changed = ToneKingPresetRenderer(template, workdir=tmp_path)
    assert changed._quality_identity() != first_identity
    with pytest.raises(AudioUnitError, match="requires process_policy=fresh"):
        ToneKingPresetRenderer(template, workdir=tmp_path, process_policy="reuse")


def test_toneking_state_template_rejects_a_different_pack(tmp_path):
    from pathlib import Path
    from match.renderer_preset import ToneKingPresetRenderer, toneking_channel
    from tests.test_records import preset, record

    wrong = Path(__file__).resolve().parents[1] / "samples/Example_Clean_PR12.xml"
    with pytest.raises(AudioUnitError, match="not a Tone King preset"):
        ToneKingPresetRenderer(wrong, workdir=tmp_path)
    with pytest.raises(AudioUnitError, match="exactly one valued ampType"):
        toneking_channel(preset(record("drive1Treble")))
    with pytest.raises(AudioUnitError, match="exactly one valued ampType"):
        toneking_channel(preset(record("ampType", 0), record("ampType", 1)))
    with pytest.raises(AudioUnitError, match="invalid ampType"):
        toneking_channel(preset(record("ampType", 7)))
    with pytest.raises(AudioUnitError, match="invalid ampType"):
        toneking_channel(preset(record("ampType", 0.49)))
    with pytest.raises(AudioUnitError, match="invalid ampType"):
        toneking_channel(preset(record("ampType", 0.51)))


def test_toneking_preflight_requires_complete_state_and_plugin_readback(tmp_path, monkeypatch):
    import subprocess
    from pathlib import Path

    import match.renderer_preset as preset_renderer
    from packs.loader import load_pack
    from tests.test_records import preset, record

    pack = load_pack("toneking")
    def state(eq_band1=0.0, amp_view=0.0):
        return preset(*(record(spec.key, None if spec.key == "drive1Treble"
                               else 1 if spec.key == "ampType"
                               else eq_band1 if spec.key == "eqBand1"
                               else amp_view if spec.key == "ampView" else 0)
                        for spec in pack.parameters.values()))

    partial = tmp_path / "partial.xml"
    partial.write_bytes(preset(record("ampType", 1)))
    with pytest.raises(AudioUnitError, match="omits .*declared state slot"):
        preset_renderer.ToneKingPresetRenderer(partial, workdir=tmp_path).verify_preset_state()

    complete = tmp_path / "complete.xml"
    complete.write_bytes(state())
    (tmp_path / "au_probe").write_bytes(b"fake probe binary")
    applied = [state()]

    def fake_probe(command, **kwargs):
        assert command[4] == "setstate"
        assert Path(command[5]).read_text().strip() == str(tmp_path / "preset-preflight.bin")
        capture = Path(command[6])
        capture.mkdir(exist_ok=True)
        (capture / "0.bin").write_bytes(applied[0])
        return subprocess.CompletedProcess(command, 0, "[]", "")

    monkeypatch.setattr(preset_renderer.subprocess, "run", fake_probe)
    renderer = preset_renderer.ToneKingPresetRenderer(complete, workdir=tmp_path)
    evidence = renderer.verify_preset_state()
    assert evidence["compared_valued_controls"] == len(pack.parameters) - 1
    assert evidence["compared_valueless_controls"] == 1
    assert renderer.verify_preset_state() == evidence

    applied[0] = state(eq_band1=0.25)
    changed = preset_renderer.ToneKingPresetRenderer(complete, workdir=tmp_path)
    with pytest.raises(AudioUnitError, match="changed preset control eqBand1"):
        changed.verify_preset_state()

    applied[0] = state(amp_view=1e-9)
    changed_opaque = preset_renderer.ToneKingPresetRenderer(complete, workdir=tmp_path)
    with pytest.raises(AudioUnitError, match="changed preset control ampView"):
        changed_opaque.verify_preset_state()


# --- deciding how the plugin has to be driven -------------------------------

def _silence_decision(monkeypatch, results):
    """Drive `_render`'s first-render decision with canned audio."""
    np = pytest.importorskip("numpy")

    made = renderer()
    made._ensure_server = lambda: None
    made._restart_server = lambda: made.restarts.append(made.isolate)
    made.restarts = []
    made.rendered = []

    def fake(di, settings, frames):
        made.rendered.append(made.isolate)
        return np.asarray(results[len(made.rendered) - 1], dtype=np.float32)

    monkeypatch.setattr(made, "_one_render", fake)
    return made, np


def test_a_plugin_that_renders_is_never_charged_for_isolation(monkeypatch):
    """Morgan works without it, and a deallocation per render is not free."""
    made, np = _silence_decision(monkeypatch, [np_ones()])
    made._render(np_ones(), {})
    assert made.isolate is False
    assert made.restarts == []
    assert made.rendered == [False]


def test_silence_is_retried_on_a_fresh_instance_with_isolation(monkeypatch):
    """Tone King rendered exact zeros from the Swift helpers for months, and that
    was recorded as a property of bare instantiation. It is the state being
    written to an allocated instance."""
    made, np = _silence_decision(monkeypatch, [np_zeros(), np_ones()])
    audio = made._render(np_zeros(), {})
    assert made.isolate is True
    assert made.restarts == [False], "the retry has to be a new plugin instance"
    assert made.rendered == [False, True]
    assert float(np.abs(audio).max()) > 0.0


def test_a_retry_that_is_still_silent_returns_the_silence(monkeypatch):
    """Silence is a legitimate return value the caller interprets, and isolating
    every render for nothing is a cost with no benefit."""
    made, np = _silence_decision(monkeypatch, [np_zeros(), np_zeros()])
    audio = made._render(np_zeros(), {})
    assert made.isolate is False
    assert float(np.abs(audio).max()) == 0.0


def test_an_explicit_choice_is_not_second_guessed(monkeypatch):
    """A caller that said `isolate=False` gets it, silence and all."""
    np = pytest.importorskip("numpy")

    made = AudioUnitRenderer("morgan", isolate=False)
    made._xml_state = True
    made._ensure_server = lambda: None
    calls = []
    monkeypatch.setattr(made, "_one_render",
                        lambda di, s, f: calls.append(1) or np.zeros((4, 2), dtype=np.float32))
    made._render(np.zeros(4, dtype=np.float32), {})
    assert calls == [1], "no probing render when the caller has already decided"
    assert made.isolate is False


def np_zeros():
    np = pytest.importorskip(
        "numpy", reason="render-decision tests need the optional analysis extra")

    return np.zeros((512, 2), dtype=np.float32)


def np_ones():
    np = pytest.importorskip(
        "numpy", reason="render-decision tests need the optional analysis extra")

    return np.ones((512, 2), dtype=np.float32)


# --- the X editions: layout fold, changed-state warm-up, identities ----------

def _x_renderer(subtype="MASX", warmup=1.0, **kwargs):
    made = renderer(**kwargs)
    made.change_warmup_s = warmup
    triple = {"type": "aumf", "subtype": subtype, "manufacturer": "NDSP"}
    made._au_triple = lambda: dict(triple)
    return made


def _cab(key, value):
    return {"module": "cabParameters", "key": key, "value": value}


def test_edits_fold_into_x_layout_only_on_an_x_subtype():
    edits = [_cab("leftCabStereo", "true"), {"module": "pr12Amp", "key": "pr12Bass", "value": "0.4"},
             _cab("rightCabStereo", "true")]
    command = {"out": "/tmp/x.wav", "selectAmp": 0, "edits": edits}
    folded, _ = _x_renderer("MASX", 0.0)._prepared(command, 10.0)
    assert folded["edits"] == [{"module": "pr12Amp", "key": "pr12Bass", "value": "0.4"},
                               _cab("cabStereo", "true")]
    assert command["edits"] == edits, "the caller's command is not changed in place"
    original, _ = _x_renderer("NMAS", 0.0)._prepared(command, 10.0)
    assert original["edits"] == edits


def test_a_follower_that_differs_is_written_as_the_left_and_warned_once():
    made = _x_renderer("MASX", 0.0)
    command = {"out": "/tmp/x.wav", "edits": [_cab("leftCabStereo", "true"), _cab("rightCabStereo", "false")]}
    for _ in range(3):
        folded, _ = made._prepared(command, None)
    assert folded["edits"] == [_cab("cabStereo", "true")]
    assert len(made.warnings) == 1 and "follows" in made.warnings[0]


def test_a_record_state_command_is_not_folded():
    command = {"out": "/tmp/x.wav", "state": "/tmp/s.bin"}
    folded, _ = _x_renderer("NTKX", 0.0)._prepared(command, None)
    assert folded == command


def _learns_rule(made_state, command, timeout, process, warmup_s=1.0):
    """learn/morgan_edition.py at 85fdbf41, `EditionRenderer._exchange`'s warm-up, transcribed."""
    import json as _json

    key = _json.dumps({k: v for k, v in command.items()
                       if k not in ("out", "input", "amplitude", "warmup", "settle")}, sort_keys=True)
    command = dict(command)
    if key != made_state["state"] or process is not made_state["process"]:
        command["warmup"] = max(float(command.get("warmup") or 0.0), warmup_s)
        timeout = None if timeout is None else timeout + 2.0 * warmup_s
    made_state["state"], made_state["process"] = key, process
    return command, timeout


def test_the_changed_state_warm_up_is_learns_rule_command_for_command():
    made = _x_renderer("MASX", 1.0)
    one, two = object(), object()
    a = {"out": "/tmp/a.wav", "input": "/tmp/di.wav", "amplitude": 1.0, "selectAmp": 0, "isolate": True,
         "edits": [{"module": "pr12Amp", "key": "pr12Bass", "value": "0.4"}]}
    a_again = dict(a, out="/tmp/a2.wav", input="/tmp/other.wav", amplitude=0.5, settle=5)
    b = dict(a, edits=[{"module": "pr12Amp", "key": "pr12Bass", "value": "0.5"}])
    b_warm = dict(b, warmup=2.5)
    steps = [(a, one, 10.0), (a_again, one, 10.0), (b, one, None), (b, one, 10.0), (b, two, 10.0),
             (b_warm, two, 10.0), (a, two, 7.0), (dict(a, isolate=False), two, 7.0)]
    learn = {"state": None, "process": None}
    got, want = [], []
    for command, process, timeout in steps:
        made._process = process
        got.append(made._prepared(command, timeout))
        want.append(_learns_rule(learn, command, timeout, process))
    assert got == want
    assert [c.get("warmup") for c, _ in got] == [1.0, None, 1.0, None, 1.0, 2.5, 1.0, 1.0]
    assert [t for _, t in got] == [12.0, 10.0, None, 10.0, 12.0, 10.0, 9.0, 9.0]


def test_the_state_key_ignores_files_gain_and_timing_only():
    from match.renderer_au import state_key

    base = {"out": "/a.wav", "input": "/d.wav", "amplitude": 1.0, "warmup": 1.0, "settle": 5.0,
            "selectAmp": 1, "edits": [], "isolate": True}
    assert state_key(base) == '{"edits": [], "isolate": true, "selectAmp": 1}'
    assert state_key(dict(base, out="/b.wav", input="/e.wav", amplitude=0.2, warmup=0, settle=0)) == state_key(base)
    for changed in ({"selectAmp": 2}, {"isolate": False}, {"gateOff": True}, {"realloc": True},
                    {"excitation": "sine:220"}, {"state": "/s.bin"}):
        assert state_key(dict(base, **changed)) != state_key(base)


def test_no_warm_up_without_a_calibrated_one_and_none_outside_renders():
    made = _x_renderer("MASX", 0.0)
    made._process = object()
    command = {"out": "/tmp/x.wav", "edits": []}
    assert made._prepared(command, 10.0) == (command, 10.0)
    sent = _FakeServer(['{"ok":true}'])
    warm = _x_renderer("MASX", 1.0)
    warm._process = sent
    warm._exchange({"quit": False})
    assert "warmup" not in sent.written[0]


def test_the_warm_up_reaches_the_server():
    import json as _json

    made = _x_renderer("MASX", 1.0)
    made._process = _FakeServer(['{"ok":true}', '{"ok":true}'])
    made._exchange({"out": "/tmp/x.wav", "edits": [_cab("leftCabStereo", "false")]}, timeout=5.0)
    made._exchange({"out": "/tmp/y.wav", "edits": [_cab("leftCabStereo", "false")]}, timeout=5.0)
    first, second = (_json.loads(line) for line in made._process.written)
    assert first["warmup"] == 1.0 and first["edits"] == [_cab("cabStereo", "false")]
    assert "warmup" not in second


def test_the_warm_up_is_in_the_cache_identity_only_when_set():
    assert "change_warmup_s" not in renderer("toneking").metadata().quality_mode
    assert "change_warmup_s" not in renderer("toneking_x").metadata().quality_mode
    made = renderer()
    made.change_warmup_s = 0.0
    assert "change_warmup_s" not in made.metadata().quality_mode
    assert not any("discards" in note for note in made.metadata().notes)
    made.change_warmup_s = 1.0
    assert made.metadata().quality_mode.endswith(";process=reuse;change_warmup_s=1")
    assert any("discards 1 s" in note for note in made.metadata().notes)


def test_the_warm_up_is_read_from_the_pack_and_bounded(monkeypatch):
    from packs import loader

    real = loader.load_pack

    def with_warmup(value):
        def load(pack_id="morgan"):
            pack = real(pack_id)
            pack.calibration = dict(pack.calibration, change_warmup_s=value)
            return pack
        return load

    monkeypatch.setattr(loader, "load_pack", with_warmup(1.0))
    assert AudioUnitRenderer("morgan").change_warmup_s == 1.0
    monkeypatch.setattr(loader, "load_pack", with_warmup(11.0))
    with pytest.raises(AudioUnitError, match="change_warmup_s"):
        AudioUnitRenderer("morgan")


def test_a_fresh_process_offers_the_reuse_identity_for_an_eq_basis():
    """A basis is measured in one reused process; a fresh-policy match may use it (0.7.131)."""
    fresh = renderer(process_policy="fresh", isolate=True)
    reused = renderer(process_policy="reuse", isolate=True)
    for made in (fresh, reused):
        made._plugin_version = "1.0.0"
    assert "process=fresh" in fresh.metadata().quality_mode
    assert fresh.basis_metadata().quality_mode == reused.metadata().quality_mode
    assert fresh.basis_metadata().renderer_build == reused.metadata().renderer_build
    assert reused.basis_metadata() == reused.metadata()


def test_the_layout_fold_is_part_of_the_build_identity(tmp_path, monkeypatch):
    """`_exchange` folds edits through packs/layout.py, so editing it changes what reaches the plugin."""
    from match import renderer_au

    assert renderer_au.LAYOUT_SOURCE == ROOT / "packs" / "layout.py"
    before = renderer()._renderer_build()
    copy = tmp_path / "layout.py"
    copy.write_bytes(renderer_au.LAYOUT_SOURCE.read_bytes() + b"\n# edited\n")
    monkeypatch.setattr(renderer_au, "LAYOUT_SOURCE", copy)
    assert renderer()._renderer_build() != before
