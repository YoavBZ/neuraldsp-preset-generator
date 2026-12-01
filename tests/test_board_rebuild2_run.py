"""brdr-2's run, page and read (`learn/board_rebuild2_run.py`) on a made-up data root: a board root with 3 spares (their
sealed brd-rebuild and brd-model entries, clips and scores, and a small brdr-1 key and answers for the pooled row) and a
screen root of 6 songs (draw, songs, X-LANCE windows, the transfer starts and their sealed records), D0's records and
saved rebuilds, made-up nets and average. The search half (folds to answers) runs with every truth, score and clip reader
raising; the plugin's render is stubbed. Then render, score, hold, the page over the two roots, the read (brdr-2 alone on
BRDR_TABLE; the pooled row at 95% beside) and the outcome. Test keys are plainly made up; numpy behind importorskip."""

import hashlib
import json
import pathlib

import pytest

from learn import board as B
from learn import board_page as P
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_rebuild2_run as P2
from learn import board_search_run as BSR

REPO = pathlib.Path(__file__).resolve().parents[1]
BLOCKED = ("truth_dir", "song_parts", "judge_truth", "truth_control", "control_path", "real_parts", "draw_json",
           "score_json", "clips_dir", "render_song", "render_real_song")


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild2_run; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


class _Scaled:
    def __init__(self):
        import numpy as np
        self.np = np

    def level(self, x):
        aud = sorted(("/".join(k), v) for k, v in x.items()
                     if k[0] in ("ac20Amp", "ac20EQ", "drive1", "drive2", "compressor") or k[1].endswith("MicType")
                     or k == ("parameters", "inputGain"))
        return 0.1 + 0.2 * int(hashlib.sha1(json.dumps(aud).encode()).hexdigest()[:6], 16) / 0xffffff

    def render(self, di, sel, x):
        return self.np.asarray(di, self.np.float64) * self.level(x)

    def close(self):
        pass


def _stub_cen(amp="ac20"):
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import local_objective as LO

    cen = LO.sdict(F.c1a_start({}, amp))
    x0 = LO.sdict(C.plugin(C.c1b_start(cen, amp), amp))
    return {**cen, **{k: x0[k] for k in C.audible_change(C.c1b_start(cen, amp), cen, amp)}}


LISTS = {"ac20": {"leftMicType": ["1", "2"], "rightMicType": ["3", "4"]}}


