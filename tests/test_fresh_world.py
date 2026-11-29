"""Route 3's fresh world (`learn/fresh_world.py`, `docs/scratch-fresh-plan.md`): the draw rule's order and its
never-moved bands on a fake world, the unit kinds, the capture cap, partners among the fresh parts only, the lender's
band rule, the cards, the export the training side refuses, the power print against revision 2's table, the route
branch's guards, the look-alike's shape and the fresh-mode proof's verdict. Made-up keys and bands. Pure tests run on
the light CI runner (no numpy)."""
import ast
import json
import pathlib
import subprocess

import pytest

from learn import fresh_world as FW
from learn import scratch_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]
SRC = (REPO / "learn" / "fresh_world.py").read_text()
TREE = ast.parse(SRC)
LEDGER = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
ENTRY = next(t for t in LEDGER["tests"] if t["test_id"] == "preset-ladder")


# --- names and the declaration ----------------------------------------------------------------------------------------

def test_names():
    assert FW.ROUTE_BRANCH == "route3-loudar" and FW.PHASE == "phase_scratch_fresh"
    assert FW.PHASE_DRAW == "phase_scratch_fresh_draw" and FW.PHASE_UNITS == "phase_scratch_fresh_units"
    assert FW.SET == "fresh" and FW.TARGET_CLUSTERS == 31 and FW.MAX_PARTS == 47 and FW.CAPTURE_PARTS == 2
    assert FW.CARDS == 16 and FW.CARDS_PER_BAND == 2 and FW.KINDS == ("real", "cap")
    assert set(FW.NEVER_MOVED) == {"Eggy", "Dom McLennon", "Doom Flamingo", "Ale Lak"}
    assert len(FW.SMALL_BANDS) == 7 and not set(FW.SMALL_BANDS) & (set(FW.NEVER_MOVED) | set(FW.METAL_BANDS))
    assert FW.EXPECTED == {"pool_files": 18, "pool_bands": 7, "small_files": 16, "late_files": 13, "captures": 27}
    assert FW.POWER_SEEN == {"G_tuned": 0.270, "D_rel": 0.115, "G_true": 0.186}


def test_the_seeds_are_new():
    seeds = (FW.SEED, FW.CAPTURE_SEED, FW.LEND_SEED, FW.CARD_SEED, FW.SCOPE_SEED, FW.CRUNCH_AMP_SEED)
    assert len(set(seeds)) == 6
    others = [p for p in (REPO / "learn").glob("*.py") if p.name not in ("fresh_world.py", "scratch_fresh.py")]
    text = "".join(p.read_text() for p in others)
    for s in seeds:
        assert str(s) not in text, s


def test_the_declaration_is_in_the_ledger():
    d = ENTRY[FW.PHASE]
    assert d["plan"].startswith(FW.PLAN) and (REPO / FW.PLAN).exists()
    assert d["route_branch"] == FW.ROUTE_BRANCH
    assert d["draw"]["target_clusters"] == FW.TARGET_CLUSTERS and d["draw"]["never_moved"] == list(FW.NEVER_MOVED)
    assert d["draw"]["small_bands"] == list(FW.SMALL_BANDS)
    assert d["export"]["path"] == "PF/fs/fresh/refused-for-training.json"
    ks = list(ENTRY)
    assert ks.index(FW.PHASE) > ks.index("phase_scratch_prior_probe_outcome")


def test_the_module_imports_only_the_standard_library_at_module_level():
    mods = set()
    for node in TREE.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "pathlib", "random", "statistics", "sys",
                    "time"}


def test_the_pinned_files_are_unchanged_against_the_base():
    base = subprocess.run(["git", "-C", str(REPO), "merge-base", "origin/main", "HEAD"], capture_output=True, text=True)
    if base.returncode:
        pytest.skip("no origin/main here")
    b = base.stdout.strip()
    on_main = [f for f in FW.PINNED if subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{b}:{f}"],
                                                      capture_output=True).returncode == 0]
    assert "learn/scratch_search.py" in on_main                 # route 3's own new files (route_guard) are not main's
    r = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", b, "HEAD", "--", *on_main])
    assert r.returncode == 0


# --- F0: the lists and the exclusions ---------------------------------------------------------------------------------

def _sec(di, band, st, clean=True, disjoint=True):
    return {"di": di, "path": "/x/" + di, "band": band, "start_s": st, "end_s": st + 10.0, "clean": clean,
            "disjoint": disjoint}


def test_pool_files_take_only_clean_disjoint_sections_of_dis_heard_clean():
    secs = [_sec("s/a/1.wav", "Band A", 10.0), _sec("s/a/1.wav", "Band A", 30.0), _sec("s/a/1.wav", "Band A", 50.0,
                                                                                         clean=False),
            _sec("s/a/2.wav", "Band A", 10.0, disjoint=False), _sec("s/b/3.wav", "Band B", 0.0),
            _sec("s/c/4.wav", "BKS", 0.0), _sec("s/d/5.wav", "Held Band", 0.0), _sec("s/e/6.wav", "Metal", 0.0),
            _sec("s/f/7.wav", "Band F", 0.0)]
    verd = {"s/a/1.wav": {"ear": "clean"}, "s/a/2.wav": {"ear": "clean"}, "s/b/3.wav": {"ear": "rejected"},
            "s/c/4.wav": {"ear": "clean"}, "s/d/5.wav": {"ear": "clean"}, "s/f/7.wav": {"ear": None}}
    got = FW.pool_files(secs, verd, held={"Held Band"})
    assert list(got) == ["s/a/1.wav"] and got["s/a/1.wav"]["sections"] == [10.0, 30.0]
    assert FW.out_reason("Storm Of Particles").startswith("catalogue metal")
    assert FW.out_reason("The Maybe Next Years") and FW.out_reason("Fytakyte") and FW.out_reason("Zeno", vreal={"Zeno"})
    assert FW.out_reason("Band A") is None


