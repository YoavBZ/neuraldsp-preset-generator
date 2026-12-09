"""The any-Mac plan's U1 (2026-12-09; ledger `board` `phase_product_anymac_records`): the sealed derived records that
stand in for private sources on a Mac that lacks them, and the factory starts' table (review B3).

    $MAIN -m learn.product_records build [--data-dir D]       # write the records from this Mac's sources (once)
    $MAIN -m learn.product_records check [--data-dir D]       # computed equals record; the menu built equals menu-S.json
    $MAIN -m learn.product_records menu-s --out F [--factory DIR] [--table T]   # standard library: setup's step
    $TORCH -m learn.product_records starved-answers WORK --sealed SEALED_ANSWERS [--data-dir D]   # zero renders

The records (each a file under the data root, its sha256 pinned here and in the ledger row):
- `c3/trained-union.json` (`TRAINED_UNION`): per amp, the control names C2 trained (`full_controls_c3.trained_union`),
  with the C2 state's sha256. `full_controls_c3.hold_for` reads it only where C2's records are absent.
- `goat/mic-lists.json` (`MIC_LISTS`): per amp, GOAT's short mic lists (`full_controls_c1b.mic_lists`).
  `mic_lists` reads it only where GOAT's units file is absent, so it never reaches `pipeline_fix.goat_labels`, which
  imports set3's `classify` (the U0 code review's fix 2).
- `learn/pretrain-set/recipe-x-portable.json` (`RECIPE_PORTABLE`): X's recipe with the average's path made relative
  to the data root, every other byte's field equal. Setup lays it down as `recipe-x.json`; `direct_stems.
  recipe_x_refusal` accepts either sealed sha256 (the average's path is never read).
- `learn/song-settings/armB/menu-S-table.json` (`MENU_TABLE`): per amp and class the factory start's file, its key
  order and the few values the stored menu canonicalised (switches off, amp reverb 0, the effects section on, and the
  original layout's two per-side cab stereo switches X lacks). Only `ALLOWED_OVERRIDES` values: no factory knob value.
  `menu_s_bytes` applies it to the user's own X factory XML and must give this Mac's `menu-S.json` byte for byte
  (`MENU_S_SHA256`); else D7.

Where a record's sources exist (this Mac) the value is computed as today and must equal the record; where the sources
exist and the record does not, behaviour is exactly today's (review N3). A record whose sha256 is not its pin refuses.
Standard library only; `menu-s` runs before any environment exists (review N4).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

SCHEMA = {"union": "c3-trained-union-1", "mics": "goat-mic-lists-1", "table": "menu-s-table-1"}
KEY = "phase_product_anymac_records"
PF = "learn/trusted-data/pipeline-fix"
TRAINED_UNION = PF + "/c3/trained-union.json"
MIC_LISTS = PF + "/goat/mic-lists.json"
RECIPE_X = "learn/pretrain-set/recipe-x.json"
RECIPE_PORTABLE = "learn/pretrain-set/recipe-x-portable.json"
AVERAGE_REL = "learn/direc/cache/average-fold2.npy"
MENU_S = "learn/song-settings/armB/menu-S.json"
MENU_TABLE = "learn/song-settings/armB/menu-S-table.json"
FACTORY = "/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X"
AMPS = ("pr12", "sw50r", "ac20")          # knob_ceiling.AMPS, menu-S.json's order
CLASSES = ("clean", "crunch")
ALLOWED_OVERRIDES = ("false", "true", "0")  # switches and zeros: the table holds no factory knob value (B3)

# The pins (sha256 of each record's bytes), sealed in the ledger row `KEY` (a test holds them equal).
PINS = {
    "trained_union": "a7d8f135ef7228cbafc1ff72031b00e27b0c4ddd2fe152aa8418677c18cdf819",
    "mic_lists": "6ca2a85c826797c0a941c4c8aa223b647e66c23c2088061f7704917716cbcd7b",
    "recipe_portable": "65a455e3220d867a4ce1fab55c2609be6b16c52cf039127c1e4c252311d4fb11",
    "menu_table": "a88c026755764c395845983f56ac71bf64c9d20c23ee64a6cba9be54bb9023aa",
    "menu_s": "48e322a3dffef8ccb14c1d892981ff8e5e05b62e8ab1ad73b75bbf240bad673d",       # this Mac's menu-S.json
}


def data_root(data=None) -> pathlib.Path:
    return pathlib.Path(data).expanduser() if data else pathlib.Path("~/ndsp-presets").expanduser()


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dumps(doc) -> bytes:
    """A record's bytes: JSON, indent 1, a newline at the end."""
    return (json.dumps(doc, indent=1) + "\n").encode()


