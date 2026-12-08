"""brd-fx's runner (`learn/board_fx_run.py`, unit U2): the forms (a wet twin and a dry song a dev song, the crunch dry
form reused from product-parity-crunch's sealed run, B2), the reuse and pin refusals, FXK's presets and renders (fresh,
primed, prerolled, through the carrier; injected), the FXK song rows and cells, the search list only after FXK-go (B1),
D1 never writing the product folder's delay.json, the seals refused when absent, and FXW's pairs. Every render is
injected; test songs are plainly made up."""

import json
import subprocess
import sys
import types

import pytest

from learn import board as B
from learn import board_fx as F
from learn import board_fx_run as RUN


def _draw():
    songs = []
    for i, (cls, kind) in enumerate((("clean", "delay"), ("crunch", "reverb"), ("crunch", "tremolo"))):
        s = {"tag": f"{i:012x}", "root": "board" if cls == "clean" else "dyn", "cls": cls, "kind": kind,
             "effects": list(F.KINDS[kind]), "level": "shipped", "reuse": cls == "crunch", "file": f"f{i}.xml",
             "block": {}}
        s["wet"] = F.wet_tag(s)
        songs.append(s)
    oof = [{"tag": songs[0]["tag"], "cls": "clean", "effect": "delay"}]
    oof[0]["oof"] = F.oof_tag(oof[0])
    return {"songs": songs, "oof": oof}


def test_each_dev_song_has_a_wet_and_a_dry_form_and_only_crunch_dry_forms_are_reused():
    forms = RUN.plan_forms(_draw())
    assert [f["of"] for f in forms] == ["wet", "dry", "wet", "dry", "wet", "dry", "oof"]
    assert [f["reuse"] for f in forms] == [False, False, False, True, False, True, False]
    assert forms[0]["form"] == _draw()["songs"][0]["wet"] and forms[1]["form"] == forms[1]["tag"]
    assert forms[-1]["effects"] == ["delay"] and forms[-1]["kind"] == "oof"
    plan = {"forms": forms}
    assert [f["form"] for f in RUN.own(plan)] == [f["form"] for f in forms if not f["reuse"]]
    assert len(RUN.own(plan, (0, 2))) + len(RUN.own(plan, (1, 2))) == 5


def test_a_reused_run_must_be_the_sealed_one_on_the_rebuild_route():
    row = {"stem_sha256": "a", "start_sha256": "b", "di_sha256": "c", "carrier_sha256": "d"}
    got = {"stem": "a", "start": "b", "di": "c", "carrier": "d"}
    assert RUN.reuse_refusal("t", row, got, {"route": "rebuild"}) is None
    assert "carrier" in RUN.reuse_refusal("t", row, {**got, "carrier": "x"}, {"route": "rebuild"})
    assert "rebuild route" in RUN.reuse_refusal("t", row, got, {"route": "model"})
    assert "not in" in RUN.reuse_refusal("t", None, got, {"route": "rebuild"})


def test_the_product_code_is_pinned_to_0_7_133():
    def git(*a):
        if a[0] == "rev-parse":
            return types.SimpleNamespace(returncode=0, stdout="BLOB\n")
        return types.SimpleNamespace(returncode=0, stdout=("OTHER\n" if a[1].endswith("product_path.py") else "BLOB\n"))

    assert "learn/product_path.py" in RUN.pinned_refusal(git)
    same = lambda *a: types.SimpleNamespace(returncode=0, stdout="BLOB\n")   # noqa: E731
    assert RUN.pinned_refusal(same) is None
    assert RUN.PRODUCT_COMMIT == "861f819c"


def test_fxk_adds_one_true_module_at_a_time_to_p0():
    p0 = {"select": 2, "settings": {"amp/gain": "4", "reverb/reverbActive": "false", "reverb/reverbMix": "0.1",
                                    "delay/delayActive": "false", "delay/delayMix": "0.1",
                                    F.SECTION_KEY: "false"}}
    block = {"reverb/reverbActive": "true", "reverb/reverbMix": "0.3", "delay/delayActive": "true",
             "delay/delayMix": "0.4"}
    f = {"of": "wet", "effects": ["reverb", "delay"]}
    docs = RUN.fxk_docs(p0, f, block)
    assert set(docs) == {"base", "reverb", "delay"} and docs["base"]["settings"] == p0["settings"]
    assert docs["reverb"]["settings"]["reverb/reverbMix"] == "0.3" and docs["reverb"]["settings"]["delay/delayMix"] == "0.1"
    assert docs["delay"]["settings"]["delay/delayActive"] == "true"
    assert docs["delay"]["settings"]["reverb/reverbActive"] == "false" and docs["delay"]["settings"][F.SECTION_KEY] == "true"
    oof = RUN.fxk_docs(p0, {"of": "oof", "effects": ["reverb"]}, {})
    assert oof["reverb"]["settings"]["reverb/reverbMix"] == F.OOF_MORGAN["reverb"]["reverb/reverbMix"]


