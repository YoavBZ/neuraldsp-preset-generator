"""brdr-3's run (`learn/board_rebuild3_run.py`) on a made-up data root: page 3's own root (a draw of 6 clean songs on
two made-up sessions, their X-LANCE windows and brd-model's presets from the product's path), D0's k3.json (made up),
made-up nets and average, and a board root holding day one's and model-1's reads and brdr-1's, brdr-2's and brdt-1's
keys and answers (for the pooled clean row). models, the preview and its gate, then brd-rebuild's shared steps through
page 3's adapter: folds, rebuild-di, carriers (the sealed preview reproduced), plan, search (every truth, score and clip
reader raising), answers, render (stubbed), score, hold, the page (letters balanced within class x session), the read
and the outcome. Test keys are plainly made up; numpy behind importorskip."""

import hashlib
import json
import pathlib

import pytest

from learn import board as B
from learn import board_page as P
from learn import board_rebuild as RB
from learn import board_rebuild2_run as P2
from learn import board_rebuild3 as R3
from learn import board_rebuild3_run as P3
from tests.test_board_rebuild2_run import BLOCKED, LISTS, _render_stub, _Scaled, _stub_cen

REPO = pathlib.Path(__file__).resolve().parents[1]
K3 = {"fold_of_band": {"Made-Up Band X": 0, "Made-Up Band Y": 2},
      "parts": {"p1": {"band": "Made-Up Band X", "source": "made-up", "song": "Song X"},
                "p2": {"band": "Made-Up Band Y", "source": "made-up", "song": "Song Y"}}}
SESSIONS = ("made-up/Made-Up Band X_Song X_Full", "made-up/Elsewhere_Full")


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild3_run; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_the_draws_refusal_is_a_fault_check_and_shared_sections_are_counted():
    def song(i, sec):
        return {"tag": f"made-up-tag-{i}", "cls": "clean", "cluster": f"made-up/di-{i}", "unit": f"made-up-u{i}",
                "who": "Made-Up Player", "amp": "pr12", "lender": {"section": sec},
                "label": {"unit": f"made-up-l{i}", "amp": "pr12", "cluster": f"made-up/l{i}", "who": "Other"}}
    d = {"songs": [song(0, "s1"), song(1, "s1"), song(2, "s2")]}
    assert P3.draw3_refusal(d, [], []) is None                                # a shared section is not refused
    assert "DI file" in P3.draw3_refusal(d, [{"cluster": "made-up/di-0", "unit": "x"}], [])
    bad = {"songs": [dict(song(0, "s1"), label={"unit": "u", "amp": "pr12", "cluster": "made-up/di-0", "who": "x"})]}
    assert "own DI file" in P3.draw3_refusal(bad, [], [])


