"""brdi-1's and brdj-1's pages (N4 of the brd-dial next plan, 2026-12-17; PAGE_RULE and SAME_SOUND_RULE in
`learn/board_dial.py`, BRDJ's rules in `learn/board_multi.py`): brdu-1's flow (`learn/board_tame_page.py`, imported)
with a read id: who is on each song's card, the blind letters, the Morgan X files, the level match, the cards, the seal,
the install and the read.

    $MAIN -m learn.board_dial_page letters --read brdi-1 --data-dir ~/ndsp-presets   # zero renders: key.json, once
    $MAIN -m learn.board_dial_page stage --read brdi-1 --data-dir ~/ndsp-presets     # zero renders: the X files
    $MAIN -u -m learn.board_dial_page match --read brdi-1 --data-dir ~/ndsp-presets  # 4 a letter: the level match
    $MAIN -m learn.board_dial_page cards --read brdi-1 --data-dir ~/ndsp-presets     # zero renders: cards.json
    $MAIN -m learn.board_dial_page seal --read brdi-1 --data-dir ~/ndsp-presets      # zero renders: the seal's body
    $MAIN -m learn.board_dial_page install --read brdi-1 --data-dir ~/ndsp-presets   # after the seal and DKS's outcome
    $MAIN -m learn.board_dial_page read --read brdi-1 --answers <file> --data-dir ~/ndsp-presets   # after the answers'
                                                                                    # seal: the BRDI cell, once

**brdi-1** (db survey6): brd-dial (the runner's released output) against the product (the brd-tame preset brdu-1
heard), both dry (phase_board_dial_growth_end). **brdj-1** (db survey7; only on MSB-gains or MSB-undecided): brd-multi
(its three-start pick) against the current best after brdi-1 (brd-dial on BRDI-above or BRDI-level-switch, else the
product). Songs whose two letters have the same sound (SAME_SOUND_RULE) get no card; under MIN_DIFF_CARDS cards no card
file is written and no page goes up. Letters: a seeded order per song, `random.Random("<board.PAGE_SEED>|<read>|<tag>")`;
the files `<Title> - <L>.xml`. The level match is brdu-1's (each letter rendered fresh on the song's rebuilt DI; the
2026-12-13 Model median target unless a letter cannot reach it; the output gain only; each final file nulled against its
first render). The page never shows an entry name or a pick; the card's beside rows (S2: the ship-list heads that differ,
gateThreshold first) go to beside.json, never on the page.

Writes go under <data>/board-dial/page/<read>/ (guarded); except `install`: the User folder (`cp -n` semantics) and the
moved-aside earlier files (`<data>/board-realread/replaced-<date>/`, `mv -n` semantics). Nothing is deleted.
Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import shutil
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_dial as D  # noqa: E402  (stdlib at import)
from learn import board_multi as M  # noqa: E402  (stdlib at import)

READS = {D.READ: {"db": D.PAGE_DB, "first": D.DIAL, "key": D.KEY_RELEASED, "read_key": D.KEY_READ,
                  "read_out": D.KEY_READ_OUT},
         M.READ_J: {"db": M.PAGE_DB, "first": M.MULTI, "key": M.KEY_RELEASED, "read_key": M.KEY_READ,
                    "read_out": M.KEY_READ_OUT}}
SCHEMA = {k: f"board-dial-page-{k}-1" for k in ("key", "match", "cards", "read", "beside")}
TIES = ("tie", "same", "both", "equal")            # a "closer" answer that is a tie (counted half)
NEITHER = "neither"                                # the page's "Neither is close": a tie too, its number kept (READ_RULES)
KEY_READ_RULES = D.KEY_READ + "_rules"             # READ_RULES in the ledger, before the answers' seal
READ_RULES = {
    "declared": "2026-12-30, an amendment by addition: every sealed body is unchanged; zero renders",
    "by": "the coordinator's decision, 2026-12-30, before any answer was read",
    "read": D.READ,
    "neither": ("the page's fourth answer, 'Neither is close' (stored 'neither'), states no preference between the two "
                "presets: it counts as a tie (0.5), like 'Same', and its card as answered. How many there are is kept and "
                "printed beside the read. Any other answer that is neither a letter nor a tie still refuses"),
    "without_seen": ("beside, never deciding: the share on the cards whose 'controls seen' box is not ticked. Under 3 such "
                     "cards there is no interval (score_ear.interval needs 3 clusters): the read says so, and that is no "
                     "reading"),
    "sheet": ("before it looks for the answers' seal, and writing nothing, the read refuses a file that does not hold the "
              "songs in one 'answers' object, an answer for a song that has no card, and a file in which no song is answered; "
              "a sheet with some songs unanswered keeps the 85% rule and BRDI-void"),
    "unchanged": ["the share rule", "BRDI_TABLE", "MIN_DIFF_CARDS (6)", "the 85% rule (board.min_read)", "the agreement rule"],
    "code": "learn/board_dial_page.py",
    "run_from": ("a commit of main that holds this record; not 5a04c55b, which refuses a 'neither' and stops with an error "
                 "when exactly 2 cards are not ticked"),
}
DRY_NOTE = "Both letters of every card are dry: no delay, reverb or other time effect on either."
SEEN_NOTE = ("Please switch letters without opening the EQ and amp pages where you can. Tick 'controls seen' if you "
             "looked at the knobs for this song.")
BESIDE_FIRST = ("parameters/gateThreshold", "parameters/gateActive")


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def file_sha(p):
    from learn import board_dial_run as DR

    return DR.file_sha(p)


# --- paths and the write guard --------------------------------------------------------------------------------------------------

def page_root(rid, data=None):
    if rid not in READS:
        raise SystemExit(f"no read {rid!r} (one of {sorted(READS)})")
    return D.root(data) / "page" / rid


def paths(rid, data=None):
    r = page_root(rid, data)
    return {"key": r / "key.json", "staged": r / "staged", "final": r / "final", "match": r / "match.json",
            "cards": r / "cards.json", "beside": r / "beside.json", "install": r / "install.json",
            "read": r / "read.json"}


def write_refusal(p, rid, data=None):
    try:
        pathlib.Path(p).resolve().relative_to(page_root(rid, data).resolve())
    except ValueError:
        return f"{p} is outside {page_root(rid, data)}: refused"
    return None


def save_once(p, obj, rid, data=None):
    why = write_refusal(p, rid, data)
    if why:
        raise SystemExit(why)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")
    tmp.replace(p)
    return file_sha(p)


# --- the pure parts -----------------------------------------------------------------------------------------------------------

def titles():
    """{tag: (set, title, part)} of brdu-1's 11 released songs (board_tame.SONG_SETS)."""
    from learn import board_tame as T

    return {t: (s, title, T.SONG_SETS[s]["parts"].get(t)) for s in ("released", "released-2")
            for t, title in T.SONG_SETS[s]["songs"].items()}


