"""brd-rebuild-2's board run (`learn/board_retrain_run.py`, unit U3 of the rebuild-retrain plan) on a made-up data root
of two roots (a board root of 3 built songs, a screen root of 3 songs), with a stub renderer, an injected recipe (no
torch), injected carrier and broken-output checks, and every truth, board-carrier, draw and score reader patched to
raise: assign (the only player read), the preview and its stop, rebuild-di and carriers against the sealed preview, the
plan and its seal, the first two and the lag stop, the rest, a fallback and both entries; render and score. The record
equality: this run's search records equal board_rebuild_run's (board root) and board_rebuild2_run's (screen root) on
COMPARE_FIELDS on the same stub. On real data (not skipped where numpy is): October's nets through this run's rebuild
path reproduce brd-rebuild's 35 stored DIs bit-exact, and those DIs pass the broken-output checks. Test keys are plainly
made up; numpy behind importorskip."""

import hashlib
import json
import os
import pathlib
import subprocess
import sys

import pytest

from learn import board as B
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_rebuild2_run as P2
from learn import board_rebuild_run as R
from learn import board_retrain as BT
from learn import board_retrain_run as M
from learn import board_search_run as BSR

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = B.DATA
TORCH_PY = DATA / "tools" / "demucs-venv" / "bin" / "python"
TRUTH_READERS = ("truth_dir", "song_parts", "judge_truth", "truth_control", "control_path", "real_parts", "draw_json",
                 "score_json", "clips_dir", "render_song", "render_real_song")
LISTS = {"ac20": {"leftMicType": ["1", "2"], "rightMicType": ["3", "4"]}}
COMPARE_FIELDS = R.COMPARE_FIELDS


def test_the_module_imports_no_numpy_or_torch_at_import():
    code = "import sys; import learn.board_retrain_run; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


class _Scaled:
    """brd-search's stub renderer: output = input x a level set by what sounds."""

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


def _raise(*a, **k):
    raise AssertionError("a truth, board carrier, draw or score reader was called on the run's path")


