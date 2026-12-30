"""brdd-1's run (ledger `board` `phase_board_dyn_page` and the keys it declares; the rules in `learn/board_dyn_page.py`):
the backing sessions qualified and heard on a scope page, the crunch songs drawn on them (fresh DI files first) and built
(`learn/board_backing.py`), then brdr-3's steps (separate, model, models, preview, preview-gate: the fold rules) and
brd-rebuild's shared steps unchanged, through brdd-1's adapter `PageDyn`, whose one change is the carrier's levelling
(board_dyn_page.LEVELLING, a declared parameter of `board_dyn.carrier_check`).

    $MAIN -m learn.board_dyn_page_run sessions --candidates FILE --data-dir ~/ndsp-presets   # zero renders, once
    $MAIN -m learn.board_dyn_page_run scope --data-dir ~/ndsp-presets                # zero renders: the scope page
    $MAIN -m learn.board_dyn_page_run scope-answers --answers FILE --data-dir ~/ndsp-presets   # then seal _sessions
    $MAIN -m learn.board_dyn_page_run draw --data-dir ~/ndsp-presets                 # zero renders; then seal _draw
    ... with phase_board_dyn_page_go on origin/board (the orchestrator's go after the code review):
    $MAIN -u -m learn.board_dyn_page_run build --shard k/3 --data-dir ~/ndsp-presets # 2 + 4 renders a song
    separate, model, models (seal _models), preview (demucs venv), preview-gate (seal _preview), then the shared steps:
    folds, rebuild-di, carriers, plan (seal _plan), search --first 2, search k/3, answers (seal the entry), render k/3,
    score, hold, page (seal phase_board_read_brdd-1), read, outcome.

The candidates file (private) lists the sessions, in the plan's order: {"stored": [{"session": <name>, "role": "crunch"
or "clean"}], "sessions": [{"dir", "band", "metal": false, "sealed": false}]}. Every file lives under
<data>/board-dyn/crunch/; the page, its key, hold.json and read.json under <board root>/reads/brdd-1/. No numpy or torch
at import.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_backing as BK  # noqa: E402
from learn import board_dyn as D  # noqa: E402
from learn import board_dyn_page as PD  # noqa: E402
from learn import board_rebuild2_run as P2  # noqa: E402
from learn import board_rebuild3 as R3  # noqa: E402
from learn import board_rebuild3_run as P3  # noqa: E402
from learn import board_rebuild4 as R4  # noqa: E402
from learn import board_rebuild4_run as P4  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import carrier_placement as CP  # noqa: E402

save_once, read_json = R.save_once, R.read_json
CANDIDATES = (B.NOW, B.MODEL, B.REBUILD, B.REBUILD2, B.SPLIT, D.DYN)   # the product candidates the board names


def sessions_path(data=None):
    return PD.work_root(data) / "sessions.json"


def sealed_sessions_path(data=None):
    return PD.work_root(data) / "sessions-sealed.json"


def scope_dir(data=None):
    return PD.work_root(data) / "scope"


# --- the gates ------------------------------------------------------------------------------------------------------------

AFTER_PREVIEW_AMEND = ("preview", "preview-gate") + P2.STEPS    # the steps that may meet a no-rebuild song


def preview_amend_refusal(led):
    """(Pure.) Why a step from the preview on may not run, or None: origin/board holds
    phase_board_dyn_page_preview_amend equal to the code's (the no-rebuild fallback, PageDyn.NO_REBUILD_FALLBACK)."""
    d = (led or {}).get(PD.KEY_PREVIEW_AMEND)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {PD.KEY_PREVIEW_AMEND}: the preview's amendment first"
    diff = sorted(k for k, v in PD.preview_amend_declaration().items() if d.get(k) != v)
    return f"{PD.KEY_PREVIEW_AMEND} on {B.BOARD_REF} is not the code's ({diff})" if diff else None


def go_refusal(led):
    """(Pure.) Why a render step may not start, or None: origin/board holds phase_board_dyn_page_go (the
    orchestrator's go after the code review)."""
    rec = (led or {}).get(PD.KEY_GO)
    if not isinstance(rec, dict) or not rec.get("decision"):
        return f"{B.BOARD_REF} has no {PD.KEY_GO}: brdd-1's render steps wait for the orchestrator's go after the review"
    return None


