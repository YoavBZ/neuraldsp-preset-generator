"""brd-tame's released presets for the read brdu-1 (Phase 2's last steps; ledger `board` `phase_board_tame`): who is on
each song's card, the blind letters, the Morgan X files, the level match, the cards for the page, the install.

    $MAIN -m learn.board_tame_page letters --data-dir ~/ndsp-presets      # zero renders: key.json, once
    $MAIN -m learn.board_tame_page stage --data-dir ~/ndsp-presets        # zero renders: the letters' X files
    $MAIN -u -m learn.board_tame_page match --data-dir ~/ndsp-presets     # 4 a letter: the level match on the rebuilt DI
    $MAIN -m learn.board_tame_page cards --data-dir ~/ndsp-presets        # zero renders: cards.json for the page
    $MAIN -m learn.board_tame_page seal --data-dir ~/ndsp-presets         # zero renders: `phase_board_tame_released`'s
                                                                          # body (key, match, the page's changes)
    $MAIN -m learn.board_tame_page install --data-dir ~/ndsp-presets      # after `phase_board_tame_released` holds
                                                                          # key.json's and match.json's sha256
    # every step takes --set released-2 (2026-12-13): the 6 more released songs, under board-tame/released-2/page/,
    # cards 6-11 (each with its part), sealed in `phase_board_tame_released_2`; without it, the 5 sealed songs as before

**The card** (`members`): the page's members only, `PAGE_MEMBERS` = brd-model and brd-tame (2026-12-13, the
coordinator's call on the user's "one page": brd-tame against brd-model, the deciding pair). Product and brd-tame-lock
are left off and named: Product as before (the user's one page holds Model and brd-tame only; it fails the level
condition on two songs anyway), brd-tame-lock dropped (by the score worse than Product on 4 of 4 songs where it ran;
Hotel California fell back to brd-model). A brd-tame that fell back to brd-model's preset is still on the card, on
brd-model's letter (F1). More songs join later as more cards on the same page and db: each song's letters are its own.

**survey3 is retired unread** (2026-12-13, the user: one page). B2's order (brdu-1 after survey3) no longer applies, and
N3's survey3 answers are replaced in the seal by `SURVEY3_RETIRED`; `install_refusal` accepts either.

**Identical presets share one letter** (F1; the board's rule, `board_page.clip_groups`): members whose presets are the
same apart from the output gain (the level match sets that, so they play alike) form one group and one letter. A pair
on one letter is a tie in the read, whatever was answered. key.json's letters map each letter to its group.

**The letters** (`letters_of`): a seeded order per song (`random.Random("<board.PAGE_SEED>|brdu-1|<tag>")` over the
groups, each named by its members, in name order), letters A, B, ...; files `<Title> - <L>.xml` (the plugin's browser shows only that);
the preset's own name field is the same, so nothing in the file names the entry. A file equals its source on every
settings key but X's followers (`followers`: the right cab's stereo switch, which X's one `cabStereo` takes from the
left; recorded per letter as `x_followers`).

**The level match** (the 2026-12-13 method): each letter rendered fresh on the song's rebuilt DI at its own output gain;
the common target is the 2026-12-13 page's Model median (`T_DEFAULT`, its plan.json pinned) unless a card member cannot
reach it at +24 dB, then the lowest such reach; each output gain solved on the measured render (LUFS(y 10^(d/20)) =
target, fixed-point), on the plugin's 0.1 dB grid; the final files rendered again to confirm the letters within
`MATCH_DB` of each other and each a pure gain of its first render (null at most `NULL_DB`). A file differs from its
source preset in `parameters/outputGain` and the name only (parsed).

Writes go under the song set's page folder (guarded): <data>/board-tame/released/page/ for the 5 sealed songs,
<data>/board-tame/released-2/page/ for `--set released-2`; except `install`: the User folder (`cp -n` semantics) and
the moved-aside earlier files (`<data>/board-realread/replaced-<date>/`, `mv -n` semantics). Nothing is deleted.
Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import re
import shutil
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tame as T  # noqa: E402  (stdlib at import)
from learn import board_tame_run as TR  # noqa: E402  (stdlib at import)

USER_DIR = pathlib.Path("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X/User")
MEMBERS = (T.MODEL, T.PRODUCT, T.TAME, T.TAME_LOCK)
PAGE_MEMBERS = (T.MODEL, T.TAME)           # brdu-1's one page (2026-12-13): the deciding pair only
SURVEY3_RETIRED = "survey3 retired unread, 2026-12-13, user: one page"
LEFT_OFF = {T.PRODUCT: "not on brdu-1: the one page holds brd-model and brd-tame only (2026-12-13)",
            T.TAME_LOCK: ("dropped from brdu-1 (2026-12-13): by the score worse than Product on every song where it "
                          "ran; Hotel California fell back to brd-model")}
LEVELMATCH_PLAN = "board-realread/levelmatch-2026-12-13/plan.json"
LEVELMATCH_SHA = "b92f2e38eaf49492956ca45a083db3a2ec32f7f5efd76cf88535b4ecb613c1e7"
MATCH_DB = 0.5                 # the letters of a card within this of each other (the 2026-12-13 limit)
NULL_DB = -60.0                # a final render against its first, gain-compensated (the 2026-12-13 limit)
GAIN_RANGE = (-24.0, 24.0)     # loudness_step.RANGE
NAME_MAX = 35                  # the 2026-12-13 install's name length limit
SEEN_BOX = {"id": "controls_seen", "label": "I looked at the knobs for this song", "kind": "checkbox"}   # N6
SEEN_NOTE = ("Please switch letters without opening the EQ and amp pages where you can (B8). Tick 'controls seen' if "
             "you looked at the knobs for this song.")
OWN_NAMES = ("Model", "Product")   # survey3's file names, moved aside at the install


def page_root(data=None):
    return TR.released_root(data) / "page"


def key_path(data=None):
    return page_root(data) / "key.json"


def staged_dir(data=None):
    return page_root(data) / "staged"


def final_dir(data=None):
    return page_root(data) / "final"


def match_path(data=None):
    return page_root(data) / "match.json"


def cards_path(data=None):
    return page_root(data) / "cards.json"


def save_once(p, obj, data=None):
    return TR.save_once(p, obj, data)


read = T.read_json
file_sha = T.file_sha


# --- who is on the card, the letters (pure) ---------------------------------------------------------------------------------

def members(levels, presets, page=PAGE_MEMBERS):
    """(Pure.) The card's members and those left off with why. levels: levels.json (product.fits, reported beside);
    presets: {entry: preset doc} of brd-tame and brd-tame-lock (missing: not made); page: the entries the page holds.
    -> ([entries], {entry: why})."""
    on, off = [T.MODEL], {}
    for e in (T.PRODUCT, T.TAME, T.TAME_LOCK):
        if e not in page:
            off[e] = LEFT_OFF.get(e, "not on the page")
        elif e == T.PRODUCT:
            if (levels or {}).get("product", {}).get("fits"):
                on.append(e)
            else:
                off[e] = ("cannot be brought to the reference loudness with the output control "
                          f"(shortfall {levels['product']['short']:+.1f} dB on the stock DIs, brd-model's "
                          f"{levels['model']['short']:+.1f} dB)" if levels else "no levels record")
        elif e in presets:
            on.append(e)
        else:
            off[e] = "not made"
    if (levels or {}).get("product") and T.PRODUCT in off and T.PRODUCT not in page:
        off[T.PRODUCT] += (f"; its level condition: shortfall {levels['product']['short']:+.1f} dB, "
                           f"fits {bool(levels['product'].get('fits'))}")
    return sorted(on), off


def preset_key(doc):
    """(Pure.) What makes two presets one on the page: the amp and every setting but the output gain (the level match
    sets that)."""
    return json.dumps([int(doc["select"]), sorted((k, v) for k, v in doc["settings"].items() if k != T.OUTPUT)])


def groups_of(on, docs):
    """(Pure.) The card's letter groups (F1): members with identical presets share one (`board_page.clip_groups`,
    names in name order). docs: {entry: {"select", "settings"}}. -> [tuple of entries]."""
    from learn import board_page as BP

    return BP.clip_groups(sorted(on), lambda a, b: preset_key(docs[a]) == preset_key(docs[b]))


def letters_of(tag, groups, seed=None):
    """(Pure.) The song's letters: a seeded shuffle of the groups (each a tuple of entries, or one entry) in name order.
    -> {letter: [entries]}."""
    from learn import board as B

    order = sorted(tuple(sorted(g)) if isinstance(g, (tuple, list)) else (g,) for g in groups)
    random.Random(f"{B.PAGE_SEED if seed is None else seed}|{T.READ}|{tag}").shuffle(order)
    return {chr(ord("A") + i): list(g) for i, g in enumerate(order)}


def pair_tied(letters, a, b):
    """(Pure.) True when entries a and b sit on one letter: the read codes that pair a tie (F1)."""
    return any(a in g and b in g for g in letters.values())


def file_name(title, letter):
    return f"{title} - {letter}"


# --- the level match (pure parts) --------------------------------------------------------------------------------------------------

def grid(x):
    return round(round(x / 0.1) * 0.1, 6)


def gain_for(lufs_at, target, d0):
    """(Pure apart from `lufs_at(d)`.) d with lufs_at(d) == target by fixed-point steps from d0 (the -70 LUFS gate makes
    LUFS non-linear at very low levels; the 2026-12-13 method)."""
    d = d0
    for _ in range(30):
        e = target - lufs_at(d)
        d += e
        if abs(e) < 1e-6:
            break
    return d


def target_of(reach, t_default):
    """(Pure.) The card's common target: T_DEFAULT unless a member's reach at +24 dB is lower, then the lowest reach.
    reach: {letter: LUFS at the top of the output range}."""
    low = min(reach.values())
    return (t_default, "the 2026-12-13 page's Model median") if low >= t_default else (
        low, "the quietest member's level at +24 dB (the median is out of its reach)")


# --- files ----------------------------------------------------------------------------------------------------------------------------

def file_values(path):
    """{"module/key": value} of a preset file in the original's layout (`morgan_edition.per_side_cab_stereo`)."""
    from format.parser import parse_file
    from format.structured import build
    from learn import morgan_edition as ME

    p = build(parse_file(str(path)))
    return ME.per_side_cab_stereo({(f"{m}/{k}" if m else k): v.value for (m, k), v in p.by_path.items()})


