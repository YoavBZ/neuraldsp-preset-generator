"""brd-delay's twins (`learn/board_delay_twins.py`, unit U3) on made-up bank pairs and factory files: the factory split
(the held-out files out, halved, disjoint), a batch's slots, the seeded draw (one twin a window, a fresh window first,
labels with time effects refused), the two forms differing only in the delay block, the leak test (B7) with the
label-source overlap beside (N5), the render's bit-exact repeat and a silent render's stop, and DLT from the batch
curve. Zero renders."""

import collections

import pytest

from learn import board_delay as D
from learn import board_delay_twins as TW
from learn import board_fx as F

DELAY = {"delay/delayActive": "true", "delay/delayTime": "350", "delay/delayMix": "0.3", "delay/delayFeedback": "0.3",
         "delay/delaySync": "0", "delay/delaySyncNote": "4", "delay/delayPingPong": "false", "delay/delayWidth": "0"}
REVERB = {"reverb/reverbActive": "true", "reverb/reverbMix": "0.2", "reverb/reverbDecay": "0.4"}


def _off():
    return {"delay/delayActive": "false", "reverb/reverbActive": "false", "tremolo/tremoloActive": "false",
            F.SECTION_KEY: "false"}


def _factory():
    out = {}
    for i in range(12):
        s = _off()
        s.update({k: v for k, v in DELAY.items()})
        s[F.SECTION_KEY] = "true"
        if i % 3 == 0:
            s.update(REVERB)
        out[f"Fac{i:02d}.xml"] = s
    out["Dry.xml"] = _off()
    return out


def _pairs(n=40, windows=30):
    return [{"id": f"p{i:03d}", "window": f"w{i % windows:03d}", "di": f"Di{i % windows}", "session": f"Sess{i % 4}",
             "sid": f"s{i % 6}", "label_key": f"lab{i % 9}", "label_cluster": f"Lab{i % 9}"} for i in range(n)]


def _label():
    s = _off()
    s.update({"delay/delayTime": "300", "delay/delayMix": "0.2", "delay/delayFeedback": "0.2", "delay/delaySync": "1",
              "delay/delaySyncNote": "4", "delay/delayPingPong": "true", "delay/delayWidth": "40",
              "reverb/reverbMix": "0.1", "reverb/reverbDecay": "0.2", "amp/gain": "4"})
    return s


def test_the_factory_split_leaves_the_held_out_files_out():
    fac = _factory()
    tw, pg = TW.factory_split(fac, ["Fac00.xml", "Fac01.xml"])
    assert not set(tw) & set(pg) and len(tw) == len(pg) == 5
    assert "Fac00.xml" not in tw + pg and "Dry.xml" not in tw + pg
    assert TW.factory_split(fac, ["Fac00.xml", "Fac01.xml"]) == (tw, pg)


def test_a_batch_has_its_declared_slots():
    s = TW.batch_slots(0)
    assert len(s) == D.BATCH
    c = collections.Counter((k, lv) for k, lv, _ in s)
    assert c == {("factory", "shipped"): 50, ("factory", "reduced"): 50, ("uniform", None): 100}
    assert sum(1 for *_, rv in s if rv) == TW.REVERB_PER_BATCH
    assert TW.batch_slots(0) == s and TW.batch_slots(1) != s


def test_the_draw_takes_one_twin_a_window_and_refuses_bad_labels(monkeypatch):
    monkeypatch.setattr(F, "block_settings", lambda fac, eff, lv, tempo=None, tables=None:
                        {k: v for k, v in fac.items() if k.split("/")[0] in eff and k != F.SECTION_KEY})
    fac = _factory()
    tw, _ = TW.factory_split(fac, [])
    pairs = _pairs()
    bad = {"lab0"}
    got = TW.twin_draw(pairs, 0, fac, tw, {}, label_ok=lambda k: "time effects on" if k in bad else None, n=20)
    assert len(got) == 20 and len({t["window"] for t in got}) == 20
    assert not any(t["label_key"] in bad for t in got) and all(t["file"] in tw for t in got)
    assert got == TW.twin_draw(pairs, 0, fac, tw, {}, label_ok=lambda k: "x" if k in bad else None, n=20)
    nxt = TW.twin_draw(pairs, 1, fac, tw, {}, used_windows={t["window"] for t in got}, n=10)
    assert not {t["window"] for t in nxt} & {t["window"] for t in got} and not any(t["window_reused"] for t in nxt)
    with pytest.raises(SystemExit, match="needed"):
        TW.twin_draw(pairs, 0, fac, tw, {}, n=31)


