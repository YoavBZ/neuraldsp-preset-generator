"""The any-Mac plan's U2 (2026-12-09; ledger `board` `phase_product_anymac_bundle`): the bundle, its manifest, its
privacy scan and the training sources of the nets it holds. Zero renders.

    $MAIN -m learn.product_bundle build [--data-dir D]        # stage songfile-data-1 privately, scan it, write the tar
    $MAIN -m learn.product_bundle coverage [--data-dir D]     # every U0 read: in the manifest, the plugin or the system
    $MAIN -m learn.product_bundle sources [--data-dir D]      # the training sources of C' and the settings model (D6)
    $MAIN -m learn.product_bundle stock [--data-dir D]        # the stock asset's members: refuses until adopted
    $MAIN -m learn.product_bundle declaration                 # the ledger row, printed

What another Mac gets (`MEMBERS`, each at its data-root path, so `learn/` needs no path change):
- byte-equal copies: X-LANCE's manifest and the code subset the separator imports (U0's trace) with its LICENSE, the
  adopted model record, the settings model's two runs (records and weights), C' fold 2, the average spectrum;
- U1's sealed records: the trained union, the mic lists, the menu's override table, and the portable recipe laid
  down as `recipe-x.json`;
- one declared change: `model-input-lufs.json` with each stored answers.json path removed from `sources` (the U1 code
  review's note 2: 74 home paths, never read; `product_path.resolve_input_lufs` reads the schema, the key and `lufs`).
  This Mac's live file is not touched: `board.MODEL_INPUT_LUFS`' sha256 belongs to brd-model's runner and to the
  stock swap's `stock_now`, not to the product path. The bundle's copy has its own pin (`INPUT_LUFS_PORTABLE`).
Fetched upstream by setup, never in our asset: `gtr_mss.pth` at its pinned Hugging Face revision (D10). Written by
setup: `menu-S.json` (`product_records.write_menu_s`, B3) and `a1/plan.json` (the stock list). Replaced by U1's
records: the hold's C2 sources, GOAT's mic-list sources and set3's `_tools`. Made at run time: the render slots.

The stock DIs and the s-table sit in their own asset (`STOCK_ASSET`, `STOCK_SLOT`), which stages only once the
ledger holds the stock swap's adoption (`product_stock.KEY_ADOPTED`). The swap's audited outcome chose open-r (D2 (c)):
its four CC BY 4.0 riffs at `stock-open/` and its s-table (`STOCK_MEMBERS`, each pinned in `STOCK_PINS`), the same
bytes S5 writes on this Mac. The stock asset's own pin (`STOCK_ASSET_PIN`) and the manifest's (`MANIFEST_PIN`, the
adopted form) are computed from the set's sealed files (`stock_from_set`), so the adoption moves neither; before it,
`build` stages songfile-data-1 alone and reports the manifest unpinned. songfile-data-1 (`ASSET_PIN`) is unchanged.

`build` writes everything under <data>/product-bundle/ (private), checks every pin it knows (U1's records, C' fold 2,
the average, the settings model's weights, the portable input level), scans each member (B5: text, the .pt zip
internals, .npy headers; home paths, the account name, the private title lists, band names outside the attribution
list with the factory preset names of the menu table whitelisted (the U1 code review's note 3), audio anywhere), writes
a deterministic tar (uid and gid 0, no user or group names, mtime 0, gzip without a file name and with mtime 0) and the
manifest (path, bytes, sha256, kind, licence). Nothing is published from here (`PUBLISH`): the release is the
product session's, after the starved run's audited outcome and the user's D9. Standard library at import.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import pathlib
import re
import sys
import tarfile

from learn import product_records as PRC
from learn import product_stock as PS

KEY = "phase_product_anymac_bundle"
SCHEMA = {k: f"product-anymac-{k}-1" for k in ("manifest", "scan", "coverage", "sources", "stock")}
ASSET = "songfile-data-1"
STOCK_ASSET = "songfile-stock-di-1"
STAGE_DIR = "product-bundle"             # under the data root: private, never in git, never published from here
PUBLISH = False
STOCK_ADOPTED_KEY = PS.KEY_ADOPTED                 # the stock swap's adoption (its own key, not named here)
PF = PRC.PF
XL = "tools/xlance"

# --- the members ---------------------------------------------------------------------------------------------------------

# X-LANCE's code: the files U0's trace saw the separator import (both songs), its LICENSE and its system card. The rest
# of the repository (training, data lists, discriminators, .git) is not needed and not shipped (B5).
XLANCE_CODE = ("LICENSE", "system_card.md", "inference.py", "configs/gtr_mss.yaml",
               "models/__init__.py", "models/MelRNN.py", "models/MelRoFormer.py", "models/UFormer.py", "models/UNet.py",
               "models/bs_roformer/__init__.py", "models/bs_roformer/attend.py", "models/bs_roformer/attend_sage.py",
               "models/bs_roformer/bs_roformer.py", "models/bs_roformer/mel_band_roformer.py",
               "modules/__init__.py", "modules/spectral_ops.py", "modules/generator/__init__.py",
               "modules/generator/ConvNeXt2DBlock.py", "modules/generator/RNNBlock.py",
               "modules/generator/RoFormerBlock.py")
RUN_FILES = tuple(f"{PF}/runs/C3r-all-{seed}{x}" for seed in (20261042, 20261043) for x in (".json", "-final.pt"))
INPUT_LUFS = f"{PF}/model-input-lufs.json"
RECIPE_X = "learn/pretrain-set/recipe-x.json"
AVERAGE = "learn/direc/cache/average-fold2.npy"
CPRIME = "learn/direc-sep/models-ctl-f2/fold2.pt"
ADOPTED = f"{PF}/adopted-model.json"

# (path in the asset and on the user's Mac, path read on this Mac (None: the same), kind, licence id, the change)
MEMBERS = (
    (f"{XL}/manifest.json", None, "byte_equal", "xlance-code", None),
    *((f"{XL}/code/{f}", None, "byte_equal", "xlance-code", None) for f in XLANCE_CODE),
    (ADOPTED, None, "byte_equal", "ours-record", None),
    *((f, None, "byte_equal", "ours-net" if f.endswith(".pt") else "ours-record", None) for f in RUN_FILES),
    (INPUT_LUFS, None, "changed", "ours-record",
     "sources: each stored answers.json path removed, its sha256 and model_lufs kept (strip_input_lufs)"),
    (PRC.TRAINED_UNION, None, "record", "ours-record", None),
    (PRC.MIC_LISTS, None, "record", "ours-record", None),
    (PRC.MENU_TABLE, None, "record", "ours-record", "no factory value: switches, zeros and two booleans (B3)"),
    (RECIPE_X, PRC.RECIPE_PORTABLE, "record", "ours-record",
     "U1's portable recipe (the average's path relative) laid down as recipe-x.json"),
    (AVERAGE, None, "byte_equal", "ours-average", None),
    (CPRIME, None, "byte_equal", "ours-net", None),
)
MEMBER_PATHS = tuple(m[0] for m in MEMBERS)

# The bundle's own pins, beside U1's (`PRC.PINS`) and the board's (`board_rebuild.NETS`, `AVERAGE_SHA`).
INPUT_LUFS_PORTABLE = "17dd216bdff0c7bfc6ba14c324f6ad15cf965490cc6503a5ece6fd718eb304c4"
MANIFEST_PIN = "6bacc88a84e96f05250a9d6f86d23f820a95dc4a99c5d0576e293dc8f31e8a5a"   # the adopted form; the nets CC BY-NC 4.0 (2026-12-12)
ASSET_PIN = "618ab5fcb4191b0d27853a7dbcf606027d2ebe5fa97410c30239f58b7686079f"
STOCK_ASSET_PIN = "2b579b38a0ddc5277e4b9e7e4a5dece8d0b462212ef4d64b790ebd571b62485d"

GTR_MSS = {"path": f"{XL}/weights/gtr_mss.pth", "hf_repo": "chenxie95/xlance-msr-ckpt",
           "hf_revision": "c275b1fda995b98fc061ce571327f91b2ca666a2",
           "url": "https://huggingface.co/chenxie95/xlance-msr-ckpt/resolve/c275b1fda995b98fc061ce571327f91b2ca666a2/"
                  "gtr_mss.pth",
           "sha256": "813a92bd210e1fc7412d658c777e3676b4991e33499437ea2f830d7b58af2684", "bytes": 204409973,
           "licence": "xlance-weights"}
SETUP_WRITES = (
    (PRC.MENU_S, "product_records.write_menu_s on the menu table and the user's own X factory folder (B3); written "
                 "only when its bytes hash to the pin, else D7"),
    (f"{PF}/a1/plan.json", "the stock list from the stock asset (STOCK_SLOT), each DI path under the user's data root"),
)
STOCK_SLOT = {"asset": STOCK_ASSET, "refuses_until": STOCK_ADOPTED_KEY,
              "rows": (f"{PF}/captures2/sections/", f"{PF}/{PS.STOCK_DIR}/", f"{PF}/ls/s-table.json",
                       f"{PF}/a1/plan.json"),
              "what": "the class's stock DI sections, the s-table and the stock list (a1/plan.json's `stock`), as "
                      "the stock swap adopts them (D2 (c): open-licence DIs); captures2/sections/ is where U0's "
                      "traces read the Cambridge sections before the swap"}
# The stock asset: open-r, the set the stock swap's audited outcome adopts (`product_stock.KEY_OUTCOME`): (path in
# the asset and on the user's Mac, the set's sealed file it equals, kind, licence id). The riffs are the plugin's own
# samples/riffs/ files, byte-equal; the s-table is the set's sealed table (`_answers`' s_tables_sha256).
STOCK_SET = "open-r"
STOCK_MEMBERS = (
    (f"{PF}/{PS.STOCK_DIR}/chords.flac", "sets/open-r/clean-0.flac", "byte_equal", "cc-by-egfxset"),
    (f"{PF}/{PS.STOCK_DIR}/line-mid.flac", "sets/open-r/clean-1.flac", "byte_equal", "cc-by-guitar-techs"),
    (f"{PF}/{PS.STOCK_DIR}/line.flac", "sets/open-r/crunch-0.flac", "byte_equal", "cc-by-guitar-techs"),
    (f"{PF}/{PS.STOCK_DIR}/chords-high.flac", "sets/open-r/crunch-1.flac", "byte_equal", "cc-by-guitar-techs"),
    (f"{PF}/ls/s-table.json", "work/open-r/s-table.json", "record", "ours-record"),
)
STOCK_PINS = {
    f"{PF}/{PS.STOCK_DIR}/chords.flac": "e51ba2a4b921558c4a0f70b2a1f10c4610af960a926567eac5ba6c5f1fd09f56",
    f"{PF}/{PS.STOCK_DIR}/line-mid.flac": "5bca695a5319c1c4fb487f34fde25ec4a489b27756b5669ec4dbef663f4879bf",
    f"{PF}/{PS.STOCK_DIR}/line.flac": "f010268002249e198e2eedc6d74b67b64ddc01548ccfecbcc6f2f88c63cf0e8a",
    f"{PF}/{PS.STOCK_DIR}/chords-high.flac": "29e03e216661dd9186e2852266fd9766056aa0b65c8673a5b133b843a1df9517",
    f"{PF}/ls/s-table.json": "9c2f09135cde652bf0184135b56cd61d2d805dbbaf2204634fcb306a4fe73e71",
}
REPLACED = (
    (f"{PF}/c2/", PRC.TRAINED_UNION), (f"{PF}/goat/search-c2/", PRC.TRAINED_UNION),
    (f"{PF}/real/search-c2/", PRC.TRAINED_UNION),
    (f"{PF}/goat/units.json", PRC.MIC_LISTS), (f"{PF}/goat/ear.json", PRC.MIC_LISTS),
    (f"{PF}/goat/heavy", PRC.MIC_LISTS), (f"{PF}/goat/lags/", PRC.MIC_LISTS), (f"{PF}/goat/search/", PRC.MIC_LISTS),
    ("references/datasets-set3/_tools/", PRC.MIC_LISTS),
)
RUN_TIME = ("learn/render-slots/",)

# Where a traced read outside the data root comes from on another Mac (U0's classes).
NOT_BUNDLED = {
    "trace": "the trace's own files",
    "work": "the run's own work folder",
    "input": "the user's song",
    "environment": "the product environment (PyPI, the lock with hashes; B6)",
    "cache": "bytecode and the Swift build cache, made at run time",
    "plugin_tracked": "the plugin tree (a GitHub install)",
    "temp": "made at run time",
    "system": "macOS, the developer tools, the user's own Morgan Amps Suite X and its factory folder",
}
STOP_CLASSES = ("unclassed", "plugin_untracked", "not_portable")   # a read here stops the bundle (U0 review carry-over)

LICENCES = {
    "xlance-code": "MIT (LICENSE, (c) 2025 Yongyi Zang): ModistAndrew/xlance-msr at 7f55df1f84b1, a subset",
    "xlance-weights": "the model card's metadata says MIT; fine-tuned from BS-RoFormer-SW (no licence stated; "
                      "accepted 2026-10-20); trained on MoisesDB and RawStems (its system card); fetched upstream "
                      "by setup, never re-hosted here (D10)",
    "ours-record": "this project's own records (MIT): names, numbers and hashes",
    "ours-average": "this project's own: a smoothed average spectrum of C' fold 2's training DIs, not audio (MIT)",
    "ours-net": "CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/), neuraldsp-preset-generator; trained "
                "for educational, non-commercial use on non-commercial sources; takedown on request",   # the user, 2026-12-12
    "cc-by-guitar-techs": "CC BY 4.0: Guitar-TECHS (Pedroza Villalobos, Taheri, Abreu, Corey and Roman; Zenodo record "
                          "14963133); P1 direct-input excerpts cut, joined, faded and level-adjusted (samples/riffs/"
                          "riffs.json; NOTICE.md)",
    "cc-by-egfxset": "CC BY 4.0: EGFxSet (Pedroza, Meza and Roman; Zenodo record 7044411); Clean-set single notes "
                     "retuned, denoised above 3 kHz, faded and assembled into chords (samples/riffs/riffs.json; "
                     "NOTICE.md)",
}
# The ledger row `phase_product_anymac_bundle` was sealed with D6's earlier net wording and the manifest it gave; the
# user relicensed the nets CC BY-NC 4.0 on 2026-12-12 (LICENCES above, MANIFEST_PIN). The sealed row keeps its own.
LICENCES_SEALED = {**LICENCES, "ours-net": "Ours; trained for educational, non-commercial use on non-commercial sources; "
                                           "for non-commercial use only; takedown on request"}
MANIFEST_PIN_SEALED = "f03bc271f99ad0b91bc32a62c19ca1008bab037ddd424cd28d93ccc4fd49849c"
# The training sources' terms, as recorded on this Mac (catalogs, the docs' licence tables, the user's approvals).
SOURCES = {
    "plugin": "Neural DSP Morgan Amps Suite, this project's licensed copy: renders only, no plugin audio or code",
    "cambridge-mt": "Cambridge-MT 'Mixing Secrets' multitrack library: educational use; no commercial use without "
                    "the copyright holders' express permission (each session's Readme); cambridge-mt.com/ms/mtk",
    "telefunken-lftl": "TELEFUNKEN Live From The Lab: home-studio and educational use, no commercial use; attribution "
                       "'All audio files have been engineered and recorded by TELEFUNKEN Elektroakustik and are "
                       "presented for educational and demonstrational purposes only.'",
    "guitar-techs": "Guitar-TECHS (Zenodo 14963133), CC BY 4.0",
    "egfxset": "EGFxSet (Zenodo 7044411), CC BY 4.0",
    "medleydb": "MedleyDB, CC BY-NC-SA (the docs' licence table)",
    "goat": "GOAT, CC BY-NC, access granted on request",
    "tone3000": "TONE3000 captures, each by its creator: downloaded on the user's approval (2026-11-01); the user's "
                "green light to train on them and ship the trained model (2026-11-07; no session has seen its "
                "wording); the site's Terms (2025-03-12) apply",
    "tonetwist": "ToneTwist AFx (Zenodo), CC BY-NC 4.0",
}
AUDIO_EXT = (".wav", ".flac", ".mp3", ".m4a", ".aif", ".aiff", ".ogg", ".opus")
AUDIO_MAGIC = (b"RIFF", b"fLaC", b"ID3", b"OggS", b"FORM")
TEXT_EXT = (".json", ".py", ".yaml", ".yml", ".md", ".txt", "LICENSE")


def data_root(data=None) -> pathlib.Path:
    return PRC.data_root(data)


def stage_root(data=None) -> pathlib.Path:
    return data_root(data) / STAGE_DIR


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canon(obj) -> bytes:
    """The manifest's bytes: sorted keys, indent 1, a trailing newline (pinned)."""
    return (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


# --- the declared change ----------------------------------------------------------------------------------------------------

def strip_input_lufs(raw: bytes) -> bytes:
    """(Pure.) The input level's record with each `sources` entry's `answers` path removed (sha256 and model_lufs kept),
    serialised as the live file is (indent 1, no trailing newline). Every other field unchanged."""
    doc = json.loads(raw)
    doc["sources"] = [{k: s[k] for k in s if k != "answers"} for s in doc["sources"]]
    return json.dumps(doc, indent=1).encode()


# --- reading the members ----------------------------------------------------------------------------------------------------

def member_bytes(row, data=None) -> bytes:
    """One member's bytes as staged (the declared change applied)."""
    path, src, kind, _, _ = row
    raw = (data_root(data) / (src or path)).read_bytes()
    return strip_input_lufs(raw) if path == INPUT_LUFS else raw


def pin_problems(staged: dict) -> list:
    """Every pin this module knows, against the staged bytes ({path: bytes}). -> [problem]."""
    from learn import board_rebuild as RB

    want = {PRC.TRAINED_UNION: PRC.PINS["trained_union"], PRC.MIC_LISTS: PRC.PINS["mic_lists"],
            PRC.MENU_TABLE: PRC.PINS["menu_table"], RECIPE_X: PRC.PINS["recipe_portable"],
            CPRIME: RB.NETS[2], AVERAGE: RB.AVERAGE_SHA, INPUT_LUFS: INPUT_LUFS_PORTABLE}
    adopted = json.loads(staged[ADOPTED])
    for seed, h in adopted["model"]["sha256"].items():
        want[f"{PF}/runs/{adopted['model']['base']}-{seed}-final.pt"] = h["final"]
    xl = json.loads(staged[f"{XL}/manifest.json"])
    w = next(f for f in xl["weights"] if f["name"] == "gtr_mss.pth")
    out = [f"{p}: sha256 {sha(staged[p])[:12]} is not the pin {h[:12]}" for p, h in sorted(want.items())
           if p not in staged or sha(staged[p]) != h]
    if (w["sha256"], w["size_bytes"], w["hf_revision"]) != (GTR_MSS["sha256"], GTR_MSS["bytes"], GTR_MSS["hf_revision"]):
        out.append("X-LANCE's manifest does not name the pinned gtr_mss.pth")
    runs = {f"{PF}/runs/{r}{x}" for r in adopted["model"]["runs"] for x in (".json", "-final.pt")}
    if runs != set(RUN_FILES):
        out.append(f"the adopted model's runs are not RUN_FILES: {sorted(runs ^ set(RUN_FILES))}")
    return out


# --- where each read comes from (U0's coverage) ------------------------------------------------------------------------------

def disposition(rel, exists=True):
    """(Pure.) How a data-root path gets to another Mac: (kind, note), or None (it does not: the bundle stops)."""
    rel = str(rel)
    if rel in MEMBER_PATHS:
        return "member", dict((m[0], m[2]) for m in MEMBERS)[rel]
    if rel == GTR_MSS["path"]:
        return "fetched", GTR_MSS["url"]
    for p, how in SETUP_WRITES:
        if rel == p:
            return "setup", how
    for p in STOCK_SLOT["rows"]:
        if rel == p.rstrip("/") or rel.startswith(p):
            return "stock_slot", STOCK_SLOT["asset"]
    for p, rec in REPLACED:
        if rel == p.rstrip("/") or rel.startswith(p):
            return "replaced", rec
    for p in RUN_TIME:
        if rel == p.rstrip("/") or rel.startswith(p):
            return "run_time", "made at run time"
    if any(m.startswith(rel.rstrip("/") + "/") for m in MEMBER_PATHS):
        return "member_dir", "a folder holding members (listed)"
    if not exists and any(rel.startswith(m.rsplit("/", 1)[0] + "/") for m in MEMBER_PATHS):
        return "absent_probe", "a name probed that exists nowhere (absent on this Mac too)"
    return None


def coverage(report) -> dict:
    """(Pure.) U2's acceptance on one U0 report: every read is in the manifest (a data-root path with a disposition),
    the plugin or the system's classes; a read classed unclassed, plugin_untracked or not_portable stops, as does a
    data-root read with no disposition. -> {by_class, data_root (by disposition), stops}."""
    by_class, by_disp, stops = {}, {}, []
    for r in report["paths"]:
        if "r" not in r["modes"]:
            continue
        c = r["class"]
        by_class[c] = by_class.get(c, 0) + 1
        if c in STOP_CLASSES:
            stops.append({"path_class": c, "why": f"a read classed {c}"})
        elif c == "data_root":
            d = disposition(r["rel"], r.get("exists", True) is not False or r.get("source") is not None)
            if d is None:
                stops.append({"rel": r["rel"], "why": "a data-root read with no bundle disposition"})
            else:
                by_disp[d[0]] = by_disp.get(d[0], 0) + 1
        elif c not in NOT_BUNDLED:
            stops.append({"path_class": c, "why": "a class with no source on another Mac"})
    return {"schema": SCHEMA["coverage"], "by_class": dict(sorted(by_class.items())),
            "data_root": dict(sorted(by_disp.items())), "stops": stops}


# --- the scan (B5) ------------------------------------------------------------------------------------------------------------

class ScanWords:
    """What the scan looks for. home and account: this Mac's (never written to git); words: the private title lists;
    bands_known: every band name in this Mac's dataset records; bands_ok: the attribution list (the training sources);
    whitelist: phrases removed before matching (the menu table's factory preset names)."""

    def __init__(self, home="", account="", words=(), bands_known=(), bands_ok=(), whitelist=()):
        self.home = str(home)
        self.account = str(account)
        self.words = tuple(w for w in words if w and len(w) >= 3)
        ok = {b.lower() for b in bands_ok}
        self.bands = tuple(b for b in bands_known if b and len(b) >= 3 and b.lower() not in ok)
        self.whitelist = tuple(sorted((w for w in whitelist if w), key=len, reverse=True))

    def for_member(self, path):
        """The words for one member: the whitelist applies to the menu table only, where the factory names are (the
        PR #699 review's item 4); every other member is scanned with none."""
        if str(path) == PRC.MENU_TABLE:
            return self
        out = ScanWords.__new__(ScanWords)
        out.__dict__.update(self.__dict__, whitelist=())
        return out


def text_hits(text: str, sw: ScanWords) -> list:
    """(Pure.) The scan's hits in one text: home paths, the account name, Downloads, a private title or artist, a band
    outside the attribution list (case-insensitive). The whitelist (factory preset names) is removed for the band check
    only: a home path or a private word inside a whitelisted phrase is still a hit."""
    low = text.lower()
    hits = set()
    if "/users/" in low:
        hits.add("home path (/Users/)")
    if sw.home and sw.home.lower() in low:
        hits.add("this Mac's home folder")
    if sw.account and len(sw.account) >= 3 and sw.account.lower() in low:
        hits.add("the account name")
    if "/downloads/" in low:
        hits.add("a Downloads path")
    hits |= {f"private word: {w}" for w in sw.words if w.lower() in low}
    for w in sw.whitelist:
        low = low.replace(w.lower(), " ")
    hits |= {f"band outside the attribution list: {b}" for b in sw.bands
             if re.search(r"(?<![a-z0-9])" + re.escape(b.lower()) + r"(?![a-z0-9])", low)}
    return sorted(hits)


def bytes_hits(b: bytes, sw: ScanWords) -> list:
    """(Pure.) For binary payloads (tensor storage, array data): only home paths and the account name, as bytes."""
    hits = set()
    if b"/Users/" in b:
        hits.add("home path (/Users/)")
    if sw.home and sw.home.encode() in b:
        hits.add("this Mac's home folder")
    if sw.account and len(sw.account) >= 3 and sw.account.encode() in b:
        hits.add("the account name")
    return sorted(hits)


def is_audio(name: str, b: bytes) -> bool:
    return name.lower().endswith(AUDIO_EXT) or any(b.startswith(m) for m in AUDIO_MAGIC)


def scan_member(name: str, b: bytes, sw: ScanWords) -> dict:
    """(Pure.) One member: {kind, hits, audio}. A .pt (a zip): every member name, the pickle and the small parts as
    text, the tensor storages as bytes; an .npy: its header as text, the rest as bytes; text as text; anything else as
    bytes."""
    import zipfile

    hits = set()
    if name.endswith(".pt") and b[:2] == b"PK":
        kind = "zip"
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for i in z.infolist():
                hits |= set(text_hits(i.filename, sw))
                part = z.read(i)
                small = i.filename.endswith(".pkl") or "/data/" not in i.filename or len(part) < 4096
                hits |= set(text_hits(part.decode("latin-1"), sw) if small else bytes_hits(part, sw))
                if is_audio(i.filename, part):
                    hits.add("audio inside the zip")
    elif name.endswith(".npy"):
        kind = "npy"
        n = 10 + int.from_bytes(b[8:10], "little") if b[:6] == b"\x93NUMPY" else 128
        hits |= set(text_hits(b[:n].decode("latin-1"), sw)) | set(bytes_hits(b, sw))
    elif name.endswith(TEXT_EXT):
        kind = "text"
        try:
            hits |= set(text_hits(b.decode("utf-8"), sw))
        except UnicodeDecodeError:
            kind = "binary"
            hits |= set(bytes_hits(b, sw))
    else:
        kind = "binary"
        hits |= set(bytes_hits(b, sw))
    return {"kind": kind, "hits": sorted(hits), "audio": is_audio(name, b)}


def tar_problems(tar_bytes: bytes, sw: ScanWords) -> list:
    """(Pure.) B5 on the written tar.gz: gzip with no file name and mtime 0; each tar header uid and gid 0, empty user
    and group names, mtime 0, mode 0644, a regular file; no name with a home path or the account name."""
    out = []
    if tar_bytes[:2] != b"\x1f\x8b":
        return ["not a gzip file"]
    if tar_bytes[3] & 0x08:
        out.append("gzip header holds a file name")
    if tar_bytes[4:8] != b"\0\0\0\0":
        out.append("gzip header holds a time")
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
        for m in tf.getmembers():
            bad = [k for k, v in (("uid", m.uid), ("gid", m.gid), ("mtime", m.mtime)) if v != 0]
            bad += [k for k, v in (("uname", m.uname), ("gname", m.gname)) if v != ""]
            if m.mode != 0o644 or not m.isreg():
                bad.append("mode or type")
            bad += text_hits(m.name, sw)
            if bad:
                out.append(f"{m.name}: {bad}")
    return out


def write_tar(files: dict) -> bytes:
    """(Pure.) A deterministic tar.gz of {path: bytes}: sorted, ustar, uid/gid 0, no names, mtime 0, mode 0644; gzip
    with no file name and mtime 0 (B5)."""
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tf:
            for name in sorted(files):
                ti = tarfile.TarInfo(name)
                ti.size, ti.mtime, ti.mode, ti.uid, ti.gid, ti.uname, ti.gname = len(files[name]), 0, 0o644, 0, 0, "", ""
                tf.addfile(ti, io.BytesIO(files[name]))
    return raw.getvalue()


def scan_words(data=None, sources_doc=None) -> ScanWords:
    """This Mac's scan words: the home folder and account (never written), the private title lists (the board's real
    songs: titles and artists), every band name in the dataset records, the attribution list (the training sources'
    bands), the menu table's factory preset names (whitelisted: public X factory names, the U1 code review's note 3)."""
    from learn import board as B

    root = data_root(data)
    home = pathlib.Path.home()
    words = []
    rj = B.real_json(B.board_root(root))
    if rj.exists():
        doc = json.loads(rj.read_text())
        for s in doc.get("songs", doc) if isinstance(doc, dict) else doc:
            words += [s.get("title") or "", s.get("artist") or ""]
    sd = sources_doc if sources_doc is not None else training_sources(data)
    ok = set()
    for model in sd["models"].values():
        for src in model["sources"].values():
            ok |= set(src.get("bands") or [])
    table = json.loads((root / PRC.MENU_TABLE).read_text())
    white = set()
    for t in table["starts"].values():
        p = str(t["preset"])
        white.add(p)
        white |= {x for x in re.split(r"[/\\]", p) if len(x) >= 3}
    return ScanWords(home=str(home), account=home.name, words=words, bands_known=sorted(known_bands(root)),
                     bands_ok=sorted(ok), whitelist=sorted(white))


def known_bands(root) -> set:
    """Every band name in this Mac's dataset records (the pool's plan, the validation catalogue, set 3 to set 5, the
    panel, the cambridge-new manifest)."""
    out = set()
    cc = root / "learn/trusted-data/cc/plan.json"
    if cc.exists():
        out |= {e["band"] for e in json.loads(cc.read_text())["examples"]}
    vd = pathlib.Path(__file__).resolve().parents[1] / "docs" / "validation-datasets.json"
    if vd.exists():
        for s in json.loads(vd.read_text())["sessions"]:
            out.add(s.get("group") or s["song"])
    for f in ("references/datasets-set3/catalog.json", "references/datasets-set4/catalog.json"):
        p = root / f
        if p.exists():
            for s in json.loads(p.read_text()).get("sessions") or []:
                if isinstance(s, dict) and s.get("band"):
                    out.add(s["band"])
    inv = root / "references/datasets-set5/inventory.json"
    if inv.exists():
        out |= set(json.loads(inv.read_text())["bands"])
    pu = root / PF / "panel/units.json"
    if pu.exists():
        out |= {u["band"] for u in json.loads(pu.read_text())["units"]}
    return {b for b in out if isinstance(b, str) and "/" not in b}


# --- the training sources (D6) ------------------------------------------------------------------------------------------------

def session_source(rel_ref, inventory=None):
    """(Pure.) A session folder's source, by its path under references/ (and set 5's inventory). -> id or None."""
    parts = str(rel_ref).split("/")
    top, sub = parts[0], (parts[1] if len(parts) > 1 else "")
    if top == "datasets":
        return {"cambridge": "cambridge-mt", "telefunken": "telefunken-lftl", "guitar-techs": "guitar-techs",
                "egfxset": "egfxset"}.get(sub)
    if top == "datasets-set3":
        return {"cambridge": "cambridge-mt", "telefunken": "telefunken-lftl", "tonetwist": "tonetwist"}.get(sub)
    if top in ("datasets-set4", "datasets-cambridge-new"):
        return "cambridge-mt"
    if top == "datasets-telefunken-new":
        return "telefunken-lftl"
    if top == "datasets-goat":
        return "goat"
    if top == "datasets-tone3000":
        return "tone3000"
    if top == "datasets-set5":
        s = next((x for x in (inventory or {}).get("sessions") or [] if x.get("folder") == sub), None)
        return url_source((s or {}).get("url") or "")
    return None


CAMBRIDGE_HOSTS = frozenset({"mtkdata.cambridgemusictechnology.co.uk", "multitracks.cambridge-mt.com",
                             "cambridge-mt.com", "www.cambridge-mt.com"})
WAYBACK_HOST = "web.archive.org"


def url_source(url) -> str | None:
    """(Pure.) A download URL's source by its parsed host, never by substring: https with the host exactly one of
    CAMBRIDGE_HOSTS, or https on exactly web.archive.org whose archived URL (the path after /web/<stamp>/) has such a
    host. -> "cambridge-mt" or None."""
    import urllib.parse

    try:
        u = urllib.parse.urlsplit(str(url))
        host = u.hostname
    except ValueError:
        return None
    if u.scheme != "https" or host is None:
        return None
    if host in CAMBRIDGE_HOSTS:
        return "cambridge-mt"
    if host == WAYBACK_HOST:
        parts = u.path.split("/", 3)                    # ["", "web", "<stamp>", "<archived URL>"]
        if len(parts) == 4 and parts[1] == "web":
            try:
                inner = urllib.parse.urlsplit(parts[3])
                if inner.scheme in ("http", "https") and inner.hostname in CAMBRIDGE_HOSTS:
                    return "cambridge-mt"
            except ValueError:
                return None
    return None


def unit_source(prt, inventory=None):
    """(Pure.) A real or capture training unit's sources ({role: id}): the DI's and the amp chain's."""
    di = str(prt.get("di") or "")
    unit = str(prt.get("unit") or "")
    if unit.startswith("goat/"):
        return {"di": "goat", "amp": "goat"}
    if unit.startswith("panel/"):
        text = str(prt.get("source") or "").lower()
        src = ("cambridge-mt" if "cambridge" in text else "telefunken-lftl" if "telefunken" in text else
               "medleydb" if "medleydb" in text else "guitar-techs" if "guitar-techs" in text else None)
        return {"di": src, "amp": src}
    if unit.startswith("set5/"):
        sd = str(prt.get("sd") or "")
        folder = sd.split("/references/", 1)[1] if "/references/" in sd else ""
        src = session_source("/".join(folder.split("/")[:2]), inventory)
        return {"di": src, "amp": src}
    if unit.startswith("cap/"):
        top = di.split("/")[0]
        d = {"goat": "goat", "cambridge": "cambridge-mt", "telefunken": "telefunken-lftl",
             "guitar-techs": "guitar-techs"}.get(top)
        return {"di": d, "amp": "tone3000"}
    return {"di": None, "amp": None}


def training_sources(data=None) -> dict:
    """The training sources of the two shipped nets, from their records on this Mac (zero renders). The settings model
    (C3r-all, both seeds, and its start P2b-wide24): the plugin rows (the pool's examples: the target DI, the other
    guitars' DIs and the backing all come from one session) and the real and capture rows (the C2 and C2r records'
    units). C' fold 2: the K3 bands outside fold 2 (`direc.fit`'s rule), the plugin; its cache's record was removed by
    the 2026-11-23 cleanup, so bands outside K3 are named from the plan's record only; the separator fine-tune kept
    step 0 (its log), so the separator library did not change the shipped weights. -> the private doc (with bands)."""
    from learn import pipeline_fix as P

    root = data_root(data)
    pf = root / PF
    inv_p = root / "references/datasets-set5/inventory.json"
    inv = json.loads(inv_p.read_text()) if inv_p.exists() else {}
    adopted = json.loads((pf / "adopted-model.json").read_text())
    cc = {e["i"]: e for e in json.loads((root / "learn/trusted-data/cc/plan.json").read_text())["examples"]}
    units = {}
    for f in ("c2/records.json", "c2r/records.json"):
        for r in json.loads((pf / f).read_text())["records"]:
            units.setdefault(r["unit"], r["prt"])
    srcs, unresolved, runs = {}, [], {}

    def add(sid, band, what, item):
        s = srcs.setdefault(sid or "UNRESOLVED", {"bands": set(), "counts": {}})
        if band:
            s["bands"].add(band)
        s["counts"].setdefault(what, set()).add(item)

    seen_runs = []
    queue = [f"{adopted['model']['base']}-{r.split('-')[-1]}" for r in adopted["model"]["runs"]]
    while queue:
        name = queue.pop(0)
        if name in seen_runs:
            continue
        seen_runs.append(name)
        rec = json.loads((pf / "runs" / f"{name}.json").read_text())
        own = [i for i in rec["train_ids"] if i < P.REAL_ROW0]
        for i in own:
            e = cc.get(i)
            if e is None:
                unresolved.append(f"{name}: plugin row {i} not in the pool's plan")
                continue
            sd = str(e.get("session_dir") or "")
            rel = sd.split("/references/", 1)[1] if "/references/" in sd else ""
            sid = session_source("/".join(rel.split("/")[:2]), inv)
            if sid is None:
                unresolved.append(f"{name}: plugin row {i}: session source unknown")
            add(sid, e.get("band"), "plugin_rows", i)
            add("plugin", None, "renders", i)
        keys = list(((rec.get("dfix") or {}).get("target_lufs") or {}))
        for k in keys:
            prt = units.get(k)
            if prt is None:
                unresolved.append(f"{name}: real unit not in the C2/C2r records")
                continue
            s = unit_source(prt, inv)
            if s["di"] is None or s["amp"] is None:
                unresolved.append(f"{name}: a {k.split('/')[0]} unit's source unknown")
            add(s["di"], prt.get("band") if s["di"] != "goat" else "GOAT", "real_or_capture_units", k)
            if s["amp"] != s["di"]:
                add(s["amp"], prt.get("creator") or prt.get("pack"), "capture_units", k)
        runs[name] = {"plugin_rows": len(own), "real_units": len(keys),
                      "train_units": (rec.get("dfix") or {}).get("train_units"),
                      "backing_variants": rec.get("backing_variants")}
        if (rec.get("init") or {}).get("run"):
            queue.append(rec["init"]["run"])
    settings = {"runs": runs, "sources": _finish(srcs)}

    from learn import train as TR

    c_srcs = {}
    fold_of, _ = TR.k3_folds()
    vd = json.loads((pathlib.Path(__file__).resolve().parents[1] / "docs" / "validation-datasets.json").read_text())
    band_src = {}
    for s in vd["sessions"]:
        band_src[s.get("group") or f"{s['source']}/{s['song']}"] = {
            "cambridge": "cambridge-mt", "telefunken": "telefunken-lftl", "guitar-techs": "guitar-techs"}.get(s["source"])
    for band, f in sorted(fold_of.items()):
        if f != 2:
            sid = band_src.get(band)
            if sid is None:
                unresolved.append("C' fold 2: a K3 band's source unknown")
            s = c_srcs.setdefault(sid or "UNRESOLVED", {"bands": set(), "counts": {}})
            s["bands"].add(band)
            s["counts"].setdefault("k3_bands", set()).add(band)
    c_srcs.setdefault("plugin", {"bands": set(), "counts": {}})["counts"]["renders_of_the_training_dis"] = {"yes"}
    gt = c_srcs.setdefault("guitar-techs", {"bands": set(), "counts": {}})
    gt["bands"].add("Guitar-TECHS P1")
    gt["counts"]["named_by_the_plan_record_only"] = {"P1"}
    unresolved.append("C' fold 2: the cache's bands outside K3 (fold -1 trains) are not on record since the 2026-11-23 "
                      "cleanup; Guitar-TECHS P1 is named from the plan's record only")
    log = root / "learn/direc-sep/fit-ctl-f2.log"
    kept_step0 = log.exists() and "final = best separator validation" in log.read_text() and \
        "at step 0" in log.read_text().split("final = best separator validation", 1)[1].splitlines()[0]
    cprime = {"sources": _finish(c_srcs), "kept_step0": bool(kept_step0),
              "outside_k3": "the cache's bands outside K3 (fold -1 trains) are not on record since the 2026-11-23 "
                            "cleanup; the plan's record names Guitar-TECHS P1 among C' fold 2's sources",
              "separator_library": "the fine-tune's library (Cambridge-MT and Telefunken parts) chose the kept "
                                   "checkpoint only: the kept weights are step 0's" if kept_step0 else
                                   "the separator fine-tune's library trained the kept weights"}
    if not kept_step0:
        unresolved.append("C' fold 2: the fine-tune's log does not show step 0 kept")
    return {"schema": SCHEMA["sources"], "models": {"settings_model": settings, "cprime_fold2": cprime},
            "terms": {k: SOURCES[k] for k in sorted(set(settings["sources"]) | set(cprime["sources"]))
                      if k in SOURCES},
            "unresolved": unresolved}


def _finish(srcs):
    """{source: {bands, counts}}: each count the number of distinct items (rows, units, bands) over every run."""
    return {k: {"bands": sorted(v["bands"]), "counts": {c: len(x) for c, x in sorted(v["counts"].items())}}
            for k, v in sorted(srcs.items())}


def sources_summary(doc) -> dict:
    """(Pure.) The public part of the training sources: per model and source, the counts and the number of bands; no
    band name (git gets names of datasets, never of sessions)."""
    out = {}
    for m, body in doc["models"].items():
        out[m] = {s: {"bands": len(v["bands"]), **v["counts"]} for s, v in body["sources"].items()}
    return {"models": out, "unresolved": len(doc["unresolved"]),
            "complete": not doc["unresolved"] and "UNRESOLVED" not in json.dumps(out)}


# --- the stock slot --------------------------------------------------------------------------------------------------------

def stock_slot_refusal(entry) -> str | None:
    """(Pure.) The stock slot refuses until the ledger's board entry holds the stock swap's adoption."""
    if not isinstance(entry, dict) or not entry.get(STOCK_ADOPTED_KEY):
        return (f"the stock DIs are not adopted ({STOCK_ADOPTED_KEY} absent): the stock swap decides the shipped DIs "
                f"(D2 (c)); no stock audio is staged")
    return None


def local_entry():
    """The `board` entry of the plugin tree's tracked ledger (no git)."""
    p = pathlib.Path(__file__).resolve().parents[1] / "docs" / "dev-test-ledger.json"
    led = json.loads(p.read_text())
    return next(t for t in led["tests"] if t["test_id"] == "board")


def stock_pin_problems(staged: dict) -> list:
    """(Pure.) The stock asset's members against STOCK_PINS: every member, each at its pin."""
    out = [f"{p}: missing" for p in STOCK_PINS if p not in staged]
    out += [f"{p}: not a stock member" for p in staged if p not in STOCK_PINS]
    return out + [f"{p}: sha256 {sha(b)[:12]} is not the pin {STOCK_PINS[p][:12]}" for p, b in sorted(staged.items())
                  if p in STOCK_PINS and sha(b) != STOCK_PINS[p]]


def stock_from_set(data=None) -> dict:
    """{member path: bytes} of the stock asset from the adopted set's sealed files under <data>/product-stock/ (the
    bytes S5 writes on this Mac), checked against STOCK_PINS: how the pins are computed before the adoption."""
    root = data_root(data) / PS.ROOT_DIR
    staged = {m[0]: (root / m[1]).read_bytes() for m in STOCK_MEMBERS}
    bad = stock_pin_problems(staged)
    if bad:
        raise SystemExit("stock pins: " + "; ".join(bad))
    return staged


def stock_members(entry, data=None) -> dict:
    """{member path: bytes} of the stock asset, read at each member's path under the data root (the live files S5
    wrote), checked against STOCK_PINS. Refuses before the adoption."""
    why = stock_slot_refusal(entry)
    if why:
        raise SystemExit(why)
    root = data_root(data)
    missing = [m[0] for m in STOCK_MEMBERS if not (root / m[0]).is_file()]
    if missing:
        raise SystemExit(f"the stock is adopted but {missing} are not on this Mac")
    staged = {m[0]: (root / m[0]).read_bytes() for m in STOCK_MEMBERS}
    bad = stock_pin_problems(staged)
    if bad:
        raise SystemExit("stock pins: " + "; ".join(bad))
    return staged


def stock_scan_problems(staged: dict, sw) -> list:
    """(Pure.) B5 on the stock asset: the s-table scanned as every member is; the riffs are audio by design, so each
    passes only at its pin (the plugin's own samples/riffs/ bytes, already public)."""
    out = []
    for p, b in sorted(staged.items()):
        r = scan_member(p, b, sw.for_member(p))
        if r["audio"] and not (p.endswith(".flac") and STOCK_PINS.get(p) == sha(b)):
            out.append(f"{p}: audio not pinned")
        if not r["audio"] and r["hits"]:
            out.append(f"{p}: {r['hits']}")
    return out


# --- build ------------------------------------------------------------------------------------------------------------------

def manifest(staged: dict, tar_bytes: bytes, entry, stock=None, stock_tar=None) -> dict:
    """(Pure but for the stock slot's state.) The public manifest: no time, no home path; pinned. With the stock
    asset staged (adopted), its file, size, sha256 and members go in the stock slot."""
    kinds = {m[0]: m for m in MEMBERS}
    rows = [{"path": p, "bytes": len(b), "sha256": sha(b), "kind": kinds[p][2], "licence": kinds[p][3],
             "change": kinds[p][4]} for p, b in sorted(staged.items())]
    why = stock_slot_refusal(entry)
    slot = {"asset": STOCK_SLOT["asset"], "rows": list(STOCK_SLOT["rows"]), "what": STOCK_SLOT["what"],
            "state": why or "adopted"}
    if not why and stock is not None and stock_tar is not None:
        sk = {m[0]: m for m in STOCK_MEMBERS}
        slot.update({"file": STOCK_ASSET + ".tar.gz", "bytes": len(stock_tar), "sha256": sha(stock_tar),
                     "set": STOCK_SET,
                     "members": [{"path": p, "bytes": len(b), "sha256": sha(b), "kind": sk[p][2],
                                  "licence": sk[p][3]} for p, b in sorted(stock.items())]})
    return {"schema": SCHEMA["manifest"],
            "asset": {"name": ASSET, "file": ASSET + ".tar.gz", "bytes": len(tar_bytes), "sha256": sha(tar_bytes),
                      "members": len(rows)},
            "members": rows, "fetched": [GTR_MSS],
            "setup_writes": [{"path": p, "how": h} for p, h in SETUP_WRITES],
            "stock_slot": slot,
            "replaced": [{"prefix": p, "by": r} for p, r in REPLACED], "run_time": list(RUN_TIME),
            "licences": dict(LICENCES), "publish": PUBLISH}


def build(data=None, out=None, entry=None, stock=None) -> dict:
    """Stage the asset under <data>/product-bundle/ (private), check the pins, scan, write the tar and the manifest.
    Once the stock is adopted, the stock asset too (`stock_members`, or `stock` given: `stock_from_set` checks the
    pins before the adoption). Refuses on a pin, a scan hit or audio (the stock riffs pass at their pins only).
    -> {manifest_sha256, asset_sha256, stock_asset_sha256, scan, sources_summary}."""
    root = data_root(data)
    out = pathlib.Path(out) if out else stage_root(data)
    staged = {m[0]: member_bytes(m, data) for m in MEMBERS}
    bad = pin_problems(staged)
    if bad:
        raise SystemExit("pins: " + "; ".join(bad))
    src = training_sources(data)
    sw = scan_words(data, src)
    scan = {p: scan_member(p, b, sw.for_member(p)) for p, b in sorted(staged.items())}
    flagged = {p: s for p, s in scan.items() if s["hits"] or s["audio"]}
    tar_bytes = write_tar(staged)
    tbad = tar_problems(tar_bytes, sw.for_member(None))
    entry = local_entry() if entry is None else entry
    stock_tar = None
    if stock_slot_refusal(entry) is None:
        stock = stock_members(entry, data) if stock is None else stock
        bad = stock_pin_problems(stock) + stock_scan_problems(stock, sw)
        if bad:
            raise SystemExit("the stock asset: " + "; ".join(bad))
        stock_tar = write_tar(stock)
        tbad += tar_problems(stock_tar, sw.for_member(None))
    else:
        stock = None
    man = manifest(staged, tar_bytes, entry, stock, stock_tar)
    mb = canon(man)
    out.mkdir(parents=True, exist_ok=True)
    tree = out / ASSET
    for p, b in staged.items():
        f = tree / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b)
    (out / (ASSET + ".tar.gz")).write_bytes(tar_bytes)
    if stock_tar is not None:
        for p, b in stock.items():
            f = out / STOCK_ASSET / p
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b)
        (out / (STOCK_ASSET + ".tar.gz")).write_bytes(stock_tar)
    (out / "manifest.json").write_bytes(mb)
    (out / "training-sources.json").write_text(json.dumps(src, indent=1, ensure_ascii=False) + "\n")
    scan_doc = {"schema": SCHEMA["scan"], "members": {p: {"kind": s["kind"], "hits": s["hits"], "audio": s["audio"]}
                                                      for p, s in scan.items()},
                "flagged": sorted(flagged), "tar": tbad, "words": {"private": len(sw.words), "bands": len(sw.bands),
                                                                   "whitelist": len(sw.whitelist)}}
    (out / "scan.json").write_text(json.dumps(scan_doc, indent=1) + "\n")
    if flagged or tbad:
        raise SystemExit(f"the scan flags {sorted(flagged)} and the tar {tbad[:3]}: nothing ships (scan.json)")
    return {"manifest_sha256": sha(mb), "asset_sha256": sha(tar_bytes), "asset_bytes": len(tar_bytes),
            "stock_asset_sha256": sha(stock_tar) if stock_tar is not None else None,
            "stock_asset_bytes": len(stock_tar) if stock_tar is not None else None,
            "pinned": {"manifest": sha(mb) == MANIFEST_PIN, "asset": sha(tar_bytes) == ASSET_PIN,
                       "stock_asset": stock_tar is not None and sha(stock_tar) == STOCK_ASSET_PIN},
            "members": len(staged), "scan": {"flagged": 0, "tar": 0, "private_words": len(sw.words),
                                              "bands_checked": len(sw.bands), "whitelist": len(sw.whitelist)},
            "sources": sources_summary(src), "stock_slot": man["stock_slot"]["state"]}


