"""`scripts/songfile_setup.py` (any-Mac plan U4, 2026-12-09): the tracked manifest and lock, the plan and its hash,
sha256-checked resumable downloads, the unpack side of review B5, nothing placed on a wrong hash (moved aside, never
deleted), `status`'s reasons and `verify`'s canary reading. Standard library only: no network, no numpy, no plugin,
no renders (every download is a local file or a stubbed opener; the environment and the menu are stubbed)."""

from __future__ import annotations

import ast
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys
import tarfile

import pytest

REPO_ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT))

import songfile_setup as S  # noqa: E402

TRACKED = S.load_manifest()
HAS_SWIFTC = S.has_swiftc          # the real probe (the `mac` fixture stubs it)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --- the tracked manifest and lock ------------------------------------------------------------------------------------

def test_the_tracked_manifest_is_well_formed_and_has_no_slot_left():
    """U2's slots filled from #699, D6's from its licence lines (revised D6), the stock swap's from its adopted set
    (open-r, the S5 PR): nothing left, so `plan` gives a hash to accept."""
    assert S.problems(TRACKED) == []
    assert S.slots(TRACKED) == [] and S.refusal(TRACKED) is None
    assert "SLOT:" not in json.dumps({k: v for k, v in TRACKED.items() if k != "slot_rule"})


def test_the_tracked_manifest_covers_u0s_class_table():
    from learn import product_trace as T

    paths = [f["path"] for f in TRACKED["files"]]
    gone = [n["prefix"] for n in TRACKED["not_needed"]]
    for prefix, row in T.DATA_ROWS:
        if prefix.endswith("captures2/sections/"):     # the Cambridge sections U0 traced: the swap's riffs instead
            assert all(s["path"].startswith(prefix.replace("captures2/sections/", "stock-open/"))
                       for c in ("clean", "crunch") for s in TRACKED["stock"][c])
            continue
        hit = [p for p in paths if p == prefix.rstrip("/") or p.startswith(prefix)] + [g for g in gone if g == prefix]
        assert hit, f"U0's row {prefix!r} ({row}) has no manifest row"
    rows = {r for _, r in T.DATA_ROWS}
    assert {f["row"] for f in TRACKED["files"]} <= rows
    assert {n["why"] for n in TRACKED["not_needed"]} <= rows
    assert set(TRACKED["classes"]) == set(S.CLASSES)


def test_the_tracked_records_are_u1s_pins():
    from learn import product_records as R

    by = {f["path"]: f for f in TRACKED["files"]}
    assert by[R.TRAINED_UNION]["sha256"] == R.PINS["trained_union"]
    assert by[R.MIC_LISTS]["sha256"] == R.PINS["mic_lists"]
    assert by[R.MENU_TABLE]["sha256"] == R.PINS["menu_table"]
    assert by[R.MENU_S]["sha256"] == R.PINS["menu_s"] and by[R.MENU_S]["how"] == "menu-s"
    recipe = by[R.RECIPE_X]                     # U2 ships the portable seal as recipe-x.json; this Mac's is accepted
    assert recipe["class"] == "record" and recipe["sha256"] == R.PINS["recipe_portable"]
    assert recipe["also_accepted"] == ["2cdb778139ccaa29d506528e0458d49504f043f0e7f5387498666a1414596894"]
    assert R.RECIPE_PORTABLE not in by
    assert TRACKED["plugin"]["factory"] == R.FACTORY


def test_the_tracked_manifest_holds_no_home_path_or_audio():
    """No audio but the stock asset's four riffs: the plugin's own samples/riffs/ files, byte-equal (CC BY 4.0)."""
    from learn import product_bundle as PB

    text = S.MANIFEST.read_text()
    assert "/Users/" not in text and "/home/" not in text and "Downloads" not in text     # "~/" only, generic
    audio = {f["path"]: f["sha256"] for f in TRACKED["files"] if f["path"].endswith((".wav", ".flac", ".mp3"))}
    riffs = json.loads((REPO_ROOT / "samples" / "riffs" / "riffs.json").read_text())["riffs"]
    assert audio and all(f["asset"] == PB.STOCK_ASSET + ".tar.gz" for f in TRACKED["files"] if f["path"] in audio)
    assert {p: riffs[pathlib.PurePosixPath(p).stem]["sha256"] for p in audio} == audio


def test_the_data_assets_members_are_u2s_bundle():
    """Review fix 2: the manifest's songfile-data-1 rows are learn/product_bundle's members, at its pins."""
    from learn import product_bundle as PB

    asset = TRACKED["assets"][0]
    assert asset["name"] == PB.ASSET + ".tar.gz" and asset["sha256"] == PB.ASSET_PIN
    rows = S.asset_members(TRACKED, asset["name"])
    assert sorted(rows) == sorted(PB.MEMBER_PATHS)
    assert rows[PB.INPUT_LUFS]["sha256"] == PB.INPUT_LUFS_PORTABLE
    by = {f["path"]: f for f in TRACKED["files"]}
    assert by[PB.GTR_MSS["path"]]["sha256"] == PB.GTR_MSS["sha256"] and by[PB.GTR_MSS["path"]]["url"] == PB.GTR_MSS["url"]


def test_the_stock_asset_is_u2s_stock_members_at_their_pins():
    """The stock swap's slots, filled from learn/product_bundle's stock asset (open-r): the asset at STOCK_ASSET_PIN,
    its rows the stock members at STOCK_PINS with their licence lines, and the stock list on those rows in
    open-r's order (the set's units, di names and starts)."""
    from learn import product_bundle as PB
    from learn import product_stock as PS

    asset = TRACKED["assets"][1]
    assert asset["name"] == PB.STOCK_ASSET + ".tar.gz" and asset["sha256"] == PB.STOCK_ASSET_PIN
    assert asset["url"].endswith(f"/releases/download/{PB.STOCK_ASSET}/{asset['name']}")
    assert asset["bytes"] == PB.RESULTS["stock_asset"]["bytes"]
    rows = S.asset_members(TRACKED, asset["name"])
    assert {p: f["sha256"] for p, f in rows.items()} == PB.STOCK_PINS
    lic = {m[0]: m[3] for m in PB.STOCK_MEMBERS}
    for p, f in rows.items():
        if p.endswith(".flac"):
            assert f["class"] == "copy" and f["licence"] == PB.LICENCES[lic[p]]
    names = {c: [pathlib.PurePosixPath(s["path"]).name for s in TRACKED["stock"][c]] for c in ("clean", "crunch")}
    assert names == {c: [f"{r}.flac" for r in rs] for c, rs in PS.OPEN_R.items()}
    for c in ("clean", "crunch"):
        assert [s["unit"] for s in TRACKED["stock"][c]] == [f"open-r/{c}/{i}" for i in range(2)]
        assert all(s["start_s"] == 0.0 and s["di"] == "riffs/" + pathlib.PurePosixPath(s["path"]).name
                   for s in TRACKED["stock"][c])