def letters_of(rid, tag, groups, seed=None):
    """(Pure.) The song's letters: a seeded shuffle of the groups (tuples of entries, names in order) by the read's own
    seed string. -> {letter: [entries]}."""
    from learn import board as B

    order = sorted(tuple(sorted(g)) for g in groups)
    random.Random(f"{B.PAGE_SEED if seed is None else seed}|{rid}|{tag}").shuffle(order)
    return {chr(ord("A") + i): list(g) for i, g in enumerate(order)}


def groups_of(docs, canon=None):
    """(Pure apart from the canonical form.) SAME_SOUND_RULE's letter groups on canonical values
    (`board_dial_run.same_sound` through `board_page.clip_groups`, names in name order). docs: {entry: board doc with
    "amp"}; `canon` is the tests' seam."""
    from learn import board_dial_run as DR
    from learn import board_page as BP

    return BP.clip_groups(sorted(docs), lambda a, b: DR.same_sound(docs[a], docs[a]["amp"], docs[b], docs[b]["amp"],
                                                                   canon))


def gate_of(settings):
    """(Pure.) A letter's gate values, shown beside every card (CARD_BESIDE)."""
    return {k: settings.get(k) for k in BESIDE_FIRST}


def head_diffs(a, b, ships):
    """(Pure.) CARD_BESIDE: the ship-list keys (and the gate's two) whose values differ between two letters' settings,
    the gate first. -> [{"key", "first", "second"}]."""
    keys = list(BESIDE_FIRST) + sorted(k for k in ships if k not in BESIDE_FIRST)
    out = []
    for k in keys:
        x, y = a.get(k), b.get(k)
        try:
            same = math.isclose(float(x), float(y), rel_tol=0, abs_tol=1e-9)
        except (TypeError, ValueError):
            same = str(x).strip().lower() == str(y).strip().lower()
        if not same:
            out.append({"key": k, "first": x, "second": y})
    return out


