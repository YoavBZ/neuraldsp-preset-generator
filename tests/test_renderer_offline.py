"""Morgan's match renderer (match/renderer_offline.py): the offline server, its identity, and a plugin that fails.

A stand-in answers for the server: no plugin, no server process, no render."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from match import renderer_au, renderer_offline as RO  # noqa: E402
from match.renderer import PluginFault, RenderError  # noqa: E402

RATE = 48000
LEAD_ZEROS = 1280
REFUSED = "the plugin did not render after its state was written: -10863"        # the server's own words
SECTION = "fxParameters/sectionActive"
TEMPLATE = ROOT / "samples" / "Example_Clean_PR12.xml"


class Server:
    """`subprocess.Popen` as the offline server: the input on both channels behind LEAD_ZEROS exact zeros, times `gain`.
    `tone(command)` is whether the plugin sounded on the server's quiet tone.
    From render number `fails_from` on, for `fails_for` renders, it answers `error` instead ("dies": nothing at all;
    "short" and "junk": ok, with half a file and with no audio file; "down": a plugin that gives no sound at all)."""

    def __init__(self, state, argv):
        self.state, self.returncode = state, None
        self.lines = [{"ready": True, "xml_state": True, "version": "1.0.0"}]
        self.stdin = self.stdout = self
        state.started.append(argv)

    def write(self, text):
        command = json.loads(text)
        if "out" not in command:
            return
        state = self.state
        state.commands.append(command)
        failing = state.error and 0 < len(state.commands) - state.fails_from <= state.fails_for
        if failing and state.error not in ("short", "down"):
            if state.error == "dies":
                self.returncode = -11
            elif state.error == "junk":
                pathlib.Path(command["out"]).write_bytes(b"not a wave file")
                self.lines.append({"ok": True, "tone_sounded": True})
            else:
                self.lines.append({"ok": False, "error": state.error})
            return
        import numpy as np
        import soundfile as sf

        x, _ = sf.read(command["input"], dtype="float32")
        down = failing and state.error == "down"
        gain = 0.0 if down else state.gain(command) if callable(state.gain) else state.gain
        y = np.stack([x, x], axis=1) * gain
        y[:LEAD_ZEROS] = 0.0
        if failing and state.error == "short":
            y = y[:len(y) // 2]
        sf.write(command["out"], y, RATE, subtype="FLOAT")
        self.lines.append({"ok": True, "tone_sounded": not down and state.tone(command)})

    def readline(self):
        return json.dumps(self.lines.pop(0)) + "\n" if self.lines else ""

    def flush(self):
        pass

    close = flush

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.returncode = 0


@pytest.fixture
def server(monkeypatch):
    state = types.SimpleNamespace(started=[], commands=[], built=[], error=None, fails_from=0, fails_for=10 ** 9, gain=1.0,
                                  tone=lambda command: True)

    def build(self, source, output):
        state.built.append(source)
        output.write_bytes(f"binary {len(state.built)}".encode())     # another compiler's bytes each time

    monkeypatch.setattr(renderer_au.AudioUnitRenderer, "_compile", build)
    monkeypatch.setattr(renderer_au.subprocess, "Popen", lambda argv, **kw: Server(state, argv))
    return state


def _di(seconds=1.0):
    np = pytest.importorskip("numpy")
    t = np.arange(round(seconds * RATE))
    return (0.5 * np.exp(-(t % 12000) / 4000.0) * np.cos(t * 0.05)).astype(np.float32)


# --- the factory ----------------------------------------------------------------------------------------------------

def test_every_match_tool_gets_the_same_morgan_renderer(server):
    import benchmark_match
    import match_preset
    from match.preroll import PrerolledRenderer

    identities = set()
    for made in (match_preset._renderer("swift", "morgan"), benchmark_match._renderer("swift", "morgan"),
                 RO.match_renderer("morgan")):
        assert isinstance(made, PrerolledRenderer) and isinstance(made.inner, RO.OfflineRenderer)
        assert made.seconds == RO.LEAD_IN_S == 1.5
        metadata = made.metadata()
        identities.add((metadata.renderer_build, metadata.quality_mode, metadata.plugin_version))
        made.close()
    assert len(identities) == 1
    assert set(server.built) == {ROOT / "scripts" / "au_render_server_match.swift"}


def test_other_packs_keep_the_shared_renderer():
    made = RO.match_renderer("toneking_x", "fresh")
    try:
        assert type(made) is renderer_au.AudioUnitRenderer and made.process_policy == "fresh"
    finally:
        made.close()


def test_no_match_tool_builds_morgans_renderer_itself():
    """The basis and the paired references are refused by any other renderer, so nothing may go round the factory."""
    for name in ("match_preset", "benchmark_match", "measure_eq_basis", "render_paired_reference", "export_match_audition"):
        assert "AudioUnitRenderer(" not in (ROOT / "scripts" / f"{name}.py").read_text(), name


def test_importing_it_needs_neither_scripts_nor_numpy():
    code = ("import sys; import match.renderer_offline; "
            "sys.exit(any(m == 'scripts' or m.startswith('scripts.') or m in ('_swift', 'numpy') for m in sys.modules))")
    assert subprocess.run([sys.executable, "-c", code], cwd=ROOT).returncode == 0


def test_what_it_says_of_itself(server):
    made = RO.match_renderer("morgan")
    metadata = made.metadata()
    made.close()
    assert metadata.reproducible is True and metadata.band_noise_db == 0.0
    assert metadata.quality_mode == ("standard;amplitude=1;settle_ms=0;warmup_s=0;server=offline;instance=new;"
                                     "process=reuse;preroll_s=1.5")
    notes = " ".join(metadata.notes)
    assert "a new plugin instance per render" in notes and "au_render_server_match.swift" in notes
    assert "isolate" not in notes and "reused" not in notes and "discards" not in notes


# --- what is rendered -----------------------------------------------------------------------------------------------

def test_the_first_note_is_whole_and_a_repeat_sends_the_same_command(server):
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    di = _di()
    made = RO.match_renderer("morgan")
    one, other = {"selectedAmp": "PR12", SECTION: True}, {"selectedAmp": "PR12", SECTION: False}
    first, _, again, twice = (made.render(di, s) for s in (one, other, one, one))
    made.close()
    np.testing.assert_array_equal(first.audio[:, 0], di)
    np.testing.assert_array_equal(again.audio, first.audio)
    sent = [{k: v for k, v in c.items() if k != "out"} for c in server.commands]
    # After another setting or after itself: the same command, with nothing that depends on what came before.
    assert sent[0] == sent[2] == sent[3] != sent[1]
    assert all("warmup" not in c and "isolate" not in c for c in sent)
    assert first.cache_key == again.cache_key == twice.cache_key and len(server.started) == 1


def test_a_silent_setting_is_rendered_once_and_stays_a_silent_render(server):
    pytest.importorskip("soundfile")
    server.gain = 0.0
    made = RO.match_renderer("morgan")
    assert made.render(_di(), {"selectedAmp": "PR12"}).silent
    made.close()
    assert len(server.commands) == len(server.started) == 1


def test_a_fresh_process_is_another_render_identity_and_the_same_basis(server):
    pytest.importorskip("soundfile")
    reused, fresh = RO.match_renderer("morgan"), RO.match_renderer("morgan", "fresh")
    for _ in range(2):
        fresh.render(_di(), {"selectedAmp": "PR12"})
    assert len(server.started) == 2
    assert fresh.metadata().quality_mode != reused.metadata().quality_mode
    ours, theirs = fresh.basis_metadata(), reused.basis_metadata()
    assert (ours.renderer_build, ours.quality_mode) == (theirs.renderer_build, theirs.quality_mode)
    assert "preroll_s" not in theirs.quality_mode and "process=reuse" in theirs.quality_mode
    fresh.close(), reused.close()


# --- the build identity ---------------------------------------------------------------------------------------------

def _build():
    made = RO.OfflineRenderer("morgan")
    try:
        return made.metadata().renderer_build
    finally:
        made.close()


def test_the_build_is_the_sources_and_never_the_binary(server, monkeypatch, tmp_path):
    one, two = RO.OfflineRenderer("morgan"), RO.OfflineRenderer("morgan")
    builds = {r.metadata().renderer_build for r in (one, two)}
    assert one._binary.read_bytes() != two._binary.read_bytes() and len(builds) == 1
    assert one.warnings == []                                         # the grid's notes are nobody's preset's
    one.close(), two.close()
    before = builds.pop()
    assert before.startswith("audio-unit-renderer-")

    # Not the pack's readers: what they produce is hashed instead, so a comment in one is no new build.
    assert {s.relative_to(ROOT).as_posix() for s in RO.BUILD_SOURCES} == {
        "scripts/au_render_server_match.swift", "match/renderer_au.py", "match/renderer_offline.py", "match/preroll.py"}
    monkeypatch.setattr(RO, "PLUGIN_ROOT", tmp_path)
    copies = []
    for source in RO.BUILD_SOURCES:
        copy = tmp_path / source.relative_to(ROOT)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(source.read_bytes())
        copies.append(copy)
    monkeypatch.setattr(RO, "BUILD_SOURCES", tuple(copies))
    assert _build() == before                                         # a checkout elsewhere is the same build
    for copy in copies:
        kept = copy.read_bytes()
        copy.write_bytes(kept + b"\n")
        assert _build() != before, copy
        copy.write_bytes(kept)


def _swap_two_amps(manifest):
    members = manifest["parameters"]["/selectedAmp"].get("members") or manifest["enums"][
        manifest["parameters"]["/selectedAmp"]["enum"]]
    members["0"], members["1"] = members["1"], members["0"]


@pytest.mark.parametrize("change, same", [
    (_swap_two_amps, False),
    (lambda m: m["parameters"]["pr12Amp/pr12Volume"].update(kind="fraction"), False),
    (lambda m: m["parameters"]["parameters/gateThreshold"].update(step=0.5), False),
    (lambda m: m["parameters"].pop("tremolo/tremoloActive"), False),
    (lambda m: next(iter(m["x_layout"]["merged"].values())).reverse(), False),
    (lambda m: m["audio_unit"].update(manufacturer="ELSE"), False),
    (lambda m: m["parameters"]["pr12Amp/pr12Volume"].update(note="said another way", ui="Vol"), True),
    (lambda m: m["calibration"].update(note="said another way"), True),
    (lambda m: m.update(parameters=dict(reversed(m["parameters"].items()))), True)])
def test_the_build_follows_the_manifests_tables_and_not_its_words(server, monkeypatch, tmp_path, change, same):
    from packs import loader

    before = _build()
    manifest = json.loads((loader.PACKS_DIR / "morgan" / "manifest.json").read_text())
    change(manifest)
    (tmp_path / "morgan").mkdir()
    (tmp_path / "morgan" / "manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(loader, "PACKS_DIR", tmp_path)
    assert (_build() == before) is same


def test_the_build_follows_what_the_packs_readers_do(server, monkeypatch):
    from packs import layout, loader

    before, to_binary, fold = _build(), loader.to_binary, layout.fold_edits
    with monkeypatch.context() as patched:
        patched.setattr(loader, "to_binary", lambda kind, value, unit=None: to_binary(kind, value, unit) + (
            "1" if kind == "rotation" and value == 50.0 else ""))
        assert _build() != before
    with monkeypatch.context() as patched:
        patched.setattr(layout, "fold_edits", lambda pack, edits: (fold(pack, edits)[0][::-1] + [{"module": "a"}], []))
        assert _build() != before
    assert _build() == before


# --- a state that is silent on the server's quiet tone ----------------------------------------------------------------

def test_the_server_is_the_offline_one_but_for_its_declared_blocks():
    """One difference, until the Tone King freeze ends and the two files merge: a state silent on the tone is rendered too."""
    import re

    ours = (ROOT / "scripts" / "au_render_server_match.swift").read_text()
    theirs = (ROOT / "scripts" / "au_render_server_offline.swift").read_text()
    block = r"[ \t]*// MATCH-ONLY BEGIN \((.*?)\)\n(.*?)[ \t]*// MATCH-ONLY END\n"
    found = list(re.finditer(block, ours, flags=re.S))
    # Five blocks, each once, in this order and at this place: the line before it and the line after it.
    assert [(each[1], ours[:each.start()].splitlines()[-1].strip(), ours[each.end():].splitlines()[0].strip()) for each in found] == [
        ("header", "//", "// A plugin that does not sound within READY_LIMIT blocks is not ready: the error starts with NOT READY, and there is no render. That"),
        ("allocate as after a sound", "}", "return .notReady"),
        ("say so", "let readyBlocks: Int", "switch load(state) {"),
        ("render it all the same", "case .notReady:", "}"),
        ("reply", '"\\"peak\\":\\(String(format: "%.7f", peak))", "\\"frames\\":\\(rendered)", "\\"ready_blocks\\":\\(readyBlocks)",', '"\\"ms\\":{\\(timings)}"])'),
    ]
    assert len(re.findall("MATCH-ONLY (?:BEGIN|END)", ours)) == 10
    blocks = {each[1]: each[2] for each in found}
    refusal = ('        reply(["\\"ok\\":false", "\\"error\\":\\"NOT READY: no sound in \\(READY_LIMIT) blocks after the state was '
               'written\\""])\n        continue\n')
    assert refusal in theirs
    stands_for = {"render it all the same": refusal}
    assert re.sub(block, lambda found: stands_for.get(found[1], ""), ours, flags=re.S) == theirs
    assert all(line.startswith("//") for line in blocks.pop("header").splitlines())
    assert {name: [line.strip() for line in code.splitlines()] for name, code in blocks.items()} == {
        "allocate as after a sound": ["unit.deallocateRenderResources()", "try! unit.allocateRenderResources()", "unit.reset()"],
        "say so": ["var toneSounded = true"],
        "render it all the same": ["readyBlocks = READY_LIMIT", "toneSounded = false"],
        "reply": ['"\\"tone_sounded\\":\\(toneSounded)",']}
    # And that is what a state that sounds gets, word for word.
    assert "".join(f"            {line.strip()}\n" for line in blocks["allocate as after a sound"].splitlines()
                   ) + "            return .sounds(block)\n" in theirs


@pytest.mark.skipif(sys.platform != "darwin" or shutil.which("swiftc") is None, reason="needs swiftc on macOS")
def test_the_server_compiles(tmp_path):
    """Built and never started: starting it opens the plugin."""
    from _swift import compile_swift

    built, error = compile_swift(RO.SERVER_SOURCE, tmp_path / "server")
    assert built is not None and built.returncode == 0, error


GATED = {"selectedAmp": "PR12", "parameters/gateActive": True, "parameters/gateThreshold": 0.0, SECTION: False}


def _has(command, module, key, value):
    return {"module": module, "key": key, "value": value} in command["edits"]


def _shut(command):
    return _has(command, "parameters", "gateActive", "true") and _has(command, "parameters", "gateThreshold", "0")


def test_a_state_silent_on_the_tone_is_measured_with_the_di(server):
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    server.tone = lambda command: not _shut(command)
    made = RO.match_renderer("morgan")
    rendered = made.render(_di(), GATED)
    made.close()
    np.testing.assert_array_equal(rendered.audio[:, 0], _di())
    assert not rendered.silent and len(server.commands) == 1          # a normal render, with nothing after it


def test_no_sound_from_either_is_a_silent_setting_once_a_known_state_sounds(server):
    pytest.importorskip("soundfile")
    server.tone = lambda command: not _shut(command)
    server.gain = lambda command: 0.0 if _shut(command) else 1.0
    made = RO.match_renderer("morgan")
    assert made.render(_di(), GATED).silent
    first, known, again = server.commands
    assert _has(known, "parameters", "gateActive", "false") and known["selectAmp"] == 1
    assert {**again, "out": first["out"]} == first and made.check_renders == 2
    # Asked once per setting and DI.
    assert made.render(_di(), GATED).silent and len(server.commands) == 4
    assert made.render(_di(0.5), GATED).silent and len(server.commands) == 7
    assert made.render(_di(), {**GATED, "parameters/inputGain": -3.0}).silent and len(server.commands) == 10
    assert not made.render(_di(), {"selectedAmp": "PR12"}).silent
    assert len(server.commands) == 11 and made.check_renders == 6
    made.close()


@pytest.mark.parametrize("policy", ["reuse", "fresh"])
def test_a_bad_instance_is_a_fault_and_its_second_render_is_never_used(server, policy):
    """The known state sounds in another instance, so it cannot speak for the setting's own."""
    pytest.importorskip("soundfile")
    server.error, server.fails_for = "down", 1
    made = RO.match_renderer("morgan", policy)
    with pytest.raises(PluginFault, match="no sound in one plugin instance and sound in another"):
        made.render(_di(), {"selectedAmp": "PR12"})
    assert len(server.commands) == 3 and made.check_renders == 2
    server.commands.clear()
    with pytest.raises(PluginFault):                                   # and it is not remembered as a silent setting
        made.render(_di(), {"selectedAmp": "PR12"})
    made.close()