class _World:
    def __init__(self, tmp, monkeypatch):
        np = pytest.importorskip("numpy")
        self.np, self.mp, self.data = np, monkeypatch, tmp
        self.root, self.sroot = B.board_root(tmp), R2.screen_root(tmp)
        self.commit = "a" * 40
        self.block = False
        rng = np.random.default_rng(41)
        # the board's 3 spares, their sealed entries, clips and scores
        self.spares = sorted(B.tag(f"made-up-spare-{i}") for i in range(3))
        self.board = {"songs": [{"tag": t, "kind": "built", "status": "spare", "class": c, "span": [0.0, 10.0],
                                 "seen_by": {"lender_session": f"made-up-session-{i}"}}
                                for i, (t, c) in enumerate(zip(self.spares, ("clean", "crunch", "crunch")))]}
        led = {}
        for name in RB.REBUILD_PAIR:
            docs = {t: {**B.preset_doc(2, {"made-up/knob": str(0.1 * i + (0.5 if name == RB.REBUILD else 0))}),
                        "amp": "ac20"} for i, t in enumerate(self.spares)}
            e, sha = B.write_entry(name, docs, "made-up", self.commit, "built", True, self.board, self.root,
                                   rebuilds_di=RB.RECIPE if name == RB.REBUILD else None)
            led[B.entry_key(name)] = {"presets_sha256": e["presets_sha256"], "sha256": sha}
            B.clips_dir(name, self.root).mkdir(parents=True)
            B.score_json(name, self.root).write_text(json.dumps({"songs": {t: {
                "j0": 1.0, "j0_by_half": {"A": 1.0, "B": 1.0 if name == B.MODEL else 0.9}} for t in self.spares}}))
            for t in self.spares:
                np.save(B.clips_dir(name, self.root) / f"{t}.npy", 0.1 * rng.standard_normal(96000))
        for t in self.spares:
            B.song_dir(t, self.root).mkdir(parents=True)
            np.save(B.song_dir(t, self.root) / "ref.npy", 0.1 * rng.standard_normal(96000))
        for rid, code in ((B.DAY1, "BRD-heard"), (B.READ_MODEL, "BRDM-above")):
            B.read_dir(rid, self.root).mkdir(parents=True)
            B.read_json(rid, self.root).write_text(json.dumps({"code": code}))
        # brdr-1's key and answers (3 made-up songs, all heard above), for the pooled row
        a, b = RB.REBUILD_PAIR
        items = [{"card": i + 1, "id": f"i{i + 1}", "tag": B.tag(f"made-up-p1-{i}"), "kind": "built", "cls": "clean",
                  "letters": {"A": [a], "B": [b]}, "repeat_of": None} for i in range(3)]
        B.read_dir(RB.READ_REBUILD, self.root).mkdir(parents=True, exist_ok=True)
        B.key_path(RB.READ_REBUILD, self.root).write_text(json.dumps({"build": "b1", "first": a, "second": b,
                                                                      "items": items, "flagged": []}))
        B.answers_path(RB.READ_REBUILD, self.root).write_text(json.dumps({"build": "b1", "answers": {
            f"i{i + 1}": {"rank": {"A": 1, "B": 2}} for i in range(3)}}))
        # the screen root: 6 songs, one on fold 0, one failing its carrier (the pinned fallback)
        self.tags = sorted(B.tag(f"made-up-screen-{i}") for i in range(6))
        self.fold0, self.fail = self.tags[1], self.tags[4]
        cls = {t: ("clean" if i % 2 else "crunch") for i, t in enumerate(self.tags)}
        draw = {"songs": [{"tag": t, "cls": cls[t], "unit": f"made-up-unit-{i}", "cluster": f"made-up/di-{i}",
                           "who": "Made-Up Player", "label": {"key": f"made-up-label-{i}", "cluster": f"made-up/l{i % 3}"},
                           "lender": {"session": f"made-up-session-{i % 3}", "band": "Made-Up Band", "example": "x"}}
                          for i, t in enumerate(self.tags)]}
        self.sroot.mkdir(parents=True)
        (self.sroot / "draw.json").write_text(json.dumps(draw))
        led[R2.KEY_SCREEN_DRAW] = {"draw_sha256": B.file_sha(self.sroot / "draw.json")}
        tt = np.arange(480000) / 48000
        self.stems, recs, leak, d0songs = {}, {}, [], []
        d0 = self.data / RB.D0_DIR
        for i, t in enumerate(self.tags):
            md = self.sroot / "screen" / t / "model"
            md.mkdir(parents=True)
            stem = (0.3 * np.sin(2 * np.pi * (120 + 30 * i) * tt)).astype(np.float32)
            np.savez(md / "window.npz", mix=stem * 1.5, stem=stem, sep_mix=stem)
            self.stems[t] = np.asarray(stem, np.float64)
            pre = {"amp": "ac20", "cls": cls[t], "select": 2, "settings": {**_stub_cen(), "parameters/outputGain": "0.0"},
                   "distances": {}, "output_gain": {}, "time": "made-up"}
            (md / "preset.json").write_text(json.dumps(pre))
            td = self.sroot / "transfer" / t
            td.mkdir(parents=True)
            (td / "record.json").write_text(json.dumps({"tag": t, "start_preset": pre}))
            recs[t] = B.file_sha(td / "record.json")
            sd = B.song_dir(t, self.sroot)
            sd.mkdir(parents=True)
            np.save(sd / "ref.npy", 0.1 * rng.standard_normal(96000))
            (sd / "place.json").write_text(json.dumps({"files": {"songs/ref": B.file_sha(sd / "ref.npy")}}))
            folds = {}
            for fd in (0, 2):
                p = d0 / "screen" / t / RB.D0_FILES[fd]
                p.parent.mkdir(parents=True, exist_ok=True)
                np.save(p, self.recipe(fd, self.stems[t]))
                folds[str(fd)] = {"sha256": B.file_sha(p)}
            leak.append({"which": "screen", "tag": t, "folds_clean_di_and_session": [0] if t == self.fold0 else
                         [0, 1, 2, 3], "folds_clean_di": [0, 1, 2, 3]})
            d0songs.append({"which": "screen", "tag": t, "stem_npz_sha256": B.file_sha(md / "window.npz"),
                            "folds": folds})
        (self.sroot / "transfer" / "records.json").write_text(json.dumps({"songs": recs}))
        led[R2.KEY_TRANSFER] = {"sha256": B.file_sha(self.sroot / "transfer" / "records.json")}
        (d0 / "leak.json").write_text(json.dumps(leak))
        (d0 / "record.json").write_text(json.dumps({"songs": d0songs}))
        (d0 / "record-real.json").write_text(json.dumps({"songs": []}))
        monkeypatch.setattr(RB, "D0_HASHES", {n: B.file_sha(d0 / n) for n in RB.D0_HASHES})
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
        monkeypatch.setattr(R2, "PREVIEW2", {t: ((-1, 0.5, 1.0, False) if t == self.fail else (-1, 1.0, 1.0, True))
                                             for t in self.tags})
        monkeypatch.setattr(R2, "FALLBACKS2", (self.fail,))
        monkeypatch.setattr(R2, "FOLD_COUNTS2", {"fold_0": 1, "fold_2": 5, "flagged": 0, "songs": 6})
        led[RB.KEY_READ_OUT] = {"code": "BRDR-unknown", "decision": "a second page (brdr-2) instead of parking"}
        led[R2.KEY2] = R2.declaration2()
        self.ledger = led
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
        bad = np.allclose(x[RB.LEAD:], self.recipe(2, self.stems[self.fail]))
        rec = {"why": "half A under 0.8 active" if bad else None, "finite": True, "samples": len(x),
               "activity": {"A": 0.5 if bad else 1.0, "B": 1.0}, "placement_ms": -1.0}
        return (None if bad else x.astype(np.float32)), rec

    def ctx(self):
        return P2.Ctx(data=self.data, ledger=self.ledger, new_renderer=_Scaled, lists=LISTS, commit=self.commit,
                      load_board=lambda: self.board, log=lambda m: None, guard=False, recipe=self.recipe,
                      carrier_checks=self.carrier_checks)


