"""brd-rebuild's run (`learn/board_rebuild_run.py`, unit U1): on a made-up data root with a stub renderer, an injected
recipe (no torch) and an injected carrier check, every truth, board-carrier, draw and score reader patched to raise:
the folds (amendment 1), rebuild-di (the pinned nets and average; the largest difference from D0's files), the carrier
gate against the preview and its stop (amendment 2), the plan and its seal, the first two and the lag stop (amendment
4), the rest, a fallback and the entry. The equivalence (amendment 5): this run's own path, with the true DI as carrier,
the blanked truth as target, Cen as start and the truth's amp, equals brd-ceil's `search_row_part` call on the same
stub. Test keys are plainly made up; numpy behind importorskip."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_rebuild as RB
from learn import board_rebuild_run as R
from learn import board_search_run as BSR

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild_run; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the stub renderer (brd-search's run test's: output = input x a level set by what sounds) ------------------------------

class _Scaled:
    made = 0

    def __init__(self):
        import numpy as np
        self.np = np
        _Scaled.made += 1

    def level(self, x):
        import hashlib

        aud = sorted(("/".join(k), v) for k, v in x.items()
                     if k[0] in ("ac20Amp", "ac20EQ", "drive1", "drive2", "compressor") or k[1].endswith("MicType")
                     or k == ("parameters", "inputGain"))
        h = int(hashlib.sha1(json.dumps(aud).encode()).hexdigest()[:6], 16)
        return 0.1 + 0.2 * h / 0xffffff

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
TRUTH_READERS = ("truth_dir", "song_parts", "judge_truth", "truth_control", "control_path", "real_parts", "draw_json",
                 "score_json", "clips_dir", "render_song", "render_real_song")


def _raise(*a, **k):
    raise AssertionError("a truth, board carrier, draw or score reader was called on the run's path")


# --- the made-up world -----------------------------------------------------------------------------------------------------------

class _World:
    """A board of 3 built songs (2 open, 1 spare), brd-model's sealed entry (Cen on ac20) and run folders, D0's
    records and saved rebuilds, made-up nets and average (their hashes pinned in place of the real ones), the review's
    preview and the fold counts for these songs; the ledger as origin/board would hold it. The second open song is on
    the backing session fold 0 holds, and its fold-0 carrier fails (amendment 1)."""

    def __init__(self, tmp, monkeypatch):
        np = pytest.importorskip("numpy")
        self.np, self.data = np, tmp
        self.root = B.board_root(tmp)
        self.tags = sorted(B.tag(f"made-up-rebuild-song-{i}") for i in range(3))
        self.status = {self.tags[0]: "open", self.tags[1]: "open", self.tags[2]: "spare"}
        self.flagged = self.tags[1]
        cls = {self.tags[0]: "clean", self.tags[1]: "crunch", self.tags[2]: "clean"}
        self.board = {"songs": [{"tag": t, "kind": "built", "status": self.status[t], "class": cls[t],
                                 "span": [0.0, 10.0]} for t in self.tags]}
        self.commit = "a" * 40
        mr = self.root / "model"
        mr.mkdir(parents=True)
        (mr / "plan.json").write_text(json.dumps({"commit": self.commit, "songs": {t: {"cls": cls[t]}
                                                                                    for t in self.tags}}))
        tt = np.arange(480000) / 48000
        self.stems, docs = {}, {}
        for i, t in enumerate(self.tags):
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
        # D0: the leak table, the record, the saved rebuilds (the recipe's output; fold 0's flagged one silent)
        d0 = R.d0_dir(tmp)
        leak, songs = [], []
        for t in self.tags:
            clean = [0] if t == self.flagged else [0, 1, 2, 3]
            leak.append({"which": "board", "tag": t, "folds_clean_di_and_session": clean,
                         "folds_clean_di": [0, 1, 2, 3]})
            folds = {}
            for fd in (0, 2):
                x = self.recipe(fd, self.stems[t])
                if fd == 0 and t == self.flagged:
                    x = np.zeros_like(x)
                p = d0 / "board" / t / RB.D0_FILES[fd]
                p.parent.mkdir(parents=True, exist_ok=True)
                np.save(p, x)
                folds[str(fd)] = {"sha256": B.file_sha(p)}
            songs.append({"which": "board", "tag": t, "stem_npz_sha256": B.file_sha(R.window_path(t, self.root)),
                          "folds": folds})
        (d0 / "leak.json").write_text(json.dumps(leak))
        (d0 / "record.json").write_text(json.dumps({"songs": songs}))
        (d0 / "record-real.json").write_text(json.dumps({"songs": []}))
        monkeypatch.setattr(RB, "D0_HASHES", {n: B.file_sha(d0 / n) for n in RB.D0_HASHES})
        nets = {}
        for fd in (0, 2):
            p = R.net_path(fd, tmp)
            p.parent.mkdir(parents=True)
            p.write_bytes(f"made-up net {fd}".encode())
            nets[fd] = B.file_sha(p)
        monkeypatch.setattr(RB, "NETS", nets)
        R.average_path(tmp).parent.mkdir(parents=True)
        np.save(R.average_path(tmp), np.zeros(2049))
        monkeypatch.setattr(RB, "AVERAGE_SHA", B.file_sha(R.average_path(tmp)))
        monkeypatch.setattr(RB, "PREVIEW", {t: (-1, 1.0, 1.0) for t in self.tags})
        monkeypatch.setattr(RB, "PREVIEW_FOLD0_FAIL", {self.flagged: 0.64})
        monkeypatch.setattr(RB, "FOLD_COUNTS", {"fold_0": 0, "fold_2": 3, "flagged": 1, "songs": 3})
        self.ledger = {RB.KEY_REBUILD: RB.rebuild_declaration(),
                       B.entry_key(B.MODEL): {"presets_sha256": e["presets_sha256"], "sha256": sha}}
        self.fail = set()                                  # tags whose carrier check fails (beyond the flagged fold 0)

    @staticmethod
    def recipe(fold, stem):
        import numpy as np

        return 0.5 * np.asarray(stem, np.float64) + 1e-3 * fold

    def carrier_checks(self, x, gin):
        np = self.np
        x = np.asarray(x, np.float64)
        body = x[RB.LEAD:]
        if not np.any(body):
            return None, {"why": "half A under 0.8 active", "finite": True, "samples": len(x),
                          "activity": {"A": 0.64, "B": 0.9}, "placement_ms": -2.0}
        bad = any(np.array_equal(body, 0.5 * self.stems[t] + 2e-3) for t in self.fail)
        rec = {"why": "half A under 0.8 active" if bad else None, "finite": True, "samples": len(x),
               "activity": {"A": 0.5 if bad else 1.0, "B": 1.0}, "placement_ms": -1.0}
        return (None if bad else x.astype(np.float32)), rec

    def ctx(self, logs=None):
        return R.Ctx(data=self.data, ledger=self.ledger, new_renderer=_Scaled, lists=LISTS, commit=self.commit,
                     load_board=lambda: self.board, log=(logs.append if logs is not None else (lambda m: None)),
                     guard=False, recipe=self.recipe, carrier_checks=self.carrier_checks)

    def through_plan(self, ctx):
        R.do_folds(ctx)
        R.do_rebuild_di(ctx)
        R.do_carriers(ctx, offsets=False)
        plan, sha = R.do_plan(ctx)
        self.ledger[RB.KEY_PLAN] = {"sha256": sha}
        return plan, sha


def _readers_raise(monkeypatch, lag=7):
    """Every truth, board-carrier, draw and score reader raises; the judge's distance and the lag estimate stubbed."""
    np = pytest.importorskip("numpy")
    import analysis.aligned as AL

    from learn import board_carriers as BC
    from learn import board_ceil as BCE
    from learn import note_replay as NR

    for name in TRUTH_READERS:
        monkeypatch.setattr(B, name, _raise)
    for name in ("inputs", "start_reference"):
        monkeypatch.setattr(BCE, name, _raise)            # brd-ceil's truth readers (its blank is shared, not these)
    monkeypatch.setattr(BC, "board_songs", _raise)
    monkeypatch.setattr(BC, "screen_songs", _raise)
    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: lag)