def read_pinned(path, pin, what):
    """A record's body, refused unless its bytes hash to `pin`. -> dict, or None when the file is absent."""
    p = pathlib.Path(path)
    if not p.exists():
        return None
    b = p.read_bytes()
    if not pin or sha(b) != pin:
        raise SystemExit(f"{p.name}: the {what} record's sha256 {sha(b)[:12]} is not its pin {str(pin)[:12]}: refused")
    return json.loads(b)


# --- C3's trained union ------------------------------------------------------------------------------------------------

def union_doc(c2_sha256, union) -> dict:
    """(Pure.) The record of `full_controls_c3.trained_union`: {amp: sorted "module/key"} with the C2 state's sha256."""
    return {"schema": SCHEMA["union"], "c2_sha256": c2_sha256,
            "union": {a: sorted(f"{m}/{k}" for m, k in union[a]) for a in sorted(union)}}


def union_of(doc) -> dict:
    """(Pure.) The record's union as `trained_union` gives it: {amp: {(module, key)}}."""
    return {a: {tuple(n.rsplit("/", 1)) for n in names} for a, names in doc["union"].items()}


def read_union(out_dir, pin=None):
    """`c3/trained-union.json` under pipeline-fix's out_dir, pin-checked, or None when absent."""
    return read_pinned(pathlib.Path(out_dir) / "c3" / "trained-union.json",
                       PINS["trained_union"] if pin is None else pin, "trained-union")


# --- GOAT's mic lists ----------------------------------------------------------------------------------------------------

def mics_doc(lists) -> dict:
    """(Pure.) The record of `full_controls_c1b.mic_lists`, in its own order (the record keeps dict and list order)."""
    return {"schema": SCHEMA["mics"], "lists": lists}


def read_mics(out_dir, pin=None):
    return read_pinned(pathlib.Path(out_dir) / "goat" / "mic-lists.json", PINS["mic_lists"] if pin is None else pin,
                       "mic-lists")


def same_json(a, b) -> bool:
    """(Pure.) Equal with key and list order (what a reader iterating the value would see)."""
    return json.dumps(a) == json.dumps(b)


# --- X's recipe, portable -------------------------------------------------------------------------------------------------

def portable_recipe(raw: bytes) -> bytes:
    """(Pure.) recipe-x.json's bytes with `average` relative to the data root; refused unless the file is in the form
    this writes (indent 1, no newline) so every other field is unchanged."""
    doc = json.loads(raw)
    if json.dumps(doc, indent=1).encode() != raw:
        raise SystemExit("recipe-x.json is not in json.dumps(indent=1) form: the portable recipe would change it")
    if not str(doc.get("average", "")).endswith("/" + AVERAGE_REL):
        raise SystemExit(f"recipe-x.json's average is not the data root's {AVERAGE_REL}")
    doc["average"] = AVERAGE_REL
    return json.dumps(doc, indent=1).encode()


# --- the factory starts' table (B3) ------------------------------------------------------------------------------------

