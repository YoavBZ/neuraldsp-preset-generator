"""The board's build, self-built songs only (U2 of `docs/board-plan.md`; ledger `board`): each drawn unit's true DI
through its true preset, placed in its stored lender's backing, mastered, written as the song an entry receives.

    $MAIN -m learn.board_build ladder-check                 # zero renders: every drawn unit's stored mix rebuilt exactly
    $MAIN -u -m learn.board_build build-built --shard k/3   # k = 0, 1, 2: 2 renders a song (the truth), then the mix
    $MAIN -m learn.board_build draft                        # board.json in draft: the built songs (real ones pending)
    $MAIN -m learn.board_build stage-real                   # T3, zero renders: each LOUDAR output -> carrier, place.json
    $MAIN -m learn.board_build build-real                   # T3, zero renders: the kept real cards -> songs/<tag>/

**T3, the real songs (board version 2).** `stage-real`: each staged candidate and recipe with LOUDAR's output
(real-v2/<tag>/<cand>/<recipe>/, `learn/board_loudar.py`) is checked against its source.json and loudar.json, levelled as
every DI is (`song_bank.measure`, the built songs' DI form, 492,000 samples) and checked (`board.carrier_refusal`:
finite, the length, both halves active, placed within 2 ms of its input by `scratch_codec.envelope_lag_ms`); a pass
writes carrier.npy; place.json (`board.MODEL_SCHEMAS["real_place"]`: the guitar's LUFS a render is brought to, the
recipe, the check's numbers, LOUDAR's run, the Moises numbers, the mono fold's loss, every file's sha256) is written
last either way. A failing carrier drops only that candidate, reported with its numbers; a song with none passing is
reported and stays off the real scope page; only a code error stops (amendment 7). `build-real`: each song kept in
board/real-v2.json (`board_real final`) gets its kept candidate's ref.npy, stem.npy, backing.npy, carrier.npy and
place.json copied into songs/<tag>/ (new files only, each sha256 checked), for `board add-songs`.

A song is built from draw.json (its sha256 must be `phase_board_draw`'s on origin/board):
- **The mix's parts: the unit's own stored ladder mix (`xlnoG@-3`'s build).** `preset_ladder.lender_mix` reads each
  lender's target and others renders from D_CC's recipe audio, which the 2026-11-23 cleanup removed. The noG mix never
  plays those renders: it is the target placed in the lender's session stems at the build's gains, mastered by the
  lender's draw. So the parts are rebuilt from what is on disk with lender_mix's own steps (`assemble`, `mixdown`
  without the other guitars, `master`): the session's stems (`Recipe.tracks`, lender_mix's loading rule), the ladder
  build's stored gains and the stored gain that brought the amp track to the lender's level.
- **The ladder check (zero renders, before the truth's renders).** The unit's own amp track through those parts must
  give the stored build: the same pans, mastering and vocal variant, and its noG mid sha256 for sha256
  (`ladder_refusal`). A miss stops, to the orchestrator. The level a song's guitar is brought to is the amp track's
  level there (its loudness plus the stored gain).
- **The truth.** The unit's DI section, levelled as every DI is (`song_bank.measure`), rendered fresh and primed
  through the true preset (`board.render_preset`, 2 renders, the path every candidate takes; the drawn label, its
  stored render's sha256 checked against the draw's), trimmed as the judge renders are, folded to mono.
- **The song.** The truth levelled to the guitar's level and placed by the same steps: the target 3 dB under
  everything else as the ladder's gains set it, no other guitar, mastered.
- **The first check.** The stored parts, read back from disk, replayed on the truth (`place_mix`: `preset_ladder.place`,
  `mixdown`, `master`) give the song's mid, sha256 for sha256. Every candidate is placed the same way; a miss stops
  (lender_mix itself, the plan's fallback, can't run without D_CC's removed audio).
- **Files** (`board.SONG_FILES`, `board.TRUTH_FILES`): songs/<tag>/song.wav (the mastered stereo mix, 10 s, float),
  ref.npy (its mid, the card's Song), backing.npy (the stored backing), place.json (the parts, every file's sha256 and
  the checks; written last, the resume marker); truth/<tag>/preset.json, di.npy, guitar.npy.

No separation and no LOUDAR carrier here (amendments 3 and 5): a self-built song's carrier is its true DI.

`draft` writes board.json in draft (unsealed) from the built songs (kept -> open, spares -> spare). The real songs in
board/real.json (the page side's `board_real write`, U0's schema; missing means no real songs yet) are checked and their
songs/<tag>/source.json written, but they stay pending, outside board.json and the manifest: day one seals the
self-built songs only, and the real songs join at T3 as version 2 (`board add-songs`). A sealed board.json is never
rewritten here (`board seal` seals it).

The pure parts (sharding, the board records, the draft, the replay's refusal) are tested in tests/test_board_build.py
without numpy; the replay's equality with preset_ladder's own steps on synthetic parts runs behind importorskip.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

from learn import board as BD
from learn import carrier_placement as CP

REAL_JSON = "real.json"                # board/real.json: the real songs' records (the page side writes it)
REAL_PENDING_NOTE = ("day one seals the self-built songs only; the real songs stay in real.json, outside the "
                     "manifest, and join at T3 as version 2 with re-chosen excerpts (the orchestrator, 2026-11-29)")
DRAFT_NOTES = {"group_rule": BD.GROUP_RULE_NOTE,
               "carrier": "a self-built song's carrier is its true DI; the real-song carrier is deferred (amendment 5)"}


# --- pure ----------------------------------------------------------------------------------------------------------------

def shard(s):
    k, n = (int(v) for v in s.split("/"))
    if not 0 <= k < n:
        raise argparse.ArgumentTypeError(f"--shard {s}: k in 0..n-1")
    return k, n


def mine(items, k, n, key=lambda x: x["tag"]):
    """(Pure.) Every n-th item from k, in sorted order of `key`."""
    return [x for j, x in enumerate(sorted(items, key=key)) if j % n == k]


def built_record(drawn):
    """(Pure.) One drawn song's board.json record: kept -> open, spare -> spare."""
    return {"tag": drawn["tag"], "kind": "built", "class": drawn["cls"], "span": [0.0, BD.SONG_SECONDS],
            "excerpt": [0.0, BD.SONG_SECONDS], "carrier": BD.CARRIER_TRUE, "seen_by": drawn["seen_by"], "added_in": 1,
            "status": "open" if drawn["role"] == "kept" else "spare"}