def test_the_small_bands_rule():
    hours = {"Dark Ride": {"hours": 0.036}, "Eggy": {"hours": 0.01}, "Renesans": {"hours": 0.025},
             "Big One": {"hours": 0.2}, "Ale Lak": {"hours": 0.04}, "Tiny": {"hours": 0.003}}
    assert FW.small_bands(hours) == ("Dark Ride", "Tiny")       # never-moved and catalogue metal never move
    secs = [_sec("l/x/1.wav", "Dark Ride", 0.0), _sec("l/x/1.wav", "Dark Ride", 20.0), _sec("l/y/2.wav", "Eggy", 0.0)]
    assert FW.band_hours(secs)["Dark Ride"] == {"hours": pytest.approx(20 / 3600), "files": 1}
    assert list(FW.small_files(secs, ("Dark Ride",))) == ["l/x/1.wav"]


def test_late_files_and_the_list_check():
    admitted = ["n/S_Maya/1.wav", "n/M_Core/2.wav", "n/Other/3.wav"]
    dis = {"n/S_Maya/1.wav": {"band": "Strobe", "heard": [[46.5, 56.5, "clean"]]}, "n/M_Core/2.wav":
           {"band": "MekaPhil"}, "n/Other/3.wav": {"band": "Someone"}}
    got = FW.late_files(admitted, dis, {"n/S_Maya/1.wav": "/p/1.wav"})
    assert sorted(got) == ["n/M_Core/2.wav", "n/S_Maya/1.wav"]
    assert got["n/S_Maya/1.wav"]["sections"] is None and got["n/S_Maya/1.wav"]["heard_at"] == 46.5
    assert FW.list_refusal(dict(FW.EXPECTED)) is None
    assert "reproduce" in FW.list_refusal(dict(FW.EXPECTED, captures=26))


# --- F0: the draw rule on a fake world --------------------------------------------------------------------------------

SMALL = ("Small A", "Small B", "Small C", "Eggy")


def _world(n_pool=4, small_files=(3, 2, 2, 5), late=4):
    cands = {}
    for i in range(n_pool):
        cands[f"pool/P{i % 2}/f{i}.wav"] = {"band": f"Pool {i % 2}", "step": "pool", "sections": [10.0, 30.0],
                                            "kind": "cap"}
    for b, n in zip(SMALL, small_files):
        for j in range(n):
            cands[f"lib/{b}/f{j}.wav"] = {"band": b, "step": "small", "sections": [0.0], "kind": "cap"}
    for j in range(late):
        cands[f"late/L/f{j}.wav"] = {"band": "Strobe", "step": "late", "sections": [5.0], "kind": "cap"}
    return cands


def test_the_draw_takes_the_pool_first_then_whole_small_bands_in_seeded_order():
    cands = _world()
    scope = {d: "keep" for d in cands}
    r = FW.draw_files(cands, scope, target=7, small=SMALL)
    order = FW.seeded([b for b in SMALL if b not in FW.NEVER_MOVED], f"{FW.SEED}|bands")
    assert "Eggy" not in r["moved_bands"] and "Eggy" not in order              # never moved, even when listed
    assert r["moved_bands"] == order[:len(r["moved_bands"])]                   # the seeded order, a prefix
    assert all(cands[d]["step"] == "pool" for d in r["files"][:4])             # step 1 first
    moved_files = [d for d in r["files"] if cands[d]["step"] == "small"]
    assert {cands[d]["band"] for d in moved_files} == set(r["moved_bands"])
    for b in r["moved_bands"]:                                                 # moved whole
        assert {d for d in cands if cands[d]["band"] == b} <= set(r["files"])
    assert r["clusters"] >= 7 and not r["late_used"] and not r["short"]
    total = 4 + sum(n for b, n in zip(SMALL, (3, 2, 2, 5)) if b in r["moved_bands"][:-1])
    assert total < 7                                                           # the last band was needed
    assert FW.draw_files(cands, scope, target=7, small=SMALL) == r             # seeded: the same draw again


def test_the_late_step_runs_only_when_short_and_needs_a_section_screen():
    cands = _world()
    scope = {d: "keep" for d in cands}
    r = FW.draw_files(cands, scope, target=13, small=SMALL)
    assert set(r["moved_bands"]) == {"Small A", "Small B", "Small C"} and len(r["late_used"]) == 2
    assert r["late_used"] == FW.seeded([d for d in cands if cands[d]["step"] == "late"], f"{FW.SEED}|late")[:2]
    assert r["clusters"] == 13 and not r["short"]
    for d in cands:
        if cands[d]["step"] == "late":
            cands[d]["sections"] = None
    r = FW.draw_files(cands, scope, target=13, small=SMALL)
    assert len(r["unscreened"]) == 4 and not r["late_used"] and r["short"]   # the draw stops on these (build_draw)
    assert FW.draw_files(cands, scope, target=11, small=SMALL)["unscreened"] == []   # not short: never reached
    for d in cands:
        if cands[d]["step"] == "late":
            cands[d]["sections"] = [5.0]
    r = FW.draw_files(cands, scope, target=99, small=SMALL)
    assert r["short"] and r["clusters"] == 4 + 7 + 4


def test_scope_answers_drop_and_unheard_files_stop_the_draw():
    cands = _world()
    scope = {d: "keep" for d in cands}
    first_pool = sorted(d for d in cands if cands[d]["step"] == "pool")[0]
    scope[first_pool] = "heavy"
    r = FW.draw_files(cands, scope, target=7, small=SMALL)
    assert first_pool in r["dropped"] and first_pool not in r["files"]
    del scope[sorted(d for d in cands if cands[d]["step"] == "pool")[1]]
    assert FW.draw_files(cands, scope, target=7, small=SMALL)["unheard"]
    scope = {d: "unsure" for d in cands}
    assert FW.draw_files(cands, scope, target=7, small=SMALL)["files"] == []   # only Keep stays in


