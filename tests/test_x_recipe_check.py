"""Part C's recipe on Morgan Amps Suite X (learn/direct_stems.check_recipe): X's re-sealed recipe (recipe-x.json) is
used only when the ledger's `board` entry seals its sha256 (phase_board_x_recipe). Ported from the branch `board`
(tests/test_board_x_parity.py there, the recipe tests)."""

import json

import pytest

from learn import direct_stems as DS


def test_x_recipe_must_be_the_one_the_ledger_seals():
    assert DS.recipe_x_refusal("a" * 64, {}) is not None
    assert DS.recipe_x_refusal("a" * 64, None) is not None
    assert DS.recipe_x_refusal("a" * 64, {DS.RECIPE_X_PHASE: {"recipe_sha256": "b" * 64}}) is not None
    assert DS.recipe_x_refusal("a" * 64, {DS.RECIPE_X_PHASE: {"recipe_sha256": "a" * 64}}) is None


def test_each_edition_reads_its_own_recipe_file(monkeypatch, tmp_path):
    from learn import pretrain_set as PS

    monkeypatch.setattr(PS, "OUT", tmp_path)
    assert DS.recipe_path("original") == tmp_path / "recipe.json"
    assert DS.recipe_path("x") == tmp_path / DS.RECIPE_X_NAME == tmp_path / "recipe-x.json"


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
    pytest.importorskip("numpy")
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
    monkeypatch.setattr(DS, "board_ledger_entry", lambda: {DS.RECIPE_X_PHASE: {"recipe_sha256": "f" * 64}})
    with pytest.raises(SystemExit, match="is not phase_board_x_recipe"):
        DS.check_recipe(_RR("x", "1.0.0"))
    monkeypatch.setattr(DS, "board_ledger_entry", lambda: {DS.RECIPE_X_PHASE: {"recipe_sha256": xsha}})
    DS.check_recipe(_RR("x", "1.0.0"))
    with pytest.raises(SystemExit, match="1.1.1 vs 1.0.0"):
        DS.check_recipe(_RR("x", "1.1.1"))
    avg.write_bytes(b"another average")
    with pytest.raises(SystemExit, match="average DI"):
        DS.check_recipe(_RR("x", "1.0.0"))


def test_a_renderer_that_does_not_isolate_its_renders_is_refused(monkeypatch, tmp_path):
    """The flow audit's RO-5: nothing noticed when this check was taken out."""
    pytest.importorskip("numpy")
    from learn import confirm_run as CR
    from learn import pretrain_set as PS

    avg = tmp_path / "avg.npy"
    avg.write_bytes(b"avg")
    monkeypatch.setattr(PS, "OUT", tmp_path)
    monkeypatch.setattr(CR, "AVERAGE", avg)
    (tmp_path / "recipe.json").write_text(json.dumps({"plugin_version": "1.1.1",
                                                      "average_sha256": PS.file_sha256(avg)}))
    rr = _RR("original", "1.1.1")
    DS.check_recipe(rr)
    for v in (False, None):
        rr.r.isolate = v
        with pytest.raises(SystemExit, match="not isolating"):
            DS.check_recipe(rr)


def test_the_checkouts_ledger_seals_the_x_recipe():
    e = DS.board_ledger_entry()
    assert e is not None and len(e[DS.RECIPE_X_PHASE]["recipe_sha256"]) == 64
    assert e[DS.RECIPE_X_PHASE]["recipe_sha256"].startswith("2cdb7781")
    assert e[DS.RECIPE_X_PHASE]["plugin_version"] == "1.0.0"
    assert e[DS.RECIPE_X_PHASE]["x_parity_sha256"] == e["phase_board_x_parity"]["sha256"]


def test_the_local_x_recipe_is_the_sealed_one():
    """On a machine with the data (skipped elsewhere): the recipe-x.json check_recipe reads is the one the ledger seals."""
    from learn import pretrain_set as PS

    path = DS.recipe_path("x")
    if not path.exists():
        pytest.skip(f"no {DS.RECIPE_X_NAME} on this machine")
    assert DS.recipe_x_refusal(PS.file_sha256(path), DS.board_ledger_entry()) is None
    assert json.loads(path.read_text())["plugin_version"] == "1.0.0"
