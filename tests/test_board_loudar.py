"""The board's real-song carriers (`learn/board_loudar.py`): its copies of the board's constants, the jobs and their
seeds, the input refusal, the render check, and that it imports nothing from the project but `loudar_run`. Pure: no
numpy, no LOUDAR; test keys are plainly made up."""
import ast
import pathlib

import pytest

from learn import board as B
from learn import board_loudar as BL
from learn import board_real as BR
from learn import ks_extend as X
from learn import loudar_run as LR
from learn import trusted_data as T

SRC = pathlib.Path(BL.__file__)


def test_the_copies_equal_the_boards_constants():
    assert BL.SR == B.CARRIER_SR and BL.LEAD_IN_S == B.LEAD_IN_S and BL.SONG_SECONDS == B.SONG_SECONDS
    assert BL.CARRIER_SAMPLES == B.CARRIER_SAMPLES == 492000
    assert BL.RECIPES == B.REAL_CARRIERS
    assert BL.LOUDAR_CHECKPOINT == B.LOUDAR_CHECKPOINT == LR.CHECKPOINT
    assert BL.LOUDAR_SETTING == B.LOUDAR_SETTING and BL.LOUDAR_SETTING in LR.SETTINGS
    assert BL.LOUDAR_THREADS == B.LOUDAR_THREADS == LR.THREADS
    assert BL.LOUDAR_SEED_SLOT == B.LOUDAR_SEED_SLOT == 0
    assert BL.DISK_GUARD_GB == T.DISK_GUARD_GB
    assert BL.REAL_V2 == BR.REAL_V2 and BL.EXCERPTS == BR.excerpts_path("x").name


def test_it_imports_nothing_from_the_project_but_loudar_run():
    tree = ast.parse(SRC.read_text())
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add(n.module + ("." + ".".join(a.name for a in n.names) if n.module == "learn" else ""))
    project = {m for m in mods if m.startswith("learn") or m in ("loudar_run",)}
    assert project == {"learn.loudar_run", "loudar_run"}
    top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert not any("numpy" in ast.dump(n) or "torch" in ast.dump(n) for n in top)     # stdlib at import


def _ex():
    return {"songs": {"b" * 12: {"candidates": [{"id": "c1"}, {"id": "c2"}]}, "a" * 12: {"candidates": [{"id": "c1"}]}}}


def test_jobs_take_their_seeds_from_the_sorted_candidate_keys():
    ex = _ex()
    assert BL.candidate_keys(ex) == ["a" * 12 + "/c1", "b" * 12 + "/c1", "b" * 12 + "/c2"]
    staged = {("a" * 12, "c1", B.CARRIER_XLANCE): {"input": True, "output": False, "record": False},
              ("b" * 12, "c1", B.CARRIER_XLANCE): {"input": True, "output": True, "record": True},
              ("b" * 12, "c2", B.CARRIER_XLANCE): {"input": True, "output": True, "record": False},
              ("b" * 12, "c2", B.CARRIER_MOISES): {"input": True, "output": False, "record": False}}
    js = BL.jobs(ex, staged)
    assert [(x["tag"][0], x["cand"], x["recipe"], x["j"], x["state"]) for x in js] == [
        ("a", "c1", B.CARRIER_XLANCE, 0, "todo"), ("b", "c1", B.CARRIER_XLANCE, 1, "done"),
        ("b", "c2", B.CARRIER_XLANCE, 2, "partial"), ("b", "c2", B.CARRIER_MOISES, 2, "todo")]
    assert js[3]["seeds"] == js[2]["seeds"] == LR.seeds(0, 2)                 # both recipes: the candidate's seeds
    assert [x["recipe"] for x in BL.jobs(ex, staged, B.CARRIER_MOISES)] == [B.CARRIER_MOISES]
    assert BL.jobs(ex, {}) == []
    with pytest.raises(SystemExit):
        BL.jobs(ex, staged, "made-up-recipe")


def test_the_input_refusal():
    src = {"files": {"guitar_in": "1" * 64}}
    assert BL.input_refusal(src, "1" * 64, B.CARRIER_SAMPLES, True) is None
    assert "source.json" in BL.input_refusal(src, "2" * 64, B.CARRIER_SAMPLES, True)
    assert "samples" in BL.input_refusal(src, "1" * 64, 216000, True)
    assert "non-finite" in BL.input_refusal(src, "1" * 64, B.CARRIER_SAMPLES, False)


def test_loudar_never_runs_beside_a_render():
    py = "/made/up/.venv/bin/python"
    ps = [(1, f"{py} -m learn.board render brd-model --shard 0/3"), (2, f"{py} -u -m learn.board_model run --first 2"),
          (3, f"{py} scripts/model_preset.py --song x"), (4, f"{py} -m learn.board score brd-model"),
          (5, "zsh -c python -m learn.board render brd-now"), (6, f"{py} -m learn.board render brd-now")]
    assert [p for p, _ in BL.renders_running(ps, own={6})] == [1, 2, 3]
    for pat in X.RENDERS:                                                  # the route-3 render modules are in too
        assert pat in BL.RENDER_MARKERS
