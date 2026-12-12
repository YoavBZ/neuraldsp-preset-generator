"""learn/morgan_edition.py: learn renders Morgan Amps Suite X by default, in the original's layout up to the plugin,
and warms a render after a setting change on X (2026-12-05)."""

import pytest

from learn import morgan_edition as ME


def test_edition_defaults_to_x_and_refuses_the_retired_original(monkeypatch):
    monkeypatch.delenv(ME.EDITION_ENV, raising=False)
    assert ME.edition() == "x" and ME.render_path() == ME.render_path("x") != "original"
    assert ME.edition("x") == "x"
    with pytest.raises(ValueError):
        ME.edition("X")
    # the pack declares MASX: "original" would render X under the original's label (2026-12-12)
    with pytest.raises(ValueError, match="retired"):
        ME.edition("original")
    monkeypatch.setenv(ME.EDITION_ENV, "original")
    with pytest.raises(ValueError, match="retired"):
        ME.edition()
    with pytest.raises(ValueError, match="retired"):
        ME.render_path()
    # old records keep their label
    assert ME.render_path("original") == "original"


def test_a_renderer_asked_for_the_original_refuses_instead_of_mislabelling_x(monkeypatch, tmp_path):
    monkeypatch.delenv(ME.EDITION_ENV, raising=False)
    with pytest.raises(ValueError, match="retired"):
        ME.EditionRenderer("morgan", edition_name="original", binary=tmp_path / "unused", workdir=tmp_path)
    monkeypatch.setenv(ME.EDITION_ENV, "original")
    with pytest.raises(ValueError, match="retired"):
        ME.EditionRenderer("morgan", binary=tmp_path / "unused", workdir=tmp_path)
    monkeypatch.delenv(ME.EDITION_ENV)
    r = ME.EditionRenderer("morgan", binary=tmp_path / "unused", workdir=tmp_path)
    try:
        # the label a record gets names the plugin the renderer selects
        assert r._au_triple()["subtype"] == "MASX" and r.render_path["bundle"] == ME.X_BUNDLE
    finally:
        r.close()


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


def test_xs_change_warmup_is_the_packs():
    from packs.loader import load_pack

    assert load_pack("morgan").calibration["change_warmup_s"] == ME.X_CHANGE_WARMUP_S
    assert not hasattr(ME, "state_key") and not hasattr(ME, "base_applies_change_warmup")   # one owner: renderer_au


class _Process:
    def poll(self):
        return None


def _bare(edition):
    """An EditionRenderer with no plugin behind it: the parent's `_exchange` records what would be sent."""
    cls = ME.EditionRenderer
    r = object.__new__(cls)
    r.edition, r._edition_bin_dir = edition, None
    r._pack_cache, r._plugin_version, r.pack_id = None, None, "morgan"
    r._process = _Process()
    return r


class _Stream:
    """A server process whose stdin records each command line; the renderer's `_readline` is replaced."""

    def __init__(self):
        import io

        self.stdin = io.StringIO()

    def poll(self):
        return None

    def commands(self):
        import json

        return [json.loads(line) for line in self.stdin.getvalue().splitlines()]


def _real_x_renderer(monkeypatch, tmp_path):
    """The real EditionRenderer over the real AudioUnitRenderer: only the server process and its replies are fake."""
    monkeypatch.delenv(ME.EDITION_ENV, raising=False)
    r = ME.EditionRenderer("morgan", binary=tmp_path / "unused", workdir=tmp_path)
    return r


def _five_renders(r):
    """Renders 1,1,2 in one process, then 2,2 in a new one -> (commands sent, reply timeouts)."""
    cmd = {"out": "/o.wav", "input": "/d.wav", "amplitude": 1.0, "selectAmp": 1,
           "edits": [{"module": "cabParameters", "key": "leftCabStereo", "value": "true"}]}
    timeouts, sent = [], []
    r._readline = lambda timeout: timeouts.append(timeout) or {"ok": True}
    for amp, new_process in ((1, True), (1, False), (2, False), (2, True), (2, False)):
        if new_process:
            r._process = _Stream()
        r._exchange(dict(cmd, selectAmp=amp), timeout=10.0)
        sent.append(r._process.commands()[-1])
    assert cmd["edits"][0]["key"] == "leftCabStereo"                      # the caller's command is not changed
    return sent, timeouts