def test_a_bad_instance_stops_a_match_and_leaves_no_silent_trial(server, matching, tmp_path, capsys):
    from match.store import open_store

    server.error, server.fails_from, server.fails_for = "down", 4, 1
    with pytest.raises(SystemExit) as stopped:
        matching("--run-id", "bad")
    assert stopped.value.code == 2 and "sound in another" in capsys.readouterr().err
    assert len(server.commands) == 7
    store = open_store(str(tmp_path / "run"))
    assert not [t for t in store.trials("bad") if t.silent or t.error]
    store.close()


@pytest.mark.parametrize("tone, gain, fault", [(False, 0.0, True), (True, 0.0, False), (False, 1.0, False)])
def test_the_known_state_answers_by_the_tone_or_by_its_render(server, tone, gain, fault):
    pytest.importorskip("soundfile")
    server.tone = lambda command: tone if not _shut(command) else False
    server.gain = lambda command: gain if not _shut(command) else 0.0
    made = RO.match_renderer("morgan")
    if fault:
        for _ in range(2):                                             # a fault is not remembered as an answer
            with pytest.raises(PluginFault, match="never started to sound"):
                made.render(_di(), GATED)
        assert len(server.commands) == 4
    else:
        assert made.render(_di(), GATED).silent and len(server.commands) == 3
    made.close()