class _World:
    def __init__(self, tmp, monkeypatch):
        np = pytest.importorskip("numpy")
        self.np, self.mp, self.data = np, monkeypatch, tmp
        self.root, self.r3 = B.board_root(tmp), R3.root3(tmp)
        self.commit = "a" * 40
        self.block = False
        rng = np.random.default_rng(43)
        for rid, code in ((B.DAY1, "BRD-heard"), (B.READ_MODEL, "BRDM-above")):
            B.read_dir(rid, self.root).mkdir(parents=True)
            B.read_json(rid, self.root).write_text(json.dumps({"code": code}))
        a, b = RB.REBUILD_PAIR
        for rid in ("brdr-1", "brdr-2", "brdt-1"):                # each: 2 clean cards heard above, 1 crunch below
            items = [{"card": i + 1, "id": f"i{i + 1}", "tag": B.tag(f"made-up-{rid}-{i}"), "kind": "built",
                      "cls": "crunch" if i == 2 else "clean", "letters": {"A": [a], "B": [b]}, "repeat_of": None}
                     for i in range(3)]
            B.read_dir(rid, self.root).mkdir(parents=True, exist_ok=True)
            B.key_path(rid, self.root).write_text(json.dumps({"build": rid, "first": a, "second": b, "items": items}))
            B.answers_path(rid, self.root).write_text(json.dumps({"build": rid, "answers": {
                f"i{i + 1}": {"rank": {"A": 2 if i == 2 else 1, "B": 1 if i == 2 else 2}} for i in range(3)}}))
        self.board = {"songs": []}
        # page 3's root: 6 clean songs, 3 on the session K3 fold 0 holds, 3 elsewhere; one fails its carrier
        self.tags = sorted(B.tag(f"made-up-clean3-{i}") for i in range(6))
        self.fail = self.tags[4]
        self.fail0 = None                        # a song whose fold-0 carrier alone fails (amendment 1 moves it)
        draw = {"songs": [{"tag": t, "cls": "clean", "set": "goat", "unit": f"made-up-unit-{i}",
                           "cluster": f"goat/made_up_{i}", "who": "Made-Up Player", "group": "Made-Up Player",
                           "label": {"key": f"made-up-label-{i}", "cluster": f"made-up/l{i % 3}", "unit": "u"},
                           "lender": {"session": SESSIONS[i % 2], "band": None, "section": f"s{i}"}}
                          for i, t in enumerate(self.tags)]}
        self.r3.mkdir(parents=True)
        P3.draw_path(tmp).write_text(json.dumps(draw))
        tt = np.arange(480000) / 48000
        self.stems = {}
        for i, t in enumerate(self.tags):
            md = P3.model_dir(t, tmp)
            md.mkdir(parents=True)
            stem = (0.3 * np.sin(2 * np.pi * (130 + 20 * i) * tt)).astype(np.float32)
            np.savez(md / "window.npz", mix=stem * 1.5, stem=stem, sep_mix=stem)
            self.stems[t] = np.asarray(stem, np.float64)
            (md / "preset.json").write_text(json.dumps({"amp": "ac20", "cls": "clean", "select": 2, "settings": {
                **_stub_cen(), "parameters/outputGain": "0.0"}}))
            (md / "answers.json").write_text("{}")
            (md / "renders.json").write_text("{}")
            sd = B.song_dir(t, self.r3)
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
        self.ledger = {R3.KEY3: R3.declaration3(), R3.KEY3_DRAW: {"draw_sha256": B.file_sha(P3.draw_path(tmp))},
                       B.READ_KEY_PREFIX + "brdr-2_outcome": {"code": "BRDR-unknown"},
                       B.READ_KEY_PREFIX + "brdt-1_outcome": {"code": "BRDT-unknown"}}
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
        bad = any(np.allclose(x[RB.LEAD:], self.recipe(f, self.stems[self.fail])) for f in (0, 2)) or (
            self.fail0 is not None and np.allclose(x[RB.LEAD:], self.recipe(0, self.stems[self.fail0])))
        rec = {"why": "half A under 0.8 active" if bad else None, "finite": True, "samples": len(x),
               "activity": {"A": 0.5 if bad else 1.0, "B": 1.0}, "placement_ms": -1.0}
        return (None if bad else x.astype(np.float32)), rec

    def ctx(self):
        return P2.Ctx(data=self.data, ledger=self.ledger, new_renderer=_Scaled, lists=LISTS, commit=self.commit,
                      load_board=lambda: self.board, log=lambda m: None, guard=False, recipe=self.recipe,
                      carrier_checks=self.carrier_checks, pg=P3.PAGE3)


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


def _through_gate(w, ctx):
    m, msha = P3.do_models(ctx)
    w.ledger[R3.KEY3_MODELS] = {"sha256": msha}
    rec, _ = P3.do_preview(ctx)
    gate, gsha = P3.do_preview_gate(ctx)
    w.ledger[R3.KEY3_PREVIEW] = {"sha256": gsha}
    return m, rec, gate


def _through_answers(w, ctx):
    w.block = True
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    P2.do_carriers(ctx, offsets=False)
    plan, sha = P2.do_plan(ctx)
    w.ledger[R3.KEY3_PLAN] = {"sha256": sha}
    P2.do_search(ctx, first=2)
    P2.do_search(ctx)
    rep = P2.do_answers(ctx)
    w.block = False
    return plan, rep


def test_the_preview_gate_takes_d0s_leak_rule_and_the_fold_rule(world):
    ctx = world.ctx()
    m, rec, gate = _through_gate(world, ctx)
    assert set(m["songs"]) == set(world.tags) and set(rec["songs"]) == set(world.tags)
    on_x = [t for i, t in enumerate(world.tags) if i % 2 == 0]
    assert all(gate["leak"][t]["folds_clean_di_and_session"] == [0] for t in on_x)
    assert gate["counts"] == {"fold_0": 3, "fold_2": 3, "flagged": 0, "songs": 6}
    assert gate["fallbacks"] == [world.fail] and gate["songs"][world.fail]["preview"][3] is False
    with pytest.raises(SystemExit, match="written once"):
        P3.do_preview_gate(ctx)
    assert P3.PAGE3.fallbacks(ctx) == (world.fail,) and P3.PAGE3.fold_counts(ctx) == gate["counts"]


