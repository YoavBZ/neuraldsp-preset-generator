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
from learn import echo_asym as EA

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


def test_a_short_factory_time_is_redrawn(monkeypatch):
    monkeypatch.setattr(F, "block_settings", lambda fac, eff, lv, tempo=None, tables=None:
                        {k: v for k, v in fac.items() if k.split("/")[0] in eff and k != F.SECTION_KEY})
    fac = _factory()
    for i in range(0, 12, 2):                                                       # half the files free-run at 44 ms
        fac[f"Fac{i:02d}.xml"]["delay/delayTime"] = "44"
    tw, _ = TW.factory_split(fac, [])
    got = TW.twin_draw(_pairs(), 0, fac, tw, {}, n=30)
    fact = [t for t in got if t["kind"] == "factory"]
    assert fact and all(float(t["delay"]["delay/delayTime"]) >= TW.MIN_TIME_MS for t in fact)
    assert sum(t["short_files_skipped"] for t in fact) > 0
    for f in tw:
        fac[f]["delay/delayTime"] = "44"
    with pytest.raises(SystemExit, match="no twin factory file"):
        TW.twin_draw(_pairs(), 0, fac, tw, {}, n=30)


def _trow(i, source, wet, batch=None, reverb=False):
    import random

    rng = random.Random(f"{i}|{source}|{batch}")
    feats = {k: rng.gauss(0.0, 1.0) + (2.5 if wet else 0.0) for k in ("excess", "prominence", "asym", "support")}
    feats = {k: feats.get(k, rng.gauss(0.0, 1.0)) for k in EA.FEATURES}
    t = rng.uniform(100, 600) if wet else None
    sig = {"time_ms": t if wet else 300.0, "features": feats, "starts": 20}
    return {"id": f"{source}-{batch}-{i}", "source": source, "session": f"S{i % 4}", "di": f"d{i % 6}", "wet": wet,
            "true_ms": t, "true_mix": None, "true_fb": None, "reverb": reverb, "batch": batch,
            "stem": sig, "mix": sig, "exposure_db": -3.0}


def _report_rows():
    rows = [_trow(i, "bank", False) for i in range(40)] + [_trow(i, "e1e", i % 2 == 0) for i in range(40, 80)]
    for b in (0, 1):
        rows += [_trow(i, "twins", i % 2 == 0, batch=b, reverb=i % 5 == 0) for i in range(100 * b, 100 * b + 40)]
    return rows


def test_the_twin_report_checks_on_fixed_rows_and_reads_the_transfer():
    pytest.importorskip("numpy")
    rows = _report_rows()
    chk = TW.batch_check(rows, 1)
    assert chk["rows"] == len(rows) - 40 and chk["added"] == 40
    assert chk["with"]["groups"] == chk["without"]["groups"] == 4
    assert set(chk["without_reverb_twins"]) == {"with", "without"}
    rep = TW.twin_report_of(rows)
    assert rep["batches"] == [0, 1] and len(rep["checks"]) == 1 and rep["checks"][0]["batch"] == 1
    assert rep["dlt"]["code"] in ("DLT-more", "DLT-freeze")
    tr = rep["transfer_e1e_to_twins"]
    assert tr["at_threshold"]["wet"] + tr["at_threshold"]["dry"] == 80 and "B2" in tr["note"]
    one = TW.twin_report_of([r for r in rows if r.get("batch") in (None, 0)])
    assert one["dlt"]["code"] == "DLT-round" and one["checks"] == []


def test_the_first_round_draw_is_sealed_after_the_declaration():
    import json
    import pathlib

    from learn import board as B

    doc = json.loads((pathlib.Path(__file__).resolve().parents[1] / B.LEDGER_PATH).read_text())
    e = next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)
    ks = list(e)
    d = e[D.KEY_TWINS]
    assert ks.index(D.KEY_TWINS) > ks.index(D.KEY) and d["renders"] == 0 and d["seed"] == D.SEED_TWINS
    assert d["sha256"].startswith("e2cdeeee") and d["batches"] == list(range(D.FIRST_ROUND))
    assert d["counts"]["twins"] == D.BATCH * D.FIRST_ROUND == sum(d["counts"]["by_kind"].values())
    assert d["counts"]["reverb_on_both"] == TW.REVERB_PER_BATCH * D.FIRST_ROUND and d["leak"]["hits"] == 0
    assert TW.MIN_TIME_MS <= d["wet_time_ms"]["min"] and d["wet_time_ms"]["max"] <= 800.0
    assert d["renders_next"] == TW.RENDERS_PER_TWIN * d["counts"]["twins"]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
