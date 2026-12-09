"""brd-delay's census and page draw (`learn/board_delay_page.py`, unit U5) on made-up pool rows: the pool's folds, the
supply by tier (fold-0 clean less E1e's DI files; each DI file in its first tier), the sessions a fresh page may use,
the projection and whether route 3 would be needed (reported only), the held-out page (the on-calls two-letter, at most
3 one-letter cards), and a fresh draw's rule (half shipped, half reduced; no twin's factory file; no route 3). Zero
renders."""

import collections

import pytest

from learn import board_delay as D
from learn import board_delay_page as PG
from learn import board_fx as F


def _roots():
    songs = {"clean-a": [{"tag": f"a{i}", "cls": "clean", "unit": f"DiA{i}@1.0", "lender": {"session": "x/SessA_Full"}}
                         for i in range(6)],
             "crunch-b": [{"tag": f"b{i}", "cls": "crunch", "unit": f"DiB{i}@2.0", "lender": {"session": "SessB"}}
                          for i in range(3)]}
    folds = {"clean-a": {f"a{i}": {"fold": 0 if i < 4 else 2} for i in range(6)},
             "crunch-b": {f"b{i}": {"fold": 2} for i in range(2)}}
    return {r: {"songs": songs[r], "folds": folds[r]} for r in songs}


def test_pool_rows_carry_folds_and_sessions():
    rows = PG.pool_rows(_roots())
    assert len(rows) == 9 and rows[0]["root"] == "clean-a" and rows[0]["di"] == "DiA0"
    assert sum(1 for r in rows if r["fold"] == 0) == 4 and [r for r in rows if r["tag"] == "b2"][0]["fold"] is None
    assert {r["session"] for r in rows} == {"x/SessA_Full", "SessB"}


def test_tiers_put_each_di_file_in_its_first_tier():
    pool = PG.pool_rows(_roots())
    held = [{"di": "DiA4", "session": "SessA", "cls": "clean"}, {"di": "DiB0", "session": "SessB", "cls": "crunch"}]
    dev = [{"di": "DiB0"}, {"di": "DiB1"}]
    t = PG.tiers_of(pool, held, dev, ["dia1@3.0"])
    assert t["fold0-clean"] == ["DiA0", "DiA2", "DiA3"] and t["fold0-clean-e1e-out"] == ["DiA1"]
    assert t["held-out"] == ["DiA4", "DiB0"] and t["screen"] == ["DiA4", "DiB0"] and t["dev"] == ["DiB1"]


def test_sessions_list_the_pool_and_name_each_refusal(monkeypatch):
    from learn import board_dyn_page as PD

    monkeypatch.setattr(PD, "BANK_SESSIONS", ("Banked",))
    monkeypatch.setattr(PD, "bank_refusal", lambda n: "a bank session" if "Banked" in n else None)
    pool = PG.pool_rows(_roots())
    brdd1 = {"new": [{"session": "Fresh_Full"}, {"session": "Banked_Full"}, {"session": "SessB"},
                     {"session": "E1eOne"}, {"session": "Broken", "refusal": "0 windows"}]}
    s = PG.sessions_of(pool, brdd1, ["e1eone"], ["RealAmp"])
    states = {c["session"]: c["state"] for c in s["candidates"]}
    assert states["Fresh_Full"].startswith("a candidate") and states["Banked_Full"] == "a bank session"
    assert "pool session" in states["SessB"] and "E1e" in states["E1eOne"] and states["Broken"] == "0 windows"
    assert s["pool"] == {"SessB": 3, "x/SessA_Full": 6} and s["out"]["brda-1's"] == ["RealAmp"]


def test_the_census_projects_and_reports_route_3_only():
    tiers = {"held-out": ["h"] * 28, "fold0-clean": [f"f{i}" for i in range(11)],
             "screen": [f"s{i}" for i in range(28)], "dev": [f"d{i}" for i in range(16)]}
    doc = PG.census_doc(tiers, {}, {"catch": 0.12, "catch_k": 2, "catch_n": 16, "false_on": 0.05})
    assert doc["supply"] == {"held_out": 28, "fresh": 55, "route_3_not_released": D.ROUTE3_FILES}
    p = doc["projection"]
    assert p["supply"] == 55 and p["cards_after_cj"] < D.FIRE_MIN                     # 55 x 0.106: 5.8 cards
    assert doc["route_3"]["needed"] is True and "not released" in doc["route_3"]["note"]   # 86 x 0.106: 9.1
    low = PG.census_doc(tiers, {}, {"catch": 0.10, "catch_k": 2, "catch_n": 16, "false_on": 0.05})
    assert low["route_3"] == {**low["route_3"], "short_without": True, "enough_with": False, "needed": False}
    high = PG.census_doc(tiers, {}, {"catch": 0.5, "catch_k": 8, "catch_n": 16, "false_on": 0.05})
    assert high["route_3"]["needed"] is False
    assert "projection" not in PG.census_doc(tiers, {})


def _read(on):
    return {"code": "DLS-page", "forms": [{"id": f"f{i:02d}", "on": i in on} for i in range(28)]}


PROD = {"presets_sha256": "a" * 64, "sha256": "b" * 64}


def test_the_held_out_page_takes_the_on_calls_on_one_declared_base():
    d = PG.held_out_page(_read(set(range(9))), PROD)
    assert len(d["two_letter"]) == 9 and len(d["one_letter"]) == F.ONE_LETTER_MAX
    assert len(d["one_letter"]) + len(d["left_off"]) == 19 and not d["thin_now"]
    assert d["base"] == {"stock": D.STOCK_HELD_OUT, "brd_prod_entry": PROD, "songs": "all"}
    assert PG.held_out_page(_read(set(range(9))), PROD) == d
    with pytest.raises(SystemExit, match="DLS-stop"):
        PG.held_out_page({"code": "DLS-stop", "forms": []}, PROD)
    with pytest.raises(SystemExit, match="brd-prod entry"):
        PG.held_out_page(_read(set(range(9))), {})


def test_a_fresh_draw_keeps_its_rule():
    tiers = {"fold0-clean": [f"f{i}" for i in range(11)], "screen": [f"s{i}" for i in range(28)],
             "dev": [f"d{i}" for i in range(16)]}
    files = [f"P{i}.xml" for i in range(10)]
    d = PG.fresh_rows(tiers, 30, 0.05, files)
    assert len(d["songs"]) == 30 and d["short"] is None
    assert collections.Counter(s["tier"] for s in d["songs"])["fold0-clean"] == 11
    wet = [s for s in d["songs"] if s["form"] == "wet"]
    assert d["n_dry"] == round(30 * F.dry_share(0.05)) and len(wet) == 30 - d["n_dry"]
    k = sum(1 for s in wet if s["level"] == "shipped")
    assert abs(k - (len(wet) - k)) <= 1 and all(s["effects"] == ["delay"] for s in wet)
    assert PG.fresh_refusal(d, ["T1.xml"]) is None
    assert "trained" in PG.fresh_refusal(d, [wet[0]["file"]])
    assert PG.fresh_rows(tiers, 60, 0.05, files)["short"] == "55 DI files for 60 songs"
    twice = {"songs": d["songs"] + d["songs"][:1]}
    assert PG.fresh_refusal(twice, []) == "a DI file twice"
    r3 = {"songs": [{**d["songs"][0], "tier": "route-3"}]}
    assert "route 3" in PG.fresh_refusal(r3, [])