@pytest.fixture
def world(tmp_path, monkeypatch):
    from learn import full_controls_c1b as C
    from learn import scratch_search as SS

    w = _World(tmp_path, monkeypatch)
    _readers_raise(monkeypatch)
    monkeypatch.setattr(SS, "BUDGET", 12)
    monkeypatch.setattr(C, "BUDGET_ROOMS", 4)
    monkeypatch.setattr(C, "BUDGET_MICS_EQ", 6)
    return w


# --- the whole path with every truth reader raising ----------------------------------------------------------------------------

def test_the_whole_path_with_every_truth_reader_raising(world):
    np = world.np
    ctx = world.ctx()
    with pytest.raises(SystemExit, match="no folds"):
        R.do_rebuild_di(ctx)
    folds, fsha = R.do_folds(ctx)
    assert folds["counts"] == {"fold_0": 0, "fold_2": 3, "flagged": 1, "songs": 3}
    fr = folds["songs"][world.flagged]
    assert fr["fold"] == 2 and fr["flag"] and fr["why"] == RB.FOLD_FLAG_WHY and fr["prefer"] == 0
    assert fr["d0_checks"]["0"]["activity"]["A"] == 0.64 and fr["d0_checks"]["2"]["why"] is None
    with pytest.raises(SystemExit, match="written once"):
        R.do_folds(ctx)
    rb, _ = R.do_rebuild_di(ctx)
    assert rb["max_abs_diff_d0"] == 0.0 and all(s["fold"] == 2 for s in rb["songs"].values())
    assert rb["folds_sha256"] == fsha and set(rb["songs"]) == set(world.tags)
    car, _ = R.do_carriers(ctx, offsets=False)
    assert car["stop"] is None and car["fallbacks"] == [] and all(not r["preview"] for r in car["songs"].values())
    for t in world.tags:
        x = np.load(R.carrier_path(t, world.data))
        assert len(x) == 492000 and not np.any(x[:RB.LEAD]) and x.dtype == np.float32   # silence, then the rebuild
    with pytest.raises(SystemExit, match="no run plan"):
        R.do_search(ctx)
    plan, sha = R.do_plan(ctx)
    assert plan["order"] == [world.tags[0], world.tags[1], world.tags[2]] and plan["first"] == world.tags[:2]
    assert plan["lag"] == 0 and plan["budgets"] == {"step1": 200, "rooms": 16, "mics_eq": 48}
    e, _, _ = B.load_entry(B.MODEL, world.root)
    assert all(plan["songs"][t]["start_sha256"] == e["presets"][t] for t in world.tags)
    assert plan["songs"][world.flagged]["flag"] and plan["inputs"]["folds"] == fsha
    with pytest.raises(SystemExit, match="written once"):
        R.do_plan(ctx)
    with pytest.raises(SystemExit, match=RB.KEY_PLAN):
        R.do_search(ctx)                                                       # the plan's seal not on origin/board
    world.ledger[RB.KEY_PLAN] = {"sha256": sha}
    with pytest.raises(SystemExit, match="first"):
        R.do_search(ctx)                                                       # the rest waits for --first 2
    n, refused = R.do_search(ctx, first=2)
    assert refused == [] and n > 0 and all(R.search_path(t, world.data).exists() for t in plan["first"])
    assert not R.search_path(world.tags[2], world.data).exists()
    for t in plan["first"]:
        rec = json.loads(R.search_path(t, world.data).read_text())
        st = json.loads(R.start_path(t, world.data).read_text())
        assert rec["lag"] == 0 and rec["lag_estimate"] == 7 and not rec["lag_flagged"] and st["renders"] == 2
        assert rec["start_renders"] == 2 and rec["step1_search"] == "pinned" and rec["tolerance"] == 0.005
        assert rec["step1"]["start"]["value"] == pytest.approx(rec["step1"]["start"]["ref_value"], rel=1e-12)
        assert not any(isinstance(v, list) and len(v) > 1000 for v in rec.values())   # no audio in a record
    R.do_search(ctx, shard=(1, 3))
    assert R.search_path(world.tags[1], world.data).exists() and not R.search_path(world.tags[2], world.data).exists()
    n2, _ = R.do_search(ctx, shard=(2, 3))
    assert n2 > 0
    full, esha, rep = R.do_answers(ctx)
    assert sorted(full["presets"]) == world.tags and full["fallbacks"] == {} and full["rebuilds_di"] == RB.RECIPE
    assert full["scope"] == "built" and full["product_candidate"] is True
    assert full["flagged"] == {world.flagged: RB.FOLD_FLAG_WHY} and full["lag_samples"] == {t: 7 for t in world.tags}
    assert set(full["folds"].values()) == {2}
    e2, sha2, docs = B.load_entry(RB.REBUILD, world.root)
    assert sha2 == esha and B.entry_refusal(e2, world.board) is None and B.carrier_flags(e2, world.board) == []
    for t in world.tags:
        rec = json.loads(R.search_path(t, world.data).read_text())
        assert docs[t]["settings"] == rec["answer"]["settings"]               # the output gain as the search left it
    assert rep["searched"] == 3 and rep["fallbacks"] == 0 and rep["renders"] > 0
    with pytest.raises(SystemExit, match="written once"):
        R.do_answers(ctx)


