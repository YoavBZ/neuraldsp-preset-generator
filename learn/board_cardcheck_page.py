"""cardcheck-1's two pages and its read (Phase 1 of the real-song plan, unit U2; ledger `board` `phase_board_read_cardcheck-1`
and `_outcome`; the rules in `learn/board_cardcheck.py`). The pages render nothing: they play the clips the run wrote.

    $MAIN -m learn.board_cardcheck_page page --data-dir D        # both pages; seal both keys before publishing
    $MAIN -m learn.board_cardcheck_page read --keep-answers FILE --answers FILE --data-dir D   # once
    $MAIN -m learn.board_cardcheck_page outcome --data-dir D     # the cell, the rows, the limits

**Part 1, the real cards** (the scope layout, `board_page`'s scope player and card frame): one card a real card that
passed the carrier rule (`cardsets.json`), headed by its title, artist and part (`board_page.real_heading`), with the
Song and the Version to play (looping together, switching instantly) and the five answers `board_cardcheck.KEEP_ANSWERS`
and a note; the order seeded. "Not yet scoped" is in the key only. -> reads/cardcheck-1/keep/key.json and keep/page/.

**Part 2, the known-truth check** (the read layout, `board_page.build_read_page_n` unchanged): songs.json's page songs as
first hearings and 2 repeats (one clean, one crunch), brd-rebuild and brd-model on two letters, blind, the letters
balanced within class and side (`balance_letters_n` with the side as stratum); the clips are the own card set's (the
screen's); every clip within 0.5 LU of the Song. -> reads/cardcheck-1/key.json and page/.

Both pages ask for headphones and the listening device, save answers in the page's db and the browser, and are checked
for leaks before anything is written: no entry name, recipe, built song's tag or title, session or path.

**The read** (`read`), once: both keys' sha256 must be phase_board_read_cardcheck-1's on origin/board (fields
`sha256` and `keep_sha256`); `board_cardcheck.brdk_outcome` codes BRDK_TABLE (a page under `board.min_read`: BRDK-void,
logged, nothing read; a can't-judge mark is an answer and never enters a row). -> answers.json, keep/answers.json,
read.json; reads.jsonl's row.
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
from learn import board_cardcheck as K  # noqa: E402
from learn import board_cardcheck_run as KR  # noqa: E402
from learn import board_page as P  # noqa: E402

KEEP_WORDS = ("moises", "cprime", "C′", "rebuild", "otherfold", "carrier", "separat")


def keep_dir(root=None):
    return B.read_dir(K.READ, root) / K.KEEP_DIR


def keep_key_path(root=None):
    return keep_dir(root) / "key.json"


# --- part 1: the real cards (pure parts) ---------------------------------------------------------------------------------

def keep_intro(count):
    """Part 1's intro in plain words: what plays, each answer, headphones, the device."""
    return ('<h1>Keep or drop: the real-song cards</h1>\n<p class="intro">'
            f"{count} clips of about 10 seconds from real recordings, looping. <b>Song</b> is the recording. "
            "<b>Version</b> is the same recording with its lead guitar replaced by a stand-in guitar in another tone, "
            "playing the same part. Both loop together and switch instantly at the same moment: tap a button, or press "
            "R (Song) and A (Version); Space stops. One song comes twice. <b>Keep</b> a card if the Version sounds like "
            "a fair stand-in for the recording: the same notes, the rest of the band as in the Song, a guitar you could "
            "judge a tone on. Otherwise tap the reason: <b>missing or wrong notes</b> (the Version's guitar drops notes "
            "or plays other ones); <b>other instruments changed</b> (the band around the guitar sounds different from "
            "the Song); <b>guitar processed or broken</b> (the Version's guitar sounds garbled, smeared or artificial). "
            "If you can't decide, tap <b>Not sure</b>: it counts as not kept. A note is welcome. All clips are set to the "
            f"same loudness. <b>Headphones, please.</b> {P.SAVE_LINE}</p>\n{P.device_html()}\n"
            '<p class="intro" id="loader"></p>')


