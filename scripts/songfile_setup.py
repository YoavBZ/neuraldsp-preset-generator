#!/usr/bin/env python3
"""Set up generate's audio matching on this Mac: the model's data and one Python environment (any-Mac plan, U4).

    python3 scripts/songfile_setup.py status [--json]            # can this Mac run it, and is it set up?
    python3 scripts/songfile_setup.py plan [--source S] [--upstream-source S] [--python PY]
    python3 scripts/songfile_setup.py install --accept HASH [--source S] [--upstream-source S] [--python PY]
    python3 scripts/songfile_setup.py verify [--no-canary]

`plan` prints every file setup would lay down, with its source, revision, size, sha256 and licence, then the Python
packages, and ends with a hash of that text. `install` runs only with `--accept` of that hash, so nothing downloads
unless the list was shown (and a changed list, source or interpreter gives a new hash). An existing file with other
content is never overwritten: setup stops and names it before downloading anything. A reinstall first moves the
environment's ready marker aside, so `model_preset.py` does not use it while it changes. Then it downloads each
release asset and upstream file over https only (a redirect elsewhere is refused; a local folder may stand in for the
release with --source), sha256-checked, at most one byte past its size, resumable (run the same command again);
unpacks the assets as gzip or plain tar (refusing any member with an absolute path, a `..`, a link or a name the
manifest does not list, and checking each member's sha256); writes the two files made on this Mac (the factory
starts' menu from your own Morgan Amps Suite X, the stock list with this Mac's paths); then makes
`~/ndsp-presets/tools/product-venv` from the hashed lock (`scripts/songfile-requirements.txt`) and marks it ready.
A file whose hash is wrong is moved aside under `<data>/songfile-setup/aside/`, never deleted, and nothing from that
step is put in place.

`verify` re-hashes everything installed, checks the environment's versions, then renders the fixed canary
(`scripts/route_canary.py`, 2 renders): "the same as at release" means this Mac's renderer is bit-identical to the
release's; with no release pin for this renderer the method is the same and presets are equal by the score, not
bit-identical (not drift). A different render on the release's own renderer is drift: `verify` exits 1 and says that the
files are right.

`status` exits 0 when this Mac is supported and set up, 2 when supported and not set up, 1 when not supported (the
reasons say why: Apple Silicon and macOS 14 or later, Morgan Amps Suite X at the sealed version, the Xcode Command Line
Tools (a real `swiftc` in the developer directory `xcode-select -p` names, not the /usr/bin stand-in), and a CPython 3.14
to build the environment from. The environment links to that CPython, so it must stay installed; once the environment
is ready (its marker written, its python runs, made from the shipped lock) `status` no longer needs to find it on PATH).

What is laid down is `scripts/songfile_manifest.json`, one row per file audio matching reads (U0's traced class
table). A value starting with "SLOT:" is not filled yet: `plan` gives no hash and `install` refuses while one remains.
Standard library only (Python 3.9 or later, the macOS command line tools' own python3 included).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import pathlib
import platform
import plistlib
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = PLUGIN_ROOT / "scripts" / "songfile_manifest.json"
DATA = pathlib.Path("~/ndsp-presets").expanduser()
SETUP_DIR = "songfile-setup"          # under the data root: downloads, staging, aside, the install and verify records
SLOT = "SLOT:"
CLASSES = ("copy", "record", "setup", "upstream", "system", "not_needed")
FILE_CLASSES = ("copy", "record", "setup", "upstream")     # the classes a file row may hold
HOWS = ("menu-s", "stock-plan")                           # what setup writes, by its row's `how`
READY_SCHEMA = "songfile-ready-1"
CHUNK = 1 << 20
USER_AGENT = "songfile-setup/1"
HEX64 = re.compile(r"^[0-9a-f]{64}$")
PLAIN_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")   # an asset's file name: no folder, no dot first
EXIT_READY, EXIT_UNSUPPORTED, EXIT_NOT_SET_UP = 0, 1, 2
# Where a CPython 3.14 is looked for, after --python and `python3.14` on PATH (patterns under HOME expand first).
PYTHON_PLACES = ("/opt/homebrew/bin/python3.14", "/usr/local/bin/python3.14",
                 "/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14",
                 "~/.pyenv/versions/3.14*/bin/python3.14", "~/.local/share/uv/python/cpython-3.14*/bin/python3.14")


class SetupError(Exception):
    """A refusal or a failed step: the message says what and how to go on."""


# --- the manifest -----------------------------------------------------------------------------------------------------

def load_manifest(path=MANIFEST) -> dict:
    return json.loads(pathlib.Path(path).read_text())


def file_sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def slots(doc, where="") -> list:
    """(Pure.) Every unfilled value: [(where, text)], `where` a JSON path."""
    out = []
    if isinstance(doc, dict):
        for k, v in doc.items():
            out += slots(v, f"{where}/{k}")
    elif isinstance(doc, list):
        for i, v in enumerate(doc):
            out += slots(v, f"{where}[{i}]")
    elif isinstance(doc, str) and doc.startswith(SLOT):
        out.append((where or "/", doc))
    return out


def filled(v) -> bool:
    return not (isinstance(v, str) and v.startswith(SLOT))


def is_https(url) -> bool:
    """(Pure.) An https URL with a host, by its parsed parts (as learn/product_bundle.url_source), never by substring."""
    try:
        u = urllib.parse.urlsplit(str(url))
        return u.scheme == "https" and bool(u.hostname)
    except ValueError:
        return False


def is_file_url(url) -> bool:
    try:
        return urllib.parse.urlsplit(str(url)).scheme == "file"
    except ValueError:
        return False


def bad_rel(p) -> bool:
    """(Pure.) A path that is not a plain relative path under the data root."""
    if not isinstance(p, str) or not p or p.startswith("/") or "\\" in p:
        return True
    return any(part in ("", ".", "..") for part in p.split("/"))


def problems(m: dict) -> list:
    """(Pure.) What is wrong with the manifest's form, slots aside (a slotted value is not checked)."""
    out = []
    if m.get("schema") != "songfile-manifest-1":
        out.append(f"schema {m.get('schema')!r}")
    assets = {}
    for a in m.get("assets", []):
        name = a.get("name")
        if filled(name):
            if name in assets:
                out.append(f"asset {name}: listed twice")
            assets[name] = a
        if filled(name) and not (isinstance(name, str) and PLAIN_NAME.match(name)):
            out.append(f"asset {name!r}: not a plain file name")
        elif filled(name) and not str(name).endswith((".tar", ".tar.gz", ".tgz")):
            out.append(f"asset {name}: not a .tar or .tar.gz")
        if filled(a.get("url")) and not is_https(a.get("url")):
            out.append(f"asset {name}: url {a.get('url')!r} is not https")
        if filled(a.get("bytes")) and not (isinstance(a.get("bytes"), int) and a["bytes"] > 0):
            out.append(f"asset {name}: bytes {a.get('bytes')!r}")
        if filled(a.get("sha256")) and not HEX64.match(str(a.get("sha256"))):
            out.append(f"asset {name}: sha256 {a.get('sha256')!r}")
    env = m.get("environment", {})
    if bad_rel(env.get("path")):
        out.append(f"environment path {env.get('path')!r}: not a relative path under the data root")
    if not (isinstance(env.get("ready"), str) and PLAIN_NAME.match(env["ready"])):
        out.append(f"environment ready marker {env.get('ready')!r}: not a plain file name")
    if bad_rel(env.get("requirements")):
        out.append(f"environment lock {env.get('requirements')!r}: not a relative path in the plugin")
    seen = set()
    for f in m.get("files", []):
        p = f.get("path")
        if bad_rel(p):
            out.append(f"file {p!r}: not a relative path under the data root")
        if p in seen:
            out.append(f"file {p}: listed twice")
        seen.add(p)
        cls = f.get("class")
        if cls not in FILE_CLASSES:
            out.append(f"file {p}: class {cls!r}")
            continue
        if not f.get("licence"):
            out.append(f"file {p}: no licence")
        if cls in ("copy", "record") and filled(f.get("asset")) and f.get("asset") not in assets:
            out.append(f"file {p}: asset {f.get('asset')!r} is not listed")
        if cls == "upstream" and not is_https(f.get("url")):
            out.append(f"file {p}: upstream url {f.get('url')!r}")
        if cls == "setup" and f.get("how") not in HOWS:
            out.append(f"file {p}: setup step {f.get('how')!r}")
        if cls != "setup" or f.get("how") != "stock-plan":
            if filled(f.get("bytes")) and not (isinstance(f.get("bytes"), int) and f["bytes"] >= 0):
                out.append(f"file {p}: bytes {f.get('bytes')!r}")
            if filled(f.get("sha256")) and not HEX64.match(str(f.get("sha256"))):
                out.append(f"file {p}: sha256 {f.get('sha256')!r}")
        if not all(isinstance(h, str) and HEX64.match(h) for h in f.get("also_accepted", [])):
            out.append(f"file {p}: also_accepted {f.get('also_accepted')!r}")
    by_path = {f.get("path"): f for f in m.get("files", [])}
    for f in m.get("files", []):
        if f.get("class") == "setup" and f.get("how") == "menu-s" and f.get("from") not in by_path:
            out.append(f"file {f.get('path')}: made from {f.get('from')!r}, which no row lays down")
    stock = m.get("stock", {})
    for cls in ("clean", "crunch"):
        lst = stock.get(cls)
        if not filled(lst):
            continue
        if not isinstance(lst, list) or not lst:
            out.append(f"stock {cls}: not a list of sections")
            continue
        for s in lst:
            if not isinstance(s, dict) or not {"unit", "di", "path", "start_s"} <= set(s):
                out.append(f"stock {cls}: {s!r} lacks unit, di, path or start_s")
            elif s["path"] not in by_path or by_path[s["path"]].get("class") != "copy":
                out.append(f"stock {cls}: {s['path']} is not a file row of class copy")
    return out


