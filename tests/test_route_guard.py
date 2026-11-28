"""Route 3's shared guard (`learn/route_guard.py`; the branch review of route3-loudar, items 4 and 5): the pins and
their order, the review verdict a later pin needs, the blob check, the sealed values' baselines and drift, and
`check_refusal` in a fake git world (no fetch, no real branch). Pure: no numpy; every commit, file and key below is
made up."""
import ast
import json
import pathlib
import sys

import pytest

from learn import route_guard as RG

REPO = pathlib.Path(__file__).resolve().parents[1]
C1, C2 = "a" * 40, "b" * 40


def test_stdlib_only():
    if not hasattr(sys, "stdlib_module_names"):
        pytest.skip("sys.stdlib_module_names needs Python 3.10")
    tree = ast.parse((REPO / "learn" / "route_guard.py").read_text())
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            names.add(n.module.split(".")[0])
    names.discard("__future__")
    assert names <= set(sys.stdlib_module_names), names


def test_branch_constants():
    assert RG.ROUTE_BRANCH == "route3-loudar" and RG.ROUTE_REF == "origin/route3-loudar"
    assert RG.PIN_KEY == "phase_scratch_route_pin"


def test_pins_in_order_and_the_review_rule():
    e = {"phase_scratch_route_pin_3": {"commit": C2, "blobs": {"f": "3"}, "review": "PASS (fake)"},
         "phase_scratch_route_pin": {"commit": C1, "blobs": {"f": "1", "g": "1"}},
         "phase_scratch_route_pin_2": {"commit": C2, "blobs": {"g": "2"}, "review": "PASS (fake)"},
         "phase_scratch_route_pinned": {"x": 1}}
    assert [k for _, k, _ in RG.pins_of(e)] == ["phase_scratch_route_pin", "phase_scratch_route_pin_2",
                                               "phase_scratch_route_pin_3"]
    st, why = RG.pin_state(e)
    assert why is None and st["commit"] == C1 and st["blobs"] == {"f": "3", "g": "2"} and st["commits"] == [C1, C2, C2]
    e["phase_scratch_route_pin_2"].pop("review")
    assert "verdict" in RG.pin_state(e)[1]
    assert "holds no phase_scratch_route_pin" in RG.pin_state({})[1]
    assert "holds no phase_scratch_route_pin" in RG.pin_state({"phase_scratch_route_pin_2": {}})[1]
    assert "commit and blobs" in RG.pin_state({"phase_scratch_route_pin": {"commit": C1}})[1]


def test_blob_refusals():
    pinned = {"learn/a.py": "1", "learn/b.py": "2"}
    assert RG.blob_refusals(pinned, {"learn/a.py": "1", "learn/b.py": "2"}, ["learn/a.py", "learn/b.py"]) == []
    bad = RG.blob_refusals(pinned, {"learn/a.py": "9", "learn/c.py": "3"}, ["learn/a.py", "learn/c.py"])
    assert bad == ["learn/a.py: the branch's blob is not the pin's", "learn/c.py: not in the pin"]


def test_baselines_and_drift():
    history = [("c0", {"phase_scratch_old": 1, "phase_other": 0}),
               ("c1", {"phase_scratch_old": 2}),                         # amended before the pin (as on main)
               ("c2", {"phase_scratch_old": 2, "phase_scratch_tune_set": {"manifest_sha256": "m"}}),
               ("c3", {"phase_scratch_old": 2, "phase_scratch_tune_set": {"manifest_sha256": "x"}})]
    at_pin = {"phase_scratch_old": 2, "phase_other": 5}
    base = RG.baselines(at_pin, history)
    assert base == {"phase_scratch_old": 2, "phase_scratch_tune_set": {"manifest_sha256": "m"}}
    assert RG.drift({"phase_scratch_old": 2, "phase_scratch_tune_set": {"manifest_sha256": "m"}}, base) == []
    assert RG.drift({"phase_scratch_old": 2, "phase_scratch_tune_set": {"manifest_sha256": "x"}}, base) == \
        ["phase_scratch_tune_set"]
    assert RG.drift({"phase_scratch_tune_set": {"manifest_sha256": "m"}}, base) == ["phase_scratch_old"]
    assert RG.drift({"phase_other": 9, **base}, base) == []                 # only phase_scratch_* keys are held


