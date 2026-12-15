"""brd-tame's Phase 1 (`learn/board_tame_built.py`, TMK in `learn/board_tame.py`): the TMK table and its actions with
their guards, the read on made-up songs, the group rows, the declaration and the guards, and one song's trim and score
on a made-up data root with a stub renderer and judge. Test keys and tags are plainly made up; numpy behind
importorskip."""

import json
import math

import pytest

from learn import board_tame as T
from learn import board_tame_built as TB
from learn import board_tame_run as TR

from tests.test_board_tame import LISTS, _search, _Stub, _stub_cen   # noqa: F401  (the stub world)

TQ = (lambda df: 2.0)                              # a fixed t quantile: the pure reads need no table


def _iv(ds):
    from learn import product_stock as S

    return S.interval(ds, TQ)


# --- the table, its actions, the read ----------------------------------------------------------------------------------------

def test_the_tmk_table_and_its_actions_pass_their_guards():
    assert T.tmk_table_problems() == [] and T.tmk_action_problems() == []
    assert [c["code"] for c in T.TMK_TABLE] == [T.TMK_KEEPS, T.TMK_COSTS, T.TMK_OPEN]
    assert T.ROWS == ("control", "trim-0.05", "trim-0.025", "trim-0.1", "eq-back", "level-back")


@pytest.mark.parametrize("read,code", [
    ({"mean": 0.0, "lo90": -0.05, "hi90": 0.05}, T.TMK_KEEPS),
    ({"mean": 0.05, "lo90": 0.0, "hi90": 0.0999}, T.TMK_KEEPS),           # the mean at +0.05 keeps
    ({"mean": 0.05, "lo90": 0.0, "hi90": 0.10}, T.TMK_OPEN),              # the upper end at +0.10 does not
    ({"mean": 0.0501, "lo90": 0.001, "hi90": 0.2}, T.TMK_COSTS),
    ({"mean": 0.08, "lo90": 0.0, "hi90": 0.16}, T.TMK_OPEN),              # the interval touches 0
    ({"mean": 0.08, "lo90": -0.01, "hi90": 0.17}, T.TMK_OPEN),
    ({"mean": -0.2, "lo90": -0.4, "hi90": 0.0}, T.TMK_KEEPS),             # better than the stored answer keeps
    ({"mean": None, "lo90": None, "hi90": None}, T.TMK_OPEN),
    ({"mean": 0.0, "lo90": -math.inf, "hi90": math.inf}, T.TMK_OPEN),     # one song
    ({}, T.TMK_OPEN),
])
def test_tmk_codes(read, code):
    assert T.tmk_code(read) == code


def test_tmk_actions():
    a = T.tmk_action
    assert a(T.TMK_KEEPS, T.TMK_COSTS)["action"] == "ship-0.05"             # the low rung is not read on a keep
    assert a(T.TMK_COSTS, T.TMK_KEEPS)["action"] == "ship-0.025"
    assert a(T.TMK_COSTS, T.TMK_COSTS)["action"] == "as-shipped"
    assert a(T.TMK_COSTS, T.TMK_OPEN)["action"] == "stop"
    assert a(T.TMK_OPEN, T.TMK_KEEPS)["action"] == "stop" and "reserve" in a(T.TMK_OPEN, None)["then"]


def _song(cls, entry_b, low_b=None, ok=True, ctl=2.0):
    j = {r: {"A": ctl, "B": ctl} for r in T.ROWS}
    j[T.rung_row(0.05)] = {"A": ctl, "B": entry_b}
    j[T.rung_row(0.025)] = {"A": ctl, "B": ctl if low_b is None else low_b}
    return {"set": "x", "cls": cls, "control_ok": ok, "j0": j, "carrier_loss": {T.rung_row(0.05): 0.04}}


def test_the_read_per_class_drops_a_failed_control_and_keeps_the_rest():
    songs = {f"c{i}": _song("clean", 2.0 * math.exp(0.01 * (i % 3 - 1))) for i in range(6)}
    songs["c-bad"] = _song("clean", 9.0, ok=False)                          # dropped: would cost alone
    songs.update({f"k{i}": _song("crunch", 2.0 * math.exp(0.3 + 0.02 * (i % 2)), 2.0 * math.exp(0.2 + 0.01 * i))
                  for i in range(5)})
    out = T.tmk_read(songs, {"c0": "s1", "c1": "s1"}, TQ)["classes"]
    c, k = out["clean"], out["crunch"]
    assert c["entry_code"] == T.TMK_KEEPS and c["action"] == "ship-0.05" and c["dropped"] == ["c-bad"]
    assert c["readable"] == 6 and "c-bad" not in c["reads"]["trim-0.05"]["d"]
    assert c["reads"]["trim-0.05"]["by_session"]["clusters"] == 5 and c["reads"]["trim-0.05"]["jackknife"]["same"]
    assert c["n3"]["c0"]["carrier_loss"] == 0.04 and c["low_code"] is None
    assert k["entry_code"] == T.TMK_COSTS and k["low_code"] == T.TMK_COSTS and k["action"] == "as-shipped"


