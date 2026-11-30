"""The model path for a real song: one copy for the generate skill's model flag and for the real-song test
(`docs/full-controls-plan.md`, "The model path"). Four stages, each writing into one folder for the next, because the
separator, the model and the renderer live in different environments:

    ~/ndsp-presets/tools/msst-venv/bin/python -m learn.product_path separate SONG --out DIR [--part A B | --start S]
        [--version stem|stem_L|stem_R|stem_S|stem_C|xlst_mdxc]
    $TORCH_PY -m learn.product_path answers DIR --cls clean|crunch
    .venv/bin/python -m learn.product_path render DIR                    # 12 renders (3 amps x 2 stock DIs, primed)
    $TORCH_PY -m learn.product_path pick DIR                             # the amp and the output gain -> DIR/preset.json
    .venv/bin/python -m learn.product_path delay DIR [--mix M --feedback F --source S]   # optional: -> DIR/delay.json
    .venv/bin/python -m learn.product_path record-input-lufs --answers ANSWERS.json... [--note N]   # once, see below

What each stage reproduces, and where it was validated:
- **separate:** the song's 10-s window, separated by X-LANCE `gtr_mss` (the model's real-song input: V-real read 3, F41;
  N5b). `--version` sets what is separated: the mono mix (default), one channel, the side, the centre-only mix, or
  `xlst_mdxc`, X-LANCE on the stereo pair, then the MDX23C phantom-centre model on that stereo stem (CPU). Given a
  start, that window. Otherwise the selector (R1 Amendment 2) works inside the part (`--part`, from the user or
  research; else the whole song). It takes the 10-s windows on a 1-s hop, 2 s clear of the track's ends, where
  the stem holds (every 0.5 s within 12 dB of the window) and sits within 12 dB of the mix. Of those, it picks the one
  whose tone is most typical (the medoid of the level-free mel profiles), not the most exposed.
- **answers:** the adopted model (`adopted-model.json`: R-all's all-labels pair, both seeds, held as C3-cabS) on each
  amp, from the window's half A at V-real read 3's level (the mix brought to -12.25 LUFS, the stem by the same gain).
  The model's input level is its own training inputs' median loudness; where those inputs are gone from the machine
  (a cleanup removed them on 2026-11-23) it is the sealed record `model-input-lufs.json`, written once by
  `record-input-lufs` from stored answers that computed it (`resolve_input_lufs`).
- **render:** each amp's answer through the class's two stock DIs (A1's), fresh and primed, trimmed (F80, F81).
- **pick:** the amp whose renders sit closest to the stem in the model's floored body features, by cosine averaged over
  the DIs (F80 to F83); then the output gain that plays it at S's loudness on those renders, clamped, on the plugin's
  0.1 dB grid (F84).
- **delay (optional):** D1's candidate delay reader (F88, F89): the stem's own delay features against E1e's clean targets
  of the picked amp (15 neighbours); on when 70% of them have a delay; the time from the stem's cepstral peak when its
  halves agree within 10%, else the neighbours' median. Mix and feedback come from the song research when the skill
  passes them, else a declared conservative default (0.30, 0.30); the source is recorded.
The other effects stay the generate skill's (song research). The pure parts are unit-tested; the stages are smoke-tested.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import time

WINDOW_S = 10.0                       # the model's section (`pretrain_set.SEC_S`)
MIX_LEVEL = -12.25                    # V-real read 3's mix level (`pipeline_fix.DFIX_VREAL_LEVEL`)
HALF = "A"                            # the half the answer and the pick read (both halves validated; one fixed)
FLOOR_U8 = 44                         # A1's -90 dB floor on every embedded input
EMBED_AMP = "sw50r"                   # A1's conditioning for every embedding
AMPS = ("pr12", "sw50r", "ac20")


# --- the pure parts -----------------------------------------------------------------------------------------------------

STEADY_DB, BLOCK_S = 12.0, 0.5        # the guard: every 0.5 s of the stem within 12 dB of the window's level


SEL_HOP_S, EDGE_S, PRESENT_DB = 1.0, 2.0, 12.0   # the selector (R1 Amendment 2): a 1-s hop, 2 s clear of the
#                                                  track's ends, the guitar within 12 dB of the mix


VERSIONS = ("stem", "stem_L", "stem_R", "stem_S", "stem_C",    # the input mix the separator reads (R1 Amendment 4),
            "xlst_mdxc")                                     # or a stereo separation (`StereoCentre`)
STEREO_VERSIONS = ("xlst_mdxc",)                             # read the stereo pair, not a mono mix
CENTRE_NFFT, CENTRE_HOP = 4096, 1024                           # the centre mask's STFT (the product session's picker,
CENTRE_CHUNK_S, CENTRE_XF_S, CENTRE_POW = 30.0, 2.0, 4         # r1/tools/sep_centre.py): 30-s chunks, 2-s crossfades


def centre_mix(left, right, sr):
    """The centre-only mix, exactly as the picker made the user's stem_C (`sep_centre.centre`): per STFT bin, (L+R)/2
    under psi^4 * max(cos dphi, 0), with psi = 2|L||R| / (|L|^2 + |R|^2) (Avendano-Jot similarity), in 30-s chunks
    joined by 2-s linear crossfades. Panned parts fall away; a centred part passes nearly whole."""
    import numpy as np
    from scipy.signal import istft, stft

    L, R = np.asarray(left, np.float64), np.asarray(right, np.float64)
    n, c, x = len(L), int(CENTRE_CHUNK_S * sr), int(CENTRE_XF_S * sr)
    out, wsum = np.zeros(n), np.zeros(n)
    for a in range(0, n, c - x):
        b = min(n, a + c)
        _, _, SL = stft(L[a:b], sr, nperseg=CENTRE_NFFT, noverlap=CENTRE_NFFT - CENTRE_HOP)
        _, _, SR = stft(R[a:b], sr, nperseg=CENTRE_NFFT, noverlap=CENTRE_NFFT - CENTRE_HOP)
        aL, aR = np.abs(SL), np.abs(SR)
        psi = 2 * aL * aR / (aL ** 2 + aR ** 2 + 1e-12)
        cos = np.real(SL * np.conj(SR)) / (aL * aR + 1e-12)
        m = psi ** CENTRE_POW * np.maximum(cos, 0.0)
        _, y = istft(m * (SL + SR) / 2, sr, nperseg=CENTRE_NFFT, noverlap=CENTRE_NFFT - CENTRE_HOP)
        y = y[:b - a]
        w = np.ones(b - a)
        if a > 0:
            w[:x] = np.linspace(0, 1, x)
        if b < n:
            w[-x:] = np.minimum(w[-x:], np.linspace(1, 0, x))
        out[a:b] += y * w
        wsum[a:b] += w
        if b == n:
            break
    return out / np.maximum(wsum, 1e-9)


def version_mix(stereo, version):
    """[samples, 2] -> the mono mix one version reads: stem (L+R)/2, as every earlier read; stem_L and stem_R one
    channel; stem_S the side (L-R)/2; stem_C the centre-only mix. A mono file reads the same for every version but S
    (silence) and C (itself)."""
    import numpy as np

    x = np.asarray(stereo, np.float64)
    if x.ndim == 1 or x.shape[1] == 1:
        x = np.repeat(x.reshape(-1, 1), 2, axis=1)
    L, R = x[:, 0], x[:, 1]
    if version not in VERSIONS:
        raise SystemExit(f"unknown version {version!r}: one of {VERSIONS}")
    if version == "stem_C":
        raise SystemExit("the centre version runs on the whole song: use load_mix")
    if version in STEREO_VERSIONS:
        raise SystemExit(f"{version} separates the stereo pair: use load_stereo and StereoCentre")
    return {"stem": (L + R) / 2, "stem_L": L, "stem_R": R, "stem_S": (L - R) / 2}[version]


def load_stereo(path, sr_out, start_s, dur_s):
    """A span of the song as [samples, 2] at sr_out, both channels resampled together (a mono file on both); the whole
    song when start_s is None."""
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    info = sf.info(str(path))
    kw = {} if start_s is None else {"start": max(0, int(round(start_s * info.samplerate))),
                                     "frames": int(round(dur_s * info.samplerate))}
    x, sr = sf.read(str(path), dtype="float32", always_2d=True, **kw)
    if x.shape[1] < 2:
        x = np.repeat(x, 2, axis=1)
    x = x[:, :2]
    if sr != sr_out:                                   # both channels together, as the picker did
        g = math.gcd(sr_out, sr)
        x = resample_poly(x, sr_out // g, sr // g, axis=0).astype(np.float32)
    return x


class StereoCentre:
    """`xlst_mdxc`, the separation plan's S1 Amendment 2 option (`learn/sep_s1b` cmd_sep, its xlst2 then xlst_mdxc
    steps): X-LANCE `gtr_mss` on the true stereo pair at 44.1 kHz in crossfaded chunks, both output channels kept, back
    to 48 kHz; then wesleyr36's MDX23C phantom-centre model (`stereo_side_screen.Centre`, CPU, hash-checked) on that
    stereo stem; then the mean of its two outputs. One difference from the read: sep_s1b stored the X-LANCE stem as
    float16 before the centre model; here it stays float. It removes a guitar panned off centre, so it suits a centred
    part. `xl` is the X-LANCE separator (`direct_stems.XLanceG`); `centre` is injectable for the tests."""

    def __init__(self, xl, centre=None):
        if not hasattr(xl, "_f"):
            raise SystemExit("xlst_mdxc needs X-LANCE gtr_mss as the separator (trusted_data.SEP xlance_g)")
        self.xl, self.centre = xl, centre

    def __call__(self, stereo):
        """[samples, 2] at 48 kHz -> the mono stem, [samples]."""
        import numpy as np

        from learn import direct_stems as DS
        from learn import separator_screen as SCR

        x = np.asarray(stereo, np.float64)
        n = len(x)
        a = np.stack([SCR.to44(x[:, 0]), SCR.to44(x[:, 1])])
        st2 = np.stack([SCR.to48(c, n) for c in DS.xl_run_chunked(self.xl._f, a)]).astype(np.float64)
        if self.centre is None:
            from learn import stereo_side_screen as SSS

            self.centre = SSS.Centre()
        return np.asarray(self.centre(st2), np.float64).mean(0)


def load_mix(path, sr_out, start_s, dur_s, version="stem"):
    """A span of the song as the chosen version's mono mix, at sr_out. The default version is exactly the earlier reads'
    `load_mono`. The channel versions read the span; the centre version is made on the whole song, as the picker made the
    user's stem_C, then cut to the span."""
    import numpy as np

    from learn import pretrain_set as PS

    if version == "stem":
        return PS.load_mono(path, sr_out, start_s, dur_s)
    whole = version == "stem_C"
    x = load_stereo(path, sr_out, None, None) if whole else load_stereo(path, sr_out, start_s, dur_s)
    if not whole:
        return np.asarray(version_mix(x, version), np.float32)
    c = centre_mix(x[:, 0].astype(np.float64), x[:, 1].astype(np.float64), sr_out)
    a = max(0, int(round(start_s * sr_out)))
    return np.asarray(c[a:a + int(round(dur_s * sr_out))], np.float32)


