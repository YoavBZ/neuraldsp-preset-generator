"""brd-rebuild-2's hold, page and read (unit U4 of the rebuild-retrain plan, `~/ndsp-presets/handover/2026-12-02/plans/
rebuild-retrain-plan.md` sections 3.7, 3.9, P10, O3, O4 and the review's R8; ledger `board` `phase_board_read_brdt-1`
and `_outcome`; the table `BRDT_TABLE` and its outcome in `learn/board_retrain.py`). Zero renders: it plays the clips
`learn/board_retrain_run.py render` and the earlier runs wrote.

    $MAIN -m learn.board_retrain_read hold [--user-yes "WORDS"] --data-dir ~/ndsp-presets   # -> reads/brdt-1/hold.json
    $MAIN -m learn.board_retrain_read page --data-dir ~/ndsp-presets      # then seal phase_board_read_brdt-1, publish
    $MAIN -m learn.board_retrain_read read --answers FILE --data-dir ~/ndsp-presets
    $MAIN -m learn.board_retrain_read read --data-dir ~/ndsp-presets       # no page: a coded stop or the score's hold
    $MAIN -m learn.board_retrain_read outcome --data-dir ~/ndsp-presets

- **hold** (`board_retrain.HOLD_RULE`): by the score, before the page: ln(J0 brd-rebuild-2 / J0 brd-model) on half B
  over every searched song (both roots); if its 90% interval lies wholly above zero and its mean is +0.10 or beyond, the
  page is not built unless the user asks (`--user-yes`). Beside it, by the score: the roots, the classes, the nets, the
  page's songs and the fallbacks, brd-rebuild-2 over brd-rebuild, and per song the lag, the controls moved and the
  balance offsets.
- **page** (`board_page.build_read_page_n`): every song where brd-rebuild-2 has a searched preset (O4: a fallback is off
  the page and counted), as a first hearing, and 2 repeats (one clean, one crunch); three letters, blind
  (`board_retrain.ENTRIES`, O3); identical clips (or presets, by hash) share one letter; letters balanced within class
  (ordered by lender session first, the review's N5); the regular layout; answers saved as you go. Refused before every
  entry's seal on both roots, before the declaration and before the hold (or with a hold not overridden). The leak
  words of both roots must pass. The user is told before the sitting that the songs were heard before (R8 d):
  `RE_HEARING`, printed and kept in the key.
- **read**: `board_retrain.brdt_outcome`: the deciding row is brd-rebuild-2 over brd-model on the first pair alone (the
  key's `first` over `second`), at 90%, coded by BRDT_TABLE; the void is the whole page's (85% of its first hearings);
  beside it brd-rebuild-2 over brd-rebuild (section 7's branch), the recognition check (brd-rebuild over brd-model on
  brdt-1 against brdr-1's and brdr-2's answers on the same clips, R8 a) and the product row (the fallbacks as ties,
  R8 c). This module adds, never deciding: the three pairs' full rows (clean, crunch, the score's halves), by root, by
  net and clustered by lender session, and per song the lag, moves and offsets. With no page, `read` codes a coded stop
  (BRDT-stopped) or the hold (BRDT-held).
- **outcome**: the cell, the provisional note on BRDT-above (R8 b), the hold, the rows, the beside rows, section 7's
  branch, the home-ground note, and the ledger's record.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild2 as R2  # noqa: E402
from learn import board_rebuild2_run as P2  # noqa: E402
from learn import board_retrain as BT  # noqa: E402
from learn import board_retrain_run as M  # noqa: E402

READ = BT.READ
REBUILD2, MODEL, REBUILD = BT.REBUILD2, B.MODEL, RB.REBUILD
NAMES = tuple(BT.ENTRIES)                 # the page's three entries (O3): brd-rebuild-2, brd-rebuild, brd-model
DECIDING = tuple(BT.REBUILD2_PAIR)        # the deciding pair, the key's first over second: brd-rebuild-2 over brd-model
SCHEMAS = {"hold": BT.SCHEMAS["hold"]}
RE_HEARING = "tell the user (R8 d), " + BT.PAGE_RULE["tell_user"]
PROVISIONAL = ("BRDT-above is provisional (R8 b): the current best on used built songs. If the fresh-song confirmation "
               "is not heard above brd-model, brd-model is restored as the current best")
HOLD_SCOPE = ("the hold covers the searched songs only (the fallbacks are out), unlike brd-rebuild's BRDR hold, which "
              "kept its fallbacks at ln 0")
HOLD_RULE = BT.HOLD_RULE                 # on every searched song (the page's songs); the BRDR rule otherwise unchanged


# --- paths -------------------------------------------------------------------------------------------------------------------

def hold_path(broot):
    return B.read_dir(READ, broot) / "hold.json"


# --- the sources ------------------------------------------------------------------------------------------------------------

def roots_of(ctx):
    """{"board": board root, "screen": screen root}."""
    return {"board": ctx.root, "screen": ctx.sroot}


def run_songs(ctx):
    """The run's songs with their root and class (`board_retrain_run.songs`)."""
    return M.songs(ctx)


