"""brd-delay's census and page draw (unit U5; `docs/board-plan.md`, section "brd-delay"; ledger `board`
`phase_board_delay`, `phase_board_delay_page_draw`). Zero renders.

    $MAIN -m learn.board_delay_page census --dry-run --data-dir ~/ndsp-presets   # the supply by tier, the sessions
    $MAIN -m learn.board_delay_page census --data-dir ~/ndsp-presets             # census.json, once
    $MAIN -m learn.board_delay_page draw [--dry-run] --data-dir ~/ndsp-presets   # after the held-out read is sealed

**The census** (TIER_RULE, B7): the supply by tier (the held-out songs, the clean fold-0 DI files less E1e's, the held-out
DI files, dev's; route 3's 31 never opened, not released), the backing sessions a fresh page may use (the pool's four,
brdd-1's new-session candidates; the stem-pairs bank's, brda-1's and E1e's kept sessions out), and, given rates, the
projection (SIZE_RULE) at the point and at the lower bound, after can't-judge answers, and whether route 3 would be
needed.

**The page draw** (PAGE_RULE), sealed before any build: on DLS-page, the held-out songs where the frozen detector made an
on-call (two-letter) and at most 3 one-letter consistency cards; on DLS-fresh, `fresh_rows` fixes the DI files by tier,
the forms (the dry share by `board_fx.dry_share`), the levels (half shipped, half reduced) and each wet song's factory
file from the fresh page's half of the factory split (BLOCK_RULE: the delay module only); the sections, backings and
true presets follow brdd-1's rule once the sessions are sealed (U6). Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_delay as D  # noqa: E402  (stdlib at import)
from learn import board_fx as F  # noqa: E402  (stdlib at import)

BRDD1_SESSIONS = "board-dyn/crunch/rebuild/sessions.json"   # brdd-1's session candidates (read, never written)
FRESH_TIERS = ("fold0-clean", "screen", "dev")               # a fresh page's tiers, in order (route 3 not released)


def page_root(data=None):
    return D.part_root("page", data)


# --- the pool (zero renders) --------------------------------------------------------------------------------------------------

def pool_rows(roots):
    """(Pure.) roots: {root: {"songs": draw.json songs, "folds": folds.json songs}}. -> every song of the four pool roots
    with its DI file, backing session and fold (None when folds.json has no record), sorted by (root, tag)."""
    out = []
    for name in sorted(roots):
        r = roots[name]
        for s in r["songs"]:
            f = r["folds"].get(s["tag"])
            out.append({"tag": s["tag"], "root": name, "cls": s["cls"], "di": s["unit"].split("@")[0],
                        "session": (s.get("lender") or {}).get("session"), "who": s.get("who"),
                        "fold": None if f is None else int(f["fold"])})
    return sorted(out, key=lambda x: (x["root"], x["tag"]))


def pool_units(data=None):
    """The four pool roots' songs (board_fx.ROOTS), every fold."""
    d = pathlib.Path(data or B.DATA).expanduser()
    roots = {}
    for name, rel in F.ROOTS.items():
        roots[name] = {"songs": json.loads((d / rel / "draw.json").read_text())["songs"],
                       "folds": json.loads((d / rel / "rebuild" / "folds.json").read_text())["songs"]}
    return pool_rows(roots)


def held_out_units(page_draw):
    """(Pure.) The held-out set's DI files and sessions only (B1: nothing about any form's effect is kept)."""
    return [{"di": s["di"], "session": s["session"], "cls": s["cls"]} for s in page_draw["songs"]]


# --- the census -----------------------------------------------------------------------------------------------------------------