def _render_stub(np):
    """board.render_song stubbed: the clip, the alone clip and the record; brd-rebuild's J0 0.8 of brd-model's."""
    def render_song(name, t, doc, root=None):
        cp, ap, rp = B.clip_paths(name, t, root)
        cp.parent.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(int(hashlib.sha1(f"{name}{t}".encode()).hexdigest()[:6], 16))
        np.save(cp, (0.1 * rng.standard_normal(96000)).astype(np.float32))
        np.save(ap, (0.1 * rng.standard_normal(96000)).astype(np.float32))
        f = 0.8 if name == RB.REBUILD else 1.0
        rec = {"entry": name, "tag": t, "j0": {"A": f, "B": f}, "cen_j0": {"A": 1.0, "B": 1.0},
               "ln_vs_cen": {"A": 0.0, "B": 0.0}, "knobs": {}, "preset_sha256": "c" * 64, "levels_lufs": {},
               "renders": 2}
        rp.write_text(json.dumps(rec))
        return rec
    return render_song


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


def _through_answers(w, ctx):
    w.block = True
    folds, _ = P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    car, _ = P2.do_carriers(ctx, offsets=False)
    plan, sha = P2.do_plan(ctx)
    w.ledger[R2.KEY2_PLAN] = {"sha256": sha}
    P2.do_search(ctx, first=2)
    P2.do_search(ctx)
    rep = P2.do_answers(ctx)
    w.block = False
    return folds, car, plan, rep