class World:
    """Two roots: the board (2 open built songs and a spare; brd-model's sealed entry and run folders) and the screen
    (3 songs: the sealed draw, the X-LANCE windows, brd-model's and brd-rebuild's sealed screen entries); D0's leak
    table (players); a sealed nets.json of two made-up nets; the ledger as origin/board would hold it."""

    PLAYERS = ("GOAT player1", "BKS", "GOAT player2", "GOAT player1", "GOAT player1", "GOAT player4")

    def __init__(self, tmp, monkeypatch):
        np = pytest.importorskip("numpy")
        self.np, self.mp, self.data = np, monkeypatch, tmp
        self.root, self.sroot = B.board_root(tmp), R2.screen_root(tmp)
        self.commit = "a" * 40
        tt = np.arange(480000) / 48000
        led = {}
        # --- the board root
        self.btags = sorted(B.tag(f"made-up-retrain-board-{i}") for i in range(3))
        self.status = {self.btags[0]: "open", self.btags[1]: "open", self.btags[2]: "spare"}
        bcls = {self.btags[0]: "clean", self.btags[1]: "crunch", self.btags[2]: "clean"}
        self.board = {"songs": [{"tag": t, "kind": "built", "status": self.status[t], "class": bcls[t],
                                 "span": [0.0, 10.0], "seen_by": {"lender_session": f"made-up-session-{i}"}}
                                for i, t in enumerate(self.btags)]}
        mr = self.root / "model"
        mr.mkdir(parents=True)
        (mr / "plan.json").write_text(json.dumps({"commit": self.commit, "songs": {t: {"cls": bcls[t]}
                                                                                    for t in self.btags}}))
        self.stems, docs = {}, {}
        for i, t in enumerate(self.btags):
            f = mr / t / "work"
            f.mkdir(parents=True)
            stem = (0.3 * np.sin(2 * np.pi * (110 + 40 * i) * tt)).astype(np.float32)
            np.savez(f / "window.npz", mix=stem * 1.5, stem=stem, sep_mix=stem)
            self.stems[t] = np.asarray(stem, np.float64)
            (mr / t / "model.xml").write_text(f"<made-up {t}/>")
            (mr / t / "run.json").write_text(json.dumps({"exit": 0, "commit": self.commit}))
            docs[t] = {**B.preset_doc(2, {**_stub_cen(), "parameters/outputGain": "0.0"}), "entry": B.MODEL, "tag": t,
                       "xml": f"{t}.xml", "xml_sha256": B.file_sha(mr / t / "model.xml"), "amp": "ac20"}
        e, sha = B.write_entry(B.MODEL, docs, "made-up", self.commit, "all", True, self.board, self.root)
        led[B.entry_key(B.MODEL)] = {"presets_sha256": e["presets_sha256"], "sha256": sha}
        # --- the screen root
        self.stags = sorted(B.tag(f"made-up-retrain-screen-{i}") for i in range(3))
        scls = {t: ("crunch" if i % 2 else "clean") for i, t in enumerate(self.stags)}
        draw = {"songs": [{"tag": t, "cls": scls[t], "unit": f"made-up-unit-{i}", "cluster": f"made-up/di-{i}",
                           "who": "Made-Up Player", "label": {"key": f"made-up-label-{i}"},
                           "lender": {"session": f"made-up-session-s{i}", "band": "Made-Up Band", "example": "x"}}
                          for i, t in enumerate(self.stags)]}
        self.sroot.mkdir(parents=True)
        (self.sroot / "draw.json").write_text(json.dumps(draw))
        led[R2.KEY_SCREEN_DRAW] = {"draw_sha256": B.file_sha(self.sroot / "draw.json")}
        sboard = P2.screen_board({s["tag"]: s for s in draw["songs"]})
        mdocs, rdocs = {}, {}
        for i, t in enumerate(self.stags):
            md = self.sroot / "screen" / t / "model"
            md.mkdir(parents=True)
            stem = (0.3 * np.sin(2 * np.pi * (130 + 30 * i) * tt)).astype(np.float32)
            np.savez(md / "window.npz", mix=stem * 1.5, stem=stem, sep_mix=stem)
            self.stems[t] = np.asarray(stem, np.float64)
            pre = {"amp": "ac20", "cls": scls[t], "select": 2,
                   "settings": {**_stub_cen(), "parameters/outputGain": "0.0"}, "time": "made-up"}
            (md / "preset.json").write_text(json.dumps(pre))
            mdocs[t] = P2.model_doc(pre)
            rdocs[t] = B.preset_doc(2, {"made-up/knob": str(0.1 * i)})
        er, ersha = B.write_entry(RB.REBUILD, rdocs, "made-up", self.commit, "built", True, sboard, self.sroot,
                                  rebuilds_di=RB.RECIPE)
        em, emsha = B.write_entry(B.MODEL, mdocs, "made-up", R2.SCREEN_MODEL_COMMIT, "built", True, sboard, self.sroot)
        led[R2.KEY2_ENTRY] = {"rebuild": {"presets_sha256": er["presets_sha256"], "sha256": ersha},
                              "model": {"presets_sha256": em["presets_sha256"], "sha256": emsha}}
        self.tags = self.btags + self.stags
        # --- D0's leak table (the players), the nets
        d0 = self.data / RB.D0_DIR
        d0.mkdir(parents=True)
        (d0 / "leak.json").write_text(json.dumps(
            [{"which": "board" if t in self.btags else "screen", "tag": t, "player": p}
             for t, p in zip(self.tags, self.PLAYERS)]))
        monkeypatch.setattr(RB, "D0_HASHES", {**RB.D0_HASHES, "leak.json": B.file_sha(d0 / "leak.json")})
        nets = {}
        for n in (BT.NET_NO1, BT.NET_NO24):
            p = self.data / "learn" / "stem-pairs" / "nets" / f"{n}.pt"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(f"made-up net {n}".encode())
            nets[n] = {"path": str(p.relative_to(self.data)), "sha256": B.file_sha(p), "kept_step": 500}
        M.nets_json(self.data).write_text(json.dumps({"nets": nets}))
        led[BT.KEY_NETS] = {"sha256": B.file_sha(M.nets_json(self.data))}
        monkeypatch.setattr(M, "ASSIGN_COUNTS", {BT.NET_NO1: 3, BT.NET_NO24: 3})
        led[BT.KEY] = BT.retrain_declaration()
        self.ledger = led
        self.fail, self.broken = set(), set()
        self.offset = {BT.NET_NO1: 1e-3, BT.NET_NO24: 2e-3}

    def recipe(self, net, stem):
        return 0.5 * self.np.asarray(stem, self.np.float64) + self.offset[net["name"]]

    def tag_of(self, body):
        np = self.np
        return next((t for t in self.tags if any(np.array_equal(body, 0.5 * self.stems[t] + o)
                                                 for o in self.offset.values())), None)

    def carrier_checks(self, x, gin):
        np = self.np
        x = np.asarray(x, np.float64)
        bad = self.tag_of(x[RB.LEAD:]) in self.fail
        rec = {"why": "half A under 0.8 active" if bad else None, "finite": True, "samples": len(x),
               "activity": {"A": 0.5 if bad else 1.0, "B": 1.0}, "placement_ms": -1.0}
        return (None if bad else x.astype(np.float32)), rec

    def broken_checks(self, x, stem):
        t = self.tag_of(self.np.asarray(x, self.np.float64))
        return {"finite": True, "samples": len(x), "why": ["timing"] if t in self.broken else []}

    def rootp(self, t):
        """A song's own root (its files sit under that root's retrain/)."""
        return self.root if t in self.btags else self.sroot

    def ctx(self, logs=None, **k):
        kw = dict(data=self.data, ledger=self.ledger, new_renderer=_Scaled, lists=LISTS, commit=self.commit,
                  load_board=lambda: self.board, log=(logs.append if logs is not None else (lambda m: None)),
                  guard=False, recipe=self.recipe, carrier_checks=self.carrier_checks, broken_checks=self.broken_checks)
        kw.update(k)
        return M.Ctx(**kw)

    def through_preview(self, ctx):
        M.do_assign(ctx)
        _, sha = M.do_preview(ctx)
        self.ledger[BT.KEY_PREVIEW] = {"sha256": sha}

    def through_plan(self, ctx):
        self.through_preview(ctx)
        M.do_rebuild_di(ctx)
        M.do_carriers(ctx, offsets=False)
        plan, sha = M.do_plan(ctx)
        self.ledger[BT.KEY_PLAN] = {"sha256": sha}
        plan["sha256"] = sha
        return plan

    def through_answers(self, ctx):
        plan = self.through_plan(ctx)
        M.do_search(ctx, first=2)
        M.do_search(ctx)
        rep = M.do_answers(ctx)
        self.ledger[BT.KEY_ENTRY] = rep["entries"]
        return plan, rep