def _fake_git(monkeypatch, entry, at_pin, history, blobs, ancestors):
    def git(*a, text=True):
        class R:
            returncode, stdout, stderr = 0, "", ""
        r = R()
        if a[0] == "show":
            ref = a[1].split(":", 1)[0]
            r.stdout = json.dumps({"tests": [dict(at_pin if ref != RG.ROUTE_REF else entry, test_id=RG.LEDGER_ID)]})
        return r
    monkeypatch.setattr(RG, "git", git)
    monkeypatch.setattr(RG, "resolve", lambda c: c)
    monkeypatch.setattr(RG, "is_ancestor", lambda c, ref=RG.ROUTE_REF: c in ancestors)
    monkeypatch.setattr(RG, "blobs_at", lambda ref, files: {f: blobs.get(f) for f in files})
    monkeypatch.setattr(RG, "ledger_history", lambda ref=RG.ROUTE_REF: history)


def test_check_refusal_in_a_fake_world(monkeypatch):
    pin = {"commit": C1, "blobs": {"learn/a.py": "1"}}
    seal = {"manifest_sha256": "m"}
    entry = {"phase_scratch_route_pin": pin, "phase_scratch_tune_set": seal, "phase_scratch_tune": {"d": 1}}
    at_pin = {"phase_scratch_tune": {"d": 1}}
    history = [(C1, at_pin), (C2, entry)]
    _fake_git(monkeypatch, entry, at_pin, history, {"learn/a.py": "1"}, {C1})
    got, why = RG.check_refusal(["learn/a.py"], fetch=False)
    assert why is None and got["phase_scratch_tune_set"] == seal
    assert RG.check(["learn/a.py"], fetch=False) is not None

    _fake_git(monkeypatch, entry, at_pin, history, {"learn/a.py": "1"}, set())
    assert "not an ancestor" in RG.check_refusal(["learn/a.py"], fetch=False)[1]

    _fake_git(monkeypatch, entry, at_pin, history, {"learn/a.py": "2"}, {C1})
    assert "not the pinned ones" in RG.check_refusal(["learn/a.py"], fetch=False)[1]
    with pytest.raises(SystemExit):
        RG.check(["learn/a.py"], fetch=False)

    moved = dict(entry, phase_scratch_tune_set={"manifest_sha256": "other"})
    _fake_git(monkeypatch, moved, at_pin, history + [("c9", moved)], {"learn/a.py": "1"}, {C1})
    assert "sealed ledger values changed" in RG.check_refusal(["learn/a.py"], fetch=False)[1]

    changed_decl = dict(entry, phase_scratch_tune={"d": 2})
    _fake_git(monkeypatch, changed_decl, at_pin, history, {"learn/a.py": "1"}, {C1})
    assert "phase_scratch_tune" in RG.check_refusal(["learn/a.py"], fetch=False)[1]

    unpinned = {k: v for k, v in entry.items() if k != "phase_scratch_route_pin"}
    _fake_git(monkeypatch, unpinned, at_pin, history, {"learn/a.py": "1"}, {C1})
    assert "holds no phase_scratch_route_pin" in RG.check_refusal(["learn/a.py"], fetch=False)[1]


def test_pin_files_cover_both_sides():
    from learn import prior_tune as PT
    from learn import tune_devrow as TD

    need = set(PT.GUARDED_FILES) | set(PT.RENDER_FILES) | set(TD.DEV_FILES)
    for mod in ("fresh_world", "scratch_fresh"):
        try:
            m = __import__("learn." + mod, fromlist=["CODE_FILES"])
        except ImportError:
            continue
        need |= set(getattr(m, "CODE_FILES", ()))
    assert need <= set(RG.PIN_FILES), sorted(need - set(RG.PIN_FILES))
    for f in RG.PIN_FILES:
        assert (REPO / f).is_file(), f


def test_the_real_history_has_no_drift_since_the_declaration():
    """On this checkout's own history (no fetch): every phase_scratch_* value at HEAD equals its value at the
    declaration commit 0a6d7510 or at the commit that first added it (skipped where that commit is absent)."""
    if RG.resolve("0a6d7510") is None:
        pytest.skip("the declaration commit is not here")
    r = RG.git("show", "0a6d7510:" + RG.LEDGER_PATH)
    head = RG.entry_of(RG.git("show", "HEAD:" + RG.LEDGER_PATH).stdout)
    base = RG.baselines(RG.entry_of(r.stdout), RG.ledger_history("HEAD"))
    assert RG.drift(head, base) == []
