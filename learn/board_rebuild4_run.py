"""brdr-4's run (ledger `board` `phase_board_rebuild_page4_code` and the keys it declares; the rules in
`learn/board_rebuild4.py`): the backing sessions qualified and heard on a scope page, the clean songs drawn on them and
built (`learn/board_backing.py`), then page 3's steps (separate, model, models, preview, preview-gate) and brd-rebuild's
shared steps unchanged, through brdr-4's adapter `Page4`.

    $MAIN -m learn.board_rebuild4_run backing-check --data-dir ~/ndsp-presets       # zero renders: the mix code's check
    $MAIN -m learn.board_rebuild4_run sessions --candidates FILE --data-dir ~/ndsp-presets   # zero renders, once
    $MAIN -m learn.board_rebuild4_run scope --data-dir ~/ndsp-presets                # zero renders: the scope page
    $MAIN -m learn.board_rebuild4_run scope-answers --answers FILE --data-dir ~/ndsp-presets   # then seal _sessions
    $MAIN -m learn.board_rebuild4_run draw --data-dir ~/ndsp-presets                 # zero renders; then seal _draw
    $MAIN -u -m learn.board_rebuild4_run build --shard k/3 --data-dir ~/ndsp-presets # 2 + 4 renders a song
    ... with phase_board_rebuild_page4_go on origin/board (amendment 8): separate, model, models (seal _models), preview
    (demucs venv), preview-gate (seal _preview), then the shared steps as brdr-3's: folds, rebuild-di, carriers, plan
    (seal _plan), search --first 2, search k/3, answers (seal _entry), render k/3, score, hold, page (seal
    phase_board_read_brdr-4), read, outcome.

The candidates file (private) lists the new sessions to try, in the plan's order of preference: {"sessions": [{"dir",
"band", "metal": false, "sealed": false}], "stored": {"session": <the main crunch lender session's name>}}. Sessions
brda-1's intake uses are left to T-C (its first call). Every file lives under <data>/board-clean4/; the page, its key,
hold.json and read.json under <board root>/reads/brdr-4/. No numpy or torch at import.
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
from learn import board_backing as BK  # noqa: E402
from learn import board_rebuild2_run as P2  # noqa: E402
from learn import board_rebuild3 as R3  # noqa: E402
from learn import board_rebuild3_run as P3  # noqa: E402
from learn import board_rebuild4 as R4  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import carrier_placement as CP  # noqa: E402

save_once, read_json = R.save_once, R.read_json


def sessions_path(data=None):
    return R4.work_root(data) / "sessions.json"


def sealed_sessions_path(data=None):
    return R4.work_root(data) / "sessions-sealed.json"


def scope_dir(data=None):
    return R4.work_root(data) / "scope"


# --- the gate (amendment 8) ---------------------------------------------------------------------------------------------------

def go_refusal(led):
    """(Pure.) Why brdr-4's separations, searches and page may not start, or None: origin/board holds
    phase_board_rebuild_page4_go, the orchestrator's written answer to the gate's question 3 with C1's count in hand."""
    rec = (led or {}).get(R4.KEY4_GO)
    if not isinstance(rec, dict) or not rec.get("decision"):
        return (f"{B.BOARD_REF} has no {R4.KEY4_GO}: brdr-4's separations, searches and sitting wait for the "
                "orchestrator's written gate answer (amendment 8)")
    return None


def require_go(ctx):
    why = go_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)


# --- the backing check (zero renders) -------------------------------------------------------------------------------------------

def do_backing_check(ctx):
    """A1's accept on this machine (zero renders): the mix code rebuilds every checkable stored build of the earlier
    pages' songs sha256 for sha256 (`board_backing.recipe_check`). -> records."""
    from learn import board_build as BB

    bs, ss = P3.sealed_draws(ctx.data)
    draw = json.loads(B.draw_json(ctx.root).read_text())
    units, _, lends = BB.stored_inputs(draw)
    rec = BB.Recipe()
    out = []
    for s in bs + ss:
        if s["unit"] in units and BK.checkable(lends[s["unit"]], rec):
            out.append(BK.recipe_check(s, units[s["unit"]], lends[s["unit"]], rec))
    if not out:
        raise SystemExit("no checkable stored build among the earlier pages' songs")
    return out


