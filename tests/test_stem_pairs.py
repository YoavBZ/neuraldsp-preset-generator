"""brd-rebuild-2's training pairs (`learn/stem_pairs.py`, U1 of the rebuild-retrain plan; ledger `board`
`phase_board_retrain`): every exclusion and every P1-P4 check as a function on synthetic data, the plan's determinism,
the leak table's planted leaks (the review's amendments 5 and 6), the separation workers (amendment 1: the sibling
waits on renders only and both progress together), the render slot, the stop record, and the data-dependent checks on
the real tables (run on the machine that holds the data; the smoke run's log shows they ran). Test keys are plainly
made up; numpy tests behind importorskip."""

import json
import pathlib
import re
import threading
import time

import pytest

from learn import board as B
from learn import board_retrain as T
from learn import stem_pairs as P

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path("~/ndsp-presets").expanduser()
HAS_DATA = (DATA / "board" / "draw.json").exists() and (DATA / "learn" / "trusted-data" / "cc" / "verdicts.json").exists()


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.stem_pairs; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_shards_ids_and_names():
    assert P.parse_shard("2/3") == (2, 3)
    for bad in ("3/3", "-1/3"):
        with pytest.raises(SystemExit):
            P.parse_shard(bad)
    assert P.mine(list(range(7)), 1, 3) == [1, 4]
    assert len(P.h12("made-up")) == 12 and P.h12("made-up") == P.h12("made-up") != P.h12("made-up-2")
    assert P.is_vocal("12_BackingVox3.wav") and P.is_vocal("13_PercChoirMains.wav") and not P.is_vocal("01_Kick.wav")
    assert P.is_guitar("30_ElecGtr4DI.wav") and not P.is_guitar("16_BassDI.wav")
    assert P.N_SEC == 480000 and P.N_DI == 492000 and P.TRIM == 12000


def test_backing_stems_keep_only_passing_non_vocal_non_guitar_musical_tracks():
    row = {"stems": {"01_Kick.wav": {"pass": True, "class": "drums"},
                     "02_Snare.wav": {"pass": False, "class": "drums"},
                     "03_LeadVox.wav": {"pass": True, "class": "vocal"},
                     "04_PercChoir.wav": {"pass": True, "class": "other"},
                     "05_Click.wav": {"pass": True, "class": "other"},
                     "06_GtrAmbience.wav": {"pass": True, "class": "other"},
                     "07_Hammond.wav": {"pass": True, "class": "keys"}}}
    assert P.backing_stems(row, re.compile(r"click|metronome|talkback", re.I)) == ["01_Kick.wav", "07_Hammond.wav"]
    assert P.backing_stems(None, re.compile("x")) == []


# --- the pool ----------------------------------------------------------------------------------------------------------

EXCL = {"eligible": {"goat/made-up-1"}, "sealed_dis": {"goat/made-up-2"}, "sealed_units": set(), "sealed_bands": set(),
        "sealed_sessions": set(), "lender_sessions": {"made-up/lender"}}


def _rows(starts, ok=True):
    return [{"start_s": s, "passes_activity": ok} for s in starts]


def _meas(player, tuning="standard", near=False, starts=(5.0, 10.0, 15.0), seconds=40.0):
    return {"player": player, "tuning": tuning, "track": {"near_fs": near, "seconds": seconds}, "rows": _rows(starts)}


def test_goat_windows_group_by_player_and_count_every_exclusion():
    meas = {"made-up-0": _meas("player1"), "made-up-1": _meas("player1"), "made-up-2": _meas("player2"),
            "made-up-3": _meas("player4", tuning="downtuned"), "made-up-4": _meas("player2", near=True),
            "made-up-5": _meas("player3"), "made-up-6": _meas("player4", starts=(0.5,)),
            "made-up-7": _meas("player2", starts=(5.0, 31.0), seconds=40.0)}
    flags = lambda r, t: ([], [])          # noqa: E731
    groups, left = P.goat_windows(meas, {}, EXCL, flags)
    assert set(groups["one"]) == {"goat/made-up-0"} and set(groups["two"]) == {"goat/made-up-7"}
    assert groups["two"]["goat/made-up-7"]["starts"] == [5.0]          # 31 + 10 runs past 40 s
    assert groups["one"]["goat/made-up-0"]["player"] == "GOAT player1"
    assert left == {"eligible pool": 1, "near full scale": 1, "no passing window": 1, "not standard tuning": 1,
                    "player 3 (one item, near full scale)": 1, "sealed": 1}


def test_cc_windows_take_training_dis_less_exclusions_and_their_candidate_sections():
    ver = {"made-up/S1/a.wav": {"trains": True, "band": "Made Up Band", "path": "/made/up/a"},
           "made-up/S1/b.wav": {"trains": False, "band": "Made Up Band", "path": "/made/up/b"},
           "made-up/lender/c.wav": {"trains": True, "band": "Other", "path": "/made/up/c"},
           "made-up/S2/d.wav": {"trains": True, "band": "Ale Lak", "path": "/made/up/d"},
           "made-up/S3/e.wav": {"trains": True, "band": "Third", "path": "/made/up/e"},
           "made-up/S4/f.wav": {"trains": True, "band": "Fourth", "path": "/made/up/f"}}
    cands = {"made-up/S1/a.wav@20.0": {"di": "made-up/S1/a.wav", "why": None},
             "made-up/S1/a.wav@25.0": {"di": "made-up/S1/a.wav", "why": "high gain"},
             "made-up/S1/a.wav@30.0": {"di": "made-up/S1/a.wav", "why": None},
             "made-up/S4/f.wav@5.0": {"di": "made-up/S4/f.wav", "why": None}}
    out, left = P.cc_windows(ver, cands, EXCL, {"made-up/S4/f.wav": "heavy"})
    assert list(out) == ["made-up/S1/a.wav"] and out["made-up/S1/a.wav"]["starts"] == [20.0, 30.0]
    assert out["made-up/S1/a.wav"]["session"] == "made-up/S1" and out["made-up/S1/a.wav"]["player"] is None
    assert left == {"DI scope not kept": 1, "heavy band": 1, "lender": 1, "no candidate section": 1}