def preset_values(path) -> tuple:
    """A factory XML's values by name ("module/key", or the key alone at the top). Standard library (`format`).
    -> (selected amp, {name: stored value})."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from format.parser import parse_file
    from format.structured import build

    pr = build(parse_file(str(path)))
    vals = {(f"{m}/{k}" if m else k): p.value for (m, k), p in pr.by_path.items()}
    return int(float(vals["selectedAmp"])), vals


def menu_table(menu, starts, values) -> dict:
    """(Pure.) The table from this Mac's menu (`menu-S.json`'s body), the starts ({cls: {amp: preset name}}) and each
    start's factory values ({(amp, cls): (select, {name: value})}). Refused if a select differs or an override would
    hold anything but a switch or a zero."""
    out = {"schema": SCHEMA["table"], "amps": list(menu), "classes": {}, "starts": {}}
    for a, by_cls in menu.items():
        out["classes"][a] = list(by_cls)
        for c, v in by_cls.items():
            sel, x = values[(a, c)]
            if sel != v["select"]:
                raise SystemExit(f"{a} {c}: the factory start plays amp {sel}, the menu {v['select']}")
            over = {k: s for k, s in v["settings"].items() if x.get(k) != s}
            bad = {k: s for k, s in over.items() if s not in ALLOWED_OVERRIDES}
            if bad:
                raise SystemExit(f"{a} {c}: the menu differs from the factory start in a value that is not a switch or "
                                 f"zero ({sorted(bad)}): D7")
            out["starts"][f"{a}|{c}"] = {"preset": starts[c][a], "keys": list(v["settings"]), "overrides": over}
    return out


def menu_from(table, values) -> dict:
    """(Pure.) The menu body from the table and each start's factory values ({(amp, cls): (select, {name: value})})."""
    out = {}
    for a in table["amps"]:
        out[a] = {}
        for c in table["classes"][a]:
            t = table["starts"][f"{a}|{c}"]
            sel, x = values[(a, c)]
            missing = [k for k in t["keys"] if k not in t["overrides"] and k not in x]
            if missing:
                raise SystemExit(f"{a} {c}: the factory start lacks {missing[:3]}: another X version?")
            out[a][c] = {"select": sel, "settings": {k: t["overrides"].get(k, x.get(k)) for k in t["keys"]}}
    return out


def menu_s_bytes(table, factory=FACTORY) -> bytes:
    """menu-S.json's bytes from the user's own factory folder (`song_armb.menu_S` writes json.dumps, no indent)."""
    values = {}
    for k, t in table["starts"].items():
        a, c = k.split("|")
        p = pathlib.Path(factory) / (t["preset"].removeprefix("factory:") + ".xml")
        if not p.exists():
            raise SystemExit(f"the factory start is missing: {p}")
        values[(a, c)] = preset_values(p)
    return json.dumps(menu_from(table, values)).encode()


def write_menu_s(out, table_path, factory=FACTORY, pin=None):
    """Setup's step: menu-S.json from the table and the user's factory folder, written only if it hashes to the pin
    (else D7: the factory values cannot be rebuilt here)."""
    table = read_pinned(table_path, PINS["menu_table"] if pin is None else pin, "menu table")
    if table is None:
        raise SystemExit(f"{table_path} is missing")
    b = menu_s_bytes(table, factory)
    if sha(b) != PINS["menu_s"]:
        raise SystemExit(f"the menu built from {factory} hashes {sha(b)[:12]}, not the sealed {PINS['menu_s'][:12]}: "
                         "the factory starts differ from the sealed X version (D7)")
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_bytes(b)
    tmp.replace(out)
    return sha(b)


# --- build and check (this Mac) --------------------------------------------------------------------------------------------

def computed(data=None) -> dict:
    """Each record's bytes computed from this Mac's sources (the main venv for the GOAT labels; no renders)."""
    from learn import full_controls_c1b as C1B
    from learn import full_controls_c3 as C3
    from learn import knob_ceiling as K

    root = data_root(data)
    st = C3.c2_state()
    menu = json.loads((root / MENU_S).read_text())
    values = {}
    for c in CLASSES:
        for a in AMPS:
            values[(a, c)] = preset_values(pathlib.Path(FACTORY) / (K.START[c][a].removeprefix("factory:") + ".xml"))
    table = menu_table(menu, {c: dict(K.START[c]) for c in CLASSES}, values)
    return {"trained_union": dumps(union_doc(st["sha256"], C3.trained_union(st))),
            "mic_lists": dumps(mics_doc(C1B.compute_mic_lists())),
            "recipe_portable": portable_recipe((root / RECIPE_X).read_bytes()),
            "menu_table": dumps(table)}


