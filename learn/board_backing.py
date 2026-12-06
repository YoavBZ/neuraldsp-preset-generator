"""The backing builder (unit A1 of the next tracks; T-A, brdr-4, and T-B, brdp-1's reused DIs): a self-built song's
backing and its placement on a session and window other than the DI's stored lender (ledger `board`
`phase_board_rebuild_page4`, `phase_board_split`; the next-tracks plan, T-A "Backing sessions" and "The mix", and its
review's amendment 5).

Two ways to a song's parts, one placement (`board_build.place_mix`, the path every candidate takes):
- **stored** (a recipe session, a window D_CC holds, e.g. Forkupines' sections no page has used): a donor unit whose
  stored lender is that window: `board_build.ladder_parts`, its stored ladder build at exposure -3 with its ladder
  check, unchanged (`stored_parts`). D_CC's rendered targets and other guitars are no longer kept, so a recipe window
  is reached through a stored build only;
- **new session** (a multitrack D_CC never held): the session's tracks less every vocal, guitar, click or talkback
  track (`backing_names`), at a window that passes the window rule, assembled as the ladder assembles a backing
  (`preset_ladder.assemble`, the pans seeded by the unit), the gains at exposure -3 by `preset_ladder.ladder_gains`
  with the DI's former unit's lender draw (leak and loudness), the unit's layout and the lender's mastering draw
  (`new_session_parts`; the review's non-binding note: "the DI's former unit is the natural choice", taken). The mix
  code is the ladder's own: on a recipe session it rebuilds a stored unit's build sha256 for sha256 (`recipe_check`:
  the noG mid, the backing, the gains and the pans; a lend whose other guitars were rendered is not checkable).

The session rule (`session_refusal`): a backing session qualifies when its band is in no K3 fold (fold 2 leak-free:
`board_rebuild3.leak_row`'s band match), it is not S5's or S7's band, not on a sealed list, not catalogue metal, not
Silent Waves or Drowning, its tracks share one timeline (one sample rate and length), and it has WINDOWS_NEED windows of
10 s, starts at least WINDOW_GAP_S apart, with the backing active on both halves (`board_realamp.di_active`'s rule on
the backing's 100-ms frames, `board.ACTIVE`). The backing holds no vocal and no guitar (the stored lender mixes' rule).
One scope card a new session (a 10-s backing clip): Keep; Drop: a guitar or voice is heard; Drop: broken.

The song (2 renders: the truth through its DI; `build_song`): the true preset rendered through the DI by
`board.render_preset`, levelled to the place's target loudness, placed and mixed at the place's gains and mastered as
the place says (`preset_ladder.place`, `mixdown`, `master`: the assembling path); the backing written, read back and
the song replayed by `board_build.place_mix` from the stored parts: equal mid sha256 or a stop (the first check). The
guitar-to-rest ratio on the mid is printed.

No numpy at import. Tested in tests/test_board_backing.py (made-up sessions; the recipe check on a stub recipe).
"""

from __future__ import annotations

import json
import pathlib
import time

from learn import board as B  # noqa: E402  (stdlib at import)

S5_S7_BANDS = ("Hazael", "The Travelling Band")     # S5's and S7's bands: fold 2 saw S7; S5 is the clean pages' other
WINDOWS_NEED = 6                                    # six songs a session
WINDOW_S = 10.0                                     # `board.SONG_SECONDS`
WINDOW_GAP_S = 20.0                                 # window starts at least this apart (a technical call: start to start)
HOP_S = 0.5                                         # candidate starts on the board's excerpt hop
FRAME_S = 0.1
EXPOSURE = "-3"                                     # `board.LADDER_EXPOSURE`: the target 3 dB under everything else
MODES = ("stored", "section", "new-session")
SCOPE_ANSWERS = (("keep", "Keep"), ("heard", "Drop: a guitar or voice is heard"), ("broken", "Drop: broken"))
SESSION_RULE = {
    "k3": "the session's band is in no K3 fold (D0's k3.json; board_rebuild3's band match): fold 2 is leak-free",
    "bands": "not S5's or S7's band (S5_S7_BANDS)",
    "sealed": "not on a sealed list (V-real, the reserve, NS, R1, ladder-ear sitting 2, the route-3 fresh draw)",
    "metal": "not catalogue metal", "out": "not Silent Waves or Drowning",
    "timeline": "its tracks share one timeline: one sample rate and one length",
    "windows": f"{WINDOWS_NEED} windows of {WINDOW_S:g} s, starts at least {WINDOW_GAP_S:g} s apart, the backing active "
               f"on both halves (each half's 100-ms frames within 25 dB of the window's loudest at least {B.ACTIVE:g} "
               "of the time, the loudest over -60 dBFS: board_realamp.di_active's rule on the backing)",
    "backing": "the session's tracks less every vocal, guitar, click or talkback track by name "
               "(data_cleaning.track_class, pretrain_set.is_vocal_name, verify_tracks.NON_MUSICAL); the scope card "
               "is the ear's check (Keep; Drop: a guitar or voice is heard; Drop: broken)",
}