def keep_cards_html(items):
    """One card a real card: the heading (title, artist, part), the Song and the Version to play, the answers and a
    note (`board_page.scope_cards_html`'s frame with the Version on letter A)."""
    out = []
    for it in items:
        vs = "".join(f'<button type="button" data-c="{v}">{t}</button>' for v, t in K.KEEP_ANSWERS)
        out.append(
            f'<article class="item" data-id="{it["id"]}" data-n="{it["n"]}" data-letters="A">'
            f'<div class="num">{it["n"]} / {len(items)}</div>{P.real_heading(it)}<div class="plays">'
            '<button type="button" class="src" data-k="ref" aria-pressed="false">Song (R)</button>'
            '<button type="button" class="src" data-k="A" aria-pressed="false">Version (A)</button>'
            '<button type="button" class="stop" aria-label="Stop">&#9632;</button></div><p class="now"></p>'
            f'<div class="q">Keep or drop this card?</div><div class="conf verdicts">{vs}</div>'
            '<input class="note" type="text" placeholder="Note (optional)" aria-label="Note">'
            '<div class="done"></div></article>')
    return "".join(out)


KEEP_JS_EDITS = (('NAMES = {ref: "the Song", A: "A",', 'NAMES = {ref: "the Song", A: "the Version",'),)


def keep_js():
    """The scope page's player (`board_page.scope_js`), the Version named on letter A."""
    return P._edit(P.scope_js(), KEEP_JS_EDITS, "the scope page's player")


def keep_items(cards, real):
    """(Pure apart from `random`.) Part 1's items in a seeded order: every real card that passed (cardsets.json's
    `cards`, kind real), with its title, artist, part and guitar (real.json's record; a card with none refuses).
    -> [{id, n, card, tag, cardset, ...}]."""
    got = sorted(cid for cid, r in cards.items() if r.get("passes") and r.get("kind") == "real")
    missing = sorted({cards[c]["tag"] for c in got} - set(real))
    if missing:
        raise SystemExit(f"real cards with no real.json record: {missing}")
    random.Random(f"{B.PAGE_SEED}|{K.READ}|keep").shuffle(got)
    out = []
    for n, cid in enumerate(got, 1):
        r, s = cards[cid], real[cards[cid]["tag"]]
        out.append({"id": f"k{n}", "n": n, "card": cid, "tag": r["tag"], "cardset": r["cardset"],
                    "title": s["title"], "artist": s["artist"], "part": s["part"], "guitar": s.get("guitar"),
                    "scoped": bool(r.get("scoped", True)),
                    "note": None if r.get("scoped", True) else "not yet scoped"})
    return out


def keep_verdicts(items, answers):
    """(Pure.) Part 1's stored answers -> {card: {"cardset", "verdict", "note"}}: an answer the page never offered
    refuses; an unanswered card's verdict is None (counted, never a Keep)."""
    known = {v for v, _ in K.KEEP_ANSWERS}
    out = {}
    for it in items:
        a = answers.get(it["id"]) or {}
        v = a.get("conf")
        if v is not None and v not in known:
            raise SystemExit(f"{it['id']}: an answer this page never offered ({v!r})")
        out[it["card"]] = {"cardset": it["cardset"], "tag": it["tag"], "verdict": v, "note": a.get("note")}
    return out


# --- the pages (zero renders) -----------------------------------------------------------------------------------------------

def part2_songs(sd):
    """songs.json's page songs as the page builder's songs, the side as stratum (letters balanced within class and
    side)."""
    songs = [{"tag": t, "class": sd["songs"][t]["cls"], "kind": "built"} for t in sd["page"]]
    return songs, {t: sd["songs"][t]["side"] for t in sd["page"]}


def private_words(ctx, sd, board):
    """What no page may show: the board's leak words (entries, tags, titles of built songs, draw fields), every
    known-truth song's tag, and the screen's and page 3's draw fields (units, sessions, players, label keys)."""
    words = P.leak_words(board, ctx.root, K.PAIR) | set(sd["songs"]) | set(K.CARDSETS.values())
    for lab in ("screen", "clean3"):
        dj = KR.root_dir(lab, ctx.data) / "draw.json"
        if dj.exists():
            for d in json.loads(dj.read_text()).get("songs") or []:
                words |= {str(d.get("unit") or ""), str(d.get("cluster") or ""), str(d.get("who") or ""),
                          str((d.get("label") or {}).get("key") or ""),
                          str((d.get("lender") or {}).get("session") or ""), str((d.get("lender") or {}).get("band") or "")}
    return {w for w in words if len(w) > 2}


