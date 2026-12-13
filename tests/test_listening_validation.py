"""The panel and draw rules in research/plan_listening_validation.py."""

from __future__ import annotations

import hashlib
import pathlib
import random
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "research"))

import plan_listening_validation as P  # noqa: E402


def _pool(parts=12, candidates=30):
    rng = random.Random(5)
    return {f"part{i}": {"window_s": 0.5, "lag": 0, "candidates": {
        f"c{j}": {d: rng.uniform(1, 10) for d in P.DISTANCES} for j in range(candidates)}}
        for i in range(parts)}


def test_the_draw_keeps_its_rules_and_is_fixed_by_its_seed():
    pool = _pool()
    meta = {p: {"band": f"band{i % 9}"} for i, p in enumerate(pool)}
    one, two = P.draw(pool, meta, 7), P.draw(pool, meta, 7)
    assert one == two
    tests = [t for t in one["trials"] if t["kind"] == "test"]
    assert len(tests) == P.TEST_PAIRS and sum(t["disagree"] for t in tests) >= P.MIN_DISAGREE
    assert len({t["band"] for t in tests}) >= P.MIN_BANDS
    from collections import Counter

    assert max(Counter(t["part"] for t in tests).values()) <= P.PER_PART
    assert max(Counter(c for t in tests for c in (t["first"], t["second"])).values()) \
        <= P.PER_CANDIDATE
    assert all(abs(t["log_ratio"]["judge"]) > one["median_abs_log_ratio"] for t in tests)
    assert P.draw(pool, meta, 8) != one


def test_the_draw_refuses_to_overwrite_a_trial_list(tmp_path, monkeypatch):
    out = tmp_path / "trials.json"
    out.write_text("{}")
    cache = tmp_path / "pool.json"
    import json

    panel = tmp_path / "panel"
    panel.mkdir()
    (panel / "index.json").write_text(json.dumps({"amp": "pr12", "rows": []}))
    import benchmark_recordings

    cache.write_text(json.dumps({"panels": P.panel_files([panel])[1],
                                 "lags_sha256": P.file_sha256(benchmark_recordings.LAGS),
                                 "pool": {}}))
    import analysis

    monkeypatch.setattr(analysis, "require", lambda *_: None)
    monkeypatch.setattr(sys, "argv", ["plan", "--panel-dir", str(panel), "--cache", str(cache),
                                      "--out", str(out)])
    with pytest.raises(SystemExit):
        P.main()
    assert out.read_text() == "{}"


def test_sw50r_declaration_stays_frozen_before_the_results_appendix():
    # Original declaration at d78ffd05. No audio or listener records are needed.
    document = (ROOT / "docs/heldout-listening-sw50r.md").read_bytes()
    before, marker, _ = document.partition(b"\n## Results\n")
    assert marker
    declaration = before if before.endswith(b"\n") else before + b"\n"
    assert hashlib.sha256(declaration).hexdigest() == (
        "3baf20532235d47f96bafef6dab4e8f51de28282a244bf6a87c1239ae3b5c2d7"
    )


def test_the_plan_declares_exactly_one_trial_list_hash():
    import re

    docs = ROOT / "docs"
    plan = (docs / "listening-validation-plan.md").read_text()
    trials = (docs / "listening-validation-trials.json").read_bytes()
    assert re.findall(r"`([0-9a-f]{64})`", plan) == [hashlib.sha256(trials).hexdigest()]


def _panel(tmp_path, amp, parts, names):
    import json

    panel = tmp_path / amp
    panel.mkdir()
    rows = [{"part": p, "candidate": c, "file": str(panel / f"{p}-{c}.wav")}
            for p in parts for c in names]
    (panel / "index.json").write_text(json.dumps({"amp": amp, "rows": rows}))
    return panel