# --- the backing's tracks (pure) -------------------------------------------------------------------------------------------

def track_kind(name):
    """(Pure.) "vocal", "guitar", "click" or None (a backing track) from a track's file name."""
    from learn import data_cleaning as DC
    from learn import pretrain_set as PS
    from learn import verify_tracks as V

    base = str(name).replace("\\", "/").rsplit("/", 1)[-1]
    if V.NON_MUSICAL.search(base):
        return "click"
    c = DC.track_class(base)
    if c == "vocal" or PS.is_vocal_name(base):
        return "vocal"
    if c == "guitar":
        return "guitar"
    return None


def backing_names(names):
    """(Pure.) A session's backing tracks: every audio track less the vocal, guitar, click and talkback tracks. names:
    the session's track file names. -> (kept in order, {kind: [dropped]})."""
    kept, dropped = [], {"vocal": [], "guitar": [], "click": []}
    for n in names:
        k = track_kind(n)
        (dropped[k] if k else kept).append(n)
    return kept, dropped


def backing_name_problems(names):
    """(Pure.) The names that may not enter a backing (A1's accept: no vocal or guitar track name enters one)."""
    return [n for n in names if track_kind(n) is not None]


def timeline_refusal(infos):
    """(Pure.) Why a session's tracks do not share one timeline, or None. infos: [{"name", "sr", "frames"}]."""
    if not infos:
        return "no audio track"
    srs = {i["sr"] for i in infos}
    if len(srs) != 1:
        return f"more than one sample rate ({sorted(srs)})"
    lens = {i["frames"] for i in infos}
    if len(lens) != 1:
        return f"the tracks differ in length ({min(lens)} to {max(lens)} frames)"
    return None


# --- the window rule (numpy on frames) -----------------------------------------------------------------------------------------

def frame_db(y, sr):
    """(numpy.) A mono signal's 100-ms frame power in dB."""
    import numpy as np

    y = np.asarray(y, np.float64)
    fr = int(round(FRAME_S * sr))
    n = len(y) // fr
    p = np.mean(y[:n * fr].reshape(n, fr) ** 2, axis=1) if n else np.zeros(0)
    return 10.0 * np.log10(p + 1e-12)


def active_starts(db):
    """(numpy.) Every candidate start (s, on HOP_S) whose 10-s window of the backing passes the activity rule on both
    halves (`board_realamp.di_active`)."""
    from learn import board_realamp as RA

    per, hop = int(round(WINDOW_S / FRAME_S)), int(round(HOP_S / FRAME_S))
    return [round(s * FRAME_S, 3) for s in range(0, max(0, len(db) - per + 1), hop) if RA.di_active(db[s:s + per])]


def pick_windows(starts, need=WINDOWS_NEED, gap_s=WINDOW_GAP_S):
    """(Pure.) The windows taken from the passing starts: earliest first, each at least `gap_s` after the last taken,
    at most `need`. -> [start s]."""
    out = []
    for s in sorted(starts):
        if not out or s - out[-1] >= gap_s - 1e-9:
            out.append(s)
            if len(out) == need:
                break
    return out


# --- the session rule (pure) -------------------------------------------------------------------------------------------------

def band_in_k3(band, session, k3):
    """(Pure.) The K3 band a session or band name matches (`board_rebuild3._band_of_session`), or None."""
    from learn import board_rebuild3 as R3

    fo = k3["fold_of_band"]
    if band in fo:
        return band
    return R3._band_of_session(str(session or ""), k3) or (R3._band_of_session(str(band or ""), k3) if band else None)