# --- the sessions (zero renders) ------------------------------------------------------------------------------------------------

def stored_slots(session, lends, used_sections, builds, seed=R4.DRAW_SEED, need=R4.PER_SESSION):
    """(Pure apart from `random`.) A stored session's slots: its sections no page has used, each through a donor unit
    (the first in sorted order whose lend has no drawn vocals, is not metal and whose stored build exists: `builds`),
    in a seeded order. lends: board.inventory's {unit: lend}. -> [{"section", "example", "donor_unit"}]."""
    by = {}
    for u in sorted(lends):
        ld = lends[u]
        if not ld or ld.get("session") != session or ld.get("section") in used_sections:
            continue
        if ld.get("vocals") is False and ld.get("metal") is False and u in builds:
            by.setdefault(ld["section"], (u, ld))
    secs = sorted(by)
    random.Random(f"{seed}|stored-slots").shuffle(secs)
    return [{"section": s, "example": by[s][1].get("example"), "donor_unit": by[s][0]} for s in secs[:need]]


def earlier_songs(ctx):
    """The earlier pages' drawn songs (board, screen, brdr-3), each draw under its seal. -> {page: [songs]}."""
    bs, ss = P3.sealed_draws(ctx.data)
    p3 = P3.draw_path(ctx.data)
    why = B.seal_refusal(ctx.ledger(), R3.KEY3_DRAW, B.file_sha(p3) if p3.exists() else None, "draw_sha256")
    if why:
        raise SystemExit(f"brdr-3's draw: {why}")
    return {"board": bs, "screen": ss, "brdr-3": json.loads(p3.read_text())["songs"]}


def realamp_sessions(data):
    """The session folders brda-1's intake uses (T-C's first call), by folder name; empty when it has none."""
    p = (pathlib.Path(data).expanduser() if data else B.DATA) / "board-realamp" / "intake.json"
    if not p.exists():
        return set()
    return {pathlib.Path(s.get("session_dir") or "").name for s in (json.loads(p.read_text()).get("songs") or {}).values()}


