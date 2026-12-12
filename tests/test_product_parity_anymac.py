"""The any-Mac plan's U3 (`learn/product_parity_anymac.py`): the PCF guard (every state the runner can hand to
`product_trace.pcf_code` reads by the table's rows), the trace's stops, the per-song state, the stages' isolation, the
cards (coded, run here only with a fake renderer), the references' refusals (the seal, the card, the stock's adoption),
the candidate lock, and no git or origin/board anywhere. Standard library only, apart from the real-data tests (skipped
where the data is absent: CI)."""

import ast
import hashlib
import itertools
import json
import math
import pathlib
import re
import subprocess

import pytest

from learn import product_parity_anymac as PA
from learn import product_trace as PT

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path("~/ndsp-presets").expanduser()
TAGS = list(PT.PARITY_SONGS.values())


def sha(b):
    return hashlib.sha256(b).hexdigest()


# --- the PCF guard ----------------------------------------------------------------------------------------------------------

# One song of compare: (hashes_equal, xml_equal, answer_equal, final, fallback, same_amp, card ln)
VARIANTS = {
    "exact": (True, True, True, True, False, True, None),
    "xml_only": (True, False, True, True, False, True, None),
    "near": (False, False, False, True, False, True, 0.05),
    "near_fallback": (False, False, False, True, True, True, 0.05),
    "near_other_amp": (False, False, False, True, False, False, 0.05),
    "far": (False, False, False, True, False, True, -0.2),
    "no_card": (False, False, False, True, False, True, None),
    "nan_card": (False, False, False, True, False, True, float("nan")),
    "no_final": (False, False, False, False, False, True, 0.0),
    "missing": None,
}


def _compare(leak, stops, variants):
    songs, cards = {}, {}
    for t, v in zip(TAGS, variants):
        if VARIANTS[v] is None:
            songs[t] = None
            continue
        he, xe, ae, fin, fb, amp, ln = VARIANTS[v]
        songs[t] = {"hashes_equal": he, "xml_equal": xe, "equal": {"answer": ae}, "final": fin,
                    "fallback_where_searched": fb, "same_amp": amp}
        if ln is not None:
            cards[t] = {"ln_B": ln}
    return {"leak": {"leak": leak}, "trace_stops": stops, "songs": songs}, cards


def _expected(leak, stops, variants):
    """The table read independently of the code."""
    if leak:
        return "PCF-leak"
    rows = [VARIANTS[v] for v in variants]
    if stops or any(r is None or not r[3] for r in rows):
        return "PCF-stopped"
    if all(r[0] and r[1] for r in rows):
        return "PCF-exact"

    def within(r):
        if r[0] and r[1]:
            return True
        ln = 0.0 if (r[2] and r[1]) else r[6]          # ln 0 only with the answer and the XML equal (fix 1)
        return ln is not None and not math.isnan(ln) and abs(ln) <= PT.SONG_LN and not r[4] and r[5]
    return "PCF-within" if all(within(r) for r in rows) else "PCF-differs"


def test_the_pcf_guard_over_every_state():
    seen = set()
    for leak, stops in itertools.product((False, True), ([], ["unclassed read"])):
        for variants in itertools.product(VARIANTS, repeat=2):
            compare, cards = _compare(leak, stops, variants)
            code = PT.pcf_code(PA.pcf_state(compare, cards))
            assert code == _expected(leak, stops, variants), (leak, stops, variants)
            seen.add(code)
    assert seen == set(PT.PCF_CODES)


def test_an_equal_answer_needs_no_card_and_a_differing_one_does():
    compare, _ = _compare(False, [], ("near", "exact"))
    assert PT.pcf_code(PA.pcf_state(compare, {})) == "PCF-differs"
    compare["songs"][TAGS[0]]["equal"]["answer"] = True
    compare["songs"][TAGS[0]]["xml_equal"] = True
    assert PA.pcf_state(compare, {})["songs"][TAGS[0]]["ln_B"] == 0.0
    assert PT.pcf_code(PA.pcf_state(compare, {})) == "PCF-within"


def test_an_equal_answer_with_another_xml_differs():
    """The PR #699 review's fix 1: the written preset differs and no card can hear the writer."""
    compare, cards = _compare(False, [], ("xml_only", "exact"))
    st = PA.pcf_state(compare, cards)
    assert st["songs"][TAGS[0]]["ln_B"] is None
    assert PT.pcf_code(st) == "PCF-differs"
    assert PT.pcf_code(PA.pcf_state(compare, {TAGS[0]: {"ln_B": 0.0}})) == "PCF-differs"