def test_assign_parts():
    cands = {f"d/s/f{i}.wav": {"band": "B", "kind": "cap", "sections": [0.0, 20.0, 40.0][:1 + i % 3]}
             for i in range(9)}
    cands["d/s/r.wav"] = {"band": "R", "kind": "real", "sections": [0.0, 20.0], "real_sections": [20.0],
                          "track": "amp.wav", "classes": {"20.0": "crunch"}}
    parts = FW.assign_parts(sorted(cands), cands, max_parts=13)
    files = {p["di"] for p in parts}
    assert files == set(cands) and len(parts) == 13                            # one a file, then second parts
    for di in files:
        mine = [p for p in parts if p["di"] == di]
        assert len(mine) <= 2 and len({p["start_s"] for p in mine}) == len(mine)
        assert len({p["amp"] for p in mine}) == len(mine)                       # the rotation gives two amps
    r = [p for p in parts if p["di"] == "d/s/r.wav"]
    assert len(r) == 1 and r[0]["start_s"] == 20.0 and r[0]["kind"] == "real" and r[0]["cls"] == "crunch"
    assert r[0]["track"] == "amp.wav"
    assert all(p["held"] != p["search"] and p["search"] in ("A", "B") for p in parts)
    assert FW.assign_parts(sorted(cands), cands, max_parts=13) == parts
    assert len(FW.assign_parts(sorted(cands), cands, max_parts=47)) == sum(min(2, len(c["sections"]))
                                                                          for c in cands.values() if c["kind"] == "cap") + 1


def test_assign_captures_caps_each_at_two_and_balances_the_classes():
    parts = [{"pkey": f"k{i}", "di": f"d{i // 2}", "kind": "cap", "cls": None} for i in range(12)]
    parts.append({"pkey": "r0", "di": "dr", "kind": "real", "cls": "clean"})
    caps = {f"c{i}": "clean" for i in range(4)}
    caps.update({"x0": "crunch", "x1": "crunch"})
    got, refused = FW.assign_captures(parts, caps)
    uses = {}
    for p in got:
        if p["kind"] == "cap":
            uses[p["capture"]] = uses.get(p["capture"], 0) + 1
            assert p["cls"] == caps[p["capture"]]
    assert max(uses.values()) <= 2 and len(refused) == 0
    by_file = {}
    for p in got:
        if p["kind"] == "cap":
            assert p["capture"] not in by_file.setdefault(p["di"], set())       # never one capture twice on a file
            by_file[p["di"]].add(p["capture"])
    cls = [p["cls"] for p in got]
    assert cls.count("crunch") == 4 and cls.count("clean") == 9                 # crunch spent at 2 a capture
    got2, refused2 = FW.assign_captures(parts, {"c0": "clean"})
    assert len(refused2) == 10 and len(got2) == 3
    assert FW.assign_captures(parts, caps) == (got, refused)


def test_partners_are_among_the_fresh_parts_only():
    parts = []
    for i in range(8):
        p = {"pkey": f"fresh__d{i}.wav@0.0|pr12", "di": f"s{i % 4}/d{i}.wav", "band": f"b{i % 4}", "amp": "pr12",
             "cls": "clean", "set": FW.SET, "cluster": f"s{i % 4}/d{i}.wav", "capture": f"c{i % 3}", "kind": "cap"}
        p["ids"], p["rig"] = FW.ids_and_rig(p)
        parts.append(p)
    got, refused = FW.partnered(parts)
    keys = {p["pkey"] for p in parts}
    for p in got:
        assert set(p["partners"]) <= keys and p["pkey"] not in p["partners"]
        for q in p["partners"]:
            assert next(x for x in parts if x["pkey"] == q)["capture"] != p["capture"]   # one capture never lends
    assert FW.ids_and_rig({"di": "a/b/c.wav", "track": "amp.wav"}) == ([["di", "a/b/c.wav"]], "a/b/amp.wav")


def test_the_lender_comes_from_another_band():
    """The plan's rule (phase_scratch_fresh_draw_rules): any band but the part's own; a fresh band may lend (it gives
    only the noG backing)."""
    lent = [{"cls": "clean", "section": "s/A/x.wav@10.0", "lend": 1, "band": "A"},
            {"cls": "clean", "section": "s/B/x.wav@10.0", "lend": 2, "band": "B"},
            {"cls": "clean", "section": "s/C/x.wav@10.0", "lend": 3, "band": "C"},
            {"cls": "crunch", "section": "s/D/x.wav@10.0", "lend": 4, "band": "D"}]
    pool, sess = FW.lender_pool(lent, "A")
    assert sorted(pool["clean"]) == ["s/B/x.wav@10.0", "s/C/x.wav@10.0"] and sess["s/C/x.wav@10.0"] == "s/C"
    assert "s/A/x.wav@10.0" not in pool["clean"] and sorted(pool["crunch"]) == ["s/D/x.wav@10.0"]
    got = FW.draw_lender("u", "clean", pool)
    assert got in (("s/B/x.wav@10.0", 2), ("s/C/x.wav@10.0", 3)) and FW.draw_lender("u", "clean", pool) == got
    assert FW.draw_lender("u", "clean", {}) is None


def test_no_catalogue_metal_band_lends():
    """phase_scratch_fresh_lender_metal: a heavy backing under a crunch part is out of the user's clean/crunch scope."""
    lent = [{"cls": "crunch", "section": "s/SoP/x.wav@0.0", "lend": 1, "band": "Storm Of Particles"},
            {"cls": "crunch", "section": "s/AL/x.wav@0.0", "lend": 2, "band": "Ale Lak"},
            {"cls": "clean", "section": "s/HG/x.wav@0.0", "lend": 3, "band": "Hollow Ground"}]
    pool, _ = FW.lender_pool(lent, "Somebody")
    assert pool == {"crunch": {"s/AL/x.wav@0.0": [2]}}
    for b in FW.METAL_BANDS:
        assert not FW.lender_pool([dict(lent[0], band=b)], "Somebody")[0]


