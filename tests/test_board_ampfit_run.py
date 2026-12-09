"""brd-ampfit, U1 (`learn/board_ampfit_run.py`): the grid's runner on a synthetic data root with an injected search
stage, card and stock record (no plugin, no renders): exactly one search for each missing (song, amp) and none for an
existing one, a stopped run resumes, the forced folder for the sealed amp is the sealed start, a stock change or a
changed sealed file stops (AFG-stopped), nothing is written outside board-ampfit, and the outcome is written once and
reproduces a hand-made example. Standard library only."""

import json
import math

import pytest

from learn import board_ampfit as A
from learn import board_ampfit_run as RUN
from learn import product_parity as PP
from learn import product_stock as S

TQ = {1: 6.314, 2: 2.920, 3: 2.353}.get
STOCK = {"model_data": {"m": "1"}, "stock_audio": {"clean": ["a"], "crunch": ["b"]}}
TABLE = {a: {"clean": [-20.0, -20.0], "crunch": [-20.0, -20.0]} for a in A.AMPS}
HASHES = {"stem": "s", "di": "d", "carrier": "c", "net": "n", "average": "v"}


def tq(df):
    return TQ(df) or 1.7


def _write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj) if not isinstance(obj, (bytes, str)) else obj)


def _sealed(data, t, cls, amp, value):
    """A sealed parity folder for song t: the copied files, the answers, the stock renders, preset.json (the forced
    start on `amp`), route.json and start.json. -> its plan row."""
    d = S.sealed_work(t, cls, data)
    st = {"parameters/outputGain": "1.0", "amp/knob": "0.5"}
    ans = {"cls": cls, "answers": {a: {"select": i, "settings": dict(st)} for i, a in enumerate(A.AMPS)}}
    rec = {"lufs": {a: [-21.0 - i, -21.0 - i] for i, a in enumerate(A.AMPS)}}
    for f in S.COPY_FILES:
        _write(d / f, f"{t} {f}")
    _write(d / "answers.json", ans)
    _write(d / "renders.json", rec)
    pre = {**A.forced_preset(ans, rec, TABLE, amp, {"x": 0.1}), "time": "then"}
    _write(d / "preset.json", pre)
    _write(d / "route.json", {"route": "rebuild", "final_value": value, "hashes": HASHES, "renders": 260})
    _write(d / "start.json", {"value": value + 1.0})
    files = {f: RUN.file_sha(d / f) for f in S.COPY_FILES + ("renders.json", "preset.json", "route.json")}
    return {"cls": cls, "files": files, "amp_old": amp, "routed": True, "route": "rebuild", "session": f"x-{t}",
            "truth_amp": None if cls == "clean" else "pr12",
            "searches": {a: ("sealed" if a == amp else "grid") for a in A.AMPS}}


@pytest.fixture
def grid(tmp_path, monkeypatch):
    data = tmp_path / "data"
    songs = {"t0": _sealed(data, "t0", "clean", "ac20", 3.0), "t1": _sealed(data, "t1", "crunch", "sw50r", 3.0),
             "t2": _sealed(data, "t2", "crunch", "ac20", 3.0)}
    plan = {"order": list(songs), "songs": songs, "routed": list(songs), "table": {"table": TABLE},
            "stock": STOCK, "control_songs": [], "known_j0": {}, "render_path": "x"}
    monkeypatch.setattr(PP, "disk_guard", lambda: None)
    monkeypatch.setattr(PP, "machine_check", lambda: None)
    return data, plan


def _stage(values, calls):
    """A search stage standing in for `product_rebuild.do_search`: route.json with the sealed inputs' hashes."""
    def stage(d, make=None, log=None):
        t, a = d.parent.name, d.name
        calls.append((t, a))
        r = {"route": "rebuild", "final_value": values[(t, a)], "hashes": HASHES, "renders": 264, "reason": None}
        (d / "route.json").write_text(json.dumps(r))
        (d / "start.json").write_text(json.dumps({"value": values[(t, a)] + 1.0}))
        return r
    return stage


