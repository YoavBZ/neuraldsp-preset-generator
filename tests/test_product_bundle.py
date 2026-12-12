"""The any-Mac plan's U2 (`learn/product_bundle.py`): the declared change to the input level, where each traced read
comes from on another Mac (a read classed unclassed, plugin_untracked or not_portable stops), the scan (B5) catches what
it must and whitelists factory names for the band check only, the tar is deterministic with clean headers, the stock
slot refuses until the stock swap's adoption, nothing publishes, and the ledger row is the code's. Standard library
only, apart from the real-data tests (skipped where the data is absent: CI)."""

import ast
import gzip
import hashlib
import io
import json
import pathlib
import tarfile
import zipfile

import pytest

from learn import product_bundle as PB
from learn import product_records as PRC

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path("~/ndsp-presets").expanduser()
real = pytest.mark.skipif(not (DATA / PB.INPUT_LUFS).exists() or not (DATA / PB.CPRIME).exists(),
                          reason="this Mac's data root is absent")


def sha(b):
    return hashlib.sha256(b).hexdigest()


SW = PB.ScanWords(home="/Users/someone", account="someone", words=("Secret Song", "Hidden Artist"),
                  bands_known=("Ghost Band", "Open Band", "Ab"), bands_ok=("Open Band",),
                  whitelist=("Ghost Band Clean",))


# --- the declared change --------------------------------------------------------------------------------------------------

def test_the_input_level_drops_only_the_stored_paths():
    doc = {"schema": "s", "lufs": -13.7, "sources": [{"answers": "/Users/x/a/answers.json", "sha256": "h1",
                                                     "model_lufs": -13.7},
                                                    {"answers": "/Users/x/b/answers.json", "sha256": "h2",
                                                     "model_lufs": -13.7}], "note": "n"}
    raw = json.dumps(doc, indent=1).encode()
    out = PB.strip_input_lufs(raw)
    got = json.loads(out)
    assert b"/Users/" not in out and list(got) == list(doc)
    assert got["sources"] == [{"sha256": "h1", "model_lufs": -13.7}, {"sha256": "h2", "model_lufs": -13.7}]
    assert {k: v for k, v in got.items() if k != "sources"} == {k: v for k, v in doc.items() if k != "sources"}
    assert PB.strip_input_lufs(out) == out and not out.endswith(b"\n")


def test_the_product_path_reads_no_stripped_field():
    src = (REPO / "learn" / "product_path.py").read_text()
    body = src.split("def input_lufs_refusal", 1)[1].split("\ndef ", 1)[0]
    assert '"sources"' not in body and "answers\"]" not in body


# --- the members and their dispositions -------------------------------------------------------------------------------------

def test_the_members_hold_no_stock_audio_and_nothing_publishes():
    for path, _, kind, lic, _ in PB.MEMBERS:
        assert not path.lower().endswith(PB.AUDIO_EXT), path
        assert PB.disposition(path)[0] == "member"
        assert not any(path.startswith(p) or path == p for p in PB.STOCK_SLOT["rows"]), path
        assert lic in PB.LICENCES and kind in ("byte_equal", "changed", "record")
    assert len(set(PB.MEMBER_PATHS)) == len(PB.MEMBERS)
    assert PB.PUBLISH is False and PB.GTR_MSS["path"] not in PB.MEMBER_PATHS
    src = (REPO / "learn" / "product_bundle.py").read_text()
    assert "subprocess" not in src and "\"gh\"" not in src and "\"git\"" not in src


def test_dispositions():
    D = PB.disposition
    assert D(PB.GTR_MSS["path"])[0] == "fetched"
    assert D(PRC.MENU_S)[0] == "setup" and D(f"{PB.PF}/a1/plan.json")[0] == "setup"
    assert D(f"{PB.PF}/captures2/sections/x/y.json")[0] == "stock_slot"
    assert D(f"{PB.PF}/ls/s-table.json")[0] == "stock_slot"
    assert D(f"{PB.PF}/c2/records.json")[0] == "replaced"
    assert D(f"{PB.PF}/goat/search-c2/u/settings.json")[0] == "replaced"
    assert D("references/datasets-set3/_tools/classify.py")[0] == "replaced"
    assert D("learn/render-slots/0.lock")[0] == "run_time"
    assert D(f"{PB.XL}/code/models")[0] == "member_dir"
    assert D(f"{PB.XL}/code/models/nothing.py", exists=False)[0] == "absent_probe"
    assert D(f"{PB.XL}/code/models/nothing.py", exists=True) is None
    assert D("learn/somewhere/else.json") is None