def _groups():
    one = {f"goat/made-up-{i}": {"item": f"made-up-{i}", "player": "GOAT player1", "band": "GOAT player1",
                                 "session": f"goat/made-up-{i}", "starts": [5.0 * k for k in range(1, 4 + i)],
                                 "kind": "goat"} for i in range(4)}
    two = {f"goat/made-up-{i}": {"item": f"made-up-{i}", "player": "GOAT player2", "band": "GOAT player2",
                                 "session": f"goat/made-up-{i}", "starts": [5.0, 10.0], "kind": "goat"}
           for i in range(10, 13)}
    two["made-up/S1/a.wav"] = {"item": None, "player": None, "band": "Made Up Band", "session": "made-up/S1",
                               "starts": [20.0], "kind": "cc", "path": "/made/up/a"}
    return {"one": one, "two": two}


def test_window_list_caps_group_one_keeps_group_two_and_picks_the_smoke_set():
    ws = P.window_list(_groups())
    one = [w for w in ws if w["group"] == "one"]
    assert all(sum(w["di"] == d for w in one) <= T.GROUP_ONE_PER_ITEM for d in {w["di"] for w in one})
    assert len([w for w in ws if w["group"] == "two"]) == 7 and ws == P.window_list(_groups())
    assert len({w["id"] for w in ws}) == len(ws) and [w for w in ws if w["kind"] == "cc"][0]["path"] == "/made/up/a"
    sm = P.window_list(_groups(), smoke=6)
    assert len(sm) == 6 and sum(w["group"] == "one" for w in sm) == 3 and sm == P.window_list(_groups(), smoke=6)


def test_label_pool_keeps_only_never_drawable_labels_of_a_known_class():
    lab = {("made-up-u1", "pr12"): {"settings": {}, "output_key": "made-up-u1|pr12", "sha": "a" * 64, "which": False},
           ("made-up-u2", "ac20"): {"settings": {}, "output_key": "made-up-u2|ac20", "sha": "b" * 64, "which": True},
           ("made-up-u3", "sw50r"): {"settings": {}, "output_key": "made-up-u3|sw50r", "sha": "c" * 64, "which": False},
           ("made-up-u4", "pr12"): {"settings": {}, "output_key": "made-up-u4|pr12", "sha": "d" * 64, "which": False},
           ("made-up-u5", "pr12"): {"settings": {}, "output_key": "made-up-u5|pr12", "sha": "e" * 64, "which": False}}
    lab[("made-up-u6", "ac20")] = {"settings": {}, "output_key": "made-up-u6|ac20", "sha": "6" * 64, "which": False}
    lab[("made-up-u7", "ac20")] = {"settings": {}, "output_key": "made-up-u7|ac20", "sha": "7" * 64, "which": False}
    info = {"made-up-u1": {"cls": "crunch", "cluster": "made-up/di-1", "band": "B1", "set": "cap1"},
            "made-up-u2": {"cls": "clean", "cluster": "made-up/di-2", "band": "B2", "set": "goat"},
            "made-up-u3": {"cls": "high-gain", "cluster": "made-up/di-3", "band": "B3", "set": "cap1"},
            "made-up-u5": {"cls": "clean", "cluster": "made-up/di-5", "band": "B5", "set": "cap1"},
            "made-up-u6": {"cls": "crunch", "mild": False, "cluster": "made-up/di-6", "band": "B6", "set": "goat"},
            "made-up-u7": {"cls": "clean", "mild": True, "cluster": "made-up/di-7", "band": "B7", "set": "bks"}}
    out, left = P.label_pool(lab, info, {("made-up-u2", "ac20")}, {"made-up-u5"})
    assert [x["key"] for x in out] == ["made-up-u1|pr12", "made-up-u6|ac20"] and out[0]["source"] == "c2"
    assert left == {"a label of a unit on a sealed list": 1, "a label the board can draw as a truth": 1,
                    "neither a capture set's label nor a crunch label above its set's median drive": 1,
                    "no class, or high gain": 2}


# --- the plan and the leak table ----------------------------------------------------------------------------------------

def _labels():
    out = []
    for c in B.CLASSES:
        for a in B.AMPS:
            for j in range(3):
                out.append({"unit": f"made-up-{c}-{a}-{j}", "amp": a, "cls": c, "key": f"made-up-{c}-{a}-{j}|{a}",
                            "sha": "f" * 64, "cluster": f"made-up/label-di-{j}"})
    return out


def _pool(smoke=None):
    backs = {"one": {"made-up/BK1": {"band": "Backing One", "dir": "/made/up/bk1", "stems": ["01_Kick.wav"],
                                     "sections": [0.0, 10.0, 20.0]},
                     "made-up/BK2": {"band": "Backing Two", "dir": "/made/up/bk2", "stems": ["01_Kick.wav"],
                                     "sections": [0.0, 10.0]}},
             "two": {"made-up/S1": {"band": "Made Up Band", "dir": "/made/up/s1", "stems": ["01_Kick.wav"],
                                    "sections": [0.0, 10.0]},
                     "made-up/BK3": {"band": "Backing Three", "dir": "/made/up/bk3", "stems": ["01_Kick.wav"],
                                     "sections": [0.0]}}}
    ws = P.window_list(_groups(), smoke=smoke)
    return {"windows": ws, "labels": _labels(), "backings": backs, "smoke": smoke,
            "counts": {"windows": {g: sum(w["group"] == g for w in ws) for g in T.GOAT_GROUPS}, "labels": 150,
                       "labels_by": {f"{c}|{a}": 3 for c in B.CLASSES for a in B.AMPS},
                       "backing_sessions": {"one": 3, "two": 3}}}