def test_a_non_finite_score_reads_open():
    songs = {f"c{i}": _song("clean", 2.0) for i in range(4)}
    songs["c0"]["j0"][T.rung_row(0.05)]["B"] = math.inf
    assert T.tmk_read(songs, None, TQ)["classes"]["clean"]["entry_code"] == T.TMK_OPEN


def test_the_group_rows_put_back_only_their_group():
    amp = "ac20"
    start = {**{b: "0" for b in T.eq_bands(amp)}, T.LOCK_KNOB[amp]: "0.5", "x/y": "1"}
    ans = {**start, T.eq_bands(amp)[2]: "12", T.LOCK_KNOB[amp]: "0.1", "x/y": "2"}
    eq, ch = T.group_row(ans, start, amp, "eq-back")
    assert ch == [T.eq_bands(amp)[2]] and eq[T.LOCK_KNOB[amp]] == "0.1" and eq["x/y"] == "2"
    lv, ch = T.group_row(ans, start, amp, "level-back")
    assert ch == [T.LOCK_KNOB[amp]] and lv[T.eq_bands(amp)[2]] == "12"
    assert T.eq_at_12(ans, amp) == 1 and T.eq_at_12({b: "-12.0" for b in T.eq_bands(amp)}, amp) == 9


# --- the declaration and the guards --------------------------------------------------------------------------------------------

def test_the_declaration_and_its_refusal():
    d = T.trim_declaration()
    assert json.loads(json.dumps(d)) == d and d == T.trim_declaration()
    assert d["keys"] == {"declaration": "phase_board_tame_trim", "records": T.KEY_TRIM_RECORDS,
                         "outcome": T.KEY_TRIM_OUTCOME}
    assert TB.declared_refusal({}) and TB.declared_refusal({T.KEY_TRIM: {**d, "rows": {}}})
    assert TB.declared_refusal({T.KEY_TRIM: json.loads(json.dumps(d))}) is None


def test_writes_stay_under_board_tame_trim(tmp_path):
    assert TB.write_refusal(tmp_path / "board-tame" / "trim" / "x.json", tmp_path) is None
    for bad in (tmp_path / "board-tame" / "released" / "x.json", tmp_path / "board-realamp" / "x.json"):
        assert TB.write_refusal(bad, tmp_path)
        with pytest.raises(SystemExit):
            TB.save_once(bad, {}, tmp_path)


def test_the_read_waits_for_the_records_seal():
    assert TB.records_refusal({}, "a" * 64)
    assert TB.records_refusal({T.KEY_TRIM_RECORDS: {"sha256": "b" * 64}}, "a" * 64)
    assert TB.records_refusal({T.KEY_TRIM_RECORDS: {"sha256": "a" * 64}}, "a" * 64) is None


def test_song_problems_name_what_is_not_the_stored_run():
    rec = {"plan_sha256": "p", "lag": 0, "answer": {"select": 0, "settings": {"a/b": "1"}}}
    ep = {"select": 0, "settings": {"a/b": "1"}}
    ok = TB.song_problems("brda-1", "t", rec, ep, {"preset_sha256": TB.preset_sha(ep)}, {"cls": "clean"}, "p", "path")
    assert ok == []
    bad = TB.song_problems("brda-1", "t", {**rec, "plan_sha256": "q"}, {**ep, "settings": {"a/b": "2"}},
                           {"preset_sha256": "x"}, {"cls": "crunch"}, "p", "path")
    assert len(bad) == 4
    assert TB.song_problems("brda-1", "t", {"refused": {"x": 1}}, ep, None, {"cls": "clean"}, "p", "path")


# --- one song on a stub --------------------------------------------------------------------------------------------------------

SET, TAG = "brdd-1", "made-up-song"


def _world(tmp_path, monkeypatch, shift=0.0):
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import board as B
    from learn import board_realamp_run as RAR

    rec = _search(monkeypatch, lock=False, budget=50)
    rec = {**rec, "lag": 0}
    pre = {"amp": "ac20", "select": 0, "cls": "crunch", "settings": dict(rec["start_settings"])}
    pre["settings"]["parameters/outputGain"] = "10.0"
    for p, body in ((TB.record_path(SET, TAG, tmp_path), rec), (TB.model_preset_path(SET, TAG, tmp_path), pre),
                    (TB.entry_preset_path(SET, TAG, tmp_path),
                     B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"]))):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(body))

    def fake_loudness(make, select, settings, amp, cls, dis=None, table=None):
        return {"from": float(settings.get("parameters/outputGain", 10.0)), "to": 12.3, "wanted": 2.3, "short": 0.0,
                "w": 12.3, "lufs": [-20.0, -21.0], "stock": ["a", "b"], "renders": 4}
    monkeypatch.setattr(TR, "loudness", fake_loudness)
    x32 = np.ones(48000 * 12, np.float32)
    inputs = ({"pkey": TAG, "amp": "ac20", "select": 0}, x32, np.zeros(len(x32)),
              {"amp": "ac20", "select": 0, "settings": pre["settings"]}, np.zeros(len(x32)))
    di = np.ones(48000 * 12, np.float32)

    def judge(y):
        v = 1.0 + float(np.mean(np.abs(y)))
        return {"A": v, "B": v}
    control = B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])
    y, _ = RAR.render_card(di, control, _Stub)
    stored = {h: v * math.exp(shift) for h, v in judge(y).items()}
    plan = {"render_path": "stub", "order": [[SET, TAG]], "sets": {SET: {"songs": {TAG: {
        "control_sha256": TB.preset_sha(control), "control_stored": stored, "files": {}}}}}}
    return rec, pre, inputs, plan, (di, judge)