def test_crunch_cap_parts_share_one_seeded_amp():
    parts = [{"pkey": FW.pkey(f"d{i}", 10.0 * j, FW.AMPS[(i + j) % 3]), "di": f"d{i}", "start_s": 10.0 * j,
              "amp": FW.AMPS[(i + j) % 3], "kind": "cap", "cls": "crunch" if i < 3 else "clean"}
             for i in range(6) for j in range(2)]
    got, amp = FW.crunch_on_one_amp(parts)
    assert amp in FW.AMPS and FW.crunch_on_one_amp(parts)[1] == amp
    for p, q in zip(parts, got):
        if p["cls"] == "crunch":
            assert q["amp"] == amp and q["pkey"] == FW.pkey(p["di"], p["start_s"], amp)
        else:
            assert q == p
    assert len({p["pkey"] for p in got}) == len(got)


def test_crunch_finds_partners_on_one_amp():
    """With batch 3's 3 crunch captures (6 parts on 6 DI files, rotated amps), no crunch part has 3 partners; on one
    amp each has 4 (its capture twin excluded) and all are kept."""
    parts = []
    for i in range(6):
        p = {"pkey": FW.pkey(f"s{i}/d.wav", 0.0, FW.AMPS[i % 3]), "di": f"s{i}/d.wav", "start_s": 0.0,
             "band": f"b{i}", "amp": FW.AMPS[i % 3], "cls": "crunch", "kind": "cap", "capture": f"x{i // 2}",
             "set": FW.SET, "cluster": f"s{i}/d.wav"}
        p["ids"], p["rig"] = FW.ids_and_rig(p)
        parts.append(p)
    kept, refused = FW.partnered(parts)
    assert not kept and len(refused) == 6
    moved, _ = FW.crunch_on_one_amp(parts)
    kept, refused = FW.partnered(moved)
    assert len(kept) == 6 and not refused
    b = FW.crunch_beside(kept, {"G_tuned": 0.27})
    assert (b["parts"], b["di_files"], b["bands"], len(b["amps"])) == (6, 6, 6, 1) and "never deciding" in b["label"]


def test_the_declared_processed_correction():
    """The user's 2026-11-29 correction: build 54f287e91ad6's 9 "heavy" answers were processed DIs; mapped by the
    declared table (card ids, words, date), never by a blanket rule; the table and the answers must agree."""
    fix = FW.SCOPE_CORRECTIONS["54f287e91ad6"]
    assert (fix["from"], fix["to"], fix["date"]) == ("heavy", "processed", "2026-11-29") and len(fix["cards"]) == 9
    assert "processed" in fix["words"] and len(set(fix["cards"])) == 9
    items = [{"id": c, "di": f"d/{c}.wav"} for c in fix["cards"]] + [{"id": "fk", "di": "d/k.wav"},
                                                                     {"id": "fh", "di": "d/h.wav"}]
    ans = dict({c: {"v": "heavy"} for c in fix["cards"]}, fk={"v": "keep"}, fh={"v": "heavy"})
    got = FW.scope_verdicts(ans, items, "54f287e91ad6")
    assert all(got[f"d/{c}.wav"] == "processed" for c in fix["cards"])
    assert got["d/k.wav"] == "keep" and got["d/h.wav"] == "heavy"                # only the listed cards change
    assert FW.scope_verdicts(ans, items, "otherbuild")["d/h.wav"] == "heavy"
    assert FW.scope_verdicts(ans, items)[f"d/{fix['cards'][0]}.wav"] == "heavy"   # no build: nothing mapped
    with pytest.raises(SystemExit, match="names cards not answered"):
        FW.scope_verdicts(dict(ans, **{fix["cards"][0]: {"v": "keep"}}), items, "54f287e91ad6")
    with pytest.raises(SystemExit, match="names cards not answered"):
        FW.scope_verdicts({k: v for k, v in ans.items() if k != fix["cards"][1]}, items, "54f287e91ad6")


def test_processed_dis_are_untrusted_on_both_sides():
    scope = {"a/X_Full/1.wav": "processed", "a/Y_Full/2.wav": "keep", "l/Z_Full/3.wav": "processed"}
    assert FW.untrusted_dis(scope) == ["a/X_Full/1.wav", "l/Z_Full/3.wav"]
    draw = {"parts": [{"band": "B", "di": "a/Y_Full/2.wav", "path": "/r/2.wav"}], "moved_bands": [], "scope": scope}
    e = FW.refused_for_training(draw)
    assert e["untrusted_di_files"] == ["a/X_Full/1.wav", "l/Z_Full/3.wav"]
    assert "processed" in FW.training_refusal(di="l/Z_Full/3.wav", export=e)          # outside the draw's sessions
    assert not FW.scope_kept("a/X_Full/1.wav", scope)                                 # never a fresh part either
    assert ("processed", "Drop: processed", "P") in FW.SCOPE_VERDICTS
    assert [v for v, _, _ in FW.SCOPE_VERDICTS] == ["keep", "heavy", "processed", "unsure"]   # di_scope's order


def test_the_scope_page_offers_processed():
    page = FW.scope_page_html(["f1"], {"f1": ""}, "b")
    assert 'data-v="processed"' in page and "Drop: processed" in page and "sounds processed" in page


def test_scope_answers_merge_the_stored_di_scope_keeps():
    cands = {"a.wav": {"step": "pool"}, "b.wav": {"step": "small"}, "c.wav": {"step": "small"},
             "l.wav": {"step": "late"}}
    own = {"a.wav": "keep", "c.wav": "heavy"}
    stored = {"b.wav": "keep", "c.wav": "keep", "l.wav": "heavy", "z.wav": "keep"}
    got = FW.scope_answers(own, stored, {"l.wav": "keep"}, cands)
    assert got == {"a.wav": "keep", "b.wav": "keep", "c.wav": "heavy", "l.wav": "keep"}   # this page wins over stored


