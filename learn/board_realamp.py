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

import json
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


# === C2: intake, build, scope, the entries' steps, the cards and the read brda-1 (zero renders here) ==================
# The next-tracks plan's C2 as its review amended it (amendments 1, 2, 6, 7, 9 c, 11, 12); declared in the ledger as
# `phase_board_realamp_c2` (`c2_declaration`). The run is `learn/board_realamp_run.py`; everything private (titles,
# bands, sessions, paths, audio) stays under <data>/board-realamp/. The pure parts below are tested without numpy.

KEY_C2 = B.KEY_REALAMP + "_c2"
KEY_INTAKE = B.KEY_REALAMP + "_intake"
KEY_BUILD = B.KEY_REALAMP + "_build"
KEY_SCOPE = B.KEY_REALAMP + "_scope"
KEY_MODELS = B.KEY_REALAMP + "_models"          # new in C2: brd-model's presets on the kept songs (the product path)
KEY_PLAN = B.KEY_REALAMP + "_plan"
KEY_ENTRY = B.KEY_REALAMP + "_entry"            # new in C2: the entries' presets (brd-model and each row's first)
KEY_STOP = B.KEY_REALAMP + "_stop"              # new in C2: a fault stop (a first-two lag beyond +-96 samples)
KEY_READ = B.READ_KEY_PREFIX + B.READ_REALAMP
KEY_READ_OUT = KEY_READ + "_outcome"
C2_KEYS = (KEY_C2, KEY_INTAKE, KEY_BUILD, KEY_SCOPE, KEY_MODELS, KEY_PLAN, KEY_ENTRY, KEY_STOP, KEY_READ, KEY_READ_OUT)
STOP_CODE = "BRDA-stopped"                       # a fault, not a cell: the run stops for the orchestrator
STOP_REASONS = ("a first-two song's lag estimate (its carrier against its stem) is beyond +-96 samples",)

REALAMP_SEED = B.BOARD_SEED + 8                  # the tags, backing pans (the board family: +3 to +7 taken)
DEFAULT_TIERS = ("label", "held13")              # 18 clean / 3 crunch on the census
FLAG_TIERS = ("set45",)                          # only with `--tier set45`: the user's yes first
EXPOSURE_DB = -3.0                               # the board's exposure: the part 3 dB under everything else (mid LUFS)
MIX_LUFS = -14.0                                 # the Song's mix loudness before mastering (about the built songs')
LAYOUT = {"target": [0.0], "others": 0.0}        # the part centred; no "others" render (`place_mix`'s layout form)
RENDER_LATENCY = 52                              # Morgan's render latency (`pretrain_set.LATENCY`): judge lag = lag - 52
BLEED_LAG_MS = 10.0                              # the backing's bleed of the amp track: lag-searched within +-10 ms
EQ_LIMIT_DB, INPUT_MOVE_DB = 12.0, 8.0           # amendment 11: an EQ band at +-12 dB, an input-gain move of 8 dB
SCOPE_ANSWERS = (("keep", "Keep"), ("singing", "Drop: singing"), ("buried", "Drop: buried"),
                 ("processed", "Drop: processed or broken"))
ROW_ENTRY = {cls: pair[0] for cls, pair in B.REALAMP_ROWS.items()}   # clean: brd-rebuild; crunch: brd-split