def _row(cls, rel=None, modes="r", exists=True):
    return {"class": cls, "rel": rel, "modes": modes, "exists": exists, "path": "/p"}


@pytest.mark.parametrize("cls", PB.STOP_CLASSES)
def test_coverage_stops_on_the_stop_classes(cls):
    rep = {"paths": [_row("data_root", PB.CPRIME), _row(cls)]}
    out = PB.coverage(rep)
    assert len(out["stops"]) == 1 and out["by_class"][cls] == 1 and out["data_root"] == {"member": 1}


def test_coverage_stops_on_an_unplaced_data_root_read_and_ignores_writes():
    rep = {"paths": [_row("data_root", "learn/elsewhere.json"), _row("data_root", "learn/w.json", modes="w"),
                     _row("system"), _row("environment"), _row("plugin_tracked")]}
    out = PB.coverage(rep)
    assert [s["why"] for s in out["stops"]] == ["a data-root read with no bundle disposition"]
    assert out["by_class"] == {"data_root": 1, "environment": 1, "plugin_tracked": 1, "system": 1}
    assert PB.coverage({"paths": [_row("a_new_class")]})["stops"]


# --- the scan (B5) --------------------------------------------------------------------------------------------------------

def test_text_hits():
    assert PB.text_hits("nothing here", SW) == []
    assert "home path (/Users/)" in PB.text_hits("at /Users/other/x", SW)
    assert "the account name" in PB.text_hits("by SOMEONE", SW)
    assert "a Downloads path" in PB.text_hits("x/Downloads/y", SW)
    assert PB.text_hits("the secret song", SW) == ["private word: Secret Song"]
    assert PB.text_hits("ghost band live", SW) == ["band outside the attribution list: Ghost Band"]
    assert PB.text_hits("open band live", SW) == []                       # in the attribution list
    assert PB.text_hits("ghostbandit", SW) == []                          # a word boundary
    assert PB.text_hits("preset Ghost Band Clean", SW) == []              # whitelisted for the band check
    assert PB.text_hits("Ghost Band Clean, Secret Song", SW) == ["private word: Secret Song"]
    assert "Ab" not in " ".join(SW.bands)                                 # names under three letters are not read


def test_the_whitelist_never_hides_a_home_path_or_a_private_word():
    sw = PB.ScanWords(home="/Users/someone", account="someone", words=("Secret Song",), whitelist=("/Users/",
                                                                                                    "Secret Song"))
    hits = PB.text_hits("/Users/someone Secret Song", sw)
    assert "home path (/Users/)" in hits and "private word: Secret Song" in hits


def test_the_whitelist_applies_to_the_menu_table_only():
    """The PR #699 review's item 4."""
    assert PB.scan_member(PRC.MENU_TABLE, b'{"p": "Ghost Band Clean"}', SW.for_member(PRC.MENU_TABLE))["hits"] == []
    other = PB.scan_member(PB.ADOPTED, b'{"p": "Ghost Band Clean"}', SW.for_member(PB.ADOPTED))["hits"]
    assert other == ["band outside the attribution list: Ghost Band"]
    assert SW.whitelist and SW.for_member(PB.ADOPTED).whitelist == () and SW.for_member(PB.ADOPTED).bands == SW.bands


def _pt(parts):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, v in parts.items():
            z.writestr(n, v)
    return b.getvalue()


