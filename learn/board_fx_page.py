"""brd-fx's page, Phase 3 (unit U4; `docs/board-plan.md`, section "brd-fx", "Phase 3: the page"; ledger `board`
`phase_board_fx_page`, the Phase 3 declaration with the user's choice of 2026-12-09). The frozen rules are
`learn/board_fx.py` (`page_draw`, `page_size`, `dev_page_rates`, `hold_rule`, `brde_outcome`), the frozen setter
`learn/board_fx_set.py`, the product's stages `learn/board_fx_run.py` (pinned to 0.7.133) and the builds
`learn/board_fx_build.py`. This module adds the page's steps on the page root (<data>/board-fx/page) and changes no
rule: it calls the frozen ones.

    $MAIN -m learn.board_fx_page declare                                  # the declaration (the ledger's row), zero renders
    $MAIN -m learn.board_fx_page draw [--dry-run] --data-dir D            # zero renders; seal phase_board_fx_page_draw
    $MAIN -u -m learn.board_fx_page build [--shard k/3] --data-dir D      # wet twins 2 renders (4 on the first two); dry copied
    $MAIN -m learn.board_fx_page plan --data-dir D                        # zero renders: the forms, the reuse checks (B2)
    $MAIN -u -m learn.board_fx_page separate --data-dir D                 # MSST_PY separations, never beside a render
    $TORCH_PY -u -m learn.board_fx_page rebuild --data-dir D              # C' fold 2 (OMP_NUM_THREADS=2), zero renders
    $MAIN -u -m learn.board_fx_page model [--shard k/3] --data-dir D      # brd-model's P0: about 12 renders a form
    $MAIN -m learn.board_fx_page carriers --data-dir D                    # the class's levelling, zero renders
    $MAIN -u -m learn.board_fx_page search [--shard k/3] --data-dir D     # the product's stage: about 265 renders a form
    $MAIN -u -m learn.board_fx_page set [--shard k/3] --data-dir D        # the frozen setter: at most 52 renders a form
    $MAIN -m learn.board_fx_page entries --data-dir D                     # zero renders; seal both entries
    $MAIN -u -m learn.board_fx_page controls [--shard k/3] --data-dir D   # every song's truth control first: 4 a song
    $MAIN -u -m learn.board_fx_page render [--shard k/3] --data-dir D     # 2 a card letter
    $MAIN -m learn.board_fx_page score --data-dir D                       # zero renders
    $MAIN -m learn.board_fx_page hold [--user-yes WORDS] --data-dir D     # zero renders (B5)
    $MAIN -m learn.board_fx_page page --data-dir D                        # zero renders; seal phase_board_read_brde-1
    $MAIN -m learn.board_fx_page read --answers FILE --data-dir D         # or --held / --stopped: the coded cell
    $MAIN -m learn.board_fx_page outcome --data-dir D                     # for phase_board_read_brde-1_outcome
    $MAIN -m learn.board_fx_page stop --why TEXT --data-dir D             # a technical stop -> page/run/stop.json

Every seal is read from origin/main's ledger. Every compared render (the cards and their truth controls) is
`board_fx_build.render_doc`: a fresh process, one silent prime, the kept render at 0 s (phase_board_fx_tail_amend), so
both letters of a song sit at one preroll; the clip records carry it, and the hold reads it from them. The page, its
key, hold.json and read.json live under <board root>/reads/brde-1/ (the board's reads.jsonl moves its slots); the
songs, entries, clips and scores under the page root. Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_fx as F  # noqa: E402  (stdlib at import)
from learn import board_fx_run as RUN  # noqa: E402  (stdlib at import)

KEY_PAGE = F.KEY + "_page"               # the Phase 3 declaration (2026-12-09): the user's choice and the page's steps
PART = "page"
SCHEMAS = {k: f"board-fx-page-{k}-1" for k in ("plan", "set", "entries", "control", "clip", "hold", "stop")}
RENDER = "silent_render"                 # board_fx_build.render_doc: one silent prime, the kept render at 0 s
REPEAT_FIRST = 2                         # board_fx_build.REPEAT_FIRST: the first two wet twins render their truth twice
ABOUT = {F.PROD: ("the product's preset at 0.7.133 (route.json with brd-model's canonical gate, or brd-model's preset on "
                  "a fallback), every time effect off: brd-fx's opponent on brde-1"),
         F.FX: ("brd-prod's preset with reverb, delay and tremolo set from the song by the frozen setter "
                "(phase_board_fx_freeze's thresholds, SET_RULE)")}

USER = {"date": "2026-12-09", "relayed_by": "the coordinator",
        "page": "the page as declared (PAGE_RULE, SIZE_RULE with CATCH_RULE, capped by the pool)",
        "thin": ("agreed in advance: a BRDE-thin result means 'park, or build more songs', with no re-analysis of "
                 "brde-1's cards, scores or splits")}
THIN_THEN = ("BRDE-thin (the user, 2026-12-09, in advance): park brd-fx, or build more songs for a second page; no "
             "re-analysis of this page")
GATE = {"board_entry": ("brd-fx against brd-prod on brde-1: this codes the page that puts brd-fx on the board (T5), "
                        "on built wet twins and dry controls"),
        "product_change": ("on BRDE-above, the product sets reverb, delay and tremolo from the song (Phase 4, a separate "
                           "plan); otherwise the product's preset is unchanged (time effects off)"),
        "cheapest": ("the page as declared, sized by CATCH_RULE and capped by the pool (no new song is built beyond the "
                     "page's wet twins); the frozen setter as frozen; card renders 2 a letter"),
        "next": ("BRDE-above: Phase 4's plan. BRDE-unknown or BRDE-below: as BRDE_TABLE says. BRDE-thin: park, or build "
                 "more songs (the user, 2026-12-09), no re-analysis. BRDE-held: to the user with F47 and F70. "
                 "BRDE-stopped: the stop to the user"),
        "end_to_end": "yes: song file -> the product's preset -> the setter -> heard against the song on brde-1"}
CHOICES = {
    "1 size": ("n = page_size(catch, false_on, cap) with (catch, false_on) = dev_page_rates(dev's plan, set-dev.json's "
               "rows) (CATCH_RULE, per form) and cap = the pool's DI files less dev's (N5: one form a DI file)"),
    "2 tags": ("a wet song's page tag is wet_tag(row, SEED_PAGE); its kind is its effects joined by '+' in EFFECTS "
               "order; a dry song keeps its own tag"),
    "3 blocks": ("block_settings(the factory file, every effect the file has on, the level, the backing's tempo), as "
                 "dev's resolved_blocks; the draw refuses a block key the dry true preset lacks"),
    "4 builds": ("wet twins by build_wet (2 renders; the first two wet twins repeated, bit-exact); dry songs copied by "
                 "copy_song (zero renders); both under the page root"),
    "5 product": ("dev's stages on every page form (separate, rebuild, model, carriers, search --route auto, pinned to "
                  "0.7.133); a dry crunch song reuses product-parity-crunch's sealed run (B2), checked as dev's "
                  "(reuse_refusal)"),
    "6 setter": ("freeze.json sealed at phase_board_fx_freeze, freeze_refusal None, set-dev.json sealed SET-lean; "
                 "measure_form with dev.json's modes (every passing effect measured as on dev, delay's points included "
                 "though frozen 'never': decide's output does not depend on them); decide at the frozen thresholds, "
                 "apply on brd-prod's preset; a form the setter cannot read (drop_reason, or P's J0 not finite) keeps "
                 "brd-prod's preset"),
    "7 entries": ("brd-prod = prod_doc, brd-fx = apply(P, decide); both scope 'built' over the page's songs under the "
                  "page root, sealed (presets_sha256 and entry.json's sha256) before any card render"),
    "8 one letter": ("no-change songs (brd-fx's preset equal to brd-prod's) by one_letter_keep (at most 3, SEED_PAGE) "
                     "stay as one-letter cards; the rest leave the page and count as ties in the all-songs row only"),
    "9 cards": ("every page song's truth control (the true preset and Cen) first, in one pass before any letter; a "
                "miss on a song whose truth was rendered on the original plugin is a path mismatch (RENDER_PATH_RULE: "
                "the X check, then a declared re-render of its truth on X), never BRDE-stopped; then every letter, "
                "both by render_doc at 0 s through the song's true DI; the clip records carry preroll_s and the "
                "render's name"),
    "10 hold": ("score.json's rows with each letter's preroll_s from its clip record, over the two-letter songs; the "
                "tremolo-flagged songs (tremolo on in brd-fx's preset; brd-prod never has it) left out (B5)"),
    "11 page": ("build_brde_page under the board root (reads/brde-1), the songs' roots the page root; the alone aid; "
                "the board's intro asks for headphones and what the page is played on"),
    "12 read": ("brde_outcome with forms, backing sessions, the tremolo flags, every no-change song and the alone "
                "split; under min_read a void row and no read.json; a hold without the user's yes is read --held "
                "(BRDE-held, no page); a sealed page stop is read --stopped (BRDE-stopped)"),
    "13 scores": "score.json over the songs on the page (the songs left off have no clips)",
}
RUN_ORDER = ("declare (this row: phase_board_fx_page)", "draw (sealed: phase_board_fx_page_draw)",
             "build (wet twins; dry copies)", "plan", "separate", "rebuild", "model", "carriers", "search",
             "set (the frozen setter)", "entries (sealed: phase_board_entry_brd-fx, phase_board_entry_brd-prod)",
             "controls (every page song's truth control, one pass before any letter)", "render", "score", "hold",
             "page (sealed: phase_board_read_brde-1)", "read", "outcome (sealed: "
             "phase_board_read_brde-1_outcome)")
RENDERS = {"builds": "2 a wet twin, 4 on the first two", "product": "about 12 (model) + about 265 (search) an own form",
           "setter": "at most 52 a form", "cards": "2 a letter, 2 letters a song on the page; 4 a song's truth control",
           "expected": ("on the audit's draw (22 wet, 6 dry, 3 dry crunch reused): about 48 + 25 x 277 + 28 x 52 + "
                        "28 x 8, about 8.7k")}
UNCHANGED = ("board_fx.page_draw", "board_fx.page_size", "board_fx.dev_page_rates", "board_fx.hold_rule",
             "board_fx.brde_outcome", "board.BRDE_TABLE", "board_fx_set.FROZEN_FILES (freeze_refusal holds them)")


def page_doc():
    """The code-built part of `phase_board_fx_page` (the ledger holds it; a test holds them equal)."""
    return json.loads(json.dumps({
        "this": KEY_PAGE, "after": [F.KEY_DEV_OUT, F.KEY_FREEZE], "user": USER, "thin_then": THIN_THEN, "gate": GATE,
        "implementer_calls": CHOICES, "order": list(RUN_ORDER), "renders": RENDERS, "unchanged": list(UNCHANGED),
        "keys": {"draw": F.KEY_PAGE_DRAW, "entries": [F.KEY_ENTRY_FX, F.KEY_ENTRY_PROD], "read": F.KEY_READ,
                 "outcome": F.KEY_READ_OUT, "stop": F.KEY_STOP, "read_from": F.SEALS_FROM},
        "schemas": SCHEMAS, "render": RENDER, "pre_s": F.PRE_COMPARE_S, "one_letter_max": F.ONE_LETTER_MAX,
        "thin": B.BRDE_THIN, "code": "learn/board_fx_page.py"}))


def declaration_refusal(entry):
    """(Pure.) Why a page step may not run, or None: origin/main's ledger holds phase_board_fx_page equal to the code's."""
    d = (entry or {}).get(KEY_PAGE)
    if not isinstance(d, dict):
        return f"{F.SEALS_FROM}'s ledger has no {KEY_PAGE}: the Phase 3 declaration first"
    diff = sorted(k for k, v in page_doc().items() if d.get(k) != v)
    return f"{KEY_PAGE} on {F.SEALS_FROM} is not the code's ({diff})" if diff else None


# --- folders ------------------------------------------------------------------------------------------------------------------

def page_root(data=None):
    return F.part_root(PART, data)


def run_root(data=None):
    return page_root(data) / RUN.RUN_DIR


def work(form, data=None):
    return run_root(data) / "work" / form


def form_dir(f, data=None):
    """A form's product folder: its own under the page root, or the reused sealed one (B2, read only)."""
    return RUN.reuse_dir(f["tag"], data) if f.get("reuse") else work(f["form"], data)


