"""learn/morgan_edition.py: learn renders Morgan Amps Suite X by default, in the original's layout up to the plugin,
and warms a render after a setting change on X (2026-12-05)."""

import pytest

from learn import morgan_edition as ME


def test_edition_defaults_to_x_and_reads_the_environment(monkeypatch):
    monkeypatch.delenv(ME.EDITION_ENV, raising=False)
    assert ME.edition() == "x" and ME.render_path() == ME.render_path("x") != "original"
    monkeypatch.setenv(ME.EDITION_ENV, "original")
    assert ME.edition() == "original" == ME.render_path()
    assert ME.edition("x") == "x"
    with pytest.raises(ValueError):
        ME.edition("X")


def test_x_edits_fold_the_per_side_cab_stereo_into_one_switch_following_the_left():
    edits = [("cabParameters", "leftCabStereo", "true"), ("pr12Amp", "pr12Bass", "0.4"),
             ("cabParameters", "rightCabStereo", "true"), ("cabParameters", "leftMicType", "3")]
    assert ME.x_edits(edits) == [("pr12Amp", "pr12Bass", "0.4"), ("cabParameters", "leftMicType", "3"),
                                 ("cabParameters", "cabStereo", "true")]
    assert ME.x_edits([("pr12Amp", "pr12Bass", "0.4")]) == [("pr12Amp", "pr12Bass", "0.4")]
    assert ME.x_edits([("cabParameters", "leftCabStereo", "true"), ("cabParameters", "rightCabStereo", "false")]) == [
        ("cabParameters", "cabStereo", "true")]
    assert ME.x_edits([("cabParameters", "rightCabStereo", "true"), ("cabParameters", "leftCabStereo", "false")]) == [
        ("cabParameters", "cabStereo", "false")]
    with pytest.raises(ValueError):
        ME.x_edits([("cabParameters", "rightCabStereo", "true")])
    assert ME.x_edit_dicts([{"module": "cabParameters", "key": "leftCabStereo", "value": "true"}]) == [
        {"module": "cabParameters", "key": "cabStereo", "value": "true"}]


def test_an_x_preset_file_reads_in_the_original_layout():
    x = {"cabParameters/cabStereo": "true", "pr12Amp/pr12Bass": "0.4"}
    assert ME.per_side_cab_stereo(x) == {"pr12Amp/pr12Bass": "0.4", "cabParameters/leftCabStereo": "true",
                                         "cabParameters/rightCabStereo": "true"}
    t = {("cabParameters", "cabStereo"): "false"}
    assert ME.per_side_cab_stereo(t) == {("cabParameters", "leftCabStereo"): "false",
                                         ("cabParameters", "rightCabStereo"): "false"}
    legacy = {"cabParameters/leftCabStereo": "true", "cabParameters/rightCabStereo": "false"}
    assert ME.per_side_cab_stereo(legacy) == legacy
    assert ME.FACTORY.name == "Morgan Amps Suite X"


def test_state_key_ignores_files_gain_and_timing():
    a = {"out": "/a.wav", "input": "/d.wav", "amplitude": 1.0, "selectAmp": 1, "edits": [{"module": "m"}]}
    b = dict(a, out="/b.wav", warmup=1.0, settle=0)
    assert ME.state_key(a) == ME.state_key(b)
    assert ME.state_key(a) != ME.state_key(dict(a, selectAmp=2))


class _Process:
    def poll(self):
        return None


def _bare(edition):
    """An EditionRenderer with no plugin behind it: the parent's `_exchange` records what would be sent."""
    cls = ME.EditionRenderer
    r = object.__new__(cls)
    r.edition, r._last_state, r._last_process, r._edition_bin_dir = edition, None, None, None
    r._pack_cache, r._plugin_version, r.pack_id = None, None, "morgan"
    r._process = _Process()
    return r