def paths(data=None) -> dict:
    root = data_root(data)
    return {"trained_union": root / TRAINED_UNION, "mic_lists": root / MIC_LISTS,
            "recipe_portable": root / RECIPE_PORTABLE, "menu_table": root / MENU_TABLE}


def cmd_build(a):
    got = computed(a.data_dir)
    for k, p in paths(a.data_dir).items():
        if p.exists():
            if p.read_bytes() != got[k]:
                raise SystemExit(f"{p} exists and differs from the computed record: refused (written once)")
            print(f"{k}: exists, equal ({sha(got[k])[:12]})")
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(got[k])
        tmp.replace(p)
        print(f"{k}: written {sha(got[k])}")
    menu = data_root(a.data_dir) / MENU_S
    print(f"menu_s: {sha(menu.read_bytes())}")


def check(data=None) -> dict:
    """{record: {computed, file, pin, equal}} and the menu built from the factory folder against menu-S.json."""
    got = computed(data)
    out = {}
    for k, p in paths(data).items():
        f = sha(p.read_bytes()) if p.exists() else None
        out[k] = {"computed": sha(got[k]), "file": f, "pin": PINS[k], "equal": f == sha(got[k]) == PINS[k]}
    built = menu_s_bytes(json.loads(got["menu_table"]))
    mine = (data_root(data) / MENU_S).read_bytes()
    out["menu_s"] = {"computed": sha(built), "file": sha(mine), "pin": PINS["menu_s"],
                     "equal": built == mine and sha(mine) == PINS["menu_s"]}
    return out


def cmd_check(a):
    out = check(a.data_dir)
    print(json.dumps(out, indent=1))
    if not all(v["equal"] for v in out.values()):
        raise SystemExit("a record is not its computed value or its pin")


def starved_answers(work, sealed, data=None, torch_py=None, tmp=None) -> dict:
    """Zero renders: `product_path answers` on a copy of a sealed work folder under a scratch HOME whose data root holds
    only what answers reads (the adopted model, its runs, the input level), the trained-union record, and menu-S.json
    built by `write_menu_s` from the table and the factory folder: no C2 source, no GOAT source.
    -> {equal: per answers.json field, c2_records_in_scratch, scratch}."""
    import shutil
    import subprocess
    import tempfile

    from learn import pipeline_fix as P

    root = data_root(data)
    a = json.loads((P.out_dir(root) / "adopted-model.json").read_text())
    base = a["model"]["base"]
    need = [f"{PF}/adopted-model.json", f"{PF}/model-input-lufs.json", TRAINED_UNION]
    need += [f"{PF}/runs/{base}-{sd}{x}" for sd in P.SEEDS for x in (".json", "-final.pt")]
    t = pathlib.Path(tempfile.mkdtemp(prefix="anymac-u1-", dir=tmp))
    home = t / "home"
    for rel in need:
        dst = home / "ndsp-presets" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, dst)
    write_menu_s(home / "ndsp-presets" / MENU_S, root / MENU_TABLE)
    w = t / "work"
    w.mkdir()
    for f in ("window.npz", "window.json"):
        shutil.copy2(pathlib.Path(work) / f, w / f)
    cls = json.loads(pathlib.Path(sealed).read_text())["cls"]
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin"}
    r = subprocess.run([torch_py or sys.executable, "-m", "learn.product_path", "answers", str(w), "--cls", cls],
                       cwd=pathlib.Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"answers stopped under the scratch HOME: {r.stderr[-800:]}")
    got = json.loads((w / "answers.json").read_text())
    want = json.loads(pathlib.Path(sealed).read_text())
    keys = ("cls", "gain_db", "model_lufs", "answers", "stem_feat")
    return {"equal": {k: same_json(got.get(k), want.get(k)) for k in keys}, "scratch": str(t),
            "c2_records_in_scratch": (home / "ndsp-presets" / PF / "c2" / "records.json").exists(),
            "goat_units_in_scratch": (home / "ndsp-presets" / PF / "goat" / "units.json").exists()}