def test_the_cards():
    assert FW.largest_remainder({"a": 5, "b": 3, "c": 1}, 4) == {"a": 2, "b": 1, "c": 1}
    assert sum(FW.largest_remainder({"a": 7, "b": 6, "c": 5}, 16).values()) == 16
    parts = []
    for i in range(30):
        for j in range(1 + i % 2):
            parts.append({"pkey": f"k{i}-{j}", "di": f"d{i}", "band": f"b{i // 3}", "cls": FW.CLASSES[i % 2],
                          "kind": "real" if i % 5 == 0 else "cap", "part_no": j})
    cards, short = FW.draw_cards(parts)
    by = {p["pkey"]: p for p in parts}
    assert len(cards) == 16 and len({by[k]["di"] for k in cards}) == 16 and all(by[k]["part_no"] == 0 for k in cards)
    bands = [by[k]["band"] for k in cards]
    assert max(bands.count(b) for b in bands) <= 2
    assert FW.draw_cards(parts) == (cards, short)


def test_the_export_and_its_reader():
    draw = {"parts": [{"band": "A", "di": "s/X_Full/1.wav", "path": "/r/1.wav"},
                      {"band": "B", "di": "s/Y_Full/2.wav", "path": "/r/2.wav"}], "moved_bands": ["B", "C"]}
    e = FW.refused_for_training(draw)
    assert e["bands"] == ["A", "B", "C"] and e["sessions"] == ["s/X_Full", "s/Y_Full"]
    assert FW.training_refusal(band="C", export=e) and FW.training_refusal(di="s/X_Full/other.wav", export=e)
    assert FW.training_refusal(path="/r/2.wav", export=e) and FW.training_refusal(band="Z", export=e) is None


def test_build_draw_on_a_fake_inventory():
    cands = _world(n_pool=24, small_files=(4, 4, 4, 4), late=0)
    for d, c in cands.items():
        c["path"] = "/x/" + d
    cands["pool/P0/f0.wav"].update(kind="real", real_sections=[10.0], track="amp.wav", classes={"10.0": "clean"})
    inv = {"candidates": cands, "captures": {f"c{i}": FW.CLASSES[i % 2] for i in range(40)}}
    lent = [{"cls": c, "section": f"s/L{i}/x.wav@0.0", "lend": i, "band": f"Lender {i}"}
            for i, c in enumerate(FW.CLASSES * 3)]
    scope = {d: "keep" for d in cands}
    draw, why = FW.build_draw(inv, scope, lent)
    assert why is None and draw["parts"]
    real = [p for p in draw["parts"] if p["kind"] == "real"]
    assert len(real) == 1 and real[0]["cls"] == "clean" and real[0]["rig"] == "pool/P0/amp.wav"
    for p in draw["parts"]:
        assert p["set"] == FW.SET and p["lend"] is not None and p["partners"]
        assert p["lend_section"].split("/")[1] not in {c["band"] for c in cands.values()}
    assert max(draw["capture_uses"].values()) <= 2
    assert set(draw["moved_bands"]) <= set(FW.SMALL_BANDS) or not draw["moved_bands"]
    # the fields learn/prior_tune.py reads from draw.json itself: `bands` (every fresh and moved band), `scope`
    assert draw["bands"] == FW.refused_for_training(draw)["bands"] and set(draw["moved_bands"]) <= set(draw["bands"])
    assert isinstance(draw["bands"], list) and draw["band_count"] == len({p["band"] for p in draw["parts"]})
    assert {p["band"] for p in draw["parts"]} <= set(draw["bands"]) and draw["scope"] == scope
    scope.pop("pool/P0/f0.wav")
    assert FW.build_draw(inv, scope, lent)[1]


# --- the power print (revision 2's table) -----------------------------------------------------------------------------

def test_the_power_reproduces_revision_2s_table():
    for n, hw, chances in ((12, 0.140, (0.55, 0.78, 0.92)), (18, 0.111, (0.73, 0.92, 0.99)),
                           (24, 0.094, (0.82, 0.97, 1.00)), (31, 0.082, (0.85, 0.98, 1.00))):
        got = [FW.chance_better(e, 0.270, n) for e in (-0.15, -0.20, -0.25)]
        assert round(got[0][0], 3) == hw
        assert tuple(round(c, 2) for _, c in got) == chances
    hw, c15 = FW.chance_better(-0.15, 0.270, 14)                              # band level, the DI-file SD a stand-in
    assert round(hw, 3) == 0.128 and round(c15, 2) == 0.62 and round(FW.chance_better(-0.20, 0.270, 14)[1], 2) == 0.84
    assert FW.chance_better(-0.15, 0.115, 12)[1] >= 0.93                        # D_rel's floor case
    t = FW.power_table({"G_tuned": 0.270, "none": None})
    assert t["none"] is None and t["G_tuned"]["31"]["-0.15"] == 0.85


def test_cluster_sd():
    vals = {"a": 0.1, "b": 0.3, "c": -0.2, "d": None}
    n, sd = FW.cluster_sd(vals, {"a": 1, "b": 1, "c": 2, "d": 3})
    assert n == 2 and sd == pytest.approx(((0.2 - 0.0) ** 2 + (-0.2 - 0.0) ** 2) ** 0.5)


# --- the guards (the route branch) ------------------------------------------------------------------------------------

def _ledger_text(entry):
    return json.dumps({"tests": [dict({"test_id": "preset-ladder"}, **entry)]})


class _Git:
    def __init__(self, entry, differ=()):
        self.entry, self.differ, self.calls = entry, set(differ), []

    def __call__(self, *a):
        self.calls.append(a)
        out = type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        if a[0] == "show":
            assert a[1] == "origin/route3-loudar:docs/dev-test-ledger.json"
            out.stdout = _ledger_text(self.entry)
        if a[0] == "diff":
            assert a[2] == "origin/route3-loudar"
            out.returncode = 1 if a[-1] in self.differ else 0
        return out


def test_the_guards_run_route_guard_first(monkeypatch):
    from learn import note_replay as NR
    from learn import route_guard as RG

    route = {FW.PHASE: {"declared": 1}}
    asked = []
    monkeypatch.setattr(FW, "_git", _Git(route))
    monkeypatch.setattr(NR, "ledger_entry", lambda: route)
    monkeypatch.setattr(RG, "check", lambda files, fetch=True: asked.append((tuple(files), fetch)) or route)
    FW.require_route()
    assert asked == [(FW.CODE_FILES, False)]
    assert "learn/route_guard.py" in FW.CODE_FILES and set(FW.CODE_FILES) <= set(RG.PIN_FILES)

    def refuse(files, fetch=True):
        raise SystemExit("the route branch's guarded files are not the pinned ones: learn/fresh_world.py")
    monkeypatch.setattr(RG, "check", refuse)
    with pytest.raises(SystemExit, match="route_guard refuses: the route branch's guarded files"):
        FW.require_route()


