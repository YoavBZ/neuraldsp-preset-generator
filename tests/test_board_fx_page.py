"""brd-fx's page, Phase 3 (`learn/board_fx_page.py`): the declaration in the ledger with the user's choice, the page
draw's resolution and its refusals (B7, N5, a short draw), the forms (B2's reuse for dry crunch only), the frozen setter
applied or refused (freeze_refusal, an unsealed freeze, a dev cell other than SET-lean), the one-letter keep and the
lists, the cards at 0 s with preroll_s in their records, the hold reading the prerolls from the clip records, the held
and stopped cells, the page's refusals and the outcome's lines. Test songs and files are plainly made up; no render."""

import json
import math
import pathlib

import pytest

from learn import board as B
from learn import board_fx as F
from learn import board_fx_page as FP
from learn import board_fx_run as RUN

REPO = pathlib.Path(__file__).resolve().parents[1]
HEXLESS = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
TABLES = ({"13": "1/4", "14": "1/8"}, {"5": "1/8", "6": "1/16"})


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


# --- the declaration --------------------------------------------------------------------------------------------------------

def test_the_phase_3_declaration_is_in_the_ledger_with_the_users_choice():
    e = _ledger_entry()
    ks = list(e)
    d = e[FP.KEY_PAGE]
    assert d == {**FP.page_doc(), "declared": d["declared"]}
    assert ks.index(FP.KEY_PAGE) == ks.index(F.KEY_FREEZE) + 1
    assert FP.KEY_PAGE == "phase_board_fx_page" and FP.KEY_PAGE not in F.FX_KEYS and FP.KEY_PAGE != F.KEY_PAGE_DRAW
    assert d["user"]["date"] == "2026-12-09" and "park, or build more songs" in d["user"]["thin"]
    assert "no re-analysis" in d["user"]["thin"] and "no re-analysis" in d["thin_then"]
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert d["keys"]["draw"] == F.KEY_PAGE_DRAW and d["keys"]["read"] == F.KEY_READ
    assert d["pre_s"] == 0.0 and d["one_letter_max"] == 3 and d["thin"] == B.BRDE_THIN
    assert B.leaks(json.dumps(d), patterns=HEXLESS) == []
    assert FP.declaration_refusal(e) is None
    assert "no phase_board_fx_page" in FP.declaration_refusal({})
    assert "user" in FP.declaration_refusal({FP.KEY_PAGE: {**d, "user": {}}})


def test_the_frozen_files_are_untouched_and_the_page_module_is_not_one_of_them():
    from learn import board_fx_set as FS

    e = _ledger_entry()
    assert FS.freeze_refusal(e[F.KEY_FREEZE]) is None
    assert "learn/board_fx_page.py" not in FS.FROZEN_FILES
    assert "BRDE-thin" in [c["code"] for c in B.BRDE_TABLE]


# --- the draw ---------------------------------------------------------------------------------------------------------------

def _factory(**over):
    s = {"reverb/reverbActive": "true", "reverb/reverbMix": "0.4", "reverb/reverbDecay": "2.5",
         "delay/delayActive": "false", "delay/delayTime": "350", "delay/delaySync": "0", "delay/delaySyncNote": "13",
         "delay/delayTempo": "90", "delay/delayMix": "0.3", "delay/delayFeedback": "0.25",
         "delay/delayPingPong": "true", "delay/delayWidth": "80", "tremolo/tremoloActive": "false",
         "tremolo/tremoloDepth": "0.6", "tremolo/tremoloRate": "3", "tremolo/tremoloSync": "false",
         "tremolo/tremoloSyncNote": "5"}
    s.update(over)
    return s


def _pool():
    rows = []
    for i in range(12):
        cls = "clean" if i % 2 else "crunch"
        rows.append({"tag": f"p{i:011x}", "root": "board", "cls": cls, "amp": "a", "di": f"di-{i}",
                     "session": f"ses-{i % 4}", "who": "pl", "fold": 2, "flag": False, "reuse": cls == "crunch"})
    return rows


def _dev():
    return {"songs": [{"di": "di-0", "file": "dev.xml"}, {"di": "di-1", "file": "dev2.xml"}]}


def _factory_set():
    return {"dev.xml": _factory(), "dev2.xml": _factory(),
            **{f"f{i}.xml": _factory(**({"delay/delayActive": "true"} if i % 2 else {"tremolo/tremoloActive": "true",
                                                                                      "tremolo/tremoloRate": "15"}))
               for i in range(10)},
            "dry.xml": _factory(**{"reverb/reverbActive": "false"})}


def test_a_made_up_page_draw_resolves_with_one_form_a_di_file_and_disjoint_from_dev():
    pool, dev, factory = _pool(), _dev(), _factory_set()
    cap = len(FP.dev_dis_left(pool, dev))
    assert cap == 10
    n, _ = F.page_size(0.3, 0.0, cap)
    page = F.page_draw(pool, dev, factory, n, 0.0)
    page["songs"] = FP.resolve_rows(page["songs"], factory, {s["tag"]: 120.0 for s in pool}, tables=TABLES)
    assert FP.page_refusal_rows(page, dev) is None
    dis = [s["di"] for s in page["songs"]]
    assert len(dis) == n == 10 and len(set(dis)) == n and not set(dis) & {"di-0", "di-1"}
    wet = [s for s in page["songs"] if s["form"] == "wet"]
    dry = [s for s in page["songs"] if s["form"] == "dry"]
    assert len(dry) == round(n * F.DRY_SHARE_LOW) and all(s["reuse"] for s in dry if s["cls"] == "crunch")
    for s in wet:
        assert s["file"] not in {"dev.xml", "dev2.xml", "dry.xml"} and s["kind"] == "+".join(s["effects"])
        assert s["page_tag"] == s["wet"] == F.wet_tag(s, F.SEED_PAGE) != F.wet_tag(s, F.SEED_DEV)
        assert s["block"][F.SWITCH[s["effects"][0]]] == "true"
        if s["level"] == "reduced":
            assert s["block"]["reverb/reverbMix"] == F.fmt(0.4 * 0.5)
    assert all(s["page_tag"] == s["tag"] and s["block"] is None and s["kind"] == "dry" for s in dry)
    counts = FP.draw_counts(page["songs"])
    assert sum(counts["wet"].values()) == len(wet) and sum(counts["levels"].values()) == len(wet)
    assert F.tremolo_out_of_range(wet)["count"] == sum(1 for s in wet if "tremolo" in s["effects"])