def test_the_state_known_to_sound_is_one_the_pack_takes():
    made = RO.OfflineRenderer("morgan")
    command = made._edit_command(RO.KNOWN_TO_SOUND)
    made.close()
    assert command["selectAmp"] == 1 and len(command["edits"]) == len(RO.KNOWN_TO_SOUND) - 1
    assert not RO.KNOWN_TO_SOUND["parameters/gateActive"] and made.warnings == []


# --- a plugin fault stops the run --------------------------------------------------------------------------------------

@pytest.mark.parametrize("error, words", [
    ("down", "never started to sound"), (REFUSED, "render server failed"),
    ("short", "render server failed"), ("junk", "render server failed"), ("dies", "render server failed")])
def test_a_plugin_fault_is_its_own_error(server, error, words):
    pytest.importorskip("soundfile")
    server.error = error
    made = RO.match_renderer("morgan")
    for _ in range(2 if error == "dies" else 1):                       # a dead server is still a fault the second time
        with pytest.raises(PluginFault, match=words) as raised:
            made.render(_di(), {"selectedAmp": "PR12"})
    assert "whatever the settings" in str(raised.value)
    made.close()


def test_a_value_the_pack_refuses_is_the_candidates_own_error(server):
    pytest.importorskip("soundfile")
    made = RO.match_renderer("morgan")
    with pytest.raises(RenderError) as raised:
        made.render(_di(), {"selectedAmp": "No Such Amp"})
    assert not isinstance(raised.value, PluginFault) and server.commands == []
    made.close()


