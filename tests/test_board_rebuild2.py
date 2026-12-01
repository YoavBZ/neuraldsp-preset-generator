"""brdr-2's pure core and declaration (`learn/board_rebuild2.py`; docs/board-plan.md section "T4b: brdr-2"; ledger
`board` `phase_board_rebuild_page2`): names and keys, the pinned gate (the orchestrator's option b) and its stops, the
outcome (brdr-2 alone at 90% on BRDR_TABLE; the pooled row at 95% beside), the 18-song power (numpy, importorskip), the
95% t table (scipy, importorskip), the declaration in the ledger and the docs twin. Pure: no numpy at import; test keys
are plainly made up."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_names_and_keys():
    assert R2.READ2 == "brdr-2" and B.READ_RE.match(R2.READ2)
    assert R2.KEYS2 == ("phase_board_rebuild_page2", "phase_board_rebuild_page2_plan", "phase_board_rebuild_page2_stop",
                        "phase_board_rebuild_page2_entry", "phase_board_read_brdr-2", "phase_board_read_brdr-2_outcome")
    assert not set(R2.KEYS2) & set(RB.REBUILD_KEYS + S.SEARCH_KEYS + B.KEYS + B.MODEL_KEYS)
    assert R2.KEY_SCREEN_DRAW == "phase_board_search_screen_draw" and R2.KEY_TRANSFER == "phase_board_search_transfer"
    assert R2.work_root("/made/up") == pathlib.Path("/made/up") / "board-screen" / "rebuild"
    assert R2.PRODUCT_COMMIT == B.MODEL_MAIN_COMMIT and len(R2.SCREEN_MODEL_COMMIT) == 40
    assert (R2.SCREEN_SONGS, R2.SPARES, R2.DECIDING, R2.PAGE_SONGS) == (20, 3, 18, 23)


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild2; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the pinned gate --------------------------------------------------------------------------------------------------------

def _rec(pl, a, b, why=None):
    return {"why": why, "placement_ms": pl, "activity": {"A": a, "B": b}}


def _good():
    return {t: _rec(v[0], v[1], v[2], None if v[3] else "made-up failure") for t, v in R2.PREVIEW2.items()}


def test_the_preview_pins_20_songs_and_5_fallbacks():
    assert len(R2.PREVIEW2) == 20 and all(len(t) == 12 for t in R2.PREVIEW2)
    assert R2.FALLBACKS2 == ("38a3d1c749bd", "730de6fd6f94", "7a42850427c8", "c73ef48dde62", "e53a31eca5e1")
    assert all(R2.PREVIEW2[t][3] is False for t in R2.FALLBACKS2)
    assert sum(v[3] for v in R2.PREVIEW2.values()) == 15 == R2.DECIDING - R2.SPARES
    assert R2.FOLD_COUNTS2 == {"fold_0": 6, "fold_2": 14, "flagged": 0, "songs": 20}


def test_preview2_problems_check_pass_or_fail_placement_and_activity():
    t, f = "0567c3a50db0", "c73ef48dde62"
    assert R2.preview2_problems(t, _rec(-2.0, 1.0, 1.0)) == []
    assert R2.preview2_problems(f, _rec(-47.0, 1.0, 1.0, "placed -47.0 ms off")) == []    # a pinned failure matches
    assert R2.preview2_problems(f, _rec(-47.0, 1.0, 1.0))                                 # passing where it failed
    assert R2.preview2_problems(t, _rec(-2.0, 1.0, 1.0, "made up"))                       # failing where it passed
    assert R2.preview2_problems(t, _rec(-1.0, 1.0, 1.0))                                  # another whole ms
    assert R2.preview2_problems(t, _rec(-2.0, 0.985, 1.0))                                # 0.015 off
    assert R2.preview2_problems("made-up-tag1", _rec(0, 1.0, 1.0))


def test_the_carrier_stop_has_no_count_rule():
    good = _good()
    assert R2.carrier_stop2(good) is None                                   # 5 failures, all pinned: no stop
    st = R2.carrier_stop2(dict(good, **{"0567c3a50db0": _rec(-2, 0.5, 1.0, "half A")}))
    assert st["reason"] == R2.STOP_REASONS2[0] and st["numbers"]["differences"]
    assert R2.carrier_stop2({k: v for k, v in good.items() if k != "0567c3a50db0"})["numbers"]["not_checked"] == [
        "0567c3a50db0"]


def test_the_entry_stop_counts_only_fallbacks_beyond_the_pinned_five():
    fb = {t: RB.fallback_record(RB.FALLBACK_REASONS[0], "a" * 64) for t in R2.FALLBACKS2}
    assert R2.entry_stop2(fb) is None
    extra = {f"made-up-{i}": RB.fallback_record(RB.FALLBACK_REASONS[2], "a" * 64) for i in range(2)}
    assert R2.entry_stop2({**fb, **extra}) is None
    extra["made-up-2"] = RB.fallback_record(RB.FALLBACK_REASONS[1], "a" * 64)
    st = R2.entry_stop2({**fb, **extra})
    assert st["reason"] == R2.STOP_REASONS2[2] and sorted(st["numbers"]) == sorted(extra)


def test_the_stop_record():
    r = R2.stop_record2(R2.STOP_REASONS2[1], {"made-up": 120}, "search --first 2")
    assert r["code"] == RB.STOP_CODE and r["page"] == "brdr-2" and r["lag_note"]
    assert R2.stop_record2(R2.STOP_REASONS2[0], {}, "carriers")["lag_note"] is None
    with pytest.raises(SystemExit):
        R2.stop_record2(RB.STOP_REASONS[1], {}, "carriers")                # page 1's count rule: not page 2's


# --- the outcome ---------------------------------------------------------------------------------------------------------------

def _card(i, rf, rm, cls="clean", one=False, repeat=False):
    a, b = RB.REBUILD_PAIR
    letters = {"A": [a, b]} if one else ({"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]})
    heard = None if rf is None else ({a: {"rank": 1, "close": 2}, b: {"rank": 1, "close": 2}} if one else
                                     {a: {"rank": rf, "close": 2}, b: {"rank": rm, "close": 1}})
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": "built", "cls": cls, "artist": None, "repeat": repeat,
            "item": {"letters": letters}, "heard": heard, "j0": {a: 0.8, b: 1.0}}


def test_brdr2_decides_alone_with_the_one_letter_fallbacks_out():
    cards = [_card(i, 1, 2) for i in range(18)] + [_card(100 + i, 1, 1, one=True) for i in range(5)]
    out = R2.brdr2_outcome(cards, 23, sim_draws=0)
    assert out["code"] == "BRDR-above" and out["rows"]["all"]["cards"] == 18 and out["rows"]["all"]["same_letter"] == 5
    assert out["power_18"]["0.682"] == R2.POWER_18[0.682] and "underpowered" in out["power_statement"]
    assert out["home_ground"]["table"] == "BRDR" and out["beside"]["pooled_brdr1_brdr2"] is None
    split = [_card(i, 1 + i % 2, 2 - i % 2) for i in range(18)]
    assert R2.brdr2_outcome(split, 18, sim_draws=0)["code"] == "BRDR-unknown"
    assert R2.brdr2_outcome([_card(i, 2, 1) for i in range(18)], 18, sim_draws=0)["code"] == "BRDR-below"
    short = [_card(i, 1, 2) for i in range(14)] + [_card(i, None, None) for i in range(14, 18)]
    assert R2.brdr2_outcome(short, 18, sim_draws=0)["code"] == "BRDR-void"
    h = R2.brdr2_outcome([], 23, held=True, hold={"hold": True})
    assert h["code"] == "BRDR-held" and h["state"] == {"held": True} and "beside" not in h


def test_the_pooled_row_is_beside_at_95_and_never_decides():
    page1 = [_card(200 + i, 1, 2) for i in range(7)] + [_card(210, 1, 1)] + [_card(220 + i, 2, 1) for i in range(3)]
    page2 = [_card(i, 1 + i % 2, 2 - i % 2) for i in range(18)]
    out = R2.brdr2_outcome(page2, 18, cards1=page1, sim_draws=0)
    p = out["beside"]["pooled_brdr1_brdr2"]
    assert out["code"] == "BRDR-unknown"                                    # brdr-2 alone decides
    assert p["cards"] == 29 and (p["above"], p["ties"], p["below"]) == (16, 1, 12) and p["deciding"] is False
    assert p["interval"] == "95%" and p["lo95"] < out["rows"]["all"]["lo90"] or p["lo95"] < p["share"]
    v = [1.0] * 7 + [0.5] + [0.0] * 3 + [0.0 if i % 2 else 1.0 for i in range(18)]
    assert p["share"] == pytest.approx(sum(v) / len(v))
    m, n = sum(v) / len(v), len(v)
    se = (sum((x - m) ** 2 for x in v) / (n - 1) / n) ** 0.5               # one song a cluster: the plain t
    assert p["lo95"] == pytest.approx(m - R2.t95(n - 1) * se, rel=1e-6)
    assert p["hi95"] == pytest.approx(m + R2.t95(n - 1) * se, rel=1e-6)
    clustered = R2.brdr2_outcome(page2, 18, cards1=page1, clusters={"session": {c["tag"]: f"s{i % 3}" for i, c in
                                                                                enumerate(page2)}}, sim_draws=0)
    assert clustered["beside"]["clustered"]["session"]["clustered_by"] == "cl"


def test_t95_matches_scipy():
    st = pytest.importorskip("scipy.stats")
    for df in (1, 2, 5, 10, 17, 28, 30):
        assert R2.t95(df) == pytest.approx(float(st.t.ppf(0.975, df)), abs=0.0011)
    assert R2.t95(35) == R2.T95[30] and R2.t95(200) == R2.T95[120]


def test_the_18_song_power_recomputes():
    pytest.importorskip("numpy")
    for s, v in R2.POWER_18.items():
        assert B.power(18, s, R2.POWER_TIE) == pytest.approx(v, abs=R2.POWER_TOL), s


# --- the declaration and the docs ----------------------------------------------------------------------------------------------

def _private_words():
    """The lender sessions, bands, DI files and players of the board's and the screen's draws, read from the private
    data where it is present (none in the repo): no public file may name them."""
    words = set()
    for p in (B.draw_json(B.board_root(None)), R2.screen_root(None) / "draw.json"):
        if p.exists():
            for s in json.loads(p.read_text()).get("songs") or []:
                lend = s.get("lender") or {}
                words |= {str(lend.get("session") or ""), str(lend.get("band") or ""), str(s.get("cluster") or ""),
                          str(s.get("who") or "")}
    return {w for w in words if len(w) > 3}


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_after_brdr1s_outcome():
    e = _ledger_entry()
    d = e[R2.KEY2]
    for k, v in R2.declaration2().items():
        assert d[k] == v, k
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert "768bf5befca17e4bcf3437cdacde07fb28764b4bbb82899d85cb2430472388fd" in d["after"]
    ks = list(e)
    assert ks.index(R2.KEY2) > ks.index(RB.KEY_READ_OUT) and e[RB.KEY_READ_OUT]["code"] == "BRDR-unknown"
    assert "brdr-2" in e[RB.KEY_READ_OUT]["decision"]
    assert all(ks.index(k) > ks.index(R2.KEY2) for k in R2.KEYS2[1:] if k in e)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), _private_words(), patterns=hexless) == []


def test_the_twin_declares_brdr2_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc, _private_words()) == []
    sec = doc[doc.index("## T4b: brdr-2"):]
    for w in ("brdr-2", "phase_board_rebuild_page2", "phase_board_rebuild_page2_entry", "pinned", "18", "95%",
              "BRDR_TABLE", "0.52", "fallback", "two roots"):
        assert w in sec, w
    assert "brdr-2" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "brdr-2" in (REPO / "docs" / "ROADMAP.md").read_text()[:9000]