def test_scan_reads_the_zip_internals():
    clean = _pt({"archive/data.pkl": b"weights", "archive/data/0": b"\0" * 5000, "archive/version": b"3"})
    assert PB.scan_member("m.pt", clean, SW) == {"kind": "zip", "hits": [], "audio": False}
    pk = _pt({"archive/data.pkl": b"cfg /Users/someone/cache", "archive/data/0": b"\0" * 5000})
    assert "home path (/Users/)" in PB.scan_member("m.pt", pk, SW)["hits"]
    big = _pt({"archive/data.pkl": b"ok", "archive/data/0": b"\0" * 5000 + b"/Users/someone" + b"\0" * 10})
    assert "home path (/Users/)" in PB.scan_member("m.pt", big, SW)["hits"]
    name = _pt({"archive/Secret Song.pkl": b"ok"})
    assert "private word: Secret Song" in PB.scan_member("m.pt", name, SW)["hits"]
    aud = _pt({"archive/clip.wav": b"RIFF....WAVE"})
    assert "audio inside the zip" in PB.scan_member("m.pt", aud, SW)["hits"]


def test_scan_reads_npy_headers_text_and_audio():
    head = b"{'descr': '<f4', 'fortran_order': False, 'shape': (4,), 'note': 'ghost band'}"
    npy = b"\x93NUMPY\x01\x00" + len(head).to_bytes(2, "little") + head + b"\0" * 16
    assert PB.scan_member("a.npy", npy, SW)["hits"] == ["band outside the attribution list: Ghost Band"]
    assert PB.scan_member("r.json", b'{"a": "/Users/x"}', SW)["hits"] == ["home path (/Users/)"]
    assert PB.scan_member("x.bin", b"RIFF\0\0\0\0WAVE", SW)["audio"] is True
    assert PB.scan_member("x.flac", b"\0", SW)["audio"] is True
    assert PB.scan_member("LICENSE", b"MIT", SW) == {"kind": "text", "hits": [], "audio": False}


def test_the_tar_is_deterministic_with_clean_headers():
    files = {"b/two.json": b"2", "a/one.json": b"1"}
    t1, t2 = PB.write_tar(files), PB.write_tar(dict(reversed(list(files.items()))))
    assert t1 == t2 and PB.tar_problems(t1, SW) == []
    with tarfile.open(fileobj=io.BytesIO(t1), mode="r:gz") as tf:
        assert tf.getnames() == ["a/one.json", "b/two.json"]
        assert tf.extractfile("b/two.json").read() == b"2"


def test_tar_problems_catch_a_dirty_tar():
    raw = io.BytesIO()
    with gzip.GzipFile(filename="someone.tar", mode="wb", fileobj=raw, mtime=12345) as gz:
        with tarfile.open(fileobj=gz, mode="w") as tf:
            ti = tarfile.TarInfo("x/Secret Song.json")
            ti.size, ti.uid, ti.uname, ti.mtime = 1, 501, "someone", 99
            tf.addfile(ti, io.BytesIO(b"1"))
    out = PB.tar_problems(raw.getvalue(), SW)
    assert "gzip header holds a file name" in out and "gzip header holds a time" in out
    row = next(x for x in out if x.startswith("x/Secret Song.json"))
    assert all(k in row for k in ("uid", "mtime", "uname", "private word"))
    assert PB.tar_problems(b"plain", SW) == ["not a gzip file"]


def test_the_manifest_has_no_time_and_is_canonical():
    staged = {m[0]: b"x" for m in PB.MEMBERS}
    tb = PB.write_tar(staged)
    m1 = PB.manifest(staged, tb, {})
    assert "time" not in m1 and all("time" not in r for r in m1["members"])
    assert PB.canon(m1) == PB.canon(json.loads(PB.canon(m1))) and PB.canon(m1).endswith(b"\n")
    assert m1["stock_slot"]["state"].startswith("the stock DIs are not adopted")
    assert m1["publish"] is False and [f["path"] for f in m1["fetched"]] == [PB.GTR_MSS["path"]]


# --- the stock slot ---------------------------------------------------------------------------------------------------------