def _folder(tmp_path, name="f1"):
    np = pytest.importorskip("numpy")
    from learn import scratch_search as SS

    d = tmp_path / name
    d.mkdir()
    x = (np.random.default_rng(1).standard_normal(480000 + 24000) * 0.1).astype(np.float32)
    np.save(d / "carrier.npy", x)
    (d / "carrier.json").write_text(json.dumps({"carrier_sha256": SS.npy_sha(x)}))
    np.savez(d / "window.npz", stem=x, mix=x)
    (d / "preset.json").write_text(json.dumps({"amp": "ac20", "cls": "clean", "select": 1,
                                               "settings": {"amp/gain": "4", "reverb/reverbActive": "false",
                                                            F.SECTION_KEY: "true"}}))
    (d / "rebuild.json").write_text(json.dumps({"fallback": None}))
    return d


def test_fxk_renders_each_preset_through_the_carrier_with_the_preroll(tmp_path):
    np = pytest.importorskip("numpy")
    d = _folder(tmp_path)
    seen = []

    def render(make, x32, doc, pre):
        seen.append((len(x32), pre, doc["settings"].get("reverb/reverbActive")))
        return np.asarray(x32, np.float64) * (2.0 if doc["settings"].get("reverb/reverbActive") == "true" else 1.0)

    def judge_of(x32, ref, lag, half):
        assert lag == 0 and half == "A"
        return lambda y: (float(np.mean(np.abs(y))), None, "sha")

    f = {"form": "f1", "of": "wet", "effects": ["reverb"]}
    rec = RUN.fxk_form(f, d, {"reverb/reverbActive": "true", "reverb/reverbMix": "0.3"}, "MAKE", 0.0,
                       judge_of=judge_of, render=render)
    assert rec["renders"] == 4 and set(rec["j0"]) == {"base", "reverb"} and rec["preroll_s"] == 0.0
    assert seen == [(504000, 0.0, "false"), (504000, 0.0, "true")]
    assert rec["j0"]["reverb"] == pytest.approx(2 * rec["j0"]["base"])


def test_render_full_is_one_silent_prime_then_the_carrier_at_0_s_untrimmed():
    np = pytest.importorskip("numpy")
    made = []

    class R:
        def __init__(self):
            self.inputs = []
            made.append(self)

        def render(self, di, sel, ed):
            self.inputs.append((len(di), bool(np.any(di))))
            return np.stack([np.asarray(di, np.float64)] * 2, 1)

        def close(self):
            pass

    x = np.arange(1000, dtype=np.float32)
    y = RUN.render_full(R, x, B.preset_doc(0, {"a/b": "1"}))
    assert len(made) == 1 and made[0].inputs == [(1000, False), (1000, True)]   # one silent prime, the carrier's length
    assert y.ndim == 1 and len(y) == 1000 and y[0] == 0.0 and y[-1] == 999.0   # the carrier at 0 s, untrimmed
    RUN.render_full(R, x, B.preset_doc(0, {"a/b": "1"}), 0.0)
    assert len(made) == 2                                                 # a fresh process each evaluation
    with pytest.raises(ValueError, match="0 s of preroll"):
        RUN.render_full(R, x, B.preset_doc(0, {"a/b": "1"}), 6.0)


def test_drop_reasons(tmp_path):
    d = _folder(tmp_path)
    assert RUN.drop_reason(d) is None
    (d / "carrier.json").write_text(json.dumps({"fallback": "carrier"}))
    assert RUN.drop_reason(d) == "the carrier fell back"
    (d / "rebuild.json").write_text(json.dumps({"fallback": "rebuild"}))
    assert RUN.drop_reason(d) == "the rebuild fell back"
    (d / "preset.json").unlink()
    assert RUN.drop_reason(d) == "no brd-model preset"


def _rec(base, e=None, v=None):
    j = {"base": base}
    if e:
        j[e] = v
    return {"j0": j, "renders": 4}


