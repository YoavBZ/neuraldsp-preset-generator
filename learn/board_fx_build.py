"""brd-fx's wet twins, unit U1 (`docs/board-plan.md`, section "brd-fx"; ledger `board` `phase_board_fx`; the pure
rules are `learn/board_fx.py`).

A wet twin is an existing built song with an effect block: the song's stored true DI through its dry true preset plus
the drawn block (`board_fx.wet_settings`), rendered fresh, primed and prerolled (2 renders, the path every candidate
takes: `render_doc`, `board.render_preset`'s body with the render-path gate injected), then placed in the song by the
song's own stored parts (`board_build.place_mix`: the stored level, pans, backing, gains and mastering). The first
check is the board's: the stored parts read back from disk and replayed give the song's mid, sha256 for sha256. The
first two twins of a part render their truth twice: the two renders must be bit-exact (X's fresh processes), else a
technical stop. The files are the board's layout under <data>/board-fx/<part>/ (songs/<tag>/song.wav, ref.npy,
backing.npy, place.json; truth/<tag>/preset.json, di.npy, guitar.npy), so `board.render_song` reads them unchanged.

    $MAIN -u -m learn.board_fx_build tail --data-dir ~/ndsp-presets            # X's tail check: 10 renders, once
    $MAIN -u -m learn.board_fx_build build --part dev [--shard k/3] --data-dir ~/ndsp-presets   # 2 renders a twin
    $MAIN -m learn.board_fx_build oof --data-dir ~/ndsp-presets                # N3's 4 twins, zero renders

**The tail check on X** (the plan, 10 renders): r1_ear's long-tailed probe (its preset and PROBE_FX: a strong delay and
reverb) through r1_ear's clean stock DI, as r1-tail did on the original plugin: the kept render as planned (no
preroll), with 6 s of preroll, the priming render's tail alone; then with 12 s of preroll and the 6-s render again. It
passes when the 6-s and 12-s kept renders differ by at most -60 dB of the clip (6 s of preroll lets the tails die on
X) and the 6-s repeat is bit-exact. r1's tail rule on X's numbers is recorded beside (does X need a preroll at all).
A miss is a technical stop (FXK-stopped). -> dev/tail.json, written once.

**The out-of-family twins** (N3, zero renders): the source's dry true guitar through pedalboard's Delay or Reverb
(`board_fx.OOF_RULE`), placed as every twin. Their truth preset is the dry one (the plugin cannot reproduce the effect);
they are read beside FXK only.

**The dry copies** (the page, later): a dry control's song and truth files copied under the page root, each sha256
checked against its place.json.

Every seal is read from origin/main's ledger: the builds refuse unless dev/draw.json's sha256 is phase_board_fx_draw's,
and every render goes through the product's render-path gate (phase_product_render_path). Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import shutil
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_fx as F  # noqa: E402  (stdlib at import)

REPEAT_FIRST = 2                         # the first two twins of a part render their truth twice (bit-exact)
TAIL_X_DB = -60.0                        # the 6-s and 12-s kept renders within -60 dB of the clip (r1's TAIL_LUFS level)
TAIL_LONG_S = 12.0
TAIL_RENDERS = 10


# --- the render (injected factory) ------------------------------------------------------------------------------------------

def render_doc(make, di32, doc, pre):
    """`board.render_preset`'s body with the renderer factory and the preroll given: one fresh, primed render with
    `pre` seconds of silence before the DI (cut off), trimmed as the judge renders are, mono. -> y float64."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import r1_ear as R1

    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    y = np.asarray(R1.render_kept(make, AM, np.asarray(di32, np.float32), doc["select"], LO.tdict(doc["settings"]),
                                  trim, pre), np.float64)
    return np.mean(y, 1) if y.ndim == 2 else y


def preroll():
    """The board's preroll for a time effect (r1_ear.pre_s: the tail rule's decision, 6 s)."""
    from learn import r1_ear as R1

    return R1.pre_s()


# --- the wet twin (2 renders) ------------------------------------------------------------------------------------------------

def wet_doc(parts, block):
    """(Pure.) The wet truth's board preset from a song's stored parts and its block."""
    tp = parts["truth_preset"]
    return B.preset_doc(tp["select"], F.wet_settings(tp["settings"], block))


def mid_sha(m):
    from learn import board_build as BB

    return BB.mid_sha(m)