def test_the_page_draw_refuses_a_short_draw_a_dev_di_and_a_shared_tag():
    pool, dev = _pool(), _dev()
    page = {"songs": [{**pool[2], "form": "dry", "page_tag": pool[2]["tag"]}], "short": "wet: 3 of 4"}
    assert "short" in FP.page_refusal_rows(page, dev)
    page = {"songs": [{**pool[0], "form": "dry", "page_tag": "x"}], "short": None}
    assert "dev DI" in FP.page_refusal_rows(page, dev)
    two = [{**pool[2], "form": "dry", "page_tag": "x"}, {**pool[3], "form": "dry", "page_tag": "x"}]
    assert "share a tag" in FP.page_refusal_rows({"songs": two, "short": None}, dev)
    wet = [{**pool[3], "form": "wet", "page_tag": "w", "file": None}]
    assert "factory file" in FP.page_refusal_rows({"songs": wet, "short": None}, dev)


def test_a_block_key_the_dry_preset_lacks_refuses_the_draw():
    s = {"tag": "a", "block": {"reverb/reverbMix": "0.2", "reverb/reverbActive": "true"}}
    assert FP.block_key_refusal([s], {"a": {"reverb/reverbMix": "0", "reverb/reverbActive": "false"}}) is None
    assert "lacks" in FP.block_key_refusal([s], {"a": {"reverb/reverbActive": "false"}})
    assert "dry truth" in FP.block_key_refusal([s], {"a": {"reverb/reverbMix": "0", "reverb/reverbActive": "true"}})


def test_the_power_beside_is_zero_with_no_two_letter_song():
    assert FP.power_beside(0) == {"0.7": 0.0, "0.8": 0.0}


# --- the forms and the frozen setter ---------------------------------------------------------------------------------------

def test_only_dry_crunch_songs_reuse_a_sealed_run():
    draw = {"songs": [{"form": "wet", "page_tag": "w1", "tag": "s1", "root": "dyn", "cls": "crunch", "reuse": True,
                       "effects": ["reverb"], "kind": "reverb", "level": "shipped", "session": "x"},
                      {"form": "dry", "page_tag": "s2", "tag": "s2", "root": "dyn", "cls": "crunch", "reuse": True},
                      {"form": "dry", "page_tag": "s3", "tag": "s3", "root": "board", "cls": "clean", "reuse": False}]}
    forms = FP.page_forms(draw)
    assert [f["reuse"] for f in forms] == [False, True, False] and [f["form"] for f in forms] == ["w1", "s2", "s3"]
    assert [f["of"] for f in forms] == ["wet", "dry", "dry"]
    assert RUN.own({"forms": forms}) == [forms[0], forms[2]]


def _p_doc():
    st = {"reverb/reverbActive": "false", "reverb/reverbMix": "0", "reverb/reverbDecay": "1",
          "tremolo/tremoloActive": "false", "tremolo/tremoloDepth": "0", "tremolo/tremoloRate": "1",
          "delay/delayActive": "false", "delay/delayMix": "0", "delay/delayFeedback": "0", "delay/delayTime": "100",
          "delay/delaySync": "0", "delay/delayPingPong": "false", "delay/delayWidth": "0",
          "tremolo/tremoloSync": "false", F.SECTION_KEY: "true", "amp/gain": "5"}
    return {"select": 1, "settings": st, "amp": "a"}


def _measure(rev=0.01, trem=1.0, dropped=None):
    rec = {"base": 1.0, "candidates": {"delay/delayTime": "250", "tremolo/tremoloRate": "4"},
           "effects": {"reverb": {"mode": "loop", "score": rev, "point": {"reverb/reverbMix": 0.17,
                                                                         "reverb/reverbDecay": 2.59}},
                       "delay": {"mode": "loop", "score": 5.0, "point": {"delay/delayMix": 0.3}},
                       "tremolo": {"mode": "direct", "score": trem, "point": {"tremolo/tremoloDepth": 0.5}}},
           "renders": 52}
    if dropped:
        rec = {"dropped": dropped, "renders": 2}
    return rec


def test_the_setter_applies_the_frozen_decision_and_a_form_it_cannot_read_keeps_brd_prod():
    th = {"reverb": 0.0031, "tremolo": 22.1, "delay": math.inf}
    got = FP.set_form(_p_doc(), None, lambda: _measure(), th)
    assert got["set"] == ["reverb"] and got["fx_settings"]["reverb/reverbActive"] == "true"   # delay frozen never
    assert got["fx_settings"]["reverb/reverbMix"] == F.fmt(0.17) and got["fx_settings"]["delay/delayActive"] == "false"
    assert set(got["fx_settings"]) == set(_p_doc()["settings"])
    both = FP.set_form(_p_doc(), None, lambda: _measure(trem=30.0), th)
    assert both["set"] == ["reverb", "tremolo"] and both["fx_settings"]["tremolo/tremoloRate"] == "4"
    under = FP.set_form(_p_doc(), None, lambda: _measure(rev=0.003, trem=1.0), th)
    assert under["set"] == [] and under["fx_settings"] == _p_doc()["settings"]

    def never():
        raise AssertionError("a dropped form is never measured")

    dropped = FP.set_form(_p_doc(), "the carrier fell back", never, th)
    assert dropped["set"] == [] and dropped["fx_settings"] == _p_doc()["settings"] and dropped["measure"] is None
    nf = FP.set_form(_p_doc(), None, lambda: _measure(dropped=F.NON_FINITE), th)
    assert nf["set"] == [] and nf["dropped"] == F.NON_FINITE