def _evaluator(renderer, store=None):
    pytest.importorskip("numpy"), pytest.importorskip("soundfile"), pytest.importorskip("pyloudnorm")
    from analysis import io
    from analysis.fingerprint import fingerprint
    from match import search, space
    from match.store import Run

    di = _di(2.0)
    if store is not None:
        store.start_run(Run(run_id="r"))
    return search.Evaluator(renderer, fingerprint(io.from_samples(di, RATE), regime="probe", excerpt_s=None), di,
                            space.build("morgan"), store=store, run_id="r")


VALUES = {("", "selectedAmp"): "1", ("pr12Amp", "pr12Volume"): 40.0}


@pytest.mark.parametrize("pooled", [False, True])
def test_a_plugin_that_is_down_stops_the_search_and_leaves_no_trial(server, pooled):
    from match.store import Store

    store = Store()
    made = RO.match_renderer("morgan")
    evaluator = _evaluator(made, store)
    assert evaluator.evaluate(VALUES).objectives                       # the section on: scored
    server.error, server.fails_from = "down", 1
    jobs = [{**VALUES, ("fxParameters", "sectionActive"): on} for on in (True, False)]
    if pooled:
        from match.pool import RendererPool

        with RendererPool(lambda: RO.match_renderer("morgan"), workers=2) as pool:
            evaluator.pool = pool
            with pytest.raises(PluginFault):
                evaluator.evaluate_many(jobs)
    else:
        with pytest.raises(PluginFault):
            evaluator.evaluate_many(jobs)
    assert [t.error for t in store.trials("r")] == [None]
    made.close()