def song_path(f, data=None):
    """The song.wav a page form runs from: its copy (dry) or its twin (wet) under the page root."""
    return B.song_dir(f["form"], page_root(data)) / B.SONG_FILES["song"]


def set_path(form, data=None):
    return run_root(data) / "set" / f"{form}.json"


def entries_path(data=None):
    return run_root(data) / "entries.json"


def hold_path(data=None):
    return B.read_dir(F.READ, B.board_root(data)) / "hold.json"


def _entry(entry):
    from learn import product_parity as PP

    return PP.main_entry() if entry is None else entry


# --- the draw (zero renders) --------------------------------------------------------------------------------------------------

def dev_dis_left(pool, dev):
    """(Pure.) The pool's DI files less dev's: the page's cap (N5: one form a DI file)."""
    dev_dis = {s["di"] for s in dev["songs"]}
    return sorted({r["di"] for r in pool if r["di"] not in dev_dis})


def resolve_rows(songs, factory, tempos, seed=F.SEED_PAGE, tables=None):
    """(Pure apart from the pack's enums.) The page draw's rows resolved: a wet row gains its kind (its effects joined by
    '+'), tempo, block (`board_fx.block_settings` at its level and tempo) and page tag (`board_fx.wet_tag` at `seed`);
    a dry row gains an empty block and keeps its own tag. tempos: {source tag: tempo or None}. -> new rows."""
    out = []
    for s in songs:
        r = dict(s)
        if r["form"] == "wet":
            r["effects"] = [e for e in F.EFFECTS if e in r["effects"]]
            r["kind"] = "+".join(r["effects"])
            r["tempo"] = tempos.get(r["tag"])
            r["block"] = F.block_settings(factory[r["file"]], r["effects"], r["level"], r["tempo"], tables)
            r["wet"] = F.wet_tag(r, seed)
            r["page_tag"] = r["wet"]
        else:
            r.update({"effects": [], "kind": "dry", "level": None, "file": None, "tempo": None, "block": None,
                      "page_tag": r["tag"]})
        out.append(r)
    return out


def block_key_refusal(songs, presets):
    """(Pure.) Why some wet row's block holds a key its dry true preset lacks (`board_fx.wet_settings` would refuse at
    the build), or a dry true preset has a time effect on, or None. presets: {source tag: settings}."""
    bad = []
    for s in songs:
        st = presets.get(s["tag"]) or {}
        if F.effects_on(st):
            bad.append(f"{s['tag']}: the dry truth has {F.effects_on(st)} on")
        miss = sorted(k for k in (s.get("block") or {}) if k not in st)
        if miss:
            bad.append(f"{s['tag']}: the block holds {miss[:3]}, the dry preset lacks them")
    return "; ".join(bad) or None


def draw_counts(songs):
    """(Pure.) The page draw's counts: per form and class, the wet levels, the dry crunch songs reused."""
    out = {"wet": {}, "dry": {}, "levels": {}, "effects": {}, "reused": 0}
    for s in songs:
        out[s["form"]][s["cls"]] = out[s["form"]].get(s["cls"], 0) + 1
        if s["form"] == "wet":
            out["levels"][s["level"]] = out["levels"].get(s["level"], 0) + 1
            out["effects"][s["kind"]] = out["effects"].get(s["kind"], 0) + 1
        out["reused"] += bool(s["form"] == "dry" and s["cls"] == "crunch" and s.get("reuse"))
    return out


def page_refusal_rows(page, dev):
    """(Pure.) The frozen draw's refusal (`board_fx.page_draw_refusal`) and its short count, the page tags unique, and
    every page tag (source and page) disjoint from dev's (source, wet and out-of-family)."""
    why = F.page_draw_refusal(page, dev)
    if why:
        return why
    if page.get("short"):
        return f"the page draw is short ({page['short']}): stop, for the coordinator"
    tags = [s["page_tag"] for s in page["songs"]]
    if len(set(tags)) != len(tags):
        return "two page songs share a tag"
    dev_tags = {s.get(k) for s in dev["songs"] for k in ("tag", "wet")} | {
        o.get(k) for o in dev.get("oof") or () for k in ("tag", "oof")}
    shared = sorted(({s["tag"] for s in page["songs"]} | set(tags)) & (dev_tags - {None}))
    if shared:
        return f"page tags shared with dev: {shared[:3]} (B7)"
    if any(s["form"] == "wet" and not s.get("file") for s in page["songs"]):
        return "a wet song without a factory file"
    return None