def _dev_run(tmp_path, code="SET-lean", files=None):
    """A made-up dev run: set-dev.json and freeze.json under <tmp>/board-fx/dev/run/set; the ledger entry sealing them."""
    from learn import board_fx_set as FS

    sd = FS.set_root(tmp_path)
    sd.mkdir(parents=True)
    (sd / "set-dev.json").write_text(json.dumps({"code": code, "rows": []}))
    fz = {"thresholds": {"reverb": 0.003, "tremolo": 22.0, "delay": "never"},
          "files": files if files is not None else FS.frozen_files(),
          "set_dev_sha256": B.file_sha(sd / "set-dev.json")}
    (sd / "freeze.json").write_text(json.dumps(fz))
    return {F.KEY_DEV_OUT: {"sha256": B.file_sha(sd / "set-dev.json")},
            F.KEY_FREEZE: {"sha256": B.file_sha(sd / "freeze.json")}}


def test_the_frozen_setter_is_refused_unless_sealed_frozen_and_set_lean(tmp_path):
    from learn import board_fx_set as FS

    entry = _dev_run(tmp_path / "ok")
    fz, _, sd, _ = FP.frozen_setter(tmp_path / "ok", entry)
    assert fz["thresholds"]["delay"] == "never" and sd["code"] == "SET-lean"
    with pytest.raises(SystemExit, match="has no phase_board_fx_freeze"):
        FP.frozen_setter(tmp_path / "ok", {F.KEY_DEV_OUT: entry[F.KEY_DEV_OUT]})
    with pytest.raises(SystemExit, match="SET-none"):
        FP.frozen_setter(tmp_path / "none", _dev_run(tmp_path / "none", code="SET-none"))
    files = {**FS.frozen_files(), "learn/board_fx.py": "0" * 64}
    with pytest.raises(SystemExit, match="changed since the freeze"):
        FP.frozen_setter(tmp_path / "moved", _dev_run(tmp_path / "moved", files=files))


# --- the entries and their lists --------------------------------------------------------------------------------------------

def _rec(t, fx_same, trem=False):
    st = {"tremolo/tremoloActive": "true" if trem else "false"}
    return {"fx_sha256": "a" if fx_same else f"b{t}", "prod_sha256": "a", "set": [] if fx_same else ["reverb"],
            "fx": {"settings": st}, "dropped": None}


def test_the_lists_keep_three_one_letter_songs_and_leave_the_rest_off():
    recs = {f"t{i}": _rec(f"t{i}", fx_same=i < 6, trem=i == 7) for i in range(10)}
    got = FP.entries_doc(recs, {t: "wet" for t in recs})
    assert got["no_change"] == [f"t{i}" for i in range(6)]
    assert got["one_letter"] == F.one_letter_keep(got["no_change"]) and len(got["one_letter"]) == F.ONE_LETTER_MAX
    assert set(got["left_off"]) == set(got["no_change"]) - set(got["one_letter"]) and len(got["left_off"]) == 3
    assert got["two_letter"] == [f"t{i}" for i in range(6, 10)] and got["tremolo"] == ["t7"]
    assert set(got["on_page"]) == set(got["two_letter"]) | set(got["one_letter"])
    few = FP.entries_doc({k: recs[k] for k in ("t0", "t6")}, {"t0": "dry", "t6": "wet"})
    assert few["one_letter"] == ["t0"] and few["left_off"] == []
    board = FP.page_board(["t6", "t0"], {"t0": "clean", "t6": "crunch"})
    assert [s["tag"] for s in board["songs"]] == ["t0", "t6"] and board["songs"][1]["class"] == "crunch"


# --- the cards and the hold -----------------------------------------------------------------------------------------------------

def test_the_truth_control_passes_under_one_percent_of_cens_distance():
    assert FP.control_record({"A": 0.0, "B": 0.0}, {"A": 1.0, "B": 1.0})["passed"]
    bad = FP.control_record({"A": 0.02, "B": 0.0}, {"A": 1.0, "B": 1.0})
    assert not bad["passed"] and "half A" in bad["why"] and bad["preroll_s"] == {"truth": 0.0, "cen": 0.0}