def test_x_writes_x_edits_and_warms_only_after_a_state_change(monkeypatch):
    from match.renderer_au import AudioUnitRenderer

    sent = []
    monkeypatch.setattr(AudioUnitRenderer, "_exchange", lambda self, command, timeout=None: sent.append(
        (command, timeout)) or {"ok": True})
    # this class's own warmup; since 0.7.131 the shipped renderer warms from the pack instead (the next tests)
    monkeypatch.setattr(ME, "base_applies_change_warmup", lambda pack: False)
    r = _bare("x")
    a = {"out": "/o1.wav", "input": "/d.wav", "amplitude": 1.0, "selectAmp": 1,
         "edits": [{"module": "cabParameters", "key": "leftCabStereo", "value": "true"}]}
    r._exchange(a, timeout=10.0)
    r._exchange(dict(a, out="/o2.wav"), timeout=10.0)                  # the same state again: not warmed
    r._exchange(dict(a, out="/o3.wav", selectAmp=2), timeout=10.0)      # a change: warmed
    r._process = _Process()                                             # a new process: warmed again
    r._exchange(dict(a, out="/o4.wav", selectAmp=2), timeout=10.0)
    assert [c.get("warmup") for c, _ in sent] == [ME.X_CHANGE_WARMUP_S, None, ME.X_CHANGE_WARMUP_S,
                                                  ME.X_CHANGE_WARMUP_S]
    assert sent[0][1] == 10.0 + 2 * ME.X_CHANGE_WARMUP_S and sent[1][1] == 10.0
    assert sent[0][0]["edits"] == [{"module": "cabParameters", "key": "cabStereo", "value": "true"}]
    assert a["edits"][0]["key"] == "leftCabStereo"                     # the caller's command is not changed
    assert r._au_triple() == ME.X_AUDIO_UNIT
    assert r._quality_identity  # defined


def test_the_original_edition_sends_the_commands_unchanged(monkeypatch):
    from match.renderer_au import AudioUnitRenderer

    sent = []
    monkeypatch.setattr(AudioUnitRenderer, "_exchange", lambda self, command, timeout=None: sent.append(command))
    r = _bare("original")
    a = {"out": "/o1.wav", "selectAmp": 1, "edits": [{"module": "cabParameters", "key": "leftCabStereo",
                                                       "value": "true"}]}
    r._exchange(a)
    assert sent == [a] and sent[0] is a


def test_tone_kings_learn_renderers_retire_with_the_original(tmp_path):
    there = tmp_path / "there"
    there.mkdir()
    assert ME.tone_king_retired_refusal(there, there) is None
    why = ME.tone_king_retired_refusal(tmp_path / "gone.component", there)
    assert "retired" in why and "gone.component" in why and "toneking_x" in why


def test_every_tone_king_render_path_in_learn_checks_for_the_original():
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1] / "learn"
    ec = (root / "every_control.py").read_text()
    init = ec[ec.index("class ToneKingRenderer:"):ec.index("def render(self, di32, x):")]
    assert "require_original_tone_king()" in init
    tb = (root / "tk_baseline.py").read_text()
    for fn in ("def menu():", "def render(split, i, n):", "def repeat():"):
        body = tb[tb.index(fn):]
        assert body.index("require_original_tone_king()") < body.index("\ndef ", 1)


class _Result:
    def __init__(self, audio):
        self.audio = audio


class _Stub:
    def __init__(self, out):
        self.out = out

    def render(self, x, settings):
        return _Result(self.out(x))


def _k_renderer(edition, out):
    from learn import knob_ceiling as K

    rr = object.__new__(K.Renderer)
    rr.edition, rr.count, rr.r = edition, 0, _Stub(out)
    return rr