def frozen_setter(data=None, entry=None):
    """The frozen setter's inputs, or refuse: freeze.json sealed at phase_board_fx_freeze, freeze_refusal None (the
    setter's files are the frozen ones), set-dev.json sealed at phase_board_fx_dev_outcome, SET-lean, and the one the
    freeze names. -> (freeze, its sha256, set-dev.json, its sha256)."""
    from learn import board_fx_set as FS

    entry = _entry(entry)
    sp = FS.set_root(data) / "set-dev.json"
    sd = RUN.sealed(sp, F.KEY_DEV_OUT, entry)
    if sd.get("code") != "SET-lean":
        raise SystemExit(f"the dev cell is {sd.get('code')}: no page (SET-none stops before the freeze)")
    fp = FS.set_root(data) / "freeze.json"
    fz = RUN.sealed(fp, F.KEY_FREEZE, entry)
    why = FS.freeze_refusal(fz)
    if why:
        raise SystemExit(f"the frozen setter: {why}")
    if fz.get("set_dev_sha256") != B.file_sha(sp):
        raise SystemExit("freeze.json does not name the sealed set-dev.json")
    return fz, B.file_sha(fp), sd, B.file_sha(sp)


def power_beside(k, shares=(0.7, 0.8), draws=None):
    """SIZE_RULE's power statement, beside: board.power at the expected two-letter count k for true shares 0.7 and 0.8."""
    if k <= 0:
        return {str(s): 0.0 for s in shares}
    return {str(s): B.power(k, s, draws=draws or B.POWER_DRAWS) for s in shares}


def backing_tempo(s, data=None):
    """A drawn row's backing tempo (`board_fx.tempo_of` on its stored backing; numpy)."""
    import numpy as np

    return F.tempo_of(np.load(B.song_dir(s["tag"], F.song_root(s, data)) / B.SONG_FILES["backing"]))


def dry_preset(s, data=None):
    """A drawn row's dry true preset's settings."""
    return json.loads((B.truth_dir(s["tag"], F.song_root(s, data)) / B.TRUTH_FILES["preset"]).read_text())["settings"]