def real_songs_of(doc):
    """(Pure.) board/real.json's songs: a list, or {"songs": [...]}; None (no file) is no real songs."""
    if doc is None:
        return []
    songs = doc.get("songs") if isinstance(doc, dict) else doc
    if not isinstance(songs, list):
        raise SystemExit(f"{REAL_JSON} holds no song list")
    bad = [s for s in songs if not isinstance(s, dict) or s.get("kind") != "real"]
    if bad:
        raise SystemExit(f"{REAL_JSON}: {len(bad)} records are not real songs")
    return songs


def draft_doc(draw, real, draw_sha, built_tags):
    """(Pure.) board.json in draft from draw.json's songs. Day one seals the self-built songs only (the orchestrator,
    2026-11-29): the real songs stay pending in real.json (checked valid here, written to no board.json; brd-now's
    runner reads them through `board.with_pending`) and join at T3 as version 2 (`board add-songs`). Every drawn song
    must be built (`built_tags`). Refuses (SystemExit) a board `board.board_problems` finds wrong."""
    missing = sorted(s["tag"] for s in draw["songs"] if s["tag"] not in built_tags)
    if missing:
        raise SystemExit(f"{len(missing)} drawn songs are not built yet ({missing[:3]}): run build-built first")
    songs = [built_record(s) for s in sorted(draw["songs"], key=lambda s: (s["role"] != "kept", s["tag"]))]
    pending = sorted(real_songs_of(real), key=lambda s: s["tag"])
    doc = {"schema": BD.SCHEMAS["board"], "version": 1, "sealed": False,
           "seeds": {"draw": BD.BOARD_SEED, "pages": BD.PAGE_SEED, "sim": BD.SIM_SEED},
           "notes": {**DRAFT_NOTES, "draw_sha256": draw_sha, "group_limits": draw.get("limits"),
                     "real_pending": {"songs": [s["tag"] for s in pending], "why": REAL_PENDING_NOTE},
                     **({"draw_fallback": draw["notes"]["fallback"]} if "fallback" in (draw.get("notes") or {}) else {})},
           "songs": songs}
    bad = BD.board_problems(doc)
    if pending:
        bad += [f"real.json: {w}" for w in BD.board_problems(dict(doc, songs=songs + pending)) if w not in bad]
    if bad:
        raise SystemExit("the draft board is not valid: " + "; ".join(bad[:5]))
    return doc


def source_writes(real, existing):
    """(Pure.) Each real song's songs/<tag>/source.json body from real.json's `sources` ({"path", "sha256"}: the user's
    file, never copied), written once: an existing one must be the same. existing: {tag: body or None}.
    -> ({tag: body to write}, why not or None)."""
    out = {}
    if real is None:
        return out, None
    src = (real.get("sources") if isinstance(real, dict) else None) or {}
    for s in real_songs_of(real):
        t = s["tag"]
        body = src.get(t)
        if not (isinstance(body, dict) and body.get("path") and BD.SHA.match(str(body.get("sha256") or ""))):
            return {}, f"{REAL_JSON} has no source path and sha256 for {t}"
        body = {"path": body["path"], "sha256": body["sha256"]}
        if existing.get(t) is not None:
            if existing[t] != body:
                return {}, f"songs/{t}/source.json differs from {REAL_JSON}'s source: a source is written once"
            continue
        out[t] = body
    return out, None