def test_a_first_two_lag_beyond_96_samples_stops_the_rest(world, monkeypatch):
    import analysis.aligned as AL

    ctx = world.ctx()
    world.through_plan(ctx)
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 120)
    with pytest.raises(SystemExit, match=RB.STOP_CODE):
        R.do_search(ctx, first=2)
    stop = json.loads(R.stop_path(world.data).read_text())
    assert stop["code"] == RB.STOP_CODE and stop["reason"] == RB.STOP_REASONS[2] and stop["lag_note"]
    assert set(stop["numbers"]) == set(world.tags[:2])
    for step in (lambda: R.do_search(ctx), lambda: R.do_answers(ctx)):
        with pytest.raises(SystemExit, match=RB.KEY_STOP):
            step()                                                             # every later step refuses


def test_a_carrier_that_differs_from_the_preview_stops_before_the_plan(world):
    ctx = world.ctx()
    world.fail = {world.tags[0]}
    R.do_folds(ctx)
    R.do_rebuild_di(ctx)
    with pytest.raises(SystemExit, match=RB.STOP_CODE):
        R.do_carriers(ctx, offsets=False)
    stop = json.loads(R.stop_path(world.data).read_text())
    assert stop["reason"] == RB.STOP_REASONS[0] and stop["numbers"]["open_failed"] == {
        world.tags[0]: "half A under 0.8 active"} and stop["step"] == "carriers"
    assert not R.carriers_json(world.data).exists() and not any(R.carrier_path(t, world.data).exists()
                                                                for t in world.tags)
    with pytest.raises(SystemExit, match=RB.KEY_STOP):
        R.do_plan(ctx)