def test_a_card_renders_at_0_s_and_its_record_carries_the_preroll(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_build as BB

    calls = []

    def render(make, di, doc, pre):
        calls.append((doc["select"], pre))
        return np.zeros(8) + 0.1

    parts = {"truth_preset": {"select": 3, "settings": {"amp/gain": "5"}, "amp": "a", "cls": "clean"},
             "di": np.zeros(8, np.float32), "truth": np.zeros(8), "place": {"mode": "fx-wet"}, "backing": None,
             "ref": np.zeros(8)}
    monkeypatch.setattr(B, "song_parts", lambda t, root: parts)
    monkeypatch.setattr(B, "cen_preset", lambda amp, cls: B.preset_doc(7, {"amp/gain": "1"}))
    judged = []

    def judge(truth, y, di):
        judged.append(1)
        return {"A": 0.0, "B": 0.0} if len(judged) == 1 else {"A": 1.0, "B": 1.0}   # the truth, then Cen and the card

    monkeypatch.setattr(B, "judge_truth", judge)
    monkeypatch.setattr(BB, "mix_candidate", lambda y, place, backing: (np.zeros(8), np.zeros(8)))
    monkeypatch.setattr(B, "level_check", lambda ref, mix: ({"ref": -23.0}, []))
    monkeypatch.setattr(B, "knob_record", lambda doc, tp: {"same_amp": True})
    doc = B.preset_doc(5, {"amp/gain": "4", "reverb/reverbActive": "true"})
    with pytest.raises(SystemExit, match="run `controls` first"):
        FP.render_card(F.FX, "t00000000001", doc, tmp_path, object(), render)
    assert "no truth control" in FP.controls_refusal(["t00000000001"], tmp_path)
    FP.page_control("t00000000001", parts, tmp_path, object(), render)
    assert FP.controls_refusal(["t00000000001"], tmp_path) is None
    rec = FP.render_card(F.FX, "t00000000001", doc, tmp_path, object(), render)
    assert [p for _, p in calls] == [0.0, 0.0, 0.0] and [s for s, _ in calls] == [3, 7, 5]   # truth, Cen, the letter
    assert rec["preroll_s"] == 0.0 and rec["render"] == FP.RENDER and rec["time_effects"] == B.time_effects_on(doc["settings"])
    stored = json.loads(B.clip_paths(F.FX, "t00000000001", tmp_path)[2].read_text())
    assert stored["preroll_s"] == 0.0
    ctl = json.loads(B.control_path("t00000000001", tmp_path).read_text())
    assert ctl["passed"] and ctl["render"] == FP.RENDER
    assert FP.clip_prerolls(F.FX, ["t00000000001", "t00000000002"], tmp_path) == {"t00000000001": 0.0,
                                                                                  "t00000000002": None}


def _hold_data(tmp_path, monkeypatch, prod_pre=0.0):
    root = FP.page_root(tmp_path)
    tags = [f"t{i:011x}" for i in range(4)]
    ent = {"two_letter": tags[:3], "on_page": tags, "tremolo": [tags[2]], "no_change": [tags[3]]}
    FP.entries_path(tmp_path).parent.mkdir(parents=True)
    FP.entries_path(tmp_path).write_text(json.dumps(ent))
    for name, j0, pre in ((F.FX, 0.9, 0.0), (F.PROD, 1.0, prod_pre)):
        B.score_json(name, root).parent.mkdir(parents=True)
        B.score_json(name, root).write_text(json.dumps({"songs": {t: {"j0": j0, "j0_by_half": {"A": j0, "B": j0}}
                                                                  for t in tags}}))
        for t in tags:
            p = B.clip_paths(name, t, root)[2]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"preroll_s": pre}))
    monkeypatch.setattr(FP, "entries_sealed", lambda data=None, entry=None: (ent, {}))
    return tags


def test_the_hold_reads_each_letters_preroll_from_its_clip_record(tmp_path, monkeypatch):
    tags = _hold_data(tmp_path, monkeypatch)
    doc = FP.do_hold(tmp_path)
    assert doc["songs"] == 2 and doc["flagged_out"] == [tags[2]] and doc["tags"] == sorted(tags[:3])
    assert doc["prerolls"][F.PROD] == {t: 0.0 for t in tags[:3]} and not doc["hold"]   # brd-fx closer: no hold
    assert json.loads(FP.hold_path(tmp_path).read_text())["entries_sha256"] == B.file_sha(FP.entries_path(tmp_path))
    rows = B.read_log(B.board_root(tmp_path))
    assert rows[-1]["event"] == "hold" and rows[-1]["read"] == F.READ
    with pytest.raises(SystemExit, match="checked once"):
        FP.do_hold(tmp_path)
    with pytest.raises(SystemExit, match="nothing to override"):
        FP.do_hold(tmp_path, user_yes="play it")


def test_the_hold_refuses_letters_at_different_prerolls_from_the_records(tmp_path, monkeypatch):
    _hold_data(tmp_path, monkeypatch, prod_pre=6.0)
    with pytest.raises(SystemExit, match="different or unrecorded prerolls"):
        FP.do_hold(tmp_path)
    assert FP.with_prerolls({"a": {"j0": 1}}, {"a": 0.0, "b": None}) == {"a": {"j0": 1, "preroll_s": 0.0},
                                                                         "b": {"preroll_s": None}}


def _held(tmp_path, user_yes=None):
    hp = FP.hold_path(tmp_path)
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps({"hold": True, "row": {"mean": 0.2, "lo90": 0.1, "hi90": 0.3, "songs": 9}, "half": "B",
                              "songs": 9, "user_yes": user_yes}))


def test_a_hold_refuses_the_page_and_reads_brde_held(tmp_path):
    with pytest.raises(SystemExit, match="hold is not checked"):
        FP.do_page(tmp_path, entry={})
    _held(tmp_path)
    with pytest.raises(SystemExit, match="BRDE-held"):
        FP.do_page(tmp_path, entry={})
    out = FP.do_read(tmp_path, held=True, entry={})
    assert out["code"] == "BRDE-held" and out["hold"]["hold"] and out["read"] == F.READ
    rows = B.read_log(B.board_root(tmp_path))
    assert rows[-1]["event"] == "read" and rows[-1]["code"] == "BRDE-held" and rows[-1]["first"] == F.FX
    with pytest.raises(SystemExit, match="read once"):
        FP.do_read(tmp_path, held=True, entry={})
    text = FP.do_outcome(tmp_path)
    assert text.startswith("BRDE-held:") and F.KEY_READ_OUT in text and "holds: yes" in text


