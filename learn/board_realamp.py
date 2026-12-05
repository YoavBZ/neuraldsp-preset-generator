"""T-C's census rules, pure (the next-tracks plan's C1 as its review amended it; ledger `board` `phase_board_realamp`,
the count sealed as `phase_board_realamp_census`). Zero renders, zero downloads.

A usable song is one guitar part with all of:
- its DI and at least one real amp or mic track of the same take (the stored waveform test; the lag recorded);
- class clean or crunch;
- a 10-s window with the DI active on both halves (`board.ACTIVE`, `ear_vreal.activity`'s rule) and the vocal tracks
  silent (`VOCAL_RULE`);
- a free source;
- not on a sealed list (V-real, the reserve, NS, R1, ladder-ear sitting 2, the route-3 fresh draw), not released into
  training (`cc_pool.refuse_test`: the user's rule of 2026-10-28, never a test again), not Silent Waves or Drowning, not
  catalogue metal, not on the plan's own left-out list;
- a C′ fold that saw neither its DI nor its session (`leak_free_folds`);
- no label of its amp track in brd-model's training rows (`seen_by` records brd-model, the separator, the board's
  lender sessions and earlier held-out uses);
- at most `board.GROUP_MAX` songs a session (`cap_sessions`).

Tiers: the label table's parts; the kept parts of the older held-out sets 1 to 3; and sets 4 and 5's kept parts in their
own tier, never spent until the user says yes. No song bar (amendment 2): the output is the count and the power at it.
Pure: no numpy at import; numpy only inside the window functions."""

import re

from learn import board as B

TIERS = ("label", "held13", "set45")
TIER_WORDS = {"label": "the label table's parts", "held13": "the kept parts of held-out sets 1 to 3",
              "set45": "the kept parts of sets 4 and 5 (unspent: the user's yes first)"}
CLASSES = B.CLASSES
FREE_SOURCES = ("cambridge", "telefunken", "hf-rawstems")   # hf-rawstems: a re-host of the Cambridge-MT library
SOLO_SOURCES = ("guitar-techs",)                             # a solo dataset: no mix to place the guitar in
FOLDS = (0, 1, 2, 3)
PRODUCT_FOLD = 2
OLD_FOLDS = (0, 2)                                           # pinned before amendment 6 (board_rebuild.NETS)
# The plan's own left-out list, by session token (the rest of that list is caught by the rules: the reserve, the
# same-take test). Kept private in meaning: the ledger prints only counts.
LEFT_OUT = {"hazaelamiladofull": "the board's S5 backing session (the plan's left-out list)"}

# The window rule (technical calls, recorded as the implementer's, 2026-12-05).
FRAME_S = 0.1                          # `ear_vreal.activity`'s 100-ms frames
HOP_S = 0.5                            # windows on a 0.5-s hop, as the board's excerpts (`board.EXCERPT_HOP_S`)
WINDOW_S = B.SONG_SECONDS              # 10 s
ACTIVE_DB = 25.0                       # `ear_vreal.ACTIVE_DB`
HALF_FRAMES = {"A": (10, 55), "B": (55, 100)}   # `rescore.HALVES` (1.0-5.5 s, 5.5-10 s) in 100-ms frames
DI_FLOOR_DB = -60.0                    # a window whose loudest DI frame is under this is silence, not playing
SING_DB = 10.0                         # a vocal frame sings when it sits this far over its bleed baseline
SING_SHARE = 0.05                      # a window is vocal-silent when each vocal track sings on at most this share
BASE_PCT = 10.0                        # the bleed baseline: this percentile of (vocal - band) over band-active frames
BAND_ACTIVE_DB = 30.0                  # band-active frames: within this of the band's loudest frame
VOCAL_RULE = {
    "frames": "100-ms frame power of every track the crop record names, at its native rate, first-sample aligned",
    "band": "the band: the power sum of the record's mix tracks less its vocal tracks and the part's own DI",
    "baseline": f"each vocal track's bleed baseline: the {BASE_PCT:g}th percentile of (vocal dB - band dB) over the "
                f"band-active frames (within {BAND_ACTIVE_DB:g} dB of the band's loudest)",
    "sings": f"a frame sings when (vocal dB - band dB) is over the baseline by more than {SING_DB:g} dB",
    "silent": f"a window is vocal-silent when every vocal track sings on at most {SING_SHARE:.0%} of its frames; a "
              "session with no vocal track is silent",
    "why": "live sessions' vocal mics carry the band's bleed: an absolute floor would read bleed as singing (measured "
           "on two sessions before the rule was fixed: a studio session's count was the same under every absolute "
           "gap, a live one's was zero under all of them); the scope page's 'Drop: singing' is the ear's check",
    "di": f"the DI active on both halves: in each half at least {B.ACTIVE:g} of the 100-ms frames within {ACTIVE_DB:g} "
          f"dB of the window's loudest DI frame (`ear_vreal.activity`), that frame over {DI_FLOOR_DB:g} dBFS",
}


