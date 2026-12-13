"""Playback levels, audition pages and DI library descriptors."""

from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import audition as A  # noqa: E402
import build_di_library as L  # noqa: E402


def test_every_clip_on_a_page_plays_at_one_loudness_under_the_ceiling(tmp_path):
    np = pytest.importorskip("numpy", reason="needs the analysis extra")
    pytest.importorskip("pyloudnorm", reason="needs the analysis extra")
    import pyloudnorm
    import soundfile as sf

    rate = 48000
    t = np.arange(rate * 3) / rate
    quiet = (0.01 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    spiky = quiet.copy()
    spiky[::rate // 4] = 0.9                       # peaks a -20 LUFS match would clip
    (tmp_path / "raw").mkdir()
    for name, audio in (("song.wav", quiet), ("A-riff-1.wav", quiet), ("B-riff-1.wav", spiky)):
        sf.write(str(tmp_path / "raw" / name), audio, rate, subtype="FLOAT")
    record = {"candidates": [{"id": c, "renders": {"riff-1": f"{c}-riff-1.wav"}} for c in "AB"]}
    A.level_page(tmp_path, record)
    assert record["loudness_lufs"] < A.TARGET_LUFS     # the spiky clip set the level
    meter = pyloudnorm.Meter(rate)
    levels = []
    for name in ("song.wav", "A-riff-1.wav", "B-riff-1.wav"):
        clip, _ = sf.read(str(tmp_path / name))
        levels.append(meter.integrated_loudness(clip))
        assert 20 * np.log10(np.abs(clip).max()) <= A.CEILING_DB + 0.05
    assert max(levels) - min(levels) < 0.2
    assert A.page_level([(-30.0, -20.0)]) == A.TARGET_LUFS


def test_the_audition_page_lists_every_candidate_for_every_riff_and_escapes_text():
    record = {"song": {"path": "/x/My <Song>.mp3", "start_s": 83.0, "seconds": 12.0,
                       "file": "song.wav"},
              "dis": [{"id": "riff-1", "name": "dark"}, {"id": "riff-2", "name": "bright"}],
              "candidates": [{"id": c, "amp": "PR12", "note": "a <b> note",
                              "renders": {"riff-1": f"{c}-riff-1.wav", "riff-2": f"{c}-riff-2.wav"}}
                             for c in "AB"]}
    page = A.page(record)
    for c in "AB":
        for r in ("riff-1", "riff-2"):
            assert f'src="{c}-{r}.wav"' in page
    assert "My &lt;Song&gt;.mp3" in page and "a &lt;b&gt; note" in page
    assert "1:23.0" in page and "1:35.0" in page


def test_riffs_are_placed_in_thirds_by_rank():
    words = L.thirds({f"r{i}": i for i in range(6)}, ("dark", "middle", "bright"))
    assert [words[f"r{i}"] for i in range(6)] == ["dark", "dark", "middle", "middle",
                                                  "bright", "bright"]


def test_a_riff_description_counts_plucked_notes():
    np = pytest.importorskip("numpy", reason="needs the analysis extra")
    rate = 48000
    out = np.zeros(rate * 4)
    t = np.arange(rate // 2) / rate
    note = np.sin(2 * np.pi * 196 * t) * np.exp(-6 * t)
    for k in range(8):                             # two plucks a second
        out[k * rate // 2:(k + 1) * rate // 2] += note
    playing, notes, brightness = L.describe(out, rate)
    assert playing > 0.5 and 1.5 <= notes <= 2.5 and 150 < brightness < 600
