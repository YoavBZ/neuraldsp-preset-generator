"""Route 3's fine-tune, the training side (`learn/prior_tune.py`, `learn/tuned_run.py`, docs/prior-tune-plan.md; ledger
`preset-ladder` `phase_scratch_tune`): the PT codes in their declared order and the table guard, the stop rule and the
keep rule, the chosen checkpoint, the floors' pairing, the set rules (the forbidden bands, the fresh draw's band list,
the library's classes, GOAT by tuning, D2's EGDB sample and its marks rule), the crops and the seeded batches, the
schedule, the disk rule, the route-branch guards and seals, the file rule, the prior's refusals in tuned_run, the
copies held equal to their sources, and the declaration in the ledger. Pure: no numpy or torch at import (the light CI
runner); every key, band and file below is made up."""
import ast
import json
import pathlib
import subprocess
import sys

import pytest

from learn import prior_tune as P
from learn import tuned_run as T

REPO = pathlib.Path(__file__).resolve().parents[1]
LOUDAR_SRC = pathlib.Path("~/ndsp-presets/tools/loudar/src").expanduser()


def _entry():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    return next(t for t in doc["tests"] if t["test_id"] == P.LEDGER_ID)


def _fd(diff_mean, reading):
    return {"interval": {"mean": diff_mean, "lo90": diff_mean - 0.05, "hi90": diff_mean + 0.05}, "reading": reading}


# --- imports ------------------------------------------------------------------------------------------------------------

BLOCK = ("import sys\n"
         "class B:\n"
         "    def find_spec(self, name, path=None, target=None):\n"
         "        if name.split('.')[0] in ('numpy', 'torch', 'scipy', 'soundfile', 'omegaconf', 'hydra'):\n"
         "            raise ImportError('blocked: ' + name)\n"
         "sys.meta_path.insert(0, B())\n")