SONG_RULE = {
    "song": "the part's amp tracks summed at their recorded balance (`pipeline_fix.bare_backing`: each folded to mono "
            "as a centred source), placed centred at the board's exposure (3 dB under everything else on the mid's "
            "LUFS: `pretrain_set.mix_gains_db` at ratio -3) in the session's other tracks, mastered by the board's own "
            "step (`preset_ladder.master` with `direct_stems.master_draw`, p 0.5, the draw seeded by the tag)",
    "backing": "every mix track of the part's crop record less its vocal tracks (and any track named as a vocal), its "
               "own amp tracks and its DI: the session's other guitars stay in, as recorded (`preset_ladder.assemble` "
               "with no guitar-amp names, so `mixdown`'s with_others=False keeps them: the review's finding 7); each "
               "mono track at its seeded pan (`sep_s0.backing_pan`, as the ladder's backings), stereo tracks as "
               "recorded",
    "check": "Song = master(backing + the placed amp track): the mix before mastering equals ga x (the placed amp + gb "
             "x the backing) to 1e-6, and `board_build.place_mix` (unchanged) on the stored parts read back from disk "
             "gives the Song's mid sha256 for sha256",
    "window": "the census's window (`pick_window`: the middle of the longest run of 10-s windows with the DI active on "
              "both halves and the vocals silent); 10 s at 48 kHz",
    "truth": "the truth folder's DI: the true DI, levelled as every DI is (`song_bank.measure`, 10.25 s with the "
             "0.25-s lead); its guitar: the amp-track sum (10 s)",
    "input_only": "the Song is an input file only: no render goes into it; an entry receives the Song's file and "
                  "nothing else",
    "calls": "technical calls, the implementer's (2026-12-05): the mix loudness -14 LUFS before mastering (about the "
             "built songs' median, -13.9; the page levels every clip to -23 LUFS and the master's threshold is "
             "relative, so it sets only the -1 dBFS clip); the mastering draw p 0.5, as every built song's; the part "
             "centred; the backing's pans seeded by the tag",
    "beside": "the session's own balance (the amp sum against the backing at unity, dB), the backing's bleed of the amp "
              "track (`bleed_db`, lag-searched within +-10 ms) and the census's bleed",
}
CARD_RULE = {
    "card": "each preset through the true DI (`board.render_preset`: fresh, primed, 2 renders), moved by the measured "
            "lag (the census's judge lag, samples the amp track lags the render: card[t] = render[t - lag], zero "
            "filled), levelled to the amp track and placed in the exact backing by `board_build.place_mix` with the "
            "Song's place.json (the same gains, the same master); nothing on the card came from the search",
    "checks": "the card within 0.5 LU of the Song after levelling; the guitar alone within 0.5 LU of the amp track",
    "score": "beside only: J0 through the true DI against the amp track at the measured lag (`knob_ceiling.judge`), "
             "per half; half B in score.json",
    "render_path": "every clip record, model record, search record, entry and key carries render_path (the renderer's: "
                   "`morgan_edition.render_path()` once the X render path merges, else `board.RENDER_PATH`); the read "
                   "refuses mixed paths",
}
READ_RULE = {
    "page": "brda-1: one card a kept song in a row that runs, two letters, blind, the regular layout (one card a "
            "recording with its own play and answer buttons, answers saved in the page), 2 repeats; a fallback plays "
            "on one letter; the letters balanced within class",
    "rows": "deciding, per class: clean (brd-rebuild over brd-model) and crunch (brd-split over brd-model), each the "
            "class's two-letter first hearings at 90% (delete-one-song), coded by BRDA_TABLE (keyed by brda-1); no "
            "hold: nothing on a card came from the search",
    "void": "under 85% of the page's first hearings answered (`board.min_read`): BRDA-void on every row that runs",
    "crunch": "the crunch row runs only on brdp-1's sealed BRDP-above, or BRDP-unknown with the share over 0.5 (else "
              "BRDA-none), and only once brd-split's search is wired (unit B1)",
    "beside": ["the power at the actual count (`board.census_power`, shares 0.70/0.75/0.80, tie 0.1)",
               "clustered by band", "by fold, and the fold-2-only row", "by source", "seen_by",
               "bleed (the census's and the backing's)", "the extreme-move tally (amendment 11)",
               "J0 through the true DI against the amp track, its halves (by the score)", "fallbacks",
               "the residuals: live sessions' bleed narrows the gap; the separator may have trained on these sessions"],
}


def select_parts(parts, tiers=DEFAULT_TIERS, allow_released=False):
    """(Pure.) The census's usable parts in `tiers` (verdict empty; with `allow_released` the 2026-10-28 release
    reason is ignored), at most GROUP_MAX a session (`cap_sessions`, the census's pick). -> (chosen parts in id order,
    {session: dropped ids})."""
    bad = [t for t in tiers if t not in TIERS]
    if bad or not set(DEFAULT_TIERS) <= set(tiers):
        raise SystemExit(f"tiers {list(tiers)}: the default {list(DEFAULT_TIERS)} plus any of {list(FLAG_TIERS)}")
    use = [p for p in parts if p["tier"] in tiers and not verdict({**p, "released": None} if allow_released else p)]
    kept, dropped = cap_sessions(use)
    ks = set(kept)
    return sorted((p for p in use if p["id"] in ks), key=lambda p: p["id"]), dropped