def _feat(cep_h, late_early=0.0, mod_p=0.0):
    stem = {"cep_h": cep_h, "late_early": late_early, "mod_p": mod_p}
    return {"features": {"stem": stem, "carrier": stem, "truth": stem}}


def test_the_fxk_rows_and_cells_from_the_form_records():
    draw = {"songs": [], "oof": []}
    for i in range(4):
        s = {"tag": f"d{i:011x}", "root": "board", "cls": "clean", "kind": "delay", "effects": ["delay"],
             "level": "shipped", "file": f"f{i}", "block": {}}
        s["wet"] = F.wet_tag(s)
        draw["songs"].append(s)
    plan = {"forms": RUN.plan_forms(draw)}
    fxk, feats = {}, {}
    for s in draw["songs"]:
        fxk[s["wet"]] = _rec(1.0, "delay", 0.8)                # the judge prefers the delay where it is present
        fxk[s["tag"]] = _rec(1.0, "delay", 1.1)
        feats[s["wet"]], feats[s["tag"]] = _feat(0.5), _feat(0.1)
    songs, oof = RUN.fxk_songs(plan, fxk, feats)
    assert len(songs) == 4 and not any(s["dropped"] for s in songs) and oof == []
    out = F.fxk_outcome(songs)
    assert out["code"] == "FXK-go" and out["effects"]["delay"]["code"] == "FXK-loop" and out["modes"]["delay"] == "loop"
    assert out["effects"]["reverb"]["code"] == "FXK-thin"
    fxk[draw["songs"][0]["tag"]] = {"dropped": "the carrier fell back", "renders": 0}
    songs, _ = RUN.fxk_songs(plan, fxk, feats)
    assert songs[0]["dropped"] and songs[0]["why"] == "the carrier fell back"


def test_no_search_before_fxk_go_and_crunch_dry_forms_are_reused():
    plan = {"forms": RUN.plan_forms(_draw())}
    with pytest.raises(SystemExit, match="no product search"):
        RUN.dev_doc(plan, {"code": "FXK-none"})
    songs = [{"tag": s["tag"], "effects": s["effects"], "dropped": False} for s in _draw()["songs"]]
    out = {"code": "FXK-go", "passing": ["reverb"], "modes": {"reverb": "loop", "delay": "off", "tremolo": "off"},
           "songs": songs}
    doc = RUN.dev_doc(plan, out)
    crunch = _draw()["songs"][1]
    assert doc["songs"] == [crunch["tag"]] and doc["search"] == [crunch["wet"]] and doc["reused"] == [crunch["tag"]]


def test_the_seals_are_refused_when_absent(tmp_path):
    p = tmp_path / "dev.json"
    p.write_text("{}")
    with pytest.raises(SystemExit, match="no phase_board_fx_dev"):
        RUN.sealed(p, F.KEY_DEV, entry={})
    with pytest.raises(SystemExit, match="is not"):
        RUN.sealed(p, F.KEY_DEV, entry={F.KEY_DEV: {"sha256": "0" * 64}})
    assert RUN.sealed(p, F.KEY_DEV, entry={F.KEY_DEV: {"sha256": B.file_sha(p)}}) == {}


def test_the_search_refuses_without_the_sealed_list(tmp_path, monkeypatch):
    monkeypatch.setattr(RUN, "pinned_refusal", lambda git=None: None)
    with pytest.raises(SystemExit, match="missing"):
        RUN.do_search({"forms": []}, data=tmp_path, entry={}, stage=lambda *a, **k: pytest.fail("searched"))


def test_d1_never_writes_the_product_folders_delay_json(tmp_path):
    d = _folder(tmp_path)

    def cmd_delay(args):
        p = __import__("pathlib").Path(args.dir)
        assert (p / "window.npz").exists() and (p / "preset.json").exists()
        (p / "delay.json").write_text(json.dumps({"on": True}))

    got = RUN.d1_read(d, tmp_path / "d1" / "f1", cmd_delay)
    assert got == {"on": True} and not (d / "delay.json").exists()
    assert RUN.d1_read(d, tmp_path / "d1" / "f1", lambda a: pytest.fail("read twice")) == {"on": True}

    def bad(args):
        (d / "delay.json").write_text("{}")
        (__import__("pathlib").Path(args.dir) / "delay.json").write_text("{}")

    with pytest.raises(SystemExit, match="product folder"):
        RUN.d1_read(d, tmp_path / "d1" / "f2", bad)