def candidate_starts(span, dur, window=WINDOW_S, hop=SEL_HOP_S, edge=EDGE_S):
    """The 10-s windows on a 1-s hop inside `span` (start, end s), each at least `edge` s clear of the track's start and
    end. -> [start s]."""
    lo, hi = max(span[0], edge), min(span[1], dur - edge) - window
    return [round(lo + i * hop, 3) for i in range(int((hi - lo) // hop) + 1)] if hi >= lo else []


def steady_whole(stem, sr):
    """The guard on the whole window: every BLOCK_S block of the stem within STEADY_DB of the window's own level (no fade,
    ending, entry or long rest). -> (passes, the lowest block less the window, dB)."""
    import numpy as np

    from learn import song_aug as SA

    x = np.asarray(stem, np.float64)
    whole, b = float(SA.lufs(x)), int(BLOCK_S * sr)
    low = min(float(SA.lufs(x[i:i + b])) for i in range(0, len(x) - b + 1, b)) - whole
    return low >= -STEADY_DB, low


def tone_profile(stem):
    """The window's tone, level removed: its mean mel power spectrum in dB, less that spectrum's mean."""
    import numpy as np

    from learn import song_aug as SA

    p = np.mean(10 ** (SA.logmel(np.asarray(stem, np.float64)) / 10), axis=1)
    d = 10 * np.log10(p + 1e-12)
    return d - d.mean()


def medoid(profiles):
    """The index of the profile with the least summed distance to the others (ties: the earliest)."""
    import numpy as np

    P = np.asarray(profiles, np.float64)
    D = np.sqrt(((P[:, None, :] - P[None, :, :]) ** 2).sum(-1)).sum(1)
    return int(np.argmin(D))


def select_window(rows):
    """rows: [{start, steady, present, profile}] -> (start, how): the medoid tone of the windows that are steady and
    present, else of the steady ones, else of all, said in `how`."""
    for how, ok in (("steady and present", lambda r: r["steady"] and r["present"]), ("steady only", lambda r: r["steady"]),
                    ("none steady", lambda r: True)):
        pool = [r for r in rows if ok(r)]
        if pool:
            return pool[medoid([r["profile"] for r in pool])]["start"], how
    raise SystemExit("no candidate windows")


def cosine_distance(a, b):
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return 1.0 - sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 1.0


def pick_amp(stem_feat, render_feats):
    """render_feats: {amp: [features per stock DI]} -> (the amp with the least mean cosine distance, {amp: distance})."""
    dist = {a: sum(cosine_distance(stem_feat, r) for r in rs) / len(rs) for a, rs in render_feats.items()}
    return min(sorted(dist), key=lambda a: dist[a]), dist


# The model's input level: the median loudness of the adopted run's own training inputs (`pipeline_fix.model_input_lufs`).
# Those inputs can be cleaned off a machine (a cleanup removed them on 2026-11-23), so the level is also kept as a
# sealed record, written once by `record-input-lufs` from stored answers.json files that computed it, and read only
# when an input is absent. With the inputs present the level is computed as before and must equal the record.
INPUT_LUFS = "model-input-lufs.json"   # under `pipeline_fix.out_dir()`
INPUT_LUFS_SCHEMA = "model-input-lufs-1"
INPUT_LUFS_TOL = 1e-12                 # the record against a fresh computation (both are the same float, stored as JSON)


def own_ids_sha(ids):
    """(Pure.) sha256 of the sorted id list, the record's key to one run's own training inputs."""
    import hashlib

    return hashlib.sha256(json.dumps(sorted(int(i) for i in ids), separators=(",", ":")).encode()).hexdigest()


def input_lufs_key(base, rec, real_row0, rung_kinds):
    """(Pure.) What a level record must match: the run's base, seed, rung, input kind and own training ids (ids below
    the real rows, as `pipeline_fix.model_input_lufs` reads them)."""
    own = [i for i in rec["train_ids"] if i < real_row0]
    rung = rec.get("rung", "a")
    return {"base": base, "seed": rec["seed"], "rung": rung, "kind": rung_kinds[rung], "own_ids": len(own),
            "own_ids_sha256": own_ids_sha(own)}


def input_lufs_refusal(record, key):
    """(Pure.) Why a level record can't stand for this run, or None."""
    if not isinstance(record, dict) or record.get("schema") != INPUT_LUFS_SCHEMA:
        return f"no {INPUT_LUFS} record ({INPUT_LUFS_SCHEMA})"
    diff = sorted(k for k in key if record.get(k) != key[k])
    if diff:
        return f"{INPUT_LUFS} is another run's ({diff} differ)"
    v = record.get("lufs")
    if not isinstance(v, float) or not math.isfinite(v):
        return f"{INPUT_LUFS}'s lufs is not a finite number"
    return None


def resolve_input_lufs(key, present, record, compute):
    """(Pure apart from `compute`.) The model's input level: computed when every own input is present (and then equal to
    the record, if one exists); else the record's, refused unless it matches this run. -> (lufs, where it came from)."""
    if present:
        v = float(compute())
        if record is not None:
            why = input_lufs_refusal(record, key)
            if why or abs(record["lufs"] - v) > INPUT_LUFS_TOL:
                raise SystemExit(f"the training inputs give {v!r}, not {INPUT_LUFS}'s: {why or record['lufs']!r}")
        return v, "computed from the training inputs"
    why = input_lufs_refusal(record, key)
    if why:
        raise SystemExit(f"the model's training inputs are not on this machine and {why}: the model path can't set its "
                         "input level")
    return record["lufs"], f"{INPUT_LUFS} (the training inputs are not on this machine)"


def input_lufs_doc(key, answers, present_value=None, note=None):
    """(Pure.) The record's body from stored answers.json files that computed the level ({path: (sha256, model_lufs)}):
    refused unless there is at least one and every model_lufs is equal (and equal to `present_value`, a fresh
    computation, when the inputs are on the machine)."""
    vals = {v for _, v in answers.values()}
    if not answers:
        raise SystemExit("no stored answers.json given")
    if len(vals) != 1:
        raise SystemExit(f"the stored answers disagree on model_lufs: {sorted(vals)}")
    lufs = vals.pop()
    if not isinstance(lufs, float) or not math.isfinite(lufs):
        raise SystemExit(f"model_lufs {lufs!r} is not a finite number")
    if present_value is not None and abs(present_value - lufs) > INPUT_LUFS_TOL:
        raise SystemExit(f"the training inputs give {present_value!r}, the stored answers {lufs!r}")
    return {"schema": INPUT_LUFS_SCHEMA, **key, "lufs": lufs,
            "sources": [{"answers": p, "sha256": s, "model_lufs": v} for p, (s, v) in sorted(answers.items())],
            "inputs_present": present_value is not None, "note": note,
            "rule": ("read by product_path._adopted only when one of the run's own training inputs is absent; with "
                     "them present the level is computed (pipeline_fix.model_input_lufs) and must equal this"),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


# --- the stages ---------------------------------------------------------------------------------------------------------

def _save(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=str))


def cmd_separate(args):
    """The song's window and its X-LANCE stem -> DIR/window.npz, DIR/window.json. Given --start: that window. Else the
    selector (R1 Amendment 2): the part (--part START END, from the user or research; else the whole song) separated
    once, its 10-s windows on a 1-s hop clear of the track's ends, kept when the stem holds through the window and sits
    within 12 dB of the mix, and of those the one whose tone is most typical (the medoid). The chosen window is then
    separated on its own, as every earlier read did."""
    import numpy as np
    import soundfile as sf

    from learn import direct_stems as DS
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import trusted_data as T

    out = pathlib.Path(args.out)
    sep = DS.stem_separator(T.SEP, args.device)
    n, sr = int(WINDOW_S * PS.SR), PS.SR
    dur = sf.info(args.song).duration
    rec = {"song": str(args.song), "duration_s": dur, "version": args.version}
    stereo = args.version in STEREO_VERSIONS
    if stereo:
        sep2 = StereoCentre(sep)
        rec["separator"] = ("X-LANCE gtr_mss on the stereo pair (both outputs kept), then MDX23C phantom-centre on that "
                            "stereo stem, the mean of its two outputs (xlst_mdxc)")

    def separate(a0, dur_s, mono, size=None):
        """The stem of the span [a0, a0 + dur_s) whose full mix is `mono`, -> (stem, what the separator read as mono)."""
        if args.version == "stem":
            return np.asarray(sep(mono), np.float64), mono
        if stereo:
            x = np.asarray(load_stereo(args.song, sr, a0, dur_s), np.float64)
            k = size or len(mono)
            x = np.pad(x, ((0, max(0, k - len(x))), (0, 0)))[:k]
            return np.asarray(sep2(x), np.float64), mono
        m = np.asarray(load_mix(args.song, sr, a0, dur_s, args.version), np.float64)
        if size:
            m = np.pad(m, (0, max(0, size - len(m))))[:size]
        return np.asarray(sep(m), np.float64), m

    if args.start is not None:
        start, rec["chosen_by"] = float(args.start), "given"
    else:
        span = (float(args.part[0]), float(args.part[1])) if args.part else (0.0, dur)
        starts = candidate_starts(span, dur)
        if not starts:
            raise SystemExit(f"the part {span} holds no 10-s window clear of the track's ends")
        a = starts[0]
        span_s = starts[-1] + WINDOW_S - a
        mix_span = np.asarray(PS.load_mono(args.song, sr, a, span_s), np.float64)     # the full mix: the reference
        stem_span, _ = separate(a, span_s, mix_span)
        rows = []
        for s0 in starts:
            k = int(round((s0 - a) * sr))
            st, mx = stem_span[k:k + n], mix_span[k:k + n]
            if len(st) < n:
                continue
            ok, low = steady_whole(st, sr)
            exp = float(SA.lufs(st)) - float(SA.lufs(mx))
            rows.append({"start": s0, "steady": ok, "lowest_block_db": low, "exposure_db": exp,
                         "present": exp >= -PRESENT_DB, "profile": tone_profile(st)})
        start, how = select_window(rows)
        rec.update({"chosen_by": f"selector: the medoid tone of the windows {how}", "part_s": list(span),
                    "part_from": args.part_from if args.part else "the whole song (no part named)",
                    "candidates": len(rows), "steady": sum(r["steady"] for r in rows),
                    "steady and present": sum(r["steady"] and r["present"] for r in rows),
                    "rows": [{k: v for k, v in r.items() if k != "profile"} for r in rows]})
    fit = lambda y: np.pad(y, (0, max(0, n - len(y))))[:n]           # noqa: E731
    mix = fit(np.asarray(PS.load_mono(args.song, sr, start, WINDOW_S), np.float64))
    stem, sep_mix = separate(start, WINDOW_S, mix, n)
    # `mix` stays the full (L+R)/2 window: the model's mix and its gain reference (V-real read 3), as validated; the
    # version only changes what the separator reads (`sep_mix`; for a stereo version the pair, kept as its mean), the
    # review's rule (R1 Amendment 4)
    np.savez(out / "window.npz", mix=mix.astype(np.float32), stem=stem.astype(np.float32),
             sep_mix=sep_mix.astype(np.float32))
    ok, low = steady_whole(stem, sr)
    rec.update({"start_s": start, "lufs": {"mix": float(SA.lufs(mix)), "sep_mix": float(SA.lufs(sep_mix)),
                                           "stem": float(SA.lufs(stem))},
                "window": {"steady": ok, "lowest_block_db": low,
                           "exposure_db": float(SA.lufs(stem)) - float(SA.lufs(mix))},
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    _save(out / "window.json", rec)
    print(f"SEPARATE: window at {start:.1f} s ({rec['chosen_by']}; {rec.get('candidates', 1)} candidates)")


def _adopted():
    from learn import full_controls_c3 as C3
    from learn import pipeline_fix as P

    a = json.loads((P.out_dir() / "adopted-model.json").read_text())
    loaded = [P.load_run(a["model"]["base"], sd, "best") for sd in P.SEEDS]
    if [r["model_sha256"]["best"] for _, r in loaded] != [a["model"]["sha256"][str(sd)]["best"] for sd in P.SEEDS]:
        raise SystemExit("the adopted model's runs differ from adopted-model.json")
    if not str(a.get("answer_hold", "")).startswith("C3-cabS"):
        raise SystemExit("adopted-model.json names another hold than C3-cabS, the one C4 and C3r read")
    hold = C3.hold_for("C3-cabS")
    lufs, _ = model_input_level(a["model"]["base"], loaded[0][1])
    return [n_.eval() for n_, _ in loaded], hold, lufs


def model_input_level(base, rec):
    """The model's input level for one run (`resolve_input_lufs`): its own training inputs' median loudness when they
    are all on this machine, else the sealed record `INPUT_LUFS`. -> (lufs, where it came from)."""
    from learn import pipeline_fix as P

    key = input_lufs_key(base, rec, P.REAL_ROW0, P.RUNG_KINDS)
    own = [i for i in rec["train_ids"] if i < P.REAL_ROW0]
    present = all(P.input_path(P.DATA, i, key["kind"]).exists() for i in own)
    p = P.out_dir() / INPUT_LUFS
    record = json.loads(p.read_text()) if p.exists() else None
    return resolve_input_lufs(key, present, record, lambda: P.model_input_lufs(rec))


def cmd_record_input_lufs(args):
    """Write the input-level record once (`INPUT_LUFS`) for the adopted model's first seed (the run `_adopted` reads
    the level from), from stored answers.json files that computed it; refused unless they all agree, and, when the
    training inputs are on the machine, unless they equal a fresh computation."""
    from learn import pipeline_fix as P

    out = P.out_dir() / INPUT_LUFS
    if out.exists():
        raise SystemExit(f"{out} exists: it is written once")
    a = json.loads((P.out_dir() / "adopted-model.json").read_text())
    base, seed = a["model"]["base"], P.SEEDS[0]
    rec = json.loads((P.out_dir() / "runs" / f"{base}-{seed}.json").read_text())
    key = input_lufs_key(base, rec, P.REAL_ROW0, P.RUNG_KINDS)
    own = [i for i in rec["train_ids"] if i < P.REAL_ROW0]
    present = all(P.input_path(P.DATA, i, key["kind"]).exists() for i in own)
    import hashlib

    answers = {}
    for f in args.answers:
        b = pathlib.Path(f).read_bytes()
        answers[str(pathlib.Path(f).resolve())] = (hashlib.sha256(b).hexdigest(), json.loads(b)["model_lufs"])
    doc = input_lufs_doc(key, answers, P.model_input_lufs(rec) if present else None, args.note)
    _save(out, doc)
    print(f"INPUT LUFS RECORDED: {doc['lufs']!r} for {base}-{seed} (rung {key['rung']}, {key['own_ids']} own ids), "
          f"from {len(answers)} stored answers; inputs on this machine: {present}; {out}")


def _feats(nets, x):
    import numpy as np
    import torch

    with torch.no_grad():
        X = torch.tensor(np.asarray([x], np.float32))
        hs = [torch.cat([(h := net.body(X)).mean(-1), h.std(-1)], dim=1).flatten(1)[0].numpy() for net in nets]
    return np.mean(hs, 0).tolist()


def cmd_answers(args):
    """The adopted model's answer on each amp, and the stem's floored features -> DIR/answers.json."""
    import numpy as np

    from learn import direct_existing as DE
    from learn import direct_stems as DS
    from learn import full_space as F
    from learn import local_objective as LO
    from learn import pipeline_fix as P

    d = pathlib.Path(args.dir)
    w = np.load(d / "window.npz")
    mix, stem = np.asarray(w["mix"], np.float64), np.asarray(w["stem"], np.float64)
    nets, hold, model_lufs = _adopted()
    g = DE.inference_gain_db(mix, MIX_LEVEL)
    s8, _, ls, _ = DS.step4_half(stem, mix, HALF, g)
    ms = P.A_menu_S()
    ans = {}
    for a in AMPS:
        sel, S = ms[a][args.cls]
        x, c = P.vreal_model_input(s8, ls, HALF, a, args.cls)
        r = F.readout([o[0] for o in F.run_nets(nets, [x], [c])])
        st = F.answer_settings(a, S, r["a2"], r["sw_p"], r["mics"])
        st = P.hold_outside_space(st, S, a) if hold is None else P.hold_outside_space(st, S, a, hold)
        ans[a] = {"select": sel, "settings": LO.sdict(st), "amp_p": r.get("amp_p")}
    f = _feats(nets, DS.model_input(np.maximum(s8, FLOOR_U8), np.maximum(s8, FLOOR_U8), ls, ls, HALF, EMBED_AMP,
                                    args.cls, "Dstem")[0])
    _save(d / "answers.json", {"cls": args.cls, "gain_db": g, "model_lufs": model_lufs, "answers": ans, "stem_feat": f,
                               "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"ANSWERS: {len(ans)} amps, gain {g:+.2f} dB")


def cmd_render(args):
    """Each amp's answer through the class's two stock DIs (fresh, primed, trimmed): its LUFS and its model-input mel on
    the half at the model's input gain -> DIR/renders.npz, DIR/renders.json."""
    import numpy as np

    from learn import amp_di_compare as A1
    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import direct_existing as DE
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import song_bank as B

    d = pathlib.Path(args.dir)
    ans = json.loads((d / "answers.json").read_text())
    stock = json.loads((A1.a1_dir() / "plan.json").read_text())["stock"][ans["cls"]]
    dis = [B.measure(PS.section_audio(s["di_path"], s["start_s"])).astype(np.float32) for s in stock]
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    LO._wait_cap()
    mels, rec = {}, {"stock": [s["di"] for s in stock], "lufs": {}}
    for a in AMPS:
        x = ans["answers"][a]
        st = LO.tdict(x["settings"])
        for j, di in enumerate(dis):
            y = np.asarray(AM.fresh_render(CB.new_renderer, di, x["select"], st, st), np.float64)[trim[0]:trim[1]]
            rec["lufs"].setdefault(a, []).append(float(SA.lufs(y)))
            g = DE.inference_gain_db(y, ans["model_lufs"])
            m8, _, lu, _ = DS.step4_half(y, y, HALF, g)
            mels[f"{a}_{j}"], mels[f"{a}_{j}_lufs"] = m8, np.array([lu], np.float32)
    np.savez(d / "renders.npz", **mels)
    _save(d / "renders.json", rec)
    print(f"RENDER: {2 * len(AMPS) * len(dis)} renders")


def cmd_pick(args):
    """The amp by the floored features' cosine, then the matched output gain -> DIR/preset.json."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import loudness_step as L
    from learn import pipeline_fix as P

    d = pathlib.Path(args.dir)
    ans = json.loads((d / "answers.json").read_text())
    rec = json.loads((d / "renders.json").read_text())
    z = np.load(d / "renders.npz")
    nets, _, _ = _adopted()
    cls = ans["cls"]
    feats = {a: [_feats(nets, DS.model_input(np.maximum(z[f"{a}_{j}"], FLOOR_U8), np.maximum(z[f"{a}_{j}"], FLOOR_U8),
                                             float(z[f"{a}_{j}_lufs"][0]), float(z[f"{a}_{j}_lufs"][0]), HALF, EMBED_AMP,
                                             cls, "Dstem")[0]) for j in range(len(rec["stock"]))] for a in AMPS}
    amp, dist = pick_amp(ans["stem_feat"], feats)
    tab = json.loads((P.out_dir() / "ls" / "s-table.json").read_text())["table"]
    x = ans["answers"][amp]
    g0 = float(x["settings"][L.OUTPUT])
    gain, want, short = L.matched_gain(g0, tab[amp][cls], rec["lufs"][amp])
    _save(d / "preset.json", {"amp": amp, "select": x["select"], "settings": L.with_output(x["settings"], gain),
                              "distances": dist, "output_gain": {"from": g0, "to": gain, "wanted": want, "shortfall": short},
                              "cls": cls, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"PICK: {amp} (distances {json.dumps({k: round(v, 4) for k, v in dist.items()})}); output {g0:+.1f} -> {gain:+.1f} dB")


DELAY_VOTE = 0.70                     # D1's rule on all seven bands' leave-band-out votes, at most 10% false-on (F89)
DELAY_MIX, DELAY_FEEDBACK = 0.30, 0.30  # a declared conservative default when the song research gives none (the
#                                        review: the wide draws are uniform per knob, not a musical prior); the user's
#                                        taste to confirm
DELAY_GATE = 0.10                     # the halves' peaks agree within 10%


def delay_rule(vote, halves_ms, whole_ms, knn_ms, threshold=DELAY_VOTE, gate=DELAY_GATE):
    """D1's rule (F89): on if the neighbours' on-share clears the threshold; its time the stem's cepstral peak when the
    halves agree within the gate, else the neighbours' median. -> (on, time ms or None, which time)."""
    if vote < threshold:
        return False, None, None
    a, b = halves_ms
    if abs(a / b - 1) <= gate:
        return True, whole_ms, "the stem's cepstral peak (halves agree)"
    return True, knn_ms, "the neighbours' median"


def cmd_delay(args):
    """The optional delay reader (D1, F88-F89; a candidate, rare and not yet precise): the stem's T0 delay features
    matched to E1e's clean targets of the picked amp (15 neighbours), D1's rule for on/off and time; mix and feedback
    from the song research when given (--mix, --feedback, --source), else a declared conservative default ->
    DIR/delay.json."""
    import numpy as np

    from learn import fx_reader as FX
    from learn import fx_t0 as T0

    d = pathlib.Path(args.dir)
    w = np.load(d / "window.npz")
    stem = np.asarray(w["stem"], np.float64)
    amp = json.loads((d / "preset.json").read_text())["amp"]
    z = np.load(T0.out_dir() / "features.npz")
    its, _ = T0.items()
    if [it["i"] for it in its] != list(z["i"]):
        raise SystemExit("T0's items differ from its features")
    L = [T0.labels(it["settings"]) for it in its]
    Y = {c: np.array([l_[c] for l_ in L]) for c in L[0]}
    amps = np.array([it["amp"] for it in its])
    j = [T0.FEATURES.index(f) for f in T0.OWN["delay"]]
    lib = np.where(amps == amp)[0]
    q = np.asarray(T0.features(stem), np.float64)[j][None]
    nb = lib[T0.neighbours(z["target"][lib][:, j], q)[0]]
    vote = float(np.mean(Y["don"][nb]))
    t = Y["dtime"][nb]
    t = t[np.isfinite(t)]
    knn_ms = float(2 ** np.median(t)) if len(t) else float(2 ** np.nanmedian(Y["dtime"]))
    half = len(stem) // 2
    halves = (FX.cep_pick(FX.cepstrum(stem[:half]))[0], FX.cep_pick(FX.cepstrum(stem[half:]))[0])
    whole = FX.cep_pick(FX.cepstrum(stem))[0]
    on, ms, which = delay_rule(vote, halves, whole, knn_ms)
    if (args.mix is None) != (args.feedback is None):
        raise SystemExit("delay: pass --mix and --feedback together (the song research's pair), or neither for the default")
    given = args.mix is not None
    mix, fb = (args.mix, args.feedback) if given else (DELAY_MIX, DELAY_FEEDBACK)
    src = args.source if given else "the declared default (no song research given)"
    rec = {"on": on, "vote": vote, "threshold": DELAY_VOTE, "time_ms": ms, "time_from": which,
           "mix": mix, "feedback": fb, "mix_feedback_from": src,
           "halves_ms": list(halves), "whole_ms": whole, "neighbours_ms": knn_ms, "amp": amp,
           "settings": ({"delay/delayActive": "true", "delay/delaySync": "0", "delay/delayTime": f"{ms:.1f}",
                         "delay/delayMix": f"{mix:.3f}", "delay/delayFeedback": f"{fb:.3f}"} if on else {}),
           "note": ("a candidate reader (F89), on synthetic songs: it catches about a quarter of audible delays; about 6 in 10 "
                    "of the delays it switches on are real when half the songs have one, about 3 in 10 at a quarter; "
                    "it reads on/off and time only: mix and feedback come from the song research or a declared default"),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    _save(d / "delay.json", rec)
    print(f"DELAY: {'on' if on else 'off'} (vote {vote:.2f}){f', {ms:.0f} ms from {which}' if on else ''}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("separate")
    s.add_argument("song")
    s.add_argument("--out", required=True)
    s.add_argument("--start", type=float, default=None, help="the window's start, given (unguarded)")
    s.add_argument("--part", type=float, nargs=2, metavar=("START", "END"), default=None,
                   help="the part's span in seconds (from the user or research); the selector picks the window inside")
    s.add_argument("--part-from", default="research", help="where --part came from (recorded)")
    s.add_argument("--version", choices=VERSIONS, default="stem",
                   help="what the separator reads: both channels (default), one, the side, the centre only, or "
                        "xlst_mdxc (X-LANCE on the stereo pair, then the MDX23C centre model on the CPU); the model's "
                        "mix and gain reference stay the full mix")
    s.add_argument("--device", default="mps")
    s.set_defaults(fn=cmd_separate)
    a = sub.add_parser("answers")
    a.add_argument("dir")
    a.add_argument("--cls", choices=("clean", "crunch"), required=True)
    a.set_defaults(fn=cmd_answers)
    r = sub.add_parser("render")
    r.add_argument("dir")
    r.set_defaults(fn=cmd_render)
    p = sub.add_parser("pick")
    p.add_argument("dir")
    p.set_defaults(fn=cmd_pick)
    dl = sub.add_parser("delay")
    dl.add_argument("dir")
    dl.add_argument("--mix", type=float, help="the delay mix from the song research (0-1), with --feedback")
    dl.add_argument("--feedback", type=float, help="the delay feedback from the song research (0-1), with --mix")
    dl.add_argument("--source", default="the song research", help="where --mix and --feedback came from")
    dl.set_defaults(fn=cmd_delay)
    rl = sub.add_parser("record-input-lufs", help="once: the model's input level from stored answers.json files")
    rl.add_argument("--answers", nargs="+", required=True, help="stored answers.json files that computed the level")
    rl.add_argument("--note", default=None, help="the record's provenance note")
    rl.set_defaults(fn=cmd_record_input_lufs, dir=None)
    args = ap.parse_args(argv)
    folder = getattr(args, "out", None) or args.dir
    if folder:
        os.makedirs(folder, exist_ok=True)
    args.fn(args)


if __name__ == "__main__":
    main()