def norm(s):
    """(Pure.) A name reduced to lower-case letters and digits, for matching sessions and titles across catalogues."""
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def session_token(path):
    """(Pure.) A session's matching token from a catalogue key or a DI path: the folder holding the session's tracks
    ('cambridge/X_Y_Full/X_Y_Full/01.wav' -> 'xyfull'); a Telefunken folder name as it is."""
    parts = [p for p in str(path).replace("\\", "/").split("/") if p]
    if parts and parts[-1].lower().endswith(".wav"):
        parts = parts[:-1]
    full = [p for p in parts if p.lower().endswith("_full")]
    return norm(full[-1] if full else (parts[-1] if parts else ""))


def di_key(path):
    """(Pure.) A DI file's matching key: (session token, file name lower-cased)."""
    p = str(path).replace("\\", "/")
    return session_token(p), p.rsplit("/", 1)[-1].lower()


def leak_free_folds(band, fold_of_band):
    """(Pure.) The C′ folds that saw neither the part's DI nor its session: C′ fold f trained on every K3 band but
    fold f's (and Guitar-TECHS P1), with the training bands' backings as bleed, so a part of a K3 band is clean only in
    its band's fold, and a part of a band outside K3 in every fold."""
    f = fold_of_band.get(band)
    return list(FOLDS) if f is None else [int(f)]


def fold_group(folds):
    """(Pure.) A part's fold availability: 'fold 2' (the product's net is clean), 'fold 0' (fold 0, not 2), 'fold 1 or
    3 only' (needs amendment 6's pins), or 'none'."""
    if PRODUCT_FOLD in folds:
        return "fold 2"
    if 0 in folds:
        return "fold 0"
    return "fold 1 or 3 only" if folds else "none"


def sealed_hits(part, lists):
    """(Pure.) The sealed lists a part is on. part: {band, session, di_key, title}; lists: {"V-real": bands, "NS":
    {"bands", "sessions"}, "reserve": di keys, "route-3 fresh draw": di keys, "ladder-ear sitting 2": di keys,
    "R1": normalised titles}."""
    out = []
    if part["band"] in lists["V-real"]:
        out.append("V-real")
    if part["band"] in lists["NS"]["bands"] or part["session"] in lists["NS"]["sessions"]:
        out.append("NS")
    for name in ("reserve", "route-3 fresh draw", "ladder-ear sitting 2"):
        if tuple(part["di_key"]) in lists[name]:
            out.append(name)
    if norm(part.get("title")) in lists["R1"]:
        out.append("R1")
    return out


REASONS = ("not a free multitrack source", "no backing tracks on disk", "not the same take",
           "class not clean or crunch", "on a sealed list",
           "released into training (never a test again: the user's rule of 2026-10-28)", "Silent Waves or Drowning",
           "catalogue metal", "the plan's left-out list", "set 5 report-only", "no leak-free C′ fold",
           "brd-model trained on a label of its take", "files missing or not the recorded ones",
           "no window with the DI active on both halves", "no such window with the vocals silent")
FILES, NO_DI_WINDOW, NO_SILENT_WINDOW = REASONS[-3:]


def verdict(p):
    """(Pure.) One part's reasons out, in REASONS' order ([] when usable before the session cap). p carries the
    fields the census fills: source, no_mix, same_take, cls, sealed, released, band_out, metal, left_out, report_only,
    folds, brd_model_take, files_ok, windows {"di_active", "silent"}; windows None means not computed (a part out
    before the window rule)."""
    checks = (p["source"] not in FREE_SOURCES, bool(p.get("no_mix")), not p["same_take"], p["cls"] not in CLASSES,
              bool(p["sealed"]), bool(p.get("released")), bool(p["band_out"]), bool(p["metal"]), bool(p["left_out"]),
              bool(p["report_only"]), not p["folds"], bool(p["brd_model_take"]))
    out = [r for r, bad in zip(REASONS, checks) if bad]
    w = p.get("windows")
    if w is None and out:
        return out                                     # out before the window rule: no audio read
    w = w or {}
    if not p["files_ok"]:
        out.append(FILES)
    elif not w.get("di_active"):
        out.append(NO_DI_WINDOW)
    elif not w.get("silent"):
        out.append(NO_SILENT_WINDOW)
    return out