def test_knob_ceilings_guard_stops_a_silent_first_render_on_x_only():
    np = pytest.importorskip("numpy")
    di = np.ones(64, np.float32)
    with pytest.raises(SystemExit, match="exact silence"):
        _k_renderer("x", np.zeros_like).render(di, 1, {})
    assert not np.any(_k_renderer("original", np.zeros_like).render(di, 1, {}))      # the original: untouched
    assert np.all(_k_renderer("x", lambda x: x * 0.5).render(di, 1, {}) == 0.5)       # sound on X: passes
    assert not np.any(_k_renderer("x", np.zeros_like).render(np.zeros(64, np.float32), 1, {}))   # silence in: no stop


def _edition_renderer(monkeypatch, edition, outputs):
    """An EditionRenderer whose parent `_one_render` returns `outputs` in turn (no plugin)."""
    from match.renderer_au import AudioUnitRenderer

    it = iter(outputs)
    monkeypatch.setattr(AudioUnitRenderer, "_one_render", lambda self, di, settings, frames: next(it))
    r = _bare(edition)
    r._guarded_process = None
    return r


def test_the_edition_renderer_stops_a_silent_first_render_per_x_process_before_the_retry(monkeypatch):
    np = pytest.importorskip("numpy")
    from match.renderer_au import AudioUnitError

    di, zeros, sound = np.ones(64, np.float32), np.zeros(64, np.float32), np.full(64, 0.5, np.float32)
    r = _edition_renderer(monkeypatch, "x", [zeros])
    with pytest.raises(AudioUnitError, match="exact silence"):
        r._one_render(di, {}, 64)
    r = _edition_renderer(monkeypatch, "x", [sound, zeros, zeros])
    assert r._one_render(di, {}, 64) is sound
    assert r._one_render(di, {}, 64) is zeros                 # later renders in the same process: not this guard's
    r._process = _Process()                                   # a new process: guarded again
    with pytest.raises(AudioUnitError):
        r._one_render(di, {}, 64)
    r = _edition_renderer(monkeypatch, "x", [zeros])
    assert r._one_render(zeros, {}, 64) is zeros              # silence in, silence out: not a fault
    r = _edition_renderer(monkeypatch, "original", [zeros])
    assert r._one_render(di, {}, 64) is zeros                 # the original keeps the parent's auto-isolate path


def test_the_change_warmup_is_applied_once_when_the_shipped_renderer_applies_it(monkeypatch):
    from match.renderer_au import AudioUnitRenderer

    class Pack:
        calibration = {"change_warmup_s": 1.0}

    sent = []
    monkeypatch.setattr(AudioUnitRenderer, "_exchange", lambda self, command, timeout=None: sent.append(command))
    monkeypatch.setattr(ME, "base_applies_change_warmup", lambda pack: True)
    r = _bare("x")
    r._pack = lambda: Pack()
    r._exchange({"out": "/o.wav", "selectAmp": 1, "edits": []})
    assert "warmup" not in sent[0]                            # the parent warms, from the pack's calibration
    monkeypatch.setattr(ME, "base_applies_change_warmup", lambda pack: False)
    r._exchange({"out": "/o2.wav", "selectAmp": 2, "edits": []})
    assert sent[1]["warmup"] == ME.X_CHANGE_WARMUP_S


def test_base_applies_change_warmup_reads_the_pack_and_the_shipped_renderer():
    class P:
        def __init__(self, c):
            self.calibration = c

    assert ME.base_applies_change_warmup(P({})) is False
    from match import renderer_au

    shipped = "change_warmup_s" in open(renderer_au.__file__).read()
    assert ME.base_applies_change_warmup(P({"change_warmup_s": 1.0})) is shipped


def test_the_x_render_path_record_names_the_bundle_version_and_server():
    rp = ME.render_path("x")
    assert rp["bundle"] == "Morgan Amps Suite X.component" and rp["version"] == ME.X_PLUGIN_VERSION
    assert len(rp["server_sha256"]) == 64 and ME.render_path("original") == "original"
    assert ME.render_path("x", "1.0.1")["version"] == "1.0.1"