def tiers_of(pool, held, dev, e1e_dis):
    """(Pure.) TIER_RULE's supply: {tier: sorted DI files}. pool: pool_rows; held: held_out_units; dev: dev draw's songs;
    e1e_dis: E1e's DI files (B2). A DI file sits in its first tier only."""
    e1e = {D.di_name(x) for x in e1e_dis}
    held_dis = sorted({s["di"] for s in held})
    dev_dis = sorted({s["di"] for s in dev})
    f0 = sorted({r["di"] for r in pool if r["fold"] == 0 and r["cls"] == "clean" and D.di_name(r["di"]) not in e1e})
    out, seen = {"held-out": held_dis}, set()
    for name, dis in (("fold0-clean", f0), ("screen", held_dis), ("dev", dev_dis)):
        out[name] = [x for x in dis if x not in seen]
        seen |= set(out[name])
    out["fold0-clean-e1e-out"] = sorted({r["di"] for r in pool if r["fold"] == 0 and r["cls"] == "clean"
                                         and D.di_name(r["di"]) in e1e})
    return out


def sessions_of(pool, brdd1=None, e1e_sessions=(), realamp=()):
    """(Pure.) B7: the backing sessions a fresh page may use. -> {"pool": {session: songs}, "candidates": [{"session",
    "state"}], "out": {why: [sessions]}}."""
    from learn import board_dyn_page as PD

    pool_s = {}
    for r in pool:
        pool_s[r["session"]] = pool_s.get(r["session"], 0) + 1
    e1e = {D.session_name(s) for s in e1e_sessions}
    cand, out = [], {"stem-pairs bank (A7)": list(PD.BANK_SESSIONS), "E1e's kept clips (B2)": sorted(e1e),
                     "brda-1's": sorted(realamp)}
    for s in (brdd1 or {}).get("new") or []:
        name = s.get("session") or pathlib.Path(s.get("dir", "")).name
        pooled = {D.session_name(x) for x in pool_s}
        why = (s.get("refusal") or PD.bank_refusal(name)
               or ("an E1e session (B2)" if D.session_name(name) in e1e else None)
               or ("a pool session already (listed under pool, not new)" if D.session_name(name) in pooled else None))
        cand.append({"session": name, "state": why or "a candidate (heard on a scope card before use)"})
    return {"pool": dict(sorted(pool_s.items())), "candidates": cand, "out": out,
            "note": ("the pool's four sessions are shared with dev and the held-out set (a limit, B2); a fresh page "
                     "takes new sessions by board_backing.SESSION_RULE outside the bank, each heard on a scope card "
                     "(brdd-1's steps)")}


def census_doc(tiers, sessions, rates=None):
    """(Pure.) The census's body: the supply by tier, the fresh supply (route 3 not released), the sessions, and given
    rates ({"catch", "catch_k", "catch_n", "false_on"}) the projection and whether route 3 would be needed."""
    fresh = sum(len(tiers[t]) for t in FRESH_TIERS)
    doc = {"schema": D.SCHEMAS["census"], "tiers": {t: len(v) for t, v in tiers.items()},
           "supply": {"held_out": len(tiers["held-out"]), "fresh": fresh, "route_3_not_released": D.ROUTE3_FILES},
           "tier_rule": D.TIER_RULE, "sessions": sessions, "size_rule": D.SIZE_RULE,
           "size_rows": [dict(r) for r in D.SIZE_ROWS]}
    if rates:
        p = D.projection(rates["catch"], rates["false_on"], fresh, rates.get("catch_k"), rates.get("catch_n"))
        with3 = D.projection(rates["catch"], rates["false_on"], fresh + D.ROUTE3_FILES, rates.get("catch_k"),
                             rates.get("catch_n"))
        doc["projection"] = p
        short, enough = p["cards_after_cj"] < D.FIRE_MIN, with3["cards_after_cj"] >= D.FIRE_MIN
        doc["route_3"] = {"short_without": short, "enough_with": enough, "needed": short and enough,
                          "with_route_3": with3,
                          "note": "the orchestrator's 7.4(b): not released; reported only"}
    return doc


