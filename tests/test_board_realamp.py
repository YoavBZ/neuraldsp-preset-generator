"""T-C's census rules (`learn/board_realamp.py`) and its seal row (`learn/board_realamp_run.py`; the next-tracks plan's
C1 as amended; ledger `board` `phase_board_realamp`). Pure tests on made-up parts; the window rule's tests need numpy
(behind importorskip). Test names, bands and titles are plainly made up."""

import json

import pytest

from learn import board as B
from learn import board_realamp as RA
from learn import board_rebuild as RB


def _part(i, **kw):
    p = {"id": f"made-up-{i}", "tier": "label", "set": 12, "band": "Made Up Band", "session": f"madeupsession{i}",
         "title": f"Made Up Song {i}", "source": "cambridge", "no_mix": False, "same_take": True, "cls": "clean",
         "sealed": [], "released": None, "band_out": False, "metal": False, "left_out": None, "report_only": False,
         "folds": [0, 1, 2, 3], "brd_model_take": False, "files_ok": True, "windows": {"di_active": 5, "silent": 3}}
    p.update(kw)
    return p


def test_tokens_match_catalogue_keys_and_paths():
    assert RA.session_token("cambridge/Made_UpSong_Full/Made_UpSong_Full/01_ElecGtr1DI.wav") == "madeupsongfull"
    assert RA.session_token("set5/Made_UpSong_Full/22_ElecGtr2aDI.wav") == "madeupsongfull"
    assert RA.session_token("/x/telefunken/Made Up - Song LFTL/GTR DI.wav") == "madeupsonglftl"
    assert RA.di_key("sets-1-2/Made_UpSong_Full/31_ElecGtr3DI.wav") == ("madeupsongfull", "31_elecgtr3di.wav")
    assert RA.norm("It's My Right!") == "itsmyright"


def test_leak_free_folds_follow_k3():
    fo = {"Made Up Band": 1}
    assert RA.leak_free_folds("Made Up Band", fo) == [1] and RA.leak_free_folds("Other Band", fo) == [0, 1, 2, 3]
    assert RA.fold_group([0, 1, 2, 3]) == "fold 2" and RA.fold_group([0]) == "fold 0"
    assert RA.fold_group([3]) == "fold 1 or 3 only" and RA.fold_group([]) == "none"


def test_sealed_hits_read_every_list():
    lists = {"V-real": {"Band V"}, "NS": {"bands": {"Band N"}, "sessions": {"nssession"}},
             "reserve": {("s", "a.wav")}, "route-3 fresh draw": {("s", "b.wav")}, "ladder-ear sitting 2": {("s", "c.wav")},
             "R1": {"madeupsong"}}
    base = {"band": "Free", "session": "s", "di_key": ["s", "z.wav"], "title": "Other"}
    assert RA.sealed_hits(base, lists) == []
    assert RA.sealed_hits({**base, "band": "Band V"}, lists) == ["V-real"]
    assert RA.sealed_hits({**base, "session": "nssession"}, lists) == ["NS"]
    for f, name in (("a.wav", "reserve"), ("b.wav", "route-3 fresh draw"), ("c.wav", "ladder-ear sitting 2")):
        assert RA.sealed_hits({**base, "di_key": ["s", f]}, lists) == [name]
    assert RA.sealed_hits({**base, "title": "Made Up Song"}, lists) == ["R1"]