def session_refusal(meta, k3, need=WINDOWS_NEED):
    """(Pure.) Why a backing session does not qualify (SESSION_RULE), or None. meta: {"session", "band", "sealed"
    (bool), "metal" (bool), "timeline" (timeline_refusal's), "windows" ([start s]), "backing" ([names])}."""
    from learn import board_screen as SC

    band = meta.get("band")
    k = band_in_k3(band, meta.get("session"), k3)
    if k is not None:
        return f"its band is K3's ({k}, fold {k3['fold_of_band'][k]})"
    if band in S5_S7_BANDS:
        return "S5's or S7's band"
    if meta.get("sealed"):
        return "on a sealed list"
    if meta.get("metal") is not False:
        return "catalogue metal (or unknown)"
    if SC.out_band({"band": band, "cluster": str(meta.get("session") or "")}):
        return "Silent Waves or Drowning"
    if meta.get("timeline"):
        return f"not one timeline: {meta['timeline']}"
    if not meta.get("backing"):
        return "no backing track"
    bad = backing_name_problems(meta.get("backing") or [])
    if bad:
        return f"a vocal or guitar track in the backing: {bad[:3]}"
    if len(meta.get("windows") or []) < need:
        return f"{len(meta.get('windows') or [])} windows, under {need}"
    return None


TRIM_RULE = {
    "when": "a session whose tracks share one sample rate and differ only in length (an opt-in of a page: brdd-1's "
            "phase_board_dyn_page_trim; brdr-4 keeps the one-timeline rule unchanged)",
    "trim": "every kept backing track read from sample 0 up to the shortest kept backing track's length (the tracks the "
            "backing reads; the vocal, guitar and click tracks are never read); no one-shot track is left out",
    "windows": "the windows are taken inside the trimmed span only",
    "check": "no envelope alignment check (the orchestrator's option A, 2026-12-06): the scope card is the check (Drop: "
             "broken), as with the stored sessions, whose tracks also differ in length and whose builds are trusted; an "
             "onset-envelope check was measured and could not separate a shifted track from the stored sessions' own "
             "spread (11 to 91 ms)",
}


def length_only(infos):
    """(Pure.) The tracks share one sample rate and differ only in length."""
    return bool(infos) and len({i["sr"] for i in infos}) == 1 and len({i["frames"] for i in infos}) > 1


def session_meta(session_dir, band, sealed, metal, k3=None, need=WINDOWS_NEED, trim=False):
    """A new session's record (reads the files, zero renders): its tracks, the backing's names and the dropped ones,
    the timeline check, the passing starts and the windows taken, and (with k3) the rule's verdict. trim (TRIM_RULE, a
    page's opt-in; off by default): a session differing only in length is read to its shortest kept track's length."""
    import numpy as np
    import soundfile as sf

    from learn import pretrain_set as PS

    sd = pathlib.Path(session_dir)
    names = sorted(p.name for p in sd.iterdir() if p.suffix.lower() in (".wav", ".flac", ".aif", ".aiff"))
    infos = [{"name": n, "sr": sf.info(str(sd / n)).samplerate, "frames": sf.info(str(sd / n)).frames} for n in names]
    kept, dropped = backing_names(names)
    meta = {"session": sd.name, "band": band, "sealed": bool(sealed), "metal": metal, "tracks": len(names),
            "backing": kept, "dropped": dropped, "timeline": timeline_refusal(infos), "starts": [], "windows": []}
    frames = infos[0]["frames"] if infos else 0
    if trim and meta["timeline"] is not None and length_only(infos) and kept:
        frames = min(i["frames"] for i in infos if i["name"] in kept)
        meta["trim"] = {"rule": "TRIM_RULE", "to_frames": frames,
                        "lengths": {i["name"]: i["frames"] for i in infos if i["name"] in kept},
                        "timeline_before": meta["timeline"]}
        meta["timeline"] = None
    if meta["timeline"] is None and kept:
        sr = infos[0]["sr"]
        mono = np.zeros(frames)
        for n in kept:
            x, _ = sf.read(str(sd / n), dtype="float64", always_2d=True, frames=frames)
            mono += x.mean(axis=1)
        db = frame_db(mono, sr)
        meta["starts"] = active_starts(db)
        meta["windows"] = pick_windows(meta["starts"], need)
        meta["sr"] = sr
    meta["sr_board"] = PS.SR
    if k3 is not None:
        meta["refusal"] = session_refusal(meta, k3, need)
    return meta


# --- the parts ------------------------------------------------------------------------------------------------------------------