def test_the_users_ask_lets_the_page_be_built(tmp_path, monkeypatch):
    _held(tmp_path, user_yes={"said": "play it"})
    with pytest.raises(SystemExit, match="does not hold"):
        FP.do_read(tmp_path, held=True, entry={})
    got = {}
    ent = {"on_page": ["t1", "t2"], "one_letter": ["t2"], "tremolo": ["t1", "t9"], "no_change": ["t2", "t3"],
           "left_off": ["t3"], "two_letter": ["t1"], "forms": {"t1": "wet", "t2": "dry", "t3": "dry"}}
    FP.entries_path(tmp_path).parent.mkdir(parents=True)
    FP.entries_path(tmp_path).write_text(json.dumps(ent))
    hold = json.loads(FP.hold_path(tmp_path).read_text())
    hold["entries_sha256"] = B.file_sha(FP.entries_path(tmp_path))
    FP.hold_path(tmp_path).write_text(json.dumps(hold))
    (FP.page_root(tmp_path) / "draw.json").write_text("{}")
    monkeypatch.setattr(FP, "entries_sealed", lambda data=None, entry=None: (ent, {}))
    monkeypatch.setattr(FP, "sealed_page_draw", lambda data=None, entry=None: {"songs": [
        {"tag": "src1", "page_tag": "t1", "wet": "t1", "di": "di-one", "session": "ses-x", "file": "Artists/x.xml"}]})
    monkeypatch.setattr(FP, "load_plan", lambda data=None, entry=None: {"forms": [{"form": "t1", "cls": "crunch"},
                                                                      {"form": "t2", "cls": "clean"}]})
    monkeypatch.setattr(B, "load_board", lambda root=None: {"songs": []})
    kp = B.key_path(F.READ, B.board_root(tmp_path))

    def build(args, songs, board, broot, roots, one_letter=(), tremolo=(), extra=None, words=()):
        got.update(songs=songs, roots=roots, one_letter=one_letter, tremolo=tremolo, extra=extra, words=words)
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text("{}")

    FP.do_page(tmp_path, entry={}, build=build)
    assert [s["tag"] for s in got["songs"]] == ["t1", "t2"] and got["songs"][0]["class"] == "crunch"
    assert got["one_letter"] == ["t2"] and got["tremolo"] == ["t1"] and got["extra"]["left_off"] == ["t3"]
    assert set(got["roots"].values()) == {FP.page_root(tmp_path)} and {"t1", "src1", "di-one", "ses-x"} <= got["words"] | {"t1"}
    assert got["extra"]["thin_then"] == FP.THIN_THEN and got["extra"]["no_change"] == ["t2", "t3"]


def test_a_sealed_stop_reads_brde_stopped(tmp_path):
    p = FP.run_root(tmp_path) / "stop.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"why": "a repeat not bit-exact"}))
    with pytest.raises(SystemExit, match="phase_board_fx_stop"):
        FP.do_read(tmp_path, stopped=True, entry={})
    out = FP.do_read(tmp_path, stopped=True, entry={F.KEY_STOP: {"sha256": B.file_sha(p)}})
    assert out["code"] == "BRDE-stopped" and out["stop"]["why"] == "a repeat not bit-exact"


# --- the outcome --------------------------------------------------------------------------------------------------------------

def _card(i, fx_rank, cls="crunch"):
    item = {"id": f"i{i}", "letters": {"A": [F.FX], "B": [F.PROD]} if i % 2 else {"A": [F.PROD], "B": [F.FX]}}
    heard = {F.FX: {"rank": fx_rank, "close": 2}, F.PROD: {"rank": 3 - fx_rank, "close": 1}}
    return {"tag": f"t{i:011x}", "kind": "built", "cls": cls, "artist": None, "repeat": False, "item": item,
            "heard": heard, "j0": {F.FX: 0.9, F.PROD: 1.0}}


def test_a_thin_read_prints_the_users_advance_decision():
    cards = [_card(i, 1) for i in range(5)]
    out = F.brde_outcome(cards, 5, forms={c["tag"]: "wet" for c in cards}, no_change=["x1", "x2"], sim_draws=0)
    assert out["code"] == "BRDE-thin"
    lines = FP.outcome_lines({**out, "one_letter": ["x1"], "left_off": ["x2"]}, "f" * 64)
    text = "\n".join(lines)
    assert text.startswith("BRDE-thin:") and FP.THIN_THEN in text and "no-change" in text
    assert lines[-1] == f"for the ledger's {F.KEY_READ_OUT}: " + json.dumps({"code": "BRDE-thin", "read_sha256": "f" * 64})
    above = F.brde_outcome([_card(i, 1) for i in range(12)], 12, sim_draws=0)
    assert above["code"] == "BRDE-above" and FP.THIN_THEN not in "\n".join(FP.outcome_lines(above, "f" * 64))
    with pytest.raises(SystemExit, match="not a brde-1 cell"):
        FP.outcome_lines({"code": "BRDS-held"}, "f" * 64)


def test_the_command_line_names_every_step_and_refuses_a_bare_read():
    assert FP.STEPS[:3] == ("declare", "draw", "build") and "outcome" in FP.STEPS
    with pytest.raises(SystemExit, match="--answers"):
        FP.main(["read", "--data-dir", "/nonexistent-data"])
    with pytest.raises(SystemExit, match="--why"):
        FP.main(["stop"])


def test_the_leak_words_cover_every_private_field():
    draw = {"songs": [{"tag": "src000000001", "page_tag": "w00000000001", "wet": "w00000000001", "di": "di-file-1",
                       "who": "player", "session": "session-a", "file": "Artists/Someone/x.xml"}]}
    assert FP.leak_words(draw) == {"src000000001", "w00000000001", "di-file-1", "player", "session-a",
                                   "Artists/Someone/x.xml"}


# --- the review's fixes (PR #690, 2026-12-09) ---------------------------------------------------------------------------------