def test_the_whole_page_with_every_truth_reader_raising_on_the_search(world, monkeypatch):
    np = world.np
    ctx = world.ctx()
    _through_gate(world, ctx)
    plan, rep = _through_answers(world, ctx)
    assert plan["fallbacks"] == [world.fail] and plan["spares"] == {} and len(plan["songs"]) == 6
    assert rep["fallbacks"] == [world.fail] and rep["searched"] == 5             # counted; no count stop
    er, _, _ = B.load_entry(RB.REBUILD, world.r3)
    em, _, _ = B.load_entry(B.MODEL, world.r3)
    assert em["commit"] == world.commit and er["folds"] and set(er["folds"].values()) == {0, 2}
    world.ledger[R3.KEY3_ENTRY] = {"rebuild": rep["rebuild"], "model": rep["model"]}
    monkeypatch.setattr(B, "render_song", _render_stub(np))
    assert P2.do_render(ctx) == 2 * 2 * 6
    P2.do_score(ctx)
    for name, v in (("verify", lambda root=None: []), ("require_board_seal", lambda *a, **k: None),
                    ("require_seal", lambda *a, **k: None)):
        monkeypatch.setattr(B, name, v)
    monkeypatch.setattr(P, "write_mp4", lambda y, out, cache: (out.parent.mkdir(parents=True, exist_ok=True),
                                                               out.write_bytes(b"x"), B.file_sha(out))[2])
    hold = P2.do_hold(ctx)
    assert hold["songs"] == 6 and not hold["hold"] and hold["read"] == "brdr-3"
    assert any(k.startswith("session ") for k in hold["beside"]["groups"])         # class x session, beside
    key = P2.do_page(ctx)
    assert key["read"] == "brdr-3" and (key["first"], key["second"]) == RB.REBUILD_PAIR and key["strata"]
    assert P.first_hearings(key["items"]) == 6 and len(key["items"]) == 8
    two = [it for it in key["items"] if not it["repeat_of"] and len(it["letters"]) == 2]
    on_a = sum(RB.REBUILD in it["letters"]["A"] for it in two)
    assert len(two) == 5 and on_a in (2, 3)                                        # balanced within class
    assert [it for it in key["items"] if it["tag"] == world.fail][0]["letters"] == {"A": list(RB.REBUILD_PAIR)}
    ans = {"device": "headphones"}
    for it in key["items"]:
        ans[it["id"]] = {"rank": {L: 1 if len(it["letters"]) == 1 or RB.REBUILD in names else 2
                                  for L, names in it["letters"].items()}}
    af = world.data / "answers-3.json"
    af.write_text(json.dumps({"build": key["build"], "answers": ans}))
    out = P2.do_read(ctx, af, sim_draws=0)
    assert out["code"] == "BRDR-above" and out["rows"]["all"]["cards"] == 5 and out["rows"]["all"]["same_letter"] == 1
    p = out["beside"]["pooled_clean"]
    assert p["label"].endswith("brdt-1 + brdr-3") and p["cards"] == 5 + 6 and p["above"] == 11 and p["deciding"] is False
    assert out["power_12"]["0.7"] == 0.45 and out["confounds"]["session"] == R3.CONFOUNDS["session"]
    assert out["beside"]["flagged_tags"] == [] and "true_presets" in out["confounds"]
    text = P2.do_outcome(ctx)
    assert text.startswith("BRDR-above") and "pooled clean" in text and f"{R3.KEY3_READ_OUT}: " in text