class Recipe:
    """D_CC's kept examples and the context that finds each section's session stems (loaded once a process;
    `board_build.Recipe`'s, with the stem variant chosen). D_CC's rendered targets and other guitars are not kept
    (the 2026-11-23 cleanup), so a recipe session's window is reached through a donor's stored build only."""

    def __init__(self):
        import argparse

        from learn import cc_build as CB
        from learn import pipeline_fix as P

        e = P.require("phase_dfix")
        _, self.kept, _, self.split, _ = P.recipe_inputs(pin=e.get("phase_3_doubles"))
        self.ctx = CB.ctx_for(argparse.Namespace(out=None, smoke=False))
        self.cache = {}

    def tracks(self, i, vocals=False):
        """Example i's backing tracks (`trusted_data.backing_tracks`: the stem variant `vocals` names, then its amp
        tracks), from the session's own files. -> (loaded tracks, guitar amp track names)."""
        import pathlib as PL

        from learn import pretrain_set as PS
        from learn import sep_s0 as S0
        from learn import trusted_data as T

        x = self.kept[i]
        names = T.backing_tracks(x, vocals)
        sec = self.ctx.sections[x["section"]]
        key = (x["section"], tuple(names))
        if key not in self.cache:
            self.cache.clear()
            sess = PL.Path(self.ctx.inv[sec["di"]]["session_dir"])
            self.cache[key] = [(t, *S0.load_track(sess / t, sec["start_s"], PS.SR)) for t in names]
        return self.cache[key], {a["track"] for a in x.get("amp_tracks") or []}


def vocals_of(x):
    """(Pure.) Whether a lender example's backing carries its drawn vocals (`lender_mix`'s rule)."""
    return bool(x["draw"]["vocals_drawn"] and x["stems"]["v"] != x["stems"]["n"])