def test_our_nets_and_their_run_records_carry_the_bundles_licence_lines():
    """D6, CC BY-NC 4.0 since the user's 2026-12-12 call: each net and run record's line is learn/product_bundle's
    text for its member's tag (the .pt files ours-net, the run .json files ours-record), never a slot and never
    reworded here."""
    from learn import product_bundle as PB

    by = {f["path"]: f for f in TRACKED["files"]}
    tag = {m[0]: m[3] for m in PB.MEMBERS}
    ours = (*PB.RUN_FILES, PB.CPRIME)
    assert sorted(tag[p] for p in ours) == ["ours-net"] * 3 + ["ours-record"] * 2
    for p in ours:
        assert by[p]["licence"] == PB.LICENCES[tag[p]], p
    assert PB.LICENCES["ours-net"] == ("CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/), "
                                       "neuraldsp-preset-generator; trained for educational, non-commercial use on "
                                       "non-commercial sources; takedown on request")       # the user, 2026-12-12


def test_the_data_asset_matches_the_staged_bundle_where_it_is_on_disk():
    staged = S.DATA / "product-bundle" / "manifest.json"
    if not staged.exists():
        pytest.skip("U2's staged bundle is on its own Mac only")
    u = json.loads(staged.read_text())
    assert (u["asset"]["bytes"], u["asset"]["sha256"]) == (TRACKED["assets"][0]["bytes"],
                                                           TRACKED["assets"][0]["sha256"])
    rows = S.asset_members(TRACKED, TRACKED["assets"][0]["name"])
    assert {r["path"]: (r["sha256"], r["bytes"]) for r in u["members"]} == {
        p: (f["sha256"], f["bytes"]) for p, f in rows.items()}


def test_the_upstream_weights_are_x_lances_pinned_revision():
    up = [f for f in TRACKED["files"] if f["class"] == "upstream"]
    assert [f["path"] for f in up] == ["tools/xlance/weights/gtr_mss.pth"]
    assert up[0]["revision"] in up[0]["url"] and up[0]["bytes"] == 204409973
    assert up[0]["sha256"].startswith("813a92bd")


def lock_lines():
    text = (REPO_ROOT / TRACKED["environment"]["requirements"]).read_text()
    return text, [ln for ln in text.splitlines() if ln and not ln.startswith("#")]


def test_the_lock_is_hashed_and_built_on_the_main_venvs_numpy_and_scipy():
    text, lines = lock_lines()
    assert "PyPI's JSON API" in text and "How it was built" in text
    reqs, hashes, cur = {}, {}, None
    for ln in lines:
        m = re.match(r"^([a-z0-9][a-z0-9.\-]*)==(\S+) \\$", ln)
        if m:
            cur = m.group(1)
            reqs[cur] = m.group(2)
            hashes[cur] = []
            continue
        h = re.match(r"^ {4}--hash=sha256:([0-9a-f]{64})( \\)?$", ln)
        assert h and cur, f"not a pinned requirement or its hash: {ln!r}"
        hashes[cur].append(h.group(1))
    assert len(reqs) == TRACKED["environment"]["packages"] == len(S.lock_rows(TRACKED))
    assert all(hashes[n] for n in reqs), "every package needs a hash (pip --require-hashes)"
    assert reqs["numpy"] == "2.5.1" and reqs["scipy"] == "1.18.0" and reqs["torch"] == "2.14.0"     # review B6
    names = {"yaml": "pyyaml", "rotary_embedding_torch": "rotary-embedding-torch"}
    assert {names.get(i, i) for i in S.IMPORTS} <= set(reqs)


def test_the_lock_keeps_the_parity_versions_and_dependabot_leaves_it_alone():
    """Review B6: the lock is the sealed records' numpy, scipy and torch; a bot's bump would break parity with them
    (#707-#709 bumped this file), so the pip entry excludes it."""
    text, _ = lock_lines()
    for name, ver in (("numpy", "2.5.1"), ("scipy", "1.18.0"), ("torch", "2.14.0")):
        assert re.findall(rf"^{name}==(\S+) \\$", text, re.M) == [ver], name
    bot = (REPO_ROOT / ".github" / "dependabot.yml").read_text()
    pip = bot.split('package-ecosystem: "pip"', 1)[1].split("package-ecosystem:", 1)[0]
    assert re.search(r"^ {4}exclude-paths:\n(?: {6}- .*\n)*? {6}- \"scripts/songfile-requirements\.txt\"$", pip, re.M)
    assert TRACKED["environment"]["requirements"] == "scripts/songfile-requirements.txt"


def test_setup_is_standard_library_only():
    tree = ast.parse((REPO_ROOT / "scripts" / "songfile_setup.py").read_text())
    std = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}
    lazy = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [(node.module or "").split(".")[0]]
        else:
            continue
        for mod in mods:
            if mod not in std:
                lazy.add(mod)
    assert lazy <= {"learn"}, lazy            # learn.product_records, itself standard library (review N4)
    if std:
        top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        assert all((n.names[0].name if isinstance(n, ast.Import) else n.module).split(".")[0] in std for n in top)


def test_setup_runs_with_no_third_party_packages():
    from tests.test_no_dependencies import run_without_analysis

    done = run_without_analysis("""
        import runpy, sys
        sys.argv = ["songfile_setup.py", "plan"]
        try:
            runpy.run_path("scripts/songfile_setup.py", run_name="__main__")
        except SystemExit as e:
            assert e.code == 0, e.code          # no slot left: a hash to accept
    """, blocked=("numpy", "scipy", "soundfile", "pyloudnorm", "pedalboard", "torch"))
    assert done.returncode == 0, done.stderr


# --- a small bundle to install from -----------------------------------------------------------------------------------