def declaration():
    """The ledger's `phase_product_anymac_records` (a test holds the ledger equal)."""
    return {
        "declared": "2026-12-09, the any-Mac plan's U1 with review B3 and N3/N4, and the U0 code review's carry-forward "
                    "(set3's classify never imported where the sources are hidden); zero renders",
        "gate": {"board_entry": "none new: the records let product 0.7.133's entries (brd-rebuild, brd-dyn, brd-model) "
                                "run off this Mac; the delay detector (brd-delay) is the next entry",
                 "product_change": "none on this Mac (sources present: computed as today, checked against the "
                                   "records); on another Mac the answers and the search read the records",
                 "cheapest": "four small records and one table, checked at zero renders, before any bundle",
                 "next": "U2 stages them in the bundle; U5's starved run reads PCF_TABLE",
                 "end_to_end": "the starved answers stage gives the sealed answers.json on both parity songs; the "
                               "board read stays the heard entries'"},
        "records": {"trained_union": {"path": TRAINED_UNION, "sha256": PINS["trained_union"],
                                      "reader": "full_controls_c3.hold_for (via _union_state)"},
                    "mic_lists": {"path": MIC_LISTS, "sha256": PINS["mic_lists"],
                                  "reader": "full_controls_c1b.mic_lists"},
                    "menu_table": {"path": MENU_TABLE, "sha256": PINS["menu_table"],
                                   "reader": "product_records.write_menu_s (setup, standard library)",
                                   "allowed_overrides": list(ALLOWED_OVERRIDES)}},
        "recipe_portable_sha256": PINS["recipe_portable"],
        "recipe_portable": {"path": RECIPE_PORTABLE, "laid_down_as": RECIPE_X, "average": AVERAGE_REL,
                            "rule": "every field of phase_board_x_recipe's recipe but the average's path (never read); "
                                    "direct_stems.recipe_x_refusal accepts either sha256"},
        "menu_s_sha256": PINS["menu_s"],
        "rules": {"sources_present": "computed as today; a record present too must equal it (with order), else refused",
                  "sources_absent": "the record is read, its sha256 pinned; a wrong record refuses",
                  "sources_present_record_absent": "exactly today's behaviour (review N3)",
                  "present_means": {"trained_union": "C2's records.json", "mic_lists": "GOAT's units.json"}},
        "results": {"check": "on this Mac every record equals its computed value and its pin; the menu built from X's "
                             "factory folder through the table equals menu-S.json byte for byte (B3 holds; D7 not "
                             "needed)",
                    "starved_answers": "product_path answers on copies of the two sealed parity work folders, under a "
                                       "scratch HOME with no C2 or GOAT source and menu-S built from the table: "
                                       "cls, gain_db, model_lufs, answers and stem_feat equal the sealed answers.json "
                                       "on both songs",
                    "mic_lists_hidden": "with GOAT's sources hidden the record is read and set3's classify (and "
                                        "goat_ear_page) is never imported (tested)"},
        "unchanged": ["learn/product_path.py", "learn/product_rebuild.py", "scripts/model_preset.py",
                      "board_fx_set.FROZEN_FILES", "board_fx_run.PINNED", "board_rebuild2.GUARD_FILES"],
        "not_here": "the stock DIs, a1/plan.json and ls/s-table.json (the stock-swap plan's)",
        "renders": 0,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_records", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "check"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
    sub.add_parser("declaration")
    m = sub.add_parser("menu-s")
    m.add_argument("--out", required=True)
    m.add_argument("--table", default=None)
    m.add_argument("--factory", default=FACTORY)
    m.add_argument("--data-dir", default=None)
    s = sub.add_parser("starved-answers")
    s.add_argument("work")
    s.add_argument("--sealed", required=True, help="the sealed answers.json")
    s.add_argument("--torch-py", default=None)
    s.add_argument("--data-dir", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        cmd_build(a)
    elif a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "declaration":
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))
    elif a.cmd == "menu-s":
        print(write_menu_s(a.out, a.table or data_root(a.data_dir) / MENU_TABLE, a.factory))
    else:
        print(json.dumps(starved_answers(a.work, a.sealed, a.data_dir, a.torch_py), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