def test_the_stock_slot_refuses_until_adoption(tmp_path):
    from learn import product_stock as PS

    assert PB.STOCK_ADOPTED_KEY == PS.KEY_ADOPTED
    assert PB.stock_slot_refusal({}) and PB.stock_slot_refusal(None)
    assert PB.stock_slot_refusal({PS.KEY_ADOPTED: {"sha256": "x"}}) is None
    with pytest.raises(SystemExit, match="not adopted"):
        PB.stock_members({})
    with pytest.raises(SystemExit, match="not on this Mac"):          # adopted, but S5's files are not there
        PB.stock_members({PS.KEY_ADOPTED: {"sha256": "x"}}, tmp_path)


def test_the_stock_members_are_read_at_their_paths_and_checked_against_the_pins(tmp_path, monkeypatch):
    from learn import product_stock as PS

    body = {m[0]: m[0].encode() for m in PB.STOCK_MEMBERS}
    for p, b in body.items():
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / p).write_bytes(b)
    with pytest.raises(SystemExit, match="stock pins"):
        PB.stock_members({PS.KEY_ADOPTED: {"sha256": "x"}}, tmp_path)
    monkeypatch.setattr(PB, "STOCK_PINS", {p: PB.sha(b) for p, b in body.items()})
    assert PB.stock_members({PS.KEY_ADOPTED: {"sha256": "x"}}, tmp_path) == body
    assert PB.stock_pin_problems({**body, "x": b""}) == ["x: not a stock member"]


def test_the_stock_asset_is_open_rs_riffs_and_table_with_their_licences():
    """open-r, the set the audited outcome adopts: the plugin's own samples/riffs/ files at their riffs.json hashes
    (already public), each with its CC BY 4.0 source's line, and the set's s-table as our record."""
    from learn import product_stock as PS

    riffs = json.loads((REPO / "samples" / "riffs" / "riffs.json").read_text())["riffs"]
    assert PB.STOCK_SET == "open-r" and set(PB.STOCK_PINS) == {m[0] for m in PB.STOCK_MEMBERS}
    for path, _, kind, lic in PB.STOCK_MEMBERS:
        if path.endswith(".flac"):
            name = pathlib.PurePosixPath(path).stem
            assert path.startswith(f"{PB.PF}/{PS.STOCK_DIR}/") and kind == "byte_equal"
            assert PB.STOCK_PINS[path] == riffs[name]["sha256"]
            assert PB.sha((REPO / "samples" / "riffs" / f"{name}.flac").read_bytes()) == PB.STOCK_PINS[path]
            assert lic == {"egfxset": "cc-by-egfxset", "guitar-techs": "cc-by-guitar-techs"}[riffs[name]["source"]]
            assert PB.LICENCES[lic].startswith("CC BY 4.0")
        else:
            assert path == f"{PB.PF}/ls/s-table.json" and kind == "record" and lic == "ours-record"
    assert {f"{PB.PF}/{PS.STOCK_DIR}/{r}.flac" for rs in PS.OPEN_R.values() for r in rs} == {
        m[0] for m in PB.STOCK_MEMBERS if m[0].endswith(".flac")}


def test_the_stock_scan_lets_only_pinned_riffs_through():
    sw = PB.ScanWords()
    riff = (REPO / "samples" / "riffs" / "line.flac").read_bytes()
    path = f"{PB.PF}/stock-open/line.flac"
    assert PB.stock_scan_problems({path: riff}, sw) == []
    assert PB.stock_scan_problems({path: riff[:-1]}, sw) == [f"{path}: audio not pinned"]


def test_the_manifest_carries_the_stock_asset_once_adopted():
    from learn import product_stock as PS

    staged = {m[0]: b"x" for m in PB.MEMBERS}
    stock = {m[0]: b"y" for m in PB.STOCK_MEMBERS}
    tb, sb = PB.write_tar(staged), PB.write_tar(stock)
    before = PB.manifest(staged, tb, {}, stock, sb)["stock_slot"]
    assert before["state"].startswith("the stock DIs are not adopted") and "sha256" not in before
    after = PB.manifest(staged, tb, {PS.KEY_ADOPTED: {"sha256": "x"}}, stock, sb)["stock_slot"]
    assert after["state"] == "adopted" and after["file"] == PB.STOCK_ASSET + ".tar.gz"
    assert after["sha256"] == PB.sha(sb) and sorted(r["path"] for r in after["members"]) == sorted(stock)