def tar_bytes(members, gz=True) -> bytes:
    """members: [(name, bytes)] or TarInfo-making callables."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz" if gz else "w") as tf:
        for m in members:
            if callable(m):
                m(tf)
                continue
            name, body = m
            ti = tarfile.TarInfo(name)
            ti.size = len(body)
            tf.addfile(ti, io.BytesIO(body))
    return buf.getvalue()


RECIPE = b'{"recipe": 1}'
TABLE = b'{"table": 1}'
MENU = b'{"menu": "built"}'
MODEL = b"adopted model"
NET = b"\x00net" * 100
DI_A, DI_B = b"di-a" * 50, b"di-b" * 50
WEIGHTS = b"weights" * 300
LOCK = "pkg==1.0 \\\n    --hash=sha256:" + "a" * 64 + "\n"


class Bundle:
    """A filled manifest, its assets in `src/`, the upstream file in `up/`, the data root `data/`."""

    def __init__(self, root: pathlib.Path, data_members=None, data_tar=None, asset_sha=None):
        self.root, self.src, self.up, self.data = root, root / "src", root / "up", root / "data"
        for d in (self.src, self.up, self.data):
            d.mkdir(parents=True, exist_ok=True)
        self.members = data_members or [("learn/model.json", MODEL), ("learn/net.pt", NET),
                                        ("learn/recipe.json", RECIPE), ("learn/menu-table.json", TABLE)]
        tar = data_tar if data_tar is not None else tar_bytes(self.members)
        (self.src / "data-1.tar.gz").write_bytes(tar)
        stock = tar_bytes([("stock/a.di.wav", DI_A), ("stock/b.di.wav", DI_B)], gz=False)
        (self.src / "stock-1.tar").write_bytes(stock)
        (self.up / "w.pth").write_bytes(WEIGHTS)
        (root / "lock.txt").write_text(LOCK)
        rows = {"learn/model.json": MODEL, "learn/net.pt": NET, "learn/recipe.json": RECIPE,
                "learn/menu-table.json": TABLE}

        def copy(p, body, asset="data-1.tar.gz", cls="copy"):
            return {"path": p, "class": cls, "asset": asset, "bytes": len(body), "sha256": sha(body), "licence": "t",
                    "row": "r"}
        self.m = {
            "schema": "songfile-manifest-1", "platform": {"machine": "arm64", "macos_min": "14.0", "python": "3.14"},
            "plugin": {"name": "Morgan Amps Suite X", "bundle": "X.component", "version": "1.0.0",
                       "component_dirs": [str(root / "nowhere")], "factory": str(root / "factory")},
            "environment": {"path": "tools/product-venv", "requirements": "scripts/songfile-requirements.txt",
                            "lock_file": str(root / "lock.txt"),
                            "ready": "songfile-ready.json", "packages": 1, "wheel_bytes": 10},
            "classes": dict.fromkeys(S.CLASSES, "t"),
            "assets": [{"name": "data-1.tar.gz", "url": "https://example.invalid/r/data-1.tar.gz", "bytes": len(tar),
                        "sha256": asset_sha or sha(tar)},
                       {"name": "stock-1.tar", "url": "https://example.invalid/r/stock-1.tar", "bytes": len(stock),
                        "sha256": sha(stock)}],
            "files": [copy(p, b, cls="record" if "recipe" in p or "table" in p else "copy") for p, b in rows.items()]
            + [copy("stock/a.di.wav", DI_A, "stock-1.tar"), copy("stock/b.di.wav", DI_B, "stock-1.tar"),
               {"path": "tools/w/w.pth", "class": "upstream", "url": "https://example.invalid/u/w.pth",
                "revision": "r1", "bytes": len(WEIGHTS), "sha256": sha(WEIGHTS), "licence": "MIT", "row": "r"},
               {"path": "learn/menu-S.json", "class": "setup", "how": "menu-s", "from": "learn/menu-table.json",
                "bytes": len(MENU), "sha256": sha(MENU), "licence": "t", "row": "r"},
               {"path": "learn/a1/plan.json", "class": "setup", "how": "stock-plan", "from": "stock", "licence": "t",
                "row": "r"}],
            "stock": {"clean": [{"unit": "u1", "di": "d1", "path": "stock/a.di.wav", "start_s": 0.25}],
                      "crunch": [{"unit": "u2", "di": "d2", "path": "stock/b.di.wav", "start_s": 0.5}]},
            "not_needed": [], "system": [],
        }

    def plan(self, **kw):
        return S.plan_text(self.m, self.data, kw.get("source", str(self.src)),
                           kw.get("upstream_source", str(self.up)), kw.get("python"))

    def install(self, accept=None, **kw):
        acc = accept if accept is not None else S.plan_hash(self.plan(**kw))
        return S.install(self.m, self.data, acc, kw.get("source", str(self.src)), kw.get("upstream_source",
                         str(self.up)), kw.get("python"), opener=kw.get("opener"), log=kw.get("log", lambda *a: None))

    def placed(self):
        return sorted(str(p.relative_to(self.data)) for p in self.data.rglob("*")
                      if p.is_file() and S.SETUP_DIR not in p.parts)


PY = "/opt/py/bin/python3.14"
LOCK_PATH = S.lock_path


@pytest.fixture(autouse=True)
def test_lock(monkeypatch):
    """A test manifest's lock (`environment.lock_file`, tests only) in place of the plugin's."""
    monkeypatch.setattr(S, "lock_path", lambda m: pathlib.Path(m["environment"]["lock_file"])
                        if "lock_file" in m["environment"] else LOCK_PATH(m))


@pytest.fixture
def mac(monkeypatch):
    """A supported Mac: every probe stubbed (nothing reads this machine)."""
    monkeypatch.setattr(S, "system_name", lambda: "Darwin")
    monkeypatch.setattr(S, "apple_silicon", lambda: True)
    monkeypatch.setattr(S, "macos_version", lambda: "15.1")
    monkeypatch.setattr(S, "plugin_version", lambda m: ("/L/X.component", m["plugin"]["version"]))
    monkeypatch.setattr(S, "factory_present", lambda m: True)
    monkeypatch.setattr(S, "has_swiftc", lambda: True)
    monkeypatch.setattr(S, "find_python", lambda m, given=None: (given or PY, "3.14.6"))

    def menu(out, table, factory):
        assert pathlib.Path(table).read_bytes() == TABLE
        pathlib.Path(out).write_bytes(MENU)
    monkeypatch.setattr(S, "write_menu_s", menu)
    made = []

    def venv(m, data, py, log=print):
        v = S.venv_dir(m, data)
        (v / "bin").mkdir(parents=True, exist_ok=True)
        (v / "bin" / "python").write_text("")
        (v / "bin" / "python").chmod(0o755)                      # a venv's python runs (status reads it)
        S.ready_path(m, data).write_text(json.dumps({"lock_sha256": S.file_sha(S.lock_path(m))}))
        made.append(py)
    monkeypatch.setattr(S, "make_venv", venv)
    return made


@pytest.fixture
def b(tmp_path):
    return Bundle(tmp_path)


def aside(bd) -> list:
    d = S.setup_dir(bd.data) / "aside"
    return sorted(p.name for p in d.iterdir()) if d.exists() else []


# --- plan and accept --------------------------------------------------------------------------------------------------

def test_the_printed_install_command_is_quoted(b, mac, capsys):
    mp = b.root / "manifest.json"
    mp.write_text(json.dumps(b.m))
    src = b.root / "a folder"
    src.mkdir()
    assert S.main(["--data-dir", str(b.data), "--manifest", str(mp), "plan", "--source", str(src)]) == 0
    line = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("To install")][0]
    assert f"--source '{src}'" in line


def test_the_plan_lists_every_file_with_source_size_hash_and_licence(b, mac):
    text = b.plan()
    for f in b.m["files"]:
        assert f["path"] in text
    assert "w.pth" in text and "revision r1" in text and "licence: MIT" in text
    assert sha(NET) in text and "pkg==1.0" in text and PY in text
    assert S.plan_hash(text) == S.plan_hash(b.plan())                                     # deterministic


def test_the_user_reads_audio_matching_not_song_file(b, mac, monkeypatch):
    """The user-facing name of generate's audio-file mode is "audio matching" (0.7.142); file names stay songfile_*."""
    assert b.plan().startswith("Audio matching setup plan (")
    assert S.requirements(b.m).startswith("Audio matching needs: Apple Silicon")
    sub = next(a for a in S.build_parser()._actions if a.dest == "cmd")
    assert "audio matching" in next(c.help for c in sub._choices_actions if c.dest == "status")
    monkeypatch.setattr(S, "system_name", lambda: "Linux")
    assert S.support(b.m) == ["not macOS (Linux): audio matching runs on Apple Silicon Macs only"]


@pytest.mark.parametrize("change", ["source", "python", "manifest", "lock"])
def test_the_plan_hash_changes_with_what_it_shows(b, mac, change, tmp_path):
    before = S.plan_hash(b.plan())
    if change == "source":
        after = S.plan_hash(b.plan(source=str(tmp_path / "elsewhere")))
    elif change == "python":
        after = S.plan_hash(b.plan(python="/other/python3.14"))
    elif change == "manifest":
        b.m["files"][0]["licence"] = "another"
        after = S.plan_hash(b.plan())
    else:
        (tmp_path / "lock.txt").write_text(LOCK + "other==2 \\\n    --hash=sha256:" + "b" * 64 + "\n")
        after = S.plan_hash(b.plan())
    assert before != after