def test_the_guards_read_the_route_branch(monkeypatch):
    from learn import note_replay as NR
    from learn import route_guard as RG

    monkeypatch.setattr(RG, "check", lambda files, fetch=True: {})
    route = {FW.PHASE: {"declared": 1}}
    g = _Git(route)
    monkeypatch.setattr(FW, "_git", g)
    monkeypatch.setattr(NR, "ledger_entry", lambda: route)
    assert FW.require_route() == dict({"test_id": "preset-ladder"}, **route)
    assert ("fetch", "-q", "origin", "route3-loudar") in g.calls
    with pytest.raises(SystemExit, match="route3-loudar's preset-ladder entry has no phase_scratch_fresh_draw"):
        FW.require_route(FW.PHASE_DRAW)
    monkeypatch.setattr(FW, "_git", _Git(route, differ={"learn/scratch_search.py"}))
    with pytest.raises(SystemExit, match="scratch_search.py.*differ from route3-loudar's"):
        FW.require_route()
    monkeypatch.setattr(FW, "_git", _Git(route))
    monkeypatch.setattr(NR, "ledger_entry", lambda: dict(route, phase_scratch_fresh_draw={"sha256": "a"}))
    with pytest.raises(SystemExit, match="phase_scratch_fresh_draw.*differ from route3-loudar's"):
        FW.require_route()


def test_hash_refusal():
    m = {FW.PHASE_DRAW: {"sha256": "a", "export_sha256": "b"}}
    assert FW.hash_refusal(m, FW.PHASE_DRAW, "sha256", "a") is None
    assert "route3-loudar's phase_scratch_fresh_draw export_sha256" in FW.hash_refusal(m, FW.PHASE_DRAW,
                                                                                        "export_sha256", "c")
    assert FW.hash_refusal({}, FW.PHASE_UNITS, "sha256", "a")


@pytest.mark.parametrize("cmd", sorted(FW.COMMANDS))
def test_every_command_refuses_off_the_route_branch(monkeypatch, cmd):
    monkeypatch.setattr(FW, "on_route", lambda *a, **k: (None, "this checkout's ['x'] differ from route3-loudar's"))
    args = type("A", (), {"mode": "stored", "store": "x", "device": "cpu"})()
    with pytest.raises(SystemExit, match="differ from route3-loudar's"):
        FW.COMMANDS[cmd](args)


def test_the_cli():
    with pytest.raises(SystemExit):
        FW.main(["check"])
    with pytest.raises(SystemExit):
        FW.main(["scope-answers"])
    with pytest.raises(SystemExit):
        FW.main(["search"])
    with pytest.raises(SystemExit, match="PLAN OUT"):
        FW.main(["nam-records", "only-one"])


# --- the look-alike and the proofs (pure) -----------------------------------------------------------------------------

def test_the_lookalike_has_storeds_shape():
    units = {"k1": {"unit": "u1", "amp": "pr12", "prt": {"di_path": "d", "sd": "s", "track": "t", "start_s": 0.25},
                    "lag": 7, "cluster": "d1"}}
    sd = FW.FreshStored(units)
    assert sd.units[(FW.SET, "u1", "pr12")]["prt"]["track"] == "t"
    with pytest.raises(SystemExit, match="not open here"):
        sd.cen_judge((FW.SET, "u1", "pr12"))
    sd = FW.FreshStored(units, {"k1": {"A": 0.5, "B": 0.6}})
    assert sd.cen_judge((FW.SET, "u1", "pr12"))["B"] == 0.6


def test_unit_prt():
    p = {"kind": "cap", "ukey": "fresh__a/b.wav@0.0#c1", "cls": "clean", "rig": "cap/c1", "di": "a/b.wav", "band": "B",
         "start_s": 0.0}
    prt = FW.unit_prt(p)
    assert prt["start_s"] == 0.25 and prt["track"].endswith(".wav") and prt["di_path"].endswith(".di.wav")
    q = dict(p, kind="real", path="/r/b.wav", start_s=20.0, sd="/r", track="amp.wav")
    assert FW.unit_prt(q)["sd"] == "/r" and FW.unit_prt(q)["start_s"] == 20.0


def test_the_fresh_mode_verdict():
    stored = {"k1": {"lag": 7, "cls": "clean", "value": 0.5}, "k2": {"lag": 3, "cls": "crunch", "value": 0.4}}
    ok = {"k1": {"lag": 7, "cls": "clean", "value": 0.5 * 1.004}, "k2": {"lag": 3, "cls": "crunch", "value": 0.4}}
    assert FW.fresh_mode_verdict(stored, ok)["passed"]
    bad = dict(ok, k2={"lag": 4, "cls": "clean", "value": 0.42})
    v = FW.fresh_mode_verdict(stored, bad)
    assert not v["passed"] and {n for _, n in v["mismatches"]} == {"lag", "class", "value"}
    assert all(len(t) == 12 for t, _ in v["mismatches"])
    assert not FW.fresh_mode_verdict(stored, {"k1": ok["k1"]})["passed"]


