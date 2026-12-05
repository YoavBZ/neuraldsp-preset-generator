"""brd-rebuild's real-song presets (`learn/board_rebuild_real_run.py`) on the made-up data root of
tests/test_board_cardcheck_run.py: the plan takes cardcheck-1's fold-2 card (place.json pinned) and brd-model's sealed
preset; the search hands brd-rebuild's staging the card's carrier, the stem blanked outside half A, lag 0, START_TOL and
the budget, on brd-model's amp; the plugin file names; install never overwrites. numpy behind importorskip."""

import json
import pathlib
import subprocess
import sys

import pytest

from learn import board as B
from learn import board_cardcheck as K
from learn import board_cardcheck_run as KR
from learn import board_rebuild as RB
from learn import board_rebuild_real_run as RR
from learn import board_search_run as BSR
from tests.test_board_cardcheck_run import REAL, made_up  # noqa: F401  (the fixture)

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_or_torch():
    code = "import sys; import learn.board_rebuild_real_run; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_the_plugin_file_names():
    assert RR.file_name("Long Road Out of Eden", "259c124f27b8", "Rebuild") == "Long Road Out of Eden - Rebuild.xml"
    assert RR.file_name("Hotel California", "cd46415907dd", "Model") == "Hotel California (Felder outro 1) - Model.xml"
    board = {"songs": [{"tag": "made-up-1", "kind": "real", "status": "open", "title": "Made-Up"},
                       {"tag": "made-up-2", "kind": "built", "status": "open", "title": "Built"}]}
    got = RR.install_plan(board, ("/made/up/X", "/made/up/O"))
    assert [(w, d) for _, w, d, _ in got] == [("Rebuild", "/made/up/X"), ("Rebuild", "/made/up/O"),
                                              ("Model", "/made/up/X"), ("Model", "/made/up/O")]
    assert RR.work("/made/up") == pathlib.Path("/made/up/board-realread/brd-rebuild")
    assert RR.PLUGIN_DIRS == ("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X/User",)   # the user: X only
    assert {d for _, _, d, _ in RR.install_plan(board)} == set(RR.PLUGIN_DIRS)
    assert not any("Morgan Amps Suite/" in d for _, _, d, _ in RR.install_plan(board))


@pytest.fixture
def planned(made_up, monkeypatch):  # noqa: F811
    np = pytest.importorskip("numpy")
    ctx, led, data = made_up
    KR.do_rebuild_real(ctx)
    KR.do_cardsets(ctx)
    p = B.preset_path(B.MODEL, REAL, ctx.root)                  # brd-model's real preset carries its amp
    doc = json.loads(p.read_text())
    p.write_text(json.dumps({**doc, "amp": "ac20"}))
    e = json.loads(B.entry_json(B.MODEL, ctx.root).read_text())
    e["presets"][REAL] = B.file_sha(p)
    B.entry_json(B.MODEL, ctx.root).write_text(json.dumps(e))
    monkeypatch.setattr(B, "entry_seal_refusal", lambda led_, entry, sha: None)
    plan, sha = RR.do_plan(ctx)
    del np
    return ctx, led, data, plan


def test_the_plan_takes_the_fold_2_card_and_brd_models_sealed_preset(planned):
    ctx, led, data, plan = planned
    assert plan["order"] == [REAL] and plan["songs"][REAL]["fold"] == K.REAL_FOLD
    assert plan["songs"][REAL]["amp"] == "ac20" and plan["budget"] == 200
    with pytest.raises(SystemExit, match="written once"):
        RR.do_plan(ctx)


def test_the_search_hands_the_staging_the_card_and_the_blanked_stem(planned, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_ceil as BCE
    from learn import scratch_search as SS

    ctx, led, data, plan = planned
    plan = RR.plan_doc(ctx)
    seen = {}
    monkeypatch.setattr(BSR, "choose_start", lambda settings, amp: ("as-is", dict(settings), []))
    monkeypatch.setattr(BSR, "j0_judge", lambda x32, ref, lag, half: seen.update(judge=(x32, ref, lag, half)) or (
        lambda y, xs=None: (1.0, -6.0, "0" * 64)))
    monkeypatch.setattr(RR, "start_reference", lambda *a: (1.0, 2, 0))

    def stage(p, x32, judge, new_renderer, lists, start, start_ref, tol, log=print, budget=None, step1_only=False):
        seen["stage"] = {"p": p, "x32": x32, "tol": tol, "budget": budget, "start_ref": start_ref}
        return {"renders": 264, "answer": {"select": p["select"], "settings": start}}
    monkeypatch.setattr(BSR, "stage", stage)
    monkeypatch.setattr(ctx, "renderer", lambda: None)
    monkeypatch.setattr(ctx, "lists", lambda: {})
    rec = RR.search_song(ctx, REAL, plan)
    parts = KR.card_parts(REAL, K.cardset_root(K.OWN, data))
    x32, ref, lag, half = seen["judge"]
    assert np.array_equal(x32, parts["carrier"]) and lag == RB.LAG == 0 and half == "A"
    assert np.array_equal(ref, BCE.blank_truth(np.asarray(parts["stem"], np.float64)))
    assert seen["stage"]["tol"] == SS.START_TOL and seen["stage"]["budget"] == SS.BUDGET
    assert seen["stage"]["p"]["amp"] == "ac20" and rec["renders"] == 264 and rec["start_renders"] == 2
    assert RR.search_path(REAL, data).exists()


def test_install_refuses_every_write_when_a_name_is_taken(planned, tmp_path):
    ctx, led, data, plan = planned
    RR.answers_path(data).parent.mkdir(parents=True, exist_ok=True)
    RR.answers_path(data).write_text(json.dumps({"songs": {}}))
    d1, d2 = tmp_path / "X", tmp_path / "O"
    d1.mkdir()
    d2.mkdir()
    (d2 / "Made-Up Real - Model.xml").write_text("the user's own")
    with pytest.raises(SystemExit, match="nothing written"):
        RR.do_install(ctx, (str(d1), str(d2)))
    assert list(d1.iterdir()) == [] and (d2 / "Made-Up Real - Model.xml").read_text() == "the user's own"


def test_install_writes_both_presets_on_a_board_with_untitled_built_songs(planned, tmp_path, monkeypatch):
    ctx, led, data, plan = planned
    board = {"songs": [{"tag": REAL, "kind": "real", "status": "open", "title": "Made-Up Real"},
                       {"tag": "made-up-built", "kind": "built", "status": "open"}]}       # built songs have no title
    monkeypatch.setattr(ctx, "load_board", lambda: board)
    pj = RR.preset_out(REAL, data)
    pj.parent.mkdir(parents=True, exist_ok=True)
    pj.write_bytes(B.preset_bytes(B.preset_doc(0, {"amp/gain": 0.5})))
    RR.answers_path(data).write_text(json.dumps({"songs": {REAL: {"preset_sha256": B.file_sha(pj)}}}))
    made = []

    def fake_xml(template, settings, select, out, name):
        out.write_text(json.dumps({"name": name, "settings": settings}))
        made.append(name)
        return []
    monkeypatch.setattr(RR, "xml_with", fake_xml)
    got = RR.do_install(ctx, (str(tmp_path / "X"),)) if (tmp_path / "X").mkdir() is None else None
    assert sorted(made) == ["Made-Up Real - Model", "Made-Up Real - Rebuild"] and len(got) == 2