def test_install_needs_accept_on_the_command_line(b, capsys):
    with pytest.raises(SystemExit) as e:
        S.main(["--data-dir", str(b.data), "install"])
    assert e.value.code == 2 and "--accept" in capsys.readouterr().err


def test_install_refuses_another_hash_and_downloads_nothing(b, mac):
    with pytest.raises(S.SetupError, match="not this plan's hash"):
        b.install(accept="0" * 16)
    assert not S.setup_dir(b.data).exists() and b.placed() == []


def test_a_manifest_with_slots_gives_no_hash_and_installs_nothing(b, mac, capsys):
    b.m["stock"]["crunch"] = "SLOT:stock-swap: not decided"
    mp = b.root / "manifest.json"
    mp.write_text(json.dumps(b.m))
    code = S.main(["--data-dir", str(b.data), "--manifest", str(mp), "plan", "--source", str(b.src)])
    out = capsys.readouterr().out
    assert code == 1 and "Not installable" in out and "Plan hash" not in out and "/stock/crunch" in out
    with pytest.raises(S.SetupError, match="unfilled slot"):
        S.install(b.m, b.data, S.plan_hash(b.plan()), str(b.src), str(b.up), log=lambda *a: None)
    assert b.placed() == []


def test_the_tracked_manifest_installs_nothing_without_its_plan_hash(tmp_path, mac, capsys):
    """No slot is left (the stock swap filled the last), so only the plan's own hash installs anything."""
    code = S.main(["--data-dir", str(tmp_path), "install", "--accept", "0" * 16])
    assert code == 1 and "is not this plan's hash" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("bad,said", [
    (lambda m: m["files"].append(dict(m["files"][0])), "listed twice"),
    (lambda m: m["files"][0].update(path="../x"), "not a relative path"),
    (lambda m: m["files"][0].update(path="/abs"), "not a relative path"),
    (lambda m: m["files"][0].update(sha256="xyz"), "sha256"),
    (lambda m: m["files"][0].update(asset="nope.tar"), "is not listed"),
    (lambda m: m["files"][0].update(**{"class": "mystery"}), "class"),
    (lambda m: m["stock"].update(clean=[{"unit": "u", "di": "d", "path": "learn/menu-S.json", "start_s": 0}]),
     "class copy"),
    (lambda m: m["assets"][0].update(url="ftp://x"), "not https"),
    (lambda m: m["assets"][0].update(url="file:///tmp/data-1.tar.gz"), "not https"),
    (lambda m: m["assets"][0].update(url="http://example.invalid/data-1.tar.gz"), "not https"),
    (lambda m: m["assets"][0].update(name="data-1.zip"), "not a .tar"),
    (lambda m: m["assets"][0].update(name="../../escape.tar.gz"), "not a plain file name"),
    (lambda m: m["assets"][0].update(name=".hidden.tar"), "not a plain file name"),
    (lambda m: m["environment"].update(path="../../outside"), "environment path"),
    (lambda m: m["environment"].update(path="/abs/venv"), "environment path"),
    (lambda m: m["environment"].update(ready="../marker"), "ready marker"),
    (lambda m: m["files"][0].update(also_accepted=["nothex"]), "also_accepted"),
])
def test_a_malformed_manifest_is_refused(b, mac, bad, said):
    bad(b.m)
    assert said in S.refusal(b.m)
    with pytest.raises(S.SetupError, match="malformed"):
        b.install(accept="0" * 16)


# --- install ----------------------------------------------------------------------------------------------------------

def test_install_lays_everything_down_then_marks_the_environment_ready(b, mac):
    rec = b.install()
    d = b.data
    assert (d / "learn/model.json").read_bytes() == MODEL and (d / "learn/net.pt").read_bytes() == NET
    assert (d / "learn/recipe.json").read_bytes() == RECIPE and (d / "learn/menu-S.json").read_bytes() == MENU
    assert (d / "tools/w/w.pth").read_bytes() == WEIGHTS
    plan = json.loads((d / "learn/a1/plan.json").read_text())
    assert plan["stock"]["clean"] == [{"unit": "u1", "di": "d1", "cls": "clean",
                                       "di_path": str(d / "stock/a.di.wav"), "start_s": 0.25}]
    assert S.ready_path(b.m, d).exists() and mac == [PY]
    assert rec["placed"] == len(b.m["files"]) and aside(b) == []
    assert not (S.setup_dir(d) / "staging").exists()          # emptied into place, nothing left behind
    assert S.missing(b.m, d) == [] and json.loads((S.setup_dir(d) / "install.json").read_text())["plan_hash"]


def test_a_second_install_downloads_and_places_nothing_new(b, mac, monkeypatch):
    b.install()
    monkeypatch.setattr(S, "open_from", lambda *a, **k: pytest.fail("downloaded again"))
    rec = b.install()
    assert rec["placed"] == 0 and not (S.setup_dir(b.data) / "staging").exists()
    assert [n.split(".")[0] for n in aside(b)] == ["songfile-ready"]    # the old marker, moved aside at the start


def test_a_reinstall_unmarks_the_environment_before_it_changes_anything(b, mac, monkeypatch):
    b.install()
    seen = []

    def venv(m, data, py, log=print):
        seen.append(S.ready_path(m, data).exists())
        raise S.SetupError("pip could not install the lock")
    monkeypatch.setattr(S, "make_venv", venv)
    with pytest.raises(S.SetupError):
        b.install()
    assert seen == [False] and not S.ready_path(b.m, b.data).exists()      # model_preset.py falls back meanwhile