def test_scope_cards_and_verdicts():
    cands = {"a/1.wav": {"step": "pool"}, "a/2.wav": {"step": "small"}, "a/3.wav": {"step": "small"},
             "a/4.wav": {"step": "late"}}
    cards = FW.scope_cards(cands, heard_keep=["a/2.wav"])
    assert {c["di"] for c in cards} == {"a/1.wav", "a/3.wav"} and all(c["id"].startswith("f") for c in cards)
    assert FW.merged_scope({"a/1.wav": "keep", "a/4.wav": "keep"}, {"a/4.wav": "heavy", "a/3.wav": "keep"},
                           {"a/4.wav"}) == {"a/1.wav": "keep", "a/4.wav": "heavy"}   # late: the training side's
    items = [{"id": c["id"], "di": c["di"]} for c in cards]
    got = FW.scope_verdicts({cards[0]["id"]: {"v": "keep"}, cards[1]["id"]: {"v": "heavy"}}, items)
    assert got == {cards[0]["di"]: "keep", cards[1]["di"]: "heavy"}
    with pytest.raises(SystemExit):
        FW.scope_verdicts({"zz": {"v": "keep"}}, items)
    with pytest.raises(SystemExit):
        FW.scope_verdicts({cards[0]["id"]: {"v": "metal"}}, items)
    assert FW.scope_verdicts({cards[0]["id"]: {"v": "processed"}}, items) == {cards[0]["di"]: "processed"}
    assert FW.scope_leaks("<p>ElecGtr</p><script id=\"clips\">", cards) == ["ElecGtr", "Gtr"]


def test_paths_live_under_pf_fs_fresh():
    assert FW.fresh_dir() == S.fs_dir() / "fresh"
    assert FW.export_path().name == "refused-for-training.json" and FW.export_path().parent == FW.draw_path().parent


# --- the branch review's fixes (2026-11-28) ---------------------------------------------------------------------------

def test_cmd_draw_keeps_bands_a_list_and_counts_apart(monkeypatch, tmp_path):
    """Item 1: `bands` stays the list prior_tune requires; the power print and the log read `band_count`."""
    from learn import pipeline_fix as P
    from learn import preset_ladder as L

    monkeypatch.setattr(P, "out_dir", lambda root=None: tmp_path / "PF")
    cands = _world(n_pool=24, small_files=(4, 4, 4, 4), late=0)
    for d, c in cands.items():
        c["path"] = "/x/" + d
    inv = {"candidates": cands, "captures": {f"c{i}": FW.CLASSES[i % 2] for i in range(40)},
           "power": {"sds": {"G_tuned": {"sd": 0.27}, "D_rel": {"sd": 0.115}, "G_true": {"sd": 0.186}}}}
    P.save(FW.inventory_path(), inv)
    P.save(FW.scope_dir() / "verdicts.json", {"verdicts": {d: "keep" for d in cands}})
    lent = {str(i): {"cls": c, "section": f"s/L{i}/x.wav@0.0", "lend": i, "band": f"Lender {i}"}
            for i, c in enumerate(FW.CLASSES * 3)}
    monkeypatch.setattr(L, "lends", lambda: {"units": lent})
    monkeypatch.setattr(FW, "require_route", lambda *ph: {})
    FW.cmd_draw(None)
    draw = json.loads(FW.draw_path().read_text())
    assert isinstance(draw["bands"], list) and isinstance(draw["band_count"], int)
    assert list(draw["power_band_level"]["G_tuned"]) == [str(draw["band_count"])]
    ex = json.loads(FW.export_path().read_text())
    assert ex["bands"] == draw["bands"] and ex["draw_sha256"] == FW.file_sha(FW.draw_path())
    lent["0"].pop("band")
    FW.draw_path().unlink()
    FW.export_path().unlink()
    with pytest.raises(SystemExit, match="lends.json's units lack"):
        FW.cmd_draw(None)


def test_lent_refusal():
    good = [{"cls": "clean", "section": "s", "lend": 1, "band": "b"}]
    assert FW.lent_refusal(good) is None
    assert FW.lent_refusal([]) and FW.lent_refusal([{"cls": "clean", "section": "s", "lend": 1}])


def test_the_late_step_reads_the_training_sides_section_screen():
    """Item 2: Strobe/MekaPhil's sections come from `prior_tune inventory` (strobe_meka.sections); without it, or
    from a dry record, the inventory refuses; a file the screen gave none keeps [] and never counts."""
    cands = _world(n_pool=2, small_files=(0, 0, 0, 0), late=3)
    for d in cands:
        if cands[d]["step"] == "late":
            cands[d]["sections"] = None
    with pytest.raises(SystemExit, match="prior_tune inventory"):
        FW.late_sections(cands, None)
    with pytest.raises(SystemExit, match="dry record"):
        FW.late_sections(cands, {"dry": True, "strobe_meka": {"sections": {}}})
    with pytest.raises(SystemExit, match="section screen"):
        FW.late_sections(cands, {"strobe_meka": {"sections": None}})
    late = sorted(d for d in cands if cands[d]["step"] == "late")
    got = FW.late_sections(cands, {"strobe_meka": {"sections": {late[0]: [20.0, 5.0], late[1]: []}}})
    assert got[late[0]]["sections"] == [5.0, 20.0] and got[late[1]]["sections"] == [] == got[late[2]]["sections"]
    assert all(got[d] == cands[d] for d in cands if cands[d]["step"] != "late")
    r = FW.draw_files(got, {d: "keep" for d in got}, target=4, small=SMALL)
    assert r["late_used"] == [late[0]] and r["clusters"] == 3 and r["short"] and not r["unscreened"]