def chosen_fold(folds):
    """(Pure.) The song's C′ fold: fold 2 (the product's net) where it is leak-free, else the one leak-free fold."""
    fs = sorted(int(f) for f in folds or ())
    if not fs:
        raise SystemExit("no leak-free C′ fold")
    return PRODUCT_FOLD if PRODUCT_FOLD in fs else fs[0]


def measured_lag(lag):
    """(Pure.) The census's judge lag in samples (the amp track lags the render by it): `judge_lag_samples`, else
    `lag_samples` less the render latency. -> int."""
    lag = lag or {}
    if isinstance(lag.get("judge_lag_samples"), int):
        return lag["judge_lag_samples"]
    if isinstance(lag.get("lag_samples"), int):
        return lag["lag_samples"] - RENDER_LATENCY
    raise SystemExit(f"no measured lag ({lag})")


def is_vocal_name(name):
    """(Pure.) A track named as a voice."""
    n = str(name).rsplit("/", 1)[-1].lower()
    return any(w in n for w in ("vox", "vocal", "voc ", "voice"))


def backing_names(files):
    """(Pure.) The backing's tracks for one part: the crop record's mix tracks less its vocal tracks and any track named
    as a vocal, the part's own amp tracks and its DI. files: {"di", "amps", "vocals", "mix"}. -> (names in order,
    [mix tracks dropped as vocal-named though not listed as vocal])."""
    own = set(files.get("amps") or []) | {files.get("di")}
    voc = set(files.get("vocals") or [])
    names, named = [], []
    for m in files.get("mix") or []:
        if m in own or m in voc:
            continue
        (named if is_vocal_name(m) else names).append(m)
    return names, named


def song_tag(part_id):
    """(Pure.) A real-amp song's public tag."""
    return B.tag(f"brda|{part_id}", REALAMP_SEED)


def master_example(tag):
    """(Pure.) The integer the Song's mastering draw is seeded by (`direct_stems.master_draw`): the tag read as hex."""
    if not (isinstance(tag, str) and re.fullmatch(r"[0-9a-f]{12}", tag)):
        raise SystemExit(f"{tag!r} is not a 12-hex tag")
    return int(tag, 16)


def crunch_called(led):
    """(Pure.) Does brdp-1's sealed outcome call the crunch row (BRDP-above, or BRDP-unknown with the share over
    0.5)? -> (bool, why)."""
    o = (led or {}).get(B.READ_KEY_PREFIX + B.READ_SPLIT + "_outcome") or {}
    code = o.get("code")
    if code is None:
        return False, "brdp-1 has no sealed outcome: the crunch row does not run (BRDA-none)"
    if code == "BRDP-above":
        return True, "brdp-1 read BRDP-above"
    if code == "BRDP-unknown":
        share = (o.get("rows") or {}).get("share", o.get("share"))
        if isinstance(share, (int, float)) and share > 0.5:
            return True, f"brdp-1 read BRDP-unknown with the share {share:.3f} over 0.5"
        return False, f"brdp-1 read BRDP-unknown with the share {share} not over 0.5 (BRDA-none)"
    return False, f"brdp-1 read {code}: the crunch row does not run (BRDA-none)"


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _on(v):
    if isinstance(v, str):
        return v.strip().lower() in ("true", "1", "1.0", "on")
    return bool(v)


def move_tally(answer, start, amp):
    """(Pure.) Amendment 11's extreme moves of one answer against brd-model's preset (both {module/key: stored}) on
    the amp `amp`: the amp's EQ bands moved and left at +-12 dB, the compressor switched on, the input gain moved by
    8 dB or more. -> {"eq_at_limit": n, "compressor_on", "input_gain_move_db", "input_8db", "any"}."""
    eq = 0
    for k in sorted(set(answer) | set(start)):
        if k.startswith(f"{amp}EQ/{amp}EQBand"):
            a, s = _num(answer.get(k)), _num(start.get(k))
            if a is not None and abs(a) >= EQ_LIMIT_DB - 1e-9 and (s is None or abs(a - s) > 1e-9):
                eq += 1
    comp = _on(answer.get("compressor/compressorActive")) and not _on(start.get("compressor/compressorActive"))
    a, s = _num(answer.get("parameters/inputGain")), _num(start.get("parameters/inputGain"))
    move = None if a is None or s is None else round(a - s, 4)
    big = move is not None and abs(move) >= INPUT_MOVE_DB - 1e-9
    return {"eq_at_limit": eq, "compressor_on": comp, "input_gain_move_db": move, "input_8db": big,
            "any": bool(eq or comp or big)}