def page_refusal(ctx):
    """Why the pages may not be built, or None: the selection and the screen sealed (`songs_doc`, `screen_doc`), the
    render step done, neither page built."""
    if B.key_path(K.READ, ctx.root).exists() or keep_key_path(ctx.root).exists():
        return f"{K.READ}: a page exists: the pages are built once"
    rd = KR.read_json(KR.render_json(ctx.data))
    if rd is None:
        return "render.json is missing: `render` first"
    if rd.get("screen_sha256") != B.file_sha(KR.screen_json(ctx.data)) or rd.get("cardsets_sha256") != B.file_sha(
            KR.cardsets_json(ctx.data)):
        return "render.json was not made from this screen and these card sets"
    return None


def checked_keep_items(ctx, cs):
    """Part 1's items, refused (before anything is written: the code review's fix 3) when no real card passed."""
    from learn import board_real as BR

    real = {s["tag"]: s for s in BR.real_records(ctx.root)["songs"]}
    items = keep_items(cs["cards"], real)
    if not items:
        raise SystemExit("no real card passed the carrier rule: nothing to ask; nothing written (BRDK-bad's evidence, "
                         "to the audit)")
    return items


def build_keep_page(ctx, cs, board, words, items=None):
    """Part 1's page and key (zero renders). -> (key, its sha256)."""
    import numpy as np

    items = items if items is not None else checked_keep_items(ctx, cs)
    audio, levels = {}, {}
    for it in items:
        croot = K.cardset_root(it["cardset"], ctx.data)
        ref, clip = P.clip_paths(it["tag"], K.MODEL, croot)
        for p in (ref, clip):
            if not p.exists():
                raise SystemExit(f"{it['card']}: {p.name} is not written: `render` first")
        lev, info, lufs, off = P.level_group({"ref": np.load(ref), "A": np.load(clip)})
        if off:
            raise SystemExit(f"{it['card']}: the Version is off the Song's loudness after levelling: stop and audit")
        levels[it["id"]] = {"levels": info, "lufs": lufs, "clip_sha256": B.file_sha(clip)}
        for k, y in lev.items():
            audio[f"{it['id']}-{k}"] = y
    shown = [{k: it[k] for k in ("id", "n", "title", "artist", "part", "guitar")} for it in items]
    kd = keep_dir(ctx.root)
    got = P.write_pages(kd / "page", keep_intro(len(items)), keep_cards_html(shown), shown, audio, keep_js(),
                        "Keep Or Drop", words | set(KEEP_WORDS), ladder=False)
    key = {"schema": K.SCHEMAS["keep_key"], "read": K.READ, "build": got["build"], "seed": B.PAGE_SEED,
           "items": items, "levels": levels, "answers": [v for v, _ in K.KEEP_ANSWERS], "rule": K.KEEP_RULE,
           "cardsets_sha256": B.file_sha(KR.cardsets_json(ctx.data)),
           "left_out": {k: v for k, v in cs["left_out"].items() if not k.endswith("/" + K.OTHER)},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    kp = keep_key_path(ctx.root)
    kp.write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n")
    return key, B.file_sha(kp)


def do_page(ctx):
    """Both pages (zero renders), once. -> {keep_sha256, sha256}."""
    sd = KR.songs_doc(ctx)
    KR.screen_doc(ctx)
    cs = KR.cardsets_doc(ctx)
    why = page_refusal(ctx)
    if why:
        raise SystemExit(why)
    items = checked_keep_items(ctx, cs)                    # fix 3: before anything is written
    board = ctx.load_board()
    words = private_words(ctx, sd, board)
    songs, strata = part2_songs(sd)
    croot = K.cardset_root(K.OWN, ctx.data)
    key = P.build_read_page_n(K.READ, list(K.PAIR), K.PAIR, songs, board, ctx.root,
                              roots={s["tag"]: croot for s in songs}, words=words, strata=strata,
                              extra={"page": K.READ, "songs_sha256": B.file_sha(KR.songs_path(ctx.data)),
                                     "screen_sha256": B.file_sha(KR.screen_json(ctx.data)),
                                     "cardsets_sha256": B.file_sha(KR.cardsets_json(ctx.data)),
                                     "cardset": K.CARDSETS[K.OWN], "sides": strata,
                                     "re_hearing": "every song on this page was heard before (A8): tell the user "
                                                   "before the sitting"})
    if key["balance"] is None:
        raise SystemExit("the key holds no letter balance")
    kk, ksha = build_keep_page(ctx, cs, board, words, items)
    sha = B.file_sha(B.key_path(K.READ, ctx.root))
    print(f"for the ledger's {K.KEY_READ}, before publishing: key.json sha256 {sha} (field sha256); keep/key.json "
          f"sha256 {ksha} (field keep_sha256); {len(kk['items'])} real cards, {len(key['items'])} known-truth cards")
    return {"sha256": sha, "keep_sha256": ksha}


# --- the read (once) -------------------------------------------------------------------------------------------------------

def read_once_checks(broot):
    if B.read_json(K.READ, broot).exists():
        raise SystemExit(f"{K.READ}: read.json exists: a page is read once")
    why = B.read_once_refusal(B.read_log(broot), K.READ)
    if why:
        raise SystemExit(why)


def answers_of(path, build):
    raw = pathlib.Path(path).read_text()
    ex = KR.stored_answers(raw)
    if ex.get("build") != build:
        raise SystemExit(f"{path}: build {ex.get('build')}, this page's is {build}")
    return raw, ex.get("answers") or {}


def do_read(ctx, keep_answers, answers):
    """cardcheck-1's read (zero renders), once. -> read.json's body."""
    broot = ctx.root
    kp, kkp = B.key_path(K.READ, broot), keep_key_path(broot)
    if not kp.exists() or not kkp.exists():
        raise SystemExit(f"{K.READ}: the pages are not built")
    read_once_checks(broot)
    led = ctx.ledger()
    why = (B.seal_refusal(led, K.KEY_READ, B.file_sha(kp)) or
           B.seal_refusal(led, K.KEY_READ, B.file_sha(kkp), "keep_sha256"))
    if why:
        raise SystemExit(why)
    sd = KR.songs_doc(ctx)
    sc = KR.screen_doc(ctx)
    key, kk = json.loads(kp.read_text()), json.loads(kkp.read_text())
    if (key["first"], key["second"]) != K.PAIR:
        raise SystemExit(f"{K.READ}'s key does not hold the declared pair")
    raw2, a2 = answers_of(answers, key["build"])
    raw1, a1 = answers_of(keep_answers, kk["build"])
    cards = P.read_cards(key, a2, {})
    verdicts = keep_verdicts(kk["items"], a1)
    truth = {t: s["side"] for t, s in sd["songs"].items()}
    classes = {t: s["cls"] for t, s in sd["songs"].items()}
    folds = {t: s["fold"] for t, s in sd["songs"].items()}
    n_first = P.first_hearings(key["items"])
    out = K.brdk_outcome(verdicts, cards, truth, len(kk["items"]), n_first, classes, folds, sd["limits"],
                         {k: v.get("card") for k, v in sc["prediction"].items() if isinstance(v, dict)})
    if out["code"] == "BRDK-void":
        B.append_read({"read": K.READ, "event": "void", "first": key["first"], "second": key["second"],
                       "key_sha256": B.file_sha(kp), "keep_sha256": B.file_sha(kkp), **out["answered"]}, broot)
        raise SystemExit(f"BRDK-void: {out['answered']}: finish the page")
    B.answers_path(K.READ, broot).write_text(raw2)
    (keep_dir(broot) / "answers.json").write_text(raw1)
    out.update({"schema": K.SCHEMAS["read"], "read": K.READ, "build": key["build"], "keep_build": kk["build"],
                "first": key["first"], "second": key["second"], "verdicts": verdicts,
                "key_sha256": B.file_sha(kp), "keep_sha256": B.file_sha(kkp),
                "answers_sha256": B.file_sha(B.answers_path(K.READ, broot)),
                "keep_answers_sha256": B.file_sha(keep_dir(broot) / "answers.json"),
                "device": {"keep": a1.get("device"), "read": a2.get("device")},
                "loader": {"keep": a1.get("_loader"), "read": a2.get("_loader")},
                "repeats": P.repeats_agree(key, a2), "songs_sha256": B.file_sha(KR.songs_path(ctx.data)),
                "screen_sha256": B.file_sha(KR.screen_json(ctx.data)), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    B.read_json(K.READ, broot).write_text(json.dumps(out, indent=1, default=str, ensure_ascii=False) + "\n")
    B.append_read({"read": K.READ, "event": "read", "first": out["first"], "second": out["second"], "code": out["code"],
                   "key_sha256": out["key_sha256"], "keep_sha256": out["keep_sha256"],
                   "rows": {k: out["rows"][k] for k in ("agreement", "a_m", "a_r", "lean")}}, broot)
    return out


# --- the outcome ----------------------------------------------------------------------------------------------------------------

def _iv(row):
    if not row:
        return "no cards"
    lo, hi = row.get("lo90"), row.get("hi90")
    span = f"[{lo:.3f}, {hi:.3f}]" if lo is not None and hi is not None else "[no interval]"
    return (f"{row['share']:.3f} {span} on {row['cards']} songs ({row['above']}/{row['ties']}/{row['below']}): "
            f"{row['reading']}")


def lean_note(rows, k):
    """(Pure.) The raw lean's centring label (fix 1), else ''."""
    note = ((rows or {}).get(k) or {}).get("note") if k == "lean" else None
    return f" [{note}]" if note else ""


def balanced_line(pad, rows):
    """(Pure.) The side-balanced lean's line (fix 1), or none."""
    b = (rows or {}).get("lean_balanced")
    if not b:
        return []
    lo, hi = b.get("lo90"), b.get("hi90")
    span = f"[{lo:.3f}, {hi:.3f}]" if lo is not None and hi is not None else "[no interval]"
    return [f"{pad}lean, side-balanced (sides {b['sides'][0]}/{b['sides'][1]}): {b['share']:.3f} {span}: "
            f"{b['reading']}"]


def outcome_lines(r):
    """(Pure.) The cell, its next step, the four rows (the prediction by the score beside), the real cards, the limits."""
    lines = [f"{r['code']}: {r['then']}", f"current best: {r['best']}"]
    for k in ("agreement", "a_m", "a_r", "lean"):
        lines.append(f"  {k}: {_iv(r['rows'][k])}{lean_note(r['rows'], k)}")
    lines += balanced_line("  ", r["rows"])
    for group in ("by_class", "by_fold"):                     # fix 2: A2's rows by class and by fold, beside
        for name, rows in sorted((r["rows"].get(group) or {}).items()):
            for k in ("agreement", "a_m", "a_r", "lean"):
                lines.append(f"  beside, {name}, {k}: {_iv(rows.get(k))}{lean_note(rows, k)}")
            lines += balanced_line(f"  beside, {name}, ", rows)
    pred = (r.get("prediction") or {}).get("page") or {}
    for k in ("agreement", "a_m", "a_r", "lean"):
        if pred.get(k):
            lines.append(f"  predicted by the score, {k}: {_iv(pred[k])}")
    ks = r["keep"]
    lines.append(f"  real cards kept: {ks['kept']} (an X-LANCE card kept: {ks['keep']}; the Moises card kept: "
                 f"{ks['moises_keep']})")
    for name in ("clean_truth_model", "familiarity", "separation"):
        lines.append(f"  limit: {((r.get('limits') or {}).get(name) or {}).get('says')}")
    return lines


def do_outcome(ctx):
    p = B.read_json(K.READ, ctx.root)
    if not p.exists():
        raise SystemExit(f"{K.READ}: not read")
    r = json.loads(p.read_text())
    for ln in outcome_lines(r):
        print(ln)
    print(f"for the ledger's {K.KEY_READ_OUT}: code {r['code']}, read_sha256 {B.file_sha(p)}")
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_cardcheck_page", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("page", "read", "outcome"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "read":
            p.add_argument("--keep-answers", required=True, help="part 1's exported answers")
            p.add_argument("--answers", required=True, help="part 2's exported answers")
    a = ap.parse_args(argv)
    ctx = KR.Ctx(a.data_dir)
    if a.cmd == "page":
        do_page(ctx)
    elif a.cmd == "read":
        r = do_read(ctx, a.keep_answers, a.answers)
        for ln in outcome_lines(r):
            print(ln)
    else:
        do_outcome(ctx)


if __name__ == "__main__":
    main()