def file_select(vals):
    return int(float(vals.get("selectedAmp", vals.get("appModel/selectedAmp"))))


def values_diff(a, b, keys):
    """(Pure.) The keys whose values differ (numbers compared as numbers)."""
    out = []
    for k in keys:
        x, y = a.get(k), b.get(k)
        try:
            same = math.isclose(float(x), float(y), rel_tol=0, abs_tol=1e-9)
        except (TypeError, ValueError):
            same = str(x).strip().lower() == str(y).strip().lower()
        if not same:
            out.append(k)
    return sorted(out)


def followers():
    """The keys X's layout holds under another key and cannot write apart (`packs.layout.followers`: the right cab's
    stereo switch follows the left's). The file plays the followed value: the render reads the file back, and
    survey3's installed files have the same form."""
    from packs import layout
    from packs.loader import load_pack

    return layout.followers(load_pack("morgan"))


def write_letter(doc, amp, cls, out, name):
    """The preset onto the amp's factory start in X's layout (`model_preset.write_preset`), its name field `name`."""
    from learn import board_fx_set as FS

    M = FS.model_preset_module()
    return M.write_preset({"amp": amp, "cls": cls, "select": doc["select"], "settings": doc["settings"]},
                          pathlib.Path(out), name)


def set_output(src, dst, gain):
    from format.parser import parse_file
    from format.structured import build, set_parameter
    from format.writer import write_file

    p = build(parse_file(str(src)))
    set_parameter(p, "parameters", "outputGain", f"{grid(gain):.1f}")
    pathlib.Path(dst).parent.mkdir(parents=True, exist_ok=True)
    write_file(str(dst), p.tokens)


