"""learn/board_x_parity.py and part C's recipe on X (direct_stems.check_recipe): the sealed entries re-rendered on
Morgan Amps Suite X, and the recipe re-sealed for X behind the ledger (2026-12-05)."""

import json

import pytest

from learn import board_x_parity as X
from learn import direct_stems as DS


def test_retired_comparison_stops_before_access_or_render(monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        pytest.fail("the retired parity run must stop before reading data or rendering")

    monkeypatch.setattr(X, "jobs", unexpected)
    monkeypatch.setattr(X.B, "entry_dir", unexpected)
    monkeypatch.setattr(DS, "wait_render_slot", unexpected)
    monkeypatch.setattr(X, "render", unexpected)
    with pytest.raises(SystemExit, match="retired original Morgan"):
        X.main(["run", "--shard", "0/3", "--data-dir", str(tmp_path)])
    with pytest.raises(SystemExit, match="retired original Morgan"):
        X.song_row(X.DIRECT, "test", tmp_path)
    assert not list(tmp_path.iterdir())


def test_shards_spread_the_jobs_and_cover_them_once():
    items = [("e", i) for i in range(10)]
    parts = [X.shard_of(items, k, 3) for k in range(3)]
    assert sorted(sum(parts, [])) == items and [len(p) for p in parts] == [4, 3, 3]


def test_the_x_recipe_is_the_original_on_x_with_its_provenance():
    orig = {"plugin_version": "1.1.1", "isolate": True, "latency_samples": 52, "average_sha256": "a" * 64}
    rec = X.x_recipe(orig, "1.0.0", "b" * 64, "c" * 64, 1.0)
    assert rec["plugin_version"] == "1.0.0" and rec["edition"] == "x" and rec["change_warmup_s"] == 1.0
    assert rec["carried_from"] == {"recipe_sha256": "b" * 64, "plugin_version": "1.1.1"}
    assert rec["parity"]["x_parity_sha256"] == "c" * 64
    assert {k: rec[k] for k in ("isolate", "latency_samples", "average_sha256")} == {
        k: orig[k] for k in ("isolate", "latency_samples", "average_sha256")}
    assert orig["plugin_version"] == "1.1.1"                     # the original's record is not changed


def _row(entry, tag, sealed, x, direct=False, truth=False):
    r = {"entry": entry, "tag": tag, "time_effects": [], "j0_sealed": {"A": sealed, "B": sealed},
         "j0_x": {"A": x, "B": x}, "ln_vs_cen_sealed": {"A": -0.1, "B": -0.2}, "ln_vs_cen_x": {"A": -0.1, "B": -0.2}}
    if direct:
        r["j0_original"] = {"A": sealed, "B": sealed}
        r["x_vs_original"] = {"lag_samples": 0, "d_lufs": -0.01, "rel_diff_db": -50.0,
                              "third_octave_mean_abs_db": 0.02, "third_octave_max_abs_db": 0.1}
        r["j0_x_vs_original"] = {"A": 0.01, "B": 0.01}
    if truth:
        r["truth_x_vs_stored"] = {"rel_diff_db": -51.0, "d_lufs": 0.0}
        r["j0_truth_x_vs_stored"] = {"A": 0.01, "B": 0.01}
    return r


def test_summary_reads_the_shift_per_entry_and_the_direct_comparison():
    rows = [_row("brd-model", "t1", 2.0, 2.003, direct=True, truth=True),
            _row("brd-model", "t2", 3.0, 2.999, direct=True),
            _row("brd-ceil", "t1", 0.5, 0.501)]
    s = X.summary(rows)
    assert s["brd-model"]["songs"] == 2 and s["brd-model"]["original_reproduces_sealed"] == 2
    assert s["brd-model"]["j0_shift_B"]["max"] == pytest.approx(0.003)
    assert s["brd-model"]["x_vs_original"]["lag_nonzero"] == 0
    assert s["brd-ceil"]["j0_shift_A"]["mean"] == pytest.approx(0.001)
    assert "x_vs_original" not in s["brd-ceil"] and s["truths"]["songs"] == 1


def test_x_recipe_must_be_the_one_the_ledger_seals():
    assert DS.recipe_x_refusal("a" * 64, {}) is not None
    assert DS.recipe_x_refusal("a" * 64, {DS.RECIPE_X_PHASE: {"recipe_sha256": "b" * 64}}) is not None
    assert DS.recipe_x_refusal("a" * 64, {DS.RECIPE_X_PHASE: {"recipe_sha256": "a" * 64}}) is None


class _Meta:
    def __init__(self, pv):
        self.plugin_version = pv


class _R:
    def __init__(self, pv):
        self.isolate, self.pv = True, pv

    def metadata(self):
        return _Meta(self.pv)


class _RR:
    def __init__(self, edition, pv):
        self.edition, self.r = edition, _R(pv)


def test_check_recipe_reads_the_editions_own_recipe_and_the_ledger(monkeypatch, tmp_path):
    from learn import confirm_run as CR
    from learn import pretrain_set as PS

    avg = tmp_path / "avg.npy"
    avg.write_bytes(b"avg")
    monkeypatch.setattr(PS, "OUT", tmp_path)
    monkeypatch.setattr(CR, "AVERAGE", avg)
    sha = PS.file_sha256(avg)
    (tmp_path / "recipe.json").write_text(json.dumps({"plugin_version": "1.1.1", "average_sha256": sha}))
    DS.check_recipe(_RR("original", "1.1.1"))
    with pytest.raises(SystemExit, match="1.0.0 vs 1.1.1"):
        DS.check_recipe(_RR("original", "1.0.0"))
    with pytest.raises(SystemExit, match="missing"):
        DS.check_recipe(_RR("x", "1.0.0"))
    (tmp_path / "recipe-x.json").write_text(json.dumps({"plugin_version": "1.0.0", "average_sha256": sha}))
    xsha = PS.file_sha256(tmp_path / "recipe-x.json")
    monkeypatch.setattr(DS, "board_ledger_entry", lambda: {})
    with pytest.raises(SystemExit, match="not sealed"):
        DS.check_recipe(_RR("x", "1.0.0"))
    monkeypatch.setattr(DS, "board_ledger_entry", lambda: {DS.RECIPE_X_PHASE: {"recipe_sha256": xsha}})
    DS.check_recipe(_RR("x", "1.0.0"))
    with pytest.raises(SystemExit, match="1.1.1 vs 1.0.0"):
        DS.check_recipe(_RR("x", "1.1.1"))


def test_the_checkouts_ledger_seals_the_x_recipe():
    e = DS.board_ledger_entry()
    assert e is not None and len(e[DS.RECIPE_X_PHASE]["recipe_sha256"]) == 64
    assert e[DS.RECIPE_X_PHASE]["x_parity_sha256"] == e["phase_board_x_parity"]["sha256"]