def mix_parts(amp, target_lufs, others, tracks, guitar_amps, layout, unit, draw, master_example, n, tag=EXPOSURE):
    """(numpy.) `preset_ladder.lender_mix`'s computation on given parts: the amp track levelled to `target_lufs`, the
    stereo assembly (`assemble`, the backing pans seeded by `unit`), the gains on the mid (`ladder_gains` at `tag` with
    `draw`), the noG mix mastered by `master_example`'s draw. -> (parts, {"gb", "ga", "guitar_level"}, mastered, noG
    mastered mixdown dict)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    gtr, g_lvl = P.dfix_level(np.asarray(amp, np.float64)[:n], float(target_lufs), SA.lufs)
    if len(gtr) != n:
        raise SystemExit(f"{unit}: the amp track has {len(gtr)} samples against the window's {n}")
    parts = L.assemble(gtr, others, tracks, guitar_amps, layout, L.backing_rng(unit), n)
    rest = L.mid(parts["o"]) + L.mid(parts["a"]) + L.mid(parts["s"])
    gb, ga = L.ladder_gains(float(SA.lufs(L.mid(parts["t"]))), float(SA.lufs(rest)), draw, tag)
    mastered = DS.master_draw(master_example)[0]
    m = L.master(L.mixdown(parts, gb, ga, with_others=False), mastered, DS.master_draw(master_example)[1], PS.SR)
    return parts, {"gb": gb, "ga": ga, "guitar_level": g_lvl}, mastered, m


def _place(s, n, layout, gains, target_lufs, mastered, master_example, pans, mode, lender):
    from learn import pretrain_set as PS

    return {"tag": s["tag"], "n": n, "sr": PS.SR, "exposure": B.LADDER_EXPOSURE, "layout": layout,
            "gains_db": {"gb": float(gains["gb"]), "ga": float(gains["ga"])}, "target_lufs": float(target_lufs),
            "mastered": bool(mastered), "master_example": master_example, "lender": lender, "pans": pans,
            "vocals": False, "mode": mode}


def checkable(ld, recipe):
    """(Pure on the kept example.) Can the recipe check rebuild this stored lend? Its lender example has no drawn
    vocals and no rendered other guitars (their render is not kept; they are in the stored gains' 'rest')."""
    x = recipe.kept[ld["lend"]]
    return not vocals_of(x) and not x.get("others")


def recipe_check(s, ru, ld, recipe):
    """A1's accept on a recipe session (zero renders): the new-session mix code (`mix_parts`: assemble, the gains at
    exposure -3, mixdown, master) on a stored unit's own lend (its amp track at the stored target loudness, the lend's
    stems and other-guitar amp tracks, layout, draw and mastering) equals `board_build.ladder_parts` (the stored build,
    its ladder check passed) sha256 for sha256: the noG mid, the backing, the gains and the pans. Only a `checkable`
    lend. -> {"equal", ...}; a difference raises."""
    import hashlib

    import numpy as np

    from learn import board_build as BB
    from learn import pipeline_fix as P
    from learn import song_aug as SA

    if not checkable(ld, recipe):
        raise SystemExit(f"{s['tag']}: its lend has drawn vocals or rendered other guitars: not checkable")
    p0, b0, _, _ = BB.ladder_parts(s, ru, ld, _bb_recipe(recipe))
    prt = ru["prt"]
    amp = np.asarray(P.real_amp_track(prt["sd"], prt["track"], prt["start_s"]), np.float64)
    n = int(p0["n"])
    tracks, gamps = recipe.tracks(ld["lend"], vocals=False)
    tl = float(SA.lufs(amp)) + float(p0["ladder_check"]["amp_track_guitar_level_db"])
    parts, gains, _, m = mix_parts(amp, tl, np.zeros(n), tracks, gamps, ld["layout"], s["unit"],
                                   recipe.kept[ld["lend"]]["draw"], ld["lend"], n)
    b1 = np.stack([parts["s"][0], parts["s"][1]], 1).astype(np.float64)

    def sha(a):
        return hashlib.sha256(np.ascontiguousarray(np.asarray(a, np.float64)).tobytes()).hexdigest()
    rec = {"tag": s["tag"], "unit": s["unit"], "mid_stored": p0["ladder_check"]["build_mid_sha256"],
           "mid_rebuilt": BB.mid_sha(m), "backing_stored": sha(b0), "backing_rebuilt": sha(b1),
           "gains_stored": p0["gains_db"], "gains_rebuilt": {"gb": gains["gb"], "ga": gains["ga"]},
           "pans_equal": p0["pans"] == parts["pans"]}
    rec["equal"] = (rec["mid_stored"] == rec["mid_rebuilt"] and rec["backing_stored"] == rec["backing_rebuilt"]
                    and rec["gains_stored"] == rec["gains_rebuilt"] and rec["pans_equal"])
    if not rec["equal"]:
        raise SystemExit(f"{s['tag']}: THE RECIPE CHECK FAILED (the mix code is not the stored build's): {rec}")
    return rec


def _bb_recipe(recipe):
    """`board_build.Recipe`'s view of this Recipe (the same kept examples and context, no second load)."""
    from learn import board_build as BB

    r = BB.Recipe.__new__(BB.Recipe)
    r.kept, r.ctx, r.cache = recipe.kept, recipe.ctx, {}
    return r


def stored_parts(s, ru, ld, recipe):
    """A song's parts from a donor unit's stored ladder build (`board_build.ladder_parts`, its ladder check). ->
    (place, backing [n, 2])."""
    from learn import board_build as BB

    place, backing, _, _ = BB.ladder_parts(s, ru, ld, _bb_recipe(recipe))
    place["mode"] = "stored"
    return place, backing


def donor_of(ru, ld, recipe):
    """The DI's former unit as the donor of a new session's mix: its amp track, its lender example's draw and mastering,
    its stored layout and its stored build's target loudness (zero renders). -> donor dict."""
    import numpy as np

    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import song_aug as SA

    build = json.loads(L.build_path(B.LADDER_EXPOSURE, ru).read_text())
    prt = ru["prt"]
    amp = np.asarray(P.real_amp_track(prt["sd"], prt["track"], prt["start_s"]), np.float64)
    return {"unit": ru["unit"], "amp": amp, "draw": recipe.kept[ld["lend"]]["draw"], "master_example": ld["lend"],
            "layout": ld["layout"], "target_lufs": float(SA.lufs(amp)) + float(build["gains_db"]["guitar_level"])}


def new_session_parts(s, donor, session_dir, names, start_s):
    """A song's parts on a new session's window (zero renders): the backing tracks `names` loaded at `start_s`
    (`sep_s0.load_track`), no other guitar; the donor's amp track at its stored target loudness for the gains
    (`mix_parts`, exposure -3, the donor's lender draw, layout and mastering). -> (place, backing [n, 2], noG mid)."""
    import numpy as np

    from learn import board_build as BB
    from learn import pretrain_set as PS
    from learn import sep_s0 as S0

    bad = backing_name_problems(names)
    if bad:
        raise SystemExit(f"{s['tag']}: a vocal or guitar track in the backing: {bad[:3]}")
    sd = pathlib.Path(session_dir)
    tracks = [(n_, *S0.load_track(sd / n_, start_s, PS.SR)) for n_ in names]
    n = min(len(donor["amp"]), min(len(x) for _, x, _ in tracks))
    parts, gains, mastered, m = mix_parts(donor["amp"], donor["target_lufs"], np.zeros(n), tracks, set(),
                                          donor["layout"], s["unit"], donor["draw"], donor["master_example"], n)
    lender = {"session": sd.name, "start_s": float(start_s), "donor_unit": donor["unit"]}
    place = _place(s, n, donor["layout"], gains, donor["target_lufs"], mastered, donor["master_example"],
                   parts["pans"], "new-session", lender)
    place["names"] = list(names)
    return place, np.stack([parts["s"][0], parts["s"][1]], 1).astype(np.float64), BB.mid_sha(m)


# --- the song (2 renders) ----------------------------------------------------------------------------------------------------

def assembled_song(g, place, backing):
    """(numpy.) The song by the assembling path (not `place_mix`): the guitar levelled to the place's target loudness,
    placed by the layout, mixed with the backing at the place's gains (no other guitar) and mastered by the place's
    master example. -> (the mastered mixdown dict, the levelled guitar)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import song_aug as SA

    n = int(place["n"])
    gtr, _ = P.dfix_level(np.asarray(g, np.float64)[:n], place["target_lufs"], SA.lufs)
    tL, tR = np.zeros(n), np.zeros(n)
    for p in place["layout"]["target"]:
        a, b = L.place(gtr, p)
        tL, tR = tL + a, tR + b
    z = (np.zeros(n), np.zeros(n))
    bk = np.asarray(backing, np.float64)
    m = L.mixdown({"t": (tL, tR), "o": z, "a": z, "s": (bk[:n, 0], bk[:n, 1])}, place["gains_db"]["gb"],
                  place["gains_db"]["ga"], with_others=False)
    return L.master(m, place["mastered"], DS.master_draw(place["master_example"])[1], place["sr"]), gtr


def build_song(s, place, backing, lab, di32, root, render=None):
    """One drawn song on built parts (2 renders): the truth (the true preset through the DI, `board.render_preset`),
    the song by the assembling path, the backing written and read back, the first check (`place_mix` replays the
    song's mid exactly), the files and place.json (written last: the resume marker). lab: the true preset's label
    ({"select", "settings", "sha", "output_key"}); `render` (tests): render_preset's stand-in. -> place.json's body."""
    import numpy as np
    import soundfile as sf

    from learn import audibility_measure as AM
    from learn import board_build as BB
    from learn import ear_vreal as E
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    g, pre = (render or B.render_preset)(di32, B.preset_doc(lab["select"], lab["settings"]))
    if not np.isfinite(g).all() or not np.any(g):
        raise SystemExit(f"{s['tag']}: the truth render is not finite or is silent")
    song_m, _ = assembled_song(g, place, backing)
    sd, td = B.song_dir(s["tag"], root), B.truth_dir(s["tag"], root)
    sd.mkdir(parents=True, exist_ok=True)
    td.mkdir(parents=True, exist_ok=True)
    np.save(sd / B.SONG_FILES["backing"], np.asarray(backing, np.float64))
    rm, _ = BB.place_mix(g, place, np.load(sd / B.SONG_FILES["backing"]))
    want = BB.mid_sha(song_m)
    why = BB.replay_refusal(want, BB.mid_sha(rm))
    place = {**place, "amp": s["amp"], "cls": s["cls"], "select": lab["select"],
             "replay": {"song_mid_sha256": want, "replay_mid_sha256": BB.mid_sha(rm), "equal": why is None, "why": why}}
    if why:
        raise SystemExit(f"{s['tag']}: THE FIRST CHECK FAILED ({why}): stop, to the orchestrator (no song written)")
    song = np.stack([song_m["L"], song_m["R"]], 1).astype(np.float32)
    sf.write(str(sd / B.SONG_FILES["song"]), song, PS.SR, subtype="FLOAT")
    np.save(sd / B.SONG_FILES["ref"], np.asarray((song_m["L"] + song_m["R"]) / 2, np.float32))
    (td / B.TRUTH_FILES["preset"]).write_text(json.dumps(
        {**B.preset_doc(lab["select"], lab["settings"]), "amp": s["amp"], "cls": s["cls"],
         "label": {k: s["label"][k] for k in ("unit", "amp", "source", "key", "sha")}}, indent=1, sort_keys=True) + "\n")
    np.save(td / B.TRUTH_FILES["di"], np.asarray(di32, np.float32))
    np.save(td / B.TRUTH_FILES["guitar"], np.asarray(g, np.float32))
    files = {f"songs/{k}": B.file_sha(sd / B.SONG_FILES[k]) for k in ("song", "ref", "backing")}
    files.update({f"truth/{k}": B.file_sha(td / B.TRUTH_FILES[k]) for k in ("preset", "di", "guitar")})
    mid = (song_m["L"] + song_m["R"]) / 2
    place.update({"files": files, "truth_render_sha256": AM.audio_sha(g), "truth_activity": E.activity(g),
                  "song_mid_lufs": float(SA.lufs(mid)),
                  "target_to_rest_db": guitar_to_rest(song_m), "truth_preroll_s": pre, "renders": 2,
                  "render_path": B.RENDER_PATH, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    (sd / B.SONG_FILES["place"]).write_text(json.dumps(place, indent=1, default=float) + "\n")
    return place


def guitar_to_rest(song_m):
    """(numpy.) The guitar against everything else on the mastered mid, in dB (exposure -3 puts it near -3)."""
    from learn import song_aug as SA

    mid = (song_m["L"] + song_m["R"]) / 2
    return float(SA.lufs(song_m["target"]) - SA.lufs(mid - song_m["target"]))


# --- the scope cards (zero renders) -----------------------------------------------------------------------------------------

def scope_intro(count):
    from learn import board_page as P

    return ('<h1>Keep or drop: the backings</h1>\n<p class="intro">'
            f"{count} backings of about 10 seconds, looping. Each should hold drums, bass and other instruments, and "
            "<b>no guitar and no voice</b>. <b>Keep</b> it if so. Otherwise tap the reason: <b>a guitar or voice is "
            "heard</b> (any guitar or any voice, even faint), or <b>broken</b> (glitches, clicks, silence or "
            "distortion that is not the music). Only Keep stays in. Tap Song, or press R; Space stops. All clips are "
            f"set to the same loudness. <b>Headphones, please.</b> {P.SAVE_LINE}</p>\n{P.device_html()}\n"
            '<p class="intro" id="loader"></p>')


def write_scope(pdir, clips, seed):
    """The scope page (zero renders): one card a session, its 10-s backing clip ({session id: mono clip}), the
    regular layout, the answers SCOPE_ANSWERS; the order seeded. Session names never reach the page. -> key body."""
    import random

    import numpy as np

    from learn import board_page as P

    order = sorted(clips)
    random.Random(f"{seed}|backing-scope").shuffle(order)
    items, audio, levels = [], {}, {}
    for n, sid in enumerate(order, 1):
        lev, info, lufs, _ = P.level_group({"ref": np.asarray(clips[sid], np.float64)})
        if lufs["ref"] is None:
            raise SystemExit(f"backing {n}: no loudness to level: stop")
        it = {"id": f"k{n}", "n": n, "tag": sid}
        items.append(it)
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        audio[f"{it['id']}-ref"] = lev["ref"]
    got = P.write_pages(pathlib.Path(pdir), scope_intro(len(items)), P.scope_cards_html(items, SCOPE_ANSWERS), items,
                        audio, P.scope_js(), "Keep Or Drop: Backings",
                        {w for w in set(P.LEAK_WORDS) | set(clips) if len(w) > 2}, ladder=False)   # leak_words' rule
    return {"build": got["build"], "seed": seed, "items": items, "levels": levels,
            "answers": [v for v, _ in SCOPE_ANSWERS], "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def scope_verdicts(key, answers):
    """(Pure.) The scope page's verdicts: every card answered, Keep or a drop. -> {"verdicts", "keep", "drop"}."""
    from learn import board_page as P

    got = P.scope_verdicts(answers, key["items"], SCOPE_ANSWERS)
    return {"verdicts": dict(sorted(got.items())), "keep": sorted(t for t, v in got.items() if v == P.KEEP),
            "drop": sorted(t for t, v in got.items() if v != P.KEEP)}