# --- the trace's stops ------------------------------------------------------------------------------------------------------

def test_trace_stops():
    def disp(rel, exists):
        return ("member", "") if rel == "ok.json" else None

    rows = [{"class": c, "modes": "r", "rel": None} for c in PA.STOP_CLASSES]
    rows += [{"class": "data_root", "modes": "r", "rel": "ok.json"},
             {"class": "data_root", "modes": "r", "rel": "gone.json", "exists": False},
             {"class": "data_root", "modes": "r", "rel": "lost.json"},
             {"class": "data_root", "modes": "w", "rel": "lost2.json"},
             {"class": "unclassed", "modes": "w", "rel": None}, {"class": "system", "modes": "r", "rel": None}]
    out = PA.trace_stops({"paths": rows}, disp)
    assert out == sorted({"unclassed read", "plugin_untracked read", "not_portable read",
                          "a data-root read the bundle cannot place"})
    assert PA.trace_stops({"paths": rows[3:4]}, disp) == []
    assert set(PA.STOP_CLASSES) == {"unclassed", "plugin_untracked", "not_portable"}


def test_a_replaced_source_present_in_the_scratch_stops():
    """The PR #699 review's item 6: in U5 a replaced source that exists means the run is not starved."""
    from learn import product_bundle as PB

    rel = f"{PB.PF}/c2/records.json"
    assert PB.disposition(rel)[0] == "replaced"
    row = {"class": "data_root", "modes": "r", "rel": rel}
    assert PA.trace_stops({"paths": [{**row, "exists": True}]}, PB.disposition) == \
        ["a replaced source present in the scratch"]
    assert PA.trace_stops({"paths": [{**row, "exists": False}]}, PB.disposition) == []
    assert PA.trace_stops({"paths": [{**row, "rel": PB.CPRIME, "exists": True}]}, PB.disposition) == []


def test_the_tracked_list_is_the_exports(tmp_path):
    """The PR #699 review's item 5: taken when the export is made, so files made later are untracked."""
    import io
    import tarfile

    t = tmp_path / "export.tar"
    with tarfile.open(t, "w") as tf:
        for n in ("learn/", "learn/a.py", "scripts/b.py"):
            ti = tarfile.TarInfo(n)
            if n.endswith("/"):
                ti.type = tarfile.DIRTYPE
                tf.addfile(ti)
            else:
                ti.size = 1
                tf.addfile(ti, io.BytesIO(b"x"))
    assert PA.tracked_list(t) == ["learn/a.py", "scripts/b.py"]
    txt = tmp_path / "list.txt"
    txt.write_text("scripts/b.py\n\nlearn/a.py\n")
    assert PA.tracked_list(txt) == ["learn/a.py", "scripts/b.py"]
    gz = tmp_path / "export.tar.gz"
    with tarfile.open(gz, "w:gz") as tf:
        ti = tarfile.TarInfo("learn/c.py")
        ti.size = 1
        tf.addfile(ti, io.BytesIO(b"x"))
    assert PA.tracked_list(gz) == ["learn/c.py"]
    src = (REPO / "learn" / "product_parity_anymac.py").read_text()
    assert "rglob" not in src.split("def do_compare", 1)[1].split("\ndef ", 1)[0]


def test_the_tracked_list_never_probes_lzma(tmp_path, monkeypatch):
    """An earlier test may leave `separator_screen.lzma_stub`'s stand-in in sys.modules; the listing must not touch it."""
    import io
    import sys
    import tarfile
    import types

    stub = types.ModuleType("lzma")

    def _missing(*a, **k):
        raise RuntimeError("lzma is not available in this Python build")

    stub.LZMAFile = stub.open = _missing
    stub.LZMAError = RuntimeError
    monkeypatch.setitem(sys.modules, "lzma", stub)
    t = tmp_path / "export.tar"
    with tarfile.open(t, "w") as tf:
        ti = tarfile.TarInfo("learn/a.py")
        ti.size = 1
        tf.addfile(ti, io.BytesIO(b"x"))
    txt = tmp_path / "list.txt"
    txt.write_text("learn/a.py\n")
    assert PA.tracked_list(t) == PA.tracked_list(txt) == ["learn/a.py"]