@pytest.mark.parametrize("how", ["module", "script"])
def test_imports_with_numpy_and_torch_blocked(how):
    """As `-m learn.prior_tune` and as `$LV learn/prior_tune.py` (learn/ on sys.path): both modules and their pure
    parts need neither numpy nor torch."""
    imp = ("from learn import prior_tune as P\nfrom learn import tuned_run as T\n" if how == "module" else
           "import prior_tune as P\nimport tuned_run as T\n")
    code = BLOCK + imp + ("P.table_guard()\n"
                          "assert P.CROP == 218624\n"
                          "assert P.stop_state([{'steps': 0, 'dev': [1.0, 1.0]}])['next'] == 1000\n"
                          "assert T.prior_refusal('released', None, {}, ['bks']) is None\n"
                          "assert 'numpy' not in sys.modules and 'torch' not in sys.modules\n"
                          "print('ok')\n")
    cwd = REPO if how == "module" else REPO / "learn"
    r = subprocess.run([sys.executable, "-c", code], cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "ok"


@pytest.mark.parametrize("name,allowed", [("prior_tune.py", {"loudar_run", "prior_probe", "route_guard"}),
                                          ("tuned_run.py", {"loudar_run", "prior_tune"})])
def test_top_level_imports_are_stdlib_and_the_two_modules(name, allowed):
    if not hasattr(sys, "stdlib_module_names"):                 # Python 3.10+
        pytest.skip("sys.stdlib_module_names needs Python 3.10")
    tree = ast.parse((REPO / "learn" / name).read_text())
    names = set()
    for node in tree.body:
        nodes = [node] + (list(ast.walk(node)) if isinstance(node, ast.Try) else [])
        for n in nodes:
            if isinstance(n, ast.Import):
                names |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                names |= {a.name for a in n.names} if n.module == "learn" else {n.module.split(".")[0]}
    names.discard("__future__")
    assert names - set(sys.stdlib_module_names) <= allowed | {"learn"}, names


@pytest.mark.parametrize("name", ["prior_tune.py", "tuned_run.py", "tune_devrow.py", "route_guard.py"])
def test_no_multi_line_f_strings(name):
    """Older Pythons reject an f-string that spans lines: every f-string literal opens and closes on one line
    (adjacent literals on several lines are fine)."""
    import io
    import tokenize

    toks = list(tokenize.generate_tokens(io.StringIO((REPO / "learn" / name).read_text()).readline))
    bad, opened = [], []
    for t in toks:
        if t.type == tokenize.STRING:
            prefix = t.string[:t.string.index(t.string.lstrip("rRbBuUfF")[0])].lower()
            if "f" in prefix and t.start[0] != t.end[0]:
                bad.append(t.start[0])
        elif tokenize.tok_name.get(t.type) == "FSTRING_START":          # Python 3.12+
            opened.append(t.start[0])
        elif tokenize.tok_name.get(t.type) == "FSTRING_END":
            start = opened.pop()
            if start != t.end[0]:
                bad.append(start)
    assert not bad, bad


# --- the PT table ---------------------------------------------------------------------------------------------------------

def test_table_guard_and_order():
    P.table_guard()
    assert P.PT_CODES == ("PT-anomaly", "PT-worse", "PT-flat", "PT-go")


def test_pt_code_first_that_holds():
    good = {1000: _fd(-0.2, "better"), 4000: _fd(-0.1, "undecided")}
    flat = {1000: _fd(-0.03, "matches"), 4000: _fd(0.02, "undecided")}
    assert P.pt_code(["a pin"], good, "worse")["code"] == "PT-anomaly"
    assert P.pt_code([], good, "worse")["code"] == "PT-worse"
    assert P.pt_code([], flat, None)["code"] == "PT-flat"
    assert P.pt_code([], flat, "matches")["code"] == "PT-flat"
    r = P.pt_code([], good, None)
    assert r["code"] is None and r["chosen"] == 1000          # the dev row runs first
    for dd in ("better", "matches", "undecided"):
        assert P.pt_code([], good, dd)["code"] == "PT-go"
    assert P.pt_code([], {}, None)["code"] == "PT-flat"


def test_every_code_reachable_exactly_once_over_the_inputs():
    seen = set()
    for anomaly in ([], ["x"]):
        for diffs in ({1000: _fd(-0.2, "better")}, {1000: _fd(0.0, "undecided")}, {}):
            for dd in (None, "better", "matches", "undecided", "worse"):
                c = P.pt_code(anomaly, diffs, dd)["code"]
                assert c in P.PT_CODES + (None,)
                seen.add(c)
    assert seen == set(P.PT_CODES) | {None}


# --- the stop rule and the keep rule ---------------------------------------------------------------------------------------

def _rec(steps, base, n=12):
    return {"steps": steps, "dev": [base + 0.001 * ((i * 7) % 5) for i in range(n)]}


def test_stop_rule_trains_while_the_loss_falls():
    recs = [_rec(0, 1.0), _rec(1000, 0.9), _rec(2000, 0.8)]
    st = P.stop_state(recs)
    assert not st["stop"] and st["next"] == 4000
    assert [r["steps"] for r in st["reads"]] == [1000, 2000] and all(r["falls"] for r in st["reads"])


def test_stop_rule_stops_at_the_first_doubling_that_does_not_fall():
    recs = [_rec(0, 1.0), _rec(1000, 0.9), _rec(2000, 0.9), _rec(4000, 0.5)]
    st = P.stop_state(recs)
    assert st["stop"] and st["next"] is None
    assert st["reads"][-1]["steps"] == 2000                    # stopped there; 4000 never read
    rising = [_rec(0, 1.0), _rec(1000, 1.1)]
    assert P.stop_state(rising)["stop"]


def test_stop_rule_pairs_per_segment_noise_does_not_fall():
    a = {"steps": 0, "dev": [1.0, 2.0, 3.0, 4.0]}
    b = {"steps": 1000, "dev": [1.1, 1.8, 3.1, 3.9]}           # mean change -0.025, interval spans zero
    assert P.stop_state([a, b])["stop"]


def test_stop_rule_refuses_bad_records():
    with pytest.raises(SystemExit):
        P.stop_state([_rec(1000, 1.0)])                       # no released prior first
    with pytest.raises(SystemExit):
        P.stop_state([_rec(0, 1.0), _rec(3000, 0.9)])         # off the schedule
    with pytest.raises(SystemExit):
        P.stop_state([_rec(0, 1.0, n=4), _rec(1000, 0.9, n=5)])   # the segments do not pair


def test_schedule():
    assert P.checkpoints_to(17000) == [1000, 2000, 4000, 8000, 16000]
    assert P.checkpoint_after(0) == 1000 and P.checkpoint_after(4000) == 8000


def test_keep_rule_lowest_and_last():
    recs = [_rec(0, 0.5), _rec(1000, 0.9), _rec(2000, 0.7), _rec(4000, 0.8)]
    assert P.kept(recs) == [2000, 4000]                       # step 0 is never kept
    assert P.kept([_rec(0, 1.0), _rec(1000, 0.9), _rec(2000, 0.8)]) == [2000]
    tie = [_rec(0, 1.0), _rec(1000, 0.7), _rec(2000, 0.7), _rec(4000, 0.9)]
    assert P.kept(tie) == [1000, 4000]                        # ties to fewer steps
    assert P.kept([_rec(0, 1.0)]) == []
    assert len(P.retained(recs)) <= 2 < P.MAX_EMA_CKPTS


def test_chosen_checkpoint():
    assert P.chosen({1000: _fd(-0.2, "better"), 4000: _fd(-0.24, "better")}) == 1000   # within 0.05: fewer steps
    assert P.chosen({1000: _fd(-0.12, "better"), 4000: _fd(-0.3, "better")}) == 4000
    assert P.chosen({1000: _fd(-0.15, "better"), 4000: _fd(-0.4, "undecided")}) == 1000  # better ones first
    assert P.chosen({1000: _fd(0.1, "undecided"), 4000: _fd(0.0, "undecided")}) == 4000
    assert P.chosen({}) is None


# --- the floors ---------------------------------------------------------------------------------------------------------

def test_floor_rows_and_the_paired_difference():
    import math

    parts = {"fake-a__1": "c1", "fake-a__2": "c1", "fake-b__1": "c2", "fake-c__1": "c3", "fake-d__1": "c4"}
    rel = {k: {"0": 0.5, "1": 0.7} for k in parts}
    ck = {k: {"0": 0.4, "1": 0.55} for k in parts}
    ck["fake-d__1"] = {"0": 0.4}                              # a missing slot: refused, left out
    r, c = P.floor_rows(rel, parts), P.floor_rows(ck, parts)
    assert set(c) == set(parts) - {"fake-d__1"}
    assert r["fake-a__1"] == pytest.approx((math.log(0.5) + math.log(0.7)) / 2)
    d = P.floor_difference(c, r, parts)
    assert d["parts"] == 4 and d["interval"]["clusters"] == 3 and d["refused"] == [P.tag("fake-d__1")]
    assert sorted(d["interval"]["per_cluster"]) == sorted(P.tag(c) for c in ("c1", "c2", "c3"))   # tags, never names
    assert d["interval"]["mean"] < 0
    assert P.floor_rows({"fake-a__1": {"0": 0.0, "1": 0.5}}, {"fake-a__1": "c"}) == {}


def test_projection_is_the_declared_range():
    pr = P.projected({"mean": -0.2, "lo90": -0.3, "hi90": -0.1})
    assert pr["at_0.23"]["mean"] == pytest.approx(-0.046) and pr["at_0.44"]["lo90"] == pytest.approx(-0.132)
    assert P.projected(None) is None


def test_paired_reading_labels():
    assert P.paired_reading({"mean": -0.15, "lo90": -0.25, "hi90": -0.05})["reading"] == "better"
    assert P.paired_reading({"mean": -0.05, "lo90": -0.15, "hi90": -0.01})["reading"] == "matches"
    assert P.paired_reading({"mean": 0.15, "lo90": 0.05, "hi90": 0.25})["reading"] == "worse"
    assert P.paired_reading({"mean": 0.07, "lo90": -0.1, "hi90": 0.2})["reading"] == "undecided"
    assert P.paired_reading({"mean": None, "lo90": 0, "hi90": 0}) is None


def test_copies_equal_their_sources():
    from learn import pipeline_fix as PF
    from learn import scratch_notes as SN

    assert P.T_95 == PF.T_95
    for m in (-0.3, -0.12, -0.08, -0.02, 0.03, 0.08, 0.12, 0.3):
        for h in (0.01, 0.05, 0.11, 0.3):
            iv = {"mean": m, "lo90": m - h, "hi90": m + h}
            assert P.paired_reading(iv) == SN.paired_reading(iv)
    rows = [("c1", "p1", 0.1), ("c1", "p2", -0.3), ("c2", "p3", 0.2), ("c3", "p4", -0.05), ("c3", "p4", 0.01)]
    a, b = P.clustered(rows), PF.clustered(rows)
    for k in ("mean", "lo90", "hi90", "clusters", "parts"):
        assert a[k] == pytest.approx(b[k])


def test_band_lists_equal_their_sources():
    from learn import capture_labels as CL
    from learn import cc_pool as CC

    assert set(P.HELD_BANDS) == set(CL.HELD_BANDS)
    assert set(P.POOL_BANDS) == set(CC.released_bands())
    assert set(P.POOL_SPENT) == set(CC.TEST_SPENT)
    assert P.LEFT_OUT_BANDS == ("Silent Waves", "Drowning")


# --- the sets --------------------------------------------------------------------------------------------------------------

def test_revision_2_band_classes():
    assert (len(P.METAL_BANDS), len(P.NEVER_MOVED), len(P.SMALL_BANDS)) == (5, 4, 7)
    assert not (set(P.METAL_BANDS) & set(P.NEVER_MOVED) or set(P.METAL_BANDS) & set(P.SMALL_BANDS)
                or set(P.NEVER_MOVED) & set(P.SMALL_BANDS))
    assert P.band_class("Eggy") == "never-moved" and P.band_class("Renesans") == "metal"
    assert P.band_class("Dark Ride") == "small" and P.band_class("Made Up Band") is None


def test_fresh_draw_band_list_is_required():
    for bad in (None, {}, {"bands": []}, {"bands": "x"}, {"bands": [""]}, {"bands": [3]}):
        with pytest.raises(SystemExit):
            P.fresh_bands(bad)
    got = P.fresh_bands({"bands": ["Made Up A"], "parts": [{"band": "Made Up B"}, {"x": 1}]})
    assert got == ["Made Up A", "Made Up B"]


def test_forbidden_bands_cover_fresh_dev_sealed_pool_metal():
    f = P.forbidden_bands(["Made Up Fresh"])
    for b in ("made up fresh", "BKS", "The Laminar Flow", "The Maybe Next Years", "Atlantis Bound", "Forkupines",
              "Fytakyte", "Silent Waves", "Hollow Ground", "Blue Manic"):
        assert P.band_key(b) in f, b
    assert P.band_key("  made   UP fresh ") in f                 # case and spacing do not hide a band
    assert P.band_key("Eggy") not in f and P.band_key("EGDB") not in f and P.band_key("GOAT") not in f


def test_library_reasons():
    f = P.forbidden_bands(["Made Up Fresh"])
    keep = {"lib/fake-1": "keep", "lib/fake-2": "heavy"}
    assert P.library_reasons({"band": "Eggy", "di": "lib/fake-1"}, [], f, keep) == []
    assert P.library_reasons({"band": "Eggy", "di": "lib/fake-2"}, [], f, keep) == ["no scope keep"]
    assert P.library_reasons({"band": "Eggy", "di": "lib/fake-3"}, [], f, keep) == ["no scope keep"]
    r = P.library_reasons({"band": "Renesans", "di": "lib/fake-1"}, ["held band"], f, keep)
    assert r[:3] == ["held band", "catalogue-metal", "forbidden band"]
    assert "forbidden band" in P.library_reasons({"band": "Made Up Fresh", "di": "lib/fake-1"}, [], f, keep)


def test_fresh_scope_answers_are_optional():
    assert P.fresh_scope({"bands": ["x"]}) == {}
    assert P.fresh_scope({"scope": {"lib/fake-1": "keep", 3: "keep", "lib/fake-2": None}}) == {"lib/fake-1": "keep"}


def test_manifest_refusal():
    f = P.forbidden_bands(["Made Up Fresh"])
    rows = [{"id": "a", "band": "Eggy", "source": "library"}, {"id": "b", "band": "Made Up Fresh", "source": "library"},
            {"id": "c", "band": "EGDB", "source": "egdb"}, {"id": "d", "band": "Eggy", "source": "egfxset"}]
    assert P.manifest_refusal(rows, f) == ["b", "c", "d"]          # EGDB is out of run 1


def test_goat_by_tuning_and_the_probe_exclusions():
    items = {"item_5": {"tuning": "standard"}, "item_a": {"tuning": "standard"}, "item_b": {"tuning": "dropd"},
             "item_c": {"tuning": "downtuned"}, "item_d": {"tuning": "othertunings"},
             "item_e": {"tuning": "standard", "out": "no window"},
             "item_f": {"tuning": "standard", "out": "DI near full scale"},
             "item_g": {"tuning": "standard", "out": "no clean/crunch render"}, "item_h": {"tuning": "standard"}}
    keep, why = P.goat_keep(items, {"item_h"})
    assert keep == ["item_a", "item_b", "item_g"]
    assert why == {"item_5": "ruled out", "item_c": "tuning downtuned", "item_d": "tuning othertunings",
                   "item_e": "5C: no screened window", "item_f": "5C: DI near full scale", "item_h": "draw item"}


def test_goat_sections_rule():
    rows = [{"start_s": 0.0, "passes_activity": True}, {"start_s": 5.0, "passes_activity": True},
            {"start_s": 10.0, "passes_activity": True, "flags": ["hum"]},
            {"start_s": 15.0, "passes_activity": True, "clip_runs": 1}, {"start_s": 20.0, "passes_activity": True},
            {"start_s": 25.0, "passes_activity": True}, {"start_s": 30.0, "passes_activity": False}]
    assert P.goat_sections(rows) == [5.0, 20.0]
    assert P.disjoint_starts([0, 5, 10, 12, 20]) == [0.0, 10.0, 20.0]


def test_egdb_sample_holds_the_lowest():
    pitch = {f"fake{i:03d}.wav": 80.0 + i for i in range(60)}
    pitch["fake-none.wav"] = None
    s = P.egdb_sample(pitch)
    assert len(s) == P.EGDB_CARDS and s == sorted(s)
    assert {f"fake{i:03d}.wav" for i in range(P.EGDB_LOWEST)} <= set(s)
    assert P.egdb_sample(pitch) == s                            # seeded
    assert len(P.egdb_sample({"a": 1.0, "b": None})) == 2


def test_egdb_marks_rule():
    sample = ["f1", "f2", "f3", "f4"]
    r = P.egdb_rule(sample, {"f1": "keep", "f2": "heavy", "f3": "keep", "f4": "unsure"})
    assert r["dropped"] == ["f2", "f4"] and r["marks"] == 2 and not r["to_user"] and not r["unanswered"]
    r = P.egdb_rule(sample, {"f1": "processed", "f2": "heavy", "f3": "unsure"})
    assert r["to_user"] and r["unanswered"] == ["f4"]


# --- crops, batches, schedule, disk --------------------------------------------------------------------------------------

def test_crop_offsets():
    assert P.crop_offsets(P.SEC_N, 4) == [0, 87125, 174251, 261376]
    assert P.crop_offsets(P.PART_N, 3)[-1] == P.PART_N - P.CROP
    assert P.crop_offsets(P.CROP, 1) == [0]
    with pytest.raises(SystemExit):
        P.crop_offsets(P.CROP - 1, 2)


def test_batches_are_seeded_and_follow_the_mix():
    groups = {"library": {"d1": [0, 1], "d2": [2]}, "egdb": {"d3": [3, 4]}, "goat": {"d4": [5, 6, 7]}}
    a = [P.batch_picks(s, groups) for s in range(300)]
    assert a == [P.batch_picks(s, groups) for s in range(300)]  # a resume draws the same batches
    assert all(len(b) == P.BATCH for b in a)
    flat = [i for b in a for i in b]
    assert set(flat) == {0, 1, 2, 5, 6, 7}                      # EGDB is out of run 1: never drawn
    only = [i for s in range(100) for i in P.batch_picks(s, groups, mix={"library": 0, "egdb": 1, "goat": 0})]
    assert set(only) <= {3, 4}
    lib = sum(i in (0, 1, 2) for i in flat) / len(flat)
    assert 0.42 < lib < 0.58                                    # GOAT_SHARE 0.5, by source first
    with pytest.raises(SystemExit):
        P.batch_picks(0, {}, mix=P.MIX)


def test_groups_and_val_sets():
    crops = [{"i": 0, "source": "library", "di_tag": "t1", "section": "s1", "k": 0},
             {"i": 1, "source": "library", "di_tag": "t1", "section": "s1", "k": 1},
             {"i": 2, "source": "goat", "di_tag": "t2", "section": "s2", "k": 0},
             {"i": 3, "source": "val", "val": "dev", "di_tag": "c1", "section": "v1", "k": 0},
             {"i": 4, "source": "val", "val": "goat", "di_tag": "c2", "section": "v2", "k": 0}]
    assert P.groups_of(crops) == {"library": {"t1": [0, 1]}, "goat": {"t2": [2]}}
    assert P.val_sets(crops, {"val_train": [["s1", 1]]}) == {"dev": [3], "goat": [4], "train": [1]}


def test_egdb_out_of_run_1():
    assert set(P.MIX) == {"library", "goat"} and P.SOURCES == ("goat", "library")
    assert P.MIX["goat"] == P.GOAT_SHARE == 0.5 and abs(sum(P.MIX.values()) - 1) < 1e-12
    f = P.forbidden_bands([])
    assert P.manifest_refusal([{"id": "e", "band": "EGDB", "source": "egdb"}], f) == ["e"]
    assert "GOAT replay share" in " ".join(P.LEVERS) and "egdb_out" in P.EGDB_STATUS
    e = _entry()
    assert "phase_scratch_tune_egdb_out" in e and e["phase_scratch_tune_egdb_out"]["goat_share"] == P.GOAT_SHARE
    assert list(e).index("phase_scratch_tune_egdb_out") > list(e).index("phase_scratch_route_pin")


def test_learning_rate_schedule():
    assert P.lr_at(0) == pytest.approx(P.LR_PEAK / P.WARMUP)
    assert P.lr_at(P.WARMUP - 1) == pytest.approx(P.LR_PEAK)
    assert P.lr_at(10 ** 6) == pytest.approx(3e-5)


def test_disk_rule():
    assert P.disk_refusal(40.0, 1.4) is None
    assert "DISK GUARD" in P.disk_refusal(32.0, 1.4)
    assert P.MAX_EMA_CKPTS * P.CK_GB + P.RESUME_GB < 2.2      # the plan's under 2.2 GB, less the cache


def test_seeds_stay_apart():
    assert P.SEED > PP_SEED_TOP()
    s = {P.derive_seed("train", i) for i in range(2000)} | {P.derive_seed("val", "dev", i, j) for i in range(50)
                                                             for j in range(4)}
    assert len(s) == 2200 and max(s) < 2 ** 63


def PP_SEED_TOP():
    return P.PP.SEED + 300


def test_hps_f0_finds_the_fundamental():
    freqs = [i * 10.0 for i in range(400)]
    power = [0.0] * 400
    for h in (1, 2, 3, 4):
        power[11 * h] = 1.0 / h                                 # 110 Hz and its harmonics
    assert P.hps_f0(power, freqs) == 110.0
    assert P.percentile([5, 1, 3, 2, 4], 50) == 3 and P.percentile([], 10) is None


# --- the guards ---------------------------------------------------------------------------------------------------------

def test_route_branch_constant():
    assert P.ROUTE_BRANCH == "route3-loudar" and P.ROUTE_REF == "origin/route3-loudar"


def test_keys_refusal_against_the_route_branch():
    decl = {P.KEY: {"declared": "x"}}
    assert "push the declaration" in P.keys_refusal(decl, {})
    assert P.keys_refusal(decl, dict(decl)) is None
    assert "differ" in P.keys_refusal(decl, dict(decl, phase_scratch_tune_set={"manifest_sha256": "a"}))
    assert P.keys_refusal(dict(decl, phase_other=1), dict(decl)) is None


def test_seals():
    e = {P.KEY_SET: {"manifest_sha256": "a" * 64, "fresh_draw_sha256": "b" * 64}}
    assert P.seal_refusal(e, P.KEY_SET, {"manifest_sha256": "a" * 64, "fresh_draw_sha256": "b" * 64}) is None
    assert "differs" in P.seal_refusal(e, P.KEY_SET, {"manifest_sha256": "c" * 64})
    assert "push the seal" in P.seal_refusal({}, P.KEY_KEPT, {})
    e = {P.KEY_KEPT: {"checkpoints": {"2000": {"sha256": "d" * 64}, "4000": {"sha256": "e" * 64}}}}
    assert P.kept_shas(e) == {2000: "d" * 64, 4000: "e" * 64}


def test_file_rule_allows_weights_only_under_ck(tmp_path):
    home = str(tmp_path)
    tune = str(tmp_path / "pf" / "fs" / "tune")
    ck = tune + "/ck"
    args = (home, (tune,), tune, str(tmp_path / "models"), str(tmp_path / "pf"), ck)
    assert P.tune_event_class(ck + "/ema-1000.pt", "wb", None, *args) is None
    assert P.tune_event_class(tune + "/cache/latents-000.npy", "wb", None, *args) is None
    assert P.tune_event_class(tune + "/ema.pt", "wb", None, *args) == "weights-write"
    assert P.tune_event_class(home + "/elsewhere/x.json", "w", None, *args) == "write-outside"
    assert P.tune_event_class(home + "/pf/other/x.wav", "r", None, *args) == "read-outside"


def test_tune_files_refusal():
    ok = ["inventory.json", "cache/latents-000.npy", "cache/cache.json", "ck/ema-1000.pt", "ck/resume.pt",
          "screen-ld/ck-1000/s0/fake.npy", "scope/page.html", "scope/aac-cache/x.m4a", "logs/train-1.log",
          "logs/pids.txt", "floors/released/abc.json", "dev-row/rt/fake.npy"]
    bad = ["ema-1000.pt", "cache/x.pt", "x.npy", "floors/x.npy", "logs/x.npy", "dev-row/x.npy"]
    assert P.tune_files_refusal(ok + bad) == sorted(bad)


def test_guarded_files_exist():
    for f in P.GUARDED_FILES + P.RENDER_FILES:
        assert (REPO / f).is_file(), f


# --- tuned_run (T5) ----------------------------------------------------------------------------------------------------

def test_prior_refusal():
    e = {P.KEY_KEPT: {"checkpoints": {"2000": {"sha256": "d" * 64}}}, P.KEY_MODEL: {"sha256": "m" * 64}}
    assert T.prior_refusal("released", None, {}, ["bks", "made-up-fresh"]) is None
    assert T.prior_refusal("/x/ema-2000.pt", "d" * 64, e, ["bks", "panel"]) is None
    assert "dev sets only" in T.prior_refusal("/x/ema-2000.pt", "d" * 64, e, ["bks", "made-up-fresh"])
    assert T.prior_refusal("/x/ema-4000.pt", "m" * 64, e, ["made-up-fresh"]) is None
    assert "sealed neither" in T.prior_refusal("/x/ema-8000.pt", "z" * 64, e, ["bks"])
    assert "--prior-sha" in T.prior_refusal("/x/ema-2000.pt", None, e, ["bks"])


def test_tuned_globals_and_sampler_pins():
    assert T.tuned_globals_refusal(["torch._utils._rebuild_tensor_v2", "collections.OrderedDict"]) is None
    assert "not torch's own" in T.tuned_globals_refusal(["torch.FloatStorage", "builtins.eval"])
    assert T.sampler_refusals(dict(T.SAMPLER_FILES)) == []
    assert len(T.sampler_refusals({})) == len(T.SAMPLER_FILES)


def test_sampler_pins_are_the_stored_run_records():
    """The pins equal the LOUDAR files on disk where they exist (skipped on CI)."""
    if not LOUDAR_SRC.is_dir():
        pytest.skip("no LOUDAR checkout here")
    from learn import loudar_run as LR

    got = {f: LR.file_sha(LOUDAR_SRC / f) for f in T.SAMPLER_FILES}
    assert T.sampler_refusals(got) == []
    for f in ("diff_params/diffusion_latent.py", "networks/dit.py", "networks/transformer.py"):
        assert T.SAMPLER_FILES[f] == P.PP.LOUDAR_FILES[f]


def test_check_clips_and_verdict():
    parts = {"bks__fake-2": {}, "bks__fake-1": {}, "panel__fake-0": {}, "bks__fake-3": {}}
    assert T.check_keys(parts) == ["bks__fake-1", "bks__fake-2"]
    assert T.check_verdict([{"equal": True}, {"equal": True}])
    assert not T.check_verdict([{"equal": True}, {"equal": False}]) and not T.check_verdict([])


# --- the declaration ----------------------------------------------------------------------------------------------------

def test_declared_in_the_ledger():
    e = _entry()
    d = e[P.KEY]
    assert d["plan"].startswith(P.PLAN)
    assert [c for c, _ in d["codes"]["PT_TABLE"]] == list(P.PT_CODES)
    assert d["route_branch"] == P.ROUTE_BRANCH
    assert d["seed"] == P.SEED
    assert d["later_keys"] == [P.KEY_SET, P.KEY_KEPT, P.KEY_MODEL, P.KEY_OUTCOME]
    assert d["training"]["lr"] == P.LR_PEAK and d["training"]["warmup"] == P.WARMUP
    assert d["training"]["ema_rate"] == P.EMA_RATE and d["training"]["crop"] == P.CROP
    assert d["sets"]["fresh_draw"] == "PF/" + P.FRESH_DRAW_SUB
    keys0 = list(e)
    for k in (P.KEY_SET, P.KEY_KEPT, P.KEY_MODEL, P.KEY_OUTCOME):   # a seal, once pushed, follows the declaration
        assert k not in e or keys0.index(k) > keys0.index(P.KEY)
    if P.KEY_SET in e:                                           # in the exact form `set` prints
        assert set(e[P.KEY_SET]) == set(P.set_seal_value("a", "b", "c"))
    keys = list(e)
    assert keys.index(P.KEY) > keys.index("phase_scratch_prior_probe_outcome")   # appended


def test_plan_doc_names_the_codes_and_the_branch():
    text = (REPO / P.PLAN).read_text()
    for c in P.PT_CODES:
        assert c in text
    assert P.ROUTE_BRANCH in text and "phase_scratch_tune" in text


# --- T6: the dev row mirrors the stored ld-stem row exactly ---------------------------------------------------------------

DK1 = "bks__fake-set__Fake_Song__01_FakeDI.wav@10.0#02_FakeAmp.wav|ac20"
DK2 = "bks__fake-set__Fake_Song__01_FakeDI.wav@20.0#02_FakeAmp.wav|pr12"
DKG = "goat__fake-item|sw50r"


def _dev_world(monkeypatch, tmp_path):
    """A fake world for scratch_loudar's ld-stem commands and tune_devrow's: the same draw, C3r state, references,
    lists and renderer; the shared steps record their arguments; every guard is a recorder."""
    np = pytest.importorskip("numpy")
    from learn import cc_build as CB
    from learn import full_controls_c1b as C
    from learn import note_replay as NR
    from learn import pipeline_fix as PF
    from learn import scratch_codec as SC
    from learn import scratch_loudar as SL
    from learn import scratch_search as S
    from learn import tune_devrow as TD

    parts = [{"pkey": k, "set": s, "unit": k[:12], "amp": "ac20", "cluster": s + "|" + k[:20], "lag": 7,
              "search": "A", "held": "B", "cen": {"settings": {}, "select": {}}, "start_ref": {"true": {"xlnoG": 0.5}}}
             for k, s in ((DK1, "bks"), (DK2, "bks"), (DKG, "goat"))]
    draw = {"parts": parts, "c3r_sha256": "c3r"}
    stem = {k: np.full(16, 0.1 + i, np.float32) for i, k in enumerate((DK1, DK2))}
    tuned = {k: np.full(16, 0.7 + i, np.float32) for i, k in enumerate((DK1, DK2))}
    sb = {"names": {"ld-stem": {k: {"sha256": S.npy_sha(v)} for k, v in stem.items()}}}
    tb = {"names": {TD.NAME: {k: {"sha256": S.npy_sha(v)} for k, v in tuned.items()}}}
    loud = tmp_path / "loudar"
    monkeypatch.setattr(SL, "loudar_dir", lambda: loud)
    PF.save(SL.build_path(), sb)
    PF.save(TD.build_path(str(tmp_path / "data")), tb)
    dp = tmp_path / "draw.json"
    PF.save(dp, draw)
    monkeypatch.setattr(S, "draw_path", lambda: dp)
    calls = {k: [] for k in ("start", "search", "answers", "score", "guards", "disk", "slots", "control", "blank")}
    sd = object()
    lists = {"mic": ["fake"]}
    m = {"main": True}
    monkeypatch.setattr(SL, "require_loudar", lambda *a: m)
    monkeypatch.setattr(SL, "build_for", lambda m_, name: sb)
    monkeypatch.setattr(SL, "require_slots", lambda: calls["slots"].append(1))
    monkeypatch.setattr(SL, "require_control", lambda: calls["control"].append(1))
    monkeypatch.setattr(SL, "load_dry", lambda name, pk, build: (stem[pk], S.npy_sha(stem[pk])))
    monkeypatch.setattr(SL, "require_answers", lambda m_, name: json.loads(SL.answers_path(name).read_text()))
    monkeypatch.setattr(TD, "require_dev", lambda data_dir, *seals: ({"route": True}, m, 2000))
    monkeypatch.setattr(TD, "require_build", lambda m_, data_dir: tb)
    monkeypatch.setattr(TD, "load_dry", lambda pk, build, data_dir: (tuned[pk], S.npy_sha(tuned[pk])))
    monkeypatch.setattr(TD, "require_answers", lambda m_, data_dir: json.loads(TD.answers_path(data_dir).read_text()))
    monkeypatch.setattr(S, "require_draw", lambda: draw)
    monkeypatch.setattr(NR, "Stored", lambda: sd)
    monkeypatch.setattr(SC, "render_guards", lambda d, s: calls["guards"].append((d is draw, s is sd)))
    monkeypatch.setattr(SC, "disk_guard", lambda: calls["disk"].append(1))
    monkeypatch.setattr(C, "mic_lists", lambda: lists)

    def blank(sd_, p, ref):
        calls["blank"].append((sd_ is sd, p["pkey"], ref))
        return np.full(16, 0.5)
    monkeypatch.setattr(S, "load_ref_blank", blank)

    def start_value(p, name, x32, ref_blank, new_renderer, path, dry_sha):
        calls["start"].append({"p": p, "name": name, "x": S.npy_sha(x32), "blank": float(np.sum(ref_blank)),
                               "renderer": new_renderer is CB.new_renderer, "path": path, "dry_sha": dry_sha})
        PF.save(path, {"dry_sha256": dry_sha, "value": 0.25})
        return 0.25, 2

    def short_search(p, name, x32, sha, ref_blank, new_renderer, lists_, start_ref, budget=SC.BUDGET):
        calls["search"].append({"p": p, "name": name, "x": S.npy_sha(x32), "sha": sha,
                                "blank": float(np.sum(ref_blank)), "renderer": new_renderer is CB.new_renderer,
                                "lists": lists_ is lists, "start_ref": start_ref, "budget": budget})
        return {"part": p["pkey"], "dry": name, "dry_sha256": sha, "renders": 51}

    def short_answers(parts_, recs, shas, search_sha):
        calls["answers"].append({"parts": parts_, "recs": {k: dict(v) for k, v in recs.items()},
                                 "shas": dict(shas), "search_sha": {k: search_sha(k) for k in recs}})
        return {k: {"answer": {"a": 1.0}, "select": {}, "borrowed": []} for k in recs}, {}, False

    def score(p, a, ans_parts, row, answers_sha, sd_, new_renderer):
        calls["score"].append({"p": p, "a": a, "ans_parts": ans_parts, "row": row, "answers_sha": answers_sha,
                               "sd": sd_ is sd, "renderer": new_renderer is CB.new_renderer})
        return {"scoring_control_ok": True, "held": {"cen": 1.0}, "answers_sha256": answers_sha}, 4
    monkeypatch.setattr(SC, "start_value", start_value)
    monkeypatch.setattr(SC, "short_search", short_search)
    monkeypatch.setattr(SC, "short_answers", short_answers)
    monkeypatch.setattr(S, "score_row_part", score)
    return {"calls": calls, "draw": draw, "stem": stem, "tuned": tuned, "SL": SL, "TD": TD, "S": S}


def _dargs(tmp_path, **kw):
    import argparse

    base = {"name": "ld-stem", "shard": (0, 1), "first": None, "rerun": False, "data_dir": str(tmp_path / "data")}
    return argparse.Namespace(**dict(base, **kw))


def _taken(w):
    out = {k: list(v) for k, v in w["calls"].items()}
    for v in w["calls"].values():
        v.clear()
    return out


def _drop(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def test_the_dev_row_mirrors_the_ld_stem_row_exactly(monkeypatch, tmp_path):
    """T6: start, search, answers and score hand the shared steps the same arguments as scratch_loudar's commands do
    for ld-stem, with the same guards in the same numbers; only the dry guitar, its sha256, the name, the ledger line
    and the paths differ."""
    w = _dev_world(monkeypatch, tmp_path)
    SL, TD, S = w["SL"], w["TD"], w["S"]
    a = _dargs(tmp_path)
    SL.cmd_start(a)
    theirs = _taken(w)
    TD.cmd_start(a)
    mine = _taken(w)
    assert len(mine["start"]) == len(theirs["start"]) == 2                 # the two BKS parts; GOAT is not built
    for x, y in zip(mine["start"], theirs["start"]):
        assert _drop(x, "name", "x", "dry_sha", "path") == _drop(y, "name", "x", "dry_sha", "path")
        assert x["name"] == TD.NAME and y["name"] == "ld-stem"
        assert x["x"] == x["dry_sha"] == S.npy_sha(w["tuned"][x["p"]["pkey"]])
        assert x["path"] == TD.start_path(x["p"]["pkey"], a.data_dir)
    for k in ("guards", "disk", "slots", "control", "blank"):
        assert mine[k] == theirs[k], k

    SL.cmd_search(a)
    theirs = _taken(w)
    TD.cmd_search(a)
    mine = _taken(w)
    assert len(mine["search"]) == len(theirs["search"]) == 2
    for x, y in zip(mine["search"], theirs["search"]):
        assert _drop(x, "name", "x", "sha") == _drop(y, "name", "x", "sha")
        assert x["x"] == x["sha"] == S.npy_sha(w["tuned"][x["p"]["pkey"]]) and x["name"] == TD.NAME
    for k in ("guards", "disk", "slots", "control", "blank"):
        assert mine[k] == theirs[k], k
    assert mine["control"] == [1]                                           # the stored control holds the path
    rec = json.loads(TD.search_path(DK1, a.data_dir).read_text())
    assert rec["ledger"] == "preset-ladder " + TD.KEY_DEV

    SL.cmd_answers(a)
    theirs = _taken(w)
    TD.cmd_answers(a)
    mine = _taken(w)
    x, y = mine["answers"][0], theirs["answers"][0]
    assert x["parts"] == y["parts"] and sorted(x["recs"]) == sorted(y["recs"])
    for k in x["recs"]:
        assert _drop(x["recs"][k], "dry", "dry_sha256", "ledger") == _drop(y["recs"][k], "dry", "dry_sha256",
                                                                           "ledger")
        assert x["shas"][k] == S.npy_sha(w["tuned"][k]) and y["shas"][k] == S.npy_sha(w["stem"][k])
    ans = json.loads(TD.answers_path(a.data_dir).read_text())
    ref = json.loads(SL.answers_path("ld-stem").read_text())
    skip = ("row", "dry", "build_sha256", "time", "plan")
    assert _drop(ans, *skip) == _drop(ref, *skip)
    assert ans["dry"] == TD.NAME and ans["ref"] == "xlnoG@-3"

    SL.cmd_score(a)
    theirs = _taken(w)
    TD.cmd_score(a)
    mine = _taken(w)
    assert len(mine["score"]) == len(theirs["score"]) == 2
    for x, y in zip(mine["score"], theirs["score"]):
        assert _drop(x, "row", "answers_sha") == _drop(y, "row", "answers_sha")
        assert x["row"] == TD.ROW and x["answers_sha"] == S.file_sha(TD.answers_path(a.data_dir))
    for k in ("guards", "disk", "slots"):
        assert mine[k] == theirs[k], k


def test_dev_row_pure_rules():
    from learn import tune_devrow as TD

    draw = {"parts": [{"pkey": "panel__z", "set": "panel"}, {"pkey": "goat__x", "set": "goat"},
                      {"pkey": "bks__y", "set": "bks"}]}
    assert [p["pkey"] for p in TD.dev_parts(draw)] == ["bks__y", "panel__z"]
    assert TD.d_dev_values({"a": 0.1, "b": None, "c": -0.2}, {"a": 0.3, "b": 0.1}) == {"a": pytest.approx(-0.2)}
    in_parts = {"bks__fake-1": {}, "bks__fake-2": {}, "goat__fake-0": {}}
    keys = ["bks__fake-1", "bks__fake-2"]
    run = {"checkpoint": {"sha256": "k" * 64}, "setting": "released", "seed_slot": 0,
           "parts": {k: {"seeds": P.LR.seeds(0, sorted(in_parts).index(k))} for k in keys}}
    assert TD.input_refusal(in_parts, run["parts"], keys, "k" * 64, run) is None
    assert "chosen kept" in TD.input_refusal(in_parts, run["parts"], keys, "j" * 64, run)
    assert "seed slot 0" in TD.input_refusal(in_parts, run["parts"], keys, "k" * 64, dict(run, seed_slot=1))
    bad = dict(run["parts"], **{"bks__fake-2": {"seeds": P.LR.seeds(1, 1)}})
    assert "seeds" in TD.input_refusal(in_parts, bad, keys, "k" * 64, run)
    assert "not in the screen run" in TD.input_refusal(in_parts, {}, keys, "k" * 64, run)


def test_dev_row_runs_only_after_a_better_floor():
    """Call 5: the dev row runs only while pt_code waits for it (no anomaly, the chosen floor better)."""
    good = {1000: _fd(-0.2, "better")}
    assert P.dev_row_refusal(P.pt_code([], good, None)) is None
    assert "PT-flat" in P.dev_row_refusal(P.pt_code([], {1000: _fd(0.0, "undecided")}, None))
    assert "PT-anomaly" in P.dev_row_refusal(P.pt_code(["x"], good, None))


def test_dev_row_declared_in_the_ledger():
    from learn import tune_devrow as TD

    e = _entry()
    d = e[TD.KEY_DEV]
    assert d["name"] == TD.NAME and d["comparator"] == TD.COMPARATOR and d["seed_slot"] == TD.SLOT
    assert d["later_keys"] == [TD.KEY_DEV_BUILD, TD.KEY_DEV_ANSWERS]
    assert d["output"] == "PF/fs/tune/dev-row/read.json (D_dev)"
    for k in d["later_keys"]:
        assert k not in e
    keys = list(e)
    assert keys.index(TD.KEY_DEV) > keys.index(P.KEY)                       # appended after the declaration


# --- the branch review's fixes (items 3, 7, 8) -----------------------------------------------------------------------

def test_fresh_seal_and_export_checks():
    e = {P.FRESH_SEAL: {"sha256": "d" * 64, "export_sha256": "x" * 64}}
    assert P.fresh_seal_refusal(e, "d" * 64, "x" * 64) is None
    assert "draw.json's sha256" in P.fresh_seal_refusal(e, "z" * 64, "x" * 64)
    assert "refused-for-training" in P.fresh_seal_refusal(e, "d" * 64, None)
    assert "holds no" in P.fresh_seal_refusal({}, "d" * 64, "x" * 64)
    draw = {"bands": ["Made Up A", "Made Up B"], "di_files": ["pool/fake-1"]}
    ex = {"draw_sha256": "d" * 64, "bands": ["Made Up B", "Made Up A"], "di_files": ["pool/fake-1"],
          "paths": ["/fake/path.wav"]}
    assert P.export_refusal(ex, draw, "d" * 64) is None
    assert "another draw" in P.export_refusal(ex, draw, "e" * 64)
    assert "bands are not" in P.export_refusal(dict(ex, bands=["Made Up A"]), draw, "d" * 64)
    assert "no 'di_files'" in P.export_refusal(dict(ex, di_files=None), draw, "d" * 64)
    assert "no refused" in P.export_refusal(None, draw, "d" * 64)
    rows = [{"id": "r1", "band": "Eggy", "di": "lib/fake-1", "path": "/fake/ok.wav"},
            {"id": "r2", "band": "made up a", "di": "lib/fake-2"},
            {"id": "r3", "band": "Eggy", "di": "pool/fake-1"},
            {"id": "r4", "band": "Eggy", "di": "lib/fake-4", "path": "/fake/path.wav"}]
    assert P.export_hits(rows, ex) == ["r2", "r3", "r4"]
    assert P.FRESH_SEAL == "phase_scratch_fresh_draw" and P.FRESH_EXPORT_SUB == "fs/fresh/refused-for-training.json"


def test_fresh_seal_names_match_the_fresh_side():
    FW = pytest.importorskip("learn.fresh_world")
    assert P.FRESH_SEAL == FW.PHASE_DRAW
    assert P.fresh_export_path("/x").parts[-3:] == FW.export_path().parts[-3:]


def test_val_twice_verdict():
    assert P.val_repeat_verdict([0.5, 0.25], [0.5, 0.25], True, 2)["pass"]
    assert not P.val_repeat_verdict([0.5, 0.25], [0.5, 0.2500001], True, 2)["pass"]
    assert not P.val_repeat_verdict([0.5, float("nan")], [0.5, float("nan")], True, 2)["pass"]
    assert not P.val_repeat_verdict([0.5], [0.5], False, 1)["pass"]          # the recorder not restored
    assert not P.val_repeat_verdict([], [], True, 0)["pass"]


def _read_go(chosen=2000):
    return {"code": {"code": "PT-go", "why": [], "chosen": chosen}}


def test_seal_values_round_trip_through_their_readers():
    """Each printed seal value, as JSON, read by its consumer: _kept by prior_tune.kept_shas and tuned_run, _model by
    tuned_run.prior_refusal and scratch_fresh.tune_gate, _outcome's plain-string code by tune_gate."""
    stop = {"kept": {"4000": {"sha256": "e" * 64}, "2000": {"sha256": "d" * 64}}}
    kv = json.loads(json.dumps(P.kept_seal_value(stop, "s" * 64)))
    assert list(kv["checkpoints"]) == ["2000", "4000"]
    entry = {P.KEY_KEPT: kv}
    assert P.kept_shas(entry) == {2000: "d" * 64, 4000: "e" * 64}
    assert T.prior_refusal("/fake/ema-2000.pt", "d" * 64, entry, ["bks", "panel"]) is None
    ov = json.loads(json.dumps(P.outcome_seal_value(_read_go(), "r" * 64)))
    assert ov["code"] == "PT-go" and isinstance(ov["code"], str)
    mv = json.loads(json.dumps(P.model_seal_value(_read_go(), "r" * 64, entry)))
    assert mv == {"sha256": "d" * 64, "steps": 2000, "read_sha256": "r" * 64}
    entry.update({P.KEY_OUTCOME: ov, P.KEY_MODEL: mv})
    assert T.prior_refusal("/fake/ema-2000.pt", "d" * 64, entry, ["made-up-fresh"]) is None
    SF = pytest.importorskip("learn.scratch_fresh")
    assert SF.tune_gate(entry) == ("d" * 64, None)
    flat = {"code": {"code": "PT-flat", "why": ["x"], "chosen": 2000}}
    assert P.model_seal_value(flat, "r" * 64, entry) is None
    fo = P.outcome_seal_value(flat, "r" * 64)
    assert SF.tune_gate({P.KEY_OUTCOME: fo})[0] is None
    with pytest.raises(SystemExit):
        P.outcome_seal_value({"code": {"code": None}}, "r" * 64)
    with pytest.raises(SystemExit):
        P.model_seal_value(_read_go(8000), "r" * 64, entry)            # not among the kept
    sv = json.loads(json.dumps(P.set_seal_value("m" * 64, "d" * 64, "x" * 64)))
    assert P.seal_refusal({P.KEY_SET: sv}, P.KEY_SET, P.set_seal_value("m" * 64, "d" * 64, "x" * 64)) is None


def test_on_route_runs_the_shared_guard():
    src = (REPO / "learn" / "prior_tune.py").read_text()
    fn = src[src.index("def on_route("):src.index("def require_route(")]
    assert "RG.check(files" in fn
    dev = (REPO / "learn" / "tune_devrow.py").read_text()
    assert "PT.require_route(DEV_FILES)" in dev
