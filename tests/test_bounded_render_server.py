"""The learn-owned bounded render server (`learn/au_render_server_bounded.swift`): it must stay the
shipped server plus a bounded decoded-DI cache, and `knob_ceiling.Renderer` must run it (pretrain-set
plan, amendment 2). Both servers carry the same MAIN-LOOP-PRIME block for the X editions (0.7.131):
it is stripped from both copies before they are compared, and compared byte for byte on its own."""

import pathlib
import re
import shutil
import sys

import pytest

from learn import knob_ceiling as K

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHIPPED = ROOT / "scripts" / "au_render_server.swift"


PRIME = re.compile(r"// MAIN-LOOP-PRIME BEGIN\n.*?// MAIN-LOOP-PRIME END\n", re.S)


def _without_prime(text):
    return PRIME.sub("", text)


def _without_bounded_blocks(text):
    text = re.sub(r"\A// LEARN-OWNED COPY.*?// END OF LEARN-OWNED HEADER\n", "", text, count=1, flags=re.S)
    text = re.sub(r"[ \t]*// BOUNDED-CACHE BEGIN.*?// BOUNDED-CACHE END[^\n]*\n", "", text, flags=re.S)
    return _without_prime(text)


def test_bounded_server_is_the_shipped_server_plus_the_marked_cache_blocks():
    bounded = K.BOUNDED_SERVER_SOURCE.read_text()
    assert _without_bounded_blocks(bounded) == _without_prime(SHIPPED.read_text()).replace(
        "var excitationCache: [String: [[Float]]] = [:]\n", "", 1)
    assert bounded.count("// BOUNDED-CACHE BEGIN") == 2
    assert bounded.count("// MAIN-LOOP-PRIME BEGIN") == 1


def test_both_servers_carry_the_same_main_loop_prime_byte_for_byte():
    """The shipped server primes the X editions with learn's block, unchanged (0.7.131)."""
    shipped, bounded = SHIPPED.read_text(), K.BOUNDED_SERVER_SOURCE.read_text()
    assert len(PRIME.findall(shipped)) == len(PRIME.findall(bounded)) == 1
    assert PRIME.search(shipped).group(0) == PRIME.search(bounded).group(0)
    # at the same place: after the render buffer is allocated, before the first command
    assert shipped.index("let outBuffer = AVAudioPCMBuffer") < shipped.index("// MAIN-LOOP-PRIME BEGIN")
    assert shipped.index("// MAIN-LOOP-PRIME END") < shipped.index("while let line = readLine(")


def test_bounded_cache_keeps_a_handful_and_touches_every_render():
    bounded = K.BOUNDED_SERVER_SOURCE.read_text()
    kept = int(re.search(r"let EXCITATION_CACHE_KEPT = (\d+)", bounded).group(1))
    assert kept == K.DI_FILES_KEPT                            # the same bound as the DI files on disk
    # the touch follows the cache fill, so the DI being rendered is the most recent and never evicted
    assert bounded.index("excitationCache[cacheKey] = channels") < bounded.index("touchExcitation(cacheKey)")
    assert bounded.index("touchExcitation(cacheKey)") < bounded.index("let source = channels!")


def test_renderer_runs_the_bounded_binary_and_removes_its_build_directory(monkeypatch):
    made = {}

    def fake_build(directory):
        path = pathlib.Path(directory) / K.BOUNDED_SERVER_SOURCE.stem
        path.write_text("binary")
        made["dir"] = pathlib.Path(directory)
        return path

    class FakeAU:
        def __init__(self, pack_id, **kw):
            made["kw"] = kw
            self.closed = False

        def close(self):
            self.closed = True

    monkeypatch.setattr(K, "build_bounded_server", fake_build)
    monkeypatch.setattr(K, "renderer_class", lambda *a: FakeAU)
    monkeypatch.delenv(K.EDITION_ENV, raising=False)
    rr = K.Renderer()
    assert made["kw"]["binary"] == made["dir"] / "au_render_server_bounded"
    assert made["kw"]["isolate"] is True and made["kw"]["process_policy"] == "reuse"
    assert made["dir"].exists()
    rr.close()
    assert rr.r.closed and not made["dir"].exists()


def test_a_failed_build_leaves_no_directory(monkeypatch, tmp_path):
    seen = []

    def failing(directory):
        seen.append(pathlib.Path(directory))
        raise RuntimeError("swiftc failed")

    monkeypatch.setattr(K, "build_bounded_server", failing)
    with pytest.raises(RuntimeError):
        K.Renderer()
    assert seen and not seen[0].exists()