def entries_sealed(ctx):
    """Every entry the page plays, sealed on origin/board, or refuse: brd-rebuild-2 on both roots; brd-model and
    brd-rebuild on the board root (their own seals) and on the screen root (`phase_board_rebuild_page2_entry`)."""
    led = ctx.ledger()
    why = M.entry_seal_refusal(led, ctx.data) or P2.entries_seal_refusal(led, ctx.sroot)
    for name in (MODEL, REBUILD):
        if why:
            break
        e, sha, _ = B.load_entry(name, ctx.root)
        why = B.entry_seal_refusal(led, e, sha)
    if why:
        raise SystemExit(why)


def entry_docs(ctx):
    """{root name: {entry name: entry.json}} over the three entries."""
    return {w: {n: json.loads(B.entry_json(n, root).read_text()) for n in NAMES} for w, root in roots_of(ctx).items()}


def fallbacks_of(ents):
    """(Pure.) brd-rebuild-2's fallbacks over both roots: {tag: reason}."""
    out = {}
    for w in M.ROOTS:
        out.update({t: r.get("reason") for t, r in (ents[w][REBUILD2].get("fallbacks") or {}).items()})
    return out


def shared_presets(ents, songs):
    """(Pure.) Per song, the entries that hold one preset (by entry.json's sha256): they play on one letter.
    -> {tag: [[names]]} (only songs with a shared preset)."""
    out = {}
    for s in songs:
        e = ents[s["root"]]
        by = {}
        for n in NAMES:
            by.setdefault(e[n]["presets"].get(s["tag"]), []).append(n)
        tied = [g for k, g in by.items() if k and len(g) > 1]
        if tied:
            out[s["tag"]] = tied
    return out


def scores_of(ctx, songs, names=NAMES):
    """Every entry's score.json songs over the run's songs, each from its own root. -> {name: {tag: row}}."""
    out = {}
    for n in names:
        rows = {}
        for w, root in roots_of(ctx).items():
            p = B.score_json(n, root)
            if not p.exists():
                raise SystemExit(f"{n}: no score.json under the {w} root")
            rows.update(json.loads(p.read_text()).get("songs") or {})
        out[n] = {s["tag"]: rows[s["tag"]] for s in songs if s["tag"] in rows}
    return out


def sessions_of(ctx):
    """{tag: lender session} over both roots (the board's seen_by, the screen draw's lender): the review's N5 strata and
    the beside row by session. Read at the page and the read only."""
    board = ctx.load_board()
    out = {s["tag"]: (s.get("seen_by") or {}).get("lender_session") for s in board["songs"]}
    out.update({t: (s.get("lender") or {}).get("session") for t, s in P2.screen_draw(ctx).items()})
    return out


# --- the hold ---------------------------------------------------------------------------------------------------------------

def _ln(first, second, t, h):
    x = ((first.get(t) or {}).get("j0_by_half") or {}).get(h)
    y = ((second.get(t) or {}).get("j0_by_half") or {}).get(h)
    return math.log(x / y) if isinstance(x, (int, float)) and isinstance(y, (int, float)) and x > 0 and y > 0 else None