def cap_sessions(parts, group_max=B.GROUP_MAX):
    """(Pure.) At most `group_max` parts a session, the same pick for every tier scope: within a session, by tier
    order, then the most usable windows, then the id. -> (kept ids, {session: dropped ids})."""
    by = {}
    for p in parts:
        by.setdefault(p["session"], []).append(p)
    kept, dropped = [], {}
    for s, ps in sorted(by.items()):
        ps = sorted(ps, key=lambda p: (TIERS.index(p["tier"]), -int((p.get("windows") or {}).get("silent") or 0),
                                       p["id"]))
        kept += [p["id"] for p in ps[:group_max]]
        if ps[group_max:]:
            dropped[s] = [p["id"] for p in ps[group_max:]]
    return kept, dropped


def scopes():
    """The cumulative tier scopes the count is printed for: label; label + held13; all three (set45 unspent)."""
    return {"label": ("label",), "label+held13": ("label", "held13"), "all": TIERS}


def count_rows(parts, with_folds_13=True):
    """(Pure.) The census counts over usable parts (`verdict` empty), capped per session within each cumulative tier
    scope: {scope: {"by_class": {cls: n}, "by_class_fold": {cls: {fold group: n}}, "sessions": n, "bands": n}}.
    Without folds 1 and 3, a part needs a leak-free fold of 0 or 2."""
    out = {}
    for name, tiers in scopes().items():
        use = [p for p in parts if p["tier"] in tiers and not verdict(p)
               and (with_folds_13 or set(p["folds"]) & set(OLD_FOLDS))]
        kept, _ = cap_sessions(use)
        ks = [p for p in use if p["id"] in set(kept)]
        row = {"by_class": {c: sum(p["cls"] == c for p in ks) for c in CLASSES},
               "by_class_fold": {c: {g: sum(p["cls"] == c and fold_group(p["folds"]) == g for p in ks)
                                     for g in ("fold 2", "fold 0", "fold 1 or 3 only")} for c in CLASSES},
               "fold2_only_row": {c: sum(p["cls"] == c and PRODUCT_FOLD in p["folds"] for p in ks) for c in CLASSES},
               "sessions": len({p["session"] for p in ks}), "bands": len({p["band"] for p in ks})}
        out[name] = row
    return out


def by_tier(parts):
    """(Pure.) Each tier on its own (its own parts, capped per session): {tier: {cls: {fold group: n}}}."""
    out = {}
    for t in TIERS:
        use = [p for p in parts if p["tier"] == t and not verdict(p)]
        kept = set(cap_sessions(use)[0])
        out[t] = {c: {g: sum(p["cls"] == c and fold_group(p["folds"]) == g for p in use if p["id"] in kept)
                      for g in ("fold 2", "fold 0", "fold 1 or 3 only")} for c in CLASSES}
    return out


def reason_counts(parts):
    """(Pure.) {tier: {reason: parts}} over every reason a part carries (a part may carry several), and the first
    reason only ("first")."""
    out = {}
    for t in TIERS:
        ps = [p for p in parts if p["tier"] == t]
        allr, first = {}, {}
        for p in ps:
            v = verdict(p)
            for r in v:
                allr[r] = allr.get(r, 0) + 1
            if v:
                first[v[0]] = first.get(v[0], 0) + 1
        out[t] = {"parts": len(ps), "usable_before_cap": sum(not verdict(p) for p in ps), "any": allr,
                  "first": first}
    return out


def fold_record_problems(configs, fold_of_band):
    """(Pure.) Amendment 6's check on the ctl stage's fit records: per fold, the separator-validation bands (the bands
    whose rows picked the checkpoint) must hold no band of that fold, and the separator library's training entries no
    band of that fold. configs: {fold: {"sep": {"val": [{"band"}], "train": [{"band"}]}}}, each config.json entry
    ('<part>|<separator>|<input>') resolved to its part's band by the caller. -> [why] (empty: no checkpoint chosen
    on its own held-out bands)."""
    out = []
    for f, c in sorted(configs.items()):
        sep = c.get("sep") or {}
        for kind in ("val", "train"):
            for e in sep.get(kind) or []:
                band = e["band"]
                if fold_of_band.get(band) == f:
                    out.append(f"fold {f}: its separator {kind} holds {band!r}, a band of its own fold")
    return out