def test_the_search_half_with_every_truth_reader_raising(world):
    ctx = world.ctx()
    seen = {}
    real = BSR.j0_judge

    def spy(x32, ref, lag, half):
        seen.setdefault("calls", []).append((lag, half, len(x32)))
        return real(x32, ref, lag, half)
    world.mp.setattr(BSR, "j0_judge", spy)
    folds, car, plan, rep = _through_answers(world, ctx)
    assert folds["counts"] == {"fold_0": 1, "fold_2": 5, "flagged": 0, "songs": 6}
    assert folds["songs"][world.fold0]["fold"] == 0
    assert car["fallbacks"] == [world.fail] and car["stop"] is None
    assert plan["fallbacks"] == [world.fail] and plan["songs"][world.fail]["fallback"] == RB.FALLBACK_REASONS[0]
    assert sorted(plan["spares"]) == world.spares and plan["first"] == [t for t in world.tags if t != world.fail][:2]
    assert all(lag == 0 and half == "A" and n == 492000 for lag, half, n in seen["calls"])
    assert not P2.search_path(world.fail, world.data).exists()              # a fallback is not searched
    assert rep["fallbacks"] == [world.fail] and rep["searched"] == 5
    er, _, rdocs = B.load_entry(RB.REBUILD, world.sroot)
    em, _, mdocs = B.load_entry(B.MODEL, world.sroot)
    assert er["scope"] == em["scope"] == "built" and er["rebuilds_di"] == RB.RECIPE and em["commit"] == R2.SCREEN_MODEL_COMMIT
    assert er["fallbacks"][world.fail]["preset_sha256"] == em["presets"][world.fail]   # brd-model's preset, by hash
    assert rdocs[world.fail]["settings"] == mdocs[world.fail]["settings"]
    assert er["folds"][world.fold0] == 0 and set(er["lag_samples"].values()) == {3, None}
    assert rep["rebuild"]["presets_sha256"] == er["presets_sha256"] and rep["model"]["presets_sha256"] == em[
        "presets_sha256"]


def test_a_carrier_that_differs_from_the_pinned_preview_stops(world):
    ctx = world.ctx()
    world.mp.setattr(R2, "PREVIEW2", {**R2.PREVIEW2, world.tags[0]: (-1, 1.0, 1.0, False)})
    world.ledger[R2.KEY2] = R2.declaration2()
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    with pytest.raises(SystemExit, match=RB.STOP_CODE):
        P2.do_carriers(ctx, offsets=False)
    stop = json.loads(P2.stop_path(world.data).read_text())
    assert stop["reason"] == R2.STOP_REASONS2[0] and stop["page"] == "brdr-2"
    assert not P2.carriers_json(world.data).exists()
    with pytest.raises(SystemExit, match=R2.KEY2_STOP):
        P2.do_plan(ctx)


def test_the_plan_refuses_without_brdr1s_outcome_or_on_a_changed_start(world):
    ctx = world.ctx()
    P2.do_folds(ctx)
    P2.do_rebuild_di(ctx)
    P2.do_carriers(ctx, offsets=False)
    out = world.ledger.pop(RB.KEY_READ_OUT)
    with pytest.raises(SystemExit, match="BRDR-unknown"):
        P2.do_plan(ctx)
    world.ledger[RB.KEY_READ_OUT] = out
    p = P2.preset_path(world.tags[0], world.sroot)
    p.write_text(p.read_text().replace('"select": 2', '"select": 1'))
    with pytest.raises(SystemExit, match="transfer's sealed start"):
        P2.do_plan(ctx)
    assert not P2.plan_path(world.data).exists()


def test_the_screen_draw_must_be_the_sealed_one(world):
    ctx = world.ctx()
    world.ledger[R2.KEY_SCREEN_DRAW] = {"draw_sha256": "e" * 64}
    with pytest.raises(SystemExit, match="the screen's draw"):
        P2.do_folds(ctx)