def test_a_uniform_block_is_in_range_and_unsynced():
    import random

    for i in range(50):
        b = TW.uniform_block(DELAY, random.Random(i))
        assert 60.0 <= float(b["delay/delayTime"]) <= 800.0 and 0.04 <= float(b["delay/delayMix"]) <= 0.60
        assert 0.0 <= float(b["delay/delayFeedback"]) <= 0.60 and b["delay/delaySync"] == "0"


def test_the_two_forms_differ_only_in_the_delay_block():
    dry, wet = TW.forms_of(_label(), DELAY)
    assert TW.forms_differ_only_in_delay(dry, wet) == [] and dry["delay/delayActive"] == "false"
    assert wet["delay/delayActive"] == "true" and wet["amp/gain"] == "4"
    dry2, wet2 = TW.forms_of(_label(), DELAY, REVERB)
    assert dry2["reverb/reverbActive"] == "true" and wet2["reverb/reverbActive"] == "true"
    assert TW.forms_differ_only_in_delay(dry2, wet2) == []
    on = {**_label(), "reverb/reverbActive": "true"}
    with pytest.raises(SystemExit, match="time effects"):
        TW.forms_of(on, DELAY)
    with pytest.raises(SystemExit, match="lacks"):
        TW.forms_of(_label(), {**DELAY, "delay/delayNew": "1"})


def test_the_leak_test_covers_di_files_and_sessions():
    twins = [{"twin": "a", "di": "DiX@3", "session": "x/SessA_Full", "label_cluster": "Pool1"},
             {"twin": "b", "di": "pool1", "session": "SessB", "label_cluster": "Other"},
             {"twin": "c", "di": "DiY", "session": "set5/PoolSess_Full", "label_cluster": "Other"}]
    hits, labels = TW.leak_hits(twins, ["Pool1@0"], ["cambridge/PoolSess_Full"])
    assert len(hits) == 2 and any(h.startswith("b:") for h in hits) and any(h.startswith("c:") for h in hits)
    assert labels == 1
    with pytest.raises(SystemExit, match="leaks"):
        TW.draw_doc(twins, ["Pool1@0"], ["PoolSess"], [], [])
    one = [{**twins[0], "kind": "factory", "level": "shipped", "reverb": None, "window_reused": False}]
    doc = TW.draw_doc(one, ["Pool1@0"], ["PoolSess"], ["Fac01.xml"], ["Fac00.xml"])
    assert doc["leak"]["label_source_overlap"] == 1 and doc["renders"] == 4


def test_the_render_repeat_must_be_bit_exact():
    np = pytest.importorskip("numpy")
    t = {"twin": "t1", "delay": DELAY, "reverb": None}
    lab = {"select": 1, "settings": _label()}
    calls = []

    def steady(make, di, doc, pre):
        calls.append(doc["settings"]["delay/delayActive"])
        return np.full(100, 0.1 if doc["settings"]["delay/delayActive"] == "true" else 0.2)

    ys, rep = TW.render_twin(t, lab, np.zeros(100, np.float32), None, steady, repeat=True)
    assert rep["equal"] and calls == ["false", "true", "true"] and set(ys) == {"dry", "wet"}
    n = iter(range(10))

    def drifting(make, di, doc, pre):
        return np.full(100, 0.1 + 1e-6 * next(n))

    with pytest.raises(SystemExit, match="bit-exact"):
        TW.render_twin(t, lab, np.zeros(100, np.float32), None, drifting, repeat=True)
    with pytest.raises(SystemExit, match="silent"):
        TW.render_twin(t, lab, np.zeros(100, np.float32), None, lambda *a: np.zeros(100))


def test_the_batch_keys():
    assert TW.twin_key(None) == D.KEY_TWINS and TW.twin_key(1) == D.KEY_TWINS
    assert TW.twin_key(2) == D.KEY_TWINS + "_b2"
    assert TW.draw_path(0).name == "draw.json" and TW.draw_path(3).name == "draw-b3.json"