def test_a_download_resumes_from_its_part(b, mac, monkeypatch):
    tar = (b.src / "data-1.tar.gz").read_bytes()
    dl = S.setup_dir(b.data) / "downloads"
    dl.mkdir(parents=True)
    (dl / "data-1.tar.gz.part").write_bytes(tar[: len(tar) // 2])
    offsets = []
    real = S.open_from

    def spy(url, offset, opener=None):
        offsets.append((pathlib.PurePosixPath(url).name, offset))
        return real(url, offset, opener)
    monkeypatch.setattr(S, "open_from", spy)
    b.install()
    assert ("data-1.tar.gz", len(tar) // 2) in offsets
    assert (b.data / "learn/net.pt").read_bytes() == NET and (dl / "data-1.tar.gz").read_bytes() == tar


class Response(io.BytesIO):
    def __init__(self, body, status, headers=None):
        super().__init__(body)
        self.status, self.headers = status, headers or {}

    def getcode(self):
        return self.status


def test_an_https_download_resumes_with_a_range(tmp_path):
    body = bytes(range(256)) * 40
    dest = tmp_path / "f.bin"
    (tmp_path / "f.bin.part").write_bytes(body[:1000])
    seen = []

    def opener(req, timeout=None):
        seen.append(req.get_header("Range"))
        return Response(body[1000:], 206, {"Content-Range": f"bytes 1000-{len(body) - 1}/{len(body)}"})
    S.fetch("https://example.invalid/f.bin", dest, len(body), sha(body), tmp_path, opener, log=lambda *a: None)
    assert seen == ["bytes=1000-"] and dest.read_bytes() == body


@pytest.mark.parametrize("base", ["http://example.invalid/r", "file:///tmp/r", "ftp://example.invalid/r"])
def test_a_source_is_https_or_a_local_folder(base, tmp_path):
    with pytest.raises(S.SetupError, match="https or a local folder"):
        S.source_url(base, "a.tar")
    assert S.source_url("https://example.invalid/r/", "a b.tar") == "https://example.invalid/r/a%20b.tar"
    assert S.source_url(str(tmp_path), "a.tar") == (tmp_path / "a.tar").resolve().as_uri()
    with pytest.raises(S.SetupError, match="https only"):
        S.open_from("http://example.invalid/a.tar", 0)


def test_https_is_read_from_the_parsed_url_as_the_bundle_does():
    from learn import product_bundle as PB

    assert S.is_https("https://example.invalid/a.tar") and S.is_https(TRACKED["assets"][0]["url"])
    for bad in ("https:///a.tar", "http://example.invalid/https://x", "file:///https://a", "ftp://h/a", "", None):
        assert not S.is_https(bad), bad
    with pytest.raises(S.SetupError, match="https or a local folder"):
        S.source_url("https:///no-host", "a.tar")
    assert PB.url_source("http://example.invalid/") is None          # the same rule in #699: https by its scheme


def test_a_redirect_to_http_is_refused():
    import urllib.request

    h = S.HttpsOnlyRedirects()
    req = urllib.request.Request("https://example.invalid/a.tar")
    with pytest.raises(S.SetupError, match="not https"):
        h.redirect_request(req, None, 302, "Found", {}, "http://example.invalid/a.tar")
    assert h.redirect_request(req, None, 302, "Found", {}, "https://cdn.example.invalid/a.tar").full_url == \
        "https://cdn.example.invalid/a.tar"


def test_a_download_stops_one_byte_past_its_size(tmp_path):
    body = b"x" * 5000
    reads = []

    class Endless(Response):
        def read(self, n=-1):
            reads.append(n)
            return b"y" * (n if n > 0 else 1)
    with pytest.raises(S.SetupError, match="moved aside"):
        S.fetch("https://example.invalid/f.bin", tmp_path / "f.bin", len(body), sha(body), tmp_path,
                lambda req, timeout=None: Endless(b"", 200), log=lambda *a: None)
    kept = list((S.setup_dir(tmp_path) / "aside").iterdir())
    assert len(kept) == 1 and kept[0].stat().st_size == len(body) + 1 and not (tmp_path / "f.bin").exists()


def test_a_network_error_is_said_and_the_part_kept(tmp_path):
    import urllib.error

    body = b"z" * 3000
    (tmp_path / "f.bin.part").write_bytes(body[:1000])

    def down(req, timeout=None):
        raise urllib.error.URLError("no route to host")
    with pytest.raises(S.SetupError, match="run install again: it resumes from the 1,000 bytes kept"):
        S.fetch("https://example.invalid/f.bin", tmp_path / "f.bin", len(body), sha(body), tmp_path, down,
                log=lambda *a: None)
    assert (tmp_path / "f.bin.part").read_bytes() == body[:1000]


def test_a_server_that_ignores_the_range_starts_again(tmp_path):
    body = b"whole body " * 300
    dest = tmp_path / "f.bin"
    (tmp_path / "f.bin.part").write_bytes(b"stale bytes that were never this file")
    S.fetch("https://example.invalid/f.bin", dest, len(body), sha(body), tmp_path,
            lambda req, timeout=None: Response(body, 200), log=lambda *a: None)
    assert dest.read_bytes() == body


def test_a_wrong_download_hash_moves_it_aside_and_places_nothing(tmp_path, mac):
    b = Bundle(tmp_path, asset_sha="f" * 64)
    with pytest.raises(S.SetupError, match="moved aside"):
        b.install()
    assert b.placed() == [] and not S.ready_path(b.m, b.data).exists()
    names = aside(b)
    assert len(names) == 1 and names[0].startswith("data-1.tar.gz.part.") and names[0].endswith("bad-hash")
    kept = S.setup_dir(b.data) / "aside" / names[0]
    assert kept.read_bytes() == (b.src / "data-1.tar.gz").read_bytes()        # moved, not deleted
    assert not (S.setup_dir(b.data) / "downloads" / "data-1.tar.gz").exists()


def test_a_wrong_upstream_hash_places_nothing(b, mac):
    (b.up / "w.pth").write_bytes(b"other weights")
    b.m["files"][6]["bytes"] = len(b"other weights")           # the size fits; only the hash is wrong
    with pytest.raises(S.SetupError, match="w.pth"):
        b.install()
    assert b.placed() == [] and any(n.startswith("w.pth.part") for n in aside(b))


def test_a_wrong_member_hash_places_nothing(tmp_path, mac):
    members = [("learn/model.json", b"tampered model"), ("learn/net.pt", NET),
               ("learn/recipe.json", RECIPE), ("learn/menu-table.json", TABLE)]
    b = Bundle(tmp_path, data_tar=tar_bytes(members))         # the asset's own hash fits the archive; a member does not
    for f in b.m["files"]:
        if f["path"] == "learn/model.json":
            f["bytes"] = len(b"tampered model")
    with pytest.raises(S.SetupError, match="learn/model.json: sha256"):
        b.install()
    assert b.placed() == [] and any(n.startswith("data-1.tar.gz.") and "refused" in n for n in aside(b))


def symlink(tf):
    ti = tarfile.TarInfo("learn/link")
    ti.type, ti.linkname = tarfile.SYMTYPE, "/etc/passwd"
    tf.addfile(ti)


def hardlink(tf):
    ti = tarfile.TarInfo("learn/hard")
    ti.type, ti.linkname = tarfile.LNKTYPE, "learn/model.json"
    tf.addfile(ti)


def fifo(tf):
    ti = tarfile.TarInfo("learn/pipe")
    ti.type = tarfile.FIFOTYPE
    tf.addfile(ti)


GOOD = [("learn/model.json", MODEL), ("learn/net.pt", NET), ("learn/recipe.json", RECIPE),
        ("learn/menu-table.json", TABLE)]


@pytest.mark.parametrize("extra,said", [
    ([("/abs/evil", b"x")], "an absolute path"),
    ([("learn/../../evil", b"x")], "'..'"),
    ([symlink], "a link"),
    ([hardlink], "a link"),
    ([fifo], "not a regular file"),
    ([("learn/unlisted.json", b"x")], "not listed in the manifest"),
    ([("learn/model.json", MODEL)], "twice in the archive"),
])
def test_the_unpack_side_refuses_unsafe_or_unlisted_members(tmp_path, mac, extra, said):
    b = Bundle(tmp_path, data_tar=tar_bytes(GOOD + extra))
    with pytest.raises(S.SetupError, match="refused, nothing placed") as e:
        b.install()
    assert said in str(e.value)
    assert b.placed() == [] and not (tmp_path / "evil").exists() and not pathlib.Path("/abs/evil").exists()


def test_a_listed_member_missing_from_the_archive_is_refused(tmp_path, mac):
    b = Bundle(tmp_path, data_tar=tar_bytes(GOOD[:-1]))
    with pytest.raises(S.SetupError, match="learn/menu-table.json: listed in the manifest, not in the archive"):
        b.install()
    assert b.placed() == []


def test_archives_open_without_guessing_a_compression(tmp_path, mac, monkeypatch):
    """Only gzip or plain tar: `r:*` would probe lzma, bz2 and zstd, and fail where one is broken (as with
    learn/separator_screen.lzma_stub's stand-in, left in sys.modules by an earlier test in the full suite)."""
    import types

    stub = types.ModuleType("lzma")

    class Broken:
        def __init__(self, *a, **k):
            raise RuntimeError("lzma is not available in this Python build")
    stub.LZMAFile, stub.LZMAError = Broken, RuntimeError
    monkeypatch.setitem(sys.modules, "lzma", stub)
    assert S.tar_mode("a.tar.gz") == "r:gz" and S.tar_mode("a.tgz") == "r:gz" and S.tar_mode("a.tar") == "r:"
    with pytest.raises(S.SetupError):
        S.tar_mode("a.tar.xz")
    b = Bundle(tmp_path)
    b.install()
    assert (b.data / "stock/a.di.wav").read_bytes() == DI_A


def test_member_refusal_is_pure():
    listed = {"a/b.json": {}}
    ok = tarfile.TarInfo("a/b.json")
    assert S.member_refusal(ok, listed) is None
    assert S.member_refusal(tarfile.TarInfo("a/c.json"), listed).endswith("not listed in the manifest")
    d = tarfile.TarInfo("a")
    d.type = tarfile.DIRTYPE
    assert S.member_refusal(d, listed) is None
    assert "absolute" in S.member_refusal(tarfile.TarInfo("C:/x"), listed)


def test_an_existing_file_with_other_content_is_never_overwritten_and_nothing_downloads(b, mac, monkeypatch):
    p = b.data / "learn/net.pt"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"someone else's file")
    monkeypatch.setattr(S, "open_from", lambda *a, **k: pytest.fail("downloaded before the conflict check"))
    with pytest.raises(S.SetupError, match="learn/net.pt") as e:
        b.install()
    assert "never overwrites" in str(e.value) and "nothing was downloaded" in str(e.value)
    assert p.read_bytes() == b"someone else's file" and b.placed() == ["learn/net.pt"]
    assert not S.setup_dir(b.data).exists()


def test_an_existing_file_with_the_same_content_is_kept(b, mac):
    p = b.data / "learn/model.json"
    p.parent.mkdir(parents=True)
    p.write_bytes(MODEL)
    b.install()
    assert p.read_bytes() == MODEL


def test_a_recipe_under_its_other_sealed_hash_is_accepted(b, mac):
    for f in b.m["files"]:
        if f["path"] == "learn/recipe.json":            # a record member, as U2 ships recipe-x.json
            f["also_accepted"] = [sha(b"the original seal")]
    p = b.data / "learn/recipe.json"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"the original seal")
    b.install()
    assert p.read_bytes() == b"the original seal"          # either seal is accepted: kept, not overwritten


def test_a_menu_that_cannot_be_rebuilt_places_nothing(b, mac, monkeypatch):
    def refuse(out, table, factory):
        raise S.SetupError("menu-S.json: the factory starts differ from the sealed X version (D7)")
    monkeypatch.setattr(S, "write_menu_s", refuse)
    with pytest.raises(S.SetupError, match="D7"):
        b.install()
    assert b.placed() == [] and not S.ready_path(b.m, b.data).exists()


def test_the_menu_step_is_u1s_generator(tmp_path, monkeypatch):
    from learn import product_records as R

    calls = []
    monkeypatch.setattr(R, "write_menu_s", lambda out, table, factory: calls.append((out, table, factory)) or "h")
    assert S.write_menu_s(tmp_path / "o", tmp_path / "t", "/F") == "h" and calls == [(tmp_path / "o", tmp_path / "t",
                                                                                        "/F")]

    def boom(out, table, factory):
        raise SystemExit("hashes 0000, not the sealed 48e3")
    monkeypatch.setattr(R, "write_menu_s", boom)
    with pytest.raises(S.SetupError, match="not the sealed"):
        S.write_menu_s(tmp_path / "o", tmp_path / "t", "/F")


def test_an_unsupported_mac_downloads_nothing(b, mac, monkeypatch):
    monkeypatch.setattr(S, "has_swiftc", lambda: False)
    with pytest.raises(S.SetupError, match="swiftc"):
        b.install()
    assert not (S.setup_dir(b.data) / "downloads").exists()


def test_the_environment_is_made_from_the_hashed_lock(tmp_path, monkeypatch):
    m = Bundle(tmp_path).m
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        if cmd[1:3] == ["-m", "venv"]:
            (pathlib.Path(cmd[3]) / "bin").mkdir(parents=True)
            (pathlib.Path(cmd[3]) / "bin" / "python").write_text("")
        return subprocess.CompletedProcess(cmd, 0)
    monkeypatch.setattr(S.subprocess, "run", run)
    monkeypatch.setattr(S, "python_version", lambda py: (3, 14, 6, "arm64", str(py)))
    S.make_venv(m, tmp_path / "data", PY, log=lambda *a: None)
    assert calls[0] == [PY, "-m", "venv", str(tmp_path / "data/tools/product-venv")]
    pip = calls[1]
    assert pip[1:4] == ["-m", "pip", "install"] and "--require-hashes" in pip and "--no-deps" in pip
    assert "--only-binary=:all:" in pip and pip[-1] == str(tmp_path / "lock.txt")
    ready = json.loads(S.ready_path(m, tmp_path / "data").read_text())
    assert ready["lock_sha256"] == sha(LOCK.encode()) and ready["python"] == "3.14.6"


def test_a_failed_pip_leaves_the_environment_unmarked(tmp_path, monkeypatch):
    m = Bundle(tmp_path).m

    def run(cmd, **kw):
        if cmd[1:3] == ["-m", "venv"]:
            (pathlib.Path(cmd[3]) / "bin").mkdir(parents=True)
            (pathlib.Path(cmd[3]) / "bin" / "python").write_text("")
        return subprocess.CompletedProcess(cmd, 0 if cmd[1:3] == ["-m", "venv"] else 1)
    monkeypatch.setattr(S.subprocess, "run", run)
    monkeypatch.setattr(S, "python_version", lambda py: (3, 14, 6, "arm64", str(py)))
    with pytest.raises(S.SetupError, match="pip"):
        S.make_venv(m, tmp_path / "data", PY, log=lambda *a: None)
    assert not S.ready_path(m, tmp_path / "data").exists()       # model_preset.py does not use it


# --- status -----------------------------------------------------------------------------------------------------------

def test_the_swiftc_stand_in_is_not_taken_for_the_tools(monkeypatch, tmp_path):
    """Review fix 1: /usr/bin/swiftc is on every Mac (a stand-in that asks to install the tools); only a developer
    directory holding a swiftc counts."""
    monkeypatch.setattr(S.shutil, "which", lambda n: "/usr/bin/" + n)          # the stand-in is always found
    calls = []

    def run(cmd, timeout=20):
        calls.append(cmd)
        return None                                                            # xcode-select -p fails: no tools
    monkeypatch.setattr(S, "run_text", run)
    assert S.has_swiftc() is False and calls == [["/usr/bin/xcode-select", "-p"]]
    dev = tmp_path / "CommandLineTools"
    monkeypatch.setattr(S, "run_text", lambda cmd, timeout=20: str(dev))
    assert S.has_swiftc() is False                                             # selected, but no swiftc in it
    (dev / "usr/bin").mkdir(parents=True)
    (dev / "usr/bin/swiftc").write_text("")
    assert S.has_swiftc() is True
    xcode = tmp_path / "Xcode.app/Contents/Developer"
    (xcode / "Toolchains/XcodeDefault.xctoolchain/usr/bin").mkdir(parents=True)
    (xcode / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc").write_text("")
    monkeypatch.setattr(S, "run_text", lambda cmd, timeout=20: str(xcode))
    assert S.has_swiftc() is True


def test_status_refuses_a_mac_with_only_the_swiftc_stand_in(b, mac, monkeypatch):
    monkeypatch.setattr(S, "has_swiftc", HAS_SWIFTC)
    monkeypatch.setattr(S.shutil, "which", lambda n: "/usr/bin/" + n)
    monkeypatch.setattr(S, "run_text", lambda cmd, timeout=20: None)
    st = S.status(b.m, b.data)
    assert not st["supported"] and st["reasons"] == [next(r for r in st["reasons"] if "no swiftc" in r)]


@pytest.mark.parametrize("probe,value,said", [
    ("apple_silicon", lambda: False, "Intel Mac"),
    ("plugin_version", lambda m: (None, None), "is not installed"),
    ("plugin_version", lambda m: ("/L/X.component", "1.1.0"), "Morgan Amps Suite X 1.1.0 is installed"),
    ("has_swiftc", lambda: False, "no swiftc"),
    ("find_python", lambda m, given=None: (None, "no CPython 3.14 found (install one)"), "no CPython 3.14"),
    ("macos_version", lambda: "13.6", "macOS 13.6"),
    ("factory_present", lambda m: False, "factory presets are missing"),
    ("system_name", lambda: "Linux", "not macOS"),
])
def test_status_says_why_a_mac_is_not_supported(b, mac, monkeypatch, capsys, probe, value, said):
    monkeypatch.setattr(S, probe, value)
    st = S.status(b.m, b.data)
    assert not st["supported"] and st["code"] == S.EXIT_UNSUPPORTED
    assert len(st["reasons"]) == 1 and said in st["reasons"][0]
    mp = b.root / "manifest.json"
    mp.write_text(json.dumps(b.m))
    assert S.main(["--data-dir", str(b.data), "--manifest", str(mp), "status"]) == S.EXIT_UNSUPPORTED
    assert said in capsys.readouterr().out


def test_status_on_a_supported_mac_before_and_after_install(b, mac, capsys):
    st = S.status(b.m, b.data)
    assert st["supported"] and not st["installed"] and st["code"] == S.EXIT_NOT_SET_UP
    assert "tools/product-venv (not made, or not finished)" in st["missing"]
    b.install()
    st = S.status(b.m, b.data)
    assert st["installed"] and st["code"] == S.EXIT_READY and st["missing"] == []


def test_a_ready_install_needs_no_builder_python(b, mac, monkeypatch, capsys):
    """U5's status-after: under env -i a bare `status` after a good install said "no CPython 3.14 found" and exited 1.
    A ready install runs on its own environment; the builder is a reason only before it is ready, and for install."""
    b.install()
    monkeypatch.setattr(S, "find_python", lambda m, given=None: (None, "no CPython 3.14 found (install one)"))
    st = S.status(b.m, b.data)
    assert st["supported"] and st["installed"] and st["reasons"] == [] and st["code"] == S.EXIT_READY
    mp = b.root / "manifest.json"
    mp.write_text(json.dumps(b.m))
    assert S.main(["--data-dir", str(b.data), "--manifest", str(mp), "status", "--json"]) == S.EXIT_READY
    assert json.loads(capsys.readouterr().out)["code"] == 0
    monkeypatch.setattr(S, "has_swiftc", lambda: False)                    # the render server is still built here
    assert S.status(b.m, b.data)["code"] == S.EXIT_UNSUPPORTED


def test_without_a_ready_environment_the_builder_is_still_a_reason(b, mac, monkeypatch):
    monkeypatch.setattr(S, "find_python", lambda m, given=None: (None, "no CPython 3.14 found (install one)"))
    st = S.status(b.m, b.data)                                             # nothing installed
    assert not st["supported"] and st["code"] == S.EXIT_UNSUPPORTED
    assert [r for r in st["reasons"] if "no CPython 3.14" in r] == st["reasons"]
    monkeypatch.setattr(S, "find_python", lambda m, given=None: (given or PY, "3.14.6"))
    b.install()
    r = S.ready_path(b.m, b.data)
    r.rename(r.with_name(r.name + ".aside"))                               # the environment not finished
    monkeypatch.setattr(S, "find_python", lambda m, given=None: (None, "no CPython 3.14 found (install one)"))
    st = S.status(b.m, b.data)
    assert not st["installed"] and st["code"] == S.EXIT_UNSUPPORTED and "no CPython 3.14" in st["reasons"][0]


NO_BUILDER = (None, "no CPython 3.14 found (install one)")


def test_a_removed_builder_breaks_the_ready_install(b, mac, monkeypatch):
    """The review's finding 1: the environment links to the CPython it was built from. With that interpreter gone its
    python is a dangling link: not ready (model_preset.py's `product_python` refuses it too), and the builder is a
    reason again."""
    b.install()
    vpy = S.venv_dir(b.m, b.data) / "bin" / "python"
    vpy.rename(vpy.with_name("python.made"))
    vpy.symlink_to(b.root / "gone" / "python3.14")                       # the builder removed
    monkeypatch.setattr(S, "find_python", lambda m, given=None: NO_BUILDER)
    st = S.status(b.m, b.data)
    assert not st["installed"] and any("its python does not run" in x for x in st["missing"])
    assert not st["supported"] and st["code"] == S.EXIT_UNSUPPORTED and "no CPython 3.14" in st["reasons"][0]


def test_a_changed_lock_is_not_a_ready_install(b, mac, monkeypatch):
    """The review's finding 6: a plugin update that changes the lock leaves an environment made from another lock."""
    b.install()
    lock = pathlib.Path(b.m["environment"]["lock_file"])
    lock.write_text(lock.read_text() + "# another lock\n")
    monkeypatch.setattr(S, "find_python", lambda m, given=None: NO_BUILDER)
    st = S.status(b.m, b.data)
    assert not st["installed"] and any("made from another lock" in x for x in st["missing"])
    assert st["code"] == S.EXIT_UNSUPPORTED and "no CPython 3.14" in st["reasons"][0]
    monkeypatch.setattr(S, "find_python", lambda m, given=None: (given or PY, "3.14.6"))
    assert S.status(b.m, b.data)["code"] == S.EXIT_NOT_SET_UP                  # with a builder: run install again
    r = S.ready_path(b.m, b.data)
    r.write_text("not json")
    assert "made from another lock" in S.env_problem(b.m, b.data)


def test_status_names_the_command_line_tools(b, mac, monkeypatch, capsys):
    """The U5 audit's note: swiftc reads the Command Line Tools to build the render server; a fresh Mac needs them."""
    mp = b.root / "manifest.json"
    mp.write_text(json.dumps(b.m))
    S.main(["--data-dir", str(b.data), "--manifest", str(mp), "status"])
    out = capsys.readouterr().out
    assert "Xcode Command Line Tools" in out and "xcode-select --install" in out and "1.0.0 exactly" in out
    monkeypatch.setattr(S, "has_swiftc", lambda: False)
    why = S.status(b.m, b.data)["reasons"]
    assert len(why) == 1 and "Xcode Command Line Tools" in why[0] and "`xcode-select --install`" in why[0]


def test_status_reads_the_component_version_from_its_info_plist(tmp_path):
    import plistlib

    comp = tmp_path / "Components" / "X.component" / "Contents"
    comp.mkdir(parents=True)
    with open(comp / "Info.plist", "wb") as f:
        plistlib.dump({"CFBundleShortVersionString": "1.0.0"}, f)
    m = {"plugin": {"bundle": "X.component", "component_dirs": [str(tmp_path / "none"), str(tmp_path / "Components")]}}
    assert S.plugin_version(m) == (str(tmp_path / "Components" / "X.component"), "1.0.0")
    assert S.plugin_version({"plugin": {"bundle": "Y.component", "component_dirs": [str(tmp_path)]}}) == (None, None)


def test_find_python_takes_a_cpython_3_14_on_arm64_and_names_the_real_executable(monkeypatch, tmp_path):
    m = {"platform": {"python": "3.14", "machine": "arm64"}}
    for n in ("a", "b", "c"):
        (tmp_path / n).write_text("")
    versions = {str(tmp_path / "a"): (3, 13, 9, "arm64", "/x/3.13"), str(tmp_path / "b"): (3, 14, 1, "x86_64", "/x/i"),
                str(tmp_path / "c"): (3, 14, 6, "arm64", "/real/python3.14")}
    monkeypatch.setattr(S, "python_version", lambda c: versions.get(str(c)))
    monkeypatch.setattr(S, "python_candidates", lambda home=None: [str(tmp_path / n) for n in ("a", "b", "c")])
    assert S.find_python(m) == ("/real/python3.14", "3.14.6")
    py, why = S.find_python(m, str(tmp_path / "a"))
    assert py is None and "--python" in why and "3.13.9" in why
    monkeypatch.setattr(S, "python_candidates", lambda home=None: [str(tmp_path / "a")])
    assert S.find_python(m)[0] is None and "no CPython 3.14 found" in S.find_python(m)[1]


def test_python_candidates_look_where_python_is_installed(tmp_path, monkeypatch):
    (tmp_path / ".pyenv/versions/3.14.6/bin").mkdir(parents=True)
    (tmp_path / ".pyenv/versions/3.14.6/bin/python3.14").write_text("")
    monkeypatch.setattr(S.shutil, "which", lambda n: None)
    c = S.python_candidates(home=tmp_path)
    assert "/opt/homebrew/bin/python3.14" in c and str(tmp_path / ".pyenv/versions/3.14.6/bin/python3.14") in c


# --- verify -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("same,ok,said", [(True, True, "the same as at release"),
                                          (None, True, "equal by the score, not bit-identical (not drift)"),
                                          (False, False, "The installed files are right")])