def refusal(m: dict):
    """Why this manifest cannot be installed, or None."""
    bad = problems(m)
    if bad:
        return "the manifest is malformed:\n  " + "\n  ".join(bad)
    left = slots(m)
    if left:
        return (f"the manifest has {len(left)} unfilled slot(s); nothing can be installed until they are filled:\n  "
                + "\n  ".join(f"{w}: {t}" for w, t in left))
    return None


def asset_members(m: dict, name: str) -> dict:
    """{member name: file row} of one asset (a member's name is its path under the data root)."""
    return {f["path"]: f for f in m["files"] if f.get("class") in ("copy", "record") and f.get("asset") == name}


# --- this Mac ---------------------------------------------------------------------------------------------------------

def run_text(cmd, timeout=20):
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def system_name() -> str:
    return platform.system()


def apple_silicon() -> bool:
    """True on an Apple Silicon Mac, also from a translated (Rosetta) interpreter."""
    return platform.machine() == "arm64" or run_text(["/usr/sbin/sysctl", "-n", "hw.optional.arm64"]) == "1"


SWIFTC_IN = ("usr/bin/swiftc", "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc")   # command line tools; Xcode


def has_swiftc() -> bool:
    """A real swiftc in the selected developer directory. `/usr/bin/swiftc` is a stand-in on every Mac (it asks to
    install the tools when run), so neither `which` nor running it can tell; `xcode-select -p` fails without them."""
    d = run_text(["/usr/bin/xcode-select", "-p"])
    return bool(d) and any((pathlib.Path(d) / rel).exists() for rel in SWIFTC_IN)