def tally_rows(tallies):
    """(Pure.) The tally's counts over songs ({tag: move_tally}): songs with each move."""
    t = list(tallies.values())
    return {"songs": len(t), "eq_at_limit": sum(1 for x in t if x["eq_at_limit"]),
            "compressor_on": sum(1 for x in t if x["compressor_on"]), "input_8db": sum(1 for x in t if x["input_8db"]),
            "any": sum(1 for x in t if x["any"])}


def manifest_entries(manifest):
    """(Pure.) A downloads manifest's archive entries: `datasets-cambridge-new/manifest.json`'s form (one archive: its
    "archive" {name, sha256, bytes}, "files" {name: {sha256, ...}}, "downloaded" the approval), or a list of them under
    "archives"."""
    if manifest is None:
        return []
    return list(manifest.get("archives") or []) if "archives" in manifest else [manifest]


def archive_folder(entry):
    """(Pure.) The folder an archive's files sit in, under the manifest's folder: the archive's name less ".zip"."""
    a = entry.get("archive")
    name = a.get("name") if isinstance(a, dict) else a
    return re.sub(r"\.zip$", "", str(name or ""))


def manifest_problems(manifest, sha_of):
    """(Pure apart from `sha_of`.) The downloads manifest (`<data>/references/datasets-board-amp/manifest.json`, in
    `datasets-cambridge-new`'s form) verified: each archive names its approval and its sha256, and every file's sha256
    is reproduced by `sha_of(entry, file)` (None: missing). -> [why] (empty: verified, or no manifest)."""
    out = []
    for e in manifest_entries(manifest):
        a = e.get("archive") if isinstance(e.get("archive"), dict) else {"name": e.get("archive"),
                                                                         "sha256": e.get("sha256")}
        name = a.get("name") or "?"
        if not (e.get("approval") or e.get("downloaded")):
            out.append(f"{name}: no approval recorded")
        if not re.fullmatch(r"[0-9a-f]{64}", str(a.get("sha256") or "")):
            out.append(f"{name}: no archive sha256")
        for f, want in sorted((e.get("files") or {}).items()):
            w = want.get("sha256") if isinstance(want, dict) else want
            got = sha_of(e, f)
            if got != w:
                out.append(f"{name}: {f} is {'missing' if got is None else 'not its recorded sha256'}")
    return out


def row_state(run, read, reading=None):
    """(Pure.) A BRDA row's state (`board.brda_states`' form)."""
    if not run:
        return {"run": False}
    if not read:
        return {"run": True, "read": False}
    return {"run": True, "read": True, "reading": reading}