def test_the_canary_reading(same, ok, said):
    got = S.canary_reading({"render_sha256": "c" * 64, "same_as_release": same})
    assert got[0] is ok and said in got[1]
    assert S.canary_reading({"error": "exit 1"})[0] is False


def test_a_drifted_canary_is_not_verified_and_sends_nobody_back_to_the_files(b, mac, monkeypatch, capsys):
    """RO-4: `verify` said ok on a renderer that is not the release's. Its words must not send an agent round the file
    check or the install again: neither can change how the plugin renders."""
    b.install()
    pins = dict(numpy="2.5.1", scipy="1.18.0", torch="2.14.0")
    (b.root / "lock.txt").write_text("".join(f"{n}=={v} \\\n    --hash=sha256:{'a' * 64}\n" for n, v in pins.items()))
    S.ready_path(b.m, b.data).write_text(json.dumps({"lock_sha256": S.file_sha(S.lock_path(b.m))}))
    monkeypatch.setattr(S, "run_text", lambda cmd, timeout=20: "2.5.1 1.18.0 2.14.0")
    monkeypatch.setattr(S, "load_manifest", lambda p=None: b.m)
    said = {}
    for name, body in (("drifted", {"render_sha256": "c" * 64, "same_as_release": False}),
                       ("right", {"render_sha256": "c" * 64, "same_as_release": True})):
        def run(cmd, cwd=None, **kw):
            pathlib.Path(cmd[-1]).write_text(json.dumps(body))
            return subprocess.CompletedProcess(cmd, 0)
        monkeypatch.setattr(S.subprocess, "run", run)
        said[name] = S.main(["--data-dir", str(b.data), "verify"]), capsys.readouterr().out
        rec = json.loads((S.setup_dir(b.data) / "verify.json").read_text())
        assert rec["ok"] is (name == "right") and rec["files_ok"] is True
    code, out = said["drifted"]
    assert code == 1 and "The files are verified; the canary is not." in out and "Not verified" not in out
    assert "renders differently" in out and "audio matching still runs" in out
    assert not any(x in out for x in ("install again", "run install", "`verify`", "`plan`"))
    assert said["right"][0] == 0 and "Verified." in said["right"][1]