def factory_present(m: dict) -> bool:
    return pathlib.Path(m["plugin"]["factory"]).is_dir()


def macos_version():
    v = platform.mac_ver()[0]
    return v or None


def plugin_version(m: dict):
    """(path, version) of the installed component, or (None, None)."""
    for d in m["plugin"]["component_dirs"]:
        comp = pathlib.Path(d).expanduser() / m["plugin"]["bundle"]
        info = comp / "Contents" / "Info.plist"
        if info.exists():
            try:
                with open(info, "rb") as f:
                    pl = plistlib.load(f)
            except (OSError, ValueError, plistlib.InvalidFileException):
                return str(comp), "unreadable"
            return str(comp), str(pl.get("CFBundleShortVersionString", "unknown"))
    return None, None


def python_version(py):
    """(major, minor, micro, machine, its own executable) of a CPython, or None. The executable is the interpreter's
    own `sys.executable`, so a launcher or shim (pyenv's) resolves to the CPython it runs."""
    out = run_text([str(py), "-c", "import sys, platform; v = sys.version_info; "
                                   "print(v[0], v[1], v[2], platform.machine(), sys.implementation.name); "
                                   "print(sys.executable)"])
    if not out:
        return None
    first, _, exe = out.partition("\n")
    parts = first.split()
    if len(parts) != 5 or parts[4] != "cpython":
        return None
    return int(parts[0]), int(parts[1]), int(parts[2]), parts[3], exe.strip() or str(py)


def python_candidates(home=None) -> list:
    home = pathlib.Path(home) if home else pathlib.Path.home()
    out = []
    w = shutil.which("python3.14")
    if w:
        out.append(w)
    for pat in PYTHON_PLACES:
        if pat.startswith("~/"):
            out += sorted((str(p) for p in home.glob(pat[2:])), reverse=True)
        else:
            out.append(pat)
    return out


def find_python(m: dict, given=None):
    """(path, "3.14.x") of a CPython at the manifest's version on arm64, or (None, why)."""
    want = tuple(int(x) for x in m["platform"]["python"].split("."))
    cands = [given] if given else python_candidates()
    seen = []
    for c in cands:
        if not c or not pathlib.Path(c).exists():
            continue
        v = python_version(c)
        if v and v[:2] == want and v[3] == m["platform"]["machine"]:
            return v[4], f"{v[0]}.{v[1]}.{v[2]}"
        seen.append(f"{c} ({'.'.join(map(str, v[:3])) + ' ' + v[3] if v else 'not CPython'})")
    if given:
        return None, f"--python {given} is not a CPython {m['platform']['python']} for {m['platform']['machine']}" + (
            f": {seen[0]}" if seen else ": not found")
    return None, (f"no CPython {m['platform']['python']} found (install one: Homebrew `brew install "
                  f"python@{m['platform']['python']}`, pyenv, uv or python.org; or pass --python)")


def ver_tuple(v) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


def support(m: dict, python=None, builder=True) -> list:
    """Why this Mac cannot run audio matching ([] when it can). Each check is a function here, stubbed in tests.
    `builder`: whether a CPython 3.14 to build the environment from is needed (plan, install, and status before the
    environment is ready); a ready install runs on its own environment and needs none."""
    reasons = []
    if system_name() != "Darwin":
        return [f"not macOS ({system_name()}): audio matching runs on Apple Silicon Macs only"]
    if not apple_silicon():
        reasons.append("an Intel Mac: torch 2.14 has no Intel macOS wheel; audio matching runs on Apple Silicon "
                       "only")
    mv = macos_version()
    if mv and ver_tuple(mv) < ver_tuple(m["platform"]["macos_min"]):
        reasons.append(f"macOS {mv}: the environment's torch wheel needs macOS {m['platform']['macos_min']} or later")
    comp, ver = plugin_version(m)
    if comp is None:
        reasons.append(f"{m['plugin']['name']} is not installed (looked for {m['plugin']['bundle']} in "
                       f"{' and '.join(m['plugin']['component_dirs'])})")
    elif ver != m["plugin"]["version"]:
        reasons.append(f"{m['plugin']['name']} {ver} is installed; audio matching is sealed on "
                       f"{m['plugin']['version']} (the render recipe refuses another version)")
    if comp is not None and not factory_present(m):
        reasons.append(f"{m['plugin']['name']}'s factory presets are missing ({m['plugin']['factory']})")
    if not has_swiftc():
        reasons.append("no swiftc: install the Xcode Command Line Tools (`xcode-select --install`; a large first "
                       "download) to build the render server")
    if builder:
        py, why = find_python(m, python)
        if py is None:
            reasons.append(why)
    return reasons


# --- what is installed ------------------------------------------------------------------------------------------------

def venv_dir(m, data) -> pathlib.Path:
    return pathlib.Path(data) / m["environment"]["path"]


def ready_path(m, data) -> pathlib.Path:
    return venv_dir(m, data) / m["environment"]["ready"]


def lock_path(m) -> pathlib.Path:
    return PLUGIN_ROOT / m["environment"]["requirements"]


def stock_plan_bytes(m, data) -> bytes:
    """(Pure but for `data`.) a1/plan.json as setup writes it: the stock list with this Mac's absolute paths."""
    stock = {}
    for cls in ("clean", "crunch"):
        stock[cls] = [{"unit": s["unit"], "di": s["di"], "cls": cls,
                       "di_path": str(pathlib.Path(data) / s["path"]), "start_s": s["start_s"]} for s in m["stock"][cls]]
    doc = {"phase": "songfile setup: the stock list only", "stock": stock}
    return (json.dumps(doc, indent=1) + "\n").encode()