def test_a_silent_setting_and_a_refused_value_are_trials_as_before(server):
    from match.store import Store

    store = Store()
    made = RO.match_renderer("morgan")
    evaluator = _evaluator(made, store)
    server.gain = 0.0
    silent = evaluator.evaluate(VALUES)
    refused = evaluator.evaluate({**VALUES, ("pr12Amp", "pr12Volume"): 4000.0})
    assert not silent.objectives and not refused.objectives and refused.error
    trials = list(store.trials("r"))
    assert trials[0].silent and trials[0].error is None and trials[1].error
    made.close()


def _every_single_failure_stops(server, run, error=REFUSED):
    """One failed render, wherever it falls: nothing may take it for its own result and go on."""
    run()
    renders = len(server.commands)
    assert renders > 1
    server.error, server.fails_for = error, 1
    for failing in range(renders):
        server.commands.clear()
        server.fails_from = failing
        with pytest.raises(PluginFault):
            run()
    server.error = None


@pytest.mark.parametrize("error", [REFUSED, "short", "junk"])
@pytest.mark.parametrize("workers", [1, 2])
def test_the_benchmark_stops_too(server, workers, error):
    np = pytest.importorskip("numpy")
    from match import benchmark, space as space_module

    made = RO.match_renderer("morgan")
    _evaluator(made)
    space = space_module.build("morgan", amp="sw50r")

    def run():
        benchmark.compare_baselines(
            made, space, _di(2.0), benchmark.centre_seed(space), targets=2, budget=20, rng=np.random.default_rng(1),
            arms=("recipe",), pack_id="morgan", amp="sw50r", workers=workers,
            renderer_factory=lambda: RO.match_renderer("morgan"))

    _every_single_failure_stops(server, run, error)
    made.close()