def test_the_capture_path_proof_and_the_class_rule():
    """Item 3: the class gates only where the stored class came from the same classify call (GOAT, cap1; BKS
    beside); the capture proof's part is the first cap1 unit; partners among the fresh parts are part of `passed`."""
    stored = {"g": {"lag": 3, "cls": "crunch", "value": 0.5}, "b": {"lag": 7, "cls": "clean", "value": 0.4}}
    got = {"g": {"lag": 3, "cls": "crunch", "value": 0.5}, "b": {"lag": 7, "cls": "crunch", "value": 0.4}}
    assert not FW.fresh_mode_verdict(stored, got)["passed"]
    v = FW.fresh_mode_verdict(stored, got, class_gated=["g"])
    assert v["passed"] and v["class_beside"] == {FW.tag("b"): {"stored": "clean", "recomputed": "crunch"}}
    assert FW.CLASS_GATED_SETS == ("goat", "cap1") and "beside" in FW.CLASS_SOURCE["bks"]
    assert FW.PROOF_MODES == ("stored", "fresh", "cap")
    units = [{"set": "goat", "unit": "a", "amp": "pr12"}, {"set": "cap1", "unit": "cap/z#ac20", "amp": "ac20"},
             {"set": "cap1", "unit": "cap/b#pr12", "amp": "pr12"}]
    assert FW.first_cap1(units)["unit"] == "cap/b#pr12"
    with pytest.raises(SystemExit, match="no cap1"):
        FW.first_cap1(units[:1])
    parts = []
    for i in range(8):
        p = {"pkey": f"k{i}", "di": f"s{i % 4}/d{i}.wav", "band": f"b{i % 4}", "amp": "pr12", "cls": "clean",
             "cluster": f"s{i % 4}/d{i}.wav", "capture": f"c{i}", "kind": "cap"}
        p["ids"], p["rig"] = FW.ids_and_rig(p)
        parts.append(p)
    assert FW.partners_fresh_only(parts[:5], [p["pkey"] for p in parts])


def test_every_proof_gates_the_search(monkeypatch, tmp_path):
    from learn import pipeline_fix as P

    monkeypatch.setattr(P, "out_dir", lambda root=None: tmp_path / "PF")
    for mode in ("stored", "fresh"):
        P.save(FW.check_dir(mode) / "result.json", {"passed": True})
    assert "cap-mode" in FW.checks_passed()
    P.save(FW.check_dir("cap") / "result.json", {"passed": False})
    assert "cap-mode adapter proof did not pass" in FW.checks_passed()
    P.save(FW.check_dir("cap") / "result.json", {"passed": True})
    assert FW.checks_passed() is None


def test_the_capture_class_agreement():
    """Item 5: after the capture records, how many class as drawn (the rest refuse at `units`)."""
    recs = {"u1": {"drawn_class": "clean", "measured_class": "clean"},
            "u2": {"drawn_class": "crunch", "measured_class": "clean"},
            "u3": {"drawn_class": "clean", "measured_class": None}}
    a = FW.class_agreement(recs)
    assert (a["agree"], a["n"], a["rate"]) == (1, 3, 0.333) and a["disagree"] == sorted([FW.tag("u2"), FW.tag("u3")])
    assert FW.class_agreement({})["rate"] is None
    assert FW.CLASS_TRIM == 12000 and FW.CLASS_SR == 48000


def test_t0_on_runs_verify_tracks_measures_on_real_types(monkeypatch, tmp_path):
    """The inventory's A1-A6 through `verify_tracks`' own functions on real arrays (numpy, scipy): A4 reads every
    session DI as {name: window}, the file's own DI included, as T0's `_copy_check` does, so a copy of the DI fails A4;
    an amp-like target reads all six statuses."""
    np = pytest.importorskip("numpy")
    ss = pytest.importorskip("scipy.signal")
    from learn import trusted_data as T
    from learn import verify_tracks as V

    sr, n = V.SR, int(V.CROP_S * V.SR)
    rng = np.random.default_rng(7)
    env = np.repeat(rng.uniform(0.2, 1.0, n // 4800 + 1), 4800)[:n]
    di = rng.standard_normal(n) * env * 0.1
    b, a = ss.butter(4, 3000 / (sr / 2))
    amp = np.tanh(3 * np.concatenate([np.zeros(96), ss.lfilter(b, a, di)])[:n]) * 0.2
    other = rng.standard_normal(n) * 0.05
    sess = tmp_path / "sess"
    sess.mkdir()
    files = {"01_GtrDI.wav": di, "02_Gtr.wav": amp, "03_Gtr2DI.wav": other, "04_Copy.wav": di}
    for name, x in files.items():
        (sess / name).write_bytes(x.astype(np.float32).tobytes())        # distinct bytes for the same-hash check
    monkeypatch.setattr(V, "mono", lambda path, start_s=None, dur_s=None, sr=V.SR: np.array(
        files[pathlib.Path(path).name], np.float64))
    monkeypatch.setattr(T, "amp_status", lambda reading: "pass")
    dis = [str(sess / "01_GtrDI.wav"), str(sess / "03_Gtr2DI.wav")]
    r = FW.t0_on(str(sess / "01_GtrDI.wav"), 0.0, str(sess), "02_Gtr.wav", dis, {"silent": False, "sources": {}})
    assert set(r["status"]) >= {"A1", "A2", "A3", "A4", "A5", "A6"} and isinstance(r["passed"], bool)
    assert all(v in ("pass", "fail", "ear") for v in r["status"].values())
    assert isinstance(r["a4_max_corr"], float) and set(r["a5"]) == set(V.HALVES)
    copy = FW.t0_on(str(sess / "01_GtrDI.wav"), 0.0, str(sess), "04_Copy.wav", dis, {"silent": False, "sources": {}})
    assert copy["a4_max_corr"] > 0.99 and copy["status"]["A4"] == "fail" and not copy["passed"]
    assert FW.t0_on(str(sess / "01_GtrDI.wav"), 0.0, str(sess), "02_Gtr.wav", [], {})["a4_max_corr"] is None


def test_a_cap_part_keeps_its_drawn_class():
    """phase_scratch_fresh_cap_class: a cap part keeps its capture's class (its measured one beside); a real part is
    still refused on a class change; no lag refuses either kind."""
    cap = {"kind": "cap", "cls": "crunch"}
    assert FW.unit_class(cap, 12, "clean") == ("crunch", None)
    assert FW.unit_class(cap, 12, None) == ("crunch", None)
    assert FW.unit_class(cap, None, "crunch") == (None, "no judge lag")
    real = {"kind": "real", "cls": "clean"}
    assert FW.unit_class(real, 3, "clean") == ("clean", None)
    assert FW.unit_class(real, 3, "crunch")[1] and FW.unit_class(real, 3, "high-gain")[1]


def test_the_cli_takes_the_capture_proofs():
    with pytest.raises(SystemExit):
        FW.main(["check", "--mode", "nope"])