def _read_or_none(p):
    return json.loads(p.read_text()) if p.exists() else None


def replay_refusal(lender_sha, replay_sha):
    """(Pure.) The first check: the stored parts replayed must give `lender_mix`'s mid exactly. -> why, or None."""
    if lender_sha == replay_sha:
        return None
    return (f"the stored parts' replay gives mid {str(replay_sha)[:12]}, not lender_mix's {str(lender_sha)[:12]}: every "
            "candidate goes through lender_mix (the plan's fallback)")


def files_refusal(place, shas):
    """(Pure.) Why a built song's files are not the ones its build recorded, or None. shas: {name: sha256 now}."""
    want = place.get("files") or {}
    bad = sorted(k for k in want if shas.get(k) != want[k])
    return f"{len(bad)} files differ from the build's record: {bad}" if bad else None


# --- the stored parts (numpy) ----------------------------------------------------------------------------------------------

def mid_sha(m):
    """`lender_mix`'s mid sha256: the float32 bytes of (L + R) / 2."""
    import hashlib

    import numpy as np

    return hashlib.sha256(np.asarray((m["L"] + m["R"]) / 2, np.float32).tobytes()).hexdigest()


def place_mix(guitar, place, backing):
    """A guitar placed in the song from the stored parts, as `lender_mix` places the amp track: levelled to the stored
    level (`pipeline_fix.dfix_level`), panned (`preset_ladder.place`), mixed with the stored backing at the stored gains
    and no other guitar (`mixdown`, with_others False), mastered by the lender's own draw (`master`).
    -> (the mastered mixdown dict, the levelled guitar)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import song_aug as SA

    n = int(place["n"])
    g = np.asarray(guitar, np.float64)[:n]
    if len(g) != n:
        raise SystemExit(f"the guitar has {len(g)} samples, the song {n}")
    gtr, _ = P.dfix_level(g, place["target_lufs"], SA.lufs)
    tL, tR = np.zeros(n), np.zeros(n)
    for p in place["layout"]["target"]:
        a, b = L.place(gtr, p)
        tL, tR = tL + a, tR + b
    z = (np.zeros(n), np.zeros(n))
    bk = np.asarray(backing, np.float64)
    parts = {"t": (tL, tR), "o": z, "a": z, "s": (bk[:n, 0], bk[:n, 1])}
    m = L.mixdown(parts, place["gains_db"]["gb"], place["gains_db"]["ga"], with_others=False)
    out = L.master(m, place["mastered"], DS.master_draw(place["master_example"])[1], place["sr"])
    return out, gtr


class Recipe:
    """D_CC's kept examples and the context that finds each lender's session stems (loaded once a process)."""

    def __init__(self):
        from learn import cc_build as CB
        from learn import pipeline_fix as P

        e = P.require("phase_dfix")
        _, self.kept, _, _, _ = P.recipe_inputs(pin=e.get("phase_3_doubles"))
        self.ctx = CB.ctx_for(argparse.Namespace(out=None, smoke=False))
        self.cache = {}

    def tracks(self, i):
        """The lender example's backing tracks as `lender_mix` loads them (the drawn vocal variant, then its amp tracks),
        from the session's own files. -> (loaded tracks, guitar amp track names, vocals drawn)."""
        import pathlib as PL

        from learn import sep_s0 as S0
        from learn import pretrain_set as PS
        from learn import trusted_data as T

        x = self.kept[i]
        voc = bool(x["draw"]["vocals_drawn"] and x["stems"]["v"] != x["stems"]["n"])
        names = T.backing_tracks(x, voc)
        sec = self.ctx.sections[x["section"]]
        key = (x["section"], tuple(names))
        if key not in self.cache:
            self.cache.clear()
            sess = PL.Path(self.ctx.inv[sec["di"]]["session_dir"])
            self.cache[key] = [(t, *S0.load_track(sess / t, sec["start_s"], PS.SR)) for t in names]
        return self.cache[key], {a["track"] for a in x.get("amp_tracks") or []}, voc