@pytest.mark.parametrize("error", [REFUSED, "junk"])
def test_an_arm_of_the_benchmark_does_not_swallow_it(server, monkeypatch, error):
    np = pytest.importorskip("numpy")
    from match import benchmark, space as space_module

    made = RO.match_renderer("morgan")
    _evaluator(made)
    space = space_module.build("morgan", amp="sw50r")

    def arm(name, renderer, *args, **kwargs):
        renderer.render(_di(), {"selectedAmp": "PR12"})

    monkeypatch.setattr(benchmark, "_run_arm", arm)
    server.error, server.fails_from, server.fails_for = error, 1, 1          # after the target's own render
    with pytest.raises(PluginFault):
        benchmark.compare_baselines(made, space, _di(2.0), benchmark.centre_seed(space), targets=1, budget=20,
                                    rng=np.random.default_rng(1), arms=("recipe",), pack_id="morgan", amp="sw50r")
    made.close()


@pytest.mark.parametrize("error", [REFUSED, "junk"])
def test_the_signal_benchmark_stops_too(server, monkeypatch, error):
    np = pytest.importorskip("numpy")
    from match import benchmark, signal_benchmark, space as space_module

    made = RO.match_renderer("morgan")
    _evaluator(made)
    space = space_module.build("morgan", amp="sw50r")
    topology = signal_benchmark.fixed_topology(space, "sw50r", None, made.parameter_specs())
    monkeypatch.setattr(benchmark, "_invert_from", lambda *args: (dict(topology["seed"]), 0))

    def run():
        signal_benchmark.compare_search_signals(made, space, _di(2.0), {"same": _di(2.0)}, topology, targets=1,
                                                rng=np.random.default_rng(1), pack_id="morgan", amp="sw50r",
                                                run_search=False)

    _every_single_failure_stops(server, run, error)
    made.close()


def test_the_guitar_check_and_its_level_trim_stop_too(server):
    import match_preset
    from match.search import Candidate

    made = RO.match_renderer("morgan")
    evaluator = _evaluator(made)
    values = {**VALUES, ("parameters", "outputGain"): 0.0}

    def run():
        shortlist = [Candidate(values=values)]
        check = match_preset._guitar_check(made, evaluator, values, shortlist)
        assert check["candidates"][0]["passes"]
        trimmed = match_preset._guitar_level_trim(made, evaluator, evaluator.space, shortlist, check, -30.0,
                                                  "parameters/outputGain")
        assert check["level_trim"]["records"][0]["applied"] and trimmed

    _every_single_failure_stops(server, run)
    made.close()


@pytest.fixture
def matching(server, monkeypatch, tmp_path):
    """-> run match_preset.py in this process, the stand-in for the plugin."""
    pytest.importorskip("soundfile"), pytest.importorskip("pyloudnorm")
    import _cli
    import match_preset
    import soundfile as sf

    sf.write(str(tmp_path / "di.wav"), _di(2.0), RATE, subtype="FLOAT")
    sf.write(str(tmp_path / "ref.wav"), 0.5 * _di(2.0), RATE, subtype="FLOAT")

    def play(*more):
        monkeypatch.setattr(sys, "argv", ["match_preset.py", "--template", str(TEMPLATE), "--reference",
                                          str(tmp_path / "ref.wav"), "--reference-mode", "isolated_stem", "--probe-di",
                                          str(tmp_path / "di.wav"), "--renderer", "swift", "--no-invert", "--passes", "off", "--budget", "20",
                                          "--shortlist", "1", "--out-dir", str(tmp_path / "run"), *more])
        _cli.guarded(match_preset.main)
        return json.loads((tmp_path / "run" / "summary.json").read_text())

    return play


def test_match_stops_with_exit_2_and_no_score_when_the_plugin_never_sounds(server, matching, tmp_path, capsys):
    server.error, server.fails_from = "down", 4
    with pytest.raises(SystemExit) as stopped:
        matching()
    said = capsys.readouterr().err
    assert stopped.value.code == 2 and said.startswith("error: the plugin never started to sound")
    assert "Traceback" not in said and len(server.commands) == 6       # the state known to sound, and nothing after it
    assert not list((tmp_path / "run").glob("match-*")) and not (tmp_path / "run" / "summary.json").exists()


def test_a_match_carries_on_past_silent_settings(server, matching, capsys):
    """The old fault: one try with the section off, and every render after it was silent."""
    server.gain = lambda command: 0.0 if {"module": "fxParameters", "key": "sectionActive", "value": "false"} in command[
        "edits"] else 1.0
    summary = matching()
    assert summary["renderer"]["reproducible"] is True
    assert summary["shortlist"] and summary["command_accounting"]["silence_check_renders"] == 0
    assert "more, not in these counts" not in capsys.readouterr().out