# --- the window rule (numpy) -----------------------------------------------------------------------------------------

def frame_db(power):
    """100-ms frame powers -> dB (numpy)."""
    import numpy as np

    return 10.0 * np.log10(np.asarray(power, np.float64) + 1e-12)


def di_active(win_db, active=B.ACTIVE):
    """(numpy.) Does a 10-s window of DI frame dB (100 frames) pass the activity rule on both halves?"""
    import numpy as np

    top = float(np.max(win_db))
    if top < DI_FLOOR_DB:
        return False
    for a, b in HALF_FRAMES.values():
        if float(np.mean(win_db[a:b] > top - ACTIVE_DB)) < active:
            return False
    return True


def singing_frames(vocal_db, band_db):
    """(numpy.) One vocal track's singing frames over the whole session (VOCAL_RULE), boolean."""
    import numpy as np

    r = vocal_db - band_db
    act = band_db > float(np.max(band_db)) - BAND_ACTIVE_DB
    if not act.any():
        return np.zeros_like(r, bool)
    base = float(np.percentile(r[act], BASE_PCT))
    return r > base + SING_DB


def windows(di_db, vocal_dbs, band_db):
    """(numpy.) Every 10-s window start (seconds, 0.5-s hop) and whether it passes: {"starts", "di_active",
    "silent"}; "silent" holds the starts that pass both the DI rule and the vocal rule."""
    import numpy as np

    n = min([len(di_db), len(band_db)] + [len(v) for v in vocal_dbs])
    per = int(round(WINDOW_S / FRAME_S))
    hop = int(round(HOP_S / FRAME_S))
    sings = [singing_frames(v[:n], band_db[:n]) for v in vocal_dbs]
    act, sil = [], []
    for s in range(0, max(0, n - per + 1), hop):
        if not di_active(di_db[s:s + per]):
            continue
        act.append(s * FRAME_S)
        if all(float(np.mean(x[s:s + per])) <= SING_SHARE for x in sings):
            sil.append(s * FRAME_S)
    return {"frames": n, "di_active": act, "silent": sil}


def fit_to(n):
    """(numpy.) A function that zero-pads or cuts a frame-power array to n frames (the crops' policy: short stems
    zero-padded, long stems cut, first-sample aligned)."""
    import numpy as np

    def f(a):
        a = np.asarray(a, np.float64)[:n]
        return np.concatenate([a, np.zeros(n - len(a))]) if len(a) < n else a
    return f


BLEED_SILENT_DB, BLEED_PLAY_DB = 40.0, 20.0   # `pipeline_fix.PANEL_SILENT_DB`, `PANEL_PLAY_DB`


def session_bleed_db(amp_power, di_power):
    """(numpy.) `pipeline_fix.panel_bleed_db`'s residual over the whole session on 100-ms frames: the amp tracks' level
    where the DI is silent (40 dB under its loudest frame) against where it plays (within 20 dB), in dB; None with
    fewer than 4 frames of either. Beside only (the backing's bleed of the amp is printed with every brda-1 row)."""
    import numpy as np

    dd, ad = frame_db(di_power), frame_db(amp_power)
    n = min(len(dd), len(ad))
    if not n:
        return None
    dd, ad = dd[:n], ad[:n]
    top = float(np.max(dd))
    silent, play = dd < top - BLEED_SILENT_DB, dd > top - BLEED_PLAY_DB
    if silent.sum() < 4 or play.sum() < 4:
        return None
    lv = lambda m: 10 * np.log10(np.mean(10 ** (ad[m] / 10)) + 1e-30)
    return round(float(lv(silent) - lv(play)), 2)


def pick_window(starts):
    """(Pure.) The census's window for a part: the middle passing start of the longest run of consecutive passing
    starts (a steady stretch, away from its edges); None when there is none."""
    if not starts:
        return None
    runs, cur = [], [starts[0]]
    for a, b in zip(starts, starts[1:]):
        if abs(b - a - HOP_S) < 1e-9:
            cur.append(b)
        else:
            runs.append(cur)
            cur = [b]
    runs.append(cur)
    best = max(runs, key=lambda r: (len(r), -r[0]))
    return best[len(best) // 2]