def test_a_net_or_average_with_another_hash_refuses(world, monkeypatch):
    ctx = world.ctx()
    R.do_folds(ctx)
    monkeypatch.setattr(RB, "NETS", {0: RB.NETS[0], 2: "f" * 64})
    with pytest.raises(SystemExit, match="not the pinned one"):
        R.do_rebuild_di(ctx)
    assert not any(R.di_path(t, world.data).exists() for t in world.tags)      # refused before any write


def test_the_average_refuses_on_another_hash(world, monkeypatch):
    ctx = world.ctx()
    R.do_folds(ctx)
    monkeypatch.setattr(RB, "AVERAGE_SHA", "e" * 64)
    with pytest.raises(SystemExit, match="average"):
        R.do_rebuild_di(ctx)
    with pytest.raises(SystemExit, match="fold 1 has no pinned net"):
        R.net_checked(1, world.data)


def test_a_changed_start_refuses_the_search(world):
    ctx = world.ctx()
    plan, _ = world.through_plan(ctx)
    t = plan["first"][0]
    p = B.preset_path(B.MODEL, t, world.root)
    p.write_text(p.read_text().replace('"select": 2', '"select": 1'))
    with pytest.raises(SystemExit, match="not the one entry.json hashed"):
        R.do_search(ctx, first=2)