def test_verdict_orders_every_reason_and_skips_unread_windows():
    assert RA.verdict(_part(0)) == []
    flips = {"source": "guitar-techs", "no_mix": True, "same_take": False, "cls": "high-gain", "sealed": ["V-real"],
             "released": "released", "band_out": True, "metal": True, "left_out": "why", "report_only": True,
             "folds": [], "brd_model_take": True}
    for (k, v), reason in zip(flips.items(), RA.REASONS):
        assert RA.verdict(_part(0, **{k: v})) == [reason], k
    assert RA.verdict(_part(0, metal=True, windows=None)) == ["catalogue metal"]     # out before the window rule
    assert RA.verdict(_part(0, files_ok=False)) == [RA.FILES]
    assert RA.verdict(_part(0, windows={"di_active": 0, "silent": 0})) == [RA.NO_DI_WINDOW]
    assert RA.verdict(_part(0, windows={"di_active": 4, "silent": 0})) == [RA.NO_SILENT_WINDOW]
    assert RA.verdict(_part(0, windows=None)) == [RA.NO_DI_WINDOW]                    # usable needs a read window


def test_the_session_cap_and_the_counts_by_tier_scope():
    parts = [_part(i, session="one", tier="label") for i in range(3)] + \
        [_part(10, session="two", tier="held13", cls="crunch", folds=[3]),
         _part(11, session="three", tier="set45"), _part(12, session="four", tier="label", metal=True)]
    kept, dropped = RA.cap_sessions([p for p in parts if not RA.verdict(p)])
    assert len([k for k in kept if k.startswith("made-up-") and int(k.split("-")[-1]) < 3]) == B.GROUP_MAX
    assert dropped == {"one": ["made-up-2"]}
    c = RA.count_rows(parts)
    assert c["label"]["by_class"] == {"clean": 2, "crunch": 0}
    assert c["label+held13"]["by_class"] == {"clean": 2, "crunch": 1}
    assert c["all"]["by_class"] == {"clean": 3, "crunch": 1} and c["all"]["sessions"] == 3
    assert c["all"]["by_class_fold"]["crunch"]["fold 1 or 3 only"] == 1
    assert RA.count_rows(parts, with_folds_13=False)["all"]["by_class"] == {"clean": 3, "crunch": 0}
    assert c["all"]["fold2_only_row"] == {"clean": 3, "crunch": 0}
    assert RA.by_tier(parts)["held13"]["crunch"]["fold 1 or 3 only"] == 1
    r = RA.reason_counts(parts)
    assert r["label"]["parts"] == 4 and r["label"]["first"] == {"catalogue metal": 1}


def test_the_fold_record_check_flags_a_pick_on_its_own_bands():
    fo = {"Band A": 1, "Band B": 0, "Band C": 3}
    good = {1: {"sep": {"val": [{"band": "Band B"}, {"band": "Band C"}], "train": [{"band": "Band B"}]}}}
    assert RA.fold_record_problems(good, fo) == []
    bad = {1: {"sep": {"val": [{"band": "Band A"}], "train": []}}}
    assert "its own fold" in RA.fold_record_problems(bad, fo)[0]


def test_folds_1_and_3_are_pinned_apart_from_the_sealed_nets():
    assert set(RB.NETS) == {0, 2} and set(RB.NETS_REAL) == {1, 3}
    assert all(B.SHA.match(v) for v in RB.NETS_REAL.values()) and "none" in RB.NETS_REAL_REEQ
    assert RB.pinned_net(2) == RB.NETS[2] and RB.pinned_net(3) == RB.NETS_REAL[3] and RB.pinned_net(4) is None


def test_pick_window_takes_the_middle_of_the_longest_run():
    assert RA.pick_window([]) is None
    assert RA.pick_window([0.0, 0.5, 1.0, 5.0, 5.5, 6.0, 6.5, 7.0]) == 6.0
    assert RA.pick_window([3.0]) == 3.0


def test_the_window_rule_on_made_up_frames():
    np = pytest.importorskip("numpy")
    n = 400
    di = np.full(n, -20.0)
    di[150:250] = -90.0                                   # 10 s of silence in the DI
    band = np.full(n, -10.0)
    vocal = np.full(n, -40.0)                             # bleed: 30 dB under the band
    vocal[0:120] = -15.0                                  # singing over the first 12 s
    w = RA.windows(di, [vocal], band)
    assert w["frames"] == n
    assert 0.0 in w["di_active"] and 30.0 in w["di_active"]
    assert 10.0 not in w["di_active"] and 15.0 not in w["di_active"]       # the DI silent over half B, or all of it
    assert 0.0 not in w["silent"] and 30.0 in w["silent"]
    assert min(w["silent"]) * 10 >= 120 - 100 * RA.SING_SHARE            # at most 5% of the frames sing
    assert RA.windows(di, [], band)["silent"] == RA.windows(di, [], band)["di_active"]
    assert RA.di_active(np.full(100, -70.0)) is False      # under the floor: silence