def test_an_amendment_1_song_is_in_the_key_read_beside_and_out_of_the_pool(world, monkeypatch):
    """Binding 1: a fold-0 song whose fold-0 carrier fails and fold 2's passes moves to fold 2, flagged; its tag is in
    the key, its cards leave the deciding row and brdr-3's part of the pooled clean row, and it is read beside."""
    np = world.np
    world.fail0 = world.tags[0]                                    # on the session fold 0 holds: fold 0 preferred
    ctx = world.ctx()
    _, _, gate = _through_gate(world, ctx)
    assert gate["songs"][world.fail0]["flag"] is True and gate["songs"][world.fail0]["fold"] == 2
    assert gate["counts"]["flagged"] == 1 and world.fail0 not in gate["fallbacks"]
    plan, rep = _through_answers(world, ctx)
    world.ledger[R3.KEY3_ENTRY] = {"rebuild": rep["rebuild"], "model": rep["model"]}
    er = json.loads(B.entry_json(RB.REBUILD, world.r3).read_text())
    assert list(er["flagged"]) == [world.fail0]
    monkeypatch.setattr(B, "render_song", _render_stub(np))
    P2.do_render(ctx)
    P2.do_score(ctx)
    for name, v in (("verify", lambda root=None: []), ("require_board_seal", lambda *a, **k: None),
                    ("require_seal", lambda *a, **k: None)):
        monkeypatch.setattr(B, name, v)
    monkeypatch.setattr(P, "write_mp4", lambda y, out, cache: (out.parent.mkdir(parents=True, exist_ok=True),
                                                               out.write_bytes(b"x"), B.file_sha(out))[2])
    hold = P2.do_hold(ctx)
    bs = hold["beside"]
    assert bs["per_song"][world.fail0]["flagged"] is True and bs["group_tags"][P2.FLAGGED_GROUP] == [world.fail0]
    assert world.fail0 not in bs["group_tags"]["deciding"]
    key = P2.do_page(ctx)
    assert key["flagged"] == [world.fail0]
    ans = {"device": "headphones"}
    for it in key["items"]:                                        # brd-rebuild heard above, the flagged song below
        up = it["tag"] != world.fail0
        ans[it["id"]] = {"rank": {L: 1 if len(it["letters"]) == 1 or (RB.REBUILD in names) == up else 2
                                  for L, names in it["letters"].items()}}
    af = world.data / "answers-3f.json"
    af.write_text(json.dumps({"build": key["build"], "answers": ans}))
    out = P2.do_read(ctx, af, sim_draws=0)
    assert out["rows"]["all"]["cards"] == 4 and out["rows"]["all"]["below"] == 0      # 6 less the fallback and flagged
    assert out["beside"]["flagged_tags"] == [world.fail0] and out["beside"]["flagged"]["below"] == 1
    assert out["beside"]["pooled_clean"]["cards"] == 4 + 6 and out["beside"]["pooled_clean"]["below"] == 0
    assert out["beside"]["groups_95"] and all(k.startswith("session ") or k in ("fold 0", "fold 2")
                                              for k in out["beside"]["groups_95"])
    assert "flagged (amendment 1)" in P2.do_outcome(ctx)


def test_a_carrier_that_differs_from_the_sealed_preview_is_a_fault_stop(world):
    ctx = world.ctx()
    _through_gate(world, ctx)
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    world.fail = world.tags[0]                                     # the carrier rule now answers differently
    with pytest.raises(SystemExit, match=RB.STOP_CODE):
        P2.do_carriers(ctx, offsets=False)
    stop = json.loads(P2.stop_path(world.data, P3.PAGE3).read_text())
    assert stop["page"] == "brdr-3" and stop["reason"] == R3.STOP_REASONS3[0]
    with pytest.raises(SystemExit, match=R3.KEY3_STOP):
        P2.do_plan(ctx)


def test_the_plan_refuses_without_the_earlier_outcomes_or_on_a_changed_preset(world):
    ctx = world.ctx()
    _through_gate(world, ctx)
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    P2.do_carriers(ctx, offsets=False)
    out = world.ledger.pop(B.READ_KEY_PREFIX + "brdt-1_outcome")
    with pytest.raises(SystemExit, match="brdt-1"):
        P2.do_plan(ctx)
    world.ledger[B.READ_KEY_PREFIX + "brdt-1_outcome"] = out
    p = P2.preset_path(world.tags[0], world.r3)
    p.write_text(p.read_text().replace('"select": 2', '"select": 1'))
    with pytest.raises(SystemExit, match="models.json seals"):
        P2.do_plan(ctx)


# --- brdd-1's preview amendment: a near-silent stem's non-finite rebuild (phase_board_dyn_page_preview_amend) -------------

class _PageNoRebuild(P3.Page3):
    """Page 3 with brdd-1's opt-in (board_dyn_page_run.PageDyn.NO_REBUILD_FALLBACK)."""
    NO_REBUILD_FALLBACK = True


def _nan_on_silence(np):
    def recipe(fold, s):
        s = np.asarray(s, np.float64)
        if np.sqrt(np.mean(s ** 2)) < 1e-3:
            return np.full(len(s), np.nan)
        return 0.5 * s + 1e-3 * fold
    return recipe