def hold_beside(ctx, songs, scores, ents):
    """The hold's beside groups by the score (`board_rebuild.hold_groups`) and per song."""
    import numpy as np

    fb = fallbacks_of(ents)
    nets = {**(ents["board"][REBUILD2].get("nets") or {}), **(ents["screen"][REBUILD2].get("nets") or {})}
    lags = {**(ents["board"][REBUILD2].get("lag_samples") or {}), **(ents["screen"][REBUILD2].get("lag_samples") or {})}
    car = (M.read_json(M.carriers_json(ctx.data)) or {}).get("songs") or {}
    tags = [s["tag"] for s in songs]
    cls = {s["tag"]: s["cls"] for s in songs}
    groups = {"board root": [s["tag"] for s in songs if s["root"] == "board"],
              "screen root": [s["tag"] for s in songs if s["root"] == "screen"],
              "clean": [t for t in tags if cls[t] == "clean"], "crunch": [t for t in tags if cls[t] == "crunch"],
              **{f"net {n}": [t for t in tags if nets.get(t) == n] for n in sorted(set(nets.values()))},
              "page songs": [t for t in tags if t not in fb], "fallbacks": [t for t in tags if t in fb]}
    docs = {w: {n: B.load_entry(n, root)[2] for n in (REBUILD2, MODEL)} for w, root in roots_of(ctx).items()}
    per = {}
    for s in songs:
        t, root = s["tag"], roots_of(ctx)[s["root"]]
        di = B.truth_dir(t, root) / B.TRUTH_FILES["di"]
        a, m = docs[s["root"]][REBUILD2].get(t), docs[s["root"]][MODEL].get(t)
        per[t] = {"root": s["root"], "cls": s["cls"], "net": nets.get(t), "fallback": fb.get(t),
                  "ln_A": _ln(scores[REBUILD2], scores[MODEL], t, "A"), "ln_B": _ln(scores[REBUILD2], scores[MODEL], t, "B"),
                  "ln_B_vs_rebuild": _ln(scores[REBUILD2], scores[REBUILD], t, "B"), "lag_samples": lags.get(t),
                  "moved": M.R.moved(a["settings"], m["settings"]) if a and m else None,
                  "true_di_offset_db": M.R.balance_offset_db(np.load(di)) if di.exists() else None,
                  "carrier_offset_db": (car.get(t) or {}).get("carrier_offset_db")}
    return {"groups": RB.hold_groups(scores[REBUILD2], scores[MODEL], groups), "group_tags": groups,
            "vs_rebuild": RB.hold_groups(scores[REBUILD2], scores[REBUILD], {"all": tags}), "per_song": per}


def hold_lines(beside):
    """(Pure.) The hold's beside rows by the score, as printed lines."""
    from learn import board_page as P

    if not beside:
        return []
    out = ["beside, by the score (ln J0 ratio, half B; never deciding):"]
    for name, row in (beside.get("groups") or {}).items():
        out.append(f"  {name}: {P._iv(row)}")
    out.append(f"  brd-rebuild-2 over brd-rebuild: {P._iv((beside.get('vs_rebuild') or {}).get('all'))}")
    for t, r in sorted((beside.get("per_song") or {}).items()):
        out.append(f"  {t} {r.get('root')} {r.get('cls')} {r.get('net')}{' fallback' if r.get('fallback') else ''}: "
                   f"ln B {P._num(r.get('ln_B'))}, A {P._num(r.get('ln_A'))}, B against brd-rebuild "
                   f"{P._num(r.get('ln_B_vs_rebuild'))}; lag {r.get('lag_samples')}; moved {r.get('moved')}; offset dB "
                   f"true DI {P._num(r.get('true_di_offset_db'), '{:.2f}')}, carrier "
                   f"{P._num(r.get('carrier_offset_db'), '{:.2f}')}")
    return out