def _values(better=("t0", "t1", "t2")):
    return {(t, a): (2.0 if (a == "pr12" and t in better) else 3.5) for t in ("t0", "t1", "t2") for a in A.AMPS}


def _files(root):
    return {p for p in root.rglob("*") if p.is_file()}


def test_one_search_for_each_missing_pair_and_a_stopped_run_resumes(grid):
    data, plan = grid
    calls = []
    n = RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(), stage=_stage(_values(), calls),
                      stock_now=lambda: STOCK)
    want = [(t, a) for t in plan["routed"] for a in A.AMPS if a != plan["songs"][t]["amp_old"]]
    assert calls == want and n == 264 * 6
    calls.clear()
    assert RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(),
                         stage=_stage(_values(), calls), stock_now=lambda: STOCK) == 0 and calls == []
    (RUN.amp_dir("t1", "pr12", data) / "route.json").unlink()            # stopped mid-way: only that one again
    RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(), stage=_stage(_values(), calls),
                  stock_now=lambda: STOCK)
    assert calls == [("t1", "pr12")]


def test_the_forced_folder_for_the_sealed_amp_is_the_sealed_start(grid):
    data, plan = grid
    for t, s in plan["songs"].items():
        d = RUN.prepare(t, s["amp_old"], plan, data)
        sealed = RUN.read(S.sealed_work(t, s["cls"], data) / "preset.json")
        assert S.preset_diff(RUN.read(d / "preset.json"), sealed) == []
        for f in S.COPY_FILES:
            assert RUN.file_sha(d / f) == s["files"][f]
        other = RUN.prepare(t, "pr12", plan, data)
        assert RUN.read(other / "preset.json")["amp"] == "pr12"


def test_a_stock_change_stops_the_run(grid, monkeypatch):
    data, plan = grid
    moved = {**STOCK, "stock_audio": {"clean": ["z"], "crunch": ["b"]}}
    with pytest.raises(SystemExit, match="AFG-stopped"):
        RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(), stage=_stage(_values(), []),
                      stock_now=lambda: moved)
    assert not any(RUN.grid_root(data).rglob("route.json"))               # refused before any search
    RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(), stage=_stage(_values(), []),
                  stock_now=lambda: STOCK)
    monkeypatch.setattr(RUN, "amp_doc", lambda t, a, p, d=None: {"amp": a})
    with pytest.raises(SystemExit, match="stock or the model's data changed"):
        RUN.do_cards(plan, plan["routed"], data, log=lambda m: None, card=lambda t, c, d: {}, stock_now=lambda: moved)
    assert not any(RUN.card_path(t, data).exists() for t in plan["routed"])


def test_a_changed_sealed_file_stops_the_run(grid):
    data, plan = grid
    _write(S.sealed_work("t0", "clean", data) / S.COPY_FILES[0], "changed")
    with pytest.raises(SystemExit, match="AFG-stopped"):
        RUN.do_search(plan, ["t0"], data, log=lambda m: None, make=object(), stage=_stage(_values(), []),
                      stock_now=lambda: STOCK)
    data2, plan2 = grid
    _write(S.sealed_work("t1", "crunch", data2) / "renders.json", {"lufs": {}})
    with pytest.raises(SystemExit, match="AFG-stopped"):
        RUN.prepare("t1", "pr12", plan2, data2)


def test_writes_go_under_board_ampfit_only(grid, tmp_path):
    data, plan = grid
    assert RUN.write_refusal(data / "product-parity" / "work" / "x.json", data)
    assert RUN.write_refusal(tmp_path / "elsewhere.json", data)
    assert RUN.write_refusal(RUN.plan_path(data), data) is None
    with pytest.raises(SystemExit):
        RUN.save_once(data / "product-stock" / "x.json", {}, data)