def test_one_song_trims_at_three_rungs_and_scores_six_rows(tmp_path, monkeypatch):
    rec, pre, inputs, plan, parts = _world(tmp_path, monkeypatch)
    body = TB.trim_built(SET, TAG, plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert body["reference"]["ln"] <= 0.005 and set(body["rungs"]) == {T.rung_row(e) for e in T.RUNGS}
    for row, r in body["rungs"].items():
        p = json.loads(TB.preset_path(SET, TAG, row, tmp_path).read_text())
        assert r["kept"] in ("trim", "search_answer") and r["fallback"] is None
        assert p["settings"]["parameters/outputGain"] == "12.3" and TB.preset_sha(p) == r["preset_sha256"]
        tb = r["passes"][-1]["trim"]
        assert tb["loss"] <= r["eps"] + 1e-12
    lo, hi = body["rungs"]["trim-0.025"]["passes"][-1]["trim"], body["rungs"]["trim-0.1"]["passes"][-1]["trim"]
    assert len(hi["left"]) <= len(lo["left"])                                # a wider rung puts back at least as much
    assert TB.trim_built(SET, TAG, plan, tmp_path) == body                   # written once
    sc = TB.score_built(SET, TAG, plan, tmp_path, make=_Stub, log=lambda *a: None, score_parts=parts)
    assert set(sc["rows"]) == set(T.ROWS) and sc["control"]["ok"] and abs(sc["control"]["ln"]["B"]) < 1e-12
    shas = {r["preset_sha256"] for r in sc["rows"].values()}
    assert sc["renders"] == 2 * len(shas)                                    # one render pair a distinct preset
    assert sc["rows"]["eq-back"]["changed"] == sorted(
        k for k in T.eq_bands("ac20") if rec["answer"]["settings"][k] != rec["start_settings"][k])


def test_a_control_off_its_stored_score_drops_the_song(tmp_path, monkeypatch):
    rec, pre, inputs, plan, parts = _world(tmp_path, monkeypatch, shift=0.02)
    TB.trim_built(SET, TAG, plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    sc = TB.score_built(SET, TAG, plan, tmp_path, make=_Stub, log=lambda *a: None, score_parts=parts)
    assert not sc["control"]["ok"]
    songs = TB.read_songs(plan, {(SET, TAG): (TB.read(TB.trim_path(SET, TAG, tmp_path)), sc)})
    assert songs[TAG]["control_ok"] is False


def test_a_reference_miss_gives_brd_models_preset_on_every_rung(tmp_path, monkeypatch):
    rec, pre, inputs, plan, _ = _world(tmp_path, monkeypatch)
    p = TB.record_path(SET, TAG, tmp_path)
    bad = json.loads(p.read_text())
    bad["final_fresh"]["value"] *= math.exp(0.02)
    p.write_text(json.dumps(bad))
    body = TB.trim_built(SET, TAG, plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert body["reference"]["attempt"] == 1
    for row, r in body["rungs"].items():
        assert r["fallback"] == "reference"
        assert json.loads(TB.preset_path(SET, TAG, row, tmp_path).read_text())["settings"] == pre["settings"]


def test_the_records_and_the_summary(tmp_path, monkeypatch):
    rec, pre, inputs, plan, parts = _world(tmp_path, monkeypatch)
    TB.trim_built(SET, TAG, plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    TB.score_built(SET, TAG, plan, tmp_path, make=_Stub, log=lambda *a: None, score_parts=parts)
    TB.save_once(TB.plan_path(tmp_path), plan, tmp_path)
    doc, sha = TB.do_records(tmp_path)
    assert doc["songs"] == 1 and f"{SET}/{TAG}/trim.json" in doc["files"] and f"{SET}/{TAG}/presets/eq-back.json" in \
        doc["files"]
    s = TB.do_summary(tmp_path)["crunch"]
    assert s["songs"] == 1 and s["dropped"] == [] and set(s["rungs"]) == {T.rung_row(e) for e in T.RUNGS}
    assert set(s["ln_B"]) == set(T.ROWS[1:]) and s["reference_misses"] == []
    with pytest.raises(SystemExit):
        TB.do_read(tmp_path, entry={})                                       # not sealed: refused
    out, _ = TB.do_read(tmp_path, entry={T.KEY_TRIM_RECORDS: {"sha256": sha}})
    assert out["classes"]["crunch"]["entry_code"] == T.TMK_OPEN               # one song: no interval
    with pytest.raises(SystemExit):
        TB.do_read(tmp_path, entry={T.KEY_TRIM_RECORDS: {"sha256": sha}})   # read once