def do_hold(ctx, user_yes=None):
    """The score's hold before page brdt-1 (zero renders): reads/brdt-1/hold.json, once; with user_yes, on a hold, the
    user's ask recorded."""
    from learn import board_search as S

    hp = hold_path(ctx.root)
    if user_yes:
        if not hp.exists():
            raise SystemExit(f"{hp}: no hold check yet: run `hold` first")
        doc = json.loads(hp.read_text())
        if not doc.get("hold"):
            raise SystemExit("the score does not hold the page: there is nothing to override")
        if doc.get("user_yes"):
            raise SystemExit(f"the user's ask is recorded already: {doc['user_yes']}")
        if B.read_json(READ, ctx.root).exists() or B.key_path(READ, ctx.root).exists():
            raise SystemExit(f"{READ} has a page or a read already: the ask comes before either")
        doc["user_yes"] = {"said": user_yes, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
        B.append_read({"read": READ, "event": "hold-yes", "hold_sha256": B.file_sha(hp)}, ctx.root)
        return doc
    if hp.exists():
        raise SystemExit(f"{hp} exists: the hold is checked once")
    entries_sealed(ctx)
    songs = run_songs(ctx)
    ents = entry_docs(ctx)
    fb = fallbacks_of(ents)
    tags = [s["tag"] for s in songs if s["tag"] not in fb]           # every searched song (HOLD_RULE)
    scores = scores_of(ctx, songs)
    h = S.hold_rule(scores[REBUILD2], scores[MODEL], tags)
    if h["missing"]:
        raise SystemExit(f"no half-{h['half']} score for {h['missing']}: score every entry first")
    doc = {"schema": SCHEMAS["hold"], "read": READ, "first": REBUILD2, "second": MODEL, "names": list(NAMES),
           "tags": sorted(tags), "fallbacks": sorted(fb), **h,
           "rule": HOLD_RULE, "user_yes": None, "beside": hold_beside(ctx, songs, scores, ents),
           "scores_sha256": {f"{n}|{w}": B.file_sha(B.score_json(n, root)) for n in NAMES
                             for w, root in roots_of(ctx).items()},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    B.append_read({"read": READ, "event": "hold", "hold": doc["hold"], "row": doc["row"], "songs": doc["songs"],
                   "hold_sha256": B.file_sha(hp)}, ctx.root)
    return doc


# --- the page ---------------------------------------------------------------------------------------------------------------

def page_refusal(ctx, hold):
    """Why page brdt-1 may not be built, or None: day one BRD-heard, model-1 made brd-model the current best, the
    declaration on origin/board is the code's, every entry sealed (checked by the caller), the hold checked and not
    holding (or the user's ask recorded)."""
    from learn import board_page as P
    from learn import board_search as S

    why = B.model_page_refusal(P.day1_code(ctx.root))
    if why:
        return f"page {READ}: {why}"
    cell = B.coded_cell(*B.MODEL_PAIR, P.model1_code(ctx.root))
    if not cell or cell["best"] != MODEL:
        return f"{READ} reads against brd-model as the current best"
    why = M.declaration_refusal(ctx.ledger())
    if why:
        return why
    if hold is None:
        return f"{READ}: the hold is not checked: run `hold` first (zero renders)"
    if S.held_state(hold, bool(hold.get("user_yes"))):
        return (f"BRDT-held: by the score brd-rebuild-2 reads decided worse than brd-model on half {hold.get('half')}: "
                f"ln(J0 brd-rebuild-2 / J0 brd-model) {P._iv(hold.get('row'))}. The page is not built unless the user "
                "asks to hear it (`hold --user-yes \"WORDS\"`)")
    return None


def page_songs(ctx, ents):
    """(The page's songs as board songs, {tag: root} for the screen songs, the fallbacks left off.)"""
    fb = fallbacks_of(ents)
    songs, roots = [], {}
    for s in run_songs(ctx):
        if s["tag"] in fb:
            continue
        songs.append({"tag": s["tag"], "kind": "built", "class": s["cls"], "status": s["status"]})
        if s["root"] == "screen":
            roots[s["tag"]] = ctx.sroot
    return songs, roots


def leak_words(ctx):
    """(Beyond the board's words.) The screen songs' words (`board_rebuild2_run.leak_words2`) and this run's names."""
    return P2.leak_words2(P2.screen_draw(ctx)) | {REBUILD2, REBUILD, "rebuild", "retrain", "stemfit", BT.NET_NO1,
                                                 BT.NET_NO24, BT.RECIPE}


def do_page(ctx):
    """Page brdt-1 (zero renders): the searched songs once and 2 repeats over the two roots, three letters."""
    from learn import board_build as BB
    from learn import board_page as P

    hp = hold_path(ctx.root)
    hold = json.loads(hp.read_text()) if hp.exists() else None
    entries_sealed(ctx)
    why = page_refusal(ctx, hold)
    if why:
        raise SystemExit(why)
    P.sealed_board(ctx.root)
    ents = entry_docs(ctx)
    songs, roots = page_songs(ctx, ents)
    for t in roots:
        why = BB.song_files_refusal(t, ctx.sroot)
        if why:
            raise SystemExit(f"{t}: {why}")
    if sorted(s["tag"] for s in songs) != hold.get("tags"):
        raise SystemExit("hold.json was checked on other songs than the page's: stop and audit")
    fb = fallbacks_of(ents)
    sess = sessions_of(ctx)
    strata = {s["tag"]: sess.get(s["tag"]) for s in songs}
    nets = {**(ents["board"][REBUILD2].get("nets") or {}), **(ents["screen"][REBUILD2].get("nets") or {})}
    print(RE_HEARING)
    return P.build_read_page_n(READ, NAMES, DECIDING, songs, ctx.load_board(), ctx.root, roots=roots,
                               shared=shared_presets(ents, [{"tag": s["tag"], "root": "screen" if s["tag"] in roots
                                                             else "board"} for s in songs]),
                               extra={"fallbacks": sorted(fb), "hold_sha256": B.file_sha(hp), "page": READ,
                                      "roots": {s["tag"]: ("screen" if s["tag"] in roots else "board") for s in songs},
                                      "nets": {s["tag"]: nets.get(s["tag"]) for s in songs}, "re_hearing": RE_HEARING,
                                      "board_version": P.SEARCH_BOARD_VERSION},
                               words=leak_words(ctx), strata=strata)


# --- the read ---------------------------------------------------------------------------------------------------------------

def stored_cards(ctx, rid):
    """A sealed two-letter page's cards (brdr-1, brdr-2) from its key and stored answers, unscored."""
    from learn import board_page as P
    from learn import ear_eat as EE

    k = json.loads(B.key_path(rid, ctx.root).read_text())
    a = EE.stored_answers(B.answers_path(rid, ctx.root).read_text())["answers"]
    return P.read_cards(k, a, {})


def earlier_prefs(ctx):
    """{tag: brd-rebuild over brd-model} on brdr-1's and brdr-2's first hearings heard on two letters (their sealed
    keys and stored answers; the same clips as brdt-1 plays): the recognition check's `earlier` (R8 a)."""
    from learn import ladder_ear as LE

    out = {}
    for rid in (RB.READ_REBUILD, R2.READ2):
        if not B.key_path(rid, ctx.root).exists():
            continue
        for c in stored_cards(ctx, rid):
            if not c.get("repeat") and c.get("heard") and not LE.same_letter(c["item"], REBUILD, MODEL):
                if c["tag"] in out:
                    raise SystemExit(f"{c['tag']}: a first hearing on both brdr-1 and brdr-2: stop and audit")
                out[c["tag"]] = LE.pref(c["heard"], REBUILD, MODEL)
    return out


def beside_rows(cards, key, hold, sessions):
    """(Pure apart from the interval helpers.) The beside rows by ear that `board_retrain.brdt_outcome` does not make
    (never deciding): the three pairs' full rows (clean, crunch, the score's halves), the groups by root and by net, the
    deciding pair clustered by lender session, and per song the lag, moves and offsets from the hold."""
    tags = {it["tag"] for it in key["items"]}
    roots, nets = key.get("roots") or {}, key.get("nets") or {}

    def grp(pred):
        return [t for t in sorted(tags) if pred(t)]

    groups = {"board root": grp(lambda t: roots.get(t) == "board"), "screen root": grp(lambda t: roots.get(t) == "screen"),
              **{f"net {n}": grp(lambda t, n=n: nets.get(t) == n) for n in sorted({v for v in nets.values() if v})}}
    return {"over_rebuild_rows": B.read_rows(cards, *BT.BESIDE_PAIRS["over_rebuild"]),
            "recognition_rows": B.read_rows(cards, *BT.BESIDE_PAIRS["recognition"]),
            "groups": RB.group_rows(cards, groups, DECIDING),
            "by_session": R2.cluster_row(cards, {t: sessions.get(t) or t for t in tags}, DECIDING),
            "per_song": {t: {k: r.get(k) for k in ("root", "net", "fallback", "lag_samples", "moved",
                                                    "true_di_offset_db", "carrier_offset_db", "ln_A", "ln_B")}
                         for t, r in (((hold or {}).get("beside") or {}).get("per_song") or {}).items()}}


def product_row(cards, fallbacks):
    """(Pure apart from the interval helpers.) R8 c, beside: `board_retrain.product_row` with, besides O4's fallbacks,
    every searched song whose brd-rebuild-2 clip shares a letter with brd-model's (its preset is brd-model's, e.g. a
    staging fallback to the start) counted as a tie (review C's note); both counts printed."""
    from learn import ladder_ear as LE

    same = sorted({c["tag"] for c in cards if not c.get("repeat") and LE.same_letter(c["item"], *DECIDING)}
                  - set(fallbacks))
    row = BT.product_row(cards, list(fallbacks) + same)
    if row is not None:
        row.update({"fallback_ties": len(set(fallbacks)), "same_preset_ties": len(same), "same_preset_tags": same})
    return row


def stop_standing(ctx):
    """A coded stop of this entry, or None: the board stage's stop.json (`board_retrain_run.stop_path`) or the pairs and
    training stages' STOPPED.json (`board_retrain.pairs_root`). -> (record, path) or None."""
    for p in (M.stop_path(ctx.data), BT.pairs_root(ctx.data) / "STOPPED.json"):
        if p.exists():
            return json.loads(p.read_text()), p
    return None


def read_once_checks(broot):
    if B.read_json(READ, broot).exists():
        raise SystemExit(f"{READ}: read.json exists: a page is read once")
    why = B.read_once_refusal(B.read_log(broot), READ)
    if why:
        raise SystemExit(why)


def write_read(broot, out, row):
    """read.json, then reads.jsonl's read row."""
    B.read_dir(READ, broot).mkdir(parents=True, exist_ok=True)
    B.read_json(READ, broot).write_text(json.dumps(out, indent=1, default=str) + "\n")
    B.append_read({"read": READ, "event": "read", "first": out["first"], "second": out["second"], "code": out["code"],
                   **row}, broot)


def read_without_page(ctx):
    """The cell with no page, once: a coded stop standing (BRDT-stopped: the stop record) or a hold not overridden
    (BRDT-held). -> read.json's body, or None when neither holds (the page is to be built and heard)."""
    from learn import board_search as S

    broot = ctx.root
    st = stop_standing(ctx)
    hp = hold_path(broot)
    hold = json.loads(hp.read_text()) if hp.exists() else None
    if st is None and not (hold and S.held_state(hold, bool(hold.get("user_yes")))):
        return None
    if B.key_path(READ, broot).exists():
        raise SystemExit(f"{READ}: a page exists, yet a stop or a hold stands: stop and audit")
    if B.read_json(READ, broot).exists() or any(r.get("read") == READ and r.get("event") == "read"
                                               for r in B.read_log(broot)):
        raise SystemExit(f"read {READ} was read already: a page is read once")
    if st is not None:
        rec, p = st
        out = BT.brdt_outcome([], 0, stopped=rec)
        out.update({"stop_sha256": B.file_sha(p), "stop_file": p.name})
    else:
        out = BT.brdt_outcome([], len(hold.get("tags") or ()), held=True, hold=hold)
        out["hold_sha256"] = B.file_sha(hp)
    out.update({"read": READ, "first": DECIDING[0], "second": DECIDING[1], "names": list(NAMES),
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    write_read(broot, out, {"rows": {"reading": "no page (a coded stop or the score's hold)", "cards": 0}})
    return out


def do_read(ctx, answers_file=None, sim_draws=B.POWER_DRAWS):
    """brdt-1's read (zero renders), once. With a stop standing or a hold not overridden: that cell, no page and no
    answers. Else the page's: the deciding row (brd-rebuild-2 over brd-model, the first pair alone, 90%, BRDT_TABLE by
    `board_retrain.brdt_outcome`, which also gives brd-rebuild-2 over brd-rebuild, the recognition check and the product
    row), then this module's beside rows. -> read.json's body."""
    from learn import board_page as P
    from learn import ear_eat as EE

    broot = ctx.root
    kp = B.key_path(READ, broot)
    if not kp.exists():
        if answers_file:
            raise SystemExit(f"{READ}: no key, so no answers can be read")
        out = read_without_page(ctx)
        if out is None:
            raise SystemExit(f"{READ}: no key, and neither a stop nor a hold stands: build the page first")
        return out
    if not answers_file:
        raise SystemExit(f"{READ}: --answers FILE is required")
    read_once_checks(broot)
    B.require_seal(BT.KEY_READ, kp)
    key = json.loads(kp.read_text())
    if (key["first"], key["second"]) != DECIDING or key.get("names") != list(NAMES):
        raise SystemExit(f"{READ}'s key does not hold the declared entries and deciding pair")
    raw = pathlib.Path(answers_file).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{answers_file}: build {ex.get('build')}, this page's is {key['build']}")
    answers = ex.get("answers") or {}
    roots = {t: (ctx.sroot if w == "screen" else broot) for t, w in (key.get("roots") or {}).items()}
    j0s = P.j0_of_n(key, roots, broot)
    cards = P.read_cards(key, answers, j0s)
    n_first = P.first_hearings(key["items"])
    got, need = B.answered(cards), B.min_read(n_first)
    if got < need:
        B.append_read({"read": READ, "event": "void", "first": key["first"], "second": key["second"],
                       "key_sha256": B.file_sha(kp), "first_hearings": n_first, "answered": got,
                       "cant_judge": B.cant_judge(cards), "unanswered": B.unanswered(cards)}, broot)
        raise SystemExit(f"BRDT-void: {got} of {n_first} first hearings answered, under {need}: finish the page")
    hp = hold_path(broot)
    hold = json.loads(hp.read_text()) if hp.exists() else None
    if hold is None or B.file_sha(hp) != key.get("hold_sha256"):
        raise SystemExit(f"{READ}: hold.json is not the one the page was built on: stop and audit")
    earlier = earlier_prefs(ctx)
    B.answers_path(READ, broot).write_text(raw)
    out = BT.brdt_outcome(cards, n_first, held=False, hold=hold, fallbacks=key.get("fallbacks") or (),
                          earlier=earlier, sim_draws=sim_draws)
    out["beside"].update(beside_rows(cards, key, hold, sessions_of(ctx)))
    out["beside"]["product"] = product_row(cards, key.get("fallbacks") or ())
    out.update({"read": READ, "build": key["build"], "names": key["names"], "first": key["first"],
                "second": key["second"], "fallbacks": key.get("fallbacks") or [], "hold_sha256": key.get("hold_sha256"),
                "key_sha256": B.file_sha(kp), "answers_sha256": B.file_sha(B.answers_path(READ, broot)),
                "device": answers.get("device"), "loader": answers.get("_loader"), "repeats": P.repeats_agree(key, answers),
                "scored_songs": sorted(j0s), "re_hearing": RE_HEARING, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    if out["code"] == "BRDT-above":
        out["provisional"] = PROVISIONAL
    write_read(broot, out, {"key_sha256": out["key_sha256"], "cards": len(key["items"]), "first_hearings": n_first,
                            "answered": got, "rows": out["rows"]["all"]})
    return out


# --- the outcome ------------------------------------------------------------------------------------------------------------

def outcome_lines(r):
    """(Pure.) brdt-1's lines beside its cell: the provisional note, the rows (the all row decides), the beside rows
    (R8 a and c, brd-rebuild-2 over brd-model's groups), section 7's branch, the re-hearing note and the home-ground
    note. A cell with no page prints the stop or the hold only."""
    from learn import board_page as P

    out = []
    if r.get("provisional"):
        out.append(r["provisional"])
    s7 = r.get("section7") or {}
    if (r.get("state") or {}).get("stopped") or (r.get("state") or {}).get("held"):
        out.append("not an ear result: no page was built")
        if r.get("stop"):
            out.append(f"the stop: {r['stop'].get('reason')} (at {r['stop'].get('step')})")
    else:
        rows = r.get("rows") or {}
        bs = r.get("beside") or {}
        out += ["rows (the all row, brd-rebuild-2 over brd-model, decides; the rest beside):",
                P._row_line("all", rows.get("all")), P._row_line("clean", rows.get("clean")),
                P._row_line("crunch", rows.get("crunch"))]
        for h in ("half_A", "half_B"):
            if rows.get(h):
                out.append(P._row_line(f"the score's {h.replace('_', ' ')} beside the ear", rows.get(h)))
        out.append(P._row_line("brd-rebuild-2 over brd-rebuild (beside; section 7's branch)", bs.get("over_rebuild")))
        rec = bs.get("recognition") or {}
        out.append(P._row_line("recognition check: brd-rebuild over brd-model on brdt-1's songs heard before (beside)",
                               rec.get("row")))
        e = rec.get("earlier_share")
        out.append(f"  the same songs on brdr-1 and brdr-2: share {'none' if e is None else f'{e:.3f}'} on "
                   f"{rec.get('songs')} songs (pooled earlier {BT.POOLED_EARLIER['share']} [{BT.POOLED_EARLIER['lo95']}, "
                   f"{BT.POOLED_EARLIER['hi95']}]); flipped {len(rec.get('flips') or [])} of {rec.get('untied')} untied"
                   f"{'; FLAGGED: re-hearing bias' if rec.get('flag') else ''}")
        pr = bs.get("product") or {}
        out.append(P._row_line(f"product row (beside; ties: the {pr.get('fallback_ties')} fallbacks and the "
                               f"{pr.get('same_preset_ties')} searched songs whose preset equals brd-model's)",
                               bs.get("product")))
        for name, row in (bs.get("groups") or {}).items():
            out.append(P._row_line(name, row))
        sr = bs.get("by_session")
        if sr:
            out.append(f"  clustered by lender session (beside, 90%): share {sr.get('share')} [{sr.get('lo90')}, "
                       f"{sr.get('hi90')}]; {sr.get('reading')}")
        out.append(f"fallbacks (brd-model's preset, off the page, O4): {len(r.get('fallbacks') or [])}")
        out.append(r.get("re_hearing") or RE_HEARING)
    out.append(f"section 7: item {s7.get('item')}" + (f": {s7.get('then')}" if s7.get("then") else " (none)"))
    hg = r.get("home_ground") or {}
    out.append(f"home ground (printed with every BRDT cell): {hg.get('says')}")
    return out


def do_outcome(ctx):
    from learn import board_page as P

    rj = B.read_json(READ, ctx.root)
    if not rj.exists():
        raise SystemExit(f"{READ} is not read yet")
    r = json.loads(rj.read_text())
    cell = B.coded_cell(r["first"], r["second"], r["code"])
    if cell is None:
        raise SystemExit(f"{r['code']} is not a cell of the ({r['first']}, {r['second']}) table")
    head = [f"{r['code']}: {cell['when']}", f"  -> {cell['then']} (current best: {cell['best']})"]
    if not (r.get("state") or {}).get("stopped"):
        head += [P.hold_line(r.get("hold")), HOLD_SCOPE]
    return "\n".join(head + outcome_lines(r) + [f"for the ledger's {BT.KEY_READ_OUT}: "
                                                 f"{json.dumps({'code': r['code'], 'read_sha256': B.file_sha(rj)})}"])


# --- the command line ---------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_retrain_read", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("hold", "page", "read", "outcome"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name == "hold":
            p.add_argument("--user-yes", default=None)
        if name == "read":
            p.add_argument("--answers", default=None, help="the page's stored answers (none: a stop or a hold)")
    a = ap.parse_args(argv)
    ctx = M._ctx(a)
    if a.cmd == "hold":
        from learn import board_page as P

        doc = do_hold(ctx, a.user_yes)
        print(f"BRDT HOLD: ln(J0 brd-rebuild-2 / J0 brd-model), half B, by the score: {P._iv(doc['row'])}; holds: "
              f"{doc['hold']}")
        for line in hold_lines(doc.get("beside")):
            print(line)
        print(f"hold.json sha256 {B.file_sha(hold_path(ctx.root))}")
    elif a.cmd == "page":
        key = do_page(ctx)
        print(f"BRDT PAGE DONE: build {key['build']}, {len(key['items'])} cards; for {BT.KEY_READ}: key.json sha256 "
              f"{B.file_sha(B.key_path(READ, ctx.root))}")
    elif a.cmd == "read":
        out = do_read(ctx, a.answers)
        print(f"BRDT READ DONE: {out['code']}; read.json sha256 {B.file_sha(B.read_json(READ, ctx.root))}")
    elif a.cmd == "outcome":
        print(do_outcome(ctx))


if __name__ == "__main__":
    main()