def pref_of(closer, letters, first):
    """(Pure.) One card's preference for `first` from its "closer" answer: 1, 0, 0.5 (a tie, "Neither is close" or both on
    one letter), or None (unanswered). An answer that is neither a letter nor a tie refuses."""
    if closer is None or closer == "":
        return None
    on = {L for L, g in letters.items() if first in g}
    if closer == NEITHER or str(closer).strip().lower() in TIES:
        return 0.5
    if closer not in letters:
        raise SystemExit(f"an answer {closer!r} is neither a letter nor a tie")
    if len(letters) == 1:
        return 0.5
    return 1.0 if closer in on else 0.0


def no_interval(doc):
    """(Pure.) Why a read's `without_seen` holds no interval, or None when it holds one (READ_RULES)."""
    row = doc["without_seen"]
    if row and row["lo90"] is not None:
        return None
    if not doc["read_ok"]:
        return "the sheet is not read"
    if not doc["controls_seen"]:
        return "no card is ticked"
    left = sum(t not in doc["controls_seen"] for t in doc["prefs"])
    return f"not ticked: {left} of {doc['answered']} cards. Under 3 there is no interval, so this is no reading"


def page_read(rid, key, answers, dks_codes=None, picks=None):
    """(Pure apart from the share's interval helpers.) The read's cell from key.json and the answers ({song_id: {"closer",
    ...}}): the cards are the key's differing songs; BRDI (brdi-1, with DKS's codes) or BRDJ (brdj-1); beside, for
    brdi-1, the pick agreement (AGREE_RULE) from the sealed two-start picks ({tag: "dial" or "model"}). READ_RULES:
    "neither", only when there is one, is how many of the share's ties were "Neither is close"."""
    from learn import board as B

    first = READS[rid]["first"]
    cards, answered, prefs = [], 0, {}
    for t in key["cards"]:
        lt = key["songs"][t]["letters"]
        p = pref_of((answers.get(t) or {}).get("closer"), lt, first)
        if p is not None:
            answered += 1
            prefs[t] = p
            cards.append((t, p))
    n = len(key["cards"])
    ok = n > 0 and answered >= B.min_read(n)
    share = D.brdi_share(cards, key["no_card"]) if ok else {"cards": len(cards), "share": None,
                                                            "reading": D.NOT_KNOWN, "void": True}
    seen = sorted(t for t in key["cards"] if (answers.get(t) or {}).get("controls_seen"))
    rest = [(t, p) for t, p in cards if t not in seen]
    without_seen = D.brdi_share(rest, 0) if ok and seen and len(rest) > 1 else None
    out = {"read": rid, "cards": n, "answered": answered, "read_ok": ok, "share": share, "prefs": prefs,
           "controls_seen": seen, "without_seen": without_seen}
    neither = sum((answers.get(t) or {}).get("closer") == NEITHER for t in key["cards"])
    if neither:
        out["neither"] = neither
    if without_seen and no_interval(out):
        without_seen["no_interval"] = no_interval(out)
    if rid == D.READ:
        out["code"] = D.brdi_code(ok, share["reading"], share["share"], dks_codes or {}, n)
        out["reason"] = D.brdi_reason(out["code"], dks_codes or {})
        out["then"] = D.brdi_then(out["code"])
        if picks is not None:
            out["agree"] = M.agree_read([(picks[t] == "dial", p) for t, p in cards])
    else:
        out["code"] = M.brdj_code(ok, share["reading"], share["share"], n)
    return out


def printed(doc, sha):
    """(Pure.) What `read` prints: the cell, how many answers were "Neither is close", and the row of the cards not
    ticked or why it has no interval."""
    row = doc["without_seen"]
    return {"code": doc["code"], "neither": doc.get("neither", 0), "sha256": sha,
            "without_seen": no_interval(doc) or {k: row[k] for k in ("cards", "share", "lo90", "hi90", "reading")}}