def write_song(sd, td, song_m, backing, place, doc_extra, di, guitar, place_mix):
    """The twin's files, the first check (the stored parts read back and replayed), place.json last. -> place.json."""
    import numpy as np
    import soundfile as sf

    from learn import ear_vreal as E
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    want = mid_sha(song_m)
    sd.mkdir(parents=True, exist_ok=True)
    td.mkdir(parents=True, exist_ok=True)
    np.save(sd / B.SONG_FILES["backing"], np.asarray(backing))
    rm, _ = place_mix(guitar, place, np.load(sd / B.SONG_FILES["backing"]))
    got = mid_sha(rm)
    place = dict(place)
    place["replay"] = {"song_mid_sha256": want, "replay_mid_sha256": got, "equal": want == got,
                       "why": None if want == got else "the stored parts' replay is not the song's mid"}
    if want != got:
        raise SystemExit(f"{sd.name}: THE FIRST CHECK FAILED: stop, to the orchestrator (no song written)")
    song = np.stack([song_m["L"], song_m["R"]], 1).astype(np.float32)
    sf.write(str(sd / B.SONG_FILES["song"]), song, PS.SR, subtype="FLOAT")
    np.save(sd / B.SONG_FILES["ref"], np.asarray((song_m["L"] + song_m["R"]) / 2, np.float32))
    (td / B.TRUTH_FILES["preset"]).write_text(json.dumps(doc_extra, indent=1, sort_keys=True) + "\n")
    np.save(td / B.TRUTH_FILES["di"], np.asarray(di, np.float32))
    np.save(td / B.TRUTH_FILES["guitar"], np.asarray(guitar, np.float32))
    files = {f"songs/{k}": B.file_sha(sd / B.SONG_FILES[k]) for k in ("song", "ref", "backing")}
    files.update({f"truth/{k}": B.file_sha(td / B.TRUTH_FILES[k]) for k in ("preset", "di", "guitar")})
    mid = (song_m["L"] + song_m["R"]) / 2
    place.update({"files": files, "truth_activity": E.activity(np.asarray(guitar, np.float64)),
                  "song_mid_lufs": float(SA.lufs(mid)),
                  "target_to_rest_db": float(SA.lufs(song_m["target"]) - SA.lufs(mid - song_m["target"])),
                  "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    (sd / B.SONG_FILES["place"]).write_text(json.dumps(place, indent=1, default=float) + "\n")
    return place


def build_wet(s, out_root, src_root, make, repeat=False, render=None, place_mix=None, pre=None):
    """One wet twin (2 renders, 4 with `repeat`). s: a resolved draw row (board_fx.resolved_blocks: tag, wet, block,
    kind, effects, level, file, tempo). -> place.json's record (an existing one is returned: the resume marker)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_build as BB

    render = render or render_doc
    place_mix = place_mix or BB.place_mix
    t = s["wet"]
    sd, td = B.song_dir(t, out_root), B.truth_dir(t, out_root)
    if (sd / B.SONG_FILES["place"]).exists():
        return json.loads((sd / B.SONG_FILES["place"]).read_text())
    parts = B.song_parts(s["tag"], src_root)
    doc = wet_doc(parts, s["block"])
    if not B.time_effects_on(doc["settings"]):
        raise SystemExit(f"{t}: the wet truth has no time effect on")
    pre = preroll() if pre is None else pre
    y = np.asarray(render(make, parts["di"], doc, pre), np.float64)
    if not np.isfinite(y).all() or not np.any(y):
        raise SystemExit(f"{t}: the wet truth render is not finite or is silent: stop")
    rep = None
    if repeat:
        y2 = np.asarray(render(make, parts["di"], doc, pre), np.float64)
        rep = {"first": AM.audio_sha(y), "second": AM.audio_sha(y2), "equal": AM.audio_sha(y) == AM.audio_sha(y2)}
        if not rep["equal"]:
            raise SystemExit(f"{t}: the wet truth's repeat is not bit-exact on this path: a technical stop "
                             "(FXK-stopped)")
    song_m, _ = place_mix(y, parts["place"], parts["backing"])
    src_place = parts["place"]
    place = {k: src_place[k] for k in ("n", "sr", "exposure", "layout", "gains_db", "target_lufs", "mastered",
                                       "master_example", "lender", "pans", "vocals", "amp", "cls", "select")
             if k in src_place}
    place.update({"tag": t, "mode": "fx-wet", "source": {"root": s["root"], "tag": s["tag"],
                                                         "place_sha256": B.file_sha(B.song_dir(s["tag"], src_root)
                                                                                    / B.SONG_FILES["place"])},
                  "fx": {k: s[k] for k in ("kind", "effects", "level", "file", "tempo", "block")},
                  "truth_render_sha256": AM.audio_sha(y), "truth_preroll_s": pre, "repeat": rep,
                  "renders": 4 if repeat else 2, "render_path": B.RENDER_PATH, "ledger": f"{B.LEDGER_ID} {F.KEY}"})
    tp = parts["truth_preset"]
    doc_extra = {**doc, "amp": tp["amp"], "cls": tp["cls"], "source": {"root": s["root"], "tag": s["tag"]},
                 "fx": place["fx"]}
    return write_song(sd, td, song_m, parts["backing"], place, doc_extra, parts["di"], y, place_mix)


# --- the out-of-family twin (N3, zero renders) ---------------------------------------------------------------------------------

def oof_effect(guitar, effect, block=None, sr=48000):
    """N3's open-source effect on a mono guitar (pedalboard): Delay at the in-family block's time, feedback and mix;
    Reverb at OOF_PEDALBOARD. -> float64, the input's length."""
    import numpy as np
    import pedalboard as P

    x = np.asarray(guitar, np.float32)
    if effect == "delay":
        b = block or {}
        fx = P.Delay(delay_seconds=float(b["delay/delayTime"]) / 1000.0, feedback=float(b["delay/delayFeedback"]),
                     mix=float(b["delay/delayMix"]))
    elif effect == "reverb":
        fx = P.Reverb(**F.OOF_PEDALBOARD["reverb"])
    else:
        raise ValueError(f"no out-of-family {effect}")
    y = np.asarray(fx(x, sr), np.float64)
    return y.reshape(-1)[: len(x)]


def oof_morgan(effect, block):
    """(Pure.) The Morgan module FXK renders on an out-of-family twin: the in-family block's delay (the same time,
    feedback and mix), or OOF_MORGAN's reverb; switched on, FIXED."""
    if effect == "delay":
        out = {k: v for k, v in block.items() if k.startswith("delay/")}
    else:
        out = dict(F.OOF_MORGAN[effect])
    out[F.SWITCH[effect]] = "true"
    out.update(F.FIXED[effect])
    return out


def build_oof(o, s, out_root, src_root, place_mix=None, effect_fn=None):
    """One out-of-family twin (zero renders). o: {tag, cls, effect, oof}; s: its source's resolved dev row."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_build as BB

    place_mix = place_mix or BB.place_mix
    effect_fn = effect_fn or oof_effect
    t = o["oof"]
    sd, td = B.song_dir(t, out_root), B.truth_dir(t, out_root)
    if (sd / B.SONG_FILES["place"]).exists():
        return json.loads((sd / B.SONG_FILES["place"]).read_text())
    parts = B.song_parts(o["tag"], src_root)
    y = np.asarray(effect_fn(parts["truth"], o["effect"], s.get("block")), np.float64)
    if not np.isfinite(y).all() or not np.any(y):
        raise SystemExit(f"{t}: the out-of-family guitar is not finite or is silent")
    song_m, _ = place_mix(y, parts["place"], parts["backing"])
    src_place = parts["place"]
    place = {k: src_place[k] for k in ("n", "sr", "exposure", "layout", "gains_db", "target_lufs", "mastered",
                                       "master_example", "lender", "pans", "vocals", "amp", "cls", "select")
             if k in src_place}
    module = oof_morgan(o["effect"], s.get("block") or {})
    place.update({"tag": t, "mode": "fx-oof", "source": {"root": s["root"], "tag": o["tag"]},
                  "oof": {"effect": o["effect"], "pedalboard": (F.OOF_PEDALBOARD.get(o["effect"]) or {
                      "delay_ms": float((s.get("block") or {})["delay/delayTime"]),
                      "feedback": float((s.get("block") or {})["delay/delayFeedback"]),
                      "mix": float((s.get("block") or {})["delay/delayMix"])}), "morgan_module": module},
                  "truth_render_sha256": AM.audio_sha(y), "renders": 0, "ledger": f"{B.LEDGER_ID} {F.KEY}"})
    tp = parts["truth_preset"]
    doc_extra = {**B.preset_doc(tp["select"], tp["settings"]), "amp": tp["amp"], "cls": tp["cls"],
                 "source": {"root": s["root"], "tag": o["tag"]}, "oof": place["oof"],
                 "note": "the dry true preset: the plugin cannot reproduce this effect"}
    return write_song(sd, td, song_m, parts["backing"], place, doc_extra, parts["di"], y, place_mix)


# --- the dry copies (the page) -------------------------------------------------------------------------------------------------

def copy_song(tag, src_root, dst_root):
    """A built song's files copied under another root (new files only), each sha256 checked against its place.json.
    -> the files copied."""
    from learn import board_build as BB

    why = BB.song_files_refusal(tag, src_root)
    if why:
        raise SystemExit(why)
    out = []
    for kind, names, d_src, d_dst in (("songs", ("song", "ref", "backing", "place"), B.song_dir(tag, src_root),
                                       B.song_dir(tag, dst_root)),
                                      ("truth", ("preset", "di", "guitar"), B.truth_dir(tag, src_root),
                                       B.truth_dir(tag, dst_root))):
        files = B.SONG_FILES if kind == "songs" else B.TRUTH_FILES
        d_dst.mkdir(parents=True, exist_ok=True)
        for k in names:
            src, dst = d_src / files[k], d_dst / files[k]
            if dst.exists():
                if B.file_sha(dst) != B.file_sha(src):
                    raise SystemExit(f"{dst} exists and differs from its source")
                continue
            shutil.copyfile(src, dst)
            if B.file_sha(dst) != B.file_sha(src):
                raise SystemExit(f"{dst}: the copy is not its source")
            out.append(str(dst))
    why = BB.song_files_refusal(tag, dst_root)
    if why:
        raise SystemExit(f"the copy: {why}")
    return out


# --- the tail check on X (10 renders) ----------------------------------------------------------------------------------------

def db(x):
    import numpy as np

    return float(10 * np.log10(np.mean(np.square(np.asarray(x, np.float64))) + 1e-20))


def tail_record(planned, padded, tail, long_, again, sr=48000):
    """(numpy.) The X tail check's numbers and decision from its five renders (mono). -> the record."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import pretrain_set as PS
    from learn import r1_ear as R1
    from learn import song_aug as SA

    h = PS.half_slices()["A"]
    half_a = db(planned[h]) - db(planned[h] - padded[h])
    secs = [round(float(SA.lufs(tail[int(t * sr):int((t + 1) * sr)])), 1) for t in range(int(len(tail) / sr))]
    res = db(np.asarray(long_) - np.asarray(padded)) - db(padded)
    rep = AM.audio_sha(padded) == AM.audio_sha(again)
    rec = {"half A: planned - padded, dB below the clip": half_a, "the priming tail's level, LUFS by second": secs,
           "r1_rule_on_x": R1.tail_decision(half_a, secs),
           f"the {R1.PAD_S:g}-s and {TAIL_LONG_S:g}-s kept renders, dB of the clip": res,
           "repeat_bit_exact": rep, "pre_s": R1.PAD_S, "bar_db": TAIL_X_DB}
    rec["passes"] = bool(res <= TAIL_X_DB and rep)
    rec["why"] = None if rec["passes"] else "; ".join(
        w for w, bad in ((f"the {R1.PAD_S:g}-s preroll leaves {res:.1f} dB of tail (bar {TAIL_X_DB:g})",
                          res > TAIL_X_DB), ("the 6-s repeat is not bit-exact", not rep)) if bad)
    return rec


def tail_check(make, out_path, render_kept=None):
    """X's tail check (10 renders), once -> tail.json. A miss writes the record and stops (FXK-stopped)."""
    import numpy as np
    from packs.loader import load_pack

    from learn import amp_di_compare as A1
    from learn import audibility_measure as AM
    from learn import pretrain_set as PS
    from learn import r1_ear as R1
    from learn import song_bank as SB

    out_path = pathlib.Path(out_path)
    if out_path.exists():
        return json.loads(out_path.read_text())
    render_kept = render_kept or R1.render_kept
    sel, ed = R1.parse_preset(R1.PROBE, load_pack("morgan"))
    ed = {**ed, **R1.PROBE_FX}
    s = json.loads((A1.a1_dir() / "plan.json").read_text())["stock"]["clean"][0]
    di = SB.measure(PS.section_audio(s["di_path"], s["start_s"])).astype(np.float32)
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    mono = lambda y: np.mean(y, 1) if np.ndim(y) == 2 else np.asarray(y, np.float64)   # noqa: E731
    planned = mono(render_kept(make, AM, di, sel, ed, trim, 0.0))
    padded = mono(render_kept(make, AM, di, sel, ed, trim, R1.PAD_S))
    rr = make()
    try:
        rr.render(di, sel, ed)
        tail = mono(np.asarray(rr.render(np.zeros_like(di), sel, ed), np.float64))
    finally:
        rr.close()
    long_ = mono(render_kept(make, AM, di, sel, ed, trim, TAIL_LONG_S))
    again = mono(render_kept(make, AM, di, sel, ed, trim, R1.PAD_S))
    rec = {"schema": F.SCHEMAS["tail"], "probe": R1.PROBE, "fx": {f"{m}/{k}": v for (m, k), v in R1.PROBE_FX.items()},
           "di": s["di"], **tail_record(planned, padded, tail, long_, again), "renders": TAIL_RENDERS,
           "render_path": B.RENDER_PATH, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    if not rec["passes"]:
        raise SystemExit(f"THE TAIL CHECK ON X FAILED ({rec['why']}): a technical stop (FXK-stopped)")
    return rec


# --- the stages ---------------------------------------------------------------------------------------------------------------

def sealed_draw(data=None, entry=None):
    """dev/draw.json, refused unless its sha256 is origin/main's phase_board_fx_draw."""
    from learn import product_parity as PP

    p = F.part_root("dev", data) / "draw.json"
    if not p.exists():
        raise SystemExit(f"{p}: no draw (`board_fx draw` first)")
    why = PP.seal_refusal(PP.main_entry() if entry is None else entry, F.KEY_DRAW, B.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


def gate(entry=None):
    """The product's render-path gate on phase_product_render_path's path (product_parity.gate_for)."""
    from learn import product_parity as PP

    return PP.gate_for({"render_path": PP.wanted_path(PP.main_entry() if entry is None else entry)})


def cmd_tail(a):
    from learn import product_parity as PP

    PP.disk_guard()
    PP.machine_check()
    rec = tail_check(gate(), F.part_root("dev", a.data_dir) / "tail.json")
    print(f"TAIL ON X: passes {rec['passes']} ({rec['why'] or 'the 6-s preroll holds on X; the repeat is bit-exact'})")


def cmd_build(a):
    from learn import board_build as BB
    from learn import product_parity as PP

    draw = sealed_draw(a.data_dir)
    out = F.part_root(a.part, a.data_dir)
    if a.part != "dev":
        raise SystemExit("the page's builds run from its sealed page draw (phase_board_fx_page_draw), not coded here yet")
    tail = out / "tail.json"
    if not tail.exists() or not json.loads(tail.read_text()).get("passes"):
        raise SystemExit("the X tail check has not passed: `tail` first")
    make = gate()
    songs = BB.mine(draw["songs"], *a.shard) if a.shard else draw["songs"]
    first = {s["wet"] for s in draw["songs"][:REPEAT_FIRST]}
    for s in songs:
        PP.disk_guard()
        PP.machine_check()
        rec = build_wet(s, out, F.song_root(s, a.data_dir), make, repeat=s["wet"] in first)
        print(f"{s['wet']} ({s['cls']} {s['kind']} {s['level']}): built, renders {rec.get('renders')}", flush=True)


def cmd_oof(a):
    draw = sealed_draw(a.data_dir)
    out = F.part_root("dev", a.data_dir)
    by = {s["tag"]: s for s in draw["songs"]}
    for o in draw["oof"]:
        s = by[o["tag"]]
        build_oof(o, s, out, F.song_root(s, a.data_dir))
        print(f"{o['oof']} ({o['cls']} out-of-family {o['effect']}): built, zero renders", flush=True)


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_fx_build", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("tail", cmd_tail), ("build", cmd_build), ("oof", cmd_oof)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "build":
            p.add_argument("--part", default="dev", choices=F.PARTS)
            p.add_argument("--shard", type=BB.shard, default=None)
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