def test_learns_x_renders_are_not_warmed_and_say_so(monkeypatch, tmp_path):
    """The real child over the real parent (2026-12-12): the child once tracked the state too and overwrote it before
    the parent looked, so nothing warmed while the identity claimed change_warmup_s=1. Now the parent alone owns the
    rule, learn's X passes 0 (what shipped), and the identity no longer claims a warm-up."""
    r = _real_x_renderer(monkeypatch, tmp_path)
    try:
        assert r.change_warmup_s == 0.0
        sent, timeouts = _five_renders(r)
        assert [c.get("warmup", 0.0) for c in sent] == [0.0] * 5
        assert timeouts == [10.0] * 5
        assert all(c["edits"] == [{"module": "cabParameters", "key": "cabStereo", "value": "true"}] for c in sent)
        assert "change_warmup_s" not in r._quality_identity() and r._quality_identity().endswith(";edition=x")
    finally:
        r._process = None
        r.close()


def test_an_x_caller_can_ask_for_the_packs_warmup_and_the_parent_applies_it_once(monkeypatch, tmp_path):
    monkeypatch.delenv(ME.EDITION_ENV, raising=False)
    r = ME.EditionRenderer("morgan", binary=tmp_path / "unused", workdir=tmp_path,
                           change_warmup_s=ME.X_CHANGE_WARMUP_S)
    try:
        sent, timeouts = _five_renders(r)
        w = ME.X_CHANGE_WARMUP_S
        assert [c.get("warmup", 0.0) for c in sent] == [w, 0.0, w, w, 0.0]
        assert timeouts == [10.0 + 2 * w, 10.0, 10.0 + 2 * w, 10.0 + 2 * w, 10.0]
        assert r._quality_identity().endswith(f"change_warmup_s={w:g};edition=x")
    finally:
        r._process = None
        r.close()


def test_the_x_renderer_matches_the_base_renderers_commands(monkeypatch, tmp_path):
    """Same commands in, same warm-up and edits out as the shipped renderer on the same pack and warm-up."""
    from match.renderer_au import AudioUnitRenderer

    for warmup in (0.0, None):
        x = _real_x_renderer(monkeypatch, tmp_path) if warmup == 0.0 else ME.EditionRenderer(
            "morgan", binary=tmp_path / "unused", workdir=tmp_path, change_warmup_s=ME.X_CHANGE_WARMUP_S)
        base = AudioUnitRenderer("morgan", binary=tmp_path / "unused", workdir=tmp_path)
        if warmup is not None:
            base.change_warmup_s = warmup
        try:
            assert x.change_warmup_s == base.change_warmup_s
            assert _five_renders(x) == _five_renders(base)
        finally:
            for r in (x, base):
                r._process = None
                r.close()


def test_x_refuses_a_right_cab_switch_alone_before_anything_is_sent(monkeypatch, tmp_path):
    r = _real_x_renderer(monkeypatch, tmp_path)
    try:
        r._process = _Stream()
        with pytest.raises(ValueError, match="rightCabStereo"):
            r._exchange({"out": "/o.wav", "selectAmp": 1,
                         "edits": [{"module": "cabParameters", "key": "rightCabStereo", "value": "true"}]})
        assert r._process.commands() == []
        r._readline = lambda timeout: {"ok": True}
        r._exchange({"probe": True})                                       # a non-render command passes as is
        assert r._process.commands() == [{"probe": True}]
    finally:
        r._process = None
        r.close()


def test_the_x_render_identity_follows_this_modules_source(monkeypatch, tmp_path):
    from match.renderer_au import AudioUnitRenderer

    x = _real_x_renderer(monkeypatch, tmp_path)
    (tmp_path / "unused").write_bytes(b"binary")
    base = AudioUnitRenderer("morgan", binary=tmp_path / "unused", workdir=tmp_path)
    try:
        assert x._renderer_build().startswith(base._renderer_build() + "+edition-")
    finally:
        x.close()
        base.close()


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
    assert not np.any(_k_renderer(None, np.zeros_like).render(di, 1, {}))      # not X: untouched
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
    r = _edition_renderer(monkeypatch, None, [zeros])
    assert r._one_render(di, {}, 64) is zeros                 # not X: the parent's auto-isolate path


def test_the_x_render_path_record_names_the_bundle_version_and_server():
    rp = ME.render_path("x")
    assert rp["bundle"] == "Morgan Amps Suite X.component" and rp["version"] == ME.X_PLUGIN_VERSION
    assert len(rp["server_sha256"]) == 64 and ME.render_path("original") == "original"
    assert ME.render_path("x", "1.0.1")["version"] == "1.0.1"