# --- the training sources -------------------------------------------------------------------------------------------------

def test_session_and_unit_sources():
    S = PB.session_source
    assert S("datasets/cambridge") == "cambridge-mt" and S("datasets/telefunken") == "telefunken-lftl"
    assert S("datasets-set3/tonetwist") == "tonetwist" and S("datasets-set4/x") == "cambridge-mt"
    assert S("datasets-goat") == "goat" and S("somewhere/else") is None
    inv = {"sessions": [{"folder": "A", "url": "https://mtkdata.cambridgemusictechnology.co.uk/x.zip"},
                        {"folder": "B", "url": ""}]}
    assert S("datasets-set5/A", inv) == "cambridge-mt" and S("datasets-set5/B", inv) is None
    U = PB.unit_source
    assert U({"unit": "goat/1"}) == {"di": "goat", "amp": "goat"}
    assert U({"unit": "panel/1", "source": "MedleyDB (set 6)"}) == {"di": "medleydb", "amp": "medleydb"}
    assert U({"unit": "cap/1", "di": "cambridge/x"}) == {"di": "cambridge-mt", "amp": "tone3000"}
    assert U({"unit": "set5/1", "sd": "/r/references/datasets-set5/A/x"}, inv) == {"di": "cambridge-mt",
                                                                                     "amp": "cambridge-mt"}
    assert U({"unit": "other/1"}) == {"di": None, "amp": None}


def test_a_url_source_is_read_by_its_parsed_host():
    """CodeQL py/incomplete-url-substring-sanitization: hosts compared exactly, https only, never by substring."""
    U = PB.url_source
    assert U("https://mtkdata.cambridgemusictechnology.co.uk/a/b.zip") == "cambridge-mt"
    assert U("https://web.archive.org/web/20241217203914id_/https://multitracks.cambridge-mt.com/b.zip") == \
        "cambridge-mt"
    assert U("https://web.archive.org.evil.com/web/1/https://multitracks.cambridge-mt.com/b.zip") is None
    assert U("https://evil.com/web/1/https://web.archive.org/web/1/https://multitracks.cambridge-mt.com/x") is None
    assert U("https://evil.com/mtkdata.cambridgemusictechnology.co.uk/x.zip") is None
    assert U("https://evil.com/?u=https://multitracks.cambridge-mt.com/x") is None
    assert U("http://mtkdata.cambridgemusictechnology.co.uk/x.zip") is None
    assert U("http://web.archive.org/web/1/https://multitracks.cambridge-mt.com/x") is None
    assert U("https://mtkdata.cambridgemusictechnology.co.uk.evil.com/x.zip") is None
    assert U("https://web.archive.org/web/1/https://cambridge-mt.com.evil.com/x") is None
    assert U("https://web.archive.org/other/1/https://multitracks.cambridge-mt.com/x") is None
    assert U("") is None and U("not a url") is None and U("https://[::1/x") is None


def test_the_public_summary_names_no_band():
    doc = {"models": {"m": {"sources": {"cambridge-mt": {"bands": ["Ghost Band"], "counts": {"rows": 3}}}}},
           "unresolved": []}
    out = PB.sources_summary(doc)
    assert out == {"models": {"m": {"cambridge-mt": {"bands": 1, "rows": 3}}}, "unresolved": 0, "complete": True}
    assert "Ghost" not in json.dumps(out)
    assert PB.sources_summary({**doc, "unresolved": ["x"]})["complete"] is False
    assert set(PB.SOURCES) >= {"cambridge-mt", "telefunken-lftl", "goat", "tone3000", "medleydb", "guitar-techs"}


# --- this Mac (zero renders) ------------------------------------------------------------------------------------------------