def readers_raise(monkeypatch, lag=7):
    np = pytest.importorskip("numpy")
    import analysis.aligned as AL

    from learn import board_carriers as BC
    from learn import board_ceil as BCE
    from learn import note_replay as NR

    for name in TRUTH_READERS:
        monkeypatch.setattr(B, name, _raise)
    for name in ("inputs", "start_reference"):
        monkeypatch.setattr(BCE, name, _raise)
    monkeypatch.setattr(BC, "board_songs", _raise)
    monkeypatch.setattr(BC, "screen_songs", _raise)
    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: lag)


def small_budgets(monkeypatch):
    from learn import full_controls_c1b as C
    from learn import scratch_search as SS

    monkeypatch.setattr(SS, "BUDGET", 12)
    monkeypatch.setattr(C, "BUDGET_ROOMS", 4)
    monkeypatch.setattr(C, "BUDGET_MICS_EQ", 6)


@pytest.fixture
def world(tmp_path, monkeypatch):
    w = World(tmp_path, monkeypatch)
    readers_raise(monkeypatch)
    small_budgets(monkeypatch)
    return w


# --- the whole path ----------------------------------------------------------------------------------------------------------

def test_the_whole_path_with_every_truth_reader_raising(world, monkeypatch):
    np = world.np
    logs = []
    ctx = world.ctx(logs)
    with pytest.raises(SystemExit, match="no assignment"):
        M.do_preview(ctx)
    a, _ = M.do_assign(ctx)
    assert any("only step" in m and "player" in m for m in logs)                 # assign says it reads the player
    assert a["counts"] == {BT.NET_NO1: 3, BT.NET_NO24: 3} and "player" not in json.dumps(a["songs"])
    assert a["order"] == world.btags[:2] + world.btags[2:] + world.stags
    monkeypatch.setattr(R, "d0_checked", _raise)                                 # no later step reads the player
    with pytest.raises(SystemExit, match="written once"):
        M.do_assign(ctx)
    pv, psha = M.do_preview(ctx)
    assert pv["fallbacks"] == [] and set(pv["songs"]) == set(world.tags)
    with pytest.raises(SystemExit, match=BT.KEY_PREVIEW):
        M.do_rebuild_di(ctx)                                                     # the preview's seal first
    world.ledger[BT.KEY_PREVIEW] = {"sha256": psha}
    rb, _ = M.do_rebuild_di(ctx)
    assert all(rb["songs"][t]["di_sha256"] == pv["songs"][t]["di_sha256"] for t in world.tags)
    car, _ = M.do_carriers(ctx, offsets=False)
    assert car["fallbacks"] == []
    for t in world.tags:
        x = np.load(M.carrier_path(t, world.rootp(t)))
        assert len(x) == 492000 and not np.any(x[:RB.LEAD]) and x.dtype == np.float32
    with pytest.raises(SystemExit, match="no run plan"):
        M.do_search(ctx)
    plan, sha = M.do_plan(ctx)
    assert plan["order"] == a["order"] and plan["first"] == world.btags[:2]
    assert plan["lag"] == 0 and plan["budgets"] == {"step1": 200, "rooms": 16, "mics_eq": 48}
    eb, _, _ = B.load_entry(B.MODEL, world.root)
    es, _, _ = B.load_entry(B.MODEL, world.sroot)
    for t in world.btags:                                                         # the start: brd-model's sealed preset
        assert plan["songs"][t]["start_sha256"] == eb["presets"][t] and plan["songs"][t]["root"] == "board"
    for t in world.stags:
        assert plan["songs"][t]["start_sha256"] == es["presets"][t] and plan["songs"][t]["root"] == "screen"
    with pytest.raises(SystemExit, match=BT.KEY_PLAN):
        M.do_search(ctx)
    world.ledger[BT.KEY_PLAN] = {"sha256": sha}
    with pytest.raises(SystemExit, match="first"):
        M.do_search(ctx)                                                         # the rest waits for --first 2
    n, refused = M.do_search(ctx, first=2)
    assert refused == [] and n > 0 and all(M.search_path(t, world.rootp(t)).exists() for t in plan["first"])
    for t in plan["first"]:
        rec = json.loads(M.search_path(t, world.rootp(t)).read_text())
        assert rec["lag"] == 0 and rec["lag_estimate"] == 7 and rec["start_renders"] == 2
        assert rec["step1_search"] == "pinned" and rec["tolerance"] == 0.005
        assert not any(isinstance(v, list) and len(v) > 1000 for v in rec.values())
    M.do_search(ctx, shard=(0, 3))
    M.do_search(ctx, shard=(1, 3))
    M.do_search(ctx, shard=(2, 3))
    rep = M.do_answers(ctx)
    assert rep["fallbacks"] == [] and rep["searched"] == 6 and set(rep["entries"]) == {"board", "screen"}
    for w, root, tags in (("board", world.root, world.btags), ("screen", world.sroot, world.stags)):
        e, esha, docs = B.load_entry(BT.REBUILD2, root)
        assert sorted(e["presets"]) == tags and e["rebuilds_di"] == BT.RECIPE and e["scope"] == "built"
        assert esha == rep["entries"][w]["sha256"] and e["fallbacks"] == {}
        assert set(e["nets"]) == set(tags) and e["lag_samples"] == {t: 7 for t in tags}
        for t in tags:
            rec = json.loads(M.search_path(t, world.rootp(t)).read_text())
            assert docs[t]["settings"] == rec["answer"]["settings"]
    with pytest.raises(SystemExit, match="written once"):
        M.do_answers(ctx)