# --- one song's state -------------------------------------------------------------------------------------------------------

def _work(d, di="d1", carrier="c1", answer="a1", route="rebuild", select="ac20", answers=None):
    d.mkdir(parents=True, exist_ok=True)
    (d / "rebuild.json").write_text(json.dumps({"di_sha256": di}))
    (d / "carrier.json").write_text(json.dumps({"carrier_sha256": carrier}))
    (d / "route.json").write_text(json.dumps({"route": route, "select": select, "answer_sha256": answer}))
    (d / "answers.json").write_text(json.dumps(answers or {"cls": "clean", "gain_db": 1.0, "answers": [1, 2]}))
    return d


def _plan_row(sealed, xml):
    return {"hashes": PA.sealed_hashes(sealed), "route": PA.route_summary(sealed),
            "reference_xml_sha256": PA.file_sha(xml)}


def test_song_state(tmp_path):
    sealed = _work(tmp_path / "sealed")
    xml = tmp_path / "ref.xml"
    xml.write_bytes(b"<x/>")
    row = _plan_row(sealed, xml)
    same = PA.song_state(row, _work(tmp_path / "a"), xml)
    assert same["hashes_equal"] and same["xml_equal"] and same["final"] and same["same_amp"]
    assert not same["fallback_where_searched"] and same["first_differing"] is None
    other = tmp_path / "other.xml"
    other.write_bytes(b"<y/>")
    s = PA.song_state(row, _work(tmp_path / "b", carrier="c2", answer="a2"), other)
    assert not s["hashes_equal"] and not s["xml_equal"] and s["first_differing"] == "carrier"
    s = PA.song_state(row, _work(tmp_path / "c", answers={"cls": "clean", "gain_db": 1.5, "answers": [1, 2]}), xml)
    assert s["first_differing"] == "answers" and not s["hashes_equal"]
    fb = PA.song_state(row, _work(tmp_path / "d", route="model", select="pr12", answer=None), xml)
    assert fb["fallback_where_searched"] and not fb["same_amp"]
    w = PA.song_state(row, _work(tmp_path / "f"), other)
    assert w["hashes_equal"] and not w["xml_equal"] and w["first_differing"] == "write"
    gone = PA.song_state(row, _work(tmp_path / "e"), tmp_path / "absent.xml")
    assert not gone["final"] and not gone["xml_equal"]


# --- the stages (isolated, zero renders) ------------------------------------------------------------------------------------

def test_stage_commands_and_the_levelling():
    py = {"msst": "M", "torch": "T", "main": "P"}
    assert PA.stage_cmds("stem", "clean", "W", "S", py)[:4] == ["M", "-m", "learn.product_path", "separate"]
    assert PA.stage_cmds("answers", "crunch", "W", "S", py) == ["T", "-m", "learn.product_path", "answers", "W",
                                                                "--cls", "crunch"]
    assert PA.stage_cmds("di", "clean", "W", "S", py, "/d")[:4] == ["T", "-m", "learn.product_rebuild", "rebuild"]
    assert PA.stage_cmds("carrier", "crunch", "W", "S", py)[-2:] == ["--levelling", "lufs"]
    with pytest.raises(SystemExit):
        PA.stage_cmds("search", "clean", "W", "S", py)
    for f in ("learn/product_rebuild.py", "scripts/model_preset.py"):
        m = re.search(r"^LEVELLING = (\{[^}]*\})", (REPO / f).read_text(), re.M)
        assert ast.literal_eval(m.group(1)) == PA.LEVELLING, f
    assert PA.interpreters("/x/python") == {"msst": "/x/python", "torch": "/x/python", "main": "/x/python"}


def test_first_differing():
    assert PA.first_differing({}) is None
    assert PA.first_differing({"carrier": {"equal": False}, "di": {"equal": False}}) == "di"
    assert PA.first_differing({s: {"equal": True} for s in PA.STAGE_ORDER}) is None