def census(data=None, entry=None, rates=None):
    """The census from disk (zero renders; the held-out draw read for DI files and sessions only)."""
    from learn import board_delay_screen as SC

    d = pathlib.Path(data or B.DATA).expanduser()
    pool = pool_units(data)
    held = held_out_units(json.loads((F.part_root("page", data) / "draw.json").read_text()))
    dev = json.loads((F.part_root("dev", data) / "draw.json").read_text())["songs"]
    clips = SC.e1e_clips()
    kept, _ = D.e1e_keep(clips, [r["di"] for r in pool], [r["session"] for r in pool])
    tiers = tiers_of(pool, held, dev, [c["di"] for c in clips])
    bp = d / BRDD1_SESSIONS
    brdd1 = json.loads(bp.read_text()) if bp.exists() else None
    realamp = []
    try:
        from learn import board_rebuild4_run as P4

        realamp = sorted(P4.realamp_sessions(data))
    except (OSError, ValueError, KeyError, SystemExit):
        realamp = ["(brda-1's sessions not readable here)"]
    ses = sessions_of(pool, brdd1, sorted({c["session"] for c in kept}), realamp)
    return census_doc(tiers, ses, rates)


# --- the page draw --------------------------------------------------------------------------------------------------------------

def held_out_page(read, prod_entry, seed=D.SEED_PAGE):
    """(Pure apart from `random`.) DLS-page's songs: every held-out form the detector switched on is a two-letter song;
    at most 3 of the rest are one-letter cards (board_fx.one_letter_keep); the rest leave the page. prod_entry: the
    sealed brd-prod entry ({"presets_sha256", "sha256"}); the base is STOCK_RULE's held-out one for every song."""
    if read.get("code") != "DLS-page":
        raise SystemExit(f"the held-out read is {read.get('code')}: no held-out page (DLS_TABLE)")
    if not (prod_entry or {}).get("presets_sha256") or not prod_entry.get("sha256"):
        raise SystemExit("no sealed brd-prod entry: the held-out page's base is its presets (STOCK_RULE)")
    on = sorted(f["id"] for f in read["forms"] if f["on"])
    rest = sorted(f["id"] for f in read["forms"] if not f["on"])
    kept = F.one_letter_keep(rest, seed=seed, k=F.ONE_LETTER_MAX)
    return {"schema": D.SCHEMAS["page-draw"], "page": D.READ, "kind": "held-out", "two_letter": on,
            "one_letter": kept, "left_off": sorted(set(rest) - set(kept)), "no_change": rest,
            "rule": D.PAGE_RULE["held_out"], "seed": seed, "thin_now": len(on) < B.BRDL_THIN,
            "base": {"stock": D.STOCK_HELD_OUT, "brd_prod_entry": dict(prod_entry), "songs": "all"}}


def fresh_rows(tiers, n, false_on, page_files, seed=D.SEED_PAGE):
    """(Pure apart from `random`.) DLS-fresh's delay part of the draw: n DI files taken by tier in order (FRESH_TIERS;
    each tier shuffled by seed), one song a DI file; the dry share by board_fx.dry_share; half the wet songs shipped and
    half reduced; each wet song's factory file from the fresh page's files (no twin used them), as evenly as they go.
    -> {"songs": [{"di", "tier", "form", "level", "file"}], "short"}."""
    rng = random.Random(f"{seed}|fresh")
    order = []
    for t in FRESH_TIERS:
        xs = list(tiers.get(t) or [])
        rng.shuffle(xs)
        order += [(x, t) for x in xs]
    take = order[:n]
    n_dry = round(len(take) * F.dry_share(false_on))
    forms = ["dry"] * n_dry + ["wet"] * (len(take) - n_dry)
    rng.shuffle(forms)
    songs = [{"di": di, "tier": t, "form": f} for (di, t), f in zip(take, forms)]
    wet = [s for s in songs if s["form"] == "wet"]
    lv = [F.LEVELS[i % 2] for i in range(len(wet))]
    rng.shuffle(lv)
    files = sorted(page_files)
    rng.shuffle(files)
    for i, (s, v) in enumerate(zip(wet, lv)):
        s["level"] = v
        s["file"] = files[i % len(files)] if files else None
        s["effects"] = ["delay"]
    short = None if len(take) == n else f"{len(take)} DI files for {n} songs"
    return {"songs": songs, "short": short, "n": n, "n_dry": n_dry, "block_rule": D.BLOCK_RULE}