def prior_refusal(led):
    """(Pure.) brdd-1 follows the 14-song cell's sealed DYNC-candidate."""
    o = (led or {}).get(D.KEY_CPRIME14_OUT) or {}
    if o.get("code") != "DYNC-candidate":
        return f"brdd-1 follows {D.KEY_CPRIME14_OUT}'s sealed DYNC-candidate; it holds {o.get('code')!r}"
    return None


def slot_refusal(reads):
    """(Pure.) A7: the second letter is the crunch slot's best when the page is built: brd-model, or a refusal."""
    best = B.current_bests(reads, set(CANDIDATES), start=B.NOW)[("built", "crunch")]
    return None if best == PD.PAIR[1] else f"the crunch slot's best is {best}, not {PD.PAIR[1]}: re-declare the pair"


# --- the sessions (zero renders) ------------------------------------------------------------------------------------------------

def do_sessions(ctx, candidates_file):
    """sessions.json (zero renders), once: each stored session's unused sections with donors (the clean one refused
    when its band is in a K3 fold), and each candidate new session by the session rule, less the stem-pairs bank (A7)
    and brda-1's sessions. -> (doc, sha256)."""
    from learn import board_build as BB
    from learn import preset_ladder as L

    out = sessions_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    d = (ctx.ledger() or {}).get(PD.KEY_TRIM)
    if not isinstance(d, dict) or any(d.get(k) != v for k, v in PD.trim_declaration().items()):
        raise SystemExit(f"{PD.KEY_TRIM} on {B.BOARD_REF} is missing or not the code's declaration")
    cand = json.loads(pathlib.Path(candidates_file).read_text())
    k3 = P3.k3_doc(ctx)
    pages = P4.earlier_songs(ctx)
    used = {s["lender"]["section"] for ss in pages.values() for s in ss if (s.get("lender") or {}).get("section")}
    _, _, lends, _ = B.inventory()
    draw = json.loads(B.draw_json(ctx.root).read_text())
    units, _, _ = BB.stored_inputs(draw)
    builds = {u for u, ru in units.items() if L.build_path(B.LADDER_EXPOSURE, ru).exists()}
    stored = []
    for i, c in enumerate(cand.get("stored") or []):
        ses = c["session"]
        row = {"id": f"s{i + 1}", "mode": "stored", "session": ses, "band": None, "role": c.get("role"),
               "k3_band": BK.band_in_k3(None, ses, k3), "slots": P4.stored_slots(ses, lends, used, builds)}
        row["refusal"] = (f"{len(row['slots'])} free sections" if len(row["slots"]) < PD.PER_SESSION else
                          ("the stored clean session's band is in a K3 fold" if c.get("role") == "clean"
                           and row["k3_band"] else None))
        stored.append(row)
    taken = P4.realamp_sessions(ctx.data)
    new = []
    for i, c in enumerate(cand.get("sessions") or []):
        name = pathlib.Path(c["dir"]).name
        why = PD.bank_refusal(name) or PD.bank_refusal(c.get("band")) or (
            "brda-1's session" if name in taken else None)
        if why:
            new.append({"id": f"n{i + 1}", "dir": c["dir"], "session": name, "refusal": why})
            continue
        m = BK.session_meta(c["dir"], c.get("band"), c.get("sealed"), c.get("metal"), k3, trim=True)   # TRIM_RULE
        new.append({"id": f"n{i + 1}", "dir": c["dir"], "mode": "new-session", **m,
                    "slots": [{"start_s": s} for s in m.get("windows") or []]})
    doc = {"schema": PD.SCHEMAS["sessions"], "rule": BK.SESSION_RULE, "trim_rule": BK.TRIM_RULE,
           "plan": PD.SESSION_PLAN, "stored": stored,
           "new": new, "candidates_sha256": B.file_sha(candidates_file), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def qualified_new(doc):
    return [s for s in doc["new"] if s.get("mode") == "new-session" and not s.get("refusal")]


def do_scope(ctx):
    """The scope page (zero renders): one card a qualified new session. -> key."""
    doc = read_json(sessions_path(ctx.data))
    if doc is None:
        raise SystemExit("no sessions.json (`sessions` first)")
    d = scope_dir(ctx.data)
    if (d / "key.json").exists():
        raise SystemExit(f"{d / 'key.json'} exists: a rebuild hides the listener's stored answers")
    clips = {s["id"]: P4.window_clip(s, s["slots"][0]["start_s"]) for s in qualified_new(doc)}
    if not clips:
        raise SystemExit("no new session qualifies: the page runs on the stored sessions alone (say so)")
    key = BK.write_scope(d / "page", clips, PD.DRAW_SEED)
    key["sessions_sha256"] = B.file_sha(sessions_path(ctx.data))
    (d / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    return key


def final_sessions(doc, keep):
    """(Pure.) The sessions the page uses: the stored ones that qualify, then the new sessions the scope page kept, in
    the candidates' order, at most PD.SESSIONS."""
    out = [s for s in doc["stored"] if not s.get("refusal")]
    out += [s for s in qualified_new(doc) if s["id"] in set(keep)]
    return out[:PD.SESSIONS]


def do_scope_answers(ctx, answers_file=None):
    """The scope verdicts and the sessions the page uses (zero renders), once: sessions-sealed.json. Without a scope
    page (no new session qualified) the stored sessions alone, said so. -> (doc, sha)."""
    from learn import ear_eat as EE

    out = sealed_sessions_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    doc = read_json(sessions_path(ctx.data))
    v = {"keep": [], "note": "no scope page: no new session qualified"}
    if answers_file:
        key = json.loads((scope_dir(ctx.data) / "key.json").read_text())
        if key.get("sessions_sha256") != B.file_sha(sessions_path(ctx.data)):
            raise SystemExit("the scope page was built on another sessions.json")
        raw = pathlib.Path(answers_file).read_text()
        ex = EE.stored_answers(raw)
        if ex.get("build") != key["build"]:
            raise SystemExit(f"{answers_file}: build {ex.get('build')}, the page's is {key['build']}")
        v = BK.scope_verdicts(key, ex["answers"])
        (scope_dir(ctx.data) / "answers.json").write_text(raw)
    final = final_sessions(doc, v["keep"])
    if len(final) < PD.MIN_SESSIONS:
        raise SystemExit(f"{len(final)} sessions pass, under {PD.MIN_SESSIONS}: no page (to the orchestrator)")
    body = {"schema": PD.SCHEMAS["sessions"], "sessions_sha256": B.file_sha(sessions_path(ctx.data)),
            "verdicts": v, "sessions": final, "count": len(final), "songs": len(final) * PD.PER_SESSION,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body)
    return body, B.file_sha(out)


def sealed_sessions(ctx):
    p = sealed_sessions_path(ctx.data)
    why = B.seal_refusal(ctx.ledger(), PD.KEY_SESSIONS, B.file_sha(p) if p.exists() else None)
    if why:
        raise SystemExit(f"brdd-1's sessions: {why}")
    return json.loads(p.read_text())


# --- the draw (zero renders) ----------------------------------------------------------------------------------------------------

def draw_gate_refusal(led):
    """(Pure.) The draw's gate (the review's amendment 1): the page's amended declaration on origin/board equal to the
    code's, and the 14-song cell's sealed DYNC-candidate; not the go (the draw's counts come before it)."""
    d = (led or {}).get(PD.KEY_AMEND)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {PD.KEY_AMEND}: the declaration first"
    diff = sorted(k for k, v in PD.declaration().items() if d.get(k) != v)
    if diff:
        return f"{PD.KEY_AMEND} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return prior_refusal(led)


def cell_files(ctx, pages):
    """The DI files of the 14-song cell's songs (board_dyn.STORED_RULE on the board and screen roots' sealed brd-rebuild
    entries; no score is read): the selection set of the review's amendment 4 i."""
    from learn import board_search as S

    out = set()
    for page, root in (("board", ctx.root), ("screen", S.screen_root(ctx.data))):
        e = json.loads(B.entry_json(B.REBUILD, root).read_text())
        tags = set(D.stored_songs(pages[page], e, "crunch"))
        out |= {s["cluster"] for s in pages[page] if s["tag"] in tags}
    return out

def crunch_rows(pages, units):
    """(Pure.) The draw's DI rows: fresh (a crunch DI file no earlier page drew, at its first eligible unit) and reused
    (an earlier page's crunch song's DI file at the unit drawn, still eligible; its former lender session). -> (fresh,
    reused, left out)."""
    drawn = {s["cluster"] for ss in pages.values() for s in ss}
    by_unit = {u["unit"]: u for u in units}
    fresh, seen = [], set()
    for u in sorted((u for u in units if u["cls"] == "crunch"), key=lambda x: x["unit"]):
        if u["cluster"] in drawn or u["cluster"] in seen:
            continue
        seen.add(u["cluster"])
        fresh.append(dict(u))
    reused, left = [], {}
    for page, songs in pages.items():
        for s in songs:
            if s.get("cls") != "crunch" or s["cluster"] in seen:
                continue
            u = by_unit.get(s["unit"])
            if u is None:
                left["no longer eligible"] = left.get("no longer eligible", 0) + 1
                continue
            seen.add(s["cluster"])
            reused.append({**u, "former": {"session": (s.get("lender") or {}).get("session"), "tag": s["tag"],
                                           "page": page}})
    return fresh, reused, left


def do_draw(ctx):
    """draw.json under brdd-1's root (zero renders), once. -> (doc, sha256)."""
    from learn import board_screen as SC

    p = P3.draw_path(ctx.data, ctx.pg)
    if p.exists():
        raise SystemExit(f"{p} exists: the draw is written once")
    led = ctx.ledger()
    why = draw_gate_refusal(led)
    if why:
        raise SystemExit(why)
    ses = sealed_sessions(ctx)["sessions"]
    pages = P4.earlier_songs(ctx)
    pool, labels, lends, info = B.inventory()
    units, _, _ = B.draw_pool(pool, labels, lends)
    fresh, reused, left = crunch_rows(pages, units)
    fresh, reused, tcounts = PD.label_filter(fresh, reused, labels)
    n_out = tcounts.pop("out")
    earlier = [s for ss in pages.values() for s in ss]
    used_pairs = {(s["cluster"], s["label"]["unit"], s["label"]["amp"]) for s in earlier}
    d = PD.draw_page(fresh, reused, ses, used_pairs, {(s["label"]["unit"], s["label"]["amp"]) for s in earlier})
    why = PD.draw_refusal(d, used_pairs) or R4.fold2_refusal(d["songs"], P3.k3_doc(ctx))   # amendment 3
    if why:
        raise SystemExit(f"brdd-1's draw breaks its rule: {why}")
    over = B.drawn_overlap(d["songs"], pool, {u["unit"]: u["sealed"] for u in pool})
    if any(over.values()):
        raise SystemExit(f"a brdd-1 unit is on a sealed list: {over}")
    p1 = {s["cluster"] for s in earlier if s.get("cls") == "crunch"}
    d.update({"schema": PD.SCHEMAS["draw"], "page": PD.READ, "inventory": info, "left_out": left,
              "reused_p1_p3": sorted(s["tag"] for s in d["songs"] if s["cluster"] in p1),
              "selection_set": sorted(s["tag"] for s in d["songs"] if s["cluster"] in cell_files(ctx, pages)),
              "shared_truths": sorted(s["tag"] for s in d["songs"] if (s["label"]["unit"], s["label"]["amp"]) in
                                      {(x["label"]["unit"], x["label"]["amp"]) for x in earlier}),
              "truth_label_exclusions": {"Silent Waves or Drowning (by path)": n_out, **tcounts},
              "sessions_sha256": B.file_sha(sealed_sessions_path(ctx.data)),
              "ledger": f"{B.LEDGER_ID} {PD.KEY_DRAW}", "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")
    return d, B.file_sha(p)


# --- the build (renders) --------------------------------------------------------------------------------------------------------

def do_build(ctx, shard=(0, 1)):
    """One shard of brdd-1's songs (2 renders: the truth) and each truth control (4), under the draw's seal
    (brdr-4's build, on this page's sessions). -> (renders, failed controls)."""
    import numpy as np

    from learn import board_build as BB
    from learn import pretrain_set as PS
    from learn import song_bank as SB

    draw = P3.draw_doc(ctx)
    ses = {s["id"]: s for s in sealed_sessions(ctx)["sessions"]}
    ctx.machine_check()
    units, lab, lends = BB.stored_inputs(draw)
    recipe = BB.Recipe()
    renders, failed = 0, []
    for s in BB.mine(draw["songs"], shard[0], shard[1]):
        ctx.disk_guard()
        t = s["tag"]
        if not BB.place_path(t, ctx.sroot).exists():
            lb = lab.get((s["label"]["unit"], s["label"]["amp"]))
            if lb is None or lb["sha"] != s["label"]["sha"] or lb["output_key"] != s["label"]["key"]:
                raise SystemExit(f"{t}: its true preset is not the drawn label any more")
            place, backing = P4.song_parts_of(s, ses[s["session_id"]], units, lends, recipe)
            prt = units[s["unit"]]["prt"]
            di32 = SB.measure(PS.section_audio(prt["di_path"], prt["start_s"])).astype(np.float32)
            got = BK.build_song(s, place, backing, lb, di32, ctx.sroot)
            renders += got["renders"]
            ctx.log(f"{t}: built ({s['mode']}); guitar-to-rest {got['target_to_rest_db']:.2f} dB")
        had = B.control_path(t, ctx.sroot).exists()
        ctl = B.truth_control(t, B.song_parts(t, ctx.sroot), ctx.sroot)
        renders += 0 if had else 4
        if not ctl["passed"]:
            failed.append(t)
    return renders, failed


# --- brdd-1's adapter -------------------------------------------------------------------------------------------------------------

class PageDyn(P4.Page4):
    """brdd-1 for brdr-3's steps and the shared steps: its keys, root, schemas and declaration, the entry brd-dyn with
    its recipe, the carrier's levelling (LEVELLING, the one change), its gate (the 14-song cell, then the go), its
    outcome (BRDD1_TABLE, keyed by brdd-1) with its beside rows, and no pooled row."""
    READ, KEY, KEY_PLAN, KEY_STOP, KEY_ENTRY = PD.READ, PD.KEY_AMEND, PD.KEY_PLAN, PD.KEY_STOP, PD.KEY_ENTRY
    KEY_READ, KEY_READ_OUT, KEY_DRAW = PD.KEY_READ, PD.KEY_READ_OUT, PD.KEY_DRAW
    KEY_MODELS, KEY_PREVIEW = PD.KEY_MODELS, PD.KEY_PREVIEW
    SCHEMAS, SPARES, HOLD_RULE = PD.SCHEMAS, 0, PD.HOLD_RULE
    ENTRY, PAIR, RECIPE, ENTRY_FIELD = PD.ENTRY, PD.PAIR, PD.RECIPE, "dyn"
    LEVELLING = PD.LEVELLING
    PLACEMENT = CP.ENVELOPE                    # as sealed (`board_rebuild2_run.placement_of`)
    NO_REBUILD_FALLBACK = True                 # phase_board_dyn_page_preview_amend: a near-silent stem's rebuild
    ABOUT_REBUILD = ("brd-dyn: brd-rebuild's search (C2's staging, the J0 judge on half A, lag 0, 200 / 16 / 48) through "
                     "a dry guitar rebuilt from the song's own X-LANCE stem by October C′ (brd-rebuild's fold rules), "
                     "levelled by the LUFS step only (crunch; the carrier rule's other checks unchanged), against that "
                     "stem, from brd-model's preset on brd-model's amp; dry; built songs only. A song whose carrier "
                     "fails keeps brd-model's preset (fallbacks)")
    ABOUT_MODEL = ("brd-model on brdd-1's crunch songs: the product's model path at 0.7.130 (product_path answers, "
                   "render, pick), sealed in models.json (phase_board_dyn_page_models)")
    screen_root, work_root = staticmethod(PD.root), staticmethod(PD.work_root)

    def declaration(self):
        return PD.declaration()

    def stop_record(self, reason, numbers, step):
        return {**R3.stop_record3(reason, numbers, step), "code": "BRDD-stopped", "page": PD.READ}

    def prior_refusal(self, led):
        return prior_refusal(led) or go_refusal(led)

    def carrier_checks(self, x, gin):
        """The one declared change to brd-rebuild's run: the carrier's levelling (board_dyn.carrier_check)."""
        return D.carrier_check(x, gin, self.LEVELLING, placement=P2.placement_of(self))

    def pooled_cards(self, ctx):
        return []

    def outcome(self, cards, n_first, **kw):
        return PD.brdd1_outcome(cards, n_first, **kw)

    def outcome_kw(self, ctx, key):
        d = P3.draw_doc(ctx)
        hp = P2.hold_path(ctx.root, self)
        hold = json.loads(hp.read_text()) if hp.exists() else {}
        return {"sessions": {s["tag"]: s["session_id"] for s in d["songs"]},
                "fresh": [s["tag"] for s in d["songs"] if s["fresh"]], "reused_p1": d.get("reused_p1_p3") or [],
                "tally": (hold.get("beside") or {}).get("move_tally"), "flagged": sorted(key.get("flagged") or []),
                "selection": d.get("selection_set") or [], "shared_truths": d.get("shared_truths") or []}

    def outcome_lines(self, r):
        """brdd-1's beside rows next to the cell (the review's amendment 4): the fresh-DI songs, the selection set, the
        earlier pages' crunch DI files and the shared truths, each never deciding."""
        out = [f"home ground: {PD.PAGE_HOME_GROUND}"]
        for name, label in (("fresh_dis", "fresh DI files (one GOAT player's)"),
                            ("selection_set_dis", "the 14-song cell's DI files (the selection set)"),
                            ("reused_earlier_crunch_dis", "any earlier page's crunch DI files"),
                            ("shared_truths", "true presets an earlier page also used")):
            row = (r.get("beside") or {}).get(name)
            if row:
                out.append(f"{label}, beside, never deciding (90%): share {row.get('share')} [{row.get('lo90')}, "
                           f"{row.get('hi90')}] on {row.get('cards')} songs; {row.get('reading')}")
        return out

    def extra_groups(self, ctx, tags, draw):
        out = {}
        for t in tags:
            s = draw.get(t) or {}
            if s.get("amp"):
                out.setdefault(f"amp {s['amp']}", []).append(t)
            if s.get("session_id"):
                out.setdefault(f"session {s['session_id']}", []).append(t)
            out.setdefault("fresh DI" if s.get("fresh") else "reused DI", []).append(t)
        return out


PAGE = PageDyn()
PRE_STEPS = ("sessions", "scope", "scope-answers", "draw", "build", "separate", "model", "models", "preview",
             "preview-gate")
GATED = ("build", "separate", "model", "search", "render", "page")   # renders, or the sitting: after the go


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_dyn_page_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in PRE_STEPS:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name == "build":
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "sessions":
            p.add_argument("--candidates", required=True)
        if name == "scope-answers":
            p.add_argument("--answers", default=None)
    P2.add_step_args(sub)
    a = ap.parse_args(argv)
    ctx = P2.Ctx(data=a.data_dir, log=lambda m: print(m, flush=True), pg=PAGE)
    if a.cmd in GATED:
        why = prior_refusal(ctx.ledger()) or go_refusal(ctx.ledger())
        if why:
            raise SystemExit(why)
    if a.cmd in AFTER_PREVIEW_AMEND:
        why = preview_amend_refusal(ctx.ledger())
        if why:
            raise SystemExit(why)
    if a.cmd == "page":
        why = slot_refusal(B.read_log(ctx.root))
        if why:
            raise SystemExit(why)
    if a.cmd not in PRE_STEPS:
        return P2.run_step(a, PAGE)
    tag = PD.READ.upper()
    if a.cmd == "sessions":
        doc, sha = do_sessions(ctx, a.candidates)
        print(f"{tag} SESSIONS DONE: stored {[(s['id'], len(s['slots']), s.get('refusal')) for s in doc['stored']]}; "
              f"new {[(s['id'], s.get('refusal')) for s in doc['new']]}; sessions.json sha256 {sha}")
    elif a.cmd == "scope":
        key = do_scope(ctx)
        print(f"{tag} SCOPE PAGE DONE: build {key['build']}, {len(key['items'])} cards")
    elif a.cmd == "scope-answers":
        doc, sha = do_scope_answers(ctx, a.answers)
        print(f"{tag} SESSIONS: {doc['count']} sessions, {doc['songs']} songs; for {PD.KEY_SESSIONS}: sha256 {sha}")
    elif a.cmd == "draw":
        d, sha = do_draw(ctx)
        print(f"{tag} DRAW DONE: {len(d['songs'])} songs ({d['counts']}), spread {d['spread']['sessions']}; for "
              f"{PD.KEY_DRAW}: draw_sha256 {sha}")
    elif a.cmd == "build":
        n, failed = do_build(ctx, a.shard)
        print(f"{tag} BUILD DONE {a.shard[0]}/{a.shard[1]}: {n} renders; truth controls failed: {failed or 'none'}")
    elif a.cmd == "separate":
        print(f"{tag} SEPARATE DONE: {P3.do_separate(ctx)} songs separated")
    elif a.cmd == "model":
        print(f"{tag} MODEL DONE: {P3.do_model(ctx)} songs")
    elif a.cmd == "models":
        doc, sha = P3.do_models(ctx)
        print(f"{tag} MODELS DONE: {len(doc['songs'])} presets; for {PD.KEY_MODELS}: sha256 {sha}")
    elif a.cmd == "preview":
        doc, sha = P3.do_preview(ctx)
        print(f"{tag} PREVIEW DONE: {len(doc['songs'])} songs; preview-record.json sha256 {sha}")
    elif a.cmd == "preview-gate":
        doc, sha = P3.do_preview_gate(ctx)
        print(f"{tag} PREVIEW GATE DONE: folds {doc['counts']}, fallbacks {len(doc['fallbacks'])}; for "
              f"{PD.KEY_PREVIEW}: sha256 {sha}")


if __name__ == "__main__":
    main()