def test_stages_run_each_stage_on_seeded_inputs(tmp_path, monkeypatch):
    from learn import board_model as BM

    sealed = {}
    for cls, t in PA.SONGS.items():
        d = _work(tmp_path / "sealed" / t)
        for f in ("window.npz", "window.json", "rebuilt.npy"):
            (d / f).write_bytes(b"seed")
        sealed[cls] = d
    monkeypatch.setattr(PA, "reference_work", lambda cls, data=None, entry=None: sealed[cls])
    monkeypatch.setattr(PA, "song_file", lambda cls, data=None: tmp_path / "song.flac")
    monkeypatch.setattr(PA, "sealed_hashes", lambda d: {"stem": "s", "answers": {k: None for k in PA.ANSWER_FIELDS},
                                                        "di": "d1", "carrier": "c1"})
    monkeypatch.setattr(PA, "env_versions", lambda py: {})
    monkeypatch.setattr(BM, "wait_renders", lambda log: 0)
    seen = []

    def run(cmd, cwd=None, env=None):
        w = pathlib.Path(cmd[cmd.index("--out") + 1] if "--out" in cmd else cmd[4])
        stage = w.name
        seen.append((stage, sorted(p.name for p in w.iterdir()), (env or {}).get("OMP_NUM_THREADS")))
        if stage == "answers":
            (w / "answers.json").write_text(json.dumps({k: None for k in PA.ANSWER_FIELDS}))
        elif stage == "di":
            (w / "rebuild.json").write_text(json.dumps({"di_sha256": "d1"}))
        elif stage == "carrier":
            (w / "carrier.json").write_text(json.dumps({"carrier_sha256": "c1"}))
        return subprocess.CompletedProcess(cmd, 1 if stage == "stem" else 0)

    doc = PA.do_stages("/x/python", tmp_path, log=lambda *_: None, label="t", run=run)
    for t in TAGS:
        st = doc["songs"][t]["stages"]
        assert st["stem"]["equal"] is False and st["answers"]["equal"] is True
        assert st["di"]["equal"] is True and st["carrier"]["equal"] is True
        assert doc["songs"][t]["first_differing"] == "stem"
    assert ("stem", [], None) in seen and ("answers", ["window.json", "window.npz"], None) in seen
    assert ("di", ["window.json", "window.npz"], "2") in seen
    assert ("carrier", ["rebuild.json", "rebuilt.npy", "window.json", "window.npz"], None) in seen
    with pytest.raises(SystemExit, match="exists"):
        PA.do_stages("/x/python", tmp_path, log=lambda *_: None, label="t", run=run)


# --- the references' refusals ----------------------------------------------------------------------------------------------

def test_refusals():
    assert PA.reference_kind({}) == PA.REF_PARITY and PA.reference_kind(None) == PA.REF_PARITY
    assert PA.reference_kind({PA.STOCK_ADOPTED_KEY: {"sha256": "x"}}) == PA.REF_S5
    assert PA.seal_refusal({}, "k", "h")
    assert PA.seal_refusal({"k": {"sha256": "h"}}, "k", "h") is None
    assert PA.seal_refusal({"k": {"sha256": "g"}}, "k", "h")
    card = {"preset_sha256": "p", "render_path": "r", "j0_B": 2.5}
    assert PA.card_refusal(card, "p", "r") is None
    assert PA.card_refusal(None, "p", "r") and PA.card_refusal(card, "q", "r") and PA.card_refusal(card, "p", "s")
    assert PA.card_refusal({**card, "j0_B": None}, "p", "r")
    assert PA.card_ln(2.0, 2.0) == 0.0 and abs(PA.card_ln(2.2, 2.0) - math.log(1.1)) < 1e-12
    assert math.isnan(PA.card_ln(None, 2.0)) and math.isnan(PA.card_ln(0.0, 2.0))


def test_after_the_adoption_the_plan_needs_s5s_records(tmp_path):
    with pytest.raises(SystemExit, match="S5's records are missing"):
        PA.make_plan(tmp_path, entry={PA.STOCK_ADOPTED_KEY: {"sha256": "x"}})
    assert not (PA.run_root(tmp_path) / "plan.json").exists()


# --- S5's references (the stock adopted) ------------------------------------------------------------------------------------

def _s5_runs():
    songs = {}
    for cls, t in PA.SONGS.items():
        songs[t] = {"cls": cls, "agree": True, "why": [], "ln_B": 0.0, "preset_sha256": f"p-{t}", "xml_sha256": f"x-{t}",
                    "route": {"route": "rebuild", "select": 0, "fallback": None, "answer_sha256": f"a-{t}"},
                    "card": {"j0": {"A": 3.0, "B": 3.1}, "renders": 2, "preset_sha256": f"p-{t}"},
                    "hashes": {}, "song_sha256": f"s-{t}"}
    rec = {"set": "open-r", "sha256": "R", "adoption_sha256": "A",
           "runs": {t: {"cls": r["cls"], "route": "rebuild", "preset_sha256": r["preset_sha256"],
                        "xml_sha256": r["xml_sha256"]} for t, r in songs.items()}}
    return rec, {"set": "open-r", "ok": True, "songs": songs, "stock": {"model_data": {"k": "1"}, "stock_audio": {}}}


