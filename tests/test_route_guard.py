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


_N = [0]


def _log(tmp_path):
    _N[0] += 1
    return tmp_path / f"seen-{_N[0]}.log"


def test_check_refusal_in_a_fake_world(monkeypatch, tmp_path):
    pin = {"commit": C1, "blobs": {"learn/a.py": "1"}}
    seal = {"manifest_sha256": "m"}
    entry = {"phase_scratch_route_pin": pin, "phase_scratch_tune_set": seal, "phase_scratch_tune": {"d": 1}}
    at_pin = {"phase_scratch_tune": {"d": 1}}
    history = [(C1, at_pin), (C2, entry)]
    _fake_git(monkeypatch, entry, at_pin, history, {"learn/a.py": "1"}, {C1})
    got, why = RG.check_refusal(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))
    assert why is None and got["phase_scratch_tune_set"] == seal
    assert RG.check(["learn/a.py"], fetch=False, seen_log=_log(tmp_path)) is not None

    _fake_git(monkeypatch, entry, at_pin, history, {"learn/a.py": "1"}, set())
    assert "not an ancestor" in RG.check_refusal(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))[1]

    _fake_git(monkeypatch, entry, at_pin, history, {"learn/a.py": "2"}, {C1})
    assert "not the pinned ones" in RG.check_refusal(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))[1]
    with pytest.raises(SystemExit):
        RG.check(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))

    moved = dict(entry, phase_scratch_tune_set={"manifest_sha256": "other"})
    _fake_git(monkeypatch, moved, at_pin, history + [("c9", moved)], {"learn/a.py": "1"}, {C1})
    assert "sealed ledger values changed" in RG.check_refusal(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))[1]

    changed_decl = dict(entry, phase_scratch_tune={"d": 2})
    _fake_git(monkeypatch, changed_decl, at_pin, history, {"learn/a.py": "1"}, {C1})
    assert "phase_scratch_tune" in RG.check_refusal(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))[1]

    unpinned = {k: v for k, v in entry.items() if k != "phase_scratch_route_pin"}
    _fake_git(monkeypatch, unpinned, at_pin, history, {"learn/a.py": "1"}, {C1})
    assert "holds no phase_scratch_route_pin" in RG.check_refusal(["learn/a.py"], fetch=False, seen_log=_log(tmp_path))[1]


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


def _git(repo, *a):
    import subprocess

    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "route")
    _git(repo, "config", "user.email", "fake@example.invalid")
    _git(repo, "config", "user.name", "fake")
    _git(repo, "config", "commit.gpgsign", "false")
    return repo


def _commit(repo, name, text):
    (repo / name).write_text(text)
    _git(repo, "add", name)
    _git(repo, "commit", "-q", "-m", name + " " + text)
    return _git(repo, "rev-parse", "HEAD")


def _anc(repo):
    import subprocess

    return lambda a, b: subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", a, b],
                                       capture_output=True).returncode == 0


def test_seen_log_is_append_only(tmp_path):
    log = tmp_path / "route3" / "seen-heads.log"
    assert RG.read_seen(log) == []
    RG.append_seen(C1, log, when="t1")
    RG.append_seen(C1, log, when="t2")                       # the same head twice: one line
    RG.append_seen(C2, log, when="t3")
    assert RG.read_seen(log) == [C1, C2]
    assert log.read_text().splitlines()[0] == C1 + " t1"
    assert RG.SEEN_LOG.parts[-3:] == ("fs", "route3", "seen-heads.log")


def test_an_amend_after_a_seen_head_refuses(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, "a.txt", "1")
    b = _commit(repo, "b.txt", "2")
    assert RG.rewrite_refusal([b], b, _anc(repo)) is None
    (repo / "b.txt").write_text("2 amended")
    _git(repo, "add", "b.txt")
    _git(repo, "commit", "-q", "--amend", "-m", "amended")
    head = _git(repo, "rev-parse", "HEAD")
    assert head != b and "rewritten" in RG.rewrite_refusal([b], head, _anc(repo))


def test_a_force_push_after_a_seen_head_refuses(tmp_path):
    repo = _repo(tmp_path)
    a = _commit(repo, "a.txt", "1")
    b = _commit(repo, "b.txt", "2")
    _git(repo, "reset", "-q", "--hard", a)                  # the tip moved back and on: what a force-push leaves
    c = _commit(repo, "c.txt", "3")
    assert "rewritten" in RG.rewrite_refusal([a, b], c, _anc(repo))
    assert RG.rewrite_refusal([a], c, _anc(repo)) is None


def test_merging_main_still_passes(tmp_path):
    repo = _repo(tmp_path)
    a = _commit(repo, "a.txt", "1")
    _git(repo, "branch", "main")
    b = _commit(repo, "b.txt", "2")                          # the route branch's head, seen
    _git(repo, "checkout", "-q", "main")
    _commit(repo, "m.txt", "main moved on")
    _git(repo, "checkout", "-q", "route")
    _git(repo, "merge", "-q", "--no-edit", "main")
    head = _git(repo, "rev-parse", "HEAD")
    assert head != b and RG.rewrite_refusal([a, b], head, _anc(repo)) is None
    d = _commit(repo, "d.txt", "4")
    assert RG.rewrite_refusal([a, b, head], d, _anc(repo)) is None


def test_pin_value_takes_the_blobs_from_the_commit_itself(monkeypatch):
    asked = []
    monkeypatch.setattr(RG, "resolve", lambda c: "f" * 40 if c == "fake" else None)
    monkeypatch.setattr(RG, "blobs_at", lambda ref, files: (asked.append(ref), {f: "s" for f in files})[1])
    v = RG.pin_value("fake", files=("learn/a.py",))
    assert v["commit"] == "f" * 40 and v["blobs"] == {"learn/a.py": "s"} and asked == ["f" * 40]
    assert "blobs_at" not in v
    with pytest.raises(SystemExit):
        RG.pin_value("missing")