def test_the_outcome_is_written_once_and_reproduces_a_hand_made_example(grid, monkeypatch, tmp_path):
    data, plan = grid
    before = _files(tmp_path)
    calls = []
    RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(), stage=_stage(_values(), calls),
                  stock_now=lambda: STOCK)
    j0 = {"t0": {"ac20": 2.0, "sw50r": 2.6, "pr12": 2.0 * math.exp(-0.2)},
          "t1": {"ac20": 2.4, "sw50r": 2.0, "pr12": 2.0 * math.exp(-0.3)},
          "t2": {"ac20": 2.0, "sw50r": 2.2, "pr12": 2.0 * math.exp(-0.25)}}
    monkeypatch.setattr(RUN, "amp_doc", lambda t, a, p, d=None: {"amp": a})
    seen = []

    def card(t, cls, doc):
        seen.append((t, doc["amp"]))
        return {"j0": {"A": 1.0, "B": j0[t][doc["amp"]]}, "lufs": -20.0, "renders": 2}

    RUN.do_cards(plan, plan["routed"], data, log=lambda m: None, card=card, stock_now=lambda: STOCK)
    assert sorted(seen) == sorted((t, a) for t in plan["routed"] for a in A.AMPS)
    _write(RUN.plan_path(data), plan)
    monkeypatch.setattr(S, "manifest_now", lambda data=None: {"m": 1})
    monkeypatch.setattr(S, "manifest_refusal", lambda a, b: None)
    monkeypatch.setattr(S, "stock_now", lambda data=None: STOCK)
    with pytest.raises(SystemExit, match="own-feat's distances are missing"):
        RUN.do_outcome(plan, data, entry={}, feats={"t0": {}}, tq=tq)              # N-a: never silently left out
    assert not RUN.outcome_path(data).exists()
    feats = {t: {"pr12": 0.1, "sw50r": 0.2, "ac20": 0.3} for t in plan["routed"]}
    body, sha = RUN.do_outcome(plan, data, entry={}, feats=feats, tq=tq)
    assert body["own_feat_read_on"] == ["t0", "t1", "t2"] and body["own_feat_left_out"] is False
    want = [-0.2, -0.3, -0.25]
    assert body["live"] == A.OPP_PROD and body["changed"] == ["t0", "t1", "t2"]
    assert body["deciding"]["mean"] == pytest.approx(sum(want) / 3)
    assert body["deciding"]["n"] == 3 and body["code"] == "AFG-candidate"
    assert body["renders"] == {"searches": 264 * 6, "feat": 0, "cards": 18}
    assert sha == RUN.file_sha(RUN.outcome_path(data))
    with pytest.raises(SystemExit, match="written once"):
        RUN.do_outcome(plan, data, entry={}, feats=feats, tq=tq)
    new = _files(tmp_path) - before
    assert new and all(RUN.root(data) in p.parents for p in new)


def test_a_missing_card_or_search_stops_the_outcome(grid, monkeypatch):
    data, plan = grid
    RUN.do_search(plan, ["t0"], data, log=lambda m: None, make=object(), stage=_stage(_values(), []),
                  stock_now=lambda: STOCK)
    rows = RUN.rows_of(plan, data)
    stop, _ = RUN.control_stops(plan, rows, {}, data)
    assert any("t1" in s and "not searched" in s for s in stop) and any("no card" in s for s in stop)
    (RUN.amp_dir("t0", "pr12", data) / "route.json").write_text(json.dumps(
        {"route": "rebuild", "final_value": 2.0, "hashes": {**HASHES, "net": "other"}}))
    stop, _ = RUN.control_stops(plan, RUN.rows_of(plan, data), {}, data)
    assert any("t0 pr12: the search inputs ['net']" in s for s in stop)