def test_verify_never_says_the_files_are_right_when_one_is_not(b, mac, monkeypatch, capsys):
    """An agent told so would go on with a wrong net."""
    b.install()
    (b.data / "learn/net.pt").write_bytes(b"changed")
    monkeypatch.setattr(S, "load_manifest", lambda p=None: b.m)
    code, out = S.main(["--data-dir", str(b.data), "verify", "--no-canary"]), capsys.readouterr().out
    rec = json.loads((S.setup_dir(b.data) / "verify.json").read_text())
    assert code == 1 and rec["files_ok"] is False and "learn/net.pt: another sha256" in out
    assert f"Not verified: {len(rec['problems'])} problem(s)." in out and "files are" not in out


def test_verify_rehashes_checks_versions_and_reads_the_canary(b, mac, monkeypatch):
    b.install()
    pins = dict(numpy="2.5.1", scipy="1.18.0", torch="2.14.0")
    (b.root / "lock.txt").write_text("".join(f"{n}=={v} \\\n    --hash=sha256:{'a' * 64}\n" for n, v in pins.items()))
    S.ready_path(b.m, b.data).write_text(json.dumps({"lock_sha256": S.file_sha(S.lock_path(b.m))}))
    monkeypatch.setattr(S, "run_text", lambda cmd, timeout=20: "2.5.1 1.18.0 2.14.0")
    canaries = []

    def run(cmd, cwd=None, **kw):
        canaries.append(cmd)
        pathlib.Path(cmd[-1]).write_text(json.dumps({"render_sha256": "c" * 64, "same_as_release": None}))
        return subprocess.CompletedProcess(cmd, 0)
    monkeypatch.setattr(S.subprocess, "run", run)
    rec = S.verify(b.m, b.data, log=lambda *a: None)
    assert rec["ok"] and "not drift" in rec["canary"]["line"]
    assert canaries[0][0] == str(S.venv_dir(b.m, b.data) / "bin" / "python")
    assert canaries[0][1].endswith("route_canary.py")
    (b.data / "learn/net.pt").write_bytes(b"changed")
    monkeypatch.setattr(S.subprocess, "run", lambda *a, **k: pytest.fail("no canary over a broken install"))
    rec = S.verify(b.m, b.data, log=lambda *a: None)
    assert not rec["ok"] and rec["problems"] == [f"learn/net.pt: another sha256 ({sha(b'changed')[:12]})"]


def test_verify_says_when_the_environment_is_not_the_lock(b, mac, monkeypatch):
    b.install()
    monkeypatch.setattr(S, "run_text", lambda cmd, timeout=20: "2.5.4 1.18.1 2.14.0")
    rec = S.verify(b.m, b.data, canary=False, log=lambda *a: None)
    assert not rec["ok"] and any("numpy, scipy, torch" in p for p in rec["problems"])