def test_a_match_screens_a_gate_that_shuts_on_the_tone(server, matching, capsys):
    """It used to stop there: the screen tries the gate's 0 dB end whenever the gate is on."""
    server.tone = lambda command: not _shut(command)
    server.gain = lambda command: 0.0 if _shut(command) else 1.0
    summary = matching()
    tried = [command for command in server.commands if _shut(command)]
    asked = [command for before, command in zip(server.commands, server.commands[1:])
             if _shut(before) and "pr12Volume" in json.dumps(command) and len(command["edits"]) == len(RO.KNOWN_TO_SOUND) - 1]
    assert tried and len(asked) == 1 and summary["shortlist"]
    counts = summary["command_accounting"]
    assert counts["silence_check_renders"] == 2 and counts["total_renders"] + 2 == len(server.commands)
    assert "  2 more, not in these counts, checked that a setting without sound is silent" in capsys.readouterr().out


# --- the search space -----------------------------------------------------------------------------------------------

def test_every_morgan_control_stays_in_the_search():
    from match import space

    built = space.build("morgan")
    assert len(built.dimensions) == 125
    assert SECTION in {dimension.path for dimension in built.dimensions}


# --- records of the old renderer --------------------------------------------------------------------------------------

OLD = {"renderer_id": "swift", "plugin_version": "1.0.0", "renderer_build": "audio-unit-renderer-3b2857755a6e",
       "sample_rate": 48000, "block_size": 512,
       "quality_mode": "standard;amplitude=1;settle_ms=0;warmup_s=0;isolate=true;process=reuse;change_warmup_s=1"}


def test_an_old_record_is_known_by_its_server(server):
    made = RO.match_renderer("morgan")
    now = made.metadata().as_dict()
    made.close()
    assert RO.predates_offline(OLD, now)
    assert not RO.predates_offline(now, now)
    assert not RO.predates_offline({**OLD, "plugin_version": "0.9"}, now)   # the plugin changed: another reason
    assert not RO.predates_offline(OLD, OLD) and not RO.predates_offline(OLD, {"renderer_id": "synthetic"})


def test_an_old_paired_reference_is_refused_with_what_to_rerun(server, tmp_path, capsys):
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    import hashlib

    import match_preset
    from match.renderer import _hash_audio

    audio = _di()
    for name in ("ref.wav", "di.wav", "p.xml"):
        sf.write(str(tmp_path / name), audio, RATE, subtype="FLOAT", format="WAV")

    def record(name):
        path = tmp_path / name
        return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "audio_sha256": _hash_audio(audio)}

    document = {"schema": "paired-di-reference-1", "pack": "morgan", "preset": record("p.xml"),
                "probe_di": record("di.wav"), "reference": record("ref.wav"), "renderer": OLD}
    (tmp_path / "pair.json").write_text(json.dumps(document))
    args = types.SimpleNamespace(paired_provenance=tmp_path / "pair.json", reference_mode="paired_di", pack="morgan",
                                 reference=tmp_path / "ref.wav", probe_di=tmp_path / "di.wav")
    made = RO.match_renderer("morgan")
    with pytest.raises(SystemExit) as stopped:
        match_preset._paired_reference(args, np.asarray(audio), np.asarray(audio), made.metadata())
    made.close()
    said = capsys.readouterr().err
    assert stopped.value.code == 2
    assert "before 0.7.145" in said and "scripts/render_paired_reference.py" in said and "did not change" in said


def test_a_folder_with_old_runs_says_they_are_kept_apart(server, matching, tmp_path):
    from match.store import Run, open_store

    store = open_store(str(tmp_path / "run"))
    store.start_run(Run(run_id="with-notes", renderer_id="swift", plugin_version="1.0.0",
                        notes=json.dumps({"schema": "tone-match-run-notes-v1", "renderer": OLD})))
    store.start_run(Run(run_id="plain-notes", renderer_id="swift", plugin_version="1.0.0", notes="an early caveat"))
    store.start_run(Run(run_id="python-chain", renderer_id="synthetic", plugin_version="n/a"))
    store.start_run(Run(run_id="another-pack", pack="toneking_x", renderer_id="swift", plugin_version="1.0.0"))
    store.close()
    caveats = matching("--run-id", "new")["caveats"]
    (said,) = [c for c in caveats if "before 0.7.145" in c]
    assert "with-notes, plain-notes." in said and "python-chain" not in said and "rerun a match" in said
    matching("--out-dir", str(tmp_path / "clean"))
    assert "before 0.7.145" not in (tmp_path / "clean" / "summary.json").read_text()