def test_s5s_seal():
    rec, runs = _s5_runs()
    assert PA.s5_seal_refusal(rec, "R", "A", runs) == []
    assert PA.s5_seal_refusal(None, "R", "A", runs) and PA.s5_seal_refusal({}, "R", "A", runs)
    assert any("runs.json" in w for w in PA.s5_seal_refusal(rec, "Q", "A", runs))
    assert any("adoption.json" in w for w in PA.s5_seal_refusal(rec, "R", "B", runs))
    assert PA.s5_seal_refusal(rec, "R", "A", {**runs, "ok": False})
    assert PA.s5_seal_refusal(rec, "R", "A", {**runs, "set": "open-m"})
    t = TAGS[1]
    for k, v in (("agree", False), ("cls", "clean"), ("xml_sha256", "other"), ("preset_sha256", "other"),
                 ("route", {"route": "model"}), ("card", {"j0": {"A": 3.0}, "preset_sha256": f"p-{t}"})):
        bad = json.loads(json.dumps(runs))
        bad["songs"][t][k] = v
        assert PA.s5_seal_refusal(rec, "R", "A", bad), k
    gone = json.loads(json.dumps(runs))
    del gone["songs"][t]
    assert PA.s5_seal_refusal(rec, "R", "A", gone)


def _s5_tree(tmp_path, monkeypatch):
    """A data root holding S5's records for both songs, the heavy readers stubbed (zero renders)."""
    from learn import product_stock as PS

    rec, runs = _s5_runs()
    root = PS.adopt_root(tmp_path)
    for cls, t in PA.SONGS.items():
        d = _work(root / PS.ADOPT_RUNS / t, answer=f"a-{t}", select=0)
        runs["songs"][t]["hashes"] = PA.sealed_hashes(d)
        runs["songs"][t]["route"] = PA.route_summary(d)
        x = root / PS.ADOPT_RUNS / f"{t}.xml"
        x.write_bytes(f"<x {t}/>".encode())
        runs["songs"][t]["xml_sha256"] = rec["runs"][t]["xml_sha256"] = PA.file_sha(x)
        (tmp_path / f"{t}.flac").write_bytes(t.encode())
        runs["songs"][t]["song_sha256"] = PA.file_sha(tmp_path / f"{t}.flac")
    (root / "runs.json").write_text(json.dumps(runs))
    (root / "adoption.json").write_text("{}")
    rec["sha256"], rec["adoption_sha256"] = PA.file_sha(root / "runs.json"), PA.file_sha(root / "adoption.json")
    monkeypatch.setattr(PA, "song_file", lambda cls, data=None: tmp_path / f"{PA.SONGS[cls]}.flac")
    monkeypatch.setattr(PA, "s5_doc", lambda d: ({"amp": "x"}, f"p-{pathlib.Path(d).name}"))
    monkeypatch.setattr(PA, "reference_xml", lambda d, cls, tmp, main_py=None, log=print:
                        PA.file_sha(PS.adopt_root(tmp_path) / PS.ADOPT_RUNS / f"{pathlib.Path(d).name}.xml"))
    monkeypatch.setattr(PS, "stock_now", lambda data=None: {"model_data": {"k": "1"}, "stock_audio": {}})
    monkeypatch.setattr(PS, "the_plan", lambda data=None, entry=None: {"render_path": "RP"})
    return {PA.STOCK_ADOPTED_KEY: rec}, root


def test_s5s_references_become_the_plan(tmp_path, monkeypatch):
    entry, root = _s5_tree(tmp_path, monkeypatch)
    plan = PA.make_plan(tmp_path, entry=entry, log=lambda *_: None)
    assert plan["reference"] == PA.REF_S5 and plan["runs_sha256"] == PA.file_sha(root / "runs.json")
    for cls, t in PA.SONGS.items():
        row = plan["songs"][t]
        assert row["reference"] == PA.REF_S5 and row["cls"] == cls and row["render_path"] == "RP"
        assert row["card"] == {"j0_A": 3.0, "j0_B": 3.1, "preset_sha256": f"p-{t}", "alone_sha256": None,
                               "renders": 2}
        assert row["reference_xml_sha256"] == PA.file_sha(root / "runs" / f"{t}.xml")
        assert "/Users/" not in row["work"] and row["work"].endswith(t)
    with pytest.raises(SystemExit, match="written once"):
        PA.make_plan(tmp_path, entry=entry, log=lambda *_: None)