def test_render_and_score_after_both_roots_are_sealed(world, monkeypatch):
    np = world.np
    ctx = world.ctx()
    plan = world.through_plan(ctx)
    M.do_search(ctx, first=2)
    M.do_search(ctx)
    rep = M.do_answers(ctx)
    with pytest.raises(SystemExit, match=BT.KEY_ENTRY):
        M.do_render(ctx)
    world.ledger[BT.KEY_ENTRY] = {**rep["entries"], "screen": {"presets_sha256": "e" * 64, "sha256": "e" * 64}}
    with pytest.raises(SystemExit, match="screen root is not the one"):
        M.do_render(ctx)
    world.ledger[BT.KEY_ENTRY] = rep["entries"]
    seen = []

    def render_song(name, t, doc, root=None):
        cp, ap, rp = B.clip_paths(name, t, root)
        cp.parent.mkdir(parents=True, exist_ok=True)
        np.save(cp, np.zeros(96000, np.float32))
        np.save(ap, np.zeros(96000, np.float32))
        rec = {"entry": name, "tag": t, "j0": {"A": 0.9, "B": 0.9}, "renders": 2}
        rp.write_text(json.dumps(rec))
        seen.append((name, t, pathlib.Path(root).name))
        return rec
    monkeypatch.setattr(B, "render_song", render_song)
    monkeypatch.setattr(B, "clips_dir", lambda name, root=None: B.entry_dir(name, root) / "clips")
    monkeypatch.setattr(B, "score_json", lambda name, root=None: B.entry_dir(name, root) / "score.json")
    monkeypatch.setattr(B, "score_doc", lambda e, recs, board: {"songs": {t: {"j0": r["j0"]["A"]} for t, r in recs.items()}})
    assert M.do_render(ctx) == 2 * len(world.tags)
    assert {r for _, _, r in seen} == {world.root.name, world.sroot.name} and len(seen) == 6
    out = M.do_score(ctx)
    assert set(out) == {"board", "screen"}
    assert set(json.loads(B.score_json(BT.REBUILD2, world.sroot).read_text())["songs"]) == set(world.stags)
    assert plan["order"] == world.tags


def test_a_preview_failure_falls_back_and_eleven_stop(world, monkeypatch):
    ctx = world.ctx()
    world.fail = {world.stags[0]}
    world.broken = {world.btags[1]}
    plan = world.through_plan(ctx)
    assert plan["fallbacks"] == sorted([world.stags[0], world.btags[1]])
    assert plan["songs"][world.btags[1]]["preview_why"] == ["broken: timing"]
    assert not M.carrier_path(world.stags[0], world.sroot).exists()
    assert plan["first"] == [world.btags[0], world.btags[2]]
    M.do_search(ctx, first=2)
    M.do_search(ctx)
    assert not M.search_path(world.stags[0], world.sroot).exists()               # a fallback is not searched
    rep = M.do_answers(ctx)
    assert rep["fallbacks"] == sorted([world.stags[0], world.btags[1]])
    es, _, sdocs = B.load_entry(BT.REBUILD2, world.sroot)
    em, _, mdocs = B.load_entry(B.MODEL, world.sroot)
    assert es["fallbacks"][world.stags[0]]["reason"] == M.FALLBACK_REASONS[0]
    assert es["fallbacks"][world.stags[0]]["preset_sha256"] == em["presets"][world.stags[0]]
    assert sdocs[world.stags[0]]["settings"] == mdocs[world.stags[0]]["settings"]


def test_the_preview_stops_at_the_declared_count(tmp_path, monkeypatch):
    w = World(tmp_path, monkeypatch)
    readers_raise(monkeypatch)
    assert M.CARRIER_STOP == BT.CARRIER_STOP == 11
    monkeypatch.setattr(BT, "CARRIER_STOP", 2)                                   # 2 of 6 here; 11 of 35 declared
    ctx = w.ctx()
    w.fail = {w.stags[0]}
    M.do_assign(ctx)
    pv, _ = M.do_preview(ctx)                                                    # 1 failing: a fallback, no stop
    assert pv["fallbacks"] == [w.stags[0]]
    w2 = World(tmp_path / "w2", monkeypatch)
    ctx = w2.ctx()
    w2.fail = {w2.stags[0], w2.btags[0]}
    M.do_assign(ctx)
    with pytest.raises(SystemExit, match=BT.STOP_CODE):
        M.do_preview(ctx)
    w = w2
    stop = json.loads(M.stop_path(w.data).read_text())
    assert stop["code"] == BT.STOP_CODE and stop["step"] == "preview" and stop["reason"] == M.STOP_PREVIEW
    assert set(stop["numbers"]["failed"]) == w.fail
    assert not M.preview_path(w.data).exists()
    for step in (lambda: M.do_preview(ctx), lambda: M.do_rebuild_di(ctx), lambda: M.do_plan(ctx)):
        with pytest.raises(SystemExit, match=BT.KEY_STOP):
            step()


def test_rebuild_di_stops_on_any_difference_from_the_preview(world):
    ctx = world.ctx()
    world.through_preview(ctx)
    world.offset[BT.NET_NO24] = 3e-3                                             # the rebuild differs from the preview
    with pytest.raises(SystemExit, match=BT.STOP_CODE):
        M.do_rebuild_di(ctx)
    stop = json.loads(M.stop_path(world.data).read_text())
    assert stop["reason"] == M.STOP_DIFFERS and len(stop["numbers"]["rebuild-di differs"]) == 3
    assert not any(M.di_path(t, world.rootp(t)).exists() for t in world.tags) and not M.rebuild_json(world.data).exists()