@pytest.fixture
def exporting(matching, monkeypatch, tmp_path):
    """-> run a match from the AC20 template, then export its blind audition, both in this process."""
    import _cli
    import export_match_audition

    matching("--template", str(ROOT / "samples" / "AC20_Atlas_Topology.xml"), "--amp", "ac20")

    def export():
        monkeypatch.setattr(sys, "argv", ["export_match_audition.py", "--run-dir", str(tmp_path / "run"), "--candidate", "1",
                                          "--probe-di", str(tmp_path / "di.wav"), "--allow-unpaired", "--seed", "1",
                                          "--out-dir", str(tmp_path / "audition")])
        _cli.guarded(export_match_audition.main)
        return json.loads((tmp_path / "audition" / "audition.flac.key.json").read_text())

    return export


def test_an_ac20_match_can_be_auditioned(server, exporting):
    """Refused while Morgan rendered through a reused instance, whose AC20 depended on what came before."""
    record = exporting()["objective_record"]
    assert {entry["amp_model"] for entry in record["render_provenance"].values()} == {"AC20"}
    assert record["objective_scoring"]["ac20_history_uncertain"] == []


def test_an_ac20_from_any_other_renderer_is_still_refused(tmp_path):
    pytest.importorskip("soundfile"), pytest.importorskip("pyloudnorm")
    import build_rab_audition
    import soundfile as sf

    paths = [tmp_path / f"{name}.wav" for name in ("r", "a", "b")]
    for path in paths:
        sf.write(str(path), _di(2.0), RATE, subtype="FLOAT")
    for renderer in (None, OLD):
        with pytest.raises(ValueError, match="AC20 comparison requires a fresh-process render record"):
            build_rab_audition.build(reference=paths[0], first=paths[1], second=paths[2], starts=(0, 0, 0), duration_s=None,
                                     target_lufs=-20, peak_ceiling_dbtp=-1, gap_s=0.1, cycle_gap_s=0.1, seed=1,
                                     reference_regime="isolated_stem", amp_models=("PR12", "AC20"), renderer=renderer)


def test_an_audition_of_an_old_run_is_refused_with_what_to_rerun(server, exporting, tmp_path, capsys):
    import sqlite3

    old = {k: OLD[k] for k in ("renderer_build", "quality_mode")}
    summary = tmp_path / "run" / "summary.json"
    document = json.loads(summary.read_text())
    document["renderer"].update(old)
    summary.write_text(json.dumps(document))
    with sqlite3.connect(tmp_path / "run" / "trials.sqlite3") as store:
        notes = json.loads(store.execute("SELECT notes FROM runs").fetchone()[0])
        notes["renderer"].update(old)
        store.execute("UPDATE runs SET notes = ?", (json.dumps(notes),))
    store.close()
    with pytest.raises(SystemExit) as stopped:
        exporting()
    said = capsys.readouterr().err
    assert stopped.value.code == 2 and "before 0.7.145" in said and "Rerun the match" in said


# --- the EQ basis ---------------------------------------------------------------------------------------------------

@pytest.fixture
def measuring(server, monkeypatch, tmp_path):
    pytest.importorskip("soundfile")
    import _cli
    import measure_eq_basis

    out = tmp_path / "basis.json"
    monkeypatch.setattr(sys, "argv", ["measure_eq_basis.py", "--pack", "morgan", "--amp", "pr12", "--seconds", "1",
                                      "--out", str(out)])

    def measure():
        _cli.guarded(measure_eq_basis.main)
        return json.loads(out.read_text())

    return types.SimpleNamespace(run=measure, out=out)


def test_a_basis_is_measured_with_the_identity_a_match_checks(server, measuring):
    from match import invert

    recorded = measuring.run()["renderer"]
    found = types.SimpleNamespace(provenance_schema="eq-basis-provenance-1", **recorded)
    for policy in ("reuse", "fresh"):
        made = RO.match_renderer("morgan", policy)
        invert._validate_basis_provenance(found, made)                 # raises when the identities differ
        made.close()
    assert recorded["reproducible"] is True and recorded["band_noise_db"] == 0.0
    with pytest.raises(invert.InversionError, match="renderer build"):
        invert._validate_basis_provenance(found, renderer_with(OLD))


def renderer_with(record):
    metadata = types.SimpleNamespace(**record)
    return types.SimpleNamespace(metadata=lambda: metadata)


def test_a_basis_whose_repeats_differ_is_not_written(server, measuring, capsys):
    server.gain = lambda command: 1.0 + 0.1 * (len(server.commands) == 2)
    with pytest.raises(SystemExit) as stopped:
        measuring.run()
    assert stopped.value.code == 2 and "says that it repeats exactly" in capsys.readouterr().err
    assert not measuring.out.exists()