def opponent_of(entry):
    """(Pure.) brdj-1's other letter: the best of origin/main's sealed BRDI cell (brd-dial or the product)."""
    rec = (entry or {}).get(D.KEY_READ_OUT) or {}
    cell = next((c for c in D.BRDI_TABLE if c["code"] == rec.get("code")), None)
    if cell is None:
        raise SystemExit(f"origin/main's ledger has no {D.KEY_READ_OUT} with a BRDI cell: brdi-1 first")
    return cell["best"]


def install_refusal(rid, entry, key_sha, match_sha):
    """(Pure.) The install waits for the read's seal (the key's and the match's sha256) and, for brdi-1, DKS's outcome
    with dks_next 'page' (the DKS audit first); for brdj-1, Phase 8's MSB cell."""
    k = READS[rid]["key"]
    rec = (entry or {}).get(k)
    if not isinstance(rec, dict):
        return f"origin/main's ledger has no {k}: seal the key first"
    if rec.get("key_sha256") != key_sha or rec.get("match_sha256") != match_sha:
        return f"{k} does not hold this key.json and match.json"
    if rid == D.READ:
        codes = ((entry or {}).get(D.KEY_BUILT_OUT) or {}).get("codes")
        if not isinstance(codes, dict) or D.dks_next(codes) != "page":
            return f"origin/main's {D.KEY_BUILT_OUT} does not lead to the page (DKS's audit first)"
        return None
    return M.phase8_refusal(entry)


def sheet_refusal(doc, key):
    """(Pure.) Why an answers file is not a sheet of this page, or None (READ_RULES: asked before the seal)."""
    ans = doc.get("answers") if isinstance(doc, dict) else None
    if not isinstance(ans, dict) or "answers" in ans:
        return "the answers file does not hold the songs in one 'answers': keep the page's Copy form as it is"
    stray = sorted(set(ans) - set(key["cards"]))
    if stray:
        return f"an answer is for a song that is not on the page: {', '.join(stray)}"
    if not any((a or {}).get("closer") for a in ans.values()):
        return f"no song has a 'closer' in the answers file: 0 of {len(key['cards'])} songs are answered, nothing to read"
    return None


def answers_refusal(rid, entry, sha, answered, asked):
    """(Pure.) The read waits for phase_board_read_<read> to hold the answers' sha256. It says how many songs are answered,
    so that too few are not sealed."""
    from learn import board as B

    k = READS[rid]["read_key"]
    rec = (entry or {}).get(k)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        few = "" if answered >= B.min_read(asked) else ": too few for a read, so ask for the rest before sealing"
        return f"origin/main's ledger has no {k}: seal the answers first. {answered} of {asked} songs are answered{few}"
    return None if rec["sha256"] == sha else f"the answers are not {k}'s"


# --- the sources ------------------------------------------------------------------------------------------------------------------

def sources(rid, data=None, entry=None):
    """{tag: {entry: board doc (with "amp", "cls")}} of the two letters' presets for each released song."""
    from learn import board_dial_run as DR

    plan = DR.the_plan(data)
    out = {}
    for s, t in plan["released"]:
        dial = read(DR.preset_path(s, t, DR.DIAL_ROW, data))
        tame = read(DR.preset_path(s, t, DR.TAME_ROW, data))
        rec = read(DR.released_record_path(s, t, data))
        if dial is None or tame is None or rec is None:
            raise SystemExit(f"{s}/{t}: the released run has not run")
        dd = {**DR.bare(dial), "amp": rec["dial"]["amp"], "cls": rec["dial"]["cls"]}
        td = {**DR.bare(tame), "amp": rec["tame"]["amp"], "cls": rec["tame"]["cls"]}
        if rid == D.READ:
            out[t] = {D.DIAL: dd, D.PRODUCT: td}
            continue
        p3 = read(M.song_dir("released", s, t, data) / "pick3.json")
        if p3 is None:
            raise SystemExit(f"{s}/{t}: no three-start pick (Phase 8 first)")
        pk = p3["pick"]
        if pk == "dial":
            md = dd
        elif pk == "model":
            md = td
        else:
            rr = read(M.random_folder("released", s, t, data) / "route.json")
            if (rr or {}).get("route") != "rebuild":
                raise SystemExit(f"{s}/{t}: the pick is the random start but its route fell back (finding 1)")
            md = {**DR.output_doc(rr), "amp": rr.get("amp"), "cls": rr.get("cls")}
        opp = opponent_of(entry)
        out[t] = {M.MULTI: md, opp: dd if opp == D.DIAL else td}
    return out