def expected_sha(m, row, data):
    """The sha256 a laid-down file must have ([accepted, ...])."""
    if row.get("how") == "stock-plan":
        return [hashlib.sha256(stock_plan_bytes(m, data)).hexdigest()]
    return [row["sha256"], *row.get("also_accepted", [])]


def in_place(m, row, data) -> bool:
    """The row's path under the data root holds one of its accepted sha256s."""
    p = pathlib.Path(data) / row["path"]
    return p.exists() and file_sha(p) in expected_sha(m, row, data)


def missing(m, data) -> list:
    """What is not in place (by existence and size; `verify` re-hashes). Slotted rows count as missing."""
    out = []
    for f in m["files"]:
        p = pathlib.Path(data) / f["path"]
        if not p.exists():
            out.append(f["path"])
        elif isinstance(f.get("bytes"), int) and f.get("how") != "stock-plan" and not f.get("also_accepted") \
                and p.stat().st_size != f["bytes"]:
            out.append(f"{f['path']} (another size)")
    why = env_problem(m, data)
    if why:
        out.append(f"{m['environment']['path']} ({why})")
    return out


def env_problem(m, data):
    """Why the product environment is not ready (None when it is). Ready: the marker is written (model_preset.py's
    own test, `product_python`), its `bin/python` resolves to an executable (the environment links to the CPython it
    was built from, so removing that interpreter breaks it), and the marker's lock is the shipped lock."""
    rp = ready_path(m, data)
    if not rp.exists():
        return "not made, or not finished"
    vpy = venv_dir(m, data) / "bin" / "python"
    if not (vpy.exists() and os.access(str(vpy), os.X_OK)):
        return ("its python does not run: the CPython it was built from was removed or moved; run install again "
                "(it rebuilds from a CPython 3.14)")
    try:
        lock = json.loads(rp.read_text()).get("lock_sha256")
    except (OSError, ValueError, AttributeError):
        lock = None
    if lock != file_sha(lock_path(m)):
        return "made from another lock; run install again"
    return None


# --- downloads (sha256-checked, resumable) ----------------------------------------------------------------------------

def setup_dir(data) -> pathlib.Path:
    return pathlib.Path(data) / SETUP_DIR


def stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%S")


def move_aside(p, data, why) -> pathlib.Path:
    """Move `p` under <data>/songfile-setup/aside/ (never delete). -> its new path."""
    aside = setup_dir(data) / "aside"
    aside.mkdir(parents=True, exist_ok=True)
    dest = aside / f"{pathlib.Path(p).name}.{stamp()}.{why}"
    n = 1
    while dest.exists():
        dest = aside / f"{pathlib.Path(p).name}.{stamp()}.{why}.{n}"
        n += 1
    os.replace(str(p), str(dest))
    return dest


def source_url(base, name) -> str:
    """A file `name` under a source: an https base URL or a local folder (a staged bundle). No other scheme."""
    if is_https(base):
        return base.rstrip("/") + "/" + urllib.parse.quote(name)
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", base):
        raise SetupError(f"source {base!r}: https or a local folder only")
    return pathlib.Path(base).expanduser().resolve().joinpath(name).as_uri()


class HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to another https URL."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_https(newurl):
            raise SetupError(f"{req.full_url}: redirected to {newurl!r}, not https; refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def https_open(req, timeout=60):
    return urllib.request.build_opener(HttpsOnlyRedirects()).open(req, timeout=timeout)


def open_from(url, offset, opener=None):
    """A readable stream of `url` from byte `offset`. -> (stream, offset the stream starts at)."""
    if not (is_https(url) or is_file_url(url)):
        raise SetupError(f"{url}: https only")
    if is_file_url(url):
        f = open(urllib.request.url2pathname(urllib.parse.urlparse(url).path), "rb")
        f.seek(offset)
        return f, offset
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if offset:
        req.add_header("Range", f"bytes={offset}-")
    r = (opener or https_open)(req, timeout=60)
    status = getattr(r, "status", None) or r.getcode()
    if offset and status == 206:
        got = re.match(r"bytes (\d+)-", r.headers.get("Content-Range", "") or "")
        if got and int(got.group(1)) == offset:
            return r, offset
        said = r.headers.get("Content-Range")
        r.close()
        raise SetupError(f"{url}: the server resumed at another byte ({said!r})")
    return r, 0                      # a whole body (the server ignored the range, or none was asked)


def http_errors():
    import http.client

    return http.client.HTTPException


def fetch(url, dest, size, sha, data, opener=None, log=print) -> pathlib.Path:
    """`url` to `dest` through `dest`.part, resumed from what the part holds, then sha256-checked. A wrong hash moves
    the part aside and raises: nothing is put at `dest`. A `dest` already holding the hash is kept as it is."""
    dest = pathlib.Path(dest)
    if dest.exists():
        if file_sha(dest) == sha:
            return dest
        log(f"  {dest.name}: the downloaded copy has another hash; moved aside to "
            f"{move_aside(dest, data, 'bad-hash')}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    if have > size:
        log(f"  {part.name}: longer than the file; moved aside to {move_aside(part, data, 'too-long')}")
        have = 0
    if have < size:
        try:
            stream, start = open_from(url, have, opener)
            if start != have:
                log(f"  {dest.name}: the source does not resume; starting again")
            with stream, open(part, "r+b" if start else "wb") as out:
                out.seek(start)
                out.truncate()
                left = size - start + 1                  # at most one byte past the size: a longer file is refused
                while left > 0:
                    b = stream.read(min(CHUNK, left))
                    if not b:
                        break
                    out.write(b)
                    left -= len(b)
        except (urllib.error.URLError, OSError, http_errors()) as e:
            raise SetupError(f"{dest.name}: the download stopped ({getattr(e, 'reason', None) or e}); run install "
                             f"again: it resumes from the {part.stat().st_size if part.exists() else 0:,} bytes kept")
        log(f"  {dest.name}: {'resumed at ' + format(start, ',') + ' B, ' if start else ''}"
            f"{part.stat().st_size:,} of {size:,} B")
    got, n = file_sha(part), part.stat().st_size
    if n != size or got != sha:
        aside = move_aside(part, data, "bad-hash")
        raise SetupError(f"{dest.name}: {n:,} B with sha256 {got[:12]}, the manifest says {size:,} B and {sha[:12]}; "
                         f"moved aside to {aside}. Nothing from it was put in place; run install again to fetch it "
                         f"afresh.")
    os.replace(str(part), str(dest))
    return dest


# --- unpacking (B5's checks on the unpack side) -----------------------------------------------------------------------

def member_refusal(ti: tarfile.TarInfo, listed: dict):
    """(Pure.) Why a tar member may not be unpacked, or None."""
    name = ti.name
    if name.startswith("/") or (len(name) > 1 and name[1] == ":"):
        return f"{name!r}: an absolute path"
    if ".." in name.split("/") or "\\" in name:
        return f"{name!r}: a '..' or a backslash in its path"
    if ti.issym() or ti.islnk():
        return f"{name!r}: a link (to {ti.linkname!r})"
    if ti.isdir():
        return None
    if not ti.isfile():
        return f"{name!r}: not a regular file (type {ti.type!r})"
    if name not in listed:
        return f"{name!r}: not listed in the manifest"
    return None


def tar_mode(name) -> str:
    """(Pure.) The asset's read mode by its name: gzip or plain tar only (no compression guessed)."""
    if name.endswith((".tar.gz", ".tgz")):
        return "r:gz"
    if name.endswith(".tar"):
        return "r:"
    raise SetupError(f"{name}: not a .tar or .tar.gz asset")


def stage_asset(archive, m, name, stage, data, log=print) -> dict:
    """Unpack one asset into `stage`, member by member, checking each against the manifest (a member whose path under
    the data root already holds its sha256 is hashed and not written). Any refusal or a wrong member hash moves the
    stage aside and raises: nothing is placed. -> {path: staged file} (the members to place)."""
    listed = asset_members(m, name)
    stage = pathlib.Path(stage)
    if stage.exists():
        move_aside(stage, data, "old-stage")
    stage.mkdir(parents=True)
    staged, seen, bad = {}, set(), []
    try:
        with tarfile.open(archive, tar_mode(name)) as tf:
            for ti in tf:
                why = member_refusal(ti, listed)
                if why:
                    bad.append(why)
                    seen.add(ti.name)
                    continue
                if ti.isdir():
                    continue
                if ti.name in seen:
                    bad.append(f"{ti.name!r}: twice in the archive")
                    continue
                seen.add(ti.name)
                row = listed[ti.name]
                keep = not in_place(m, row, data)
                out = stage / ti.name
                h, n = hashlib.sha256(), 0
                with tf.extractfile(ti) as src:
                    dst = None
                    if keep:
                        out.parent.mkdir(parents=True, exist_ok=True)
                        dst = open(out, "wb")
                    try:
                        for b in iter(lambda: src.read(CHUNK), b""):
                            h.update(b)
                            n += len(b)
                            if dst:
                                dst.write(b)
                    finally:
                        if dst:
                            dst.close()
                if h.hexdigest() != row["sha256"] or n != row["bytes"]:
                    bad.append(f"{ti.name}: sha256 {h.hexdigest()[:12]}, {n:,} B; the manifest says "
                               f"{row['sha256'][:12]}, {row['bytes']:,} B")
                elif keep:
                    staged[ti.name] = out
    except (tarfile.TarError, OSError, EOFError) as e:
        bad.append(f"the archive is unreadable: {e}")
    bad += [f"{p}: listed in the manifest, not in the archive" for p in sorted(set(listed) - seen)]
    if bad:
        aside = move_aside(stage, data, "refused")
        raise SetupError(f"{name}: refused, nothing placed (what was unpacked is in {aside}):\n  " + "\n  ".join(bad))
    log(f"  {name}: {len(listed)} member(s) checked, {len(staged)} to place")
    return staged


def prune_empty(d) -> None:
    """Remove the empty folders under `d` and `d` itself if empty (files are never removed)."""
    d = pathlib.Path(d)
    if not d.is_dir():
        return
    for root, dirs, files in os.walk(d, topdown=False):
        if not os.listdir(root):
            os.rmdir(root)


# --- the plan ---------------------------------------------------------------------------------------------------------

def human(n) -> str:
    return f"{n:,} B" if isinstance(n, int) else str(n)


def lock_rows(m) -> list:
    """[(name, version)] of the lock's packages."""
    rows = []
    for line in lock_path(m).read_text().splitlines():
        mm = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s\\;]+)", line)
        if mm:
            rows.append((mm.group(1), mm.group(2)))
    return rows