def _near_silent(world, t, scale=1e-5):
    np = world.np
    md = P3.model_dir(t, world.data)
    stem = (np.asarray(world.stems[t]) * scale).astype(np.float32)
    np.savez(md / "window.npz", mix=np.asarray(world.stems[t], np.float32) * 1.5, stem=stem, sep_mix=stem)
    world.stems[t] = np.asarray(stem, np.float64)
    world.recipe = _nan_on_silence(np)


def _ctx_with(world, pg):
    return P2.Ctx(data=world.data, ledger=world.ledger, new_renderer=_Scaled, lists=LISTS, commit=world.commit,
                  load_board=lambda: world.board, log=lambda m: None, guard=False, recipe=world.recipe,
                  carrier_checks=world.carrier_checks, pg=pg)


def test_earlier_pages_still_stop_on_a_non_finite_rebuild(world):
    from learn import board_rebuild4_run as P4

    _near_silent(world, world.tags[1])
    ctx = _ctx_with(world, P3.PAGE3)
    _, msha = P3.do_models(ctx)
    world.ledger[R3.KEY3_MODELS] = {"sha256": msha}
    with pytest.raises(SystemExit, match="not finite"):
        P3.do_preview(ctx)
    assert P2.PAGE2.NO_REBUILD_FALLBACK is False and P3.PAGE3.NO_REBUILD_FALLBACK is False
    assert P4.PAGE4.NO_REBUILD_FALLBACK is False


def test_the_opt_in_still_stops_on_a_non_finite_rebuild_of_an_audible_stem(world):
    np = world.np
    world.recipe = lambda fold, s: np.full(len(s), np.nan)
    ctx = _ctx_with(world, _PageNoRebuild())
    _, msha = P3.do_models(ctx)
    world.ledger[R3.KEY3_MODELS] = {"sha256": msha}
    with pytest.raises(SystemExit, match="not finite"):
        P3.do_preview(ctx)


def test_the_opt_in_carries_a_no_rebuild_song_as_the_entrys_fallback(world):
    t = world.tags[1]
    _near_silent(world, t)
    pg = _PageNoRebuild()
    ctx = _ctx_with(world, pg)
    _, msha = P3.do_models(ctx)
    world.ledger[R3.KEY3_MODELS] = {"sha256": msha}
    rec, _ = P3.do_preview(ctx)
    nr = {"sha256": None, "why": P3.R2.NO_REBUILD}
    assert rec["songs"][t]["folds"] == {"0": nr, "2": nr}
    assert rec["songs"][t]["no_rebuild"]["stem_rms_db"] < P3.R2.NO_REBUILD_STEM_DB
    assert not P3.preview_file(t, 0, world.data, pg).exists()
    gate, gsha = P3.do_preview_gate(ctx)
    world.ledger[R3.KEY3_PREVIEW] = {"sha256": gsha}
    assert gate["fallbacks"] == sorted([world.fail, t])
    assert tuple(gate["songs"][t]["preview"]) == (None, None, None, False)
    plan, rep = _through_answers(world, ctx)
    rb = json.loads(P2.rebuild_json(world.data, pg).read_text())
    cj = json.loads(P2.carriers_json(world.data, pg).read_text())
    assert rb["songs"][t]["di_sha256"] is None and not P2.di_path(t, world.data, pg).exists()
    assert cj["songs"][t]["carrier_sha256"] is None and cj["songs"][t]["check"]["why"] == P3.R2.NO_REBUILD
    assert plan["fallbacks"] == sorted([world.fail, t]) and plan["songs"][t]["carrier"] is None
    assert t not in plan["first"]
    assert rep["fallbacks"] == sorted([world.fail, t]) and rep["searched"] == 4


def test_preview_problems_match_a_no_rebuild_row_only_to_a_no_rebuild_preview():
    from learn import board_rebuild2 as R2

    rec = R2.no_rebuild_check()
    assert R2.preview2_problems("t", rec, {"t": (None, None, None, False)}) == []
    assert R2.preview2_problems("t", rec, {"t": (-1, 1.0, 1.0, True)})
    assert R2.no_rebuild_refusal(True, False, -76.0) is None
    assert "finite" in R2.no_rebuild_refusal(True, True, -76.0)
    assert "length" in R2.no_rebuild_refusal(False, False, -76.0)
    assert "dB" in R2.no_rebuild_refusal(True, False, -20.0)