def ladder_mix(guitar_at_level, lend, unit, n, tracks, guitar_amps, gains, mastered):
    """`preset_ladder.lender_mix`'s noG mix at exposure -3 from its parts (`assemble` with no `others` render, which noG
    never plays; `mixdown` without the other guitars; `master` by the lender's draw), on a guitar already at its level.
    -> (the mastered mixdown dict, the assembled parts)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import pretrain_set as PS
    from learn import preset_ladder as L

    parts = L.assemble(guitar_at_level, np.zeros(n), tracks, guitar_amps, lend["layout"], L.backing_rng(unit), n)
    m = L.mixdown(parts, gains["gb"], gains["ga"], with_others=False)
    return L.master(m, mastered, DS.master_draw(lend["lend"])[1], PS.SR), parts


def ladder_refusal(build, lend, pans, mastered, mid, vocals):
    """(Pure.) The ladder check: the unit's stored xlnoG@-3 build (`preset_ladder.build_path("-3", ...)`) rebuilt from
    the session's stems, its stored gains and guitar gain and the lender's mastering draw, with the unit's own amp track,
    gives the stored build: the same lender, pans, mastering and vocals, and its noG mid sha256 for sha256. -> why, or
    None."""
    if build.get("lend") != lend["lend"] or build.get("exposure") != BD.LADDER_EXPOSURE:
        return "the ladder build is not this lender's at exposure -3"
    if build.get("pans") != pans:
        return "the backing's pans are not the ladder build's"
    if build.get("mastered") != mastered or build.get("vocals") != vocals:
        return "the mastering draw or the vocal variant is not the ladder build's"
    if (build.get("noG") or {}).get("mid_sha256") != mid:
        return (f"the rebuilt noG mid {str(mid)[:12]} is not the ladder build's "
                f"{str((build.get('noG') or {}).get('mid_sha256'))[:12]}")
    return None


def settle(guitar, target_lufs, rule):
    """The guitar a card's own gain (`pipeline_fix.dfix_level`) then reads. BD.CARD_ONCE: as it is. BD.CARD_AGAIN: at
    its level already, so that the card's reading is taken at the level it plays at; refused if it still sits more than
    0.5 LU off (`ladder_ear.LEVEL_TOL_LU`), the levels as they are. -> (guitar, gain dB)."""
    from learn import ladder_ear as LE
    from learn import pipeline_fix as P
    from learn import song_aug as SA

    if BD.card_level_of({"card_level": rule}) == BD.CARD_ONCE:
        return guitar, 0.0
    y, first = P.dfix_level(guitar, target_lufs, SA.lufs)
    y, second = P.dfix_level(y, target_lufs, SA.lufs)
    got = SA.lufs(y)
    if abs(got - target_lufs) > LE.LEVEL_TOL_LU:
        raise SystemExit(f"the guitar sits {got - target_lufs:+.1f} LU off its level after two readings: stop")
    return y, first + second


def mix_candidate(guitar, place, backing):
    """A candidate guitar in the song from the stored parts. -> (mono mid of the mastered mix, the guitar levelled)."""
    import numpy as np

    m, gtr = place_mix(guitar, place, backing)
    return np.asarray((m["L"] + m["R"]) / 2, np.float64), gtr


def mono(y):
    import numpy as np

    y = np.asarray(y, np.float64)
    return np.mean(y, 1) if y.ndim == 2 else y


def trim():
    from learn import pretrain_set as PS

    return int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR)


# --- the build (renders) ----------------------------------------------------------------------------------------------------

def load_draw(root):
    """draw.json, refused unless its sha256 is `phase_board_draw`'s on origin/board."""
    p = BD.draw_json(root)
    if not p.exists():
        raise SystemExit(f"{p}: draw first (`learn.board draw`)")
    BD.require_seal(BD.KEY_DRAW, p)
    return json.loads(p.read_text())


def place_path(tag, root):
    return BD.song_dir(tag, root) / BD.SONG_FILES["place"]


def ladder_parts(s, ru, ld, recipe):
    """The song's stored parts from the unit's ladder build (zero renders), proven by the ladder check on the unit's
    own amp track. -> (place record without the truth's fields, backing [n, 2], loaded tracks, guitar amp names)."""
    import numpy as np

    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    prt = ru["prt"]
    bp = L.build_path(BD.LADDER_EXPOSURE, ru)
    if not bp.exists():
        raise SystemExit(f"{s['tag']}: no stored ladder build at exposure -3")
    build = json.loads(bp.read_text())
    lend = dict(ld, unit=s["unit"])
    amp = np.asarray(P.real_amp_track(prt["sd"], prt["track"], prt["start_s"]), np.float64)
    n = len(amp)
    g_lvl = float(build["gains_db"]["guitar_level"])
    gains = {"gb": float(build["gains_db"]["gb"]), "ga": float(build["gains_db"]["ga"])}
    tracks, gamps, voc = recipe.tracks(ld["lend"])
    from learn import direct_stems as DS

    mastered = DS.master_draw(ld["lend"])[0]
    m, parts = ladder_mix(amp * 10 ** (g_lvl / 20), lend, s["unit"], n, tracks, gamps, gains, mastered)
    why = ladder_refusal(build, lend, parts["pans"], mastered, mid_sha(m), voc)
    if why:
        raise SystemExit(f"{s['tag']}: THE LADDER CHECK FAILED ({why}): stop, to the orchestrator")
    place = {"tag": s["tag"], "n": n, "sr": PS.SR, "exposure": BD.LADDER_EXPOSURE, "layout": lend["layout"],
             "gains_db": gains, "target_lufs": float(SA.lufs(amp)) + g_lvl, "mastered": mastered,
             "master_example": ld["lend"], "lender": {k: s["lender"][k] for k in ("example", "section", "session")},
             "pans": parts["pans"], "vocals": voc, "mode": "stored",
             "ladder_check": {"build_mid_sha256": build["noG"]["mid_sha256"], "rebuilt_mid_sha256": mid_sha(m),
                              "equal": True, "amp_track_guitar_level_db": g_lvl}}
    return place, np.stack([parts["s"][0], parts["s"][1]], 1).astype(np.float64), tracks, gamps


