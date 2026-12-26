"""Morgan's match renderer (match/renderer_offline.py): the offline server, its identity, and a plugin that fails.

A stand-in answers for the server: no plugin, no server process, no render."""

from __future__ import annotations

import json
import pathlib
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
NOT_READY = "NOT READY: no sound in 94 blocks after the state was written"      # the server's own words
SECTION = "fxParameters/sectionActive"
TEMPLATE = ROOT / "samples" / "Example_Clean_PR12.xml"


class Server:
    """`subprocess.Popen` as the offline server: the input on both channels behind LEAD_ZEROS exact zeros, times `gain`.
    From render number `fails_from` on it answers `error` instead ("dies": nothing at all)."""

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
        if state.error and len(state.commands) > state.fails_from:
            if state.error == "dies":
                self.returncode = -11
            else:
                self.lines.append({"ok": False, "error": state.error})
            return
        import numpy as np
        import soundfile as sf

        x, _ = sf.read(command["input"], dtype="float32")
        gain = state.gain(command) if callable(state.gain) else state.gain
        y = np.stack([x, x], axis=1) * gain
        y[:LEAD_ZEROS] = 0.0
        sf.write(command["out"], y, RATE, subtype="FLOAT")
        self.lines.append({"ok": True})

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
    state = types.SimpleNamespace(started=[], commands=[], built=[], error=None, fails_from=0, gain=1.0)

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
    assert set(server.built) == {ROOT / "scripts" / "au_render_server_offline.swift"}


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
    assert "a new plugin instance per render" in notes and "au_render_server_offline.swift" in notes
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

def test_the_build_is_the_sources_and_never_the_binary(server, monkeypatch, tmp_path):
    one, two = RO.OfflineRenderer("morgan"), RO.OfflineRenderer("morgan")
    builds = {r.metadata().renderer_build for r in (one, two)}
    assert one._binary.read_bytes() != two._binary.read_bytes() and len(builds) == 1
    before = builds.pop()
    assert before.startswith("audio-unit-renderer-")

    for name in ("scripts/au_render_server_offline.swift", "match/renderer_au.py", "match/renderer_offline.py",
                 "match/preroll.py", "packs/layout.py"):
        assert ROOT / name in RO.BUILD_SOURCES
    monkeypatch.setattr(RO, "PLUGIN_ROOT", tmp_path)
    copies = []
    for source in RO.BUILD_SOURCES:
        copy = tmp_path / source.relative_to(ROOT)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(source.read_bytes())
        copies.append(copy)
    monkeypatch.setattr(RO, "BUILD_SOURCES", tuple(copies))
    assert one._renderer_build() == before                            # a checkout elsewhere is the same build
    for copy in copies:
        kept = copy.read_bytes()
        copy.write_bytes(kept + b"\n")
        assert one._renderer_build() != before, copy
        copy.write_bytes(kept)
    one.close(), two.close()


# --- a plugin fault stops the run --------------------------------------------------------------------------------------

@pytest.mark.parametrize("error, words", [
    (NOT_READY, "never started to sound"),
    ("the plugin did not render after its state was written: -10863", "render server failed"),
    ("dies", "render server failed")])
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
def test_not_ready_stops_the_search_and_leaves_no_trial(server, pooled):
    from match.store import Store

    store = Store()
    made = RO.match_renderer("morgan")
    evaluator = _evaluator(made, store)
    assert evaluator.evaluate(VALUES).objectives                       # the section on: scored
    server.error, server.fails_from = NOT_READY, 1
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


@pytest.mark.parametrize("workers", [1, 2])
def test_the_benchmark_stops_too(server, workers):
    import numpy as np
    from match import benchmark, space as space_module

    made = RO.match_renderer("morgan")
    _evaluator(made)
    space = space_module.build("morgan", amp="sw50r")
    server.error, server.fails_from = NOT_READY, 2
    with pytest.raises(PluginFault):
        benchmark.compare_baselines(made, space, _di(2.0), benchmark.centre_seed(space), targets=2, budget=20,
                                    rng=np.random.default_rng(1), arms=("recipe",), pack_id="morgan", amp="sw50r",
                                    workers=workers, renderer_factory=lambda: RO.match_renderer("morgan"))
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
                                          str(tmp_path / "di.wav"), "--renderer", "swift", "--no-invert", "--budget", "20",
                                          "--shortlist", "1", "--out-dir", str(tmp_path / "run"), *more])
        _cli.guarded(match_preset.main)
        return json.loads((tmp_path / "run" / "summary.json").read_text())

    return play


def test_match_stops_with_exit_2_and_no_score_when_the_plugin_never_sounds(server, matching, tmp_path, capsys):
    server.error, server.fails_from = NOT_READY, 4
    with pytest.raises(SystemExit) as stopped:
        matching()
    said = capsys.readouterr().err
    assert stopped.value.code == 2 and said.startswith("error: the plugin never started to sound")
    assert "Traceback" not in said and len(server.commands) == 5       # nothing is rendered after it
    assert not list((tmp_path / "run").glob("match-*")) and not (tmp_path / "run" / "summary.json").exists()


def test_a_match_carries_on_past_silent_settings(server, matching):
    """The old fault: one try with the section off, and every render after it was silent."""
    server.gain = lambda command: 0.0 if {"module": "fxParameters", "key": "sectionActive", "value": "false"} in command[
        "edits"] else 1.0
    summary = matching()
    assert summary["renderer"]["reproducible"] is True
    assert summary["shortlist"]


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
    store.close()
    caveats = matching("--run-id", "new")["caveats"]
    (said,) = [c for c in caveats if "before 0.7.145" in c]
    assert "with-notes, plain-notes." in said and "python-chain" not in said and "rerun a match" in said
    assert not any("before 0.7.145" in c for c in matching_again(matching, tmp_path))


def matching_again(matching, tmp_path):
    return matching("--out-dir", str(tmp_path / "clean")) and json.loads(
        (tmp_path / "clean" / "summary.json").read_text())["caveats"]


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