def test_carriers_stop_on_any_difference_from_the_preview(world):
    ctx = world.ctx()
    world.through_preview(ctx)
    M.do_rebuild_di(ctx)
    world.fail = {world.btags[0]}                                                # the preview passed it
    with pytest.raises(SystemExit, match=BT.STOP_CODE):
        M.do_carriers(ctx, offsets=False)
    stop = json.loads(M.stop_path(world.data).read_text())
    assert stop["reason"] == M.STOP_DIFFERS and stop["step"] == "carriers"
    assert not M.carriers_json(world.data).exists() and not any(M.carrier_path(t, world.rootp(t)).exists()
                                                               for t in world.tags)


def test_carrier_problems_compare_pass_placement_and_activity():
    want = {"why": None, "placement_ms": -1.4, "activity": {"A": 1.0, "B": 0.95}}
    assert M.carrier_problems("t", {"why": None, "placement_ms": -1.2, "activity": {"A": 0.995, "B": 0.95}}, want) == []
    assert len(M.carrier_problems("t", {"why": "x", "placement_ms": -2.0, "activity": {"A": 0.9, "B": 0.95}},
                                  want)) == 3
    assert M.carrier_problems("t", {"why": "silent", "placement_ms": None, "activity": None},
                              {"why": "silent", "placement_ms": None, "activity": None}) == []


def test_the_nets_are_the_sealed_ones(world, monkeypatch):
    ctx = world.ctx()
    world.ledger[BT.KEY_NETS] = {"sha256": "f" * 64}
    with pytest.raises(SystemExit, match="nets.json"):
        M.do_assign(ctx)                                                         # nets.json is not the sealed one
    world.ledger[BT.KEY_NETS] = {"sha256": B.file_sha(M.nets_json(world.data))}
    monkeypatch.setattr(BT, "NET_FOR_PLAYER", {"GOAT player1": "stemfit-made-up"})
    with pytest.raises(SystemExit, match="not in the sealed nets.json"):
        M.do_assign(ctx)                                                         # a net not in nets.json refuses
    monkeypatch.undo()
    w2 = World(world.data.parent / "w2", monkeypatch)
    readers_raise(monkeypatch)
    ctx2 = w2.ctx()
    M.do_assign(ctx2)
    p = w2.data / "learn" / "stem-pairs" / "nets" / f"{BT.NET_NO24}.pt"
    p.write_bytes(b"made-up net, changed after the seal")
    with pytest.raises(SystemExit, match="not the sealed one"):
        M.do_preview(ctx2)                                                       # every load checks the file's sha256
    assert not M.preview_path(w2.data).exists()


def test_a_kept_step_0_or_other_counts_refuse(world, monkeypatch):
    ctx = world.ctx()
    doc = json.loads(M.nets_json(world.data).read_text())
    doc["nets"][BT.NET_NO1]["kept_step"] = 0
    M.nets_json(world.data).write_text(json.dumps(doc))
    world.ledger[BT.KEY_NETS] = {"sha256": B.file_sha(M.nets_json(world.data))}
    with pytest.raises(SystemExit, match="kept step 0"):
        M.do_assign(ctx)
    doc["nets"][BT.NET_NO1]["kept_step"] = 250
    M.nets_json(world.data).write_text(json.dumps(doc))
    world.ledger[BT.KEY_NETS] = {"sha256": B.file_sha(M.nets_json(world.data))}
    monkeypatch.setattr(M, "ASSIGN_COUNTS", {BT.NET_NO1: 19, BT.NET_NO24: 16})
    with pytest.raises(SystemExit, match="not the declared"):
        M.do_assign(ctx)


@pytest.mark.parametrize("kept", [None, -250, "500", True, 2.5])
def test_a_kept_step_that_is_not_a_positive_integer_refuses(world, kept):
    ctx = world.ctx()
    doc = json.loads(M.nets_json(world.data).read_text())
    doc["nets"][BT.NET_NO24]["kept_step"] = kept
    if kept is None:
        del doc["nets"][BT.NET_NO24]["kept_step"]
    M.nets_json(world.data).write_text(json.dumps(doc))
    world.ledger[BT.KEY_NETS] = {"sha256": B.file_sha(M.nets_json(world.data))}
    with pytest.raises(SystemExit, match="positive integer"):
        M.do_assign(ctx)
    assert M.kept_step_ok(500) and not M.kept_step_ok(0)


def _smoke_nets(w, kept=(500, 0)):
    """The smoke root's nets.json (unsealed) naming the world's two made-up net files."""
    real = json.loads(M.nets_json(w.data).read_text())["nets"]
    nets = {n: {**real[n], "kept_step": k} for n, k in zip((BT.NET_NO1, BT.NET_NO24), kept)}
    p = BT.pairs_root(w.data, smoke=True) / "nets.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"nets": nets, "smoke": True}))
    return p