@pytest.mark.parametrize("break_it", ["hashes", "xml", "song", "write_only", "stock", "seal"])
def test_s5s_references_refuse_a_wrong_field(tmp_path, monkeypatch, break_it):
    from learn import product_stock as PS

    entry, root = _s5_tree(tmp_path, monkeypatch)
    t = TAGS[0]
    if break_it == "hashes":
        (root / "runs" / t / "carrier.json").write_text(json.dumps({"carrier_sha256": "other"}))
    elif break_it == "xml":
        (root / "runs" / f"{t}.xml").write_bytes(b"<other/>")
    elif break_it == "song":
        (tmp_path / f"{t}.flac").write_bytes(b"other")
    elif break_it == "write_only":
        monkeypatch.setattr(PA, "reference_xml", lambda *a, **k: "other")
    elif break_it == "stock":
        monkeypatch.setattr(PS, "stock_now", lambda data=None: {"model_data": {"k": "2"}, "stock_audio": {}})
    else:
        entry[PA.STOCK_ADOPTED_KEY]["sha256"] = "other"
    with pytest.raises(SystemExit):
        PA.make_plan(tmp_path, entry=entry, log=lambda *_: None)
    assert not (PA.run_root(tmp_path) / "plan.json").exists()


def test_s5s_cards_render_as_s5_did(tmp_path, monkeypatch):
    calls = []

    def fake_card(t, cls, doc, want, data=None):
        calls.append((t, cls, doc, want))
        return {"j0": {"A": 3.0, "B": 3.3}, "renders": 2}

    row = {"cls": "crunch", "reference": PA.REF_S5, "render_path": "RP", "card": {"j0_B": 3.0}}
    assert PA.render_card("crunch", TAGS[1], {"amp": "y"}, row, tmp_path, card=fake_card) == {"j0_A": 3.0, "j0_B": 3.3}
    assert calls == [(TAGS[1], "crunch", {"amp": "y"}, "RP")]
    seen = []
    monkeypatch.setattr(PA, "reference_doc", lambda d, kind: (seen.append(kind) or {"amp": "y"}, "sha"))
    plan = {"reference": PA.REF_S5, "songs": {TAGS[1]: row}}
    compare = {"songs": {TAGS[1]: {"equal": {"answer": False}}}}
    have = PA.do_cards(plan, compare, {TAGS[1]: str(tmp_path / "w")}, tmp_path, log=lambda *_: None, card=fake_card)
    assert seen == [PA.REF_S5] and abs(have[TAGS[1]]["ln_B"] - math.log(1.1)) < 1e-12


def test_the_null_rule_follows_the_reference(tmp_path):
    compare, cards = _compare(False, [], ("exact", "exact"))
    r = PA.run_root(tmp_path)
    r.mkdir(parents=True)
    (r / "compare-u5.json").write_text(json.dumps(compare))
    out = PA.do_outcome({"reference": PA.REF_S5}, tmp_path)
    assert out["code"] == "PCF-exact" and out["reference"] == PA.REF_S5
    assert out["null_rule"]["songs"].startswith("none") and "none" in out["wording"]


def test_a_plan_needs_its_seal(tmp_path):
    with pytest.raises(SystemExit, match="no plan"):
        PA.sealed_plan(tmp_path, entry={})
    p = PA.run_root(tmp_path) / "plan.json"
    p.parent.mkdir(parents=True)
    p.write_text("{}\n")
    with pytest.raises(SystemExit, match=PA.KEY_PLAN):
        PA.sealed_plan(tmp_path, entry={})
    assert PA.sealed_plan(tmp_path, entry={PA.KEY_PLAN: {"sha256": PA.file_sha(p)}}) == {}
    with pytest.raises(SystemExit, match="no plan"):
        PA.main(["cards", "--data-dir", str(tmp_path / "none")])


# --- cards (a fake renderer: no render here) ---------------------------------------------------------------------------------