def test_session_bleed_and_fit():
    np = pytest.importorskip("numpy")
    di = np.concatenate([np.full(50, 1.0), np.full(50, 1e-9)])
    amp = np.concatenate([np.full(50, 1.0), np.full(50, 1e-3)])
    assert RA.session_bleed_db(amp, di) == pytest.approx(-30.0, abs=0.01)
    assert RA.session_bleed_db(amp, np.full(100, 1.0)) is None
    f = RA.fit_to(4)
    assert list(f(np.ones(2))) == [1, 1, 0, 0] and list(f(np.ones(6))) == [1, 1, 1, 1]


def test_the_seal_row_holds_counts_and_hashes_only():
    from learn import board_realamp_run as M
    from tests.test_board_rebuild2 import _private_words

    parts = [_part(0), _part(1, cls="crunch", tier="held13")]
    counts = RA.count_rows(parts)
    power = {s: {c: {"n": r["by_class"][c], "power": {"0.75": 0.5}, "note": None} for c in RA.CLASSES}
             for s, r in counts.items()}
    body = {"date": "2026-12-05", "commit": "c" * 40, "schema": M.SCHEMA, "counts": counts,
            "counts_without_folds_1_3": counts, "counts_if_vocals_left_to_the_scope_page": counts,
            "counts_if_released_bands_were_allowed": counts, "by_tier": RA.by_tier(parts),
            "power": power, "power_without_folds_1_3": power, "power_fold2_only_row": power,
            "power_if_vocals_left_to_the_scope_page": power, "power_if_released_bands_were_allowed": power,
            "reasons": RA.reason_counts(parts), "sealed_overlap_of_counted": 0, "runtime_s": 1.0,
            "fold_evidence": {"problems": [], "pinned_match": True}}
    row = M.seal_row(body, "a" * 64)
    text = json.dumps(row)
    assert row["counts"]["all"] == {"clean": 1, "crunch": 1} and row["sealed_overlap_of_counted"] == 0
    assert "Made Up" not in text and "made-up" not in text
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(text, _private_words(), patterns=hexless) == []


def test_the_census_seal_is_in_the_ledger_after_its_declaration_and_public_safe():
    from tests.test_board_rebuild2 import _private_words

    doc = json.loads((B.REPO / B.LEDGER_PATH).read_text())
    e = next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)
    if B.KEY_REALAMP_CENSUS not in e:
        pytest.skip("the census is not sealed yet")
    row = e[B.KEY_REALAMP_CENSUS]
    ks = list(e)
    assert ks.index(B.KEY_REALAMP_CENSUS) > ks.index(B.KEY_REALAMP)
    assert B.SHA.match(row["sha256"]) and row["renders"] == 0 and row["downloads"] == 0
    assert row["sealed_overlap_of_counted"] == 0 and row["fold_record_check"]["problems"] == []
    assert row["fold_record_check"]["pinned_nets_match"] is True
    assert row["fold_record_check"]["nets_real_sha256"] == {str(k): v for k, v in RB.NETS_REAL.items()}
    c = row["counts"]
    for cls in RA.CLASSES:                                   # cumulative scopes never shrink
        assert c["label"][cls] <= c["label+held13"][cls] <= c["all"][cls]
        assert row["counts_without_folds_1_3"]["all"][cls] <= c["all"][cls]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(row, ensure_ascii=False), _private_words(), patterns=hexless) == []