def test_n3_refusal_and_the_live_opponent():
    assert RUN.n3_refusal({A.KEY_N3: {"code": "AFN-against"}})
    assert RUN.n3_refusal({A.KEY_N3: {"code": "AFN-flat"}}) is None and RUN.n3_refusal({}) is None
    assert RUN.live_opponent({}) == A.OPP_PROD
    assert RUN.live_opponent({S.KEY_ADOPTED: {"sha256": "x"}}) == A.OPP_OPEN


def test_the_table_file_is_the_live_one_until_the_swap_adopts():
    live = RUN.table_file({})
    assert live == S.pf_dir() / S.LIVE_FILES["s_table"]
    moved = RUN.table_file({S.KEY_ADOPTED: {"sha256": "x"}})
    assert moved != live and moved.parent == live.parent


def test_gain_check_rows_and_the_flag_when_the_swap_is_live():
    new_j0 = {"a": ("pr12", 2.2), "b": ("ac20", 1.0), "c": ("ac20", 2.0 * 1.005)}
    j0s = {"a": {"pr12": {"B": 2.0}}, "c": {"ac20": {"B": 2.0}}}
    r = RUN.gain_check_rows(new_j0, j0s)
    assert r["songs"] == {"a": math.log(1.1), "c": math.log(1.005)} and r["max_abs"] == math.log(1.1)
    assert r["flagged"] == [] and r["control"] is False                       # brd-prod live: beside only
    r = RUN.gain_check_rows(new_j0, j0s, A.OPP_OPEN)
    assert r["flagged"] == ["a"] and r["control"] is True and r["tol_ln"] == A.GAIN_CHECK_LN == 0.01


def test_the_outcome_may_leave_own_feat_out_only_on_the_record():
    plan = {"routed": ["t0", "t1"]}
    assert RUN.feat_refusal(plan, None)
    assert RUN.feat_refusal(plan, {"t0": {}})
    assert RUN.feat_refusal(plan, {"t0": {}, "t1": {}}) is None
    assert RUN.feat_refusal(plan, None, no_feat=True) is None


def test_two_card_shards_interleaved_keep_each_others_cards(grid, monkeypatch):
    """F1: shard B runs to its end while shard A is on its first card; every card of both shards survives, and a rerun
    of either shard renders nothing."""
    data, plan = grid
    RUN.do_search(plan, plan["routed"], data, log=lambda m: None, make=object(), stage=_stage(_values(), []),
                  stock_now=lambda: STOCK)
    monkeypatch.setattr(RUN, "amp_doc", lambda t, a, p, d=None: {"amp": a})
    shard_a, shard_b = ["t0"], ["t1", "t2"]
    seen = []

    def card_b(t, cls, doc):
        seen.append((t, doc["amp"]))
        return {"j0": {"A": 1.0, "B": 2.0}, "renders": 2}

    def card_a(t, cls, doc):
        if not seen:
            RUN.do_cards(plan, shard_b, data, log=lambda m: None, card=card_b, stock_now=lambda: STOCK)
        seen.append((t, doc["amp"]))
        return {"j0": {"A": 1.0, "B": 2.0}, "renders": 2}

    RUN.do_cards(plan, shard_a, data, log=lambda m: None, card=card_a, stock_now=lambda: STOCK)
    merged = RUN.cards_of(plan, data)
    assert sorted(merged) == ["t0", "t1", "t2"]
    assert all(sorted(merged[t]) == sorted(A.AMPS) for t in merged)
    assert sorted(seen) == sorted((t, a) for t in plan["routed"] for a in A.AMPS)

    def refuse(t, cls, doc):
        raise AssertionError("a card rendered twice")

    for shard in (shard_a, shard_b):
        RUN.do_cards(plan, shard, data, log=lambda m: None, card=refuse, stock_now=lambda: STOCK)
    stop, _ = RUN.control_stops(plan, RUN.rows_of(plan, data), merged, data)
    assert not [s for s in stop if "no card" in s]