def brda1_outcome(cards, n_first, runs, groups=None, clusters=None, counts=None, sim_draws=B.POWER_DRAWS, bands=None):
    """(Pure apart from the interval helpers and the power simulation.) brda-1's coded outcome per class row: the
    class's first hearings over its pair (`board.REALAMP_ROWS`) at 90% (`board.read_rows`' "all" row form on that
    class's cards, songs the clusters), coded by BRDA_TABLE (keyed by brda-1); no hold. runs: {cls: bool} (a row with
    no song, or crunch not called, is BRDA-none); groups: {name: tags} (beside rows); clusters: {name: {tag: cluster}}
    (beside, 90%); counts: {cls: songs} for the power at the count (default: the row's deciding cards); the score's
    halves beside where the cards carry them; bands: {tag: band}, for the band report (the C2 review's amendment 2,
    reporting only: the deciding rule stays by song). -> {"codes", "rows", "beside", "power", "notes", "read", "pairs",
    "bands"}."""
    read = B.answered(cards) >= B.min_read(n_first)
    codes, rows, beside, power, notes, band_rep = {}, {}, {}, {}, {}, {}
    for cls in CLASSES:
        first, second = B.REALAMP_ROWS[cls]
        mine = [c for c in cards if c["cls"] == cls]
        run = bool(runs.get(cls)) and bool(mine)
        use = [c for c in mine if not c.get("repeat") and c.get("heard")]
        row = (B._row(use, first, second, "tag") if use else None) if run else None
        rows[cls] = row
        codes[cls] = B.table_code(row_state(run, read, (row or {}).get("reading") or B.NOT_KNOWN), B.BRDA_TABLE)
        if not run:
            power[cls], notes[cls] = None, None
            continue
        n = (counts or {}).get(cls, (row or {}).get("cards") or 0)
        power[cls] = B.census_power({cls: n}, draws=sim_draws)[cls]
        notes[cls] = power[cls]["note"]
        b = {}
        for h in sorted({h for c in use for h in (c.get("j0_by_half") or {})}):
            sub = [{**c, "j0": c["j0_by_half"][h]} for c in use if h in (c.get("j0_by_half") or {})]
            b[f"by the score, half {h}"] = B._row(sub, first, second, "tag") if sub else None
        for name, tags in sorted((groups or {}).items()):
            sub = [c for c in use if c["tag"] in set(tags)]
            b[name] = B._row(sub, first, second, "tag") if sub else None
        for name, key in sorted((clusters or {}).items()):
            b[f"clustered by {name}"] = B._row([{**c, "cl": key.get(c["tag"], c["tag"])} for c in use], first, second,
                                               "cl") if use else None
        beside[cls] = b
        if bands:
            band_rep[cls] = band_report(use, first, second, bands, codes[cls], row, sim_draws)
    return {"codes": codes, "rows": rows, "beside": beside, "power": power, "notes": notes, "read": read,
            "pairs": {c: list(B.REALAMP_ROWS[c]) for c in CLASSES}, "bands": band_rep}


def _dir(reading):
    return {B.HEARD_ABOVE: "above", B.HEARD_BELOW: "below"}.get(reading, "not known")


def band_report(use, first, second, bands, code, row, sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) The C2 review's amendment 2 on one class row
    (reporting only; the row is decided by song): each band's songs and share, the row without the largest band, the
    row clustered by band, the power at the band count beside the power at the song count, and the agreement wording
    for the cell and the board line ("heard above by song; by band not known (<band> 6 of 20)"); `note_public` names
    no band. use: the row's first hearings; bands: {tag: band}."""
    from learn import ladder_ear as LE

    two = [c for c in use if not LE.same_letter(c["item"], first, second)]
    by = {}
    for c in two:
        by.setdefault(bands.get(c["tag"], c["tag"]), []).append(LE.pref(c["heard"], first, second))
    per = {b: {"songs": len(v), "share": sum(v) / len(v)} for b, v in sorted(by.items())}
    largest = min(per, key=lambda b: (-per[b]["songs"], b)) if per else None
    without = [c for c in two if bands.get(c["tag"], c["tag"]) != largest]
    clustered = B._row([{**c, "cl": bands.get(c["tag"], c["tag"])} for c in two], first, second, "cl") if two else None
    k, n = (per[largest]["songs"] if largest else 0), len(two)
    by_song = _dir((row or {}).get("reading"))
    by_band = _dir((clustered or {}).get("reading"))
    note = note_public = None
    if code in ("BRDA-above", "BRDA-below"):
        note = f"heard {by_song} by song; by band {by_band} ({largest} {k} of {n})"
        note_public = f"heard {by_song} by song; by band {by_band} (the largest band {k} of {n})"
    return {"by_band": per, "largest": largest, "largest_songs": k, "songs": n, "bands": len(per),
            "without_largest": B._row(without, first, second, "tag") if without else None,
            "clustered_by_band": clustered, "agrees": (by_band == by_song) if note else None,
            "power_at_band_count": B.census_power({"bands": len(per)}, draws=sim_draws)["bands"],
            "note": note, "note_public": note_public}


# --- the C2 review's amendments (2026-12-05; `phase_board_realamp_c2_amend`) -------------------------------------------

KEY_C2_AMEND = KEY_C2 + "_amend"
KEY_RENDER_PATH = B.KEY_REALAMP + "_render_path"   # the render-path decision: {"path", "from"}; the X check or the user
DOUBLE_NOTE = "the backing holds a double take of this part (probably the same rig)"


