"""cardcheck-1's run (Phase 1 of the real-song plan, unit U1; ledger `board` `phase_board_cardcheck`, `_songs`, `_screen`;
the rules in `learn/board_cardcheck.py`): the known-truth songs selected, the card sets staged, the score screen, and the
real cards' renders.

    $MAIN -m learn.board_cardcheck_run select --dry-run --data-dir D   # zero renders, nothing written
    $MAIN -m learn.board_cardcheck_run select --data-dir D             # songs.json once; seal _songs
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_cardcheck_run rebuild-real --data-dir D   # demucs venv, CPU
    $MAIN -m learn.board_cardcheck_run cardsets --data-dir D           # zero renders, once
    $MAIN -u -m learn.board_cardcheck_run screen --data-dir D          # renders; screen.json; seal _screen
    $MAIN -u -m learn.board_cardcheck_run render --data-dir D          # renders: the real cards

Every file is written once, under <board root>/cardcheck/ (`board_cardcheck.work_root`) and the card sets'
<board root>/cardsets/<set>/ (`board_cardcheck.cardset_root`, the board's layout). No sealed song is changed.
- **select** (zero renders): the sealed keys, answers, read.json and hold.json of brdr-1, brdr-2, brdr-3 and brdt-1,
  each checked against its seal on origin/board; every song's hearings of brd-rebuild over brd-model
  (`board_cardcheck.hearing_prefs`) and its half-B ln_B (the holds' per_song); `select_known_truth` (A1); its root, class
  and carrier fold; the limits (A8); the render estimate. -> songs.json (its sha256 into phase_board_cardcheck_songs).
- **rebuild-real** (the demucs venv, CPU, OMP_NUM_THREADS=2): C′ fold 2 (`board_rebuild_run.torch_recipe`, the net and
  the average pinned by sha256) on each real card's stem: the 5 real songs of version 2 and Autumn Leaves' X-LANCE and
  Moises stems; each rebuild's largest difference from D0's saved real rebuild where D0 made one. -> rebuild-real/.
- **cardsets** (zero renders): per known-truth song, its own card set (the Song, the X-LANCE stem, the backing, brd-
  rebuild's carrier: A9 by sha256) and, where the other fold saw neither its DI nor its session (A6 b), the other fold's
  (D0's or page 3's saved rebuild through the carrier rule); per real card, the sealed Song, stem and backing and the
  rebuilt carrier through the carrier rule (a failing card is left off, named). -> each set's songs/<tag>/, cardsets.json.
- **screen** (renders; the only step that reads truth/): both entries' sealed presets through each known-truth song's
  carriers as the card plays them (`render_card`), J0 of each card against the Song per half (the card's own order),
  and beside it the guitar alone against the stem and against the true guitar; the prediction (A6 a) on the page's songs
  and on every eligible song; the other fold's row with its leaks left out (A6 b); the carrier pick, own (A9).
  -> screen.json (its sha256 into phase_board_cardcheck_screen before the pages).
- **render** (renders): brd-model's sealed preset on every real card that passed (`render_card`); part 2's clips
  checked against the screen's records (a difference stops). -> render.json.

`render_card` is `board.render_real_song`'s card with the card set's place.json (tests hold the two equal on a stub
renderer). Nothing but the screen reads truth/, a board score or a sealed clip (tests patch those readers to raise).
No numpy or torch at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_cardcheck as K  # noqa: E402
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402

save_once, read_json = R.save_once, R.read_json
LEAD = RB.LEAD


# --- paths -----------------------------------------------------------------------------------------------------------------

def data_root(data=None):
    return R.data_root(data)


def songs_path(data=None):
    return K.work_root(data) / "songs.json"


def rebuild_real_dir(data=None):
    return K.work_root(data) / "rebuild-real"


def rebuild_real_json(data=None):
    return K.work_root(data) / "rebuild-real.json"


def rebuild_real_path(card_id, data=None):
    t, which = card_id.split("/")
    return rebuild_real_dir(data) / which / f"{t}.npy"


def cardsets_json(data=None):
    return K.work_root(data) / "cardsets.json"


def screen_json(data=None):
    return K.work_root(data) / "screen.json"


def screen_song_path(t, data=None):
    """One song's screen record, written when both its card sets are done (the resume marker)."""
    return K.work_root(data) / "screen" / f"{t}.json"


def render_json(data=None):
    return K.work_root(data) / "render.json"


def root_dir(label, data=None):
    if label not in K.ROOTS:
        raise SystemExit(f"{label!r} is not a song root ({sorted(K.ROOTS)})")
    return data_root(data) / K.ROOTS[label]


def rebuild_dir(label, data=None):
    return root_dir(label, data) / RB.REBUILD_DIR


def window_path(label, t, data=None):
    """brd-model's sealed run window (key 'stem': the X-LANCE stem) of a built song in its root."""
    if label == "board":
        return root_dir(label, data) / "model" / t / "work" / "window.npz"
    return root_dir(label, data) / "screen" / t / "model" / "window.npz"


def card_id(t, which):
    return f"{t}/{which}"


def stored_answers(text):
    """`ear_eat.stored_answers`, unchanged (that module imports numpy): the page's Export text or a stored answers
    document. -> {build, answers}."""
    try:
        got = json.loads(text)
    except ValueError:
        got = json.loads([ln for ln in text.splitlines() if ln.startswith("{")][-1])
    return got.get("data", got)


class Ctx(R.Ctx):
    """brd-rebuild's run context (the ledger, the renderer, the recipe, the carrier rule, the code and machine checks)
    with this run's injectables: `render` (default `board.render_preset`) and `judge` (default `board.judge_truth`: J0
    on both halves at lag 0)."""

    def __init__(self, *a, render=None, judge=None, **k):
        super().__init__(*a, **k)
        self._render = render
        self._judge = judge

    def render(self, carrier, doc):
        return (self._render or B.render_preset)(carrier, doc)

    def judge(self, ref, y, carrier):
        return (self._judge or B.judge_truth)(ref, y, carrier)


# --- select (zero renders) --------------------------------------------------------------------------------------------------