def _tree(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*")) if root.exists() else []


def test_the_smoke_preview_needs_no_seal_and_touches_no_real_root(world, monkeypatch):
    """Review C's binding fix 1 (R3): the smoke nets on the first 2 songs through both nets; no `_nets` seal, no
    assign.json, no player read; only <smoke root>/smoke-preview.json is written; a kept step 0 is flagged."""
    np = world.np
    del world.ledger[BT.KEY_NETS]                                                # no seal at all
    monkeypatch.setattr(R, "d0_checked", _raise)                                 # no player read
    before = {r: _tree(r) for r in (world.root, world.sroot)}
    pairs_before = _tree(BT.pairs_root(world.data))
    _smoke_nets(world)
    seen = []
    real_recipe = world.recipe
    world.recipe = lambda net, stem: (seen.append(net["name"]), real_recipe(net, stem))[1]
    ctx = world.ctx()
    doc, sha = M.do_preview_smoke(ctx)
    assert doc["smoke"] and doc["limit"] == 2 and len(doc["songs"]) == 4
    assert sorted(doc["songs"]) == sorted(f"{t}|{n}" for t in world.btags[:2] for n in (BT.NET_NO1, BT.NET_NO24))
    assert sorted(seen) == sorted([BT.NET_NO1, BT.NET_NO24] * 2) and doc["failing"] == []
    assert list(doc["flags"]) == [BT.NET_NO24]
    assert sha == B.file_sha(M.smoke_preview_path(world.data))
    assert M.smoke_preview_path(world.data).parent == BT.pairs_root(world.data, smoke=True)
    assert {r: _tree(r) for r in (world.root, world.sroot)} == before          # the real roots untouched
    assert _tree(BT.pairs_root(world.data)) == pairs_before                    # no assign, preview or stop.json
    assert not M.preview_path(world.data).exists() and not M.assign_path(world.data).exists()
    assert not M.stop_path(world.data).exists()
    one, _ = M.do_preview_smoke(ctx, limit=1)                                    # a rerun rewrites the smoke file only
    assert len(one["songs"]) == 2
    p = BT.pairs_root(world.data, smoke=True) / "nets.json"
    doc2 = json.loads(p.read_text())
    (world.data / doc2["nets"][BT.NET_NO1]["path"]).write_bytes(b"changed")
    with pytest.raises(SystemExit, match="not the sealed one"):
        M.do_preview_smoke(ctx)                                                  # the file's sha256 still checked
    assert np is not None


def test_the_smoke_preview_from_the_command_line(world, monkeypatch, capsys):
    _smoke_nets(world, kept=(250, 500))
    monkeypatch.setattr(M, "_ctx", lambda args: world.ctx())
    M.main(["preview", "--smoke", "--limit", "1", "--data-dir", str(world.data)])
    out = capsys.readouterr().out
    assert "SMOKE PREVIEW DONE: 2 rebuilds" in out and "never sealed" in out
    assert not M.preview_path(world.data).exists()


def test_the_player_rule():
    assert M.net_for_player("GOAT player1") == BT.NET_NO1
    for p in ("GOAT player2", "GOAT player4", "BKS", "The Laminar Flow", "Aimee Norwich"):
        assert M.net_for_player(p) == BT.NET_NO24
    with pytest.raises(SystemExit):
        M.net_for_player(None)
    assert M.ASSIGN_COUNTS == {BT.NET_NO1: 19, BT.NET_NO24: 16}


def test_a_first_two_lag_beyond_96_samples_stops_the_rest(world, monkeypatch):
    import analysis.aligned as AL

    ctx = world.ctx()
    world.through_plan(ctx)
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 120)
    with pytest.raises(SystemExit, match=BT.STOP_CODE):
        M.do_search(ctx, first=2)
    stop = json.loads(M.stop_path(world.data).read_text())
    assert stop["reason"] == M.STOP_LAG and stop["lag_note"] and set(stop["numbers"]) == set(world.btags[:2])
    for step in (lambda: M.do_search(ctx), lambda: M.do_answers(ctx)):
        with pytest.raises(SystemExit, match=BT.KEY_STOP):
            step()


def test_the_plan_refuses_a_declaration_that_is_not_the_codes(world):
    ctx = world.ctx()
    world.through_preview(ctx)
    M.do_rebuild_di(ctx)
    M.do_carriers(ctx, offsets=False)
    world.ledger[BT.KEY] = {"made-up": 1}
    with pytest.raises(SystemExit, match="not the code's declaration"):
        M.do_plan(ctx)
    del world.ledger[BT.KEY]
    with pytest.raises(SystemExit, match="the declaration first"):
        M.do_plan(ctx)
    assert not M.plan_path(world.data).exists()


def test_a_changed_start_refuses_the_search(world):
    ctx = world.ctx()
    world.through_plan(ctx)
    p = B.preset_path(B.MODEL, world.btags[0], world.root)
    p.write_text(p.read_text().replace('"select": 2', '"select": 1'))
    with pytest.raises(SystemExit, match="not the one entry.json hashed"):
        M.do_search(ctx, first=2)


def test_a_start_that_sounds_different_falls_back(world, monkeypatch):
    ctx = world.ctx()
    plan = world.through_plan(ctx)
    M.do_search(ctx, first=2)
    t = world.stags[1]
    real = BSR.choose_start
    monkeypatch.setattr(BSR, "choose_start", lambda settings, amp: (None, None, {"gate-on": ["made-up"]}))
    M.do_search(ctx, shard=(4, 6))
    monkeypatch.setattr(BSR, "choose_start", real)
    M.do_search(ctx)
    rep = M.do_answers(ctx)
    assert rep["fallbacks"] == [t]
    es, _, _ = B.load_entry(BT.REBUILD2, world.sroot)
    assert es["fallbacks"][t]["reason"] == M.FALLBACK_REASONS[1]
    assert es["fallbacks"][t]["preset_sha256"] == plan["songs"][t]["start_sha256"]