def test_cards_render_only_a_differing_preset_under_a_marker(tmp_path, monkeypatch):
    from learn import product_parity as PP
    from learn import product_stock as PS

    calls = []
    monkeypatch.setattr(PP, "product_doc", lambda w: ({"amp": "x"}, "preset-" + pathlib.Path(w).name))

    def fake(cls, t, doc, row, data=None, make=None, render=None, card=None):
        live = [m for m in PS.markers(data) if m["ended"] is None]
        calls.append((cls, t, len(live)))
        return {"j0_A": 2.0, "j0_B": 2.2}

    monkeypatch.setattr(PA, "render_card", fake)
    plan = {"songs": {t: {"cls": c, "render_path": "r", "card": {"j0_B": 2.0}} for c, t in PA.SONGS.items()}}
    compare = {"songs": {TAGS[0]: {"equal": {"answer": True}}, TAGS[1]: {"equal": {"answer": False}}}}
    works = {t: str(tmp_path / t) for t in TAGS}
    have = PA.do_cards(plan, compare, works, tmp_path, log=lambda *_: None)
    assert list(have) == [TAGS[1]] and calls == [("crunch", TAGS[1], 1)]
    assert abs(have[TAGS[1]]["ln_B"] - math.log(1.1)) < 1e-12 and have[TAGS[1]]["renders"] == PA.CARD_RENDERS
    assert all(m["ended"] for m in PS.markers(tmp_path))
    PA.do_cards(plan, compare, works, tmp_path, log=lambda *_: None)            # resumes: nothing rendered twice
    assert len(calls) == 1


def test_outcome_once(tmp_path):
    compare, cards = _compare(False, [], ("exact", "near"))
    compare["songs"][TAGS[0]]["first_differing"] = None
    compare["songs"][TAGS[1]]["first_differing"] = "carrier"
    r = PA.run_root(tmp_path)
    r.mkdir(parents=True)
    (r / "compare-u5.json").write_text(json.dumps(compare))
    (r / "cards.json").write_text(json.dumps({"songs": cards}))
    out = PA.do_outcome({}, tmp_path)
    assert out["code"] == "PCF-within" and out["first_differing"][TAGS[1]] == "carrier"
    assert out["null_rule"]["read"] == "beside only" and out["null_rule"]["songs"].startswith("crunch only")
    with pytest.raises(SystemExit, match="written once"):
        PA.do_outcome({}, tmp_path)


# --- the candidate lock -----------------------------------------------------------------------------------------------------

def test_the_candidate_lock():
    used = {"numpy": {"/a/.venv/site-packages": "2.5.1", "/b/site-packages": "2.5.4"},
            "einops": {"/a/.venv/site-packages": "0.8.1", "/b/site-packages": "0.8.2"},
            "msgpack": {"/b/site-packages": "1.2.3"}, "numba": {"/b/site-packages": "0.68.0", "/c/site-packages": "0.68.1"}}
    out = PA.candidate_lock(used, "/a/.venv/site-packages")
    assert out["pins"]["numpy"] == "2.5.1" and out["pins"]["torch"] == "2.14.0" and out["pins"]["scipy"] == "1.18.0"
    assert out["pins"]["einops"] == "0.8.1" and out["pins"]["msgpack"] == "1.2.3"
    assert out["conflicts"] == {"numba": ["0.68.0", "0.68.1"]}


def test_the_lock_reads_the_traced_imports(tmp_path):
    site = tmp_path / "v" / "lib" / "site-packages"
    (site / "foo").mkdir(parents=True)
    (site / "foo" / "__init__.py").write_text("")
    di = site / "foo_dist-1.2.dist-info"
    di.mkdir()
    (di / "METADATA").write_text("Metadata-Version: 2.1\nName: foo-dist\nVersion: 1.2\n")
    (di / "RECORD").write_text("foo/__init__.py,,\nfoo_dist-1.2.dist-info/METADATA,,\n")
    rep = {"paths": [{"class": "environment", "path": str(site / "foo" / "__init__.py")},
                     {"class": "environment", "path": str(site / "foo_dist-1.2.dist-info" / "METADATA")},
                     {"class": "system", "path": "/usr/lib/x"}]}
    assert PA.lock_from_reports([rep]) == {"foo-dist": {str(site): "1.2"}}


# --- no git, no origin/board; the module ------------------------------------------------------------------------------------