def source_docs(ctx):
    """Each source read's key, answers, read.json and hold, every file checked against its seal on origin/board:
    key.json (phase_board_read_<id>), read.json (its _outcome's read_sha256), answers.json (read.json's), hold.json
    (the key's). -> {rid: {"key", "answers", "hold", "sha256": {...}}}."""
    led = ctx.ledger()
    out = {}
    for rid in K.SOURCE_READS:
        kp, rp, ap = B.key_path(rid, ctx.root), B.read_json(rid, ctx.root), B.answers_path(rid, ctx.root)
        hp = B.read_dir(rid, ctx.root) / "hold.json"
        for p in (kp, rp, ap, hp):
            if not p.exists():
                raise SystemExit(f"{rid}: {p.name} is missing")
        why = (B.seal_refusal(led, B.READ_KEY_PREFIX + rid, B.file_sha(kp))
               or B.seal_refusal(led, B.READ_KEY_PREFIX + rid + "_outcome", B.file_sha(rp), "read_sha256"))
        if why:
            raise SystemExit(f"{rid}: {why}")
        key, rd = json.loads(kp.read_text()), json.loads(rp.read_text())
        if rd.get("answers_sha256") != B.file_sha(ap) or rd.get("key_sha256") != B.file_sha(kp):
            raise SystemExit(f"{rid}: answers.json or key.json is not the one read.json read")
        if key.get("hold_sha256") != B.file_sha(hp):
            raise SystemExit(f"{rid}: hold.json is not the one the page was built on")
        out[rid] = {"key": key, "answers": stored_answers(ap.read_text())["answers"],
                    "hold": json.loads(hp.read_text()),
                    "sha256": {"key": B.file_sha(kp), "read": B.file_sha(rp), "answers": B.file_sha(ap),
                               "hold": B.file_sha(hp)}}
    return out


def heard_songs(docs):
    """(Pure apart from the unblinding.) Every song heard: {tag: {"cls", "root", "prefs", "hearings", "ln_b"}}, and
    each page's skipped cards. ln_b from the holds (brdr-1, brdr-2, brdr-3: the same value wherever a song is held
    twice, else a fault)."""
    songs, skipped = {}, {}
    for rid in K.SOURCE_READS:
        d = docs[rid]
        hs, sk = K.hearing_prefs(d["key"], d["answers"])
        skipped[rid] = sk
        items = {it["tag"]: it for it in d["key"]["items"]}
        for t, iid, p in hs:
            s = songs.setdefault(t, {"cls": items[t]["cls"], "root": K.root_label(rid, d["key"], t), "prefs": [],
                                     "hearings": [], "ln_b": None})
            if s["cls"] != items[t]["cls"] or s["root"] != K.root_label(rid, d["key"], t):
                raise SystemExit(f"{t}: its class or root differs between the sealed pages: stop and audit")
            s["prefs"].append(p)
            s["hearings"].append([rid, iid, p])
    for rid in K.HOLD_READS:
        for t, r in ((docs[rid]["hold"].get("beside") or {}).get("per_song") or {}).items():
            if t not in songs or r.get("ln_B") is None:
                continue
            if songs[t]["ln_b"] is not None and abs(songs[t]["ln_b"] - r["ln_B"]) > 1e-12:
                raise SystemExit(f"{t}: two holds give two half-B scores: stop and audit")
            songs[t]["ln_b"] = r["ln_B"]
    return songs, skipped


def flagged_of(docs):
    return sorted({t for rid in K.SOURCE_READS for t in docs[rid]["key"].get("flagged") or ()})


def carriers_doc(label, data=None):
    p = rebuild_dir(label, data) / "carriers.json"
    if not p.exists():
        raise SystemExit(f"{label}: no rebuild/carriers.json")
    return json.loads(p.read_text())


def leak_rows(data=None):
    """{(root label, tag): the folds that saw neither the song's DI nor its backing session}: D0's leak table (board and
    screen songs, sha256 pinned) and page 3's preview (its leak rows)."""
    out = {}
    p = R.d0_dir(data) / "leak.json"
    if not p.exists() or B.file_sha(p) != RB.D0_HASHES["leak.json"]:
        raise SystemExit(f"D0's leak.json is missing or not the pinned one ({RB.D0_HASHES['leak.json'][:12]})")
    for r in json.loads(p.read_text()):
        out[(r["which"], r["tag"])] = list(r["folds_clean_di_and_session"])
    pv = rebuild_dir("clean3", data) / "preview.json"
    if pv.exists():
        for t, r in (json.loads(pv.read_text()).get("leak") or {}).items():
            out[("clean3", t)] = list(r["folds_clean_di_and_session"])
    return out


def other_fold(fold):
    return {0: 2, 2: 0}[fold]


def estimate(eligible, folds, roots, leaks, real_cards=7):
    """(Pure.) The renders: the screen 4 a song through its own carrier (2 entries, 2 renders each) and 4 through the
    other fold where that fold is clean; render 2 a real card."""
    clean_other = [t for t in eligible if other_fold(folds[t]) in leaks.get((roots[t], t), ())]
    screen = 4 * len(eligible) + 4 * len(clean_other)
    return {"screen": screen, "screen_own": 4 * len(eligible), "screen_other": 4 * len(clean_other),
            "other_fold_clean": len(clean_other), "other_fold_left_out": len(eligible) - len(clean_other),
            "render_real": 2 * real_cards, "total": screen + 2 * real_cards}