def decided_path(led):
    """(Pure.) brda-1's render-path decision on origin/board (`phase_board_realamp_render_path`: {"path": "x" or
    "original", "from": the X check's sealed outcome or the user's named path}). -> (path id, None) or (None, why)."""
    d = (led or {}).get(KEY_RENDER_PATH)
    if not isinstance(d, dict) or not d.get("path"):
        return None, (f"{B.BOARD_REF} has no {KEY_RENDER_PATH}: no render step runs until the X check's outcome or the "
                      "user names the render path (the plan review's amendment 1 f)")
    if not d.get("from"):
        return None, f"{KEY_RENDER_PATH} names no source (the X check's sealed outcome, or the user's named path)"
    return B.render_path_id(d["path"]), None


def renderer_path(rr):
    """(Pure.) The render path a renderer object reports (`render_path`, the X edition's renderers); a renderer with
    none is the original plugin's (every learn renderer before the X edition)."""
    rp = getattr(rr, "render_path", None)
    return B.render_path_id(rp if rp else B.RENDER_PATH_ORIGINAL)


def path_refusal(seen, want):
    """(Pure.) Why a renderer on path `seen` may not render for a decision `want`, or None."""
    if seen != want:
        return f"the renderer renders on {seen!r}, brda-1's decision is {want!r}: stop (amendment 1)"
    return None


def double_takes(part, names):
    """(Pure.) The backing tracks that are a double take of the part (ElecGtr3 and ElecGtr3DT are each other's): for a
    part ending in DT, the tracks of its base part; else the tracks of the part plus DT."""
    p = norm(part)
    out = []
    for n in names:
        nn = norm(str(n).rsplit("/", 1)[-1].rsplit(".", 1)[0])
        if p.endswith("dt") and len(p) > 2:
            if re.search(re.escape(p[:-2]) + r"(?!\d)(?!dt)", nn):
                out.append(n)
        elif re.search(re.escape(p) + r"dt", nn):
            out.append(n)
    return out


LAG_FLAG = 48                                    # samples (1 ms): a card's re-estimated lag this far off is flagged


def c2_amend_declaration():
    """`phase_board_realamp_c2_amend`'s code-built body: the C2 review's binding amendments 1 and 2 and the non-binding
    notes taken (the ledger holds it; a test holds them equal). Public-safe."""
    d = {"declared": "2026-12-05, after the C2 code review (PASS WITH AMENDMENTS); code and tests only, zero renders",
         "after": KEY_C2, "review": "handover 2026-12-05/c2-code-review.md: 2 binding amendments, all applied",
         "decisions": {"clean_only": "the clean row runs now; crunch is BRDA-none until brdp-1 calls it (the "
                                     "orchestrator, 2026-12-05)",
                       "split": "brd-split's search is wired after B1 merges",
                       "song_calls": "the Song's technical calls accepted",
                       "tiers": "the user said yes to sets 4 and 5 (--tier set45); the released bands stay out"},
         "render_path": {"key": KEY_RENDER_PATH, "form": {"path": "x or original", "from": "the X check's sealed "
                                                          "outcome (phase_board_x_parity) or the user's named path"},
                         "gate": "model, search and render refuse unless origin/board holds the decision and every "
                                 "renderer they open reports that path (a renderer with no render_path is the "
                                 "original plugin's); the check runs when the renderer is opened, before its first "
                                 "render",
                         "records": "each card records its renderer's path; brd-model's renders run under the same "
                                    "gate (`model-render`, product_path's render unchanged) and write render_path.json, "
                                    "which models.json carries; each search record carries the decided path the gate "
                                    "enforced"},
         "band_report": "reporting only, per class row that runs: each band's songs and share, the row without the "
                        "largest band, the row clustered by band, the power at the band count beside the power at the "
                        "song count; on BRDA-above or BRDA-below the cell text and the board line say whether the "
                        "band-clustered row agrees ('heard above by song; by band not known (the largest band 6 of "
                        "20)'); the deciding rule stays by song",
         "non_binding_taken": ["the double-take note on both songs' scope cards and a beside group 'double of the "
                               "part in the backing'",
                               f"each card's lag re-estimated beside (estimate_lag on its own render, hinted by the "
                               f"stored lag; flagged beyond {LAG_FLAG} samples); zero extra renders",
                               "a CPU smoke check of every pinned C′ fold on one stored stem (fold-smoke: finite, "
                               "loudness, activity), and each rebuild's loudness and activity beside",
                               "do_model holds a render slot (machine_check) before brd-model's renders",
                               "the backing's source tracks are pinned through the stored backing's sha256 (the build "
                               "hashes the DI and the amp tracks)"],
         "not_taken": {"move_tally_amp": "the tally reads brd-model's amp; the search runs on brd-model's amp (the start's "
                                         "select)",
                       "lead_inc_lag": "re-checked before the crunch row ever runs"}}
    return json.loads(json.dumps(d, ensure_ascii=False))