def test_fxw_pairs():
    got = RUN.fxw_pairs({"a": {"wet": 0.2, "dry": 0.1}, "b": {"wet": 0.1}, "c": {"wet": float("inf"), "dry": 0.1}})
    assert [t for t, _ in got] == ["a"] and got[0][1] == pytest.approx(0.6931, abs=1e-4)


@pytest.mark.parametrize("stage", ["do_separate", "do_rebuild", "do_model", "do_carriers", "do_features", "do_fxk",
                                   "do_search", "do_fxw"])
def test_every_stage_refuses_off_the_pin(stage, monkeypatch, tmp_path):
    """The code review's non-binding 1: each stage refuses first, before any import or file, off 0.7.133's code."""
    monkeypatch.setattr(RUN, "pinned_refusal", lambda git=None: "learn/product_path.py is not 0.7.133's")
    with pytest.raises(SystemExit, match="not 0.7.133's"):
        getattr(RUN, stage)({"forms": []}, data=tmp_path)


def test_fxk_songs_drop_a_non_finite_j0_counted():
    draw = {"songs": [], "oof": []}
    for i in range(4):
        s = {"tag": f"d{i:011x}", "root": "board", "cls": "clean", "kind": "delay", "effects": ["delay"],
             "level": "shipped", "file": f"f{i}", "block": {}}
        s["wet"] = F.wet_tag(s)
        draw["songs"].append(s)
    draw["oof"] = [{"tag": draw["songs"][0]["tag"], "cls": "clean", "effect": "delay"}]
    draw["oof"][0]["oof"] = F.oof_tag(draw["oof"][0])
    plan = {"forms": RUN.plan_forms(draw)}
    fxk, feats = {}, {}
    for s in draw["songs"]:
        fxk[s["wet"]], fxk[s["tag"]] = _rec(1.0, "delay", 1.0), _rec(1.0, "delay", 1.0)
        feats[s["wet"]], feats[s["tag"]] = _feat(0.1), _feat(0.1)
    fxk[draw["songs"][0]["tag"]] = _rec(1.0, "delay", float("inf"))      # a render fault on the dry form's P0 + e
    fxk[draw["oof"][0]["oof"]] = _rec(0.0, "delay", 1.0)
    feats[draw["oof"][0]["oof"]] = _feat(0.1)
    songs, oof = RUN.fxk_songs(plan, fxk, feats)
    assert songs[0]["dropped"] and songs[0]["why"] == F.NON_FINITE and not any(s["dropped"] for s in songs[1:])
    row = F.fxk_outcome(songs)["effects"]["delay"]
    assert row["non_finite_j0"] == 1 and row["songs"] == 3 and row["code"] != "FXK-loop"
    assert oof[0]["why"] == F.NON_FINITE and "g_oof" not in oof[0]


def test_fxk_features_read_half_a_like_the_setter(tmp_path, monkeypatch):
    """The code review's non-binding 2: the stem, carrier and truth features are half A of the judge's section (the
    stem and carrier trimmed first; the stored truth is the section already); whole values beside."""
    np = pytest.importorskip("numpy")
    from learn import pretrain_set as PS

    d = _folder(tmp_path)
    full = len(np.load(d / "carrier.npy"))
    f = {"form": "w1", "tag": "t1", "of": "wet", "root": "board"}
    td = B.truth_dir("w1", F.part_root("dev", tmp_path))
    td.mkdir(parents=True)
    sec = int(PS.SEC_S * PS.SR)
    np.save(td / B.TRUTH_FILES["guitar"], np.zeros(sec, np.float32))
    got = RUN.form_features(f, d, tmp_path, feats=lambda y: {"n": len(y)})
    a = PS.half_slices()["A"]
    want = len(range(*a.indices(sec)))
    assert got["stem"] == got["carrier"] == got["truth"] == {"n": want} and got["half"] == "A"
    assert got["stem_whole"] == got["carrier_whole"] == {"n": full}
    x = np.arange(full, dtype=np.float64)
    assert np.array_equal(RUN.half_a(x), x[int(PS.TRIM_S * PS.SR):int((PS.TRIM_S + PS.SEC_S) * PS.SR)][a])
    from learn import board_fx_set as FS
    assert np.array_equal(FS.half_a(x), RUN.half_a(x))


def test_the_fx_modules_import_without_numpy():
    code = ("import sys; import learn.board_fx, learn.board_fx_build, learn.board_fx_run, learn.board_fx_set; "
            "assert 'numpy' not in sys.modules, 'numpy imported'")
    r = subprocess.run([sys.executable, "-c", code], cwd=str(B.REPO), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