def test_the_plan_refuses_a_declaration_that_is_not_the_codes(world):
    ctx = world.ctx()
    R.do_folds(ctx)
    R.do_rebuild_di(ctx)
    R.do_carriers(ctx, offsets=False)
    world.ledger[RB.KEY_REBUILD] = dict(world.ledger[RB.KEY_REBUILD], counts={"made-up": 1})
    with pytest.raises(SystemExit, match="not the code's declaration"):
        R.do_plan(ctx)
    del world.ledger[RB.KEY_REBUILD]
    with pytest.raises(SystemExit, match="the declaration first"):
        R.do_plan(ctx)


def test_a_start_that_sounds_different_falls_back_and_answers_wait_for_a_technical_rerun(world, monkeypatch):
    ctx = world.ctx()
    plan, _ = world.through_plan(ctx)
    R.do_search(ctx, first=2)
    spare = world.tags[2]
    real_choose = BSR.choose_start
    monkeypatch.setattr(BSR, "choose_start", lambda settings, amp: (None, None, {"gate-on": ["made-up"]}))
    R.do_search(ctx, shard=(2, 3))
    monkeypatch.setattr(BSR, "choose_start", real_choose)
    full, _, rep = R.do_answers(ctx)
    assert full["fallbacks"][spare]["reason"] == RB.FALLBACK_REASONS[1]
    assert full["fallbacks"][spare]["preset_sha256"] == plan["songs"][spare]["start_sha256"]
    _, _, docs = B.load_entry(RB.REBUILD, world.root)
    _, _, mdocs = B.load_entry(B.MODEL, world.root)
    assert docs[spare]["settings"] == mdocs[spare]["settings"] and rep["fallbacks"] == 1


def test_a_start_check_miss_needs_its_rerun_before_the_answers(world, monkeypatch):
    ctx = world.ctx()
    plan, _ = world.through_plan(ctx)
    R.do_search(ctx, first=2)
    spare = world.tags[2]
    R.do_search(ctx, shard=(2, 3))
    rec = json.loads(R.search_path(spare, world.data).read_text())
    R.search_path(spare, world.data).write_text(json.dumps({**rec, "refused": {"start": {"value": 9.0}}}))
    with pytest.raises(SystemExit, match="rerun"):
        R.do_answers(ctx)
    R.do_search(ctx, shard=(2, 3), rerun=True)
    assert R.rerun_path(spare, world.data).exists() and R.record_of(ctx, spare)[1] == "rerun"
    full, _, _ = R.do_answers(ctx)
    assert full["fallbacks"] == {}


def test_the_pre_plan_steps_check_the_code_and_the_plan_refuses_another_commit(world, monkeypatch):
    """The code review's fix 2: folds, rebuild-di and carriers each call the frozen-code check; the plan refuses a
    rebuild.json or carriers.json made at another commit than its own."""
    ctx = world.ctx()
    calls = []
    monkeypatch.setattr(ctx, "code_check", lambda plan=None: calls.append(plan))
    R.do_folds(ctx)
    R.do_rebuild_di(ctx)
    R.do_carriers(ctx, offsets=False)
    assert calls == [None, None, None]
    cj = json.loads(R.carriers_json(world.data).read_text())
    R.carriers_json(world.data).write_text(json.dumps({**cj, "commit": "b" * 40}, indent=1) + "\n")
    with pytest.raises(SystemExit, match="another commit than the plan's"):
        R.do_plan(ctx)
    R.carriers_json(world.data).write_text(json.dumps(cj, indent=1) + "\n")
    rb = json.loads(R.rebuild_json(world.data).read_text())
    R.rebuild_json(world.data).write_text(json.dumps({**rb, "commit": "c" * 40}, indent=1) + "\n")
    with pytest.raises(SystemExit, match="another commit|not one chain"):
        R.do_plan(ctx)
    assert not R.plan_path(world.data).exists()