def u0_coverage(data=None) -> dict:
    """`coverage` on U0's two reports (zero renders). -> {tag: coverage}."""
    from learn import product_trace as PT

    d = data_root(data) / "product-parity-anymac" / "u0"
    return {tag: coverage(json.loads((d / f"report-{tag}.json").read_text())) for tag in PT.PARITY_SONGS}


# --- the declaration --------------------------------------------------------------------------------------------------------

RESULTS = {             # this Mac, 2026-12-09, zero renders (a test holds the ledger equal)
    "build": {"members": 33, "asset_bytes": 44454854, "asset_sha256": ASSET_PIN,
              "manifest_sha256": MANIFEST_PIN_SEALED,
              "manifest_sha256_before_stock": "4ab7c3d87f68a5b802dd7b7c026944d6199da2d1aec070dc877083cfb7cafa3a",
              "deterministic": "two builds gave the same tar and manifest bytes",
              "pins": "every pin holds (U1's records, C' fold 2, the average, both seeds' weights, the portable input "
                      "level, X-LANCE's gtr_mss entry)",
              "scan": "clean: no member flagged, no tar header flagged; 14 private words, 38 band names outside the "
                      "attribution list, 17 factory names whitelisted",
              "staged": "privately under the data root's product-bundle/; nothing published"},
    "coverage": {"clean": "0 stops; data-root reads: 45 member, 994 replaced, 5 member folders, 3 stock slot, 2 "
                          "setup, 1 fetched, 1 absent probe",
                 "crunch": "0 stops; data-root reads: 45 member, 521 replaced, 5 member folders, 3 stock slot, 2 "
                           "setup, 1 fetched, 1 absent probe"},
    "sources": {"settings_model": {"cambridge-mt": "18 bands: 1787 plugin rows, 117 real units",
                                   "goat": "335 real or capture DI units", "medleydb": "2 bands: 4 real units",
                                   "telefunken-lftl": "1 band: 5 real units",
                                   "tone3000": "133 capture units (27 creators or packs)",
                                   "plugin": "1787 rendered rows"},
                "cprime_fold2": {"cambridge-mt": "5 K3 bands", "telefunken-lftl": "5 K3 bands",
                                 "guitar-techs": "P1, named by the plan's record only", "plugin": "the renders",
                                 "separator_library": "chose the kept checkpoint only (step 0 kept, its log)"},
                "unresolved": ["C' fold 2: the cache's bands outside K3 are not on record since the 2026-11-23 "
                               "cleanup; Guitar-TECHS P1 is named from the plan's record only"]},
    "stock_asset": {"set": STOCK_SET, "members": 5, "bytes": 2802281, "sha256": STOCK_ASSET_PIN,
                    "manifest_sha256": MANIFEST_PIN_SEALED,
                    "built": "2026-12-12, zero renders, from the set's sealed files (stock_from_set, the bytes S5 "
                             "writes): two builds gave the same tar and manifest bytes; songfile-data-1 unchanged "
                             "at ASSET_PIN; the s-table scans clean and the four riffs pass at their pins",
                    "adoption": f"the manifest's pin is the adopted form: before {STOCK_ADOPTED_KEY}, build "
                                "stages songfile-data-1 alone and reports the manifest unpinned"},
    "starved_answers": "rerun with the U1 code review's note 1 (traced, on the CPU, the scratch moved aside) and the "
                       "bundle's input level: cls, gain_db, model_lufs, answers and stem_feat equal the sealed "
                       "answers.json on both songs; no read outside the scratch, the plugin tree and the interpreters; "
                       "no private source path",
    "stages_this_mac": "the self-check with this Mac's three venvs: stem, answers, DI and carrier equal the sealed "
                       "runs' on both songs (2 separations, 0 renders)",
    "reference_xml": "--write-only on copies of both sealed folders: the same bytes twice",
    "candidate_lock": "25 distributions from U0's traced imports, numpy 2.5.1, scipy 1.18.0 and torch 2.14.0 (B6); "
                      "no conflict left; written privately for the product session's lock (U4); the traced imports "
                      "only: their install dependencies (cffi for soundfile; torch's filelock, networkx, jinja2, "
                      "fsspec) resolve when U4 locks with hashes",
}