def test_no_git_and_no_origin_board():
    tree = ast.parse((REPO / "learn" / "product_parity_anymac.py").read_text())
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            assert n.value != "git" and "origin/" not in n.value and not n.value.startswith("git "), n.value
    src = (REPO / "learn" / "product_parity_anymac.py").read_text()
    assert "main_entry" not in src and "board_entry_main" not in src


def test_the_runner_writes_no_plan_on_import_and_the_songs_are_u0s():
    assert PA.SONGS == PT.PARITY_SONGS and PA.CARD_RENDERS == 2
    assert PA.KEY_PLAN == "phase_product_anymac_plan" and PA.KEY_OUTCOME == "phase_product_anymac_outcome"


def test_standard_library_at_import():
    tree = ast.parse((REPO / "learn" / "product_parity_anymac.py").read_text())
    top = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    top |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    assert top <= {"__future__", "argparse", "hashlib", "json", "math", "os", "pathlib", "shutil", "subprocess", "sys",
                   "tempfile", "time", "learn"}


def test_the_starved_answers_trace_by_default_on_the_cpu_and_keep_the_scratch():
    """The U1 code review's note 1: traced, on the CPU, the scratch moved aside (never deleted), the bundle's input
    level; the command line keeps those defaults."""
    import inspect

    d = inspect.signature(PA.starved_answers).parameters
    assert (d["trace"].default, d["device"].default, d["portable"].default) == (True, "cpu", True)
    src = inspect.getsource(PA.starved_answers)
    assert "shutil.move" in src and "rmtree" not in src and "unlink" not in src
    assert '"DS_DEVICE"' in src and "PT.leak(" in src and "PT.write_hook(" in src
    main = inspect.getsource(PA.main)
    assert 'st.add_argument("--device", default="cpu"' in main and "trace=not a.no_trace" in main
    from learn import product_records as PRC

    assert not hasattr(PRC, "starved_answers")              # out of the product path's import closure



def test_the_references_row_is_the_declaration():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    e = next(x for x in led["tests"] if x["test_id"] == "board")
    assert json.loads(json.dumps(e[PA.KEY_REFS])) == json.loads(json.dumps(PA.declaration_references()))
    assert set(e[PA.KEY_REFS]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(PA.KEY_REFS) > ks.index(PA.STOCK_ADOPTED_KEY) > ks.index("phase_product_anymac_bundle")
    text = json.dumps(e[PA.KEY_REFS])
    assert "/Users/" not in text and "~/" not in text

# --- this Mac (zero renders) ------------------------------------------------------------------------------------------------

@pytest.mark.skipif(not (DATA / "product-parity" / "cards.json").exists(), reason="this Mac's sealed runs are absent")
def test_on_this_mac_the_references_hold(tmp_path):
    pytest.importorskip("numpy")                       # the stem's and the start's hashes
    entry = PA.local_entry()
    if PA.reference_kind(entry) == PA.REF_S5:          # the stock adopted: S5's two runs, every field checked
        from learn import product_stock as PS

        if not (PS.adopt_root() / "runs.json").exists():
            pytest.skip("S5's records are absent on this Mac")
        refs = PA.s5_references(entry=entry, tmp=tmp_path, log=lambda *_: None)
        assert set(refs["songs"]) == set(TAGS)
        for t, row in refs["songs"].items():
            assert row["reference"] == PA.REF_S5 and isinstance(row["card"]["j0_B"], float)
            assert all(row["hashes"][k] for k in ("stem", "start", "di", "carrier", "answer", "answers"))
            assert row["route"]["route"] == entry[PA.STOCK_ADOPTED_KEY]["runs"][t]["route"]
        assert PA.reference_work("clean", entry=entry) == PA.s5_work(PA.SONGS["clean"])
        return
    for cls, t in PA.SONGS.items():
        w, pp = PA.sealed_work(cls), PA.parity_plan_path(cls)
        assert PA.seal_refusal(entry, PA.parity_key(cls), PA.file_sha(pp)) is None
        card = json.loads(PA.cards_path(cls).read_text())["songs"][t]
        assert PA.card_refusal(card, PA.preset_sha(w), json.loads(pp.read_text())["render_path"]) is None
        h = PA.sealed_hashes(w)
        assert all(h[k] for k in ("stem", "start", "di", "carrier", "answer", "answers"))
        assert PA.reference_xml(w, cls, tmp_path, log=lambda *_: None) == \
            PA.reference_xml(w, cls, tmp_path / "again", log=lambda *_: None)
        assert PA.reference_work(cls, entry=entry) == w