def test_render_score_hold_page_read_and_outcome_over_two_roots(world, monkeypatch, capsys):
    np = world.np
    ctx = world.ctx()
    _, _, plan, rep = _through_answers(world, ctx)
    with pytest.raises(SystemExit, match=R2.KEY2_ENTRY):
        P2.do_render(ctx)
    world.ledger[R2.KEY2_ENTRY] = {"rebuild": rep["rebuild"], "model": rep["model"]}
    monkeypatch.setattr(B, "render_song", _render_stub(np))
    assert P2.do_render(ctx) == 2 * 2 * 6
    scores = P2.do_score(ctx)
    assert set(scores) == set(RB.REBUILD_PAIR)
    monkeypatch.setattr(B, "verify", lambda root=None: [])
    monkeypatch.setattr(B, "require_board_seal", lambda *a, **k: None)
    monkeypatch.setattr(B, "require_seal", lambda *a, **k: None)

    def fake_mp4(y, out, cache):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"made-up-clip")
        return B.file_sha(out)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    with pytest.raises(SystemExit, match="hold is not checked"):
        P2.do_page(ctx)
    hold = P2.do_hold(ctx)
    assert hold["songs"] == 9 and not hold["hold"] and hold["fallbacks"] == [world.fail]
    g = hold["beside"]["groups"]
    assert g["screen"]["songs"] == 6 and g["spares"]["songs"] == 3 and g["deciding"]["songs"] == 8
    assert g["fold 0"]["songs"] == 1
    key = P2.do_page(ctx)
    assert key["read"] == "brdr-2" and (key["first"], key["second"]) == RB.REBUILD_PAIR
    assert P.first_hearings(key["items"]) == 9 and len(key["items"]) == 11 and key["fallbacks"] == [world.fail]
    assert {it["tag"] for it in key["items"]} == set(world.tags) | set(world.spares)
    for it in key["items"]:
        if it["tag"] == world.fail:
            assert it["letters"] == {"A": [RB.REBUILD, B.MODEL]}
    text = P.text_part((B.page_dir(R2.READ2, world.root) / "index.html").read_text())
    assert B.leaks(text, {*world.tags, *world.spares, RB.REBUILD, B.MODEL, "rebuild", "made-up-session-0",
                          "made-up-unit-0"}) == []
    a = RB.REBUILD
    ans = {"device": "headphones"}
    for it in key["items"]:
        ans[it["id"]] = {"rank": {L: 1 if len(it["letters"]) == 1 or a in names else 2
                                  for L, names in it["letters"].items()}}
    af = world.data / "answers-2.json"
    af.write_text(json.dumps({"build": key["build"], "answers": ans}))
    out = P2.do_read(ctx, af, sim_draws=0)
    assert out["code"] == "BRDR-above" and out["rows"]["all"]["cards"] == 8 and out["rows"]["all"]["same_letter"] == 1
    p = out["beside"]["pooled_brdr1_brdr2"]
    assert p["cards"] == 11 and p["above"] == 11 and p["interval"] == "95%" and p["deciding"] is False
    assert set(out["beside"]["clustered"]) == {"lender session", "truth source"}
    assert {"screen", "spares", "clean", "crunch"} <= set(out["beside"]["groups"])
    assert out["power_18"] and out["real_line"] == RB.REAL_LINE and out["fallbacks"] == [world.fail]
    assert B.read_log(world.root)[-1]["code"] == "BRDR-above"
    with pytest.raises(SystemExit, match="read once|read.json exists"):
        P2.do_read(ctx, af, sim_draws=0)
    text = P2.do_outcome(ctx)
    assert text.startswith("BRDR-above") and "pooled brdr-1 + brdr-2" in text and "power (declared)" in text
    assert "home ground (printed with every BRDR cell)" in text and f"{R2.KEY2_READ_OUT}: " in text


def test_page2_under_85_percent_answered_is_void(world, monkeypatch):
    np = world.np
    ctx = world.ctx()
    _, _, _, rep = _through_answers(world, ctx)
    world.ledger[R2.KEY2_ENTRY] = {"rebuild": rep["rebuild"], "model": rep["model"]}
    monkeypatch.setattr(B, "render_song", _render_stub(np))
    P2.do_render(ctx)
    P2.do_score(ctx)
    for name, v in (("verify", lambda root=None: []), ("require_board_seal", lambda *a, **k: None),
                    ("require_seal", lambda *a, **k: None)):
        monkeypatch.setattr(B, name, v)
    monkeypatch.setattr(P, "write_mp4", lambda y, out, cache: (out.parent.mkdir(parents=True, exist_ok=True),
                                                               out.write_bytes(b"x"), B.file_sha(out))[2])
    P2.do_hold(ctx)
    key = P2.do_page(ctx)
    af = world.data / "answers-short.json"
    af.write_text(json.dumps({"build": key["build"], "answers": {key["items"][0]["id"]: {"rank": {"A": 1}}}}))
    with pytest.raises(SystemExit, match="BRDR-void"):
        P2.do_read(ctx, af, sim_draws=0)
    assert B.read_log(world.root)[-1]["event"] == "void" and not B.read_json(R2.READ2, world.root).exists()