def plan_text(m, data, source=None, upstream_source=None, python=None) -> str:
    """The list `install --accept` binds to: every file, its source, revision, size, sha256 and licence; the packages;
    the interpreter. Deterministic (no time, no free space)."""
    mbytes = json.dumps(m, sort_keys=True).encode()
    lines = [f"Audio matching setup plan ({m['schema']}, manifest sha256 {hashlib.sha256(mbytes).hexdigest()})",
             f"Data root: {data}",
             f"For: {m['plugin']['name']} {m['plugin']['version']}, Apple Silicon, macOS {m['platform']['macos_min']} "
             f"or later", ""]
    total = 0
    lines.append("Release assets (unpacked under the data root; each member sha256-checked):")
    for a in m["assets"]:
        url = a["url"] if not source or not filled(a["name"]) else source_url(source, a["name"])
        lines.append(f"  {a['name']}  {human(a['bytes'])}  sha256 {a['sha256']}")
        lines.append(f"    from {url}")
        if isinstance(a.get("bytes"), int):
            total += a["bytes"]
        for p, f in sorted(asset_members(m, a["name"]).items()):
            lines.append(f"    {p}  {human(f['bytes'])}  sha256 {f['sha256']}  [{f['class']}]  licence: {f['licence']}")
    lines += ["", "Fetched upstream:"]
    for f in m["files"]:
        if f["class"] == "upstream":
            url = f["url"] if not upstream_source else source_url(upstream_source, pathlib.PurePosixPath(f["path"]).name)
            lines.append(f"  {f['path']}  {human(f['bytes'])}  sha256 {f['sha256']}")
            lines.append(f"    from {url}" + (f" (revision {f['revision']})" if f.get("revision") else ""))
            lines.append(f"    licence: {f['licence']}")
            if isinstance(f.get("bytes"), int):
                total += f["bytes"]
    lines += ["", "Written on this Mac:"]
    for f in m["files"]:
        if f["class"] == "setup":
            src = {"menu-s": f"from your {m['plugin']['name']} factory presets ({m['plugin']['factory']}) and "
                             f"{f.get('from')}, checked to sha256 {f.get('sha256')}",
                   "stock-plan": "the stock list (below) with this Mac's paths"}[f["how"]]
            lines.append(f"  {f['path']}: {src}")
    lines.append("  stock list:")
    for cls in ("clean", "crunch"):
        st = m["stock"][cls]
        if filled(st):
            for s in st:
                lines.append(f"    {cls}: {s['path']} at {s['start_s']} s ({s['unit']}; {s['di']})")
        else:
            lines.append(f"    {cls}: {st}")
    env = m["environment"]
    rows = lock_rows(m)
    py, ver = find_python(m, python)
    lines += ["", f"Python environment: {env['path']} (made with {py or 'NO PYTHON: ' + str(ver)}"
                  + (f", CPython {ver})" if py else ")"),
              f"  {len(rows)} packages from PyPI, pip --require-hashes, about {human(env.get('wheel_bytes'))} of "
              f"wheels; lock {env['requirements']} sha256 {file_sha(lock_path(m))}:",
              "  " + ", ".join(f"{n}=={v}" for n, v in rows)]
    if isinstance(env.get("wheel_bytes"), int):
        total += env["wheel_bytes"]
    lines += ["", f"Download in all: about {total:,} B (slotted sizes not counted)"]
    return "\n".join(lines) + "\n"


def plan_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


# --- install ----------------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def install_lock(data):
    import fcntl

    d = setup_dir(data)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "install.lock", "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SetupError(f"another install is running (it holds {d / 'install.lock'})")
        yield


def conflicts(m, data, planned: dict) -> list:
    """Laid-down paths that exist with other content (never overwritten). `planned`: {path: [accepted sha256]}."""
    out = []
    for p, ok in sorted(planned.items()):
        q = pathlib.Path(data) / p
        if q.exists() and file_sha(q) not in ok:
            out.append(p)
    return out


def make_setup_files(m, data, staged: dict, stage) -> dict:
    """The files setup writes, made in `stage` and checked. -> {path: staged file}."""
    out = {}
    for f in m["files"]:
        if f["class"] != "setup":
            continue
        here = pathlib.Path(data) / f["path"]
        if here.exists() and file_sha(here) in expected_sha(m, f, data):
            continue                                  # in place already (under any accepted seal): kept as it is
        dest = pathlib.Path(stage) / f["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if f["how"] == "menu-s":
            table = staged.get(f["from"]) or pathlib.Path(data) / f["from"]
            write_menu_s(dest, table, m["plugin"]["factory"])
        else:
            dest.write_bytes(stock_plan_bytes(m, data))
        got = file_sha(dest)
        if got not in expected_sha(m, f, data):
            raise SetupError(f"{f['path']}: made with sha256 {got[:12]}, not the manifest's; nothing placed")
        out[f["path"]] = dest
    return out


def write_menu_s(out, table, factory):
    """learn/product_records.write_menu_s (standard library; review N4): the menu from the user's factory folder,
    written only if it hashes to the sealed pin, else D7."""
    sys.path.insert(0, str(PLUGIN_ROOT))
    from learn import product_records

    try:
        return product_records.write_menu_s(out, table, factory)
    except SystemExit as e:
        raise SetupError(f"menu-S.json: {e}")


def place(files: dict, data, log=print) -> int:
    """Move each staged file to its path under the data root (a file already holding its content stays)."""
    n = 0
    for p, src in sorted(files.items()):
        dest = pathlib.Path(data) / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        same = dest.exists() and file_sha(dest) == file_sha(src)
        os.replace(str(src), str(dest))       # the same bytes when `same`: nothing is left behind in the stage
        n += not same
    log(f"  {n} file(s) placed, {len(files) - n} already in place")
    return n


def make_venv(m, data, py, log=print) -> None:
    """The product environment from the hashed lock; its ready marker last (model_preset.py uses it only then)."""
    v = venv_dir(m, data)
    vpy = v / "bin" / "python"
    if v.exists() and not vpy.exists():
        raise SetupError(f"{v} exists and is not an environment; move it aside and run install again")
    if not vpy.exists():
        log(f"  making {v} with {py}")
        if subprocess.run([str(py), "-m", "venv", str(v)]).returncode != 0:
            raise SetupError(f"{py} -m venv {v} failed")
    have = python_version(vpy)
    want = tuple(int(x) for x in m["platform"]["python"].split("."))
    if not have or have[:2] != want:
        raise SetupError(f"{v} runs Python {have and '.'.join(map(str, have[:3]))}, not {m['platform']['python']}; "
                         f"move it aside and run install again")
    cmd = [str(vpy), "-m", "pip", "install", "--require-hashes", "--only-binary=:all:", "--no-deps",
           "--disable-pip-version-check", "--no-input", "-r", str(lock_path(m))]
    log("  " + " ".join(cmd))
    if subprocess.run(cmd).returncode != 0:
        raise SetupError("pip could not install the lock; fix the cause and run install again (it resumes)")
    rec = {"schema": READY_SCHEMA, "lock_sha256": file_sha(lock_path(m)),
           "python": ".".join(map(str, have[:3])), "base_python": str(py), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    tmp = ready_path(m, data).with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=1) + "\n")
    os.replace(str(tmp), str(ready_path(m, data)))


