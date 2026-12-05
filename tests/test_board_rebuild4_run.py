"""brdr-4's run (`learn/board_rebuild4_run.py`) on a made-up data root: brdr-4's own root (a draw of 6 clean songs on two
made-up sessions, their X-LANCE windows and brd-model's presets), D0's k3.json, made-up nets and average, and a board
root with day one's and model-1's reads and the four earlier pages' keys and answers (the five-page pooled row). The
gate of amendment 8; models, the preview and its gate through page 3's steps with brdr-4's page; then brd-rebuild's
shared steps (every truth, score and clip reader raising on the search): fold 2 for every song, the move tally, the
letters balanced within session, the read with the sessions' rows and amendment 10's line. Also the stored slots, the
sessions the page uses, and each song's parts by its mode. Made-up keys; numpy behind importorskip."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_backing as BK
from learn import board_page as P
from learn import board_rebuild as RB
from learn import board_rebuild2_run as P2
from learn import board_rebuild3 as R3
from learn import board_rebuild3_run as P3
from learn import board_rebuild4 as R4
from learn import board_rebuild4_run as P4
from tests.test_board_rebuild2_run import BLOCKED, LISTS, _render_stub, _Scaled, _stub_cen

REPO = pathlib.Path(__file__).resolve().parents[1]
K3 = {"fold_of_band": {"Made-Up Band X": 0}, "parts": {}}


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild4_run; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_the_stored_slots_and_the_sessions_the_page_uses():
    lends = {f"u{i}": {"session": "made-up-main", "section": f"sec-{i % 9}", "example": i, "vocals": i % 2 == 1,
                       "metal": False} for i in range(30)}
    lends["u-other"] = {"session": "made-up-other", "section": "x", "example": 0, "vocals": False, "metal": False}
    builds = {u for u in lends if u != "u4"}
    slots = P4.stored_slots("made-up-main", lends, {"sec-0"}, builds, need=6)
    assert len(slots) == 6 and len({s["section"] for s in slots}) == 6 and "sec-0" not in {s["section"] for s in slots}
    assert all(lends[s["donor_unit"]]["vocals"] is False and s["donor_unit"] in builds for s in slots)
    doc = {"stored": {"id": "stored", "refusal": None}, "new": [
        {"id": "n1", "mode": "new-session", "refusal": None}, {"id": "n2", "mode": "new-session", "refusal": "x"},
        {"id": "n3", "mode": "new-session", "refusal": None}, {"id": "n4", "mode": "new-session", "refusal": None},
        {"id": "n5", "mode": "new-session", "refusal": None}]}
    assert [s["id"] for s in P4.final_sessions(doc, ["n1", "n3", "n4", "n5"])] == ["stored", "n1", "n3", "n4"]
    assert [s["id"] for s in P4.final_sessions(doc, ["n3"])] == ["stored", "n3"]


def test_each_songs_parts_follow_its_mode(monkeypatch):
    seen = {}
    monkeypatch.setattr(BK, "stored_parts", lambda s, ru, ld, r: seen.setdefault("stored", (s, ld)) and ("p", "b"))
    monkeypatch.setattr(BK, "donor_of", lambda ru, ld, r: {"unit": "made-up-di-unit"})
    monkeypatch.setattr(BK, "new_session_parts", lambda s, d, sd, names, start: seen.setdefault(
        "new", (d, sd, names, start)) and ("p", "b", "m"))
    lends = {"made-up-donor": {"lend": 7, "section": "sec-1"}, "made-up-di-unit": {"lend": 3, "section": "sec-9"}}
    units = {"made-up-donor": {}, "made-up-di-unit": {}}
    s = {"tag": "t1", "mode": "stored", "donor": "made-up-donor", "unit": "made-up-di-unit",
         "lender": {"section": "sec-1", "session": "made-up-main"}}
    P4.song_parts_of(s, {}, units, lends, None)
    view, ld = seen["stored"]
    assert view["unit"] == "made-up-donor" and view["lender"] == {"example": 7, "section": "sec-1",
                                                                  "session": "made-up-main"}
    with pytest.raises(SystemExit, match="not the drawn section"):
        P4.song_parts_of({**s, "lender": {"section": "sec-2", "session": "x"}}, {}, units, lends, None)
    n = {"tag": "t2", "mode": "new-session", "unit": "made-up-di-unit", "lender": {"start_s": 40.0}}
    P4.song_parts_of(n, {"dir": "/made-up/session", "backing": ["01_Kick.wav"]}, units, lends, None)
    assert seen["new"] == ({"unit": "made-up-di-unit"}, "/made-up/session", ["01_Kick.wav"], 40.0)


class _World:
    def __init__(self, tmp, monkeypatch):
        np = pytest.importorskip("numpy")
        self.np, self.mp, self.data = np, monkeypatch, tmp
        self.root, self.r4 = B.board_root(tmp), R4.root4(tmp)
        self.commit = "a" * 40
        self.block = False
        rng = np.random.default_rng(47)
        for rid, code in ((B.DAY1, "BRD-heard"), (B.READ_MODEL, "BRDM-above")):
            B.read_dir(rid, self.root).mkdir(parents=True)
            B.read_json(rid, self.root).write_text(json.dumps({"code": code}))
        a, b = RB.REBUILD_PAIR
        for rid in ("brdr-1", "brdr-2", "brdt-1", "brdr-3"):                  # each: 2 clean above, 1 crunch below
            items = [{"card": i + 1, "id": f"i{i + 1}", "tag": B.tag(f"made-up-{rid}-{i}"), "kind": "built",
                      "cls": "crunch" if i == 2 else "clean", "letters": {"A": [a], "B": [b]}, "repeat_of": None}
                     for i in range(3)]
            B.read_dir(rid, self.root).mkdir(parents=True, exist_ok=True)
            B.key_path(rid, self.root).write_text(json.dumps({"build": rid, "first": a, "second": b, "items": items}))
            B.answers_path(rid, self.root).write_text(json.dumps({"build": rid, "answers": {
                f"i{i + 1}": {"rank": {"A": 2 if i == 2 else 1, "B": 1 if i == 2 else 2}} for i in range(3)}}))
        self.board = {"songs": []}
        self.tags = sorted(B.tag(f"made-up-clean4-{i}") for i in range(6))
        self.fail = self.tags[4]
        self.ses = {t: ("s0" if i < 3 else "s1") for i, t in enumerate(self.tags)}
        draw = {"songs": [{"tag": t, "cls": "clean", "set": "goat", "unit": f"made-up-unit-{i}",
                           "cluster": f"goat/made_up_{i}", "who": "Made-Up Player", "group": "Made-Up Player",
                           "amp": B.AMPS[i % 3], "session_id": self.ses[t], "former_session": f"former-{i % 2}",
                           "mode": "stored" if self.ses[t] == "s0" else "new-session",
                           "label": {"key": f"made-up-label-{i}", "cluster": f"made-up/l{i}", "unit": f"l{i}",
                                     "amp": B.AMPS[i % 3]},
                           "lender": {"session": "made-up-session-" + self.ses[t], "band": None, "section": f"s{i}"}}
                          for i, t in enumerate(self.tags)], "true_preset_overlap": 2}
        self.r4.mkdir(parents=True)
        P3.draw_path(tmp, P4.PAGE4).write_text(json.dumps(draw))
        tt = np.arange(480000) / 48000
        self.stems = {}
        for i, t in enumerate(self.tags):
            md = P3.model_dir(t, tmp, P4.PAGE4)
            md.mkdir(parents=True)
            stem = (0.3 * np.sin(2 * np.pi * (140 + 20 * i) * tt)).astype(np.float32)
            np.savez(md / "window.npz", mix=stem * 1.5, stem=stem, sep_mix=stem)
            self.stems[t] = np.asarray(stem, np.float64)
            (md / "preset.json").write_text(json.dumps({"amp": "ac20", "cls": "clean", "select": 2, "settings": {
                **_stub_cen(), "parameters/outputGain": "0.0"}}))
            (md / "answers.json").write_text("{}")
            (md / "renders.json").write_text("{}")
            sd = B.song_dir(t, self.r4)
            sd.mkdir(parents=True)
            np.save(sd / "ref.npy", 0.1 * rng.standard_normal(96000))
            (sd / "place.json").write_text(json.dumps({"files": {"songs/ref": B.file_sha(sd / "ref.npy")}}))
        d0 = self.data / RB.D0_DIR
        d0.mkdir(parents=True)
        (d0 / "k3.json").write_text(json.dumps(K3))
        monkeypatch.setattr(R3, "K3_SHA", B.file_sha(d0 / "k3.json"))
        nets = {}
        for fd in (0, 2):
            p = P2.R.net_path(fd, tmp)
            p.parent.mkdir(parents=True)
            p.write_bytes(f"made-up net {fd}".encode())
            nets[fd] = B.file_sha(p)
        monkeypatch.setattr(RB, "NETS", nets)
        P2.R.average_path(tmp).parent.mkdir(parents=True)
        np.save(P2.R.average_path(tmp), np.zeros(2049))
        monkeypatch.setattr(RB, "AVERAGE_SHA", B.file_sha(P2.R.average_path(tmp)))
        self.ledger = {R4.KEY4_CODE: R4.declaration4(),
                       R4.KEY4_DRAW: {"draw_sha256": B.file_sha(P3.draw_path(tmp, P4.PAGE4))},
                       B.READ_KEY_PREFIX + "brdr-3_outcome": {"code": "BRDR-above"},
                       R4.KEY4_GO: {"decision": "made-up: brdr-4 runs"}}
        for name in BLOCKED:
            real = getattr(B, name)
            monkeypatch.setattr(B, name, self._guard(name, real))

    def _guard(self, name, real):
        def f(*a, **k):
            if self.block:
                raise AssertionError(f"{name}: a truth, score or clip reader was called on the search's path")
            return real(*a, **k)
        return f

    @staticmethod
    def recipe(fold, stem):
        import numpy as np

        return 0.5 * np.asarray(stem, np.float64) + 1e-3 * fold

    def carrier_checks(self, x, gin):
        np = self.np
        x = np.asarray(x, np.float64)
        bad = any(np.allclose(x[RB.LEAD:], self.recipe(f, self.stems[self.fail])) for f in (0, 2))
        rec = {"why": "half A under 0.8 active" if bad else None, "finite": True, "samples": len(x),
               "activity": {"A": 0.5 if bad else 1.0, "B": 1.0}, "placement_ms": -1.0}
        return (None if bad else x.astype(np.float32)), rec

    def ctx(self):
        return P2.Ctx(data=self.data, ledger=self.ledger, new_renderer=_Scaled, lists=LISTS, commit=self.commit,
                      load_board=lambda: self.board, log=lambda m: None, guard=False, recipe=self.recipe,
                      carrier_checks=self.carrier_checks, pg=P4.PAGE4)


@pytest.fixture
def world(tmp_path, monkeypatch):
    from learn import full_controls_c1b as C
    from learn import note_replay as NR
    from learn import scratch_search as SS
    import analysis.aligned as AL

    w = _World(tmp_path, monkeypatch)
    np = w.np
    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 3)
    monkeypatch.setattr(SS, "BUDGET", 12)
    monkeypatch.setattr(C, "BUDGET_ROOMS", 4)
    monkeypatch.setattr(C, "BUDGET_MICS_EQ", 6)
    return w


def test_amendment_8s_gate():
    assert "amendment 8" in P4.go_refusal({})
    assert P4.go_refusal({R4.KEY4_GO: {"decision": "made-up"}}) is None
    assert set(P4.GATED) == {"separate", "model", "search", "page"}


def test_the_whole_page_through_brdr4s_adapter(world, monkeypatch):
    np = world.np
    ctx = world.ctx()
    m, msha = P3.do_models(ctx)
    world.ledger[R4.KEY4_MODELS] = {"sha256": msha}
    assert m["schema"] == R4.SCHEMAS4["models"] and P3.models_path(world.data, P4.PAGE4).parent == R4.work_root(
        world.data)
    P3.do_preview(ctx)
    gate, gsha = P3.do_preview_gate(ctx)
    world.ledger[R4.KEY4_PREVIEW] = {"sha256": gsha}
    assert gate["counts"]["fold_2"] == 6 and gate["counts"]["fold_0"] == 0 and gate["fallbacks"] == [world.fail]
    assert not P3.preview_path(world.data).exists()                       # page 3's root untouched
    world.block = True
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    P2.do_carriers(ctx, offsets=False)
    plan, sha = P2.do_plan(ctx)
    world.ledger[R4.KEY4_PLAN] = {"sha256": sha}
    P2.do_search(ctx, first=2)
    P2.do_search(ctx)
    rep = P2.do_answers(ctx)
    world.block = False
    assert set(rep["songs"][t]["fold"] for t in world.tags) == {2} and rep["fallbacks"] == [world.fail]
    assert rep["tally"]["songs"] == 5 and all("tally" in r for r in rep["songs"].values())
    world.ledger[R4.KEY4_ENTRY] = {"rebuild": rep["rebuild"], "model": rep["model"]}
    monkeypatch.setattr(B, "render_song", _render_stub(np))
    assert P2.do_render(ctx) == 2 * 2 * 6
    P2.do_score(ctx)
    for name, v in (("verify", lambda root=None: []), ("require_board_seal", lambda *a, **k: None),
                    ("require_seal", lambda *a, **k: None)):
        monkeypatch.setattr(B, name, v)
    monkeypatch.setattr(P, "write_mp4", lambda y, out, cache: (out.parent.mkdir(parents=True, exist_ok=True),
                                                               out.write_bytes(b"x"), B.file_sha(out))[2])
    hold = P2.do_hold(ctx)
    g = hold["beside"]["group_tags"]
    assert hold["read"] == "brdr-4" and hold["beside"]["move_tally"]["all"]["songs"] == 5
    assert any(k.startswith("amp ") for k in g) and any(k.startswith("former session ") for k in g)
    key = P2.do_page(ctx)
    assert key["read"] == "brdr-4" and key["strata"]
    two = [it for it in key["items"] if not it["repeat_of"] and len(it["letters"]) == 2]
    for ses in ("made-up-session-s0", "made-up-session-s1"):
        mine = [it for it in two if key["strata"][it["tag"]] == ses]
        on_a = sum(RB.REBUILD in it["letters"]["A"] for it in mine)
        assert abs(2 * on_a - len(mine)) <= 1                              # balanced within session
    ans = {"device": "headphones"}
    for it in key["items"]:
        ans[it["id"]] = {"rank": {L: 1 if len(it["letters"]) == 1 or RB.REBUILD in names else 2
                                  for L, names in it["letters"].items()}}
    af = world.data / "answers-4.json"
    af.write_text(json.dumps({"build": key["build"], "answers": ans}))
    out = P2.do_read(ctx, af, sim_draws=0)
    assert out["code"] == "BRDR-above" and out["next"] == R4.NEXT4["BRDR-above"]
    bs = out["beside"]
    assert set(bs["sessions_95"]) == {"s0", "s1"} and bs["session_line"]["claim"]
    assert bs["pooled_clean"]["cards"] == 4 * 2 + 5 and bs["true_presets_shared_with_earlier_pages"] == 2
    assert bs["move_tally"]["all"]["songs"] == 5
    text = P2.do_outcome(ctx)
    assert text.startswith("BRDR-above") and f"{R4.KEY4_READ_OUT}: " in text


def test_the_plan_refuses_without_the_gate_or_brdr3s_outcome(world):
    ctx = world.ctx()
    m, msha = P3.do_models(ctx)
    world.ledger[R4.KEY4_MODELS] = {"sha256": msha}
    P3.do_preview(ctx)
    _, gsha = P3.do_preview_gate(ctx)
    world.ledger[R4.KEY4_PREVIEW] = {"sha256": gsha}
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    P2.do_carriers(ctx, offsets=False)
    go = world.ledger.pop(R4.KEY4_GO)
    with pytest.raises(SystemExit, match="amendment 8"):
        P2.do_plan(ctx)
    world.ledger[R4.KEY4_GO] = go
    world.ledger.pop(B.READ_KEY_PREFIX + "brdr-3_outcome")
    with pytest.raises(SystemExit, match="brdr-3"):
        P2.do_plan(ctx)