def test_the_shipped_renderer_still_builds_the_shipped_server():
    from match import renderer_au

    assert renderer_au.SERVER_SOURCE == SHIPPED
    assert "excitationOrder" not in SHIPPED.read_text()


@pytest.mark.skipif(sys.platform != "darwin" or shutil.which("swiftc") is None,
                    reason="needs swiftc on macOS")
def test_bounded_server_compiles(tmp_path):
    binary = K.build_bounded_server(tmp_path)
    assert binary.exists() and binary.stat().st_size > 0


def test_the_main_loop_prime_runs_for_the_x_editions_only_and_before_any_command():
    """X renders exact zeros until the main run loop turns after its first render (2026-12-05); the
    block that turns it stays gated on the X subtypes, so the original plugins' renders are unchanged."""
    bounded = K.BOUNDED_SERVER_SOURCE.read_text()
    block = re.search(r"// MAIN-LOOP-PRIME BEGIN\n(.*?)// MAIN-LOOP-PRIME END\n", bounded, re.S).group(1)
    assert 'let MAIN_LOOP_PRIMED_SUBTYPES: Set<String> = ["MASX", "NTKX"]' in block
    assert "if MAIN_LOOP_PRIMED_SUBTYPES.contains(args[2]) {" in block
    gated = block.split("if MAIN_LOOP_PRIMED_SUBTYPES.contains(args[2]) {", 1)[1]
    assert gated.index("unit.renderBlock") < gated.index("CFRunLoopRunInMode")
    # after allocation, before the first command is read
    assert bounded.index("let outBuffer = AVAudioPCMBuffer") < bounded.index("// MAIN-LOOP-PRIME BEGIN")
    assert bounded.index("// MAIN-LOOP-PRIME END") < bounded.index("while let line = readLine(")


def test_edition_defaults_to_x_and_reads_the_environment(monkeypatch):
    monkeypatch.delenv(K.EDITION_ENV, raising=False)
    assert K.DEFAULT_EDITION == "x" and K.edition() == "x"
    assert K.renderer_class()._au_triple(object.__new__(K.renderer_class())) == K.X_AUDIO_UNIT
    monkeypatch.setenv(K.EDITION_ENV, "original")
    assert K.edition() == "original"
    assert K.edition("x") == "x"
    monkeypatch.setenv(K.EDITION_ENV, "x")
    assert K.edition() == "x"
    assert K.edition("original") == "original"
    with pytest.raises(ValueError):
        K.edition("X")


def test_x_edits_fold_the_per_side_cab_stereo_into_one_switch():
    edits = [("cabParameters", "leftCabStereo", "true"), ("pr12Amp", "pr12Bass", "0.4"),
             ("cabParameters", "rightCabStereo", "true"), ("cabParameters", "leftMicType", "3")]
    assert K.x_edits(edits) == [("pr12Amp", "pr12Bass", "0.4"), ("cabParameters", "leftMicType", "3"),
                                ("cabParameters", "cabStereo", "true")]
    assert K.x_edits([("pr12Amp", "pr12Bass", "0.4")]) == [("pr12Amp", "pr12Bass", "0.4")]
    # unequal sides follow the left (the original renders (true, false) as (true, true), 2026-12-05)
    assert K.x_edits([("cabParameters", "leftCabStereo", "true"), ("cabParameters", "rightCabStereo", "false")]) == [
        ("cabParameters", "cabStereo", "true")]
    assert K.x_edits([("cabParameters", "rightCabStereo", "true"), ("cabParameters", "leftCabStereo", "false")]) == [
        ("cabParameters", "cabStereo", "false")]
    with pytest.raises(ValueError):
        K.x_edits([("cabParameters", "rightCabStereo", "true")])


def test_the_x_renderer_class_loads_x_and_writes_x_edits():
    original, x = K.renderer_class("original"), K.renderer_class("x")
    assert x._au_triple(object.__new__(x)) == K.X_AUDIO_UNIT
    settings = {"select": 1, "edits": [["cabParameters", "leftCabStereo", "false"],
                                       ["cabParameters", "rightCabStereo", "false"]]}
    assert x._state_command(object.__new__(x), settings) == {
        "selectAmp": 1, "edits": [{"module": "cabParameters", "key": "cabStereo", "value": "false"}]}
    assert original._state_command(object.__new__(original), settings)["edits"] == [
        {"module": "cabParameters", "key": "leftCabStereo", "value": "false"},
        {"module": "cabParameters", "key": "rightCabStereo", "value": "false"}]