def make_draw(data=None, entry=None, factory=None, pool=None, dry_run=False, tempo_of=None, preset_of=None):
    """page/draw.json, once (zero renders): the declared rules on the pool less dev, sized by CATCH_RULE, capped by the
    pool, each wet row's block resolved, the frozen setter's hash. -> (doc, sha256 or None on a dry run)."""
    from learn import board_fx_build as FB

    tempo_of = tempo_of or backing_tempo
    preset_of = preset_of or dry_preset

    entry = _entry(entry)
    why = declaration_refusal(entry)
    if why:
        raise SystemExit(why)
    fz, fz_sha, sd, sd_sha = frozen_setter(data, entry)
    dev = FB.sealed_draw(data, entry)
    plan = RUN.load_plan(data)
    pool = F.load_pool(data) if pool is None else pool
    factory = F.load_factory() if factory is None else factory
    catch, false_on = F.dev_page_rates(plan, sd["rows"])
    left = dev_dis_left(pool, dev)
    n, r = F.page_size(catch, false_on, len(left))
    page = F.page_draw(pool, dev, factory, n, false_on)
    tempos = {s["tag"]: tempo_of(s, data) for s in page["songs"] if s["form"] == "wet"}
    page["songs"] = resolve_rows(page["songs"], factory, tempos)
    why = page_refusal_rows(page, dev)
    if why:
        raise SystemExit(f"the page draw breaks its rule: {why}")
    presets = {s["tag"]: preset_of(s, data) for s in page["songs"]}
    why = block_key_refusal(page["songs"], presets)
    if why:
        raise SystemExit(f"the page draw: {why}")
    wet = [s for s in page["songs"] if s["form"] == "wet"]
    expect = len(wet) * catch + (len(page["songs"]) - len(wet)) * false_on
    dev_files = {s["file"] for s in dev["songs"]}
    doc = {"schema": F.SCHEMAS["page-draw"], "seed": F.SEED_PAGE, "rule": F.PAGE_RULE, "size_rule": F.SIZE_RULE,
           "catch_rule": F.CATCH_RULE, "catch": catch, "false_on": false_on, "dry_share": F.dry_share(false_on),
           "cap": len(left), "r": r, "expected_two_letter": expect,
           "power_beside": power_beside(round(expect)), "thin": B.BRDE_THIN,
           "pool": len(pool), "factory_files": len(factory),
           "factory_left": sum(1 for f in factory if f not in dev_files and F.effects_on(factory[f])),
           **page, "counts": draw_counts(page["songs"]),
           "delay_out_of_range": F.delay_out_of_range(wet), "tremolo_out_of_range": F.tremolo_out_of_range(wet),
           "freeze_sha256": fz_sha, "set_dev_sha256": sd_sha, "dev_draw_sha256": B.file_sha(F.part_root("dev", data) /
                                                                                            "draw.json"),
           "dev_plan_sha256": B.file_sha(RUN.run_root(data) / "plan.json"), "declaration": KEY_PAGE, "user": USER,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if dry_run:
        return doc, None
    p = page_root(data) / "draw.json"
    RUN.save_once(p, doc)
    return doc, B.file_sha(p)


def sealed_page_draw(data=None, entry=None):
    """page/draw.json, refused unless phase_board_fx_page is the code's and its sha256 is phase_board_fx_page_draw's."""
    entry = _entry(entry)
    why = declaration_refusal(entry)
    if why:
        raise SystemExit(why)
    return RUN.sealed(page_root(data) / "draw.json", F.KEY_PAGE_DRAW, entry)


# --- the builds (renders) -------------------------------------------------------------------------------------------------------

def first_wet(draw, k=REPEAT_FIRST):
    """(Pure.) The first k wet twins of the draw: their truth is rendered twice (bit-exact)."""
    return {s["wet"] for s in [s for s in draw["songs"] if s["form"] == "wet"][:k]}


def do_build(data=None, shard=(0, 1), log=print, entry=None, make=None, build=None, copy=None):
    """One shard of the page's songs: a wet twin built (`board_fx_build.build_wet`, 2 renders, 4 on the first two), a
    dry song copied (`copy_song`, zero renders), both under the page root. -> renders."""
    from learn import board_build as BB
    from learn import board_fx_build as FB
    from learn import product_parity as PP

    entry = _entry(entry)
    draw = sealed_page_draw(data, entry)
    tail = RUN.read(F.part_root("dev", data) / "tail.json")
    if not (tail or {}).get("passes"):
        raise SystemExit("the X tail check has not passed")
    build = build or FB.build_wet
    copy = copy or FB.copy_song
    make = make or FB.gate(entry)
    first = first_wet(draw)
    renders = 0
    for s in BB.mine(draw["songs"], *shard, key=lambda x: x["page_tag"]):
        if s["form"] == "dry":
            got = copy(s["tag"], F.song_root(s, data), page_root(data))
            log(f"{s['tag']} (dry {s['cls']}): copied {len(got)} files")
            continue
        PP.disk_guard()
        PP.machine_check()
        rec = build(s, page_root(data), F.song_root(s, data), make, repeat=s["wet"] in first)
        renders += int(rec.get("renders") or 0)
        log(f"{s['wet']} ({s['cls']} {s['kind']} {s['level']}): built, renders {rec.get('renders')}")
    return renders


# --- the plan and the product's stages ------------------------------------------------------------------------------------------

def page_forms(draw):
    """(Pure.) One form a page song: its page tag; a dry crunch song reuses its sealed product run (B2)."""
    out = []
    for s in draw["songs"]:
        out.append({"form": s["page_tag"], "of": s["form"], "tag": s["tag"], "root": s["root"], "cls": s["cls"],
                    "effects": list(s.get("effects") or []), "kind": s.get("kind"), "level": s.get("level"),
                    "session": s.get("session"),
                    "reuse": bool(s["form"] == "dry" and s["cls"] == "crunch" and s.get("reuse"))})
    return out


def make_plan(data=None, entry=None):
    """page/run/plan.json, once (zero renders): the forms, each song file's sha256, the reuse checks (B2), the frozen
    setter's hash. -> (plan, sha256)."""
    from learn import board_build as BB
    from learn import product_parity as PP
    from learn import product_parity_crunch as PPC

    entry = _entry(entry)
    draw = sealed_page_draw(data, entry)
    _, fz_sha, _, _ = frozen_setter(data, entry)
    if fz_sha != draw["freeze_sha256"]:
        raise SystemExit("the page draw was sealed with another freeze.json")
    forms = page_forms(draw)
    for f in forms:
        why = BB.song_files_refusal(f["form"], page_root(data))
        if why:
            raise SystemExit(f"page song {why}: `build` first")
    cplan = PP.sealed_plan(data, entry, src=PPC.CRUNCH) if any(f["reuse"] for f in forms) else {"songs": {}}
    for f in forms:
        if f["reuse"]:
            d = RUN.reuse_dir(f["tag"], data)
            why = RUN.reuse_refusal(f["tag"], cplan["songs"].get(f["tag"]), PP.file_inputs(f["tag"], data, PPC.CRUNCH),
                                    RUN.read(d / "route.json"))
            if why:
                raise SystemExit(why)
            f["reused_answer_sha256"] = PP.product_doc(d)[1]
        f["song_sha256"] = B.file_sha(song_path(f, data))
    plan = {"schema": SCHEMAS["plan"], "forms": forms, "draw_sha256": B.file_sha(page_root(data) / "draw.json"),
            "freeze_sha256": fz_sha, "render_path": PP.wanted_path(entry), "product_commit": RUN.PRODUCT_COMMIT,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = run_root(data) / "plan.json"
    RUN.save_once(p, plan)
    return plan, B.file_sha(p)


def load_plan(data=None, entry=None):
    """page/run/plan.json, refused unless the page draw is still the sealed one on origin/main (every step re-reads the
    seal) and the plan is about it."""
    sealed_page_draw(data, entry)
    p = run_root(data) / "plan.json"
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    plan = json.loads(p.read_text())
    if plan["draw_sha256"] != B.file_sha(page_root(data) / "draw.json"):
        raise SystemExit("the plan is not about the page draw on disk")
    return plan


# The product's stages below copy board_fx_run's (separate, rebuild, model, carriers, search) with the page's folders:
# board_fx_run.py is one of the setter's FROZEN_FILES, so parameterising it there would break freeze_refusal. They call
# the same pinned product code (RUN.require_pin) in the same way.

def do_separate(plan, data=None, log=print, run=None):
    RUN.require_pin()
    from learn import board_model as BM
    from learn import board_screen as SC
    from learn import product_parity as PP

    run = run or PP._run
    done = 0
    for f in RUN.own(plan):
        d = work(f["form"], data)
        if (d / "window.json").exists():
            continue
        if B.file_sha(song_path(f, data)) != f["song_sha256"]:
            raise SystemExit(f"{f['form']}: song.wav is not the plan's: a technical stop")
        d.mkdir(parents=True, exist_ok=True)
        BM.wait_renders(log)
        run([SC.MSST_PY, "-m", "learn.product_path", "separate", song_path(f, data), "--out", d, "--start", "0"], log)
        done += 1
    return done


def do_rebuild(plan, data=None, log=print, rebuild=None):
    RUN.require_pin()
    from learn import product_rebuild as PR

    rebuild = rebuild or PR.do_rebuild
    out = {}
    for f in RUN.own(plan):
        d = work(f["form"], data)
        if not (d / "window.json").exists():
            raise SystemExit(f"{f['form']}: not separated")
        out[f["form"]] = rebuild(d, data)
        log(f"{f['form']}: rebuild {'fallback ' + out[f['form']]['fallback'] if out[f['form']].get('fallback') else 'done'}")
    return out


def do_model(plan, shard=(0, 1), data=None, log=print, run=None):
    """brd-model's preset (P0) on each own form, as dev's (`board_fx_run.do_model`). -> forms done."""
    RUN.require_pin()
    from learn import board_screen as SC
    from learn import product_parity as PP

    run = run or PP._run
    done = 0
    for f in RUN.own(plan, shard):
        d = work(f["form"], data)
        if (d / "preset.json").exists():
            continue
        if not (d / "window.json").exists():
            raise SystemExit(f"{f['form']}: not separated")
        PP.disk_guard()
        if not (d / "answers.json").exists():
            run([SC.TORCH_PY, "-m", "learn.product_path", "answers", d, "--cls", f["cls"]], log)
        if not (d / "renders.json").exists():
            PP.model_check()
            run([sys.executable, "-m", "learn.board_realamp_run", "model-render", d, "--path", plan["render_path"]], log)
        run([SC.TORCH_PY, "-m", "learn.product_path", "pick", d], log)
        done += 1
    return done


def do_carriers(plan, data=None, log=print, carrier=None):
    RUN.require_pin()
    from learn import product_rebuild as PR

    carrier = carrier or PR.do_carrier
    out = {}
    for f in RUN.own(plan):
        d = work(f["form"], data)
        rb = RUN.read(d / "rebuild.json")
        if rb is None:
            raise SystemExit(f"{f['form']}: no rebuild")
        out[f["form"]] = {"fallback": "rebuild"} if rb.get("fallback") else carrier(d, levelling=PR.LEVELLING[f["cls"]])
        log(f"{f['form']}: carrier {out[f['form']].get('fallback') or 'done'}")
    return out


def do_search(plan, shard=(0, 1), data=None, log=print, make=None, stage=None):
    """The product's stage (`product_rebuild.do_search`, --route auto as shipped) on every own page form, under the
    render-path gate. -> renders."""
    RUN.require_pin()
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    stage = stage or PR.do_search
    total = 0
    for f in RUN.own(plan, shard):
        d = work(f["form"], data)
        if RUN.read(d / "route.json") is not None:
            continue
        PP.disk_guard()
        PP.machine_check()
        r = stage(d, make=make or PP.gate_for(plan), log=log)
        total += int(r.get("renders") or 0)
        log(f"{f['form']} ({f['of']} {f['cls']}): {r['line']}")
    return total


# --- the frozen setter on the page (renders) ----------------------------------------------------------------------------------------

def set_form(p_doc, why_dropped, measure, thresholds):
    """(Pure apart from `measure`.) The setter on one form: no measurement when the form cannot be read (why_dropped),
    else `measure()` (board_fx_set.measure_form) and the frozen decision. -> {chosen, set, fx settings, record}."""
    from learn import board_fx_set as FS

    rec = None
    if why_dropped:
        chosen = {}
    else:
        rec = measure()
        chosen = {} if rec.get("dropped") else FS.decide(rec, thresholds)
    cand = (rec or {}).get("candidates") or {}
    settings = FS.apply(p_doc["settings"], chosen, cand)
    return {"chosen": chosen, "set": sorted(chosen), "fx_settings": settings, "measure": rec,
            "dropped": why_dropped or (rec or {}).get("dropped")}


def doc_sha(select, settings):
    return hashlib.sha256(B.preset_bytes(B.preset_doc(int(select), settings))).hexdigest()


def measure_at(d, p_doc, modes, make, pre):
    """`board_fx_set.measure_form` on one form's folder, as dev's do_measure calls it: the carrier, the stem, J0 on
    half A against the blanked stem at the rebuild's lag (renders; numpy)."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import board_fx_set as FS
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    x32 = np.load(pathlib.Path(d) / "carrier.npy").astype(np.float32)
    stem = PR.stem_of(d)
    judge = BSR.j0_judge(x32, BCE.blank_truth(stem), RB.LAG, B.SEARCH_HALF)
    PP.disk_guard()
    PP.machine_check()
    return FS.measure_form(p_doc, x32, stem, modes, make, pre, judge)


def do_set(plan, shard=(0, 1), data=None, log=print, make=None, entry=None, measure_of=None):
    """The frozen setter on each page form (at most 52 renders a form): brd-prod's preset (prod_doc), the measurement
    (board_fx_set.measure_form with dev.json's modes, `measure_at`) and the decision at freeze.json's thresholds;
    brd-fx's preset (apply). Refused on freeze_refusal, an unsealed freeze or set-dev, or a dev cell other than
    SET-lean. -> renders."""
    from learn import board_fx_build as FB
    from learn import board_fx_set as FS
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    RUN.require_pin()
    entry = _entry(entry)
    sealed_page_draw(data, entry)
    fz, fz_sha, _, _ = frozen_setter(data, entry)
    if fz_sha != plan["freeze_sha256"]:
        raise SystemExit("the plan names another freeze.json")
    dev = RUN.sealed(RUN.run_root(data) / "dev.json", F.KEY_DEV, entry)
    thresholds = {e: FS.th_in(v) for e, v in fz["thresholds"].items()}
    measure_of = measure_of or measure_at
    make = make or PP.gate_for(plan)
    pre = FB.preroll()
    k, n = shard
    renders = 0
    for i, f in enumerate(plan["forms"]):
        if i % n != k:
            continue
        p = set_path(f["form"], data)
        if p.exists():
            continue
        d = form_dir(f, data)
        route = RUN.read(d / "route.json")
        if route is None:
            raise SystemExit(f"{f['form']}: no route.json: `search` first")
        why = RUN.drop_reason(d)
        if why == "no brd-model preset":
            raise SystemExit(f"{f['form']}: no brd-model preset: a technical stop")
        p_doc = FS.prod_doc(route, PR.model_preset(d))

        got = set_form(p_doc, why, lambda d=d, p_doc=p_doc: measure_of(d, p_doc, dev["modes"], make, pre), thresholds)
        prod_sha = doc_sha(p_doc["select"], p_doc["settings"])
        fx_sha = doc_sha(p_doc["select"], got["fx_settings"])
        rec = {"schema": SCHEMAS["set"], "form": f["form"], "of": f["of"], "cls": f["cls"], "route": route.get("route"),
               "reason": route.get("reason"), "dropped": got["dropped"], "set": got["set"], "chosen": got["chosen"],
               "measure": got["measure"], "prod": {"select": int(p_doc["select"]), "settings": p_doc["settings"],
                                                   "amp": p_doc.get("amp")},
               "fx": {"select": int(p_doc["select"]), "settings": got["fx_settings"]}, "prod_sha256": prod_sha,
               "fx_sha256": fx_sha, "no_change": fx_sha == prod_sha, "freeze_sha256": fz_sha, "preroll_s": pre,
               "renders": int((got["measure"] or {}).get("renders") or 0), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        RUN.save_once(p, json.loads(json.dumps(rec, default=float)))
        renders += rec["renders"]
        log(f"{f['form']} ({f['of']} {f['cls']}): set {got['set'] or 'nothing'}"
            + (f" (not read: {got['dropped']})" if got["dropped"] else ""))
    return renders


# --- the entries (zero renders) -------------------------------------------------------------------------------------------------

def page_board(tags, cls):
    """(Pure.) A board dict over some page songs for `board.write_entry` and `board.score_doc` (open, built)."""
    return {"songs": [{"tag": t, "kind": "built", "status": "open", "class": cls[t]} for t in sorted(tags)]}


def entries_doc(recs, forms):
    """(Pure apart from `random`.) The page's song lists from the set records: no-change songs (brd-fx's preset equal
    to brd-prod's), the one-letter cards kept (`board_fx.one_letter_keep`, at most 3), the songs left off, the songs on
    the page, the two-letter songs, the tremolo-flagged songs (tremolo on in brd-fx's preset) and what was set."""
    no_change = sorted(t for t, r in recs.items() if r["fx_sha256"] == r["prod_sha256"])
    kept = F.one_letter_keep(no_change)
    left_off = sorted(set(no_change) - set(kept))
    on_page = sorted(set(recs) - set(left_off))
    trem = sorted(t for t, r in recs.items() if "tremolo" in F.effects_on(r["fx"]["settings"]))
    return {"no_change": no_change, "one_letter": kept, "left_off": left_off, "on_page": on_page,
            "two_letter": sorted(set(on_page) - set(no_change)), "tremolo": trem,
            "set": {t: recs[t]["set"] for t in sorted(recs)},
            "dropped": {t: recs[t]["dropped"] for t in sorted(recs) if recs[t].get("dropped")},
            "forms": {t: forms[t] for t in sorted(recs)}}


def do_entries(plan, data=None, log=print, entry=None):
    """brd-prod's and brd-fx's entries under the page root (zero renders), written once, and page/run/entries.json."""
    entry = _entry(entry)
    sealed_page_draw(data, entry)
    _, fz_sha, _, _ = frozen_setter(data, entry)
    if entries_path(data).exists():
        raise SystemExit(f"{entries_path(data)} exists: written once")
    recs = {}
    for f in plan["forms"]:
        r = RUN.read(set_path(f["form"], data))
        if r is None:
            raise SystemExit(f"{f['form']}: the setter has not run (`set` first)")
        if r["freeze_sha256"] != fz_sha:
            raise SystemExit(f"{f['form']}: set under another freeze.json")
        recs[f["form"]] = r
    docs = {name: {} for name in F.PAIR}
    for t, r in recs.items():
        docs[F.PROD][t] = B.preset_doc(r["prod"]["select"], r["prod"]["settings"])
        docs[F.FX][t] = B.preset_doc(r["fx"]["select"], r["fx"]["settings"])
        for name, field in ((F.PROD, "prod_sha256"), (F.FX, "fx_sha256")):
            why = B.preset_refusal(docs[name][t])
            if why or hashlib.sha256(B.preset_bytes(docs[name][t])).hexdigest() != r[field]:
                raise SystemExit(f"{name} {t}: {why or 'not the preset the setter recorded'}")
        on = B.time_effects_on(docs[F.PROD][t]["settings"])
        if on:
            raise SystemExit(f"brd-prod {t}: time effects on {on}: stop")
    cls = {f["form"]: f["cls"] for f in plan["forms"]}
    board = page_board(recs, cls)
    commit = B.head_commit()
    out = {}
    for name in (F.PROD, F.FX):
        e, sha = B.write_entry(name, docs[name], ABOUT[name], commit, "built", True, board, page_root(data))
        out[name] = {"presets_sha256": e["presets_sha256"], "sha256": sha}
    lists = entries_doc(recs, {f["form"]: f["of"] for f in plan["forms"]})
    doc = {"schema": SCHEMAS["entries"], **lists, "sure_thin": len(lists["two_letter"]) < B.BRDE_THIN,
           "thin": B.BRDE_THIN, "entries": out, "plan_sha256": B.file_sha(run_root(data) / "plan.json"),
           "freeze_sha256": fz_sha, "renders": sum(r["renders"] for r in recs.values()),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    RUN.save_once(entries_path(data), doc)
    for name, key in ((F.FX, F.KEY_ENTRY_FX), (F.PROD, F.KEY_ENTRY_PROD)):
        log(f"for the ledger's {key}: {json.dumps(out[name])}")
    two = len(lists["two_letter"])
    log(f"page: {len(lists['on_page'])} songs, {two} two-letter, {len(lists['one_letter'])} one-letter, "
        f"{len(lists['left_off'])} left off; entries.json sha256 {B.file_sha(entries_path(data))}"
        + (f"; under {B.BRDE_THIN} two-letter songs the page can only read BRDE-thin ({THIN_THEN})"
           if two < B.BRDE_THIN else ""))
    return doc


def entries_sealed(data=None, entry=None):
    """Both entries under the page root sealed on origin/main (presets_sha256 and entry.json's sha256), and entries.json
    naming them. -> (entries.json, {name: preset docs})."""
    entry = _entry(entry)
    ent = RUN.read(entries_path(data))
    if ent is None:
        raise SystemExit("no entries.json (`entries` first)")
    docs = {}
    for name in F.PAIR:
        e, sha, d = B.load_entry(name, page_root(data))
        why = B.entry_seal_refusal(entry, e, sha)
        if why:
            raise SystemExit(why)
        if ent["entries"][name] != {"presets_sha256": e["presets_sha256"], "sha256": sha}:
            raise SystemExit(f"{name}: entries.json names another entry")
        docs[name] = d
    return ent, docs


# --- the cards (renders) ----------------------------------------------------------------------------------------------------------

def control_record(truth, cen, pre=F.PRE_COMPARE_S):
    """(Pure.) The truth control's record from the two J0 rows (`board.control_refusal`'s rule)."""
    rec = {"truth": truth, "cen": cen, "preroll_s": {"truth": pre, "cen": pre}, "render": RENDER, "renders": 4,
           "share": B.CONTROL_SHARE}
    rec["why"] = B.control_refusal(rec)
    rec["passed"] = rec["why"] is None
    return rec


def page_control(t, parts, root, make, render=None):
    """The truth control for one page song, once (4 renders): the true preset and Cen, each by `render_doc` at 0 s.
    -> the record."""
    from learn import board_fx_build as FB

    p = B.control_path(t, root)
    if p.exists():
        return json.loads(p.read_text())
    render = render or FB.render_doc
    tp = parts["truth_preset"]
    cen = B.cen_preset(tp["amp"], tp["cls"])
    yt = render(make, parts["di"], B.preset_doc(tp["select"], tp["settings"]), F.PRE_COMPARE_S)
    yc = render(make, parts["di"], cen, F.PRE_COMPARE_S)
    rec = {"schema": SCHEMAS["control"], "tag": t,
           **control_record(B.judge_truth(parts["truth"], yt, parts["di"]), B.judge_truth(parts["truth"], yc,
                                                                                          parts["di"])),
           "cen_preset_sha256": hashlib.sha256(B.preset_bytes(cen)).hexdigest(),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


def control_failure(t, place, why):
    """(Pure.) A failed truth control's message. A song whose truth was rendered on the original plugin (place.json
    with no render_path) re-rendered on X is a path mismatch (RENDER_PATH_RULE): it goes to the X check and its truth
    is re-rendered on X by a declared amendment before any of its cards is heard; never a fault, never BRDE-stopped.
    On X it is a technical fault, for the coordinator."""
    if B.render_path_of(place) == B.RENDER_PATH_ORIGINAL:
        return (f"{t}: a PATH MISMATCH, not a fault and not BRDE-stopped: its truth was rendered on the original plugin "
                f"and X's re-render misses the control ({why}). RENDER_PATH_RULE: to the X check; re-render its truth "
                "on X by a declared amendment before any of its cards is heard")
    return f"{t}: THE TRUTH CONTROL FAILED on X ({why}): a technical fault, for the coordinator; no letter rendered"


def do_controls(data=None, shard=(0, 1), log=print, entry=None, make=None, render=None):
    """Every page song's truth control (4 renders a song), one pass before any letter renders: all of the shard's
    songs are checked, then the failures reported together (`control_failure`). Refused unless both entries are
    sealed. -> renders."""
    from learn import board_fx_build as FB
    from learn import product_parity as PP

    RUN.require_pin()
    entry = _entry(entry)
    ent, _ = entries_sealed(data, entry)
    make = make or FB.gate(entry)
    root = page_root(data)
    k, n = shard
    total, bad = 0, []
    for i, t in enumerate(ent["on_page"]):
        if i % n != k:
            continue
        done = B.control_path(t, root).exists()
        if not done:
            PP.disk_guard()
            PP.machine_check()
        parts = B.song_parts(t, root)
        ctl = page_control(t, parts, root, make, render)
        total += 0 if done else ctl["renders"]
        log(f"{t}: truth control {'passed' if ctl['passed'] else 'MISSED'}")
        if not ctl["passed"]:
            bad.append(control_failure(t, parts["place"], ctl["why"]))
    if bad:
        raise SystemExit("\n".join(bad))
    return total


def controls_refusal(tags, root):
    """(Zero renders.) Why a letter may not render yet, or None: every page song's truth control recorded and passed."""
    miss = [t for t in tags if not B.control_path(t, root).exists()]
    if miss:
        return f"no truth control for {miss[:3]} ({len(miss)} songs): run `controls` over every page song first"
    failed = [t for t in tags if not json.loads(B.control_path(t, root).read_text()).get("passed")]
    return f"truth controls missed on {failed[:3]}: see `controls`" if failed else None


def render_card(name, t, doc, root, make, render=None):
    """One letter of one page song (2 renders): `board.render_song`'s body with the render
    `board_fx_build.render_doc` at 0 s (phase_board_fx_tail_amend), the record carrying preroll_s; the song's truth
    control must have passed (`do_controls`). -> record."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_build as BB
    from learn import board_fx_build as FB

    render = render or FB.render_doc
    parts = B.song_parts(t, root)
    cp_ = B.control_path(t, root)
    if not cp_.exists():
        raise SystemExit(f"{t}: no truth control: run `controls` first")
    ctl = json.loads(cp_.read_text())
    if not ctl["passed"]:
        raise SystemExit(control_failure(t, parts["place"], ctl["why"]))
    y = np.asarray(render(make, parts["di"], doc, F.PRE_COMPARE_S), np.float64)
    j0 = B.judge_truth(parts["truth"], y, parts["di"])
    place = parts["place"]
    mix, gtr = BB.mix_candidate(y, place, parts["backing"])
    lufs, bad = B.level_check(parts["ref"], mix)
    if bad:
        raise SystemExit(f"{name} {t}: after levelling {bad} sit more than 0.5 LU off the Song ({lufs}): stop")
    alone_lufs, bad = B.level_check(parts["truth"], gtr)
    if bad:
        raise SystemExit(f"{name} {t}: the guitar alone sits more than 0.5 LU off the true guitar ({alone_lufs}): stop")
    cp, ap, rp = B.clip_paths(name, t, root)
    cp.parent.mkdir(parents=True, exist_ok=True)
    np.save(cp, np.asarray(mix, np.float32))
    np.save(ap, np.asarray(gtr, np.float32))
    rec = {"schema": SCHEMAS["clip"], "entry": name, "tag": t,
           "preset_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(), "render_sha256": AM.audio_sha(y),
           "preroll_s": F.PRE_COMPARE_S, "render": RENDER, "time_effects": B.time_effects_on(doc["settings"]),
           "j0": j0, "cen_j0": ctl["cen"], "held": B.HELD_HALF, "search_half": B.SEARCH_HALF,
           "ln_vs_cen": {h: (math.log(j0[h] / ctl["cen"][h]) if math.isfinite(j0[h]) and j0[h] > 0 else None)
                         for h in ("A", "B")},
           "knobs": B.knob_record(doc, parts["truth_preset"]), "levels_lufs": lufs, "alone_levels_lufs": alone_lufs,
           "mix_mode": place.get("mode"), "renders": 2, "render_path": B.RENDER_PATH, "clip_sha256": B.file_sha(cp),
           "alone_sha256": B.file_sha(ap), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rp.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


def do_render(data=None, shard=(0, 1), log=print, entry=None, make=None, render=None):
    """One shard of the cards: both letters of every song on the page (entries.json's on_page) through the song's true
    DI. Refused unless both entries are sealed and every page song's truth control passed (`do_controls`). -> renders."""
    from learn import board_fx_build as FB
    from learn import product_parity as PP

    RUN.require_pin()
    entry = _entry(entry)
    ent, docs = entries_sealed(data, entry)
    why = controls_refusal(ent["on_page"], page_root(data))
    if why:
        raise SystemExit(why)
    make = make or FB.gate(entry)
    k, n = shard
    total = 0
    for i, t in enumerate(ent["on_page"]):
        if i % n != k:
            continue
        for name in F.PAIR:
            if B.clip_paths(name, t, page_root(data))[2].exists():
                continue
            PP.disk_guard()
            PP.machine_check()
            rec = render_card(name, t, docs[name][t], page_root(data), make, render)
            total += rec["renders"]
            log(f"{name} {t}: J0 A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}; renders so far {total}")
    return total


def do_score(data=None, entry=None):
    """Both entries' score.json over the songs on the page (zero renders), each written once. -> {name: sha256}."""
    ent, _ = entries_sealed(data, entry)
    plan = load_plan(data, entry)
    board = page_board(ent["on_page"], {f["form"]: f["cls"] for f in plan["forms"]})
    out = {}
    for name in F.PAIR:
        e, _, _ = B.load_entry(name, page_root(data))
        p = B.score_json(name, page_root(data))
        if p.exists():
            raise SystemExit(f"{p} exists: written once")
        recs = {t: json.loads(B.clip_paths(name, t, page_root(data))[2].read_text()) for t in ent["on_page"]
                if B.clip_paths(name, t, page_root(data))[2].exists()}
        p.write_text(json.dumps(B.score_doc(e, recs, board), indent=1, default=float) + "\n")
        out[name] = B.file_sha(p)
    return out


# --- the hold (zero renders; B5) --------------------------------------------------------------------------------------------------

def with_prerolls(rows, prerolls):
    """(Pure.) score.json's song rows, each with its letter's preroll_s from the clip record (`board_fx.hold_rule` reads
    it; None where a record is missing, which the hold refuses). prerolls: {tag: preroll_s or None}."""
    return {t: {**(rows.get(t) or {}), "preroll_s": prerolls.get(t)} for t in set(rows) | set(prerolls)}


def clip_prerolls(name, tags, root):
    """{tag: the clip record's preroll_s, or None} for one entry."""
    out = {}
    for t in tags:
        p = B.clip_paths(name, t, root)[2]
        out[t] = json.loads(p.read_text()).get("preroll_s") if p.exists() else None
    return out


def do_hold(data=None, user_yes=None, entry=None):
    """brde-1's hold (B5), once: board_fx.hold_rule over the two-letter songs, each letter's preroll_s from its clip
    record, the tremolo-flagged songs left out -> reads/brde-1/hold.json. With user_yes, on a hold, the user's ask."""
    broot, rid = B.board_root(data), F.READ
    hp = hold_path(data)
    if user_yes:
        if not hp.exists():
            raise SystemExit(f"{hp}: no hold check yet: run `hold` first")
        doc = json.loads(hp.read_text())
        if not doc.get("hold"):
            raise SystemExit("the score does not hold the page: there is nothing to override")
        if doc.get("user_yes"):
            raise SystemExit(f"the user's ask is recorded already: {doc['user_yes']}")
        if B.read_json(rid, broot).exists() or B.key_path(rid, broot).exists():
            raise SystemExit(f"{rid} has a page or a read already: the ask comes before either")
        doc["user_yes"] = {"said": user_yes, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
        B.append_read({"read": rid, "event": "hold-yes", "hold_sha256": B.file_sha(hp)}, broot)
        return doc
    if hp.exists():
        raise SystemExit(f"{hp} exists: the hold is checked once")
    ent, _ = entries_sealed(data, entry)
    root = page_root(data)
    tags = ent["two_letter"]
    scores = {}
    for name in F.PAIR:
        p = B.score_json(name, root)
        if not p.exists():
            raise SystemExit(f"{name}: no score.json (`score` first)")
        scores[name] = with_prerolls({t: r for t, r in (json.loads(p.read_text()).get("songs") or {}).items()
                                      if t in tags}, clip_prerolls(name, tags, root))
    flagged = sorted(set(ent["tremolo"]) & set(tags))
    h = F.hold_rule(scores[F.FX], scores[F.PROD], tags, flagged)
    if h["missing"]:
        raise SystemExit(f"no half-{h['half']} score for {h['missing']}: score both entries first")
    doc = {"schema": SCHEMAS["hold"], "read": rid, "first": F.FX, "second": F.PROD, "tags": sorted(tags), **h,
           "prerolls": {name: {t: scores[name][t]["preroll_s"] for t in sorted(tags)} for name in F.PAIR},
           "user_yes": None, "entries_sha256": B.file_sha(entries_path(data)),
           "scores_sha256": {name: B.file_sha(B.score_json(name, root)) for name in F.PAIR},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "hold", "hold": doc["hold"], "row": doc["row"], "songs": doc["songs"],
                   "hold_sha256": B.file_sha(hp)}, broot)
    return doc


# --- the page (zero renders) ------------------------------------------------------------------------------------------------------

def leak_words(draw):
    """(Pure.) What the page may not show beyond the board's words: every page song's tags, DI file, player and
    backing session, and its factory file."""
    words = set()
    for s in draw["songs"]:
        words |= {str(s.get(k) or "") for k in ("tag", "page_tag", "wet", "di", "who", "session", "file")}
    return {w for w in words if len(w) > 2}


def page_songs(ent, cls):
    """(Pure.) The page's songs in `board_page.build_read_page`'s form."""
    return [{"tag": t, "kind": "built", "class": cls[t], "status": "open"} for t in ent["on_page"]]


def do_page(data=None, entry=None, build=None):
    """brde-1's page (`board_page.build_brde_page`): the songs on the page, the one-letter cards (at most 3), the
    tremolo flags, the alone aid; refused before the hold, on a hold without the user's ask, or on unsealed entries."""
    from learn import board_page as P
    from learn import board_search as S

    entry = _entry(entry)
    broot = B.board_root(data)
    hp = hold_path(data)
    if not hp.exists():
        raise SystemExit(f"{F.READ}: the hold is not checked: run `hold` first (zero renders)")
    hold = json.loads(hp.read_text())
    if S.held_state(hold, bool(hold.get("user_yes"))):
        raise SystemExit(f"BRDE-held ({F.READ}): by the score brd-fx reads decided worse than brd-prod on half "
                         f"{hold.get('half')}: ln(J0 brd-fx / J0 brd-prod) {P._iv(hold.get('row'))}. No page unless "
                         "the user asks (`hold --user-yes \"WORDS\"`); else `read --held`")
    ent, _ = entries_sealed(data, entry)
    if hold.get("entries_sha256") != B.file_sha(entries_path(data)):
        raise SystemExit("hold.json was checked on another entries.json: stop and audit")
    draw = sealed_page_draw(data, entry)
    plan = load_plan(data, entry)
    cls = {f["form"]: f["cls"] for f in plan["forms"]}
    board = B.load_board(broot)
    songs = page_songs(ent, cls)
    roots = {s["tag"]: page_root(data) for s in songs}
    extra = {"hold_sha256": B.file_sha(hp), "entries_sha256": B.file_sha(entries_path(data)),
             "page_draw_sha256": B.file_sha(page_root(data) / "draw.json"), "page_root": f"{F.DATA_DIR}/{PART}",
             "no_change": ent["no_change"], "left_off": ent["left_off"], "two_letter": ent["two_letter"],
             "forms": {t: ent["forms"][t] for t in ent["on_page"]}, "thin_then": THIN_THEN}
    build = build or P.build_brde_page
    build(None, songs, board, broot, roots, one_letter=ent["one_letter"],
          tremolo=sorted(set(ent["tremolo"]) & set(ent["on_page"])), extra=extra, words=leak_words(draw))
    return json.loads(B.key_path(F.READ, broot).read_text())


# --- the read and the outcome (zero renders) ---------------------------------------------------------------------------------------

def coded_only(code, extra):
    """(Pure.) A read.json body for a cell reached without a page (BRDE-held, BRDE-stopped)."""
    return {"read": F.READ, "first": F.FX, "second": F.PROD, **extra, "code": code}


def do_read(data=None, answers_file=None, held=False, stopped=False, entry=None, sim_draws=B.POWER_DRAWS):
    """brde-1's read, once: the coded cell (BRDE_TABLE) by `board_fx.brde_outcome`. --held: the hold holds and the user
    has not asked (no page); --stopped: a sealed page stop. -> read.json's body."""
    from learn import board_page as P
    from learn import board_search as S

    entry = _entry(entry)
    rid, broot = F.READ, B.board_root(data)
    if B.read_json(rid, broot).exists():
        raise SystemExit(f"{rid}: read.json exists: a page is read once")
    kp = B.key_path(rid, broot)
    hp = hold_path(data)
    hold = json.loads(hp.read_text()) if hp.exists() else None
    if held or stopped:
        if kp.exists():
            raise SystemExit(f"{rid} has a page: read its answers")
        if held:
            if not S.held_state(hold, bool((hold or {}).get("user_yes"))):
                raise SystemExit("the hold does not hold (or the user asked to hear the page): no BRDE-held")
            out = F.brde_outcome([], 0, held=True)
            out = coded_only(out["code"], {**out, "hold": hold, "hold_sha256": B.file_sha(hp)})
        else:
            sp = run_root(data) / "stop.json"
            stop = RUN.sealed(sp, F.KEY_STOP, entry)
            out = F.brde_outcome([], 0, stopped=True)
            out = coded_only(out["code"], {**out, "stop": stop, "stop_sha256": B.file_sha(sp)})
        out["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
        B.read_json(rid, broot).parent.mkdir(parents=True, exist_ok=True)
        B.read_json(rid, broot).write_text(json.dumps(out, indent=1, default=str) + "\n")
        B.append_read({"read": rid, "event": "read", "first": F.FX, "second": F.PROD, "code": out["code"]}, broot)
        return out
    if not kp.exists():
        raise SystemExit(f"{rid}: no key")
    why = B.read_once_refusal(B.read_log(broot), rid)
    if why:
        raise SystemExit(why)
    B.require_seal(F.KEY_READ, kp, entry=entry)
    key = json.loads(kp.read_text())
    root = page_root(data)
    why = B.read_path_refusal(key, [broot, root])
    if why:
        raise SystemExit(f"{rid}: {why}")
    from learn import ear_eat as EE      # numpy (bakeoff_render): the answers path only, never --held/--stopped

    raw = pathlib.Path(answers_file).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{answers_file}: build {ex.get('build')}, this page's is {key['build']}")
    answers = ex.get("answers") or {}
    cards = P.read_cards(key, answers, P.j0_of(key, root))
    n_first = P.first_hearings(key["items"])
    got, need = B.answered(cards), B.min_read(n_first)
    if got < need:
        B.append_read({"read": rid, "event": "void", "first": F.FX, "second": F.PROD, "key_sha256": B.file_sha(kp),
                       "first_hearings": n_first, "answered": got, "cant_judge": B.cant_judge(cards),
                       "unanswered": B.unanswered(cards)}, broot)
        raise SystemExit(f"BRDE-void ({rid}): {got} of {n_first} first hearings answered, under {need}: finish the page")
    if hold is None or B.file_sha(hp) != key.get("hold_sha256"):
        raise SystemExit(f"{rid}: hold.json is not the one the page was built on: stop and audit")
    ent = RUN.read(entries_path(data))
    if ent is None or B.file_sha(entries_path(data)) != key.get("entries_sha256"):
        raise SystemExit(f"{rid}: entries.json is not the one the page was built on: stop and audit")
    draw = sealed_page_draw(data, entry)
    forms = {s["page_tag"]: s["form"] for s in draw["songs"]}
    sessions = {s["page_tag"]: s.get("session") for s in draw["songs"]}
    B.answers_path(rid, broot).write_text(raw)
    out = F.brde_outcome(cards, n_first, forms=forms, sessions=sessions, tremolo=key.get("phase_sensitive") or [],
                         no_change=ent["no_change"], sim_draws=sim_draws, alone=P.alone_used(answers))
    out.update({"read": rid, "build": key["build"], "first": key["first"], "second": key["second"],
                "hold": {k: hold.get(k) for k in ("hold", "row", "half", "songs", "flagged_out", "user_yes", "first",
                                                   "second")},
                "hold_sha256": key.get("hold_sha256"), "key_sha256": B.file_sha(kp),
                "answers_sha256": B.file_sha(B.answers_path(rid, broot)), "device": answers.get("device"),
                "loader": answers.get("_loader"), "repeats": P.repeats_agree(key, answers),
                "one_letter": key.get("one_letter") or [], "left_off": ent["left_off"],
                "two_letter_songs": len(ent["two_letter"]), "thin_then": THIN_THEN,
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    B.read_json(rid, broot).write_text(json.dumps(out, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "read", "first": key["first"], "second": key["second"],
                   "key_sha256": out["key_sha256"], "cards": len(key["items"]), "first_hearings": n_first,
                   "answered": got, "code": out["code"], "rows": out["rows"]["all"]}, broot)
    return out


def outcome_lines(r, read_sha):
    """(Pure.) brde-1's outcome: the cell, the deciding row, the rows beside (never deciding), the user's advance
    decision on a thin page, the transfer limits, and the ledger's record."""
    from learn import board_page as P

    cell = B.coded_cell(F.FX, F.PROD, r["code"], rid=F.READ)
    if cell is None:
        raise SystemExit(f"{r['code']} is not a {F.READ} cell")
    out = [f"{r['code']}: {cell['when']}", f"  -> {cell['then']}"]
    if r["code"] == "BRDE-thin":
        out.append(f"  the user's decision, made in advance: {THIN_THEN}")
    if r.get("hold"):
        out.append(P.hold_line({**r["hold"], "first": F.FX, "second": F.PROD}))
    if r.get("stop"):
        out.append(f"the stop: {r['stop'].get('why')}")
    rows = r.get("rows")
    if rows:
        out += ["rows (the all row decides, 90%; the rest beside, never deciding):", P._row_line("all", rows.get("all")),
                P._row_line("clean", rows.get("clean")), P._row_line("crunch", rows.get("crunch"))]
        bs = r.get("beside") or {}
        for name in ("wet", "dry", "alone_used", "alone_not_used"):
            if name in bs:
                out.append(P._row_line(name, bs[name]))
        cs = bs.get("clustered_by_session")
        if cs:
            out.append(f"  clustered by backing session: share {cs.get('share')} (90% {cs.get('lo90')} to "
                       f"{cs.get('hi90')}); {cs.get('reading')}")
        a = bs.get("all_songs")
        if a:
            out.append(f"  all songs, the no-change songs as ties: share {a.get('share')} (90% {a.get('lo90')} to "
                       f"{a.get('hi90')}) on {a.get('songs')} songs ({a.get('no_change')} no-change)")
        out.append(f"  class counts (two-letter cards): {bs.get('class_counts')}; {bs.get('class_note')}")
        out.append(f"  tremolo-flagged songs: {len(bs.get('tremolo_flagged') or [])}")
        out.append(f"answered {r.get('answered')} of {r.get('first_hearings')} first hearings (needed "
                   f"{r.get('min_read')}); can't-judge {r.get('cant_judge')}; one-letter cards "
                   f"{len(r.get('one_letter') or [])}; songs left off (no change) {len(r.get('left_off') or [])}")
        if r.get("power"):
            out.append(f"power: {json.dumps(r['power'], default=str)}")
    if r.get("transfer_limits"):
        out.append("transfer limits (B8):")
        out += [f"  {i}. {t}" for i, t in enumerate(r["transfer_limits"], 1)]
    out.append(f"for the ledger's {F.KEY_READ_OUT}: {json.dumps({'code': r['code'], 'read_sha256': read_sha})}")
    return out


def do_outcome(data=None):
    rj = B.read_json(F.READ, B.board_root(data))
    if not rj.exists():
        raise SystemExit(f"{F.READ} is not read yet")
    return "\n".join(outcome_lines(json.loads(rj.read_text()), B.file_sha(rj)))


# --- the command line -------------------------------------------------------------------------------------------------------------

STEPS = ("declare", "draw", "build", "plan", "separate", "rebuild", "model", "carriers", "search", "set", "entries",
         "controls", "render", "score", "hold", "page", "read", "outcome", "stop")


def cmd(a):
    shard = a.shard or (0, 1)
    if a.cmd == "declare":
        print(json.dumps(page_doc(), indent=1))
    elif a.cmd == "draw":
        doc, sha = make_draw(a.data_dir, dry_run=a.dry_run)
        for s in doc["songs"]:
            print(f"{s['form']:3} {s['cls']:6} {s['page_tag']} {s['kind']:22} {s['level'] or '':8} file "
                  f"{s['file'] or '-'}")
        print(f"n {doc['n']} ({doc['n_wet']} wet, {doc['n_dry']} dry; cap {doc['cap']}); catch {doc['catch']:.3f}, "
              f"false-on {doc['false_on']:.3f}; expected two-letter {doc['expected_two_letter']:.1f}; counts "
              f"{json.dumps(doc['counts'])}; delay out of range {doc['delay_out_of_range']['count']}, tremolo out of "
              f"range {doc['tremolo_out_of_range']['count']}")
        if sha:
            print(f"for the ledger's {F.KEY_PAGE_DRAW}: draw.json sha256 {sha}")
    elif a.cmd == "build":
        print(f"build renders {do_build(a.data_dir, shard)}")
    elif a.cmd == "plan":
        plan, sha = make_plan(a.data_dir)
        print(f"plan: {len(plan['forms'])} forms ({sum(1 for f in plan['forms'] if f['reuse'])} reused); sha256 {sha}")
    elif a.cmd == "stop":
        p = run_root(a.data_dir) / "stop.json"
        RUN.save_once(p, {"schema": SCHEMAS["stop"], "why": a.why, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        print(f"for the ledger's {F.KEY_STOP}: stop.json sha256 {B.file_sha(p)}")
    elif a.cmd in ("separate", "rebuild", "model", "carriers", "search", "set", "entries"):
        plan = load_plan(a.data_dir)
        if a.cmd == "separate":
            print(f"separated {do_separate(plan, a.data_dir)}")
        elif a.cmd == "rebuild":
            do_rebuild(plan, a.data_dir)
        elif a.cmd == "model":
            print(f"modelled {do_model(plan, shard, a.data_dir)}")
        elif a.cmd == "carriers":
            do_carriers(plan, a.data_dir)
        elif a.cmd == "search":
            print(f"search renders {do_search(plan, shard, a.data_dir)}")
        elif a.cmd == "set":
            print(f"setter renders {do_set(plan, shard, a.data_dir)}")
        else:
            do_entries(plan, a.data_dir)
    elif a.cmd == "controls":
        print(f"truth-control renders {do_controls(a.data_dir, shard)}")
    elif a.cmd == "render":
        print(f"card renders {do_render(a.data_dir, shard)}")
    elif a.cmd == "score":
        print(json.dumps(do_score(a.data_dir)))
    elif a.cmd == "hold":
        doc = do_hold(a.data_dir, a.user_yes)
        print(f"hold: {doc['hold']} on {doc['songs']} songs (half {doc['half']}); row {doc['row']}")
    elif a.cmd == "page":
        do_page(a.data_dir)
    elif a.cmd == "read":
        if not (a.answers or a.held or a.stopped):
            raise SystemExit("read needs --answers FILE, --held or --stopped")
        out = do_read(a.data_dir, a.answers, held=a.held, stopped=a.stopped)
        print(f"{F.READ}: {out['code']}")
    elif a.cmd == "outcome":
        print(do_outcome(a.data_dir))


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_fx_page", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=STEPS)
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--shard", type=BB.shard, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--user-yes", default=None)
    ap.add_argument("--answers", default=None)
    ap.add_argument("--held", action="store_true")
    ap.add_argument("--stopped", action="store_true")
    ap.add_argument("--why", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "stop" and not a.why:
        raise SystemExit("stop needs --why")
    cmd(a)


if __name__ == "__main__":
    main()