def c2_declaration():
    """`phase_board_realamp_c2`'s code-built body (the ledger holds it; a test holds them equal). Public-safe: no
    title, band, session or path."""
    d = {"declared": "2026-12-05 (C2: code and tests only; nothing intaken, built, separated, searched, rendered or "
                     "heard); zero renders, zero separations, zero downloads",
         "after": B.KEY_REALAMP_CENSUS, "plan": B.NEXT_PLAN,
         "gate": {"board_entry": "brd-rebuild's clean real row and brd-split's crunch real row, read brda-1: the first "
                                 "real-song read without the rebuilt-DI circle",
                  "product_change": "if heard above, clean real songs route to rebuild-then-search (the user's scope "
                                    "call)",
                  "cheapest": "code only now; runs wait for the X render merge and the user's answers on extra tiers",
                  "next": "the review, then intake, build and the scope page; then the entries, the page and the read",
                  "end_to_end": "by ear, each preset through the true DI in the real backing, against the real amp "
                                "track in the same backing"},
         "keys": {"this": KEY_C2, "declared_for_later": list(C2_KEYS[1:]), "read_from": B.BOARD_REF,
                  "new_in_c2": [KEY_MODELS, KEY_ENTRY, KEY_STOP]},
         "tiers": {"default": list(DEFAULT_TIERS),
                   "flags": {"--tier set45": "adds sets 4 and 5's kept parts",
                             "--allow-released": "ignores the 2026-10-28 release rule (cc_pool.refuse_test)"},
                   "rule": "the flags wait on the user's yes; intake.json records the tiers and the flag"},
         "folds": "per song the leak-free C′ fold, fold 2 where it is leak-free (`chosen_fold`); folds 1 and 3 through "
                  "board_rebuild.pinned_net (NETS_REAL, re-EQ none); the fold-2-only row beside",
         "song": SONG_RULE, "card": CARD_RULE, "read": READ_RULE,
         "scope": {"answers": [t for _, t in SCOPE_ANSWERS],
                   "rule": "Song-only cards in the regular layout; only Keep stays in; the set is sealed with the "
                           "verdicts (phase_board_realamp_scope)"},
         "entries": "the song file only: the X-LANCE stem (`product_path separate`), brd-model by the product path "
                    "(answers, render, pick), then brd-rebuild (clean) through the song's C′ fold, its carrier checked "
                    "by the board's carrier rule (a failing carrier or start falls back to brd-model's preset and plays "
                    "on one letter), searched as brd-rebuild (board_search_run.stage, the J0 judge on the carrier "
                    "against the stem blanked outside half A, lag 0, START_TOL, 200/16/48); brd-split (crunch) by "
                    "unit B1's search once wired",
         "stops": {"code": STOP_CODE, "reasons": list(STOP_REASONS),
                   "faults": "a failed build check, misaligned or broken audio, a leak, a crash, the disk guard; "
                             "counts are reported, never a stop"},
         "seed": REALAMP_SEED, "exposure_db": EXPOSURE_DB, "mix_lufs": MIX_LUFS,
         "tally": {"eq_limit_db": EQ_LIMIT_DB, "input_move_db": INPUT_MOVE_DB},
         "render_path": B.RENDER_PATH_RULE["guard"],
         "public": "intake.json, the build, the scope page and its verdicts, the entries and the read stay under "
                   "<data>/board-realamp/ and the board's reads; the ledger gets sha256s and counts only"}
    return json.loads(json.dumps(d, ensure_ascii=False))