def do_sessions(ctx, candidates_file):
    """sessions.json (zero renders), once: the stored session's unused sections with donors, and each candidate new
    session's record by the session rule (`board_backing.session_meta`), less T-C's sessions. -> (doc, sha256)."""
    from learn import board_build as BB
    from learn import preset_ladder as L

    out = sessions_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    cand = json.loads(pathlib.Path(candidates_file).read_text())
    k3 = P3.k3_doc(ctx)
    pages = earlier_songs(ctx)
    used = {s["lender"]["section"] for ss in pages.values() for s in ss if (s.get("lender") or {}).get("section")}
    _, _, lends, _ = B.inventory()
    draw = json.loads(B.draw_json(ctx.root).read_text())
    units, _, _ = BB.stored_inputs(draw)
    builds = {u for u, ru in units.items() if L.build_path(B.LADDER_EXPOSURE, ru).exists()}
    ses = cand["stored"]["session"]
    stored = {"id": "stored", "mode": "stored", "session": ses, "band": None,
              "slots": stored_slots(ses, lends, used, builds)}
    stored["refusal"] = None if len(stored["slots"]) >= R4.PER_SESSION else f"{len(stored['slots'])} free sections"
    taken = realamp_sessions(ctx.data)
    new = []
    for i, c in enumerate(cand.get("sessions") or []):
        name = pathlib.Path(c["dir"]).name
        if name in taken:
            new.append({"id": f"n{i + 1}", "dir": c["dir"], "session": name, "refusal": "brda-1's session (T-C first)"})
            continue
        m = BK.session_meta(c["dir"], c.get("band"), c.get("sealed"), c.get("metal"), k3)
        new.append({"id": f"n{i + 1}", "dir": c["dir"], "mode": "new-session", **m,
                    "slots": [{"start_s": s} for s in m.get("windows") or []]})
    doc = {"schema": R4.SCHEMAS4["sessions"], "rule": BK.SESSION_RULE, "stored": stored, "new": new,
           "candidates_sha256": B.file_sha(candidates_file), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def qualified_new(doc):
    return [s for s in doc["new"] if s.get("mode") == "new-session" and not s.get("refusal")]


def window_clip(s, start):
    """A new session's backing at one window as a mono 10-s clip (the scope card)."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import sep_s0 as S0

    x = sum(S0.load_track(pathlib.Path(s["dir"]) / n, start, PS.SR)[0] for n in s["backing"])
    return np.asarray(x, np.float64).mean(axis=1)


def do_scope(ctx):
    """The scope page (zero renders): one card a qualified new session, its first window's backing. -> key."""
    doc = read_json(sessions_path(ctx.data))
    if doc is None:
        raise SystemExit("no sessions.json (`sessions` first)")
    d = scope_dir(ctx.data)
    if (d / "key.json").exists():
        raise SystemExit(f"{d / 'key.json'} exists: a rebuild hides the listener's stored answers")
    clips = {s["id"]: window_clip(s, s["slots"][0]["start_s"]) for s in qualified_new(doc)}
    if not clips:
        raise SystemExit("no new session qualifies: the page runs on the stored session alone (say so)")
    key = BK.write_scope(d / "page", clips, R4.DRAW_SEED)
    key["sessions_sha256"] = B.file_sha(sessions_path(ctx.data))
    (d / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    return key


def final_sessions(doc, keep):
    """(Pure.) The sessions the page uses: the stored session (when it qualifies), then the new sessions the scope page
    kept, in the candidates' order, at most R4.SESSIONS."""
    out = [doc["stored"]] if not doc["stored"].get("refusal") else []
    out += [s for s in qualified_new(doc) if s["id"] in set(keep)]
    return out[:R4.SESSIONS]


def do_scope_answers(ctx, answers_file):
    """The scope verdicts and the sessions the page uses (zero renders), once: sessions-sealed.json. -> (doc, sha)."""
    from learn import ear_eat as EE

    out = sealed_sessions_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    doc = read_json(sessions_path(ctx.data))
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
    body = {"schema": R4.SCHEMAS4["sessions"], "sessions_sha256": B.file_sha(sessions_path(ctx.data)),
            "scope_key_sha256": B.file_sha(scope_dir(ctx.data) / "key.json"), "verdicts": v,
            "sessions": final, "count": len(final), "songs": len(final) * R4.PER_SESSION,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body)
    return body, B.file_sha(out)


def sealed_sessions(ctx):
    p = sealed_sessions_path(ctx.data)
    why = B.seal_refusal(ctx.ledger(), R4.KEY4_SESSIONS, B.file_sha(p) if p.exists() else None)
    if why:
        raise SystemExit(f"brdr-4's sessions: {why}")
    return json.loads(p.read_text())


# --- the draw (zero renders) ----------------------------------------------------------------------------------------------------

def di_rows(pages, units, k3):
    """(Pure apart from leak_row.) The clean DI rows from the earlier pages' songs: each at the unit it was drawn at,
    when still eligible (`units`: board.draw_pool's), fold-2 clean on the DI; the left-out counted. -> (rows, left)."""
    from learn import board_rebuild3 as R3m

    by_unit = {u["unit"]: u for u in units}
    rows, left, seen = [], {}, set()
    for page, songs in pages.items():
        for s in songs:
            if s.get("cls") != "clean" or s["cluster"] in seen:
                continue
            u = by_unit.get(s["unit"])
            if u is None:
                left["no longer eligible"] = left.get("no longer eligible", 0) + 1
                continue
            probe = {**u, "tag": s["tag"], "lender": {"session": "", "band": None}}
            if 2 not in R3m.leak_row(probe, k3)["folds_clean_di"]:
                left["fold 2 saw the DI"] = left.get("fold 2 saw the DI", 0) + 1
                continue
            seen.add(s["cluster"])
            rows.append({**u, "former": {"session": (s.get("lender") or {}).get("session"), "tag": s["tag"],
                                         "page": page}})
    return rows, left


def do_draw(ctx):
    """draw.json under brdr-4's root (zero renders), once. -> (doc, sha256)."""
    from learn import board_screen as SC

    p = P3.draw_path(ctx.data, ctx.pg)
    if p.exists():
        raise SystemExit(f"{p} exists: the draw is written once")
    led = ctx.ledger()
    if R4.KEY4_CODE not in (led or {}):
        raise SystemExit(f"{B.BOARD_REF} has no {R4.KEY4_CODE}: the declaration first")
    ses = sealed_sessions(ctx)["sessions"]
    if not ses:
        raise SystemExit("no session qualifies: no page")
    k3 = P3.k3_doc(ctx)
    pages = earlier_songs(ctx)
    pool, labels, lends, info = B.inventory()
    units, _, _ = B.draw_pool(pool, labels, lends)
    rows, left = di_rows(pages, units, k3)
    trusted, n_out = SC.trusted_labels(labels)
    sealed_units = {u["unit"] for u in pool if u["sealed"]}
    kept, tcounts = SC.truth_labels(trusted, pages["board"], sealed_units)
    keep = {SC._lab_key(lb) for lb in kept}
    rows = [{**r, "fit": [lb for lb in r["fit"] if SC._lab_key(lb) in keep]} for r in rows]
    earlier = [s for ss in pages.values() for s in ss]
    used_pairs = {(s["cluster"], s["label"]["unit"], s["label"]["amp"]) for s in earlier}
    d = R4.draw4(rows, ses, used_pairs, {(s["label"]["unit"], s["label"]["amp"]) for s in earlier})
    why = R4.draw4_refusal(d, used_pairs) or R4.fold2_refusal(d["songs"], k3)
    if why:
        raise SystemExit(f"brdr-4's draw breaks its rule: {why}")
    over = B.drawn_overlap(d["songs"], pool, {u["unit"]: u["sealed"] for u in pool})
    if any(over.values()):
        raise SystemExit(f"a brdr-4 unit is on a sealed list: {over}")
    d.update({"schema": R4.SCHEMAS4["draw"], "page": R4.READ4, "inventory": info, "di_rows": len(rows),
              "left_out": left, "truth_label_exclusions": {"Silent Waves or Drowning (by path)": n_out, **tcounts},
              "sessions_sha256": B.file_sha(sealed_sessions_path(ctx.data)),
              "ledger": f"{B.LEDGER_ID} {R4.KEY4_DRAW}", "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")
    return d, B.file_sha(p)


# --- the build (renders) --------------------------------------------------------------------------------------------------------

def song_parts_of(s, ses, units, lends, recipe):
    """A drawn song's backing parts (zero renders): a stored slot through its donor's stored build, a new session's
    window by the DI's former unit's mix draw. -> (place, backing)."""
    if s["mode"] == "stored":
        u = s["donor"]
        ld = lends.get(u)
        if ld is None or ld.get("section") != s["lender"]["section"]:
            raise SystemExit(f"{s['tag']}: the donor's stored lender is not the drawn section")
        view = {"tag": s["tag"], "unit": u,
                "lender": {"example": ld["lend"], "section": ld["section"], "session": s["lender"]["session"]}}
        return BK.stored_parts(view, units[u], ld, recipe)
    donor = BK.donor_of(units[s["unit"]], lends[s["unit"]], recipe)
    place, backing, _ = BK.new_session_parts(s, donor, ses["dir"], ses["backing"], s["lender"]["start_s"])
    return place, backing


def do_build(ctx, shard=(0, 1)):
    """One shard of brdr-4's songs (2 renders: the truth) and each truth control (4), under the draw's seal; place.json
    the resume marker. -> (renders, failed controls)."""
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
            place, backing = song_parts_of(s, ses[s["session_id"]], units, lends, recipe)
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


# --- brdr-4's adapter -------------------------------------------------------------------------------------------------------------

class Page4(P3.Page3):
    """brdr-4 for page 3's steps and the shared steps: its keys, root and schemas, its declaration (A2's), the gate of
    amendment 8, the five-page pooled clean row, its outcome (NEXT4, the sessions' rows, amendment 10), the move tally
    beside, the letters balanced within session, and the amp and former-session groups."""
    READ, KEY, KEY_PLAN, KEY_STOP, KEY_ENTRY = R4.READ4, R4.KEY4_CODE, R4.KEY4_PLAN, R4.KEY4_STOP, R4.KEY4_ENTRY
    KEY_READ, KEY_READ_OUT, KEY_DRAW = R4.KEY4_READ, R4.KEY4_READ_OUT, R4.KEY4_DRAW
    KEY_MODELS, KEY_PREVIEW = R4.KEY4_MODELS, R4.KEY4_PREVIEW
    SCHEMAS, SPARES, HOLD_RULE, STOP_REASONS = R4.SCHEMAS4, 0, R4.HOLD_RULE4, R3.STOP_REASONS3
    BALANCE_LETTERS, SESSION_GROUPS, FLAGGED_OUT = True, True, True
    TALLY = True
    LETTERS_PER_STRATUM = True
    PLACEMENT = CP.ENVELOPE                        # as sealed (`board_rebuild2_run.placement_of`)
    ABOUT_REBUILD = R.ABOUT + "; page 4 (brdr-4): clean songs on backings fold 2 never saw, under their own root"
    ABOUT_MODEL = ("brd-model on brdr-4's clean songs: the product's model path at 0.7.130 (product_path answers, "
                   "render, pick), sealed in models.json (phase_board_rebuild_page4_models)")
    screen_root, work_root = staticmethod(R4.root4), staticmethod(R4.work_root)

    def declaration(self):
        return R4.declaration4()

    def stop_record(self, reason, numbers, step):
        return {**R3.stop_record3(reason, numbers, step), "page": R4.READ4}

    def prior_refusal(self, led):
        o3 = (led or {}).get(B.READ_KEY_PREFIX + "brdr-3_outcome") or {}
        if o3.get("code") != "BRDR-above":
            return "brdr-4 follows brdr-3's sealed BRDR-above"
        return go_refusal(led)

    def pooled_cards(self, ctx):
        from learn import board_page as P
        from learn import ear_eat as EE

        cards = P3.pooled_clean_cards(ctx)
        kp, ap = B.key_path("brdr-3", ctx.root), B.answers_path("brdr-3", ctx.root)
        if not (kp.exists() and ap.exists()):
            raise SystemExit("brdr-3: no key or answers for the pooled clean row")
        k = json.loads(kp.read_text())
        fl = set(k.get("flagged") or [])
        return cards + [c for c in P.read_cards(k, EE.stored_answers(ap.read_text())["answers"], {})
                        if c["cls"] == "clean" and c["tag"] not in fl]

    def outcome(self, cards, n_first, **kw):
        return R4.brdr4_outcome(cards, n_first, **kw)

    def outcome_kw(self, ctx, key):
        d = P3.draw_doc(ctx)
        hp = P2.hold_path(ctx.root, self)
        hold = json.loads(hp.read_text()) if hp.exists() else {}
        return {"flagged": sorted(key.get("flagged") or []), "label_overlap": d.get("true_preset_overlap"),
                "sessions": {s["tag"]: s["session_id"] for s in d["songs"]},
                "tally": (hold.get("beside") or {}).get("move_tally")}

    def extra_groups(self, ctx, tags, draw):
        out = {}
        for t in tags:
            s = draw.get(t) or {}
            if s.get("amp"):
                out.setdefault(f"amp {s['amp']}", []).append(t)
            if s.get("former_session"):
                out.setdefault(f"former session {s['former_session']}", []).append(t)
        return out


PAGE4 = Page4()
PRE_STEPS4 = ("backing-check", "sessions", "scope", "scope-answers", "draw", "build", "separate", "model", "models",
              "preview", "preview-gate")
GATED = ("separate", "model", "search", "page")       # amendment 8: wait for phase_board_rebuild_page4_go


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_rebuild4_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in PRE_STEPS4:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name == "build":
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "sessions":
            p.add_argument("--candidates", required=True)
        if name == "scope-answers":
            p.add_argument("--answers", required=True)
    P2.add_step_args(sub)
    a = ap.parse_args(argv)
    ctx = P2.Ctx(data=a.data_dir, log=lambda m: print(m, flush=True), pg=PAGE4)
    if a.cmd in GATED:
        require_go(ctx)
    if a.cmd not in PRE_STEPS4:
        return P2.run_step(a, PAGE4)
    if a.cmd == "backing-check":
        recs = do_backing_check(ctx)
        print(f"BRDR-4 BACKING CHECK PASSES: {len(recs)} stored builds rebuilt sha256 for sha256 (zero renders)")
    elif a.cmd == "sessions":
        doc, sha = do_sessions(ctx, a.candidates)
        print(f"BRDR-4 SESSIONS DONE: stored {len(doc['stored']['slots'])} free sections; new "
              f"{[(s['id'], s.get('refusal')) for s in doc['new']]}; sessions.json sha256 {sha}")
    elif a.cmd == "scope":
        key = do_scope(ctx)
        print(f"BRDR-4 SCOPE PAGE DONE: build {key['build']}, {len(key['items'])} cards")
    elif a.cmd == "scope-answers":
        doc, sha = do_scope_answers(ctx, a.answers)
        print(f"BRDR-4 SESSIONS: {doc['count']} sessions, {doc['songs']} songs; for {R4.KEY4_SESSIONS}: sha256 {sha}")
    elif a.cmd == "draw":
        d, sha = do_draw(ctx)
        print(f"BRDR-4 DRAW DONE: {len(d['songs'])} songs, spread {d['spread']['sessions']}, overlap "
              f"{d['true_preset_overlap']}; for {R4.KEY4_DRAW}: draw_sha256 {sha}")
    elif a.cmd == "build":
        n, failed = do_build(ctx, a.shard)
        print(f"BRDR-4 BUILD DONE {a.shard[0]}/{a.shard[1]}: {n} renders; truth controls failed: {failed or 'none'}")
    elif a.cmd == "separate":
        print(f"BRDR-4 SEPARATE DONE: {P3.do_separate(ctx)} songs separated")
    elif a.cmd == "model":
        print(f"BRDR-4 MODEL DONE: {P3.do_model(ctx)} songs")
    elif a.cmd == "models":
        doc, sha = P3.do_models(ctx)
        print(f"BRDR-4 MODELS DONE: {len(doc['songs'])} presets; for {R4.KEY4_MODELS}: sha256 {sha}")
    elif a.cmd == "preview":
        doc, sha = P3.do_preview(ctx)
        print(f"BRDR-4 PREVIEW DONE: {len(doc['songs'])} songs; preview-record.json sha256 {sha}")
    elif a.cmd == "preview-gate":
        doc, sha = P3.do_preview_gate(ctx)
        print(f"BRDR-4 PREVIEW GATE DONE: folds {doc['counts']}, fallbacks {len(doc['fallbacks'])}; for "
              f"{R4.KEY4_PREVIEW}: sha256 {sha}")


if __name__ == "__main__":
    main()