def fresh_refusal(draw, twin_files):
    """(Pure.) Why a fresh draw breaks its rule, or None: a DI file twice, a block file a twin used, levels not half
    and half, a route-3 song."""
    dis = [s["di"] for s in draw["songs"]]
    if len(set(dis)) != len(dis):
        return "a DI file twice"
    if any(s.get("tier") not in FRESH_TIERS for s in draw["songs"]):
        return "a song outside the fresh tiers (route 3 is not released)"
    wet = [s for s in draw["songs"] if s["form"] == "wet"]
    if {s.get("file") for s in wet} & set(twin_files):
        return "a page block's factory file trained the detector (a twin's)"
    k = sum(1 for s in wet if s["level"] == "shipped")
    if abs(k - (len(wet) - k)) > 1:
        return "the levels are not half shipped, half reduced"
    return None


def sealed_read(data=None, entry=None):
    """held-out-read.json, refused unless its sha256 is phase_board_delay_screen_outcome's on origin/main."""
    from learn import board_delay_screen as SC
    from learn import product_parity as PP

    p = SC.held_out_path(data)
    if not p.exists():
        raise SystemExit(f"{p}: no held-out read")
    why = PP.seal_refusal(PP.main_entry() if entry is None else entry, D.KEY_SCREEN_OUT, B.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


def cmd_census(a):
    rates = None
    if not a.dry_run or a.with_read:
        from learn import board_delay_screen as SC

        p = SC.held_out_path(a.data_dir)
        if p.exists():
            r = json.loads(p.read_text())
            c = r.get("counts") or {}
            rates = {"catch": c.get("catch") or 0.0, "catch_k": round((c.get("catch") or 0.0) * (c.get("wet") or 0)),
                     "catch_n": c.get("wet"), "false_on": (r.get("supply") or {}).get("false_on_bank")}
    doc = census(a.data_dir, rates=rates)
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    print(json.dumps({k: doc[k] for k in ("tiers", "supply", "sessions")}, indent=1))
    if "projection" in doc:
        print(json.dumps({"projection": doc["projection"], "route_3": doc["route_3"]}, indent=1, default=float))
    else:
        print("no rates yet: the projection follows the held-out read (SIZE_RULE)")
    if a.dry_run:
        return
    p = page_root(a.data_dir) / "census.json"
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"census.json sha256 {B.file_sha(p)}")


def cmd_draw(a):
    from learn import board_delay_screen as SC

    read = sealed_read(a.data_dir)
    if read["code"] == "DLS-page":
        from learn import board_fx_page as FP

        ent, _ = FP.entries_sealed(a.data_dir)
        doc = held_out_page(read, ent["entries"][F.PROD])
    elif read["code"] == "DLS-fresh":
        raise SystemExit("DLS-fresh: the fresh page's draw (fresh_rows, then brdd-1's sessions and labels) runs with "
                         "U6's sessions step, coded only then")
    else:
        raise SystemExit(f"the held-out read is {read['code']}: no page (DLS_TABLE)")
    doc["read_sha256"] = B.file_sha(SC.held_out_path(a.data_dir))
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    print(json.dumps({k: doc[k] for k in ("two_letter", "one_letter", "left_off", "thin_now")}, indent=1))
    if a.dry_run:
        return
    p = page_root(a.data_dir) / "draw.json"
    if p.exists():
        raise SystemExit(f"{p} exists: drawn once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"for the ledger's {D.KEY_PAGE_DRAW}: draw.json sha256 {B.file_sha(p)}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_delay_page", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("census")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--with-read", action="store_true", help="the projection from a held-out read on disk")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_census)
    q = sub.add_parser("draw")
    q.add_argument("--dry-run", action="store_true")
    q.add_argument("--data-dir", default=None)
    q.set_defaults(fn=cmd_draw)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