def test_a_technical_refusal_reruns_once_then_a_refusal_left_stops(world):
    """P8: a start check that misses reruns once (`--rerun`); one still refused after its rerun is BRDT-stopped."""
    ctx = world.ctx()
    world.through_plan(ctx)
    M.do_search(ctx, first=2)
    M.do_search(ctx)
    t = world.stags[2]
    p = M.search_path(t, world.sroot)
    rec = json.loads(p.read_text())
    p.write_text(json.dumps({**rec, "refused": {"start": {"value": 9.0}}}))
    with pytest.raises(SystemExit, match="rerun"):
        M.do_answers(ctx)
    M.do_search(ctx, rerun=True)
    assert M.rerun_path(t, world.sroot).exists() and M.record_of(ctx, t, world.sroot)[1] == "rerun"
    r2 = M.rerun_path(t, world.sroot)
    r2.write_text(json.dumps({**json.loads(r2.read_text()), "refused": {"start": {"value": 9.0}}}))
    with pytest.raises(SystemExit, match=BT.STOP_CODE):
        M.do_answers(ctx)
    stop = json.loads(M.stop_path(world.data).read_text())
    assert stop["reason"] == M.STOP_REFUSALS and list(stop["numbers"]) == [t]
    assert M.refusals_left({"a": ({"refused": {"start": {}}}, "first"),
                            "b": ({"refused": {"start_changes_what_sounds": {}}}, "rerun"),
                            "c": ({"refused": {"start": {}}}, "rerun"), "d": ({"answer": {}}, "rerun")}) == ["c"]


# --- the record equality with brd-rebuild's runs ---------------------------------------------------------------------------------

def _pins(monkeypatch):
    np = pytest.importorskip("numpy")
    seen = {}
    real_judge, real_stage = BSR.j0_judge, BSR.stage

    def spy_judge(x32, ref_blank, lag, search):
        seen.setdefault("judge", []).append((np.array(x32), np.array(ref_blank), lag, search))
        return real_judge(x32, ref_blank, lag, search)

    def spy_stage(p, x32, judge, new_renderer, lists, start, start_ref, tol, log=print, budget=None, step1_only=False):
        seen.setdefault("stage", []).append({"tol": tol, "budget": budget, "start": start, "amp": p["amp"]})
        return real_stage(p, x32, judge, new_renderer, lists, start, start_ref, tol, log=log, budget=budget,
                          step1_only=step1_only)
    monkeypatch.setattr(BSR, "j0_judge", spy_judge)
    monkeypatch.setattr(BSR, "stage", spy_stage)
    return seen


def test_board_root_records_equal_board_rebuild_runs_on_compare_fields(tmp_path, monkeypatch):
    """brd-rebuild's own search (`board_rebuild_run.search_song`, its plan row and carrier at its own paths) and this
    run's on one board song, the same carrier, stem and start: COMPARE_FIELDS equal. At the declared budgets."""
    np = pytest.importorskip("numpy")
    from learn import full_controls_c1b as C
    from learn import scratch_search as SS

    w = World(tmp_path, monkeypatch)
    readers_raise(monkeypatch, lag=0)
    assert (SS.BUDGET, C.BUDGET_ROOMS, C.BUDGET_MICS_EQ, SS.START_TOL) == (200, 16, 48, 0.005)
    ctx = w.ctx()
    plan = w.through_plan(ctx)
    t = w.btags[0]
    sr = plan["songs"][t]
    p = R.carrier_path(t, w.data)
    p.parent.mkdir(parents=True)
    p.write_bytes(M.carrier_path(t, w.rootp(t)).read_bytes())
    plan_r = {"sha256": "c" * 64, "songs": {t: {"carrier": sr["carrier"], "inputs": sr["inputs"],
                                                "start_sha256": sr["start_sha256"], "files": sr["files"],
                                                "stem_sha256": sr["stem_sha256"], "fold": 2, "flag": False,
                                                "amp": sr["amp"], "select": sr["select"]}}}
    ctx_r = R.Ctx(data=w.data, ledger=w.ledger, new_renderer=_Scaled, lists=LISTS, commit=w.commit,
                  load_board=lambda: w.board, log=lambda m: None, guard=False)
    seen = _pins(monkeypatch)
    want = R.search_song(ctx_r, t, plan_r, tmp_path / "rebuild-record.json")
    got = M.search_song(ctx, t, plan, M.search_path(t, w.rootp(t)))
    assert "refused" not in got and got["budget"] == 200 and got["step1"]["evaluations"] == 200
    for f in COMPARE_FIELDS:
        assert got.get(f) == want.get(f), f
    (x1, r1, l1, h1), (x2, r2, l2, h2) = seen["judge"]
    assert np.array_equal(x1, x2) and np.array_equal(r1, r2) and l1 == l2 == 0 and h1 == h2 == "A"
    assert seen["stage"][0] == seen["stage"][1]
    _, _, mdocs = B.load_entry(B.MODEL, w.root)
    form, start, _ = BSR.choose_start(mdocs[t]["settings"], "ac20")
    assert seen["stage"][1]["start"] == start                                    # the start: brd-model's sealed preset


def test_screen_root_records_equal_board_rebuild2_runs_on_compare_fields(world, tmp_path, monkeypatch):
    """brdr-2's own search (`board_rebuild2_run.search_song`) and this run's on one screen song: COMPARE_FIELDS
    equal."""
    np = world.np
    ctx = world.ctx()
    plan = world.through_plan(ctx)
    t = world.stags[1]
    sr = plan["songs"][t]
    p = P2.carrier_path(t, world.data)
    p.parent.mkdir(parents=True)
    p.write_bytes(M.carrier_path(t, world.rootp(t)).read_bytes())
    plan_p = {"sha256": "d" * 64, "songs": {t: {"carrier": sr["carrier"], "amp": sr["amp"], "select": sr["select"],
                                                "preset_file_sha256": sr["files"]["preset.json"],
                                                "files": {"window.npz": sr["files"]["window.npz"]},
                                                "stem_sha256": sr["stem_sha256"], "fold": 2, "flag": False}}}
    ctx_p = P2.Ctx(data=world.data, ledger=world.ledger, new_renderer=_Scaled, lists=LISTS, commit=world.commit,
                   load_board=lambda: world.board, log=lambda m: None, guard=False)
    seen = _pins(monkeypatch)
    want = P2.search_song(ctx_p, t, plan_p, tmp_path / "rebuild2-record.json")
    got = M.search_song(ctx, t, plan, M.search_path(t, world.rootp(t)))
    assert "refused" not in got
    for f in COMPARE_FIELDS:
        assert got.get(f) == want.get(f), f
    (x1, r1, _, _), (x2, r2, _, _) = seen["judge"]
    assert np.array_equal(x1, x2) and np.array_equal(r1, r2) and seen["stage"][0] == seen["stage"][1]