@real
def test_on_this_mac_the_build_holds_every_pin_and_scans_clean(tmp_path):
    """The adopted form, its stock from the set's sealed files (the bytes S5 writes): every pin holds. With the
    tracked ledger as it stands, songfile-data-1 alone at its unchanged pin, and the manifest pinned only once the
    adoption is sealed."""
    from learn import product_stock as PS

    out = PB.build(out=tmp_path / "b", entry={PS.KEY_ADOPTED: {"sha256": "x"}}, stock=PB.stock_from_set())
    assert out["pinned"] == {"manifest": True, "asset": True, "stock_asset": True}
    assert out["scan"]["flagged"] == 0 and out["scan"]["tar"] == 0 and out["members"] == len(PB.MEMBERS)
    tb = (tmp_path / "b" / (PB.ASSET + ".tar.gz")).read_bytes()
    with tarfile.open(fileobj=io.BytesIO(tb), mode="r:gz") as tf:
        assert sorted(tf.getnames()) == sorted(PB.MEMBER_PATHS)
    sb = (tmp_path / "b" / (PB.STOCK_ASSET + ".tar.gz")).read_bytes()
    with tarfile.open(fileobj=io.BytesIO(sb), mode="r:gz") as tf:
        assert sorted(tf.getnames()) == sorted(PB.STOCK_PINS)
    assert b"/Users/" not in (tmp_path / "b" / "manifest.json").read_bytes()
    now = PB.build(out=tmp_path / "c")
    adopted = PB.stock_slot_refusal(PB.local_entry()) is None
    assert now["pinned"]["asset"] and now["pinned"]["manifest"] == adopted
    assert (now["stock_asset_sha256"] is None) == (not adopted)


@real
def test_on_this_mac_the_live_input_level_is_unchanged_and_the_copy_is_pinned():
    from learn import board as B

    raw = (DATA / PB.INPUT_LUFS).read_bytes()
    assert sha(raw) == B.MODEL_INPUT_LUFS["sha256"]
    assert sha(PB.strip_input_lufs(raw)) == PB.INPUT_LUFS_PORTABLE


@real
def test_on_this_mac_u0s_reads_are_all_placed():
    d = DATA / "product-parity-anymac" / "u0"
    if not (d / "report-clean.json").exists():
        pytest.skip("U0's reports are absent")
    for tag, c in PB.u0_coverage().items():
        assert c["stops"] == [], tag
        assert set(c["data_root"]) <= {"member", "fetched", "setup", "stock_slot", "replaced", "run_time",
                                       "member_dir", "absent_probe"}


# --- the ledger, the module -------------------------------------------------------------------------------------------------

def test_the_ledger_row_is_the_declaration():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    e = next(t for t in led["tests"] if t["test_id"] == "board")
    assert json.loads(json.dumps(e[PB.KEY])) == json.loads(json.dumps(PB.declaration()))
    assert set(e[PB.KEY]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(PB.KEY) > ks.index(PRC.KEY) > ks.index("phase_product_anymac")
    assert e[PB.KEY]["renders"] == 0
    for k in ("phase_product_anymac_plan", "phase_product_anymac_outcome"):
        assert k in e[PB.KEY]["u3"]["seals_named"]


def test_the_declaration_is_public_safe():
    text = json.dumps(PB.declaration(), ensure_ascii=False)
    assert not any(p in text for p in ("/Users/", "~/", "ndsp-presets", ".wav", "/Downloads/"))
    home = pathlib.Path.home()
    assert str(home) not in text
    if home.parent == pathlib.Path("/Users"):          # a Mac account's name is private; CI's ("runner") is a word
        assert home.name not in text
    assert len(PB.INPUT_LUFS_PORTABLE) == len(PB.MANIFEST_PIN) == len(PB.ASSET_PIN) == 64


def test_standard_library_at_import():
    tree = ast.parse((REPO / "learn" / "product_bundle.py").read_text())
    top = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    top |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    assert top <= {"__future__", "argparse", "gzip", "hashlib", "io", "json", "os", "pathlib", "re", "sys", "tarfile",
                   "learn"}
