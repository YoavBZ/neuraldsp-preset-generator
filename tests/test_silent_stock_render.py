"""Who speaks first on a silent stock render (the full-flow audit's RO-1 and model-3): the render stage stops on exact
silence (`learn/direct_existing.inference_gain_db`), and `scripts/model_preset.py` warns of what the stage lets through.

The real `product_path.cmd_render` on a made-up renderer; the other stages are test_model_preset_stages' stand-ins."""

from __future__ import annotations

import json
import subprocess
import sys
import types

import pytest

from tests.test_model_preset_stages import M, song, stages  # noqa: F401  (song: the fixture)

SILENT, ALMOST = 0.0, 1e-7


@pytest.fixture
def stock(song, monkeypatch):  # noqa: F811
    """The render stage in this process, its six kept renders times `gains` (AMPS' order, two guitars each).
    -> (gains, the times the stage ran)."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import amp_di_compare as A1
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import product_path as PP
    from learn import song_bank as SB

    gains, ran, kept = [1.0] * 6, [], []
    n = int((2 * PS.TRIM_S + PS.SEC_S) * PS.SR)
    dis = {d: 0.05 * np.random.default_rng(i).standard_normal(n) for i, d in enumerate(("a", "b"))}

    class Renderer:
        primed = False

        def render(self, di, sel, x):
            if not self.primed:                                            # the discarded first render of each process
                self.primed = True
                return np.stack([di, di], 1)
            kept.append(1)
            return np.stack([di, di], 1).astype(np.float64) * gains[len(kept) - 1]

        def close(self):
            pass

    (song.root / "plan.json").write_text(json.dumps(
        {"stock": {"clean": [{"di": d, "di_path": d, "start_s": 0.0} for d in dis]}}))
    monkeypatch.setattr(A1, "a1_dir", lambda: song.root)
    monkeypatch.setattr(PS, "section_audio", lambda path, start: dis[path])
    monkeypatch.setattr(SB, "measure", lambda x: x)
    monkeypatch.setattr(LO, "_wait_cap", lambda: None)
    monkeypatch.setattr(CB, "new_renderer", Renderer)
    child = subprocess.run

    def run(cmd, *a, **k):
        if list(cmd[2:4]) != ["learn.product_path", "render"]:
            return child(cmd, *a, **k)
        ran.append(1)
        kept.clear()
        (song.work / "answers.json").write_text(json.dumps({"cls": "clean", "model_lufs": -20.0, "answers": {
            amp: {"select": i, "settings": {"amp/gain": "0.5"}} for i, amp in enumerate(PP.AMPS)}}))
        try:
            PP.cmd_render(types.SimpleNamespace(dir=cmd[4]))
        except SystemExit as e:
            print(e, file=sys.stderr, flush=True)
            return subprocess.CompletedProcess(cmd, 1)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(M.subprocess, "run", run)
    return gains, ran


@pytest.mark.parametrize("case", ["exact silence", "almost silent", "a folder made before the stop"])
def test_exact_silence_stops_the_run_and_the_warning_is_for_the_rest(song, stock, case):  # noqa: F811
    from learn import product_path as PP

    gains, ran = stock
    amp = PP.AMPS[1]                                                       # its second guitar: the fourth kept render
    if case == "exact silence":
        gains[3] = SILENT
        code, said = song.run()
        assert code == 2 and "Warning:" not in said and not song.out.exists()
        assert not (song.work / "renders.json").exists()
        assert said.index("every sample is zero") < said.index("The render stage failed (exit code 1)")
        assert "run the same command again once" in said and "answer by research" in " ".join(said.split())
        assert stages(song.calls()) == ["separate", "answers"]
        gains[3] = 1.0                                                     # the one rerun: the renders, and what follows
        code, said = song.run()
        assert code == 0 and "Warning:" not in said and song.out.exists()
        assert stages(song.calls()) == ["pick", "canary"] and len(ran) == 2
        return
    if case == "almost silent":
        gains[3] = ALMOST
    else:
        assert song.run()[0] == 0
        p = song.work / "renders.json"
        doc = json.loads(p.read_text())
        doc["lufs"][amp][1] = -70.0
        p.write_text(json.dumps(doc))
        gains[3] = SILENT                                                  # its renders are kept: the stage isn't asked
    code, said = song.run()
    warned = [x for x in said.splitlines() if x.startswith("Warning:")]
    assert code == 0 and song.out.exists() and len(ran) == 1
    assert len(warned) == 1 and amp in warned[0] and "silent or almost silent" in warned[0] and "new --work" in warned[0]
    assert json.loads((song.work / "renders.json").read_text())["lufs"][amp][1] == -70.0
    assert json.loads((song.work / "run.json").read_text())["silent_renders"] == [amp]