# --- the steps ---------------------------------------------------------------------------------------------------------------------

def source_docs(t, data=None):
    """{entry: board doc} of the song's presets: brd-model (preset.json), Product (as shipped), brd-tame and
    brd-tame-lock (Phase 2's presets, when made)."""
    d = TR.product_dir(t, data)
    pre = read(d / "preset.json")
    docs = {T.MODEL: {"select": int(pre["select"]), "settings": dict(pre["settings"])}}
    prod = TR.product_preset(d)
    docs[T.PRODUCT] = {"select": int(prod["select"]), "settings": dict(prod["settings"])}
    for e in (T.TAME, T.TAME_LOCK):
        p = TR.preset_path(t, e, data)
        if p.exists():
            x = read(p)
            docs[e] = {"select": int(x["select"]), "settings": dict(x["settings"]), "fallback": x.get("fallback")}
    return pre, docs


def do_letters(data=None):
    """key.json, once (zero renders): per song the members, those left off and why, and the letters."""
    songs = {}
    for t, title in TR.song_set()["songs"].items():
        lv = read(TR.levels_path(t, data))
        pre, docs = source_docs(t, data)
        on, off = members(lv, {e: docs[e] for e in (T.TAME, T.TAME_LOCK) if e in docs})
        lt = letters_of(t, groups_of(on, docs))
        for L in lt:
            if len(file_name(title, L)) > NAME_MAX:
                raise SystemExit(f"{file_name(title, L)!r} is longer than {NAME_MAX}")
        songs[t] = {"title": title, "cls": pre["cls"], "letters": lt, "left_off": off,
                    "shared": {L: g for L, g in lt.items() if len(g) > 1},
                    "fallbacks": {e: docs[e].get("fallback") for e in (T.TAME, T.TAME_LOCK) if docs.get(e, {}).get(
                        "fallback")}}
    from learn import board as B

    doc = {"schema": T.SCHEMA["key"], "read": T.READ, "seed": f"{B.PAGE_SEED}|{T.READ}|<tag>", "songs": songs,
           "order": list(TR.song_set()["songs"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if TR.set_name() != T.DEFAULT_SET:
        doc["song_set"] = TR.set_name()
    save_once(key_path(data), doc, data)
    return doc, file_sha(key_path(data))


def do_stage(data=None, user_dir=USER_DIR):
    """The letters' X files under staged/ (zero renders): each written from its source preset onto the factory start,
    read back and checked equal to its source on every settings key; brd-model's and Product's also checked against
    survey3's installed files (they may differ in the output gain only). -> {tag: {letter: record}}."""
    key = read(key_path(data))
    if key is None:
        raise SystemExit("no key.json (`letters` first)")
    out = {}
    for t, s in key["songs"].items():
        pre, docs = source_docs(t, data)
        rec = {}
        for L, g in s["letters"].items():
            e = g[0]
            name = file_name(s["title"], L)
            dst = staged_dir(data) / f"{name}.xml"
            if TR.write_refusal(dst, data):
                raise SystemExit(TR.write_refusal(dst, data))
            if not dst.exists():
                write_letter(docs[e], pre["amp"], pre["cls"], dst, name)
            got = file_values(dst)
            fol = followers()
            bad = values_diff(docs[e]["settings"], got, sorted(k for k in docs[e]["settings"] if k not in fol))
            if bad or file_select(got) != docs[e]["select"]:
                raise SystemExit(f"{dst.name}: differs from its source in {bad[:6]}")
            r = {"entries": g, "file_sha256": file_sha(dst),
                 "x_followers": values_diff(docs[e]["settings"], got, sorted(k for k in fol if k in docs[e]["settings"]))}
            for own in [x for x in g if x in (T.MODEL, T.PRODUCT)]:
                old = user_dir / f"{s['title']} - {OWN_NAMES[0] if own == T.MODEL else OWN_NAMES[1]}.xml"
                if old.exists():
                    d = values_diff(file_values(old), got, sorted(docs[e]["settings"]))
                    if [k for k in d if k != T.OUTPUT]:
                        raise SystemExit(f"{dst.name}: differs from the installed {old.name} beyond the output gain: "
                                         f"{[k for k in d if k != T.OUTPUT][:6]}")
                    r.setdefault("survey3_diff", {})[own] = d
            rec[L] = r
        out[t] = rec
    return out


def render_file(make, path, x32, keys):
    """A preset file read back and rendered fresh (primed) on x32. -> (render, its select)."""
    from learn import audibility_measure as AM
    from learn import local_objective as LO

    vals = file_values(path)
    st = LO.tdict({k: vals[k] for k in keys})
    sel = file_select(vals)
    return AM.fresh_render(make, x32, sel, st, st), sel


def null_db(y, ref, gain_db):
    import numpy as np

    n = min(len(y), len(ref))
    a = np.asarray(y[:n], np.float64) * 10 ** (-gain_db / 20)
    b = np.asarray(ref[:n], np.float64)
    e = float(np.sqrt(np.mean(np.square(a - b))))
    r = float(np.sqrt(np.mean(np.square(b))))
    return -math.inf if e == 0 else 20 * math.log10(e / r)


def lufs_full(y):
    import numpy as np

    from learn import song_aug as SA

    return float(SA.lufs(np.asarray(y, np.float64)))


def t_default(data=None):
    p = T.data_root(data) / LEVELMATCH_PLAN
    if file_sha(p) != LEVELMATCH_SHA:
        raise SystemExit(f"{p} is not the pinned 2026-12-13 level-match plan")
    return float(read(p)["model_median_lufs"])


def do_match(data=None, make=None, log=print):
    """The level match (renders: 2 a letter, then 2 a final): match.json, once."""
    import numpy as np

    from learn import product_parity as PP

    if match_path(data).exists():
        raise SystemExit(f"{match_path(data)} exists: written once")
    key = read(key_path(data))
    plan = TR.the_plan(data)
    mk = make or TR.path_gate(plan)
    td = t_default(data)
    PP.disk_guard()
    PP.machine_check()
    songs, renders = {}, 0
    for t, s in key["songs"].items():
        _, docs = source_docs(t, data)
        x32 = np.load(TR.product_dir(t, data) / "rebuilt.npy").astype(np.float32)
        ys, lu, g0 = {}, {}, {}
        for L, g in s["letters"].items():
            e = g[0]
            keys = sorted(docs[e]["settings"])
            ys[L], _ = render_file(mk, staged_dir(data) / f"{file_name(s['title'], L)}.xml", x32, keys)
            renders += 2
            lu[L], g0[L] = lufs_full(ys[L]), float(docs[e]["settings"][T.OUTPUT])
        reach = {L: lufs_full(ys[L] * 10 ** ((GAIN_RANGE[1] - g0[L]) / 20)) for L in ys}
        target, why = target_of(reach, td)
        rec = {"target_lufs": target, "why": why, "reach_lufs": reach, "letters": {}}
        finals = {}
        for L, g in s["letters"].items():
            e = g[0]
            d = gain_for(lambda dd, y=ys[L]: lufs_full(y * 10 ** (dd / 20)), target, target - lu[L])
            gain = min(GAIN_RANGE[1], max(GAIN_RANGE[0], grid(g0[L] + d)))   # g stays the letter's entries
            src = staged_dir(data) / f"{file_name(s['title'], L)}.xml"
            dst = final_dir(data) / src.name
            if TR.write_refusal(dst, data):
                raise SystemExit(TR.write_refusal(dst, data))
            set_output(src, dst, gain)
            va, vb = file_values(src), file_values(dst)
            diff = values_diff(va, vb, sorted(set(va) | set(vb)))
            if [k for k in diff if k != T.OUTPUT]:
                raise SystemExit(f"{dst.name}: differs from its staged file beyond the output gain: {diff}")
            keys = sorted(docs[e]["settings"])
            yf, _ = render_file(mk, dst, x32, keys)
            renders += 2
            applied = round(gain - g0[L], 6)
            finals[L] = lufs_full(yf)
            rec["letters"][L] = {"entries": g, "lufs_before": lu[L], "gain_before": g0[L], "gain_after": gain,
                                 "applied_db": applied, "lufs_after": finals[L], "null_db": null_db(yf, ys[L], applied),
                                 "peak_after_dbfs": float(20 * np.log10(max(float(np.max(np.abs(yf))), 1e-12))),
                                 "file_sha256": file_sha(dst)}
        spread = max(finals.values()) - min(finals.values())
        rec["spread_db"] = spread
        bad = [L for L, r in rec["letters"].items() if r["null_db"] > NULL_DB]
        if spread > MATCH_DB or bad:
            raise SystemExit(f"{t}: the match failed (spread {spread:.3f} dB, nulls over {NULL_DB} dB: {bad})")
        songs[t] = rec
        log(f"MATCH {t}: target {target:.2f} LUFS; spread {spread:.3f} dB")
    doc = {"schema": T.SCHEMA["match"], "key_sha256": file_sha(key_path(data)), "t_default": td,
           "songs": songs, "renders": renders, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(match_path(data), doc, data)
    return doc, file_sha(match_path(data))


def do_cards(data=None):
    """cards.json for the page (zero renders): one numbered card per song, its letters, those left off and why, the
    db key, the B8 note and the "controls seen" checkbox inside the card (N6: the regular layout, no new one; the read
    is reported with all cards and without those where the controls were seen). No entry names (the key holds
    them)."""
    key = read(key_path(data))
    m = read(match_path(data))
    if key is None or m is None:
        raise SystemExit("key.json and match.json first")
    cards = []
    spec = TR.song_set()
    for i, t in enumerate(key["order"], spec["first_card"]):
        s = key["songs"][t]
        card = {"card": i, "song_id": t, "title": s["title"], "letters": sorted(s["letters"]),
                "files": [f"{file_name(s['title'], L)}.xml" for L in sorted(s["letters"])],
                "left_off": len(s["left_off"]),
                "db": f"{T.PAGE_DB}/{t}", "note": SEEN_NOTE, "checkbox": dict(SEEN_BOX),
                "monitor": "all letters of this song play at one level"}
        if spec["parts"].get(t):
            card["part"] = spec["parts"][t]
        cards.append(card)
    doc = {"schema": T.SCHEMA["cards"], "read": T.READ, "key_sha256": file_sha(key_path(data)),
           "match_sha256": file_sha(match_path(data)), "cards": cards, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(cards_path(data), doc, data)
    return doc


def install_refusal(entry, key_sha, match_sha, data=None, key_name=None):
    """The install waits for origin/main's `phase_board_tame_released` to hold key.json's and match.json's sha256 and
    survey3's state: either its answers (N3: `survey3_answers`, a file under the data root, and its
    `survey3_answers_sha256`, the file on disk equal to it) or `survey3` == SURVEY3_RETIRED (2026-12-13: retired
    unread, so moving its files aside loses no read)."""
    key_name = key_name or TR.song_set()["key"]
    rec = (entry or {}).get(key_name)
    if not isinstance(rec, dict):
        return f"origin/main's ledger has no {key_name}: seal the key first"
    if rec.get("key_sha256") != key_sha or rec.get("match_sha256") != match_sha:
        return f"{key_name} does not hold this key.json and match.json"
    if rec.get("survey3") == SURVEY3_RETIRED:
        return None
    want, rel = rec.get("survey3_answers_sha256"), rec.get("survey3_answers")
    if not (isinstance(want, str) and re.fullmatch(r"[0-9a-f]{64}", want) and isinstance(rel, str) and rel):
        return f"{key_name} holds no survey3 answers (N3): survey3 must be read first"
    p = T.data_root(data) / rel
    if not p.is_file() or file_sha(p) != want:
        return f"survey3's answers {rel} are missing or not the sealed file"
    return None


def seal_doc(key, key_sha, match, match_sha, status=None, spec=None, name=None):
    """(Pure.) `phase_board_tame_released`'s body: the key's and the match's sha256, survey3 retired, the page's
    members and what was left off, per song its letter and shared-letter counts and the match (target, spread, worst
    null), the Phase-2 records' state (`board_tame_run.status`), the renders. No settings values, and not the key
    itself (which letter is which entry stays in key.json until the read)."""
    songs = {}
    for t, s in key["songs"].items():
        m = match["songs"][t]
        songs[t] = {"title": s["title"], "letters": len(s["letters"]), "shared_letters": len(s.get("shared") or {}),
                    "left_off": sorted(s["left_off"]), "target_lufs": round(m["target_lufs"], 3),
                    "target_why": m["why"], "spread_db": round(m["spread_db"], 4),
                    "worst_null_db": max(r["null_db"] for r in m["letters"].values())}
    if name is not None and name != T.DEFAULT_SET:
        return seal_doc_more(songs, key_sha, match_sha, match, status, spec or T.SONG_SETS[name], name)
    return {"sealed": "2026-12-13, brdu-1's key and level match, before the page is published",
            "key_sha256": key_sha, "match_sha256": match_sha, "survey3": SURVEY3_RETIRED,
            "changes": ["survey3 retired unread; B2's order no longer applies; N3's answers replaced by this record "
                        "(the coordinator's call on the user's 'one page', 2026-12-13)",
                        "the page holds brd-model and brd-tame only: brd-tame-lock dropped (by the score worse than "
                        "Product on every song where it ran; Hotel California fell back to brd-model); Product off "
                        "as before"],
            "members": list(PAGE_MEMBERS), "deciding": list(T.DECIDING), "beside": [], "page_db": T.PAGE_DB,
            "kept": ["blind letters", "F1: identical presets share a letter and read as a tie",
                     "level-matched by outputGain only, each final file nulled against its first render",
                     "the controls-seen checkbox (N6)", "the regular layout, one card per song; more songs join as "
                     "more cards on the same page and db"],
            "songs": songs, "renders": {"match": match["renders"],
                                        "phase2": (status or {}).get("renders")},
            "phase2_plan_sha256": (status or {}).get("plan_sha256"),
            "phase2_records": (status or {}).get("files")}


def seal_doc_more(songs, key_sha, match_sha, match, status, spec, name):
    """(Pure.) A later song set's seal (`board_tame.SONG_SETS`): the same hashes and counts as the first, plus the
    cards' numbers, each song's part and the set's notes. No settings values and not the key."""
    order = list(spec["songs"])
    for t, s in songs.items():
        s["card"] = spec["first_card"] + order.index(t)
        if spec["parts"].get(t):
            s["part"] = spec["parts"][t]
    return {"sealed": f"brdu-1's key and level match for song set {name}, before its cards join the page",
            "song_set": name, "cards": [spec["first_card"], spec["first_card"] + len(order) - 1],
            "key_sha256": key_sha, "match_sha256": match_sha, "survey3": SURVEY3_RETIRED,
            "changes": [f"{len(order)} more released songs join brdu-1 as more cards on the same page and db "
                        "(BRDU_TABLE's 'more released songs')",
                        "brd-tame only: brd-tame-lock is not made (dropped from brdu-1); Product off as before"],
            "notes": dict(spec["notes"]),
            "members": list(PAGE_MEMBERS), "deciding": list(T.DECIDING), "beside": [], "page_db": T.PAGE_DB,
            "kept": ["blind letters, each song's its own", "F1: identical presets share a letter and read as a tie",
                     "level-matched by outputGain only, each final file nulled against its first render",
                     "the controls-seen checkbox (N6)", "the regular layout, one card per song"],
            "songs": songs, "renders": {"match": match["renders"], "phase2": (status or {}).get("renders")},
            "phase2_plan_sha256": (status or {}).get("plan_sha256"),
            "phase2_records": (status or {}).get("files")}


def do_seal(data=None):
    key, m = read(key_path(data)), read(match_path(data))
    if key is None or m is None:
        raise SystemExit("key.json and match.json first")
    if m.get("key_sha256") != file_sha(key_path(data)):
        raise SystemExit("match.json was made from another key.json")
    body = seal_doc(key, file_sha(key_path(data)), m, file_sha(match_path(data)), TR.status(data),
                    spec=TR.song_set(), name=TR.set_name())
    return {TR.song_set()["key"]: body}


def moved_aside(user_dir, title):
    """The User folder's earlier files of a song this page replaces: survey3's `<Title> - Model.xml` and
    `- Product.xml`, and any `<Title> - <letter>.xml`. Nothing else (the user's own presets stay)."""
    pat = re.compile(re.escape(title) + r" - (Model|Product|[A-Z])\.xml\Z")
    return sorted(p for p in pathlib.Path(user_dir).glob("*.xml") if pat.match(p.name))


def do_install(data=None, entry=None, user_dir=USER_DIR, date=None):
    """The install (no renders): earlier files moved aside (never over an existing file), the final files copied in
    (never over an existing file), each installed file's sha256 checked. -> install record."""
    from learn import product_parity as PP

    entry = PP.main_entry() if entry is None else entry
    why = install_refusal(entry, file_sha(key_path(data)), file_sha(match_path(data)), data)
    if why:
        raise SystemExit(why)
    key, m = read(key_path(data)), read(match_path(data))
    aside = T.data_root(data) / "board-realread" / f"replaced-{date or time.strftime('%Y-%m-%d')}"
    moved, put = [], []
    for t, s in key["songs"].items():
        for p in moved_aside(user_dir, s["title"]):
            dst = aside / p.name
            if dst.exists():
                raise SystemExit(f"{dst} exists: nothing is moved over it")
            aside.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(dst))
            moved.append({"from": str(p), "to": str(dst), "sha256": file_sha(dst)})
        for L in sorted(s["letters"]):
            src = final_dir(data) / f"{file_name(s['title'], L)}.xml"
            dst = pathlib.Path(user_dir) / src.name
            if dst.exists():
                raise SystemExit(f"{dst} exists: nothing is copied over it")
            shutil.copyfile(src, dst)
            if file_sha(dst) != m["songs"][t]["letters"][L]["file_sha256"]:
                raise SystemExit(f"{dst}: the installed file is not the matched one")
            put.append({"file": dst.name, "sha256": file_sha(dst)})
    doc = {"moved_aside": moved, "installed": put, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(page_root(data) / "install.json", doc, data)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tame_page", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("letters", "stage", "match", "cards", "seal", "install"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.add_argument("--set", choices=sorted(T.SONG_SETS), default=T.DEFAULT_SET,
                       help="the song set (default: the 5 sealed released songs)")
    a = ap.parse_args(argv)
    TR.use_set(a.set)
    if a.cmd in ("match",):
        TR.guard()
    if a.cmd == "letters":
        doc, sha = do_letters(a.data_dir)
        print(json.dumps({t: s["letters"] and sorted(s["letters"]) for t, s in doc["songs"].items()}))
        print(f"KEY sha256 {sha}")
    elif a.cmd == "stage":
        print(json.dumps(do_stage(a.data_dir), indent=1))
    elif a.cmd == "match":
        doc, sha = do_match(a.data_dir, log=lambda m: print(m, flush=True))
        print(f"MATCH {doc['renders']} renders; sha256 {sha}")
    elif a.cmd == "cards":
        print(json.dumps(do_cards(a.data_dir), indent=1))
    elif a.cmd == "seal":
        print(json.dumps(do_seal(a.data_dir), indent=1, ensure_ascii=False))
    else:
        print(json.dumps(do_install(a.data_dir), indent=1))


if __name__ == "__main__":
    sys.exit(main())