def do_select(ctx, dry=False):
    """songs.json (zero renders), written once (unless `dry`). -> the doc."""
    out = songs_path(ctx.data)
    if out.exists() and not dry:
        raise SystemExit(f"{out} exists: the selection is written once")
    docs = source_docs(ctx)
    songs, skipped = heard_songs(docs)
    sel = K.select_known_truth({t: {k: s[k] for k in ("cls", "prefs", "ln_b")} for t, s in songs.items()})
    roots = {t: songs[t]["root"] for t in sel["eligible"]}
    folds = {}
    for t in sel["eligible"]:
        c = carriers_doc(roots[t], ctx.data)["songs"].get(t) or {}
        if c.get("carrier_sha256") is None:
            raise SystemExit(f"{t}: known truth, yet brd-rebuild has no carrier for it: stop and audit")
        folds[t] = c["fold"]
    flagged = flagged_of(docs)
    leaks = leak_rows(ctx.data)
    doc = {"schema": K.SCHEMAS["songs"], "read": K.READ, "rule": K.SELECTION_RULE,
           "sources": {rid: d["sha256"] for rid, d in docs.items()}, "skipped": skipped,
           "songs": {t: {"side": sel["eligible"][t], "cls": songs[t]["cls"], "root": roots[t], "fold": folds[t],
                         "ln_b": songs[t]["ln_b"], "hearings": songs[t]["hearings"], "page": t in sel["page"],
                         "flagged": t in flagged} for t in sorted(sel["eligible"])},
           "excluded": sel["excluded"], "pairing": sel["pairing"], "page": sel["page"], "counts": sel["counts"],
           "limits": K.limits(sel, flagged),
           "estimate": estimate(sorted(sel["eligible"]), folds, roots, leaks),
           "commit": ctx.commit(), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not dry:
        ctx.code_check()
        save_once(out, doc)
    return doc


def songs_doc(ctx):
    """songs.json, refused unless its sha256 is phase_board_cardcheck_songs' on origin/board."""
    p = songs_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: run `select` first")
    why = B.seal_refusal(ctx.ledger(), K.KEY_SONGS, B.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


# --- the real cards' inputs (part 1) -------------------------------------------------------------------------------------------

def real_inputs(ctx):
    """Part 1's cards (zero renders): [{id, tag, title, cardset, recipe, candidate, files: {name: (path, sha256)},
    d0}], each file the sealed one: board version 2's real songs (songs/<tag>/, place.json's sha256) and the not-yet-scoped
    songs' staged candidate (real-v2/<tag>/<cand>/, each recipe's source.json)."""
    from learn import board_real as BR

    board = ctx.load_board()
    cards = []
    for s in sorted((x for x in board["songs"] if x["kind"] == "real" and x["status"] == "open"), key=lambda x: x["tag"]):
        t = s["tag"]
        d = B.song_dir(t, ctx.root)
        place = json.loads((d / B.SONG_FILES["place"]).read_text())
        files = {n: (d / B.SONG_FILES[n], place["files"][n]) for n in ("ref", "stem", "backing")}
        cards.append({"id": card_id(t, K.OWN), "tag": t, "title": s["title"], "cardset": K.OWN,
                      "recipe": K.RECIPE_XLANCE, "candidate": place.get("candidate"), "files": files, "d0": True,
                      "scoped": True})
    real = {s["tag"]: s for s in BR.real_records(ctx.root)["songs"]}
    for t, v in sorted(K.NOT_YET_SCOPED.items()):
        if t not in real or real[t]["title"] != v["title"]:
            raise SystemExit(f"{t}: real.json does not hold {v['title']}")
        cd = BR.cand_dir(t, v["candidate"], ctx.root)
        for which, recipe in ((K.OWN, B.CARRIER_XLANCE), (K.MOISES, B.CARRIER_MOISES)):
            src = json.loads((cd / recipe / "source.json").read_text())
            files = {"ref": (cd / B.SONG_FILES["ref"], src["files"]["ref"]),
                     **{n: (cd / recipe / f"{n}.npy", src["files"][n]) for n in ("stem", "backing")}}
            cards.append({"id": card_id(t, which), "tag": t, "title": v["title"], "cardset": which,
                          "recipe": K.CARDSETS[which] if which == K.MOISES else K.RECIPE_XLANCE,
                          "candidate": v["candidate"], "files": files, "d0": False, "scoped": False})
    for c in cards:
        for n, (p, sha) in c["files"].items():
            if not p.exists() or B.file_sha(p) != sha:
                raise SystemExit(f"{c['id']}: {n} is not the sealed file")
    return cards


def d0_real_file(ctx, t):
    """D0's saved fold-2 rebuild of a real song (numpy), checked against D0's record-real.json (sha256 pinned)."""
    import numpy as np

    rec = R.d0_checked(ctx, "record-real.json")
    row = next((s for s in rec["songs"] if s["tag"] == t), None)
    p = R.d0_dir(ctx.data) / "real" / t / RB.D0_FILES[K.REAL_FOLD]
    want = (((row or {}).get("folds") or {}).get(str(K.REAL_FOLD)) or {}).get("sha256")
    if not p.exists() or B.file_sha(p) != want:
        raise SystemExit(f"{t}: D0's fold-{K.REAL_FOLD} real rebuild is missing or not the one D0's record names")
    return np.load(p), B.file_sha(p)


# --- rebuild-real (the demucs venv) -----------------------------------------------------------------------------------------

def do_rebuild_real(ctx):
    """C′ fold 2 on every real card's stem (CPU forward passes, zero renders), each written once, then
    rebuild-real.json. -> (record, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    songs_doc(ctx)
    ctx.code_check()
    out = rebuild_real_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the real rebuilds are written once")
    cards = real_inputs(ctx)
    R.net_checked(K.REAL_FOLD, ctx.data)
    R.average_checked(ctx.data)
    rows = {}
    for c in cards:
        ctx.disk_guard()
        stem = np.load(c["files"]["stem"][0]).astype(np.float64)
        t0 = time.time()
        x = np.asarray(ctx.recipe(K.REAL_FOLD, stem), np.float64)
        secs = time.time() - t0
        if len(x) != len(stem) or not np.isfinite(x).all():
            raise SystemExit(f"{c['id']}: the rebuild is not finite or not the stem's length")
        p = rebuild_real_path(c["id"], ctx.data)
        if p.exists():
            raise SystemExit(f"{p} exists: never overwritten")
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, x)
        row = {"tag": c["tag"], "cardset": c["cardset"], "recipe": c["recipe"], "fold": K.REAL_FOLD,
               "net_sha256": RB.NETS[K.REAL_FOLD], "stem_file_sha256": c["files"]["stem"][1],
               "stem_sha256": SS.npy_sha(stem), "rebuild_sha256": B.file_sha(p), "samples": int(len(x)),
               "seconds": round(secs, 3), "d0_file_sha256": None, "max_abs_diff_d0": None}
        if c["d0"]:
            d0, dsha = d0_real_file(ctx, c["tag"])
            row.update({"d0_file_sha256": dsha, "max_abs_diff_d0": float(np.max(np.abs(x - np.asarray(d0, np.float64))))})
        rows[c["id"]] = row
        ctx.log(f"{c['id']}: {secs:.3f} s; largest difference from D0's file {row['max_abs_diff_d0']}")
    doc = {"schema": K.SCHEMAS["rebuild"], "commit": ctx.commit(), "songs_sha256": B.file_sha(songs_path(ctx.data)),
           "recipe": RB.RECIPE_RULE, "fold": K.REAL_FOLD, "net_sha256": RB.NETS[K.REAL_FOLD],
           "average_sha256": RB.AVERAGE_SHA, "versions": getattr(ctx._recipe, "versions", None), "cards": rows,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- the card sets (zero renders) --------------------------------------------------------------------------------------------

def stage_card(croot, t, place, arrays):
    """One card in a card set's root (the board's layout): songs/<tag>/ref, stem, backing and carrier (float32, written
    once by `board_real`'s saver), then place.json (last) with every file's sha256. The Song must equal backing plus stem
    within 1e-6 (`board_real.song_of_parts`). -> place.json's body."""
    import numpy as np

    from learn import board_real as BR

    d = B.song_dir(t, croot)
    if d.exists() and any(d.iterdir()):
        raise SystemExit(f"{d} holds files already: never overwritten (move it aside)")
    dmax, ok = BR.song_of_parts(arrays["ref"], arrays["backing"], arrays["stem"])
    if not ok:
        raise SystemExit(f"{t}: backing plus stem is {dmax:.2e} off the Song: stop")
    files = {n: BR._save_npy(d / B.SONG_FILES[n], np.asarray(arrays[n], np.float32))
             for n in ("ref", "stem", "backing", "carrier")}
    body = {"schema": K.SCHEMAS["place"], "tag": t, **place, "files": files,
            "song_equals_backing_plus_stem_max_abs": dmax, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / B.SONG_FILES["place"]).write_text(json.dumps(body, indent=1, default=float) + "\n")
    return body


def built_parts(ctx, t, label):
    """A known-truth song's own card parts (zero renders; never truth/): the Song (by sha256: place.json's
    songs/ref and, off the board root, plan.json's), brd-model's window's stem (the plan's window and stem_sha256),
    the backing (Song less stem, float32), brd-rebuild's carrier (A9: its sha256 carriers.json's and plan.json's).
    -> (arrays, place fields, the plan's row)."""
    import numpy as np

    from learn import scratch_search as SS

    rd = rebuild_dir(label, ctx.data)
    plan = json.loads((rd / "plan.json").read_text())["songs"][t]
    car = carriers_doc(label, ctx.data)["songs"][t]
    root = root_dir(label, ctx.data)
    sd = B.song_dir(t, root)
    ref_p = sd / B.SONG_FILES["ref"]
    wants = {json.loads((sd / B.SONG_FILES["place"]).read_text()).get("files", {}).get("songs/ref"),
             (plan.get("files") or {}).get("ref.npy")} - {None}
    if not ref_p.exists() or not wants or wants != {B.file_sha(ref_p)}:
        raise SystemExit(f"{t}: the Song is not the sealed one")
    wp = window_path(label, t, ctx.data)
    if B.file_sha(wp) != plan["files"]["window.npz"]:
        raise SystemExit(f"{t}: brd-model's window is not the plan's")
    stem = np.asarray(np.load(wp)["stem"], np.float64)
    if SS.npy_sha(stem) != plan["stem_sha256"]:
        raise SystemExit(f"{t}: the stem is not the one the search used (A9)")
    cp = rd / "carriers" / f"{t}.npy"
    carrier = np.load(cp)
    csha = SS.npy_sha(carrier)
    if not (csha == car["carrier_sha256"] == (plan.get("carrier") or {}).get("sha256")):
        raise SystemExit(f"{t}: the carrier is not the one the search used (A9)")
    ref = np.load(ref_p).astype(np.float32)
    stem32 = stem.astype(np.float32)
    arrays = {"ref": ref, "stem": stem32, "backing": (ref - stem32).astype(np.float32), "carrier": carrier}
    return arrays, {"fold": car["fold"], "check": car["check"], "a9": {"carrier_sha256": csha,
                                                                         "stem_sha256": plan["stem_sha256"]}}


def other_rebuild(ctx, t, label, fold, window_sha):
    """The other fold's saved rebuild of a built song (numpy; zero renders): D0's (board and screen roots, D0's
    record.json pinned) or page 3's preview (its record), made from the same window. -> (rebuild, its file sha256)."""
    import numpy as np

    if label in ("board", "screen"):
        rec = {s["tag"]: s for s in R.d0_checked(ctx, "record.json")["songs"] if s.get("which") == label}
        row = rec.get(t) or {}
        p = R.d0_dir(ctx.data) / label / t / RB.D0_FILES[fold]
        want = ((row.get("folds") or {}).get(str(fold)) or {}).get("sha256")
        made_from = row.get("stem_npz_sha256")
    else:
        pr = json.loads((rebuild_dir(label, ctx.data) / "preview-record.json").read_text())
        row = (pr.get("songs") or {}).get(t) or {}
        p = rebuild_dir(label, ctx.data) / "preview" / t / f"rebuilt-f{fold}.npy"
        want = ((row.get("folds") or {}).get(str(fold)) or {}).get("sha256")
        made_from = row.get("stem_npz_sha256")
    if not p.exists() or B.file_sha(p) != want:
        raise SystemExit(f"{t}: the fold-{fold} saved rebuild is missing or not the one its record names")
    if made_from != window_sha:
        raise SystemExit(f"{t}: the fold-{fold} saved rebuild was made from another window")
    return np.load(p), B.file_sha(p)


def presets_of(ctx, label):
    """{name: (entry.json's sha256, {tag: preset sha256})} for both entries under a root (zero renders; the preset files
    checked by `board.load_entry`)."""
    out = {}
    for n in K.PAIR:
        e, sha, _ = B.load_entry(n, root_dir(label, ctx.data))
        out[n] = (sha, dict(e["presets"]))
    return out


def do_cardsets(ctx):
    """Every card set's cards (zero renders), once. -> (record, sha256)."""
    import numpy as np

    from learn import scratch_search as SS
    from learn import song_aug as SA

    sd = songs_doc(ctx)
    ctx.code_check()
    out = cardsets_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the card sets are written once")
    rr = read_json(rebuild_real_json(ctx.data))
    if rr is None or rr.get("songs_sha256") != B.file_sha(songs_path(ctx.data)):
        raise SystemExit("rebuild-real.json is missing or not made for this selection (`rebuild-real` first)")
    leaks = leak_rows(ctx.data)
    rows, left_out = {}, {}
    pres = {lab: presets_of(ctx, lab) for lab in sorted({s["root"] for s in sd["songs"].values()} | {"board"})}
    for t, s in sorted(sd["songs"].items()):
        ctx.disk_guard()
        lab, fold = s["root"], s["fold"]
        arrays, f = built_parts(ctx, t, lab)
        if f["fold"] != fold:
            raise SystemExit(f"{t}: the carrier's fold is not songs.json's")
        presets = {n: pres[lab][n][1][t] for n in K.PAIR}
        base = {"kind": "built", "root": lab, "side": s["side"], "cls": s["cls"], "page": s["page"],
                "guitar_lufs": float(SA.lufs(arrays["stem"].astype(np.float64))), "presets": presets,
                "entries_sha256": {n: pres[lab][n][0] for n in K.PAIR}}
        stage_card(K.cardset_root(K.OWN, ctx.data), t, {**base, "cardset": K.OWN, "recipe": K.RECIPE_XLANCE,
                                                         "fold": fold, "carrier": f["check"], "a9": f["a9"]}, arrays)
        rows[card_id(t, K.OWN)] = {"tag": t, "kind": "built", "cardset": K.OWN, "fold": fold, "page": s["page"],
                                    "passes": True}
        fo = other_fold(fold)
        if fo not in leaks.get((lab, t), ()):
            left_out[card_id(t, K.OTHER)] = f"fold {fo} saw the song's DI or its backing session (A6 b)"
            continue
        wsha = B.file_sha(window_path(lab, t, ctx.data))
        x, xsha = other_rebuild(ctx, t, lab, fo, wsha)
        car, chk = ctx.carrier_checks(R.silence_plus(x), R.silence_plus(arrays["stem"].astype(np.float64)))
        if car is None:
            left_out[card_id(t, K.OTHER)] = f"fold {fo}'s carrier fails the carrier rule ({chk.get('why')})"
            continue
        stage_card(K.cardset_root(K.OTHER, ctx.data), t,
                   {**base, "cardset": K.OTHER, "recipe": K.RECIPE_XLANCE, "fold": fo,
                    "carrier": {k: chk.get(k) for k in ("why", "finite", "samples", "activity", "placement_ms")},
                    "rebuild_file_sha256": xsha}, {**arrays, "carrier": car})
        rows[card_id(t, K.OTHER)] = {"tag": t, "kind": "built", "cardset": K.OTHER, "fold": fo, "page": False,
                                      "passes": True}
    for c in real_inputs(ctx):
        ctx.disk_guard()
        r = rr["cards"].get(c["id"])
        p = rebuild_real_path(c["id"], ctx.data)
        if r is None or not p.exists() or B.file_sha(p) != r["rebuild_sha256"]:
            raise SystemExit(f"{c['id']}: no rebuild, or not the one rebuild-real.json names")
        a = {n: np.load(c["files"][n][0]) for n in ("ref", "stem", "backing")}
        if SS.npy_sha(a["stem"]) != r["stem_sha256"]:
            raise SystemExit(f"{c['id']}: the stem is not the one rebuilt")
        car, chk = ctx.carrier_checks(R.silence_plus(np.load(p)), R.silence_plus(a["stem"].astype(np.float64)))
        check = {k: chk.get(k) for k in ("why", "finite", "samples", "activity", "placement_ms")}
        if car is None:
            left_out[c["id"]] = f"the carrier fails the carrier rule ({chk.get('why')})"
            rows[c["id"]] = {"tag": c["tag"], "kind": "real", "cardset": c["cardset"], "passes": False, "check": check}
            continue
        stage_card(K.cardset_root(c["cardset"], ctx.data), c["tag"],
                   {"kind": "real", "cardset": c["cardset"], "recipe": c["recipe"], "fold": K.REAL_FOLD,
                    "title": c["title"], "candidate": c["candidate"], "scoped": c["scoped"],
                    "guitar_lufs": float(SA.lufs(a["stem"].astype(np.float64))), "carrier": check,
                    "presets": {K.MODEL: pres["board"][K.MODEL][1][c["tag"]]},
                    "entries_sha256": {K.MODEL: pres["board"][K.MODEL][0]},
                    "sealed": {n: c["files"][n][1] for n in ("ref", "stem", "backing")},
                    "rebuild_sha256": r["rebuild_sha256"]}, {**a, "carrier": car})
        rows[c["id"]] = {"tag": c["tag"], "kind": "real", "cardset": c["cardset"], "passes": True, "check": check,
                         "title": c["title"], "scoped": c["scoped"]}
    doc = {"schema": K.SCHEMAS["cardsets"], "commit": ctx.commit(), "songs_sha256": B.file_sha(songs_path(ctx.data)),
           "rebuild_real_sha256": B.file_sha(rebuild_real_json(ctx.data)), "rule": K.CARD_RULE, "cards": rows,
           "left_out": left_out,
           "places": {cid: B.file_sha(B.song_dir(r["tag"], K.cardset_root(r["cardset"], ctx.data)) / "place.json")
                      for cid, r in rows.items() if r["passes"]},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def cardsets_doc(ctx):
    p = cardsets_json(ctx.data)
    doc = read_json(p)
    if doc is None or doc.get("songs_sha256") != B.file_sha(songs_path(ctx.data)):
        raise SystemExit("cardsets.json is missing or not made for this selection (`cardsets` first)")
    return doc


# --- the card (render_real_song's, with the card set's place.json) ------------------------------------------------------------

def card_parts(t, croot, place_sha=None):
    """A card set's stored card (zero renders): songs/<tag>/place.json (its sha256 `place_sha`, cardsets.json's
    `places`, where given), ref, stem, backing, carrier, each file the sha256 place.json names, the carrier passing
    its checks."""
    import numpy as np

    d = B.song_dir(t, croot)
    pp = d / B.SONG_FILES["place"]
    if not pp.exists():
        raise SystemExit(f"{t}: no card in {croot.name}")
    if place_sha is not None and B.file_sha(pp) != place_sha:
        raise SystemExit(f"{t}: place.json is not the one cardsets.json pinned")
    place = json.loads(pp.read_text())
    if place.get("schema") != K.SCHEMAS["place"] or place.get("recipe") not in K.RECIPES:
        raise SystemExit(f"{t}: place.json is not a card set's card")
    why = B.carrier_refusal(place.get("carrier"))
    if why:
        raise SystemExit(f"{t}: the stored carrier fails its checks ({why})")
    out = {"place": place}
    for name in ("ref", "stem", "backing", "carrier"):
        f = d / B.SONG_FILES[name]
        if not f.exists() or B.file_sha(f) != (place.get("files") or {}).get(name):
            raise SystemExit(f"{t}: {f.name} is not the file place.json names")
        out[name] = np.load(f)
    return out


def render_card(name, t, doc, croot, render=None, parts=None):
    """One card of an entry (2 renders): `board.render_real_song`'s steps on a card set's card: the preset through the
    card's carrier (`board.render_preset`: fresh, primed, R1's tail rule), brought to the stem's loudness
    (`pipeline_fix.dfix_level`), added to the backing; both clips level-checked. -> (the clip record, the raw render)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import pipeline_fix as P
    from learn import song_aug as SA

    parts = parts or card_parts(t, croot)
    place = parts["place"]
    y, pre = (render or B.render_preset)(parts["carrier"], doc)
    ref = np.asarray(parts["ref"], np.float64)
    n = len(ref)
    if len(y) != n or not np.isfinite(y).all():
        raise SystemExit(f"{name} {t}: the render has {len(y)} samples for the Song's {n}, or a non-finite one: stop")
    gtr, gain = P.dfix_level(np.asarray(y, np.float64), place["guitar_lufs"], SA.lufs)
    mix = np.asarray(parts["backing"], np.float64)[:n] + gtr
    lufs, bad = B.level_check(ref, mix)
    if bad:
        raise SystemExit(f"{name} {t}: after levelling {bad} sit more than 0.5 LU off the Song ({lufs}): stop")
    alone_lufs, bad = B.level_check(np.asarray(parts["stem"], np.float64), gtr)
    if bad:
        raise SystemExit(f"{name} {t}: the guitar alone sits more than 0.5 LU off the separated guitar after levelling "
                         f"({alone_lufs}): stop")
    cp, ap, rp = B.clip_paths(name, t, croot)
    if cp.exists() or rp.exists():
        raise SystemExit(f"{cp} exists: a card's clip is written once")
    cp.parent.mkdir(parents=True, exist_ok=True)
    np.save(cp, np.asarray(mix, np.float32))
    np.save(ap, np.asarray(gtr, np.float32))
    rec = {"entry": name, "tag": t, "kind": place["kind"], "cardset": place["cardset"], "recipe": place["recipe"],
           "fold": place.get("fold"), "preset_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(),
           "render_sha256": AM.audio_sha(y), "preroll_s": pre, "time_effects": B.time_effects_on(doc["settings"]),
           "guitar_lufs": place["guitar_lufs"], "gain_db": gain, "levels_lufs": lufs, "alone_levels_lufs": alone_lufs,
           "carrier_sha256": place["files"]["carrier"], "latency": B.REAL_RENDER_NOTE, "renders": 2,
           "clip_sha256": B.file_sha(cp), "alone_sha256": B.file_sha(ap), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rp.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec, np.asarray(y, np.float64), gtr, mix


def preset_doc(ctx, name, t, label, want):
    """An entry's sealed preset for a song (its file's sha256 entry.json's, and the card's `want`)."""
    p = B.preset_path(name, t, root_dir(label, ctx.data))
    if B.file_sha(p) != want:
        raise SystemExit(f"{name} {t}: the preset is not the card's")
    return B.load_preset(p)


# --- the screen (renders; the only reader of truth/) ---------------------------------------------------------------------------

def truth_guitar(ctx, t, label):
    """The true guitar of a built song (truth/<tag>/guitar.npy), by its build's sha256: the screen alone reads it."""
    import numpy as np

    root = root_dir(label, ctx.data)
    place = json.loads((B.song_dir(t, root) / B.SONG_FILES["place"]).read_text())
    p = B.truth_dir(t, root) / B.TRUTH_FILES["guitar"]
    want = (place.get("files") or {}).get("truth/guitar")
    if not p.exists() or (want and B.file_sha(p) != want):
        raise SystemExit(f"{t}: the true guitar is not its build's")
    return np.load(p)


def _ln(a, b):
    import math

    return math.log(a / b) if (a and b and math.isfinite(a) and math.isfinite(b) and a > 0 and b > 0) else None


def screen_song(ctx, t, which, truth_gtr, place_sha=None):
    """One song through one card set (4 renders): both entries' cards, and per half ln J0 of brd-rebuild over brd-model
    for the card against the Song, the guitar alone against the stem, and the raw render against the true guitar."""
    import numpy as np

    croot = K.cardset_root(which, ctx.data)
    parts = card_parts(t, croot, place_sha)
    place = parts["place"]
    carrier = parts["carrier"]
    j = {"card": {}, "alone_vs_stem": {}, "vs_truth": {}}
    recs = {}
    for n in K.PAIR:
        doc = preset_doc(ctx, n, t, place["root"], place["presets"][n])
        rec, y, gtr, mix = render_card(n, t, doc, croot, ctx.render, parts)
        recs[n] = rec
        j["card"][n] = ctx.judge(np.asarray(parts["ref"], np.float64), mix, carrier)
        j["alone_vs_stem"][n] = ctx.judge(np.asarray(parts["stem"], np.float64), gtr, carrier)
        j["vs_truth"][n] = ctx.judge(np.asarray(truth_gtr, np.float64), y, carrier)
    ln = {k: {h: _ln(v[K.REBUILD][h], v[K.MODEL][h]) for h in K.HALVES} for k, v in j.items()}
    return {"cardset": which, "fold": place["fold"], "j0": j, "ln": ln,
            "clips": {n: {"clip_sha256": r["clip_sha256"], "preset_sha256": r["preset_sha256"],
                          "render_sha256": r["render_sha256"]} for n, r in recs.items()}}


def screen_rows(per_song, truth, tags, which):
    """(Pure apart from the interval helpers.) The prediction on `tags` through one card set: both halves (deciding
    by the score), each half, and beside the guitar alone against the stem and against the true guitar."""
    def lns(kind):
        return {t: per_song[t][which]["ln"][kind] for t in tags if which in per_song.get(t, {})}
    got = lns("card")
    return {"songs": len(got), "card": K.screen_prediction(got, truth),
            "card_half": {h: K.screen_prediction(got, truth, h) for h in K.HALVES},
            "alone_vs_stem": K.screen_prediction(lns("alone_vs_stem"), truth),
            "vs_truth": K.screen_prediction(lns("vs_truth"), truth)}


def do_screen(ctx):
    """The score screen (renders), once. -> (record, sha256)."""
    sd = songs_doc(ctx)
    cs = cardsets_doc(ctx)
    ctx.code_check()
    out = screen_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the screen is written once")
    truth = {t: s["side"] for t, s in sorted(sd["songs"].items())}
    per_song, renders, resumed = {}, 0, []
    for t, s in sorted(sd["songs"].items()):
        sp = screen_song_path(t, ctx.data)
        done = read_json(sp)
        if done is not None:
            for which, row in done.items():
                for n, c in row["clips"].items():
                    cp = B.clip_paths(n, t, K.cardset_root(which, ctx.data))[0]
                    if not cp.exists() or B.file_sha(cp) != c["clip_sha256"]:
                        raise SystemExit(f"{t}: the screen's stored clip is not its record's: stop and audit")
            per_song[t] = done
            resumed.append(t)
            continue
        ctx.disk_guard()
        ctx.machine_check()
        tg = truth_guitar(ctx, t, s["root"])
        per_song[t] = {}
        for which in (K.OWN, K.OTHER):
            if card_id(t, which) not in cs["cards"]:
                continue
            per_song[t][which] = screen_song(ctx, t, which, tg, cs["places"].get(card_id(t, which)))
            renders += 4
        save_once(sp, per_song[t])
        ctx.log(f"{t} ({s['side']}, {s['cls']}): card ln "
                f"{ {w: per_song[t][w]['ln']['card'] for w in per_song[t]} }")
    page, every = sd["page"], sorted(sd["songs"])
    other = sorted(t for t in every if K.OTHER in per_song[t])
    pred = {"page": screen_rows(per_song, truth, page, K.OWN), "eligible": screen_rows(per_song, truth, every, K.OWN),
            "other_fold": {**screen_rows(per_song, truth, other, K.OTHER),
                           "own_on_the_same_songs": screen_rows(per_song, truth, other, K.OWN),
                           "left_out": len(every) - len(other),
                           "left_out_why": {k: v for k, v in cs["left_out"].items() if k.endswith("/" + K.OTHER)}}}
    doc = {"schema": K.SCHEMAS["screen"], "commit": ctx.commit(), "songs_sha256": B.file_sha(songs_path(ctx.data)),
           "cardsets_sha256": B.file_sha(cardsets_json(ctx.data)), "rule": K.SCREEN_RULE, "per_song": per_song,
           "prediction": pred, "carrier_pick": {"page": K.OWN, "why": K.SCREEN_RULE["carrier_pick"]},
           "renders": renders, "resumed": resumed, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def screen_doc(ctx):
    """screen.json, refused unless its sha256 is phase_board_cardcheck_screen's on origin/board."""
    p = screen_json(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: run `screen` first")
    why = B.seal_refusal(ctx.ledger(), K.KEY_SCREEN, B.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


# --- render (renders: the real cards) ------------------------------------------------------------------------------------------

def do_render(ctx):
    """brd-model on every real card that passed (2 renders a card; a card whose clip and record exist is resumed, its
    clip checked against its record), and part 2's clips checked against the screen's records (a difference stops).
    -> (record, sha256)."""
    sd = songs_doc(ctx)
    cs = cardsets_doc(ctx)
    sc = screen_doc(ctx)
    ctx.code_check()
    out = render_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the render step is written once")
    real, checked, renders = {}, {}, 0
    for cid, r in sorted(cs["cards"].items()):
        if not r["passes"] or r["kind"] != "real":
            continue
        ctx.disk_guard()
        ctx.machine_check()
        croot = K.cardset_root(r["cardset"], ctx.data)
        cp, _, rp = B.clip_paths(K.MODEL, r["tag"], croot)
        if rp.exists():
            rec = json.loads(rp.read_text())
            if not cp.exists() or B.file_sha(cp) != rec.get("clip_sha256"):
                raise SystemExit(f"{cid}: the stored clip is not its record's: stop and audit")
        else:
            parts = card_parts(r["tag"], croot, cs["places"].get(cid))
            doc = preset_doc(ctx, K.MODEL, r["tag"], "board", parts["place"]["presets"][K.MODEL])
            rec = render_card(K.MODEL, r["tag"], doc, croot, ctx.render, parts)[0]
            renders += 2
        real[cid] = {k: rec[k] for k in ("clip_sha256", "preset_sha256", "render_sha256", "carrier_sha256", "gain_db")}
    for t in sd["page"]:
        croot = K.cardset_root(K.OWN, ctx.data)
        for n in K.PAIR:
            cp = B.clip_paths(n, t, croot)[0]
            want = sc["per_song"][t][K.OWN]["clips"][n]["clip_sha256"]
            if not cp.exists() or B.file_sha(cp) != want:
                raise SystemExit(f"{t} {n}: the page's clip is not the screen's: stop and audit")
            checked[f"{t}/{n}"] = want
    doc = {"schema": K.SCHEMAS["render"], "commit": ctx.commit(), "songs_sha256": B.file_sha(songs_path(ctx.data)),
           "cardsets_sha256": B.file_sha(cardsets_json(ctx.data)), "screen_sha256": B.file_sha(screen_json(ctx.data)),
           "real": real, "page_clips_checked": checked, "renders": renders, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- the command line ------------------------------------------------------------------------------------------------------------

def print_selection(doc):
    c = doc["counts"]
    print(f"SELECTION: {c['heard']} songs heard on two letters; {c['eligible']} known truth "
          f"(truth-model {c['truth_model']}, truth-rebuild {c['truth_rebuild']}); {c['excluded']} excluded")
    why = {}
    for v in doc["excluded"].values():
        why[v] = why.get(v, 0) + 1
    print(f"  excluded by reason: {why}")
    print(f"  page: {c['page']} songs (truth-model {c['page_truth_model']}, truth-rebuild {c['page_truth_rebuild']}); "
          f"{c['cross_class_pairs']} cross-class pairs; residual imbalance {doc['pairing']['imbalance']['residual']}")
    for p in doc["pairing"]["pairs"]:
        print(f"  pair {p['model']} ({p['cls_model']}, |ln| {p['gap_model']:.3f}) ~ {p['rebuild']} ({p['cls_rebuild']}, "
              f"|ln| {p['gap_rebuild']:.3f}){'' if p['same_class'] else '  CROSS-CLASS'}")
    lim = doc["limits"]
    print(f"  limits: {lim['clean_truth_model']['says']}; heard before {lim['familiarity']['heard_before']}")
    print(f"  estimate (renders): {doc['estimate']}")
    print(f"  against the declaration's counts: {count_differences(doc) or 'the same'} (reported, never a stop)")


def count_differences(doc):
    """(Pure.) How the selection's counts differ from the declaration's (`board_cardcheck.COUNTS`), or []."""
    want, c = K.COUNTS["selection"], doc["counts"]
    got = {"heard": c["heard"], "eligible": c["eligible"], "truth_model": c["truth_model"],
           "truth_rebuild": c["truth_rebuild"], "page": c["page"], "page_truth_rebuild": c["page_truth_rebuild"],
           "cross_class_pairs": c["cross_class_pairs"], "residual_imbalance": doc["pairing"]["imbalance"]["residual"]}
    return [f"{k}: {v}, declared {want[k]}" for k, v in got.items() if want.get(k) != v]


def _span(r):
    lo, hi = r.get("lo90"), r.get("hi90")
    return f"[{lo:.3f}, {hi:.3f}]" if lo is not None and hi is not None else "[no interval]"


def prediction_lines(pred):
    """(Pure.) The screen's aggregate prediction by the score (never per song: the listener sees this): per set, a_m,
    a_r, agreement, the raw lean with its centring label, and the side-balanced lean (the code review's fix 1)."""
    out = []
    for name in ("page", "eligible", "other_fold"):
        s = pred.get(name) or {}
        rows = s.get("card") or {}
        left = f", {s.get('left_out')} left out" if name == "other_fold" else ""
        out.append(f"{name} ({s.get('songs')} songs{left}), by the score:")
        for k in ("a_m", "a_r", "agreement", "lean"):
            r = rows.get(k)
            if r:
                note = f" [{r['note']}]" if k == "lean" and r.get("note") else ""
                out.append(f"  {k}: {r['share']:.3f} {_span(r)} ({r['above']}/{r['ties']}/{r['below']}): "
                           f"{r['reading']}{note}")
        b = rows.get("lean_balanced")
        if b:
            out.append(f"  lean, side-balanced (sides {b['sides'][0]}/{b['sides'][1]}): {b['share']:.3f} {_span(b)}: "
                       f"{b['reading']}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_cardcheck_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("select", "rebuild-real", "cardsets", "screen", "render"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "select":
            p.add_argument("--dry-run", action="store_true", help="print the selection; write nothing")
    a = ap.parse_args(argv)
    ctx = Ctx(a.data_dir)
    if a.cmd == "select":
        doc = do_select(ctx, dry=a.dry_run)
        print_selection(doc)
        if not a.dry_run:
            print(f"for the ledger's {K.KEY_SONGS}: songs.json sha256 {B.file_sha(songs_path(ctx.data))}")
    elif a.cmd == "rebuild-real":
        if os.environ.get("OMP_NUM_THREADS") != str(RB.TORCH["threads"]):
            raise SystemExit(f"rebuild-real runs with OMP_NUM_THREADS={RB.TORCH['threads']}")
        _, sha = do_rebuild_real(ctx)
        print(f"REBUILD-REAL DONE: rebuild-real.json sha256 {sha}")
    elif a.cmd == "cardsets":
        doc, sha = do_cardsets(ctx)
        print(f"CARDSETS DONE: {sum(r['passes'] for r in doc['cards'].values())} cards; left out {doc['left_out']}; "
              f"cardsets.json sha256 {sha}")
    elif a.cmd == "screen":
        doc, sha = do_screen(ctx)
        print(f"SCREEN DONE: {doc['renders']} renders; for the ledger's {K.KEY_SCREEN}: screen.json sha256 {sha}")
        for line in prediction_lines(doc["prediction"]):
            print(line)
    elif a.cmd == "render":
        doc, sha = do_render(ctx)
        print(f"RENDER DONE: {doc['renders']} renders; {len(doc['page_clips_checked'])} page clips checked; "
              f"render.json sha256 {sha}")


if __name__ == "__main__":
    main()