# --- the broken-output checks -----------------------------------------------------------------------------------------------------

def test_the_broken_output_checks_flag_each_kind():
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn.direc_check import to_lufs

    rng = np.random.default_rng(3)
    stem = np.convolve(rng.standard_normal(M.SAMPLES), np.ones(8) / 8, mode="same") * 0.1
    assert M.broken_checks(np.zeros(M.SAMPLES), stem)["why"] == ["silent"]
    assert "length" in M.broken_checks(to_lufs(stem[:-10]), stem)["why"]
    assert "finite" in M.broken_checks(np.full(M.SAMPLES, np.nan), stem)["why"]
    copy = M.broken_checks(to_lufs(stem.copy()), stem)
    assert "copy" in copy["why"] and "timing" in copy["why"] and copy["timing_samples"] == 0
    quiet = M.broken_checks(stem * 1e-3, stem)
    assert "level" in quiet["why"]


@pytest.mark.parametrize("early,ok", [(30, False), (86, True), (100, True), (120, True), (140, False)])
def test_the_timing_band_is_40_to_120_samples_early(early, ok):
    """Review A's note: the band widened from 40-80 to 40-120 (a truth measured 86); the preview and the smoke preview
    share `broken_checks`."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn.direc_check import to_lufs

    assert M.TIMING_SAMPLES == (-120, -40)
    rng = np.random.default_rng(11)
    stem = np.convolve(rng.standard_normal(M.SAMPLES + 400), np.ones(8) / 8, mode="same")[:M.SAMPLES] * 0.1
    src = np.concatenate([stem, np.zeros(400)])
    x = to_lufs(src[early:early + M.SAMPLES])                                    # the rebuild `early` samples ahead
    rec = M.broken_checks(x, stem)
    assert rec["timing_samples"] == -early and ("timing" not in rec["why"]) == ok


def _need_data(*paths):
    """Real-data checks run on this Mac wherever numpy is (the plan's R3: a skip counts as a failure). CI's runners
    (`CI` set, as GitHub Actions does) have numpy on the analysis jobs but never the local data, so there, and only
    there, missing data is a skip."""
    missing = [str(p) for p in paths if not pathlib.Path(p).exists()]
    if missing and os.environ.get("CI"):
        pytest.skip(f"CI holds no local data: {len(missing)} real-data file(s) absent")
    assert not missing, f"the real-data check needs {missing}"


def test_octobers_stored_rebuilds_pass_the_broken_output_checks():
    """Read only: brd-rebuild's 35 stored DIs (October's nets) pass BROKEN_RULE against their stems (its calibration)."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    srcs = M.reproduce_sources(DATA) if (RB.rebuild_root(DATA) / "folds.json").exists() else []
    _need_data(RB.rebuild_root(DATA) / "folds.json", R2.work_root(DATA) / "folds.json")
    assert len(srcs) == 35
    bad = {}
    for w, t, f, dip, wp in srcs:
        rec = M.broken_checks(np.load(dip), np.asarray(np.load(wp)["stem"], np.float64))
        if rec["why"]:
            bad[t] = rec
    assert bad == {}


def test_octobers_nets_through_this_runs_path_rebuild_brd_rebuilds_stored_dis_bit_exact(tmp_path):
    """U3's reproduction check, on real data, not skipped where numpy is: `reproduce` in the demucs venv (CPU, 2
    threads) rebuilds all 35 of brd-rebuild's stored DIs (15 board, 20 screen) bit-exact with October's nets."""
    pytest.importorskip("numpy")
    _need_data(TORCH_PY, RB.rebuild_root(DATA) / "folds.json", R2.work_root(DATA) / "folds.json")
    out = tmp_path / "reproduce.json"
    env = {**os.environ, "OMP_NUM_THREADS": "2"}
    r = subprocess.run([str(TORCH_PY), "-m", "learn.board_retrain_run", "reproduce", "--data-dir", str(DATA),
                        "--json", str(out)], capture_output=True, text=True, cwd=REPO, env=env, timeout=900)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    rec = json.loads(out.read_text())
    assert rec["count"] == 35 and rec["equal"] == 35
    assert sum(v["root"] == "board" for v in rec["songs"].values()) == 15
    assert {v["fold"] for v in rec["songs"].values()} == {0, 2}
    assert rec["versions"]["omp_num_threads"] == "2" and rec["versions"]["device"] == "cpu"


def test_the_recipe_refuses_without_two_omp_threads(monkeypatch):
    monkeypatch.setenv("OMP_NUM_THREADS", "4")
    with pytest.raises(SystemExit, match="OMP_NUM_THREADS=2"):
        M.torch_recipe(None)


def test_the_october_records_are_brd_rebuilds_pinned_nets():
    assert {f: n["sha256"] for f, n in M.OCTOBER.items()} == RB.NETS
    assert M.OCTOBER[2]["re_eq"] == M.RE_EQ_F2 and M.OCTOBER[0]["re_eq"] is None
    assert all(n["re_eq"] is None for n in M.nets_of({"nets": {"a": {"path": "x.pt", "sha256": "a" * 64}}}).values())