def test_page_tags_are_disjoint_from_devs_source_wet_and_out_of_family_tags():
    pool = _pool()
    dev = {"songs": [{"di": "di-0", "file": "dev.xml", "tag": "devsrc000001", "wet": "devwet000001"}],
           "oof": [{"tag": "devsrc000001", "oof": "devoof000001"}]}
    ok = [{**pool[3], "form": "dry", "page_tag": pool[3]["tag"]}]
    assert FP.page_refusal_rows({"songs": ok, "short": None}, dev) is None
    for clash in ("devsrc000001", "devwet000001", "devoof000001"):
        row = [{**pool[3], "form": "dry", "tag": clash, "page_tag": clash}]
        assert "shared with dev" in FP.page_refusal_rows({"songs": row, "short": None}, dev), clash
    wet = [{**pool[3], "form": "wet", "page_tag": "devwet000001", "file": "f1.xml"}]
    assert "shared with dev" in FP.page_refusal_rows({"songs": wet, "short": None}, dev)


def test_a_missed_control_on_an_old_path_song_is_a_path_mismatch_never_brde_stopped():
    old = FP.control_failure("t1", {"mode": "built"}, "half A: ...")
    assert "PATH MISMATCH" in old and "not BRDE-stopped" in old and "RENDER_PATH_RULE" in old
    new = FP.control_failure("t1", {"render_path": B.RENDER_PATH}, "half A: ...")
    assert "technical fault" in new and "MISMATCH" not in new


def test_every_truth_control_runs_before_any_letter_and_misses_are_reported_together(tmp_path, monkeypatch):
    from learn import product_parity as PP

    tags = ["song00000001", "song00000002", "song00000003"]
    monkeypatch.setattr(RUN, "require_pin", lambda git=None: None)
    monkeypatch.setattr(PP, "disk_guard", lambda: None)
    monkeypatch.setattr(PP, "machine_check", lambda: None)
    monkeypatch.setattr(FP, "entries_sealed", lambda data=None, entry=None: ({"on_page": tags}, {}))
    monkeypatch.setattr(B, "song_parts", lambda t, root: {"place": {}})
    seen = []

    def control(t, parts, root, make, render=None):
        seen.append(t)
        rec = {"passed": t != tags[1], "why": None if t != tags[1] else "half B: 0.05 over 0.02", "renders": 4}
        p = B.control_path(t, root)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec))
        return rec

    monkeypatch.setattr(FP, "page_control", control)
    with pytest.raises(SystemExit, match=f"{tags[1]}: a PATH MISMATCH"):
        FP.do_controls(tmp_path, entry={}, make=object(), log=lambda s: None)
    assert seen == tags                                        # the whole pass ran before the report
    assert "missed on" in FP.controls_refusal(tags, FP.page_root(tmp_path))
    monkeypatch.setattr(FP, "entries_sealed", lambda data=None, entry=None: ({"on_page": tags}, {F.FX: {}, F.PROD: {}}))
    with pytest.raises(SystemExit, match="missed on"):
        FP.do_render(tmp_path, entry={}, make=object())        # no letter renders after a missed control


def test_every_step_after_the_plan_rereads_the_draws_seal(tmp_path):
    with pytest.raises(SystemExit, match="no phase_board_fx_page"):
        FP.load_plan(tmp_path, entry={})


def _set_rec(form, prod_st, fx_st):
    return {"form": form, "prod": {"select": 1, "settings": prod_st}, "fx": {"select": 1, "settings": fx_st},
            "prod_sha256": FP.doc_sha(1, prod_st), "fx_sha256": FP.doc_sha(1, fx_st), "freeze_sha256": "fz",
            "set": [] if fx_st == prod_st else ["reverb"], "dropped": None, "renders": 52}


def _entries_data(tmp_path, monkeypatch, recs):
    plan = {"forms": [{"form": f, "cls": "clean" if i % 2 else "crunch", "of": "wet" if i else "dry"}
                      for i, f in enumerate(recs)]}
    p = FP.run_root(tmp_path) / "plan.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(plan))
    for f, r in recs.items():
        FP.set_path(f, tmp_path).parent.mkdir(parents=True, exist_ok=True)
        FP.set_path(f, tmp_path).write_text(json.dumps(r))     # the JSON round trip the setter's records take
    monkeypatch.setattr(FP, "sealed_page_draw", lambda data=None, entry=None: {})
    monkeypatch.setattr(FP, "frozen_setter", lambda data=None, entry=None: ({}, "fz", {}, "sd"))
    monkeypatch.setattr(B, "head_commit", lambda: "a" * 40)
    return plan


def test_the_entries_are_written_from_the_setters_records_with_sure_thin(tmp_path, monkeypatch):
    off = {"reverb/reverbActive": "false", "reverb/reverbMix": "0", "amp/gain": "5"}
    on = {**off, "reverb/reverbActive": "true", "reverb/reverbMix": "0.17"}
    recs = {"song00000001": _set_rec("song00000001", off, dict(off)), "song00000002": _set_rec("song00000002", off, on),
            "song00000003": _set_rec("song00000003", off, on)}
    plan = _entries_data(tmp_path, monkeypatch, recs)
    doc = FP.do_entries(plan, tmp_path, log=lambda s: None, entry={})
    assert doc["no_change"] == ["song00000001"] and doc["one_letter"] == ["song00000001"]
    assert doc["two_letter"] == ["song00000002", "song00000003"] and doc["sure_thin"] and doc["thin"] == B.BRDE_THIN
    stored = json.loads(FP.entries_path(tmp_path).read_text())
    assert stored["sure_thin"] is True and stored["entries"][F.FX]["sha256"] == B.file_sha(
        B.entry_json(F.FX, FP.page_root(tmp_path)))
    e, _, docs = B.load_entry(F.FX, FP.page_root(tmp_path))
    assert docs["song00000002"]["settings"] == on and e["scope"] == "built"
    with pytest.raises(SystemExit, match="written once"):
        FP.do_entries(plan, tmp_path, log=lambda s: None, entry={})