# --- the steps ------------------------------------------------------------------------------------------------------------------

def do_letters(rid, data=None, entry=None, canon=None):
    """key.json, once (zero renders): per song the groups (SAME_SOUND_RULE), the letters, whether it gets a card; the
    differing cards; the beside rows to beside.json."""
    from learn import board_dial_run as DR

    pp = paths(rid, data)
    src = sources(rid, data, entry)
    freeze = read(DR.freeze_paths(data)[0])
    ships = list((freeze or {}).get("ship_list") or [])
    tt = titles()
    songs, cards, beside = {}, [], {}
    for t, docs in src.items():
        why = M.wet_refusal(docs)
        if why:
            raise SystemExit(f"{t}: {why}: the page says both letters are dry")
        g = groups_of(docs, canon)
        lt = letters_of(rid, t, g)
        s, title, part = tt[t]
        for L in lt:
            if len(f"{title} - {L}") > 35:
                raise SystemExit(f"{title} - {L} is longer than 35")
        card = len(g) > 1
        songs[t] = {"set": s, "title": title, "part": part, "letters": lt, "card": card,
                    "classes": {e: d["cls"] for e, d in docs.items()}, "amps": {e: d["amp"] for e, d in docs.items()}}
        if card:
            cards.append(t)
        a, b = sorted(docs)
        beside[t] = {"pair": [a, b], "heads": head_diffs(docs[a]["settings"], docs[b]["settings"], ships),
                     "gate": {e: gate_of(docs[e]["settings"]) for e in (a, b)},
                     "same_sound_stored": DR.same_sound_stored(docs[a], docs[b]),
                     "classes": songs[t]["classes"], "amps": songs[t]["amps"]}
    from learn import board as B

    doc = {"schema": SCHEMA["key"], "read": rid, "seed": f"{B.PAGE_SEED}|{rid}|<tag>", "songs": songs,
           "cards": cards, "no_card": len(songs) - len(cards), "diff_cards": len(cards),
           "page": len(cards) >= D.MIN_DIFF_CARDS, "rule": D.SAME_SOUND_RULE,
           "inert_only": sorted(t for t, s in songs.items() if not s["card"] and not beside[t]["same_sound_stored"]),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    sha = save_once(pp["key"], doc, rid, data)
    save_once(pp["beside"], {"schema": SCHEMA["beside"], "rule": D.CARD_BESIDE, "songs": beside,
                             "key_sha256": sha}, rid, data)
    return doc, sha


def page_refusal(key):
    """(Pure.) No page under MIN_DIFF_CARDS differing cards."""
    from learn import board_dial_run as DR

    return DR.page_refusal(int(key["diff_cards"]))


def do_stage(rid, data=None, entry=None):
    """The card songs' letters as X files under staged/ (zero renders), each read back equal to its source."""
    from learn import board_tame_page as TP

    pp = paths(rid, data)
    key = read(pp["key"])
    if key is None:
        raise SystemExit("no key.json (`letters` first)")
    why = page_refusal(key)
    if why:
        raise SystemExit(why)
    src = sources(rid, data, entry)
    out = {}
    for t in key["cards"]:
        s = key["songs"][t]
        rec = {}
        for L, g in s["letters"].items():
            doc = src[t][g[0]]
            name = f"{s['title']} - {L}"
            dst = pp["staged"] / f"{name}.xml"
            why = write_refusal(dst, rid, data)
            if why:
                raise SystemExit(why)
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                TP.write_letter(doc, doc["amp"], doc["cls"], dst, name)
            got = TP.file_values(dst)
            fol = TP.followers()
            bad = TP.values_diff(doc["settings"], got, sorted(k for k in doc["settings"] if k not in fol))
            if bad or TP.file_select(got) != int(doc["select"]):
                raise SystemExit(f"{dst.name}: differs from its source in {bad[:6]}")
            rec[L] = {"file_sha256": file_sha(dst),
                      "x_followers": TP.values_diff(doc["settings"], got,
                                                    sorted(k for k in fol if k in doc["settings"]))}
        out[t] = rec
    return out


def do_match(rid, data=None, make=None, log=print, entry=None):
    """brdu-1's level match on each card song's rebuilt DI (renders: 2 a letter, then 2 a final): match.json once."""
    import numpy as np

    from learn import board_dial_run as DR
    from learn import board_tame as T
    from learn import board_tame_page as TP
    from learn import board_tame_run as TR
    from learn import product_parity as PP

    pp = paths(rid, data)
    if pp["match"].exists():
        raise SystemExit(f"{pp['match']} exists: written once")
    key = read(pp["key"])
    why = page_refusal(key)
    if why:
        raise SystemExit(why)
    plan = DR.the_plan(data)
    mk = make or TR.path_gate(plan)
    td = TP.t_default(data)
    PP.disk_guard()
    PP.machine_check()
    src = sources(rid, data, entry)
    songs, renders = {}, 0
    for t in key["cards"]:
        s = key["songs"][t]
        x32 = np.load(DR.folder("dial", s["set"], t, data) / "rebuilt.npy").astype(np.float32)
        ys, lu, g0 = {}, {}, {}
        for L, g in s["letters"].items():
            doc = src[t][g[0]]
            ys[L], _ = TP.render_file(mk, pp["staged"] / f"{s['title']} - {L}.xml", x32, sorted(doc["settings"]))
            renders += 2
            lu[L], g0[L] = TP.lufs_full(ys[L]), float(doc["settings"][T.OUTPUT])
        reach = {L: TP.lufs_full(ys[L] * 10 ** ((TP.GAIN_RANGE[1] - g0[L]) / 20)) for L in ys}
        target, why = TP.target_of(reach, td)
        rec = {"target_lufs": target, "why": why, "reach_lufs": reach, "letters": {}}
        finals = {}
        for L, g in s["letters"].items():
            doc = src[t][g[0]]
            d = TP.gain_for(lambda dd, y=ys[L]: TP.lufs_full(y * 10 ** (dd / 20)), target, target - lu[L])
            gain = min(TP.GAIN_RANGE[1], max(TP.GAIN_RANGE[0], TP.grid(g0[L] + d)))
            srcf = pp["staged"] / f"{s['title']} - {L}.xml"
            dst = pp["final"] / srcf.name
            why2 = write_refusal(dst, rid, data)
            if why2:
                raise SystemExit(why2)
            TP.set_output(srcf, dst, gain)
            va, vb = TP.file_values(srcf), TP.file_values(dst)
            diff = TP.values_diff(va, vb, sorted(set(va) | set(vb)))
            if [k for k in diff if k != T.OUTPUT]:
                raise SystemExit(f"{dst.name}: differs from its staged file beyond the output gain: {diff}")
            yf, _ = TP.render_file(mk, dst, x32, sorted(doc["settings"]))
            renders += 2
            applied = round(gain - g0[L], 6)
            finals[L] = TP.lufs_full(yf)
            rec["letters"][L] = {"gain_before": g0[L], "gain_after": gain, "applied_db": applied,
                                 "lufs_before": lu[L], "lufs_after": finals[L],
                                 "null_db": TP.null_db(yf, ys[L], applied),
                                 "peak_after_dbfs": float(20 * np.log10(max(float(np.max(np.abs(yf))), 1e-12))),
                                 "file_sha256": file_sha(dst)}
        rec["spread_db"] = max(finals.values()) - min(finals.values())
        bad = [L for L, r in rec["letters"].items() if r["null_db"] > TP.NULL_DB]
        if rec["spread_db"] > TP.MATCH_DB or bad:
            raise SystemExit(f"{t}: the match failed (spread {rec['spread_db']:.3f} dB, nulls over {TP.NULL_DB}: {bad})")
        songs[t] = rec
        log(f"MATCH {t}: target {target:.2f} LUFS; spread {rec['spread_db']:.3f} dB")
    doc = {"schema": SCHEMA["match"], "key_sha256": file_sha(pp["key"]), "t_default": td, "songs": songs,
           "renders": renders, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return doc, save_once(pp["match"], doc, rid, data)


def do_cards(rid, data=None):
    """cards.json (zero renders): one numbered card per differing song in the regular layout; no entry names."""
    pp = paths(rid, data)
    key, m = read(pp["key"]), read(pp["match"])
    if key is None or m is None:
        raise SystemExit("key.json and match.json first")
    why = page_refusal(key)
    if why:
        raise SystemExit(why)
    cards = []
    for i, t in enumerate(key["cards"], 1):
        s = key["songs"][t]
        c = {"card": i, "song_id": t, "title": s["title"], "letters": sorted(s["letters"]),
             "files": [f"{s['title']} - {L}.xml" for L in sorted(s["letters"])], "db": f"{READS[rid]['db']}/{t}",
             "note": SEEN_NOTE, "checkbox": {"id": "controls_seen", "label": "I looked at the knobs for this song",
                                             "kind": "checkbox"},
             "monitor": "all letters of this song play at one level"}
        if s.get("part"):
            c["part"] = s["part"]
        cards.append(c)
    doc = {"schema": SCHEMA["cards"], "read": rid, "page_note": DRY_NOTE, "key_sha256": file_sha(pp["key"]),
           "match_sha256": file_sha(pp["match"]), "cards": cards, "no_card": key["no_card"],
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return doc, save_once(pp["cards"], doc, rid, data)


def seal_doc(rid, key, key_sha, match, match_sha, presets, picks_sha=None):
    """(Pure.) The read's seal body (phase_board_dial_released or phase_board_multi_released): the key's and the
    match's sha256, both letters' presets' sha256 per song, the differing cards, the two-start picks' sha256 (brdi-1).
    Not the key itself and no settings values."""
    songs = {t: {"title": s["title"], "card": s["card"], "letters": len(s["letters"]), "presets": presets[t]}
             for t, s in key["songs"].items()}
    for t in key["cards"]:
        m = match["songs"][t]
        songs[t].update({"target_lufs": round(m["target_lufs"], 3), "spread_db": round(m["spread_db"], 4),
                         "worst_null_db": max(r["null_db"] for r in m["letters"].values())})
    body = {"sealed": f"{rid}'s key, level match and presets, before any install", "read": rid,
            "key_sha256": key_sha, "match_sha256": match_sha, "diff_cards": key["diff_cards"],
            "no_card": key["no_card"], "page_db": READS[rid]["db"], "songs": songs,
            "kept": ["blind letters, re-randomised per song by the read's own seed string",
                     "same sound (identical apart from the output gain) shares a letter: no card",
                     "level-matched by outputGain only, each final file nulled against its first render",
                     "the controls-seen checkbox", "the regular layout, one card per differing song"]}
    if rid == D.READ:
        body.update({"letters_dry": True, "picks2_sha256": picks_sha, "agree": M.AGREE_RULE})
    return body


def do_seal(rid, data=None, entry=None):
    from learn import board_dial_run as DR

    pp = paths(rid, data)
    key, m = read(pp["key"]), read(pp["match"])
    if key is None or m is None:
        raise SystemExit("key.json and match.json first")
    if m.get("key_sha256") != file_sha(pp["key"]):
        raise SystemExit("match.json was made from another key.json")
    src = sources(rid, data, entry)
    presets = {t: {e: DR.doc_sha(d) for e, d in docs.items()} for t, docs in src.items()}
    picks_sha = file_sha(M.picks2_path(data)) if rid == D.READ else None
    if rid == D.READ and not M.picks2_path(data).exists():
        raise SystemExit("no picks2.json: brd-multi's two-start pick is sealed with the letters (`board_multi pick2`)")
    return {READS[rid]["key"]: seal_doc(rid, key, file_sha(pp["key"]), m, file_sha(pp["match"]), presets, picks_sha)}


def do_install(rid, data=None, entry=None, user_dir=None, date=None):
    """The install (no renders): earlier files of these titles moved aside (never over a file), the final files copied
    in (never over a file), each installed file's sha256 checked."""
    from learn import board_tame as T
    from learn import board_tame_page as TP
    from learn import product_parity as PP

    user_dir = pathlib.Path(user_dir or TP.USER_DIR)
    e = PP.main_entry() if entry is None else entry
    pp = paths(rid, data)
    why = install_refusal(rid, e, file_sha(pp["key"]), file_sha(pp["match"]))
    if why:
        raise SystemExit(why)
    key, m = read(pp["key"]), read(pp["match"])
    aside = T.data_root(data) / "board-realread" / f"replaced-{date or time.strftime('%Y-%m-%d')}"
    moved, put = [], []
    for t in key["cards"]:
        s = key["songs"][t]
        for p in TP.moved_aside(user_dir, s["title"]):
            dst = aside / p.name
            if dst.exists():
                raise SystemExit(f"{dst} exists: nothing is moved over it")
            aside.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(dst))
            moved.append({"from": str(p), "to": str(dst), "sha256": file_sha(dst)})
        for L in sorted(s["letters"]):
            src = pp["final"] / f"{s['title']} - {L}.xml"
            dst = user_dir / src.name
            if dst.exists():
                raise SystemExit(f"{dst} exists: nothing is copied over it")
            shutil.copyfile(src, dst)
            if file_sha(dst) != m["songs"][t]["letters"][L]["file_sha256"]:
                raise SystemExit(f"{dst}: the installed file is not the matched one")
            put.append({"file": dst.name, "sha256": file_sha(dst)})
    doc = {"moved_aside": moved, "installed": put, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(pp["install"], doc, rid, data)
    return doc


def do_read(rid, answers_path, data=None, entry=None):
    """The read (zero renders), read.json once, after phase_board_read_<read> holds the answers' sha256."""
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    sha, sheet = file_sha(answers_path), read(answers_path)
    pp = paths(rid, data)
    key = read(pp["key"])
    why = sheet_refusal(sheet, key)
    if why:
        raise SystemExit(why)
    ans, cards = sheet["answers"], key["cards"]
    prefs = [pref_of((ans.get(t) or {}).get("closer"), key["songs"][t]["letters"], READS[rid]["first"]) for t in cards]
    why = answers_refusal(rid, e, sha, sum(p is not None for p in prefs), len(cards))
    if why:
        raise SystemExit(why)
    codes, picks = None, None
    if rid == D.READ:
        codes = ((e or {}).get(D.KEY_BUILT_OUT) or {}).get("codes")
        if not isinstance(codes, dict):
            raise SystemExit(f"origin/main's {D.KEY_BUILT_OUT} holds no DKS codes")
        sealed = ((e or {}).get(D.KEY_RELEASED) or {}).get("picks2_sha256")
        if not sealed or sealed != file_sha(M.picks2_path(data)):
            raise SystemExit(f"picks2.json is not the one {D.KEY_RELEASED} sealed")
        picks = {t: s["pick"] for t, s in read(M.picks2_path(data))["songs"].items()}
    body = page_read(rid, key, ans, codes, picks)
    doc = {"schema": SCHEMA["read"], "answers_sha256": sha, "key_sha256": file_sha(pp["key"]),
           **body, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return doc, save_once(pp["read"], doc, rid, data)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_dial_page", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("letters", "stage", "match", "cards", "seal", "install", "read"):
        p = sub.add_parser(c)
        p.add_argument("--read", choices=sorted(READS), required=True)
        p.add_argument("--data-dir", default=None)
        if c == "read":
            p.add_argument("--answers", required=True)
    a = ap.parse_args(argv)
    from learn import board_dial_run as DR

    if a.cmd in ("letters", "stage", "match", "cards", "seal"):
        e, _ = DR.run_guard(a.data_dir)
        if a.read == M.READ_J:
            M.guard(a.data_dir, e)
    else:
        e = None
    if a.cmd == "letters":
        doc, sha = do_letters(a.read, a.data_dir, e)
        print(f"KEY: {doc['diff_cards']} cards differ, page {doc['page']}; sha256 {sha}")
    elif a.cmd == "stage":
        print(json.dumps(do_stage(a.read, a.data_dir, e), indent=1))
    elif a.cmd == "match":
        doc, sha = do_match(a.read, a.data_dir, log=lambda m: print(m, flush=True), entry=e)
        print(f"MATCH {doc['renders']} renders; sha256 {sha}")
    elif a.cmd == "cards":
        doc, sha = do_cards(a.read, a.data_dir)
        print(json.dumps(doc, indent=1))
    elif a.cmd == "seal":
        print(json.dumps(do_seal(a.read, a.data_dir, e), indent=1, ensure_ascii=False))
    elif a.cmd == "install":
        print(json.dumps(do_install(a.read, a.data_dir), indent=1))
    else:
        doc, sha = do_read(a.read, a.answers, a.data_dir)
        print(json.dumps(printed(doc, sha)))


if __name__ == "__main__":
    sys.exit(main())