def declaration():
    """The ledger's `phase_product_anymac_bundle` (U2 and U3's code; a test holds the ledger equal)."""
    from learn import product_parity_anymac as PA

    return {
        "declared": "2026-12-09, the any-Mac plan's U2 and U3 as code in one PR (the orchestrator), with the U0 and "
                    "U1 code reviews' carry-forward; D6 yes (2026-12-09, with every source named); D2 (c): the stock "
                    "DIs wait for the stock swap's adoption; zero renders",
        "gate": {"board_entry": "none new: the bundle lets product 0.7.133's entries (brd-rebuild, brd-dyn, brd-model) "
                                "run off this Mac; drift signal named: no board change at this milestone; brd-delay "
                                "is the next entry",
                 "product_change": "none on this Mac; another Mac gets the same chain once setup (U4) installs the "
                                   "bundle and the stock swap is adopted",
                 "cheapest": "zero renders: the bundle staged privately and scanned, the runner coded, its cards "
                             "coded but not run",
                 "next": "U4 (setup, the product session) and the stock swap's adoption fill the slot; then U5's "
                         "starved run reads PCF_TABLE; a scan hit or a coverage stop is fixed before any release",
                 "end_to_end": "U5: equivalence to the sealed product presets from the song file in a starved HOME, "
                               "every number by the score"},
        "u2": {"code": "learn/product_bundle.py", "asset": ASSET, "stock_asset": STOCK_ASSET,
               "members": [{"path": m[0], "kind": m[2], "licence": m[3], "change": m[4]} for m in MEMBERS],
               "fetched": dict(GTR_MSS), "setup_writes": [p for p, _ in SETUP_WRITES],
               "stock_slot": {**{k: v for k, v in STOCK_SLOT.items() if k != "rows"}, "rows": list(STOCK_SLOT["rows"]),
                              "set": STOCK_SET, "members": [{"path": m[0], "kind": m[2], "licence": m[3],
                                                             "sha256": STOCK_PINS[m[0]]} for m in STOCK_MEMBERS],
                              "asset_sha256": STOCK_ASSET_PIN},
               "replaced": [p for p, _ in REPLACED], "run_time": list(RUN_TIME),
               "input_lufs": {"portable_sha256": INPUT_LUFS_PORTABLE,
                              "rule": "the bundle's copy drops each stored answers.json path (74, never read); "
                                      "resolve_input_lufs reads the schema, the key fields and lufs only; this Mac's "
                                      "live file is unchanged: board.MODEL_INPUT_LUFS' sha256 is brd-model's runner's "
                                      "and the stock swap's stock_now's, not the product path's"},
               "scan": "B5: text, the .pt zip internals (names, pickle, small parts as text; storages as bytes), .npy "
                       "headers; home paths, the account name, Downloads, the private title lists (the board's real "
                       "songs), band names outside the attribution list, audio anywhere; the menu table's factory "
                       "preset names whitelisted for the band check, in the menu table only (the U1 code review's "
                       "note 3, scoped by the PR #699 review's item 4)",
               "tar": "ustar, sorted, uid and gid 0, empty user and group names, mtime 0, mode 0644; gzip with no "
                      "file name and mtime 0",
               "coverage": "every U0 read: a data-root path with a disposition (member, fetched, setup, stock slot, "
                           "replaced, run time, a member's folder, an absent probe), or a class with a source on "
                           "another Mac (NOT_BUNDLED); a read classed unclassed, plugin_untracked or not_portable stops "
                           "(the U0 code review's carry-forward)",
               "licences": dict(LICENCES_SEALED), "sources_terms": dict(SOURCES), "publish": PUBLISH,
               "manifest_sha256": MANIFEST_PIN_SEALED},
        "u3": PA.declaration_u3(),
        "results": dict(RESULTS),
        "renders": 0,
    }


# --- the command line -------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_bundle", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("build", "coverage", "sources", "stock"):
        s = sub.add_parser(c)
        s.add_argument("--data-dir", default=None)
        if c == "build":
            s.add_argument("--out", default=None)
    sub.add_parser("declaration")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(json.dumps(build(a.data_dir, a.out), indent=1))
    elif a.cmd == "coverage":
        print(json.dumps(u0_coverage(a.data_dir), indent=1))
    elif a.cmd == "sources":
        print(json.dumps(sources_summary(training_sources(a.data_dir)), indent=1))
    elif a.cmd == "stock":
        st = stock_members(local_entry(), a.data_dir)
        print(json.dumps({p: sha(b) for p, b in sorted(st.items())}, indent=1))
    elif a.cmd == "declaration":
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