def test_the_entries_refuse_a_preset_the_setter_did_not_record_and_a_time_effect_on_brd_prod(tmp_path, monkeypatch):
    off = {"reverb/reverbActive": "false", "amp/gain": "5"}
    bad = _set_rec("song00000001", off, off)
    bad["fx_sha256"] = "0" * 64
    plan = _entries_data(tmp_path / "a", monkeypatch, {"song00000001": bad})
    with pytest.raises(SystemExit, match="not the preset the setter recorded"):
        FP.do_entries(plan, tmp_path / "a", log=lambda s: None, entry={})
    wet = {"reverb/reverbActive": "true", "amp/gain": "5"}
    plan = _entries_data(tmp_path / "b", monkeypatch, {"song00000001": _set_rec("song00000001", wet, wet)})
    with pytest.raises(SystemExit, match="time effects on"):
        FP.do_entries(plan, tmp_path / "b", log=lambda s: None, entry={})
    assert not B.entry_json(F.PROD, FP.page_root(tmp_path / "b")).exists()


def test_the_setter_step_measures_readable_forms_only_and_records_both_presets(tmp_path, monkeypatch):
    from learn import board_fx_set as FS
    from learn import product_rebuild as PR

    modes = {"reverb": "loop", "delay": "loop", "tremolo": "direct"}
    monkeypatch.setattr(RUN, "require_pin", lambda git=None: None)
    monkeypatch.setattr(FP, "sealed_page_draw", lambda data=None, entry=None: {})
    monkeypatch.setattr(FP, "frozen_setter", lambda data=None, entry=None: (
        {"thresholds": {"reverb": 0.0031, "tremolo": 22.1, "delay": "never"}}, "fz", {}, "sd"))
    monkeypatch.setattr(RUN, "sealed", lambda path, key, entry=None: {"modes": modes})
    monkeypatch.setattr(RUN, "drop_reason", lambda d: "the carrier fell back" if d.name == "dryform00001" else None)
    order = []
    monkeypatch.setattr(PR, "model_preset", lambda d: order.append(("pre", d.name)) or {"cls": "crunch"})
    monkeypatch.setattr(FS, "prod_doc", lambda route, pre: order.append(("prod", route["route"])) or _p_doc())
    plan = {"freeze_sha256": "fz", "forms": [
        {"form": "wetform00001", "of": "wet", "cls": "crunch", "reuse": False, "tag": "src000000001"},
        {"form": "dryform00001", "of": "dry", "cls": "clean", "reuse": False, "tag": "dryform00001"}]}
    for f in plan["forms"]:
        FP.work(f["form"], tmp_path).mkdir(parents=True)
        (FP.work(f["form"], tmp_path) / "route.json").write_text(json.dumps({"route": "rebuild", "reason": None}))
    measured = []

    def measure_of(d, p_doc, got_modes, make, pre):
        measured.append((d.name, got_modes, pre))
        return _measure()

    renders = FP.do_set(plan, data=tmp_path, log=lambda s: None, make=object(), entry={}, measure_of=measure_of)
    assert renders == 52 and measured == [("wetform00001", modes, 0.0)]
    assert order == [("pre", "wetform00001"), ("prod", "rebuild"), ("pre", "dryform00001"), ("prod", "rebuild")]
    w = json.loads(FP.set_path("wetform00001", tmp_path).read_text())
    d = json.loads(FP.set_path("dryform00001", tmp_path).read_text())
    assert w["set"] == ["reverb"] and not w["no_change"] and w["fx_sha256"] == FP.doc_sha(1, w["fx"]["settings"])
    assert d["dropped"] == "the carrier fell back" and d["no_change"] and d["measure"] is None
    assert FP.do_set(plan, data=tmp_path, log=lambda s: None, make=object(), entry={}, measure_of=measure_of) == 0
    with pytest.raises(SystemExit, match="another freeze"):
        FP.do_set({**plan, "freeze_sha256": "other"}, data=tmp_path, make=object(), entry={}, measure_of=measure_of)


def test_the_draw_step_on_a_made_up_pool(tmp_path, monkeypatch):
    pytest.importorskip("numpy")                              # board.power, beside
    from learn import board_fx_build as FB

    pool, factory = _pool(), _factory_set()
    dev = {"songs": [{"di": "di-0", "file": "dev.xml", "tag": "devsrc000001", "wet": "devwet000001"},
                     {"di": "di-1", "file": "dev2.xml", "tag": "devsrc000002", "wet": "devwet000002"}], "oof": []}
    plan = {"forms": [{"form": f"w{i}", "of": "wet"} for i in range(4)] + [{"form": f"d{i}", "of": "dry"}
                                                                           for i in range(2)]}
    rows = [{"form": "w0", "set": ["reverb"]}, {"form": "w1", "set": []}, {"form": "w2", "set": []},
            {"form": "w3", "set": []}, {"form": "d0", "set": []}, {"form": "d1", "set": []}]
    for p in (F.part_root("dev", tmp_path) / "draw.json", RUN.run_root(tmp_path) / "plan.json"):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}")
    monkeypatch.setattr(FP, "frozen_setter", lambda data=None, entry=None: ({}, "fz", {"rows": rows}, "sd"))
    monkeypatch.setattr(FB, "sealed_draw", lambda data=None, entry=None: dev)
    monkeypatch.setattr(RUN, "load_plan", lambda data=None: plan)
    entry = {FP.KEY_PAGE: FP.page_doc()}
    keys = _factory(**{"reverb/reverbActive": "false"})
    kw = {"factory": factory, "pool": pool, "tempo_of": lambda s, data=None: 120.0,
          "preset_of": lambda s, data=None: keys}
    doc, sha = FP.make_draw(tmp_path, entry, dry_run=True, **kw)
    assert sha is None and not (FP.page_root(tmp_path) / "draw.json").exists()
    assert doc["catch"] == 0.25 and doc["false_on"] == 0.0 and doc["cap"] == 10 and doc["n"] == 10
    assert doc["n_dry"] == 2 and doc["freeze_sha256"] == "fz" and doc["user"] == FP.USER
    assert {s["di"] for s in doc["songs"]}.isdisjoint({"di-0", "di-1"}) and doc["expected_two_letter"] == 2.0
    assert set(doc["power_beside"]) == {"0.7", "0.8"} and doc["tremolo_out_of_range"]["count"] >= 0
    doc2, sha = FP.make_draw(tmp_path, entry, **kw)
    assert sha == B.file_sha(FP.page_root(tmp_path) / "draw.json") and doc2["songs"] == doc["songs"]
    with pytest.raises(SystemExit, match="written once"):
        FP.make_draw(tmp_path, entry, **kw)
    with pytest.raises(SystemExit, match="lacks"):
        FP.make_draw(tmp_path / "x", entry, dry_run=True, **{**kw, "preset_of": lambda s, data=None: {"amp/gain": "5"}})
    with pytest.raises(SystemExit, match="no phase_board_fx_page"):
        FP.make_draw(tmp_path, {}, dry_run=True, **kw)