def test_the_balance_offset_never_levels_again(tmp_path, monkeypatch):
    """The code review's fix 1: the offset reads the array as given (already levelled); `song_bank.measure` is never
    called, and the figure is the array's own in-band residual against fold 2's average."""
    np = pytest.importorskip("numpy")
    from learn import confirm_run as CR
    from learn import di_robustness as DR
    from learn import song_bank as SB

    avg = np.linspace(-3.0, 3.0, DR.N_FFT // 2 + 1)
    np.save(tmp_path / "avg.npy", avg)
    monkeypatch.setattr(CR, "AVERAGE", tmp_path / "avg.npy")
    monkeypatch.setattr(SB, "measure", _raise)
    x = np.random.default_rng(7).standard_normal(48000 * 3) * 0.1
    got = R.balance_offset_db(x)
    own = DR.smoothed_spectrum(x)
    f = np.fft.rfftfreq(DR.N_FFT, 1 / DR.SR)
    m = (f >= 80) & (f <= 10000)
    d = (own[m] - own[m].mean()) - (avg[m] - avg[m].mean())
    assert got == pytest.approx(float(np.sqrt(np.mean(d ** 2))), rel=1e-12)


BOARD_ROOT = B.board_root(None)


@pytest.mark.skipif(not (B.board_json(BOARD_ROOT).exists() and (BOARD_ROOT / "truth").exists()),
                    reason="the board's stored true DIs are not here")
def test_the_stored_true_di_offsets_reproduce_the_declared_range():
    """Read only: O5's offsets of the 15 live built songs' stored true DIs (levelled at the build) span the declared
    0.6 to 4.1 dB (the code review measured 0.62 to 3.95); levelled twice they shrank to 0.47 to 1.48."""
    np = pytest.importorskip("numpy")
    board = json.loads(B.board_json(BOARD_ROOT).read_text())
    tags = B.live_tags(board, "built")
    assert len(tags) == 15
    offs = [R.balance_offset_db(np.load(B.truth_dir(t, BOARD_ROOT) / B.TRUTH_FILES["di"])) for t in tags]
    assert 0.6 <= min(offs) < 0.7 and 3.9 < max(offs) <= 4.1, [round(o, 2) for o in offs]


def test_three_open_fallbacks_stop_before_the_entry():
    fb = {f"made-up-{i}": RB.fallback_record(RB.FALLBACK_REASONS[2], "a" * 64) for i in range(3)}
    assert RB.entry_stop(fb, {t: "open" for t in fb})["reason"] == RB.STOP_REASONS[3]
    assert R.refusal_reason({"refused": {"start": {}}}) == RB.FALLBACK_REASONS[2]
    assert R.refusal_reason({"refused": {"start_changes_what_sounds": {}}}) == RB.FALLBACK_REASONS[1]
    assert R.refusal_reason({"answer": {}}) is None
    with pytest.raises(SystemExit):
        R.refusal_reason({"refused": {"feature": "x"}})                       # brd-search's: not this run's
    assert R.moved({"a": "1", "b": "2"}, {"a": "1", "b": "3", "c": "4"}) == 2
    assert R.mine(["o1", "o2", "s1", "s2"], (1, 3)) == ["o2"] and R.mine(["o1", "o2", "s1"], (0, 1)) == ["o1", "o2",
                                                                                                         "s1"]


# --- the equivalence (amendment 5) -------------------------------------------------------------------------------------------------

def test_the_runs_path_equals_brd_ceils_search_row_part_on_a_stub(monkeypatch, tmp_path):
    """The run's own path (folds, rebuild-di, carriers, plan, search_song) with the true DI as carrier (the carrier the
    path builds is that made-up DI), the blanked truth as target (the made-up stem is that truth), Cen as start
    (brd-model's preset here) and the truth's amp; against `scratch_search.search_row_part` as `board_ceil` calls it.
    At the declared budgets: 200, 16, 48."""
    np = pytest.importorskip("numpy")
    from learn import board_ceil as BCE
    from learn import full_controls_c1b as C
    from learn import scratch_search as SS

    w = _World(tmp_path / "eq", monkeypatch)
    _readers_raise(monkeypatch, lag=0)                                         # the declared budgets: none patched
    assert (SS.BUDGET, C.BUDGET_ROOMS, C.BUDGET_MICS_EQ, SS.START_TOL) == (200, 16, 48, 0.005)
    seen = {}
    real_judge, real_stage = BSR.j0_judge, BSR.stage

    def spy_judge(x32, ref_blank, lag, search):
        seen["judge"] = (np.array(x32), np.array(ref_blank), lag, search)
        return real_judge(x32, ref_blank, lag, search)

    def spy_stage(p, x32, judge, new_renderer, lists, start, start_ref, tol, log=print, budget=None, step1_only=False):
        seen["stage"] = {"tol": tol, "budget": budget, "x32": np.array(x32), "start": start, "p": dict(p)}
        return real_stage(p, x32, judge, new_renderer, lists, start, start_ref, tol, log=log, budget=budget,
                          step1_only=step1_only)
    monkeypatch.setattr(BSR, "j0_judge", spy_judge)
    monkeypatch.setattr(BSR, "stage", spy_stage)
    ctx = w.ctx()
    w.through_plan(ctx)
    plan, _ = R.require_plan_seal(ctx)                                         # as `search` reads it
    t = plan["first"][0]
    rec = R.search_song(ctx, t, plan, R.search_path(t, w.data))
    carrier = np.load(R.carrier_path(t, w.data)).astype(np.float32)            # the made-up "true DI"
    truth = w.stems[t]                                                         # the made-up "true guitar"
    # brd-ceil's call: the part (half A, lag 0, Cen on the truth's amp), the true DI, the blanked truth
    _, _, mdocs = B.load_entry(B.MODEL, w.root)
    cen = {"select": mdocs[t]["select"], "settings": mdocs[t]["settings"]}
    p = BCE.part_of(t, {"amp": "ac20", "cls": "clean", "select": cen["select"]}, cen)
    ref = BCE.blank_truth(truth)
    sref = json.loads(R.start_path(t, w.data).read_text())["value"]
    want = SS.search_row_part(p, BCE.DRY, BCE.REF, carrier, ref, _Scaled, LISTS, tmp_path / "ceil.json", "made-up",
                              start_ref=sref, log=lambda *x: None)
    assert "refused" not in want and want["budget"] == 200
    for f in COMPARE_FIELDS:
        assert rec.get(f) == want.get(f), f
    # the by-design pins
    x32j, refj, lagj, halfj = seen["judge"]
    assert lagj == 0 == RB.LAG and halfj == "A" and np.array_equal(x32j, carrier)          # the judge's DI: the carrier
    assert not np.array_equal(x32j[RB.LEAD:], truth) and np.array_equal(refj, ref)          # never the truth or stem
    assert seen["stage"]["tol"] == SS.START_TOL and seen["stage"]["budget"] == SS.BUDGET == 200
    assert np.array_equal(seen["stage"]["x32"], carrier) and seen["stage"]["p"]["amp"] == p["amp"]
    assert rec["step1_search"] == "pinned" and rec["step1"]["evaluations"] == 200
    assert len([x for x in rec["step2"]["trace"] if x["stage"] == "A"]) <= 16
    assert len([x for x in rec["step2"]["trace"] if x["stage"] == "B"]) <= 48


COMPARE_FIELDS = R.COMPARE_FIELDS