def install(m, data, accept, source=None, upstream_source=None, python=None, opener=None, log=print) -> dict:
    """Everything `plan` listed, in order: fetch and check, unpack and check, make setup's files, refuse on any
    conflict, place, then the environment. Each failure stops before placing that step's files."""
    why = refusal(m)
    if why:
        raise SetupError(why)
    text = plan_text(m, data, source, upstream_source, python)
    if accept != plan_hash(text):
        raise SetupError(f"--accept {accept!r} is not this plan's hash ({plan_hash(text)}): run `plan`, read the list, "
                         f"then pass its hash (a changed list, source or interpreter gives a new one)")
    reasons = support(m, python)
    if reasons:
        raise SetupError("this Mac cannot run audio matching:\n  " + "\n  ".join(reasons))
    py, _ = find_python(m, python)
    planned = {f["path"]: expected_sha(m, f, data) for f in m["files"]}
    bad = conflicts(m, data, planned)
    if bad:
        raise SetupError("these files exist with other content and setup never overwrites one; move them aside "
                         "and run install again (nothing was downloaded):\n  " + "\n  ".join(bad))
    t0 = time.time()
    with install_lock(data):
        sd = setup_dir(data)
        ready = ready_path(m, data)
        if ready.exists():                  # a reinstall: model_preset.py stops using the environment until it is done
            log(f"  {m['environment']['path']}: its ready marker moved aside to {move_aside(ready, data, 'reinstall')}")
        dl = sd / "downloads"
        log("Downloading (resumable; sha256-checked):")
        archives = {}
        for a in m["assets"]:
            url = source_url(source, a["name"]) if source else a["url"]
            archives[a["name"]] = fetch(url, dl / a["name"], a["bytes"], a["sha256"], data, opener, log)
        upstream = {}
        for f in m["files"]:
            if f["class"] != "upstream":
                continue
            dest = pathlib.Path(data) / f["path"]
            if dest.exists() and file_sha(dest) == f["sha256"]:
                continue
            name = pathlib.PurePosixPath(f["path"]).name
            url = source_url(upstream_source, name) if upstream_source else f["url"]
            upstream[f["path"]] = fetch(url, dl / name, f["bytes"], f["sha256"], data, opener, log)
        log("Unpacking:")
        staged = {}
        stage = sd / "staging"
        if stage.exists():
            move_aside(stage, data, "old-stage")
        for a in m["assets"]:
            staged.update(stage_asset(archives[a["name"]], m, a["name"], stage / "assets" / a["name"], data, log))
        made = make_setup_files(m, data, staged, stage / "setup")
        bad = conflicts(m, data, planned)
        if bad:
            raise SetupError("these files exist with other content and setup never overwrites one; move them aside "
                             "and run install again:\n  " + "\n  ".join(bad))
        log("Placing:")
        placed = place({**staged, **upstream, **made}, data, log)
        prune_empty(stage)
        log("Python environment:")
        make_venv(m, data, py, log)
        rec = {"schema": "songfile-install-1", "plan_hash": accept, "manifest_sha256": file_sha(MANIFEST)
               if MANIFEST.exists() else None, "placed": placed, "seconds": round(time.time() - t0, 1),
               "source": source, "upstream_source": upstream_source, "python": str(py),
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        (sd / "install.json").write_text(json.dumps(rec, indent=1) + "\n")
    log(f"Installed in {rec['seconds']:.0f} s. Next: songfile_setup.py verify")
    return rec


# --- verify -----------------------------------------------------------------------------------------------------------

IMPORTS = ("torch", "numpy", "scipy", "soundfile", "librosa", "numba", "einops", "rotary_embedding_torch", "beartype",
           "pyloudnorm", "yaml")


def canary_reading(c) -> tuple:
    """(Pure.) (ok, line) for a canary record (B2: no pin for this renderer is not drift)."""
    if not isinstance(c, dict) or c.get("error") or "render_sha256" not in c:
        return False, f"the canary did not render ({(c or {}).get('error', 'no record') if isinstance(c, dict) else c})"
    s = c.get("same_as_release")
    if s is True:
        return True, "the canary is the same as at release: this Mac renders bit-identically to the release's"
    if s is None:
        return True, ("no release pin for this renderer: the method is the same; presets are equal by the score, not "
                      "bit-identical (not drift)")
    return False, ("the plugin renders differently on this Mac than when audio matching was released (the canary differs "
                   "from the release's on the same renderer). The installed files are right, and checking or installing "
                   "them once more changes nothing: audio matching still runs, but its presets were tested on the "
                   "release's sound. Tell the user")


def verify(m, data, canary=True, log=print) -> dict:
    why = refusal(m)
    if why:
        raise SetupError(why)
    bad = []
    for f in m["files"]:
        p = pathlib.Path(data) / f["path"]
        if not p.exists():
            bad.append(f"{f['path']}: missing")
        elif file_sha(p) not in expected_sha(m, f, data):
            bad.append(f"{f['path']}: another sha256 ({file_sha(p)[:12]})")
    rp = ready_path(m, data)
    vpy = venv_dir(m, data) / "bin" / "python"
    if not rp.exists() or not vpy.exists():
        bad.append(f"{m['environment']['path']}: not made, or not finished")
    else:
        r = json.loads(rp.read_text())
        if r.get("lock_sha256") != file_sha(lock_path(m)):
            bad.append(f"{m['environment']['path']}: made from another lock; run install again")
        pins = dict((n.lower().replace("_", "-"), v) for n, v in lock_rows(m))
        out = run_text([str(vpy), "-c", "import importlib; mods = " + repr(IMPORTS) + "; [importlib.import_module(x) "
                        "for x in mods]; import numpy, scipy, torch; print(numpy.__version__, scipy.__version__, "
                        "torch.__version__)"], timeout=300)
        got = out.split() if out else []
        want = [pins.get("numpy"), pins.get("scipy"), pins.get("torch")]
        if got != want:
            bad.append(f"{m['environment']['path']}: numpy, scipy, torch {got or 'do not import'}, the lock {want}")
    for b in bad:
        log(f"  {b}")
    rec = {"schema": "songfile-verify-1", "problems": bad, "files_ok": not bad, "canary": None,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not bad and canary:
        out = setup_dir(data) / "verify-canary.json"
        if out.exists():
            move_aside(out, data, "old")
        cmd = [str(vpy), str(PLUGIN_ROOT / "scripts" / "route_canary.py"), "--out", str(out)]
        log("  " + " ".join(cmd))
        code = subprocess.run(cmd, cwd=PLUGIN_ROOT).returncode
        c = json.loads(out.read_text()) if out.exists() else {"error": f"exit {code}"}
        ok, line = canary_reading(c)
        rec["canary"] = {"record": c, "line": line}
        log(f"Canary: {line}")
        if not ok:
            bad.append(line)
    rec["ok"] = not bad
    setup_dir(data).mkdir(parents=True, exist_ok=True)
    (setup_dir(data) / "verify.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


# --- the command line -------------------------------------------------------------------------------------------------

def requirements(m) -> str:
    """The one line `status` prints: what audio matching needs on a Mac."""
    return (f"Audio matching needs: Apple Silicon, macOS {m['platform']['macos_min']} or later, {m['plugin']['name']} "
            f"{m['plugin']['version']} exactly, the Xcode Command Line Tools (`xcode-select --install`; swiftc builds "
            f"the render server), and CPython {m['platform']['python']}: setup builds the environment from it, and the "
            f"environment links to it, so keep it installed (it need not be on PATH)")


def status(m, data, python=None) -> dict:
    """A ready install (every file in place; the environment's marker written, its python running, its lock the
    shipped one: `env_problem`) need not find the builder CPython on PATH (U5's status-after under env -i); the
    environment still links to it, and a removed builder shows as a python that does not run, so not ready, and the
    builder is a reason again."""
    miss = missing(m, data)
    left = slots(m)
    ready = not miss and not left
    reasons = support(m, python, builder=not ready)
    return {"supported": not reasons, "reasons": reasons, "installed": ready, "missing": miss,
            "unfilled_slots": len(left), "data_root": str(data),
            "code": EXIT_UNSUPPORTED if reasons else (EXIT_READY if ready else EXIT_NOT_SET_UP)}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=pathlib.Path, default=DATA, help="the data root (default ~/ndsp-presets)")
    ap.add_argument("--manifest", type=pathlib.Path, default=MANIFEST, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status", help="can this Mac run audio matching, and is it set up?")
    s.add_argument("--json", action="store_true")
    s.add_argument("--python", help="the CPython 3.14 to build the environment from")
    for name in ("plan", "install"):
        p = sub.add_parser(name)
        p.add_argument("--source", help="where the release assets are: a folder or a URL (default: the release)")
        p.add_argument("--upstream-source", help="where the upstream files are, by file name (default: upstream)")
        p.add_argument("--python", help="the CPython 3.14 to build the environment from (default: found)")
        if name == "install":
            p.add_argument("--accept", required=True, help="the hash `plan` printed for the list you read")
    v = sub.add_parser("verify")
    v.add_argument("--no-canary", action="store_true", help="skip the 2-render canary")
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    data = a.data_dir.expanduser().resolve()
    m = load_manifest(a.manifest)
    try:
        if a.cmd == "status":
            st = status(m, data, a.python)
            if a.json:
                print(json.dumps(st, indent=1))
            else:
                print(requirements(m))
                print("Supported: " + ("yes" if st["supported"] else "no"))
                for r in st["reasons"]:
                    print(f"  - {r}")
                print("Set up: " + ("yes" if st["installed"] else f"no ({len(st['missing'])} missing)"))
                if st["unfilled_slots"]:
                    print(f"  the manifest has {st['unfilled_slots']} unfilled slot(s): not installable yet")
            return st["code"]
        if a.cmd == "plan":
            text = plan_text(m, data, a.source, a.upstream_source, a.python)
            print(text, end="")
            why = refusal(m)
            if why:
                print(f"\nNot installable: {why}")
                return 1
            cmd = ["python3", str(pathlib.Path(__file__).resolve()), "install", "--accept", plan_hash(text)]
            for flag, v in (("--source", a.source), ("--upstream-source", a.upstream_source), ("--python", a.python)):
                if v:
                    cmd += [flag, v]
            print(f"\nPlan hash: {plan_hash(text)}\nTo install exactly this list: {' '.join(shlex.quote(c) for c in cmd)}")
            return 0
        if a.cmd == "install":
            install(m, data, a.accept, a.source, a.upstream_source, a.python)
            return 0
        if a.cmd == "verify":
            rec = verify(m, data, canary=not a.no_canary)
            print("Verified." if rec["ok"] else "The files are verified; the canary is not." if rec["files_ok"] else
                  f"Not verified: {len(rec['problems'])} problem(s).")
            return 0 if rec["ok"] else 1
    except SetupError as e:
        print(f"songfile_setup: {e}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