def test_the_plan_is_deterministic_and_follows_the_recipe():
    pool = _pool()
    a, b = P.make_plan(pool), P.make_plan(pool)
    assert P.sha_json(a) == P.sha_json(b)
    wins = {w["id"]: w for w in pool["windows"]}
    for g in T.GOAT_GROUPS:
        per = [p for p in a["pairs"] if p["group"] == g]
        assert len(per) == T.PER_WINDOW[g] * sum(w["group"] == g for w in pool["windows"])
    for w in pool["windows"]:
        ps = [p for p in a["pairs"] if p["window"] == w["id"]]
        amps = sorted(p["label"]["amp"] for p in ps)
        assert amps == sorted(list(B.AMPS) * (len(ps) // 3))          # amps a third each, per window
    for p in a["pairs"]:
        w = wins[p["window"]]
        assert p["label"]["cluster"] != w["di"]
        assert p["backing"]["session"] != w["session"] and p["backing"]["band"] != w["band"]   # amendment 6
        lo, hi = T.MIX["g2r_db"]
        assert lo <= p["g2r_db"] <= hi and -17 <= p["mid_lufs"] <= -10 and abs(p["pan"]) <= 0.15
        assert p["net"] == ("stemfit-no24" if p["group"] == "one" else "stemfit-no1")
    crunch = sum(p["label"]["cls"] == "crunch" for p in a["pairs"]) / len(a["pairs"])
    assert 0.4 < crunch < 0.8
    sm = P.make_plan(_pool(smoke=6))
    assert len(sm["pairs"]) == 12 and sm["smoke"] == 6


def _songs():
    return [{"tag": "made-up-tag-1", "which": "board", "net": "stemfit-no1", "di": "goat/made-up-song",
             "session": "goat/made-up-song", "player": "GOAT player1", "lender_session": "made-up/lender",
             "label": "made-up-truth|pr12"},
            {"tag": "made-up-tag-2", "which": "screen", "net": "stemfit-no24", "di": "made-up/S9/x.wav",
             "session": "made-up/S9", "player": None, "lender_session": "made-up/lender2",
             "label": "made-up-truth2|ac20"}]


def test_the_leak_table_is_clear_on_a_clean_plan_and_flags_each_planted_leak():
    plan = P.make_plan(_pool())
    doc = P.leak_doc(plan, _songs())
    assert doc["hits"] == [] and [r["kind"] for r in doc["selection"]] == ["selection", "selection"]
    w2 = next(w for w in plan["windows"] if w["group"] == "two")
    w1 = next(w for w in plan["windows"] if w["group"] == "one")
    planted = {
        "di_file": lambda pl: [dict(w, di="goat/made-up-song") if w["id"] == w2["id"] else w for w in pl["windows"]],
        "player": lambda pl: [dict(w, player="GOAT player1") if w["id"] == w2["id"] else w for w in pl["windows"]],
        "session": lambda pl: [dict(w, session="made-up/S9") if w["id"] == w1["id"] else w for w in pl["windows"]],
    }
    for kind, f in planted.items():
        pl = dict(plan, windows=f(plan))
        assert kind in {h["kind"] for h in P.leak_doc(pl, _songs())["hits"]}, kind
    p1 = next(p for p in plan["pairs"] if p["group"] == "one")
    for kind, change in (("label", {"label": dict(p1["label"], key="made-up-truth2|ac20")}),
                         ("lender_session", {"backing": dict(p1["backing"], session="made-up/lender2")}),
                         ("own_session", {"backing": dict(p1["backing"], session=next(
                             w for w in plan["windows"] if w["id"] == p1["window"])["session"])})):
        pl = dict(plan, pairs=[dict(p, **change) if p["id"] == p1["id"] else p for p in plan["pairs"]])
        assert kind in {h["kind"] for h in P.leak_doc(pl, _songs())["hits"]}, kind


def test_song_rows_assign_each_song_its_net():
    drawn = [{"tag": "made-up-a", "which": "board", "group": "GOAT player1", "cluster": "goat/made-up-a",
              "lender": {"session": "made-up/L"}, "label": {"key": "made-up|pr12"}},
             {"tag": "made-up-b", "which": "screen", "group": "made-up/S9", "cluster": "made-up/S9/x.wav",
              "lender": {"session": "made-up/L"}, "label": {"key": "made-up2|pr12"}}]
    units = [{"unit": "made-up-unit", "group": "GOAT player4", "cluster": "goat/made-up-c",
              "lender": {"session": "made-up/L2"}}]
    rows = P.song_rows(drawn, units)
    assert [r["net"] for r in rows] == ["stemfit-no1", "stemfit-no24", "stemfit-no24"]
    assert rows[1]["session"] == "made-up/S9" and rows[0]["session"] == "goat/made-up-a"
    assert rows[2]["which"] == "eligible pool" and rows[2]["label"] is None


def test_p1_checks_minimums_labels_backings_leak_and_replan():
    pool, plan = _pool(), P.make_plan(_pool())
    leak = {"hits": []}
    sha = P.sha_json(plan)
    probs = P.p1_problems(pool, plan, leak, sha, sha)
    assert any("windows, under" in x for x in probs)          # the made-up pool is small
    assert P.p1_problems(pool, plan, leak, sha, sha, smoke=True) == []
    assert any("re-derives" in x for x in P.p1_problems(pool, plan, leak, "0" * 64, sha, smoke=True))
    assert any("leak table" in x for x in P.p1_problems(pool, plan, {"hits": [{"kind": "di_file"}]}, sha, sha, True))
    few = json.loads(json.dumps(pool))
    few["counts"]["labels"] = 10
    few["counts"]["labels_by"]["crunch|pr12"] = 0
    few["counts"]["backing_sessions"]["two"] = 2
    probs = P.p1_problems(few, plan, leak, sha, sha, smoke=True)
    assert any("labels, under" in x for x in probs) and any("no crunch label on pr12" in x for x in probs)
    assert any("backing sessions" in x for x in probs)


# --- P2, P3, P4 on synthetic data ---------------------------------------------------------------------------------------

def test_p2_window_and_bank_checks():
    np = pytest.importorskip("numpy")
    ok = np.zeros(P.N_DI, np.float32)
    assert P.window_target_problems(ok, -22.9) == [] and P.window_target_problems(ok, -22.95) == []
    assert any("LUFS" in x for x in P.window_target_problems(ok, -23.2))
    bad = ok.copy()
    bad[5] = np.nan
    assert "not finite" in P.window_target_problems(bad, -22.9)
    assert any("samples" in x for x in P.window_target_problems(ok[:10], -22.9))
    arr = np.zeros((P.N_SEC, 2))
    assert P.bank_problems(arr, ["01_Kick.wav"], {"A": 1.0, "B": 0.9}) == []
    assert any("active" in x for x in P.bank_problems(arr, ["01_Kick.wav"], {"A": 1.0, "B": 0.5}))
    assert any("vocal" in x for x in P.bank_problems(arr, ["03_LeadVox.wav"], {"A": 1.0, "B": 1.0}))
    plan = {"windows": [{"id": "w1"}], "pairs": [{"backing": {"sid": "s1"}}]}
    assert P.p2_problems(plan, {"w1": {"problems": []}}, {"s1": {"problems": []}}) == []
    assert P.p2_problems(plan, {}, {"s1": {"problems": []}}) == ["window w1: not done"]
    assert "section s1" in P.p2_problems(plan, {"w1": {"problems": []}}, {"s1": {"problems": ["x"]}})[0]


def test_a_silent_band_is_a_problem_in_a_new_bank_and_a_stored_bank_keeps_its_check():
    """The flow audit's D2: activity is relative to the crop's own loudest frame, so digital silence read as all active."""
    np = pytest.importorskip("numpy")
    silent = np.zeros((P.N_SEC, 2))
    band = 0.05 * np.random.default_rng(3).standard_normal((P.N_SEC, 2))
    old = P.bank_check_of({"windows": []})                                   # a stored pool or draw names no check
    assert old == P.BANK_ACTIVITY and P.bank_check_of({"bank_check": P.BANK_CHECK}) == P.BANK_SOUNDING
    assert P.bank_activity(silent, old) == {"A": 1.0, "B": 1.0}              # as the stored rows say
    assert P.bank_activity(silent) == {"A": 0.0, "B": 0.0}
    assert "active" in P.bank_problems(silent, ["01_Kick.wav"], P.bank_activity(silent))[0]
    for quiet in (1.0, 10 ** (-40 / 20)):                                    # a quiet band that sounds stays in
        assert P.bank_activity(band * quiet) == P.bank_activity(band * quiet, old) == {"A": 1.0, "B": 1.0}
    assert P.bank_activity(band * 10 ** (-60 / 20)) == {"A": 0.0, "B": 0.0}     # its loudest frame under the floor
    with pytest.raises(SystemExit, match="bank check"):
        P.bank_check_of({"bank_check": "loud"})


def test_a_new_pool_names_the_new_bank_check(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from learn import cc_build as CB
    from learn import full_controls_c3r as R
    from learn import ladder_ear as LE
    from learn import pipeline_fix as PF

    (tmp_path / "di-scope").mkdir()
    (tmp_path / "di-scope" / "verdicts.json").write_text('{"verdicts": {}}')
    root = tmp_path / "pairs"
    root.mkdir()
    (root / "measures.json").write_text("{}")
    for obj, name, fn in ((B, "inventory", lambda: ([], [], [], {"c3r_sha256": "0" * 64})),
                          (B, "draw_pool", lambda *a: ([], None, None)), (P, "sealed_lists", lambda: {}),
                          (P, "draws", lambda data: []), (P, "board_lenders", lambda *a: ([], [])),
                          (P, "exclusion_sets", lambda *a: {"eligible": set()}), (P, "goat_measures", lambda p: ({}, {})),
                          (P, "goat_windows", lambda *a: ({g: {} for g in T.GOAT_GROUPS}, {})),
                          (CB, "_ver", lambda a: None), (CB, "candidates", lambda a: (None,) * 5),
                          (PF, "out_dir", lambda root=None: tmp_path), (P, "cc_windows", lambda *a: ({}, {})),
                          (R, "state", lambda: None), (LE, "labels", lambda st: {}), (P, "label_pool", lambda *a: ([], {})),
                          (CB, "scan_rows_raw", lambda: {}), (P, "k3_bands", lambda data: set()),
                          (P, "backing_sections", lambda *a: ({}, {})), (P, "window_list", lambda g, smoke: []),
                          (P, "measure_windows", lambda root, wins: None)):
        monkeypatch.setattr(obj, name, fn)
    P.cmd_pool(type("A", (), {"root": str(root), "data": tmp_path, "smoke": True})())
    doc = json.loads((root / "pool.json").read_text())
    assert doc["bank_check"] == P.BANK_CHECK == P.BANK_SOUNDING


@pytest.mark.parametrize("named", [True, False])
def test_the_bank_step_reads_its_sections_by_its_own_pools_check(tmp_path, monkeypatch, named):
    np = pytest.importorskip("numpy")
    (tmp_path / "pool.json").write_text(json.dumps({"bank_check": P.BANK_CHECK} if named else {}))
    (tmp_path / "plan.json").write_text(json.dumps({"pairs": [{"backing": {"sid": "s0"}}],
                                                    "sections": {"s0": {"stems": ["01_Kick.wav"]}}}))
    monkeypatch.setattr(P, "disk_guard", lambda root, stage: None)
    monkeypatch.setattr(P, "bank_section", lambda sec: (np.zeros((P.N_SEC, 2)), {}))
    P.cmd_bank(type("A", (), {"root": str(tmp_path)})())
    row = json.loads((tmp_path / "bank.json").read_text())["rows"]["s0"]
    v = 0.0 if named else 1.0
    assert row["activity"] == {"A": v, "B": v} and bool(row["problems"]) == named


def test_a_preset_with_a_time_effect_is_refused():
    assert P.render_refusal({"settings": {}}) is None
    found = None
    for k in ("Delay/Enabled", "Reverb/Enabled", "delay/Active", "Delay/Active"):
        if B.time_effects_on({k: True}) or B.time_effects_on({k: 1.0}):
            found = k
            break
    if found is not None:
        assert "time effect" in (P.render_refusal({"settings": {found: True}}) or
                                 P.render_refusal({"settings": {found: 1.0}}))


def test_p3_refusals_rerenders_and_lags():
    plan = {"pairs": [{"id": f"p{i}"} for i in range(30)]}
    rows = {f"p{i}": {} for i in range(30)}
    lags = {f"p{i}": 52 for i in range(30)}
    assert P.p3_problems(plan, rows, lags, {"p1": -80.0}) == []
    assert any("re-renders" in x for x in P.p3_problems(plan, rows, lags, {"p1": -50.0}))
    assert any("neither rendered" in x for x in P.p3_faults(plan, dict(list(rows.items())[:29])))   # a stop
    assert P.p3_faults(plan, rows) == [] and not any("neither" in x for x in P.p3_problems(plan, rows, lags, {}))
    rows_bad = {k: ({"refused": "x"} if i < 4 else {}) for i, k in enumerate(rows)}
    assert any("refused" in x for x in P.p3_problems(plan, rows_bad, lags, {}))
    spread = {k: 53 + 2 * j for j, k in enumerate(lags)}               # 53-111: the preset's phase, as on the smoke run
    assert P.p3_problems(plan, rows, spread, {}) == []
    two_off = dict(spread, p0=500, p1=10)                              # 28 of 30 in the band: fails (29 needed)
    assert any("render lag" in x for x in P.p3_problems(plan, rows, two_off, {}))
    assert P.p3_problems(plan, rows, dict(spread, p0=500), {}) == []   # one pitch-period lock allowed
    small = {f"p{i}": 52 + 5 * i for i in range(12)}                  # the smoke run's 12: ceil(29/30 x 12) = 12
    pl = {"pairs": [{"id": k} for k in small]}
    assert P.p3_problems(pl, {k: {} for k in small}, small, {}) == []
    assert any("render lag" in x for x in P.p3_problems(pl, {k: {} for k in small}, dict(small, p0=900), {}))


def test_p4_lag_band_rebuilds_and_product_checks():
    rendered = [f"p{i}" for i in range(20)]
    build = {k: {"problems": []} for k in rendered}
    lag_ok = {k: True for k in rendered}
    assert P.p4_problems({}, rendered, build, lag_ok, {"p1": True}, {"p2": -90.0}) == ([], [])
    lag19 = dict(lag_ok, p0=False)                                   # 19 of 20 = 0.95: holds
    assert P.p4_problems({}, rendered, build, lag19, {}, {}) == ([], [])
    lag18 = dict(lag19, p1=False)                                    # reports only, never a stop (the user's rule)
    f, r = P.p4_problems({}, rendered, build, lag18, {}, {})
    assert f == [] and any("stem-vs-render lag" in x for x in r)
    f, r = P.p4_problems({}, rendered, build, lag_ok, {"p1": False}, {"p2": -40.0})
    assert f == [] and any("rebuild" in x for x in r) and any("product-path" in x for x in r)
    f, r = P.p4_problems({}, rendered + ["px"], build, lag_ok, {}, {})
    assert any("not built" in x for x in f)                          # a crash: a stop
    broken = dict(build, p3={"problems": ["silent"]})
    assert any("broken" in x for x in P.p4_problems({}, rendered, broken, lag_ok, {}, {})[0])   # broken audio: a stop


def test_stem_problems():
    np = pytest.importorskip("numpy")
    ok = np.random.default_rng(0).normal(0, 0.1, P.N_SEC).astype(np.float32)
    assert P.stem_problems(ok) == []
    assert "silent" in P.stem_problems(np.zeros(P.N_SEC, np.float32))
    assert any("samples" in x for x in P.stem_problems(ok[:100]))
    bad = ok.copy()
    bad[3] = np.inf
    assert "not finite" in P.stem_problems(bad)


def test_the_mix_meets_its_drawn_ratio_and_level_and_rebuilds_bit_exact():
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    rng = np.random.default_rng(1)
    t = np.arange(P.N_SEC) / P.SR
    render = (0.2 * np.sin(2 * np.pi * 196 * t) * (1 + 0.3 * np.sin(2 * np.pi * 2 * t))).astype(np.float32)
    bank = (0.05 * rng.normal(size=(P.N_SEC, 2))).astype(np.float32)
    p = {"id": "made-up-pair", "pan": 0.1, "g2r_db": -3.0, "mid_lufs": -14.0, "mastered": False}
    mid, g = P.mix_of(render, bank, p)
    assert mid.dtype == np.float32 and len(mid) == P.N_SEC
    assert abs(g["target_to_rest_db"] - (-3.0)) < 0.3 and abs(g["mid_lufs"] - (-14.0)) < 0.1
    mid2, _ = P.mix_of(render, bank, p)
    assert P.mid_sha(mid) == P.mid_sha(mid2)
    m3, g3 = P.mix_of(render, bank, dict(p, mastered=True))
    assert P.mid_sha(m3) != P.mid_sha(mid) and np.max(np.abs(m3)) <= 10 ** (-1 / 20) + 1e-6


# --- the stop record, the guards, the render slot ------------------------------------------------------------------------

def test_a_failed_check_writes_stopped_json_and_every_step_then_refuses(tmp_path):
    pytest.importorskip("numpy")      # the steps import numpy before they refuse (CI's light runner has none)
    with pytest.raises(P.Stopped):
        P.stop(tmp_path, "P1", "made up", {"n": 1})
    doc = json.loads((tmp_path / "STOPPED.json").read_text())
    assert doc["code"] == "BRDT-stopped" and doc["stage"] == "P1" and doc["reason"] == T.STOP_REASONS[0]
    with pytest.raises(SystemExit, match="every step refuses"):
        P.refuse_if_stopped(tmp_path)
    for cmd in (["plan"], ["windows"], ["bank"], ["render", "--shard", "0/3"], ["verify", "--stage", "pairs"],
                ["build", "--device", "cpu"]):
        with pytest.raises(SystemExit, match="every step refuses"):
            P.main(["--root", str(tmp_path)] + cmd)


def test_render_takes_a_render_slot_before_its_first_render_and_refuses_without_the_seal(tmp_path, monkeypatch):
    pytest.importorskip("numpy")      # the render step imports numpy (CI's light runner has none)
    from learn import local_objective as LO

    plan = {"smoke": None, "pairs": [{"id": "made-up-p", "window": "w", "label": {"key": "k", "sha": "s"}}]}
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    (tmp_path / "leak.json").write_text("{}")
    monkeypatch.setattr(B, "branch_entry", lambda *a, **k: {})
    with pytest.raises(SystemExit, match="phase_board_retrain_pairs"):
        P.main(["--root", str(tmp_path), "render", "--shard", "0/1"])
    calls = []
    monkeypatch.setattr(P, "seal_check", lambda root, smoke: calls.append("seal"))
    monkeypatch.setattr(P, "labels_by_key", lambda: {})
    monkeypatch.setattr(LO, "_wait_cap", lambda *a, **k: calls.append("slot"))
    monkeypatch.setattr(P, "disk_guard", lambda *a: calls.append("disk"))
    P.main(["--root", str(tmp_path), "render", "--shard", "0/1"])
    assert calls[:3] == ["seal", "slot", "disk"]
    row = P.rows_of(tmp_path, "render")["made-up-p"]
    assert "not the planned one" in row["refused"]
    assert any(re.search(p, "/x/msst-venv/bin/python -u -m learn.stem_pairs build --device mps") for p in
               LO.SEPARATIONS)
    assert not any(re.search(p, "/x/python -m learn.stem_pairs render --shard 0/3") for p in LO.SEPARATIONS)


# --- the separation workers (amendment 1) -------------------------------------------------------------------------------

def test_the_sibling_waits_on_renders_only_and_never_lists_a_worker_as_busy():
    from learn import board_model as BM
    from learn import local_objective as LO
    from learn import real_song_exam as X

    ps = [(101, "/x/msst-venv/bin/python -u -m learn.stem_pairs build --device mps --order asc --ready r"),
          (102, "/x/msst-venv/bin/python -u -m learn.stem_pairs build --device cpu --order desc --siblings f"),
          (103, "/bin/zsh learn/stem_pairs_chain.zsh data")]
    pats = tuple(LO.RENDERS) + BM.BOARD_RENDERS
    own = {101, 102}
    assert P.render_busy(ps, [], own, pats) == []
    assert [p for p, _ in X.mps_jobs(ps, {102})] == [101]          # the trap amendment 1 names: wait_renders would see it
    assert P.render_busy(ps + [(104, "/x/python -m learn.board render --shard 0/3")], [], own, pats)
    assert P.render_busy(ps, [999], own, pats) == [(999, "holds a render slot")]


def test_two_workers_started_together_both_make_progress_and_never_build_a_pair_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "pid_alive", lambda pid: True)
    ids = [f"made-up-{i:02d}" for i in range(40)]
    built = {101: [], 102: []}
    lock = threading.Lock()

    def worker(me, order):
        def one(pid):
            time.sleep(0.002)
            with lock:
                built[me].append(pid)
        P.worker_loop(P.build_order([{"id": i} for i in ids], order), lambda i: False, tmp_path / "claims", me, one)

    ts = [threading.Thread(target=worker, args=(101, "asc")), threading.Thread(target=worker, args=(102, "desc"))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert built[101] and built[102]                                  # both progress
    assert sorted(built[101] + built[102]) == ids                     # every pair once, none twice
    assert built[101][0] == ids[0] and built[102][0] == ids[-1]       # from opposite ends


def test_a_stale_claim_is_taken_over(tmp_path, monkeypatch):
    (tmp_path / "made-up").write_text("424242")
    monkeypatch.setattr(P, "pid_alive", lambda pid: pid != 424242)
    assert P.claim(tmp_path, "made-up", 7) and (tmp_path / "made-up").read_text() == "7"
    assert P.claim(tmp_path, "made-up", 7) and not P.claim(tmp_path, "made-up", 8)


def test_sibling_pids_read_the_recorded_file(tmp_path):
    f = tmp_path / "pids.txt"
    f.write_text("101 build mps\n102 build cpu\n\nnot-a-pid\n")
    assert P.sibling_pids(f) == {101, 102} and P.sibling_pids(None) == set()


# --- the data-dependent checks (the review's amendment 3: run where the data is) ---------------------------------------

@pytest.mark.skipif(not HAS_DATA, reason="needs the data root (~/ndsp-presets): run on the machine that holds it")
def test_the_real_tables_give_the_declared_pool_and_a_clear_leak_table():
    """The exclusion sets from the real tables: the drawn songs inside the eligible pool (58 files), the lender bands the
    declared ones, the non-GOAT DIs of group two the plan's five files, and no drawn song's DI, session, player, lender
    session or truth label in the other net's reach (the leak table on a plan from the real pool with the smoke cap)."""
    from learn import cc_build as CB
    from learn import pipeline_fix as PF
    import argparse as AP

    pool, labels, lends, _ = B.inventory()
    units, _, _ = B.draw_pool(pool, labels, lends)
    dr = P.draws()
    lenders, bands = P.board_lenders(dr, units, lends)
    assert bands <= set(T.LENDER_BANDS) and len(lenders) >= len({s["lender"]["session"] for s in dr})
    excl = P.exclusion_sets(units, P.sealed_lists(), lenders)
    assert len(excl["eligible"]) == 58 and {s["cluster"] for s in dr} <= excl["eligible"]
    a = AP.Namespace(out=None, smoke=False)
    ver = CB._ver(a)
    _, _, _, _, cands = CB.candidates(a)
    dv = json.loads((PF.out_dir() / "di-scope" / "verdicts.json").read_text())["verdicts"]
    cc, _ = P.cc_windows(ver, cands, excl, dv)
    assert len(cc) == 2 and sum(len(r["starts"]) for r in cc.values()) == 8     # N2: 8 sections on 2 of the 5 files
    trains = [d for d, v in ver.items() if v["trains"] and T.di_out(d, v["band"], d.rsplit("/", 1)[0], excl) is None]
    assert len(trains) == 5                                                    # the plan's five non-GOAT DI files
    songs = P.song_rows(dr, units)
    assert sum(s["net"] == "stemfit-no1" for s in songs if s["which"] != "eligible pool") == 19
    assert sum(s["net"] == "stemfit-no24" for s in songs if s["which"] != "eligible pool") == 17   # 16 + the dropped one
    for s in songs:
        if s["which"] == "eligible pool":
            continue
        assert s["di"] in excl["eligible"]


def test_the_pairs_seal_record_holds_the_hashes_and_counts():
    pool = _pool()
    plan = P.make_plan(pool)
    leak = P.leak_doc(plan, _songs())
    pool["left_out"] = {"goat": {"x": 1}, "backings": {"one": {}}}
    rec = P.pairs_seal_record("a" * 64, "b" * 64, pool, plan, leak, "c" * 40, "2026-12-02")
    assert rec["plan_sha256"] == "a" * 64 and rec["leak_sha256"] == "b" * 64 and rec["commit"] == "c" * 40
    assert rec["leak"]["hits"] == 0 and rec["leak"]["selection_rows"] == 2 and "backings" not in rec["left_out"]
    assert rec["pairs"] == plan["counts"]["pairs"] and "before any render" in rec["sealed"]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(rec), patterns=hexless) == []


def test_a_sealed_units_di_file_is_sealed_whole():
    lists = {"route-3 fresh draw": {"made-up/fresh-di"}, "reserve": {"made-up/reserve-di"},
             "ladder-ear sitting 2": {"goat/made-up-9@5.0#amp_2"}, "V-real": {"Made Up VReal"},
             "NS": {"bands": {"Made Up NS"}, "sessions": {"made-up/ns-session"}}}
    excl = P.exclusion_sets([{"cluster": "goat/made-up-1"}], lists, {"made-up/lender"},
                            [{"unit": "goat/made-up-8@10.0#amp_1", "di": "goat/made-up-8"}])
    assert {"goat/made-up-8", "goat/made-up-9", "made-up/fresh-di", "made-up/reserve-di"} <= excl["sealed_dis"]
    for di in ("goat/made-up-8", "goat/made-up-9"):
        assert T.goat_item_out({"tuning_class": "standard", "player": "player2"}, {"near_fs": False}, di, excl) == \
            "sealed"
    assert P.unit_di("set5/made-up/x.wav@225.0#y.wav") == "set5/made-up/x.wav"


def test_labels_of_a_board_di_file_or_a_board_band_are_refused():
    lab = {(u, "pr12"): {"settings": {}, "output_key": f"{u}|pr12", "sha": "a" * 64, "which": False}
           for u in ("made-up-cap", "made-up-bks", "made-up-elig", "made-up-drawn", "made-up-panel")}
    info = {"made-up-cap": {"cls": "crunch", "cluster": "made-up/cap-di", "band": "Cap Band", "who": "Cap Band",
                            "set": "cap1"},
            "made-up-bks": {"cls": "crunch", "mild": False, "cluster": "made-up/bks-di", "band": "BKS", "who": "BKS",
                            "set": "bks"},
            "made-up-elig": {"cls": "crunch", "mild": False, "cluster": "goat/made-up-elig", "band": "GOAT player2",
                             "who": "GOAT player2", "set": "goat"},
            "made-up-drawn": {"cls": "crunch", "mild": False, "cluster": "goat/made-up-drawn", "band": "GOAT player1",
                              "who": "GOAT player1", "set": "goat"},
            "made-up-panel": {"cls": "crunch", "cluster": "made-up/panel-di", "band": "The Laminar Flow",
                              "who": "The Laminar Flow", "set": "cap1"}}
    lab[("made-up-cap-on-board", "pr12")] = {"settings": {}, "output_key": "made-up-cap-on-board|pr12",
                                              "sha": "b" * 64, "which": False}
    info["made-up-cap-on-board"] = {"cls": "clean", "cluster": "goat/made-up-drawn", "band": "GOAT player1",
                                    "who": "GOAT player1", "set": "cap1"}
    lab[("made-up-panel-unit", "pr12")] = {"settings": {}, "output_key": "made-up-panel-unit|pr12", "sha": "c" * 64,
                                           "which": False}
    info["made-up-panel-unit"] = {"cls": "crunch", "cluster": "panel/made-up/elig", "band": "Panel Band",
                                  "who": "Panel Band", "set": "panel", "mild": False}
    out, left = P.label_pool(lab, info, set(), set(), {"goat/made-up-elig", "goat/made-up-drawn",
                                                       "panel/made-up/elig"})
    assert [x["unit"] for x in out] == ["made-up-cap", "made-up-cap-on-board"]   # a capture label on a board DI stays
    assert left == {"a GOAT, BKS or panel label on a board DI file (review A, A2, as scoped)": 3,
                    "a label of a board band (review A, A2)": 2}


def test_a_stem_with_no_build_row_is_built_again(tmp_path, monkeypatch):
    """Review A, A3: done means the build row exists; a stem left by a kill before its row is rebuilt."""
    monkeypatch.setattr(P, "pid_alive", lambda pid: False)
    built = []
    rows = {"made-up-1"}
    (tmp_path / "stems").mkdir()
    (tmp_path / "stems" / "made-up-2.npy").write_text("left by a kill")        # a stem with no row
    k = P.worker_loop(["made-up-1", "made-up-2", "made-up-3"], lambda i: i in rows, tmp_path / "claims", 7,
                      built.append)
    assert built == ["made-up-2", "made-up-3"] and k == 2
    src = pathlib.Path(P.__file__).read_text()
    assert "lambda i: i in done or done_marker(" in src and 'f"{i}.npy").exists(), pth["claims"]' not in src


def test_the_pools_level_screen_drops_and_counts_the_misses():
    wins = [{"id": f"made-up-{i}", "group": "one" if i < 3 else "two"} for i in range(5)]
    rows = {f"made-up-{i}": {"lufs": -22.9, "problems": []} for i in range(5)}
    rows["made-up-1"] = {"lufs": -23.1, "problems": ["-23.1 LUFS, not -22.9 +- 0.1"]}
    rows["made-up-4"] = {"lufs": -23.01, "problems": ["-23.01 LUFS, not -22.9 +- 0.1"]}
    kept, dropped = P.level_drops(wins, rows)
    assert [w["id"] for w in kept] == ["made-up-0", "made-up-2", "made-up-3"]
    assert [(d["id"], d["group"]) for d in dropped] == [("made-up-1", "one"), ("made-up-4", "two")]
    with pytest.raises(SystemExit, match="no measured row"):
        P.level_drops(wins + [{"id": "made-up-x", "group": "one"}], rows)
    np = pytest.importorskip("numpy")
    assert P.window_target_problems(np.zeros(P.N_DI, np.float32), -23.0) == []            # the rule: within 0.1
    assert P.window_target_problems(np.zeros(P.N_DI, np.float32), -23.001)                 # misses by 0.001


def test_the_pools_backing_screen_reads_the_banks_own_panned_mix(monkeypatch):
    np = pytest.importorskip("numpy")
    import soundfile as sf_mod

    calls = []

    def fake_bank(sec):
        calls.append(sec)
        arr = np.zeros((P.N_SEC, 2))
        if sec["start_s"] == 0.0:                        # active on both halves
            arr[:] = 0.1
        elif sec["start_s"] == 10.0:                     # half A silent in the mix the bank builds; at 20 s all of it
            arr[P.N_SEC // 2:] = 0.1
        return arr, {}

    monkeypatch.setattr(P, "bank_section", fake_bank)

    class Info:
        duration = 35.0

    monkeypatch.setattr(sf_mod, "info", lambda path: Info())
    from learn import cc_pool as CP

    key = next(k for k, v in CP.RELEASED.items() if v[1] == T.BACKING_BANDS["one"][0])
    scan = {str(CP.REFS / CP.RELEASED[key][3]): {"stems": {"01_Kick.wav": {"pass": True, "class": "drums"}}}}
    out, _ = P.backing_sections("one", None, scan, re.compile("click"), set())
    sk = P.session_key(CP.RELEASED[key][0], key)
    assert out[sk]["sections"] == [0.0] and [c["start_s"] for c in calls[:3]] == [0.0, 10.0, 20.0]
    assert calls[0]["sid"] == P.h12(f"{sk}@0.0")        # the same section id the plan and the bank use


def test_render_lag_drops_take_each_render_outside_the_band(tmp_path):
    lags = {"made-up-a": 55, "made-up-b": 39, "made-up-c": 121, "made-up-d": None, "made-up-e": 120, "made-up-f": 40}
    assert P.render_lag_drops(lags) == ["made-up-b", "made-up-c", "made-up-d"]
    assert P.p3_dropped(tmp_path) == set()
    (tmp_path / "p3-drops.json").write_text(json.dumps({"dropped": ["made-up-b"]}))
    assert P.p3_dropped(tmp_path) == {"made-up-b"}


def test_the_no_limits_rule_is_recorded():
    d = T.calibration_declaration()["no_limits"]
    assert "user's standing rule" in d["by"] and "real faults only" in d["stops"] and "never a stop" in d["reports"]


def test_a_finished_workers_pairs_are_never_rebuilt_by_its_sibling(tmp_path, monkeypatch):
    """2026-12-02: the MPS worker finished and exited; its claims looked stale and the CPU worker rebuilt 384 finished
    pairs. A done marker, written after the row, keeps every finished pair from every worker."""
    alive = {101: True, 102: True}
    monkeypatch.setattr(P, "pid_alive", lambda pid: alive[pid])
    ids = [f"made-up-{i:02d}" for i in range(20)]
    a = []
    P.worker_loop(ids, lambda i: False, tmp_path / "claims", 101, a.append)       # worker A builds everything ...
    alive[101] = False                                                            # ... and exits
    b = []
    P.worker_loop(list(reversed(ids)), lambda i: False, tmp_path / "claims", 102, b.append)   # B's start-time set is
    assert a == ids and b == []                                                    # empty: it must still build none
    (tmp_path / "claims" / "made-up-xx").write_text("101")                         # a dead worker's unfinished claim
    assert P.claim(tmp_path / "claims", "made-up-xx", 102)                         # is still taken over


def test_reconcile_keeps_the_row_that_matches_the_file():
    rows = [{"id": "x", "device": "mps", "stem_sha256": "a" * 64}, {"id": "x", "device": "cpu", "stem_sha256": "b" * 64}]
    assert P.reconcile_choice("b" * 64, rows)["device"] == "cpu"
    assert P.reconcile_choice("a" * 64, rows)["device"] == "mps"
    assert P.reconcile_choice("c" * 64, rows) is None and P.reconcile_choice("a" * 64, []) is None


def test_reconcile_writes_one_row_a_pair_that_stands_over_the_workers_rows(tmp_path):
    np = pytest.importorskip("numpy")
    import argparse as AP

    (tmp_path / "rows").mkdir()
    (tmp_path / "stems").mkdir()
    plan = {"pairs": [{"id": "made-up-a"}, {"id": "made-up-b"}]}
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    (tmp_path / "rows" / "render-0of1.jsonl").write_text("".join(json.dumps({"id": i}) + "\n" for i in ("made-up-a",
                                                                                                         "made-up-b")))
    for i, v in (("made-up-a", 1.0), ("made-up-b", 2.0)):
        P.save_array(tmp_path / "stems" / f"{i}.npy", np.full(10, v, np.float32))
    sha = {i: B.file_sha(tmp_path / "stems" / f"{i}.npy") for i in ("made-up-a", "made-up-b")}
    mps = [{"id": "made-up-a", "device": "mps", "stem_sha256": sha["made-up-a"], "problems": []},
           {"id": "made-up-b", "device": "mps", "stem_sha256": "0" * 64, "problems": []}]
    cpu = [{"id": "made-up-b", "device": "cpu", "stem_sha256": sha["made-up-b"], "problems": []}]
    (tmp_path / "rows" / "build-mps.jsonl").write_text("".join(json.dumps(r) + "\n" for r in mps))
    (tmp_path / "rows" / "build-cpu.jsonl").write_text("".join(json.dumps(r) + "\n" for r in cpu))
    P.cmd_reconcile(AP.Namespace(root=str(tmp_path), device="cpu"))
    rows = P.rows_of(tmp_path, "build")
    assert rows["made-up-a"]["device"] == "mps" and rows["made-up-b"]["device"] == "cpu"   # the file's own row stands
    assert all(rows[i]["reconciled"] for i in rows)
    assert P.done_marker(tmp_path / "claims", "made-up-b").exists()