def build_song(s, units, lab, lends, recipe, root):
    """One drawn song (2 renders): the ladder check, the truth, the song, the first check, the files.
    -> place.json's record."""
    import numpy as np
    import soundfile as sf

    from learn import audibility_measure as AM
    from learn import ear_vreal as E
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import song_bank as B

    ru = units.get(s["unit"])
    if ru is None:
        raise SystemExit(f"{s['tag']}: its unit is no longer among C3r's read units")
    prt = ru["prt"]
    lb = lab.get((s["label"]["unit"], s["label"]["amp"]))
    if lb is None or lb["sha"] != s["label"]["sha"] or lb["output_key"] != s["label"]["key"]:
        raise SystemExit(f"{s['tag']}: its true preset is not the drawn label any more (sha or key changed)")
    ld = lends.get(s["unit"])
    if ld is None or ld["lend"] != s["lender"]["example"] or ld["section"] != s["lender"]["section"]:
        raise SystemExit(f"{s['tag']}: its stored lender is not the drawn one")
    place, backing, tracks, gamps = ladder_parts(s, ru, ld, recipe)       # zero renders: stop before any render
    di32 = B.measure(PS.section_audio(prt["di_path"], prt["start_s"])).astype(np.float32)
    g, pre = BD.render_preset(di32, BD.preset_doc(lb["select"], lb["settings"]))   # the path every candidate takes
    if not np.isfinite(g).all() or not np.any(g):
        raise SystemExit(f"{s['tag']}: the truth render is not finite or is silent")
    n = place["n"]
    gtr, _ = P.dfix_level(np.asarray(g, np.float64)[:n], place["target_lufs"], SA.lufs)
    song_m, _ = ladder_mix(gtr, dict(ld, unit=s["unit"]), s["unit"], n, tracks, gamps, place["gains_db"],
                           place["mastered"])
    want = mid_sha(song_m)
    place.update({"amp": s["amp"], "cls": s["cls"], "select": lb["select"]})
    sd, td = BD.song_dir(s["tag"], root), BD.truth_dir(s["tag"], root)
    sd.mkdir(parents=True, exist_ok=True)
    td.mkdir(parents=True, exist_ok=True)
    np.save(sd / BD.SONG_FILES["backing"], backing)
    rm, _ = place_mix(g, place, np.load(sd / BD.SONG_FILES["backing"]))   # the stored parts, read back from disk
    why = replay_refusal(want, mid_sha(rm))
    place["replay"] = {"song_mid_sha256": want, "replay_mid_sha256": mid_sha(rm), "equal": why is None, "why": why}
    if why:
        raise SystemExit(f"{s['tag']}: THE FIRST CHECK FAILED ({why}): stop, to the orchestrator (no song written)")
    song = np.stack([song_m["L"], song_m["R"]], 1).astype(np.float32)
    sf.write(str(sd / BD.SONG_FILES["song"]), song, PS.SR, subtype="FLOAT")
    np.save(sd / BD.SONG_FILES["ref"], np.asarray((song_m["L"] + song_m["R"]) / 2, np.float32))
    (td / BD.TRUTH_FILES["preset"]).write_text(json.dumps(
        {**BD.preset_doc(lb["select"], lb["settings"]), "amp": s["amp"], "cls": s["cls"],
         "label": {k: s["label"][k] for k in ("unit", "amp", "source", "key", "sha")}}, indent=1, sort_keys=True) + "\n")
    np.save(td / BD.TRUTH_FILES["di"], di32)
    np.save(td / BD.TRUTH_FILES["guitar"], np.asarray(g, np.float32))
    files = {f"songs/{k}": BD.file_sha(sd / BD.SONG_FILES[k]) for k in ("song", "ref", "backing")}
    files.update({f"truth/{k}": BD.file_sha(td / BD.TRUTH_FILES[k]) for k in ("preset", "di", "guitar")})
    mid = (song_m["L"] + song_m["R"]) / 2
    place.update({"files": files, "truth_render_sha256": AM.audio_sha(g), "truth_activity": E.activity(g),
                  "song_mid_lufs": float(SA.lufs(mid)),
                  "target_to_rest_db": float(SA.lufs(song_m["target"]) - SA.lufs(mid - song_m["target"])),
                  "truth_preroll_s": pre, "renders": 2, "ledger": f"{BD.LEDGER_ID} {BD.KEY}",
                  "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    (sd / BD.SONG_FILES["place"]).write_text(json.dumps(place, indent=1, default=float) + "\n")
    return place


def song_files_refusal(tag, root):
    """Why a built song's files on disk are not its build's, or None (zero renders)."""
    p = place_path(tag, root)
    if not p.exists():
        return f"{tag}: not built"
    place = json.loads(p.read_text())
    sd, td = BD.song_dir(tag, root), BD.truth_dir(tag, root)
    now = {}
    for k in ("song", "ref", "backing"):
        f = sd / BD.SONG_FILES[k]
        now[f"songs/{k}"] = BD.file_sha(f) if f.exists() else None
    for k in ("preset", "di", "guitar"):
        f = td / BD.TRUTH_FILES[k]
        now[f"truth/{k}"] = BD.file_sha(f) if f.exists() else None
    why = files_refusal(place, now)
    return f"{tag}: {why}" if why else None


def cmd_build_built(args):
    """One shard of the self-built songs (2 renders each): draw.json under its seal; the disk guard before every song;
    a song with place.json is done (the resume marker)."""
    root = BD.board_root(args.data_dir)
    draw = load_draw(root)
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS

    NR.no_separation_beside()
    units, lab, lends = stored_inputs(draw)
    recipe = Recipe()
    k, n = args.shard
    todo = [s for s in mine(draw["songs"], k, n) if not place_path(s["tag"], root).exists()]
    LO._wait_cap()
    renders, t0 = 0, time.time()
    for s in todo:
        if PS.free_gb() < BD.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {BD.DISK_GUARD_GB:.0f} GB")
        place = build_song(s, units, lab, lends, recipe, root)
        renders += place["renders"]
        print(f"{s['tag']} {s['role']} {s['cls']} {s['amp']}: ladder check and first check equal; target to rest "
              f"{place['target_to_rest_db']:.1f} dB; activity "
              f"{json.dumps({h: round(v, 2) for h, v in place['truth_activity'].items()})}; renders so far {renders}, "
              f"{time.time() - t0:.0f} s", flush=True)
    print(f"BOARD BUILD-BUILT DONE {k}/{n}: {len(todo)} songs, {renders} renders", flush=True)


def stored_inputs(draw):
    from learn import full_controls_c3r as R
    from learn import ladder_ear as LE
    from learn import preset_ladder as L

    st = R.state()
    if st["sha256"] != draw["inventory"]["c3r_sha256"]:
        raise SystemExit("C3r's state changed since the draw")
    units = {}
    for ru in R.read_units(st):
        units.setdefault(ru["unit"], ru)
    return units, LE.labels(st), L.lends()["units"]


def cmd_ladder_check(args):
    """The ladder check on every drawn song (zero renders; writes nothing): each unit's stored xlnoG@-3 build rebuilt
    from the session's stems with its own amp track must equal the stored build, sha256 for sha256."""
    root = BD.board_root(args.data_dir)
    draw = load_draw(root)
    units, _, lends = stored_inputs(draw)
    recipe = Recipe()
    for s in sorted(draw["songs"], key=lambda x: (x["lender"]["section"], x["tag"])):
        place, _, _, _ = ladder_parts(s, units[s["unit"]], lends[s["unit"]], recipe)
        print(f"{s['tag']}: ladder check equal ({place['ladder_check']['rebuilt_mid_sha256'][:12]})", flush=True)
    print(f"BOARD LADDER CHECK PASSES: {len(draw['songs'])} songs, zero renders")


def cmd_draft(args):
    """board.json in draft from every built song and board/real.json (zero renders); its sha256 printed."""
    root = BD.board_root(args.data_dir)
    draw = load_draw(root)
    bj = BD.board_json(root)
    if bj.exists() and json.loads(bj.read_text()).get("sealed"):
        raise SystemExit(f"{bj} is sealed: a draft is never written over a sealed board")
    built = set()
    for s in draw["songs"]:
        why = song_files_refusal(s["tag"], root)
        if why is None:
            built.add(s["tag"])
        elif "not built" not in why:
            raise SystemExit(why)
    rp = root / REAL_JSON
    real = json.loads(rp.read_text()) if rp.exists() else None
    doc = draft_doc(draw, real, BD.file_sha(BD.draw_json(root)), built)
    writes, why = source_writes(real, {s["tag"]: _read_or_none(BD.song_dir(s["tag"], root) / BD.SONG_FILES["source"])
                                       for s in real_songs_of(real)})
    if why:
        raise SystemExit(why)
    for t, body in writes.items():
        d = BD.song_dir(t, root)
        d.mkdir(parents=True, exist_ok=True)
        (d / BD.SONG_FILES["source"]).write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    bj.write_text(json.dumps(doc, indent=1) + "\n")
    c = BD.counts(doc)
    print(f"BOARD DRAFT: {c}; {'no real songs yet' if real is None else str(len(real_songs_of(real))) + ' real songs pending (sources written; not on day one board)'}"
          f"; board.json sha256 {BD.file_sha(bj)} (a draft: `learn.board seal` seals it)")


# --- T3: the real songs' carriers (stage-real) and their board files (build-real); zero renders --------------------------

REAL_PLACE_SCHEMA = BD.MODEL_SCHEMAS["real_place"]
REAL_COPY = ("ref", "stem", "backing", "carrier", "place")    # songs/<tag>/ for a real song (source.json exists already)


def disk_guard():
    from learn import pretrain_set as PS

    if PS.free_gb() < BD.DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk below {BD.DISK_GUARD_GB:.0f} GB")


def carrier_checks(loudar, guitar_in, placement=None):
    """The carrier from LOUDAR's output (numpy): levelled as every DI is (`song_bank.measure`) and checked
    (`board.CARRIER_RULE`): finite, CARRIER_SAMPLES samples, both halves of the 10 s after the lead-in active at
    `board.ACTIVE` or more (`ear_vreal.activity`), and its place against its input, the carrier's 10 s against the
    separated guitar's, by the reading `placement` names (`carrier_placement`, None: PHASE; a run sealed under the
    boards' earlier reading passes ENVELOPE). -> (carrier float32 or None, the check record with `why`:
    `board.carrier_refusal`)."""
    import numpy as np

    from learn import ear_vreal as E
    from learn import song_bank as SB

    raw = np.asarray(loudar, np.float64)
    lead = int(round(BD.LEAD_IN_S * BD.CARRIER_SR))
    rec = {"finite": bool(np.isfinite(raw).all()), "samples": int(len(raw)), "activity": None, "placement_ms": None}
    car = None
    if rec["finite"] and np.any(raw):
        car = np.asarray(SB.measure(raw), np.float32)
        rec["finite"] = bool(np.isfinite(car).all())
    if car is not None and rec["finite"] and len(car) > lead:
        rec["activity"] = E.activity(np.asarray(car[lead:], np.float64))
        gin = np.asarray(guitar_in, np.float64)
        if len(gin) == len(car):
            rec.update(CP.read(gin[lead:], car[lead:], placement))
    rec["why"] = BD.carrier_refusal(rec) if car is not None else ("silent" if rec["finite"] else "not finite")
    return (car if rec["why"] is None else None), rec


def real_place_doc(t, cand, excerpt, recipe, guitar_lufs, check, loudar_rec, moises, fold_loss, files):
    """(Pure.) A staged real candidate's place.json (`board.MODEL_SCHEMAS["real_place"]`; the layout in
    `learn/board.py`'s docstring, "U2")."""
    return {"schema": REAL_PLACE_SCHEMA, "tag": t, "kind": "real", "candidate": cand, "excerpt": list(excerpt),
            "recipe": recipe, "guitar_lufs": guitar_lufs, "lead_in_s": BD.LEAD_IN_S, "carrier": check,
            "loudar": loudar_rec, "moises": moises, "mono_fold_loss_db": fold_loss, "files": files,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def stage_one(root, t, c, recipe):
    """One staged candidate and recipe (zero renders): its files checked against source.json and loudar.json, the carrier
    levelled and checked, carrier.npy (only on a pass) and place.json (always, written last) beside them.
    -> place.json's body."""
    import numpy as np

    from learn import board_real as BR
    from learn import song_aug as SA

    d = BR.recipe_dir(t, c["id"], recipe, root)
    src = json.loads((d / "source.json").read_text())
    why = BR.staged_refusal(d, src)
    if why:
        raise SystemExit(why)
    lrec = json.loads((d / "loudar.json").read_text())
    if BD.file_sha(d / "loudar.npy") != lrec.get("output_sha256") or lrec.get("input_sha256") != src["files"]["guitar_in"]:
        raise SystemExit(f"{d}: loudar.npy or its input is not the one loudar.json names")
    gin = np.load(d / "guitar_in.npy")
    # The real half's sealed reading. LOUDAR's guitar also sits on its input's own time, without the lead PHASE expects.
    car, chk = carrier_checks(np.load(d / "loudar.npy"), gin, placement=CP.ENVELOPE)
    files = dict(src["files"], loudar=lrec["output_sha256"])
    if car is not None:
        p = d / BD.SONG_FILES["carrier"]
        if p.exists():
            raise SystemExit(f"{p} exists: never overwritten")
        np.save(p, car)
        files["carrier"] = BD.file_sha(p)
    loud = {k: lrec.get(k) for k in ("setting", "seed_slot", "seeds", "seconds", "threads", "device", "finite")}
    loud["checkpoint"] = {k: (lrec.get("checkpoint") or {}).get(k) for k in ("name", "sha256", "revision")}
    doc = real_place_doc(t, c["id"], c["excerpt"], recipe, float(SA.lufs(np.load(d / "stem.npy").astype(np.float64))),
                         chk, loud, src.get("moises"), c.get("mono_fold_loss_db"), files)
    (d / BD.SONG_FILES["place"]).write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return doc


def cmd_stage_real(args):
    """Every staged candidate with LOUDAR's output (zero renders): the carrier and place.json; a failing carrier drops
    its candidate, reported with its numbers (amendment 7); a song with no passing candidate is reported (it stays off
    the real scope page). A candidate with place.json is done (the resume marker)."""
    from learn import board_real as BR

    root = BD.board_root(args.data_dir)
    ex, _ = BR.load_excerpts(root)
    passing, n_new = {}, 0
    disk_guard()
    for t, e in sorted(ex["songs"].items()):
        passing[t] = []
        for c in e["candidates"]:
            for r in BD.REAL_CARRIERS:
                d = BR.recipe_dir(t, c["id"], r, root)
                if not (d / "loudar.json").exists():
                    if (d / "guitar_in.npy").exists():
                        print(f"{t} {c['id']} {r}: staged, LOUDAR not run yet")
                    continue
                pp = d / BD.SONG_FILES["place"]
                had = pp.exists()
                doc = json.loads(pp.read_text()) if had else stage_one(root, t, c, r)
                n_new += not had
                chk = doc["carrier"]
                act = chk.get("activity") or {}
                print(f"{t} {c['id']} {r}: {'passes' if chk['why'] is None else 'DROPPED (' + chk['why'] + ')'}; activity "
                      f"{ {h: round(v, 3) for h, v in act.items()} }; placed {chk.get('placement_ms')} ms; guitar "
                      f"{doc['guitar_lufs']:.1f} LUFS; fold loss {doc.get('mono_fold_loss_db')}", flush=True)
                if chk["why"] is None:
                    passing[t].append(f"{c['id']}/{r}")
    off = sorted(t for t, v in passing.items() if not v)
    for t in off:
        print(f"{t} {ex['songs'][t].get('title')}: no candidate passes: left off the real scope page (reported)")
    print(f"BOARD STAGE-REAL DONE: {n_new} staged now; {sum(map(len, passing.values()))} passing candidate recipes over "
          f"{len(passing) - len(off)} songs; {len(off)} songs off the scope page; zero renders")


def build_real_plan(real_v2, root):
    """For each kept song of real-v2.json: (tag, the staged folder's files to copy {name: (src, sha)}). Every file is
    checked against its place.json; a destination that exists refuses (new files only)."""
    from learn import board_real as BR

    out = []
    for s in real_v2["songs"]:
        t = s["tag"]
        pick = real_v2["chosen"][t]
        d = BR.recipe_dir(t, pick["candidate"], pick["recipe"], root)
        place = json.loads((d / BD.SONG_FILES["place"]).read_text())
        if place["carrier"].get("why") is not None or place["recipe"] != s["carrier"] or \
                list(place["excerpt"]) != list(s["excerpt"]):
            raise SystemExit(f"{t}: the kept candidate's place.json is not a passing {s['carrier']} at {s['excerpt']}")
        files = {}
        for name in REAL_COPY:
            src = (d.parent if name == "ref" else d) / BD.SONG_FILES[name]
            sha = BD.file_sha(src)
            if name != "place" and sha != place["files"].get(name):
                raise SystemExit(f"{t}: {src.name} is not the file place.json names")
            dst = BD.song_dir(t, root) / BD.SONG_FILES[name]
            if dst.exists():
                raise SystemExit(f"{dst} exists: build-real writes new files only")
            files[name] = (src, sha)
        if not (BD.song_dir(t, root) / BD.SONG_FILES["source"]).exists():
            raise SystemExit(f"{t}: no songs/{t}/source.json")
        out.append((t, files))
    return out


def cmd_build_real(args):
    """Each kept real song's files (real-v2.json) copied into songs/<tag>/ (new files only, each checked after the copy);
    then `board add-songs --songs real-v2.json` seals version 2. Zero renders."""
    import shutil as SH

    from learn import board_real as BR

    root = BD.board_root(args.data_dir)
    rv = json.loads(BR.real_v2_json(root).read_text())
    plan = build_real_plan(rv, root)
    for t, files in plan:
        for name, (src, sha) in files.items():
            dst = BD.song_dir(t, root) / BD.SONG_FILES[name]
            SH.copyfile(src, dst)
            if BD.file_sha(dst) != sha:
                raise SystemExit(f"{dst}: the copy's sha256 is not its source's")
        print(f"{t}: {len(files)} files -> songs/{t}/", flush=True)
    print(f"BOARD BUILD-REAL DONE: {len(plan)} real songs; next `learn.board add-songs --songs {BR.real_v2_json(root)}`")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_build", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build-built")
    p.add_argument("--shard", type=shard, default=(0, 1))
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_build_built)
    p = sub.add_parser("ladder-check")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_ladder_check)
    p = sub.add_parser("draft")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_draft)
    p = sub.add_parser("stage-real")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_stage_real)
    p = sub.add_parser("build-real")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_build_real)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