def test_panels_merge_by_amp_and_must_hold_the_same_parts(tmp_path):
    a = _panel(tmp_path, "pr12", ["p1", "p2"], ["template", "x"])
    b = _panel(tmp_path, "sw50r", ["p1", "p2"], ["x"])
    files, hashes = P.panel_files([a, b])
    assert sorted(files["p1"]) == ["pr12:template", "pr12:x", "sw50r:x"]
    assert set(hashes) == {str(a), str(b)}
    with pytest.raises(SystemExit):
        P.panel_files([a, a])                                  # one amp twice
    c = _panel(tmp_path, "ac20", ["p1"], ["x"])
    with pytest.raises(SystemExit):
        P.panel_files([a, c])                                  # different parts


def test_parts_without_a_clear_recorded_lag_are_left_out_and_the_lag_is_passed(tmp_path):
    files = {"p1": {"pr12:x": "f1"}, "p2": {"pr12:x": "f2"}}
    meta = {"p1": {"lag": 480}, "p2": {"lag": 0}}
    jobs, no_lag = P.pool_jobs(files, meta, tmp_path, lag_of={"p1": 1000, "p2": None}.get)
    assert no_lag == ["p2"]
    assert jobs == [("p1", {"pr12:x": "f1"}, 480, 1000, tmp_path)]


def test_the_draw_refuses_a_cache_scored_from_other_panels(tmp_path, monkeypatch):
    import json

    panel = tmp_path / "panel"
    panel.mkdir()
    (panel / "index.json").write_text(json.dumps({"amp": "pr12", "rows": []}))
    cache = tmp_path / "pool.json"
    cache.write_text(json.dumps({"panels": {str(panel): "0" * 64}, "lags_sha256": "0" * 64,
                                 "pool": {}}))
    import analysis

    monkeypatch.setattr(analysis, "require", lambda *_: None)
    monkeypatch.setattr(sys, "argv", ["plan", "--panel-dir", str(panel), "--cache", str(cache),
                                      "--out", str(tmp_path / "trials.json")])
    with pytest.raises(SystemExit):
        P.main()
    assert not (tmp_path / "trials.json").exists()


def test_eligible_options_are_neither_the_shipped_template_nor_high_gain():
    loud = {"pr12:factory:Metal"}.__contains__
    assert P.eligible("pr12:factory:Clean", gain_of=loud)
    assert not P.eligible("pr12:factory:Metal", gain_of=loud)
    assert not P.eligible("pr12:template", gain_of=loud)
    pool = _pool()
    banned = {"c0", "c1", "c2"}
    for seed in range(3):
        drawn = P.draw(pool, {k: {"band": f"b{i % 9}"} for i, k in enumerate(pool)}, seed,
                       allowed=lambda c: c not in banned)["trials"]
        assert not any(t.get(s) in banned for t in drawn for s in ("first", "second"))


@pytest.mark.skipif(not P.preset_path("pr12:factory:Neural DSP/x").parent.parent.exists(),
                    reason="needs the plugin's factory presets")
def test_high_gain_is_read_from_the_presets_settings():
    assert P.high_gain("pr12:factory:Neural DSP/Vintage Metal")         # drive 1 on, volume 0.88
    assert P.high_gain("pr12:factory:Artists/Joseph Anidjar/Mean Little Crunchy Guy")   # volume 0.87
    assert not P.high_gain("pr12:factory:Artists/Richard Henshall/Crystal Clean")
    assert not P.high_gain("pr12:template+R")                          # volume 0.62


def test_the_shipped_template_is_never_in_a_test_pair():
    pool = _pool()
    for p in pool.values():
        p["candidates"]["pr12:template"] = {d: 0.01 for d in P.DISTANCES}   # always "clear"
    for seed in range(5):
        tests = [t for t in P.draw(pool, {k: {"band": f"b{i % 9}"} for i, k in
                                          enumerate(pool)}, seed)["trials"]
                 if t["kind"] == "test"]
        assert not any(P.shipped_template(t[s]) for t in tests for s in ("first", "second"))