def test_the_page_draw_is_sealed_after_the_declaration_with_the_frozen_setter():
    e = _ledger_entry()
    ks = list(e)
    d = e[F.KEY_PAGE_DRAW]
    assert ks.index(F.KEY_PAGE_DRAW) == ks.index(FP.KEY_PAGE) + 1 and d["renders"] == 0
    assert d["sha256"].startswith("c24bf62a") and d["freeze_sha256"] == e[F.KEY_FREEZE]["sha256"]
    assert d["set_dev_sha256"] == e[F.KEY_DEV_OUT]["sha256"] and d["seed"] == F.SEED_PAGE
    assert d["size"]["n"] == 28 == d["size"]["wet"] + d["size"]["dry"] and d["size"]["dry"] == 6
    assert d["counts"]["reused"] == d["counts"]["dry"]["crunch"] == 3
    assert d["expected_two_letter"] < d["thin"] == B.BRDE_THIN
    assert B.leaks(json.dumps(d), patterns=HEXLESS) == []


def test_both_entries_are_sealed_after_the_draw_and_the_page_is_sure_thin():
    e = _ledger_entry()
    ks = list(e)
    fx, prod = e[F.KEY_ENTRY_FX], e[F.KEY_ENTRY_PROD]
    assert ks.index(F.KEY_ENTRY_FX) == ks.index(F.KEY_PAGE_DRAW) + 1 and ks.index(F.KEY_ENTRY_PROD) == ks.index(
        F.KEY_ENTRY_FX) + 1
    assert fx["sha256"].startswith("b47e16ab") and prod["sha256"].startswith("f2bd6ab2")
    assert fx["presets_sha256"] == prod["presets_sha256"]            # the setter changed no song: one preset set
    assert fx["page_draw_sha256"] == e[F.KEY_PAGE_DRAW]["sha256"] and fx["freeze_sha256"] == e[F.KEY_FREEZE]["sha256"]
    lists = fx["page_lists"]
    assert lists["two_letter"] == 0 and lists["sure_thin"] is True and lists["songs"] == 28 == lists["no_change"]
    assert len(lists["one_letter"]) == F.ONE_LETTER_MAX and lists["set"] == {}
    for d in (fx, prod):
        assert d["songs"] == 28 and d["scope"] == "built" and B.leaks(json.dumps(d), patterns=HEXLESS) == []


def test_brde1_outcome_is_thin_certain_with_no_sitting_and_brd_fx_parked():
    e = _ledger_entry()
    ks = list(e)
    o = e[F.KEY_READ_OUT]
    assert ks.index(F.KEY_READ_OUT) == ks.index(F.KEY_ENTRY_PROD) + 1 and F.KEY_READ not in e and F.KEY_STOP not in e
    cell = B.coded_cell(F.FX, F.PROD, o["code"], rid=F.READ)
    assert o["code"] == "BRDE-thin" and cell is not None and o["cell"]["then"] == cell["then"]
    assert o["certain"] is True and o["read_sha256"] is None and o["thin_then"] == FP.THIN_THEN
    c = o["counts"]
    assert c["two_letter"] == 0 and c["setter_not_read"] + c["two_letter"] < B.BRDE_THIN   # certain, as the audit says
    assert c["songs"] == c["no_change"] == 28 and c["setter_read"] + c["setter_not_read"] == 28
    assert c["tremolo_in_the_truth"] == 4 and c["tremolo_set_by_brd_fx"] == 0               # the audit's correction 1
    assert o["entries_json_sha256"] == e[F.KEY_ENTRY_FX]["entries_json_sha256"]
    assert o["presets_sha256"] == e[F.KEY_ENTRY_FX]["presets_sha256"] == e[F.KEY_ENTRY_PROD]["presets_sha256"]
    r = o["renders"]                                                                         # the audit's correction 2
    assert r["page"]["total"] == 6181 == sum(v for k, v in r["page"].items() if k != "total")
    assert r["page"]["setter"] == 1092 and r["controls_and_cards"] == 0
    assert r["brd_fx_total"]["total"] == 13579 == r["brd_fx_total"]["fxk"] + r["brd_fx_total"]["dev"] + 6181
    assert o["audit_sha256"].startswith("eecd70fd") and set(o["corrections"]) == {"1", "2"}
    assert o["decision"]["words"] == "Park, plan a delay detector" and "unchanged" in o["decision"]["product"]
    assert B.leaks(json.dumps(o), patterns=HEXLESS) == []
