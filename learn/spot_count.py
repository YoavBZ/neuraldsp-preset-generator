"""The free count before `brd-spot` (zero renders, nothing trained): on how many songs does the window hold, away from
the middle, a guitar of its own that today's mono guitar stem has and the middle stem takes out?

    P=~/ndsp-presets/tools/msst-venv/bin/python
    $P -m learn.spot_count known --data DIR [--songs TAG,...] [--kinds KIND,...]   # built songs: mix, separate, truth
    .venv/bin/python -m learn.spot_count table --data DIR                          # how often each kind is called right
    $P -m learn.spot_count songs --out DIR                                         # the count's separations
    .venv/bin/python -m learn.spot_count count --out DIR                           # the count: totals only

The tool is the product's `product_path.StereoCentre` (X-LANCE on the stereo pair, then the MDX23C middle model), steered
as in November (`sep_s3`, `steer_xlmdxc`): the pair is rotated so that a position lands in the middle, separated, and the
stem brought to the level it has in the mono sum. Positions 0.3, 0.45, 0.6 and 1.0 on both sides.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import time

SR, N = 48000, 480000                        # the product's window: 10 s at 48 kHz
POSITIONS = (0.3, 0.45, 0.6, 1.0)
STEERS = tuple(s * p for p in POSITIONS for s in (-1, 1))
GUITAR = re.compile(r"gtr|guit", re.I)
DATA = pathlib.Path.home() / "ndsp-presets"

# The built songs. dev: the measure was made on these. held: read once with the measure as committed (21eb38df), and it
# failed its bar: a mean error of 1.17 and 1.33 songs at true counts 7 and 8, against at most 1.0. fresh: picked after
# that, for one read under a second definition (`counted`); no mix of theirs, and no other reading of these windows for
# this entry, had been seen. Four are from sessions no dev or held song uses; 4bd6164c0684 shares 03c0cbe94435's session
# at another window; the last two share one session, of which two other windows were read when the entry was picked.
# tag: (group, the second guitar's track or None for the song's own guitar at another window, a true second take or None)
SONGS = {
    "14561c71fa72": ("dev", "10_ElecGtr2.wav", None),
    "930e10fee400": ("dev", "09_ElecGtr3.wav", None),
    "40b507b96621": ("dev", "GTR 2 Amp M80-Norm_01-01.wav", None),
    "535de94945fc": ("dev", "GTR 2 Amp M 80_02.wav", None),
    "8da9edcc41ca": ("dev", "GTR 1 Amp M80.1-Norm_01-01.wav", None),
    "8e2aa53f8d9f": ("dev", None, None),
    "5979ba307dfb": ("dev", "27_ElecGtr3.wav", None),
    "be845a7cf64b": ("held", "10_ElecGtr2.wav", "16_ElecGtr3DT.wav"),     # its second guitar has a true second take too
    "03c0cbe94435": ("held", "23_ElecGtr1Mic1.wav", None),
    "96806dfa7891": ("held", "58_ElecGtr08Mic1.wav", "31_ElecGtr01DTMic1.wav"),
    "de6d05f8ffd8": ("held", "23_ElecGtr4Mic1.wav", None),
    "2c446aef621c": ("held", None, None),
    "f6524a629b7e": ("held", None, None),
    "abc49f27f30c": ("held", "GTR 2 Amp M80-Norm_02-01.wav", None),
    "5828a3d67d41": ("fresh", None, None),
    "9ba19e63ee58": ("fresh", None, None),
    "d475e286597d": ("fresh", None, None),
    "ef92319b966b": ("fresh", None, None),
    "4bd6164c0684": ("fresh", "28_ElecGtr2Mic1.wav", None),
    "4d65a816cc27": ("fresh", "23_ElecGtr6.wav", None),
    "d505ff40a9f3": ("fresh", "19_ElecGtr3.wav", None),
}
CRUNCH_SESSIONS = {                              # a plugin-made song's lender session: its folder, a lead voice
    "Forkupines_SugarFaith_Full": ("datasets/cambridge/Forkupines_SugarFaith_Full", "41_LeadVox.wav"),
    "Hazael_AMiLado_Full": ("datasets-set5/Hazael - A Mi Lado/Hazael_AMiLado_Full", "27_Vox2.wav"),
}
SECOND_TAKE = {"be845a7cf64b": "12_ElecGtr2DT.wav"}        # a true second take of the second guitar ("pair-real")
LOUD_DB, QUIET_DB, FAR_DB = -3.0, -10.0, -25.0       # the second guitar against the song's, both in the mono sum
KINDS = ("one", "one-room", "one-wide", "one-record", "double", "own-side", "mono", "far-under",
         "loud-a", "loud-b", "quiet-a", "quiet-b", "record-loud", "record-quiet", "side-pair", "swap",
         "pair-real")


# --- the pure parts -------------------------------------------------------------------------------------------------------

def kinds_of(tag):
    """(Pure.) The kinds one song is built in: the mono song on every fourth, the far quieter guitar on every second."""
    i = list(SONGS).index(tag)
    return tuple(k for k in KINDS if not (k == "mono" and i % 4) and not (k == "far-under" and i % 2)
                 and not (k == "pair-real" and tag not in SECOND_TAKE))


def recipe(tag, kind):
    """(Pure.) What one built mix holds. -> {"t": the song's guitar's positions, "g": [(position, dB)] of the second
    guitar, "room": dB or None, "wide": "echo" | "chorus" | None, "record": bool, "mono": bool}. The positions rotate
    over the songs, so that each kind meets every distance and both sides."""
    i = list(SONGS).index(tag)
    s = 1 if (i // 2 + KINDS.index(kind)) % 2 else -1
    r = {"t": [0.0], "g": [], "room": None, "wide": None, "record": False, "mono": False}
    loud, quiet = ((0.3, 0.6), (0.45, 1.0)) if i % 2 == 0 else ((0.45, 1.0), (0.3, 0.6))
    if kind == "one-room":
        r["room"] = -8.0
    elif kind == "one-wide":
        r["wide"] = "echo" if i % 2 == 0 else "chorus"
    elif kind == "one-record":
        r.update(room=-12.0, record=True)
    elif kind == "double":
        r["t"] = [-0.7, 0.7]
    elif kind == "own-side":
        r["t"] = [s * (0.3, 0.6, 1.0)[i % 3]]
    elif kind == "mono":
        r.update(g=[(0.6 * s, LOUD_DB)], mono=True)
    elif kind == "far-under":
        r["g"] = [(0.6 * s, FAR_DB)]
    elif kind in ("loud-a", "loud-b"):
        r["g"] = [(s * loud[kind == "loud-b"], LOUD_DB)]
    elif kind in ("quiet-a", "quiet-b"):
        r["g"] = [(s * quiet[kind == "quiet-b"], QUIET_DB)]
    elif kind in ("record-loud", "record-quiet"):
        r.update(g=[(s * (0.45, 0.6, 1.0)[(i + (kind == "record-quiet")) % 3],
                     LOUD_DB if kind == "record-loud" else QUIET_DB)], room=-12.0, record=True)
    elif kind in ("side-pair", "pair-real"):
        r["g"] = [(-0.8, LOUD_DB), (0.8, LOUD_DB)]
    elif kind == "swap":
        r.update(t=[0.6 * s], g=[(0.0, LOUD_DB)])
    return r


# --- the measure ----------------------------------------------------------------------------------------------------------
#
# From first principles, what a side stem holds is one of these:
# - **the middle guitar itself** (its reverb, an echo, what the tool lets through): a filter of the middle stem. So the
#   part of the side stem that no filter of the middle stem gives (each bin, from one frame ahead to half a second back)
#   is taken as its OWN part; a reverb or an echo leaves little of it.
# - **a widened or doubled middle guitar** (chorus, a second take): no fixed filter, but its levels rise and fall with the
#   middle stem's in every band. So a side whose level curves FOLLOW the middle's is not a guitar of its own.
# - **a guitar of its own**: neither. It counts as far as today's stem holds it and the middle stem does not, so its own
#   part is measured in what is left of today's stem once every filter of the middle stem is taken out of it.
# - **the only, or the louder, guitar**: then the middle stem has lost it, and is far under today's stem (KEEP).
# Levels are against the middle stem, about as loudness weighs the bands, 100 Hz to 5 kHz.

FS = SR // 2                                     # the stored stems
NFFT, HOP = 2048, 512                            # 85 ms, 21 ms
TAPS = range(-1, 24)                             # one frame ahead to half a second back
KEEP_DB = 3.0                                    # the plan's switch: the middle stem less than 3 dB under today's
# The edges, from the seven dev songs' built mixes only (2026-12-31), before any held mix was read.
OWN_DB, OWN_MAYBE_DB = -10.5, -14.5              # one side's own part: a yes from the first, unclear down to the second
PAIR_DB, PAIR_MAYBE_DB = -8.0, -10.5             # a part on both sides, which steering to one side does not show
FOLLOW_MAX = 0.6                                 # above it the side follows the middle: the same playing
TIE_DB = 1.5                                     # positions this close to the best are told apart by "at"


def _stft(x):
    from scipy.signal import stft

    return stft(x, FS, nperseg=NFFT, noverlap=NFFT - HOP, boundary=None, padded=False)[2]


def _bands(per, lo, hi):
    """Bands `per` to the octave from lo to hi Hz: [bins], and the weight of each (about LUFS's own curve)."""
    import numpy as np

    f = np.arange(NFFT // 2 + 1) * FS / NFFT
    e = lo * 2 ** (np.arange(0, int(per * math.log2(hi / lo)) + 1) / per)
    b = [i for i in (np.where((f >= x) & (f < y))[0] for x, y in zip(e[:-1], e[1:])) if len(i)]
    c = np.log([f[i].mean() for i in b])
    return b, 10 ** (np.interp(c, np.log([100, 1000, 2500]), [-1, 0, 4]) / 10)


def _powers(Z, bands, w):
    import numpy as np

    return np.stack([(np.abs(Z[i]) ** 2).sum(0) * k for i, k in zip(bands, w)])


def beyond_filter(M, Y, bins):
    """Y less the best filter of M, bin by bin (least squares over TAPS, a light ridge). -> the rest, same shape."""
    import numpy as np

    out = np.zeros_like(Y)
    T = M.shape[1]
    for f in bins:
        X = np.zeros((T, len(TAPS)), complex)
        for j, k in enumerate(TAPS):
            if k >= 0:
                X[k:, j] = M[f][:T - k]
            else:
                X[:k, j] = M[f][-k:]
        G = X.conj().T @ X
        G += np.eye(len(TAPS)) * (1e-3 * np.trace(G).real / len(TAPS) + 1e-18)
        out[f] = Y[f] - X @ np.linalg.solve(G, X.conj().T @ Y[f])
    return out


def follows(P, Q, floor_db=30.0, lags=3):
    """How far Q's level curves follow P's: the bands' correlation of levels in dB (floored `floor_db` under each band's
    loudest), weighted by both loudnesses, at the best lag within 3 frames (64 ms). -> -1 to 1."""
    import numpy as np

    if not (P.any() and Q.any()):
        return 0.0
    A, B = (10 * np.log10(np.maximum(x, x.max() * 1e-5)) for x in (P, Q))
    A, B = (np.maximum(x, x.max(1, keepdims=True) - floor_db) for x in (A, B))
    w = np.sqrt(P.sum(1) ** 0.6 * Q.sum(1) ** 0.6)
    best, n = -1.0, A.shape[1]
    for k in range(-lags, lags + 1):
        a, b = A[:, max(0, k):n + min(0, k)], B[:, max(0, -k):n + min(0, -k)]
        a, b = a - a.mean(1, keepdims=True), b - b.mean(1, keepdims=True)
        c = (a * b).sum(1) / np.sqrt((a * a).sum(1) * (b * b).sum(1) + 1e-9)
        best = max(best, float((w * c).sum() / w.sum()))
    return best


def measure(stems, lufs):
    """The numbers the call reads. stems: {name: 24 kHz samples}; lufs: {name: LUFS}. -> {"keep": the middle stem against
    today's, LUFS; "own": {position: its own part in today's stem and not in the middle's, dB against the middle stem};
    "follows": {position: how far it follows the middle}; "at": {position: its own part as heard when steered there, dB};
    "sides": the sides stem's own part; "sides_follow": how far that stem follows the middle; "gone": all of today's
    stem's own part, wherever it sits; both dB}."""
    import numpy as np

    from learn import sep_s3 as S3

    db = lambda e: 10 * math.log10(e + 1e-20)                                                          # noqa: E731
    third, wt = _bands(3, 100.0, 5100.0)
    sixth, ws = _bands(6, 90.0, 6000.0)
    bins = np.concatenate(third)
    Z = {k: _stft(np.asarray(x, np.float64)) for k, x in stems.items()}
    M = Z["middle"]
    em = float(_powers(M, third, wt).sum())
    PM, A = _powers(M, sixth, ws), beyond_filter(M, Z["today"], bins)
    level = lambda X: db(float(_powers(X, third, wt).sum())) - db(em)                                  # noqa: E731
    out = {"keep": lufs["middle"] - lufs["today"], "own": {}, "follows": {}, "at": {}, "gone": level(A),
           "sides": level(beyond_filter(M, Z["sides"], bins)), "sides_follow": follows(PM, _powers(Z["sides"], sixth, ws))}
    for p in STEERS:
        s = Z[stem_name(p)]
        R, O = beyond_filter(M, s, bins), np.zeros_like(s)
        for i in third:                                          # what of it is in today's own part: one real gain a band
            c = np.vdot(R[i], A[i]).real / (np.vdot(R[i], R[i]).real + 1e-20)
            O[i] = max(0.0, c) * R[i]
        out["own"][p], out["at"][p] = level(O), level(R) - 20 * math.log10(math.cos(S3.steer_phi(p)))
        out["follows"][p] = follows(PM, _powers(s, sixth, ws))
    return out


def call(m, shift=0.0):
    """(Pure.) One window's call. -> {"call": "yes" | "unclear" | "no" | "side", "at": a distance, "both" or None,
    "switch": would the plan's switch take the middle stem}. side: the middle stem has lost half of today's stem or more,
    so the only or the louder guitar sits away from the middle, or is doubled or widened: the switch keeps today's stem
    and the window is not counted as a yes. shift (dB) moves both edges, to read how much the count hangs on them."""
    switch = m["keep"] > -KEEP_DB
    ps = [p for p in m["own"] if m["follows"][p] <= FOLLOW_MAX]
    best = max((m["own"][p] for p in ps), default=-300.0)
    pair = min(m["sides"], m["gone"]) if m["sides_follow"] <= FOLLOW_MAX else -300.0
    at = None
    if ps and best >= OWN_DB + shift:
        at = abs(max((p for p in ps if m["own"][p] >= best - TIE_DB), key=lambda p: m["at"][p]))
    elif pair >= PAIR_DB + shift:
        at = "both"
    if not switch:
        return {"call": "side", "at": None, "switch": False}
    if at is not None:
        return {"call": "yes", "at": at, "switch": True}
    maybe = best >= OWN_MAYBE_DB + shift or pair >= PAIR_MAYBE_DB + shift
    return {"call": "unclear" if maybe else "no", "at": None, "switch": True}


AUDIBLE_DB, SILENT_DB, OUT_DB, STAYS_DB = -10.0, -16.0, 6.0, 3.0


def truth(kind, true):
    """(Pure.) What a built mix's right call is, from the parts it was made of. true: `part_levels` of each stem, or None
    with no second guitar. yes: the second guitar is in today's stem within 10 dB of what the middle stem holds of the
    song's guitar, and the middle stem takes 6 dB or more of it out. no: there is none, or it is 16 dB or more under, or
    it stays (3 dB or less goes). either: between those. side: the song's own guitar sits at the side or is doubled."""
    if kind in ("double", "own-side", "swap"):
        return "side"
    if true is None:
        return "no"
    beside, out = true["today"][1] - true["middle"][0], true["today"][1] - true["middle"][1]
    if beside >= AUDIBLE_DB and out >= OUT_DB:
        return "yes"
    return "no" if beside <= SILENT_DB or out <= STAYS_DB else "either"


def counted(t, switch):
    """(Pure.) The second definition of a true one (2026-12-31, chosen AFTER the first held read, which failed): `truth`'s
    yes, on a window where the plan's switch takes the middle stem; only there does the entry change a preset. A yes on
    any other window is "kept": the switch keeps today's stem, and it is one of the others."""
    return "kept" if t == "yes" and not switch else t


def count_odds(n, yes, no, songs=11):
    """(Pure.) What the count does when n of `songs` are true ones, each song apart. yes, no: {"yes": chance, "unclear":
    chance} for a true one and for another one. -> the estimate's mean error in songs, the chance that it is within 1 of n,
    and the chances of each reading (`reading`)."""
    odds = {(0, 0): 1.0}
    for i in range(songs):
        r = yes if i < n else no
        nxt = {}
        for (y, u), q in odds.items():
            for k, w in (((y + 1, u), r["yes"]), ((y, u + 1), r["unclear"]), ((y, u), 1 - r["yes"] - r["unclear"])):
                nxt[k] = nxt.get(k, 0.0) + q * w
        odds = nxt
    out = {"error": sum(q * abs(y + u / 2 - n) for (y, u), q in odds.items()),
           "within 1": sum(q for (y, u), q in odds.items() if abs(y + u / 2 - n) <= 1)}
    for name in ("7 or more", "6 or fewer", "open"):
        out[name] = sum(q for (y, u), q in odds.items() if reading(y, u) == name)
    return out


def reading(yes, unclear):
    """(Pure.) The gate's reading of a count: the unclear windows can only leave it open, never decide it."""
    return "7 or more" if yes >= 7 else "6 or fewer" if yes + unclear <= 6 else "open"


GOOD_ENOUGH = 1.0                                # on the held songs: a mean error of at most 1 song at true counts 4 to 8,
                                                 # around the gate's edge between 6 and 7. Else no released song is opened


def totals(measures):
    """(Pure.) The count's whole output: totals over the windows, nothing about any one of them."""
    from collections import Counter

    c = [call(m) for m in measures]
    left = sorted(-m["keep"] for m in measures)
    n = len(left)
    q = lambda f: round(left[min(n - 1, int(f * (n - 1) + 0.5))], 1)                                   # noqa: E731
    yes, unclear = (sum(x["call"] == k for x in c) for k in ("yes", "unclear"))
    return {"windows": n, "calls": dict(Counter(x["call"] for x in c)), "estimate": yes + unclear / 2,
            "reading": reading(yes, unclear),
            "yes, by distance": {str(k): v for k, v in sorted(Counter(x["at"] for x in c if x["call"] == "yes").items(),
                                                              key=lambda kv: str(kv[0]))},
            "the switch takes the middle stem": sum(x["switch"] for x in c),
            "level that leaves, dB (least, quarter, middle, three quarters, most)": [q(f) for f in (0, .25, .5, .75, 1)],
            "yes if the edges sat 1.5 dB lower, higher": [sum(call(m, d)["call"] == "yes" for m in measures)
                                                          for d in (-1.5, 1.5)]}


# --- the built mixes ------------------------------------------------------------------------------------------------------

def _db(g):
    return 10 ** (g / 20)


def _lu(x):
    from learn import song_aug as SA

    return float(SA.lufs(x))


def second_take(y, seed):
    """A made second take (the flow audit's): the delay wanders between 12 and 28 ms, within about 6 cents."""
    import numpy as np
    from scipy import ndimage
    from scipy.interpolate import PchipInterpolator

    r = np.random.default_rng(seed)
    k = np.arange(0, N / SR + 1.5, 1.5)
    w = PchipInterpolator(k, r.uniform(-1, 1, len(k)))(np.arange(N) / SR)
    d = 0.020 + w * min(0.008, 0.0035 / (np.abs(np.diff(w)).max() * SR))
    return ndimage.map_coordinates(y, [np.arange(N) - d * SR], order=3, mode="constant")


def room(y, seed):
    """A made stereo room (the flow audit's): two unlike noise tails, 200 Hz to 6 kHz, RT60 1.1 s, 20 ms before it."""
    import numpy as np
    from scipy import signal

    r, n = np.random.default_rng(seed), int(1.5 * SR)
    sos = signal.butter(2, [200, 6000], "band", fs=SR, output="sos")
    out = []
    for _ in range(2):
        h = signal.sosfilt(sos, r.standard_normal(n)) * 10 ** (-3 * np.arange(n) / SR / 1.1)
        out.append(np.concatenate([np.zeros(int(0.020 * SR)), signal.fftconvolve(y, h)])[:N])
    return out


def wide(y, how):
    """A stereo effect of the one guitar alone. echo: repeats left, right, left (380 ms apart, 6 dB down each, the first
    8 dB under it). chorus: two copies whose delays swing against each other (7 ms, 2.5 ms deep, 0.8 Hz), 4 dB under."""
    import numpy as np
    from scipy import ndimage

    L, R = np.zeros(N), np.zeros(N)
    if how == "echo":
        for i in range(1, 5):
            k = int(0.380 * SR) * i
            (L if i % 2 else R)[k:] += y[:N - k] * _db(-2.0 - 6.0 * (i - 1))       # -8 dB in the mono sum
        return [L, R]
    t = np.arange(N) / SR
    for c, sgn in ((L, 1), (R, -1)):
        d = 0.007 + sgn * 0.0025 * np.sin(2 * np.pi * 0.8 * t)
        c += ndimage.map_coordinates(y, [np.arange(N) - d * SR], order=3, mode="constant") * _db(-4.0)
    return [L, R]


def limited(L_, R_, drive_db=6.0, ceil=10 ** (-1 / 20)):
    """The flow audit's look-ahead limiter on the finished mix: its loudest peak turned down 6 dB. -> (L, R)."""
    import numpy as np
    from scipy import ndimage

    pk, la, rel = np.maximum(np.abs(L_), np.abs(R_)), int(0.002 * SR), math.exp(-1 / (0.080 * SR))
    g = _db(drive_db) * ceil / pk.max()
    need = ndimage.minimum_filter1d(np.minimum(1.0, ceil / np.maximum(pk * g, 1e-9)), 2 * la + 1)
    gr, e = np.empty(N), 1.0
    for i, v in enumerate(need):
        up = 1 - (1 - e) * rel
        e = v if v < e else min(up, v)
        gr[i] = e
    gr = ndimage.uniform_filter1d(gr, la + 1) * g
    return np.clip(L_ * gr, -ceil, ceil), np.clip(R_ * gr, -ceil, ceil)


def _track(path, start_s):
    from learn import sep_s0 as S0

    return S0.load_track(path, start_s, SR)[0][:N].mean(1)


def _busiest(path, avoid):
    """The track's 10-s window with the most frames within 15 dB of its loud ones, 10 s clear of `avoid`. -> start, s."""
    import numpy as np
    import soundfile as sf

    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    f = int(0.1 * sr)
    k = len(x) // f
    d = 10 * np.log10(np.mean(x.mean(1)[:k * f].reshape(k, f).astype(float) ** 2, 1) + 1e-12)
    on, best = d > np.percentile(d, 95) - 15, (-1.0, 0)
    for s in range(0, len(d) - 101, 10):
        if avoid is None or abs(s / 10 - avoid) >= 10:
            a = float(on[s:s + 100].mean())
            best = (a, s) if a > best[0] + 1e-9 else best
    return best[1] / 10


def song_parts(tag):
    """One built song's parts: {"t": its guitar alone, "g": the second guitar, "take": a true second take or None, "bk":
    the backing with no other guitar in it [N, 2], "vox": a lead voice or None, "place": its stored place}."""
    import numpy as np

    from learn import sep_s0 as S0
    from learn import trusted_data as T

    _, second, take = SONGS[tag]
    if (DATA / "board-realamp/songs" / tag).exists():
        root = DATA / "board-realamp"
        s = json.loads((root / "intake.json").read_text())["songs"][tag]
        d, start, vox = pathlib.Path(s["session_dir"]), float(s["start_s"]), s["files"]["vocals"]
        place = json.loads((root / "songs" / tag / "place.json").read_text())
        kb, bk, whole = T.pan_fold(0.0) / S0.pan(0.0)[0], np.zeros((N, 2)), np.zeros((N, 2))
        for n in s["backing_tracks"]:
            x, ch = S0.load_track(d / n, start, SR)
            p = place["pans"].get(n, place["pans"].get(n.rsplit("/", 1)[-1]))
            y = x[:, :2] if ch > 1 or p == "stereo" else np.stack([x[:, 0] * q * kb for q in S0.pan(p)], 1)
            whole += y
            if not GUITAR.search(n.rsplit("/", 1)[-1]):
                bk += y
        stored = np.load(root / "songs" / tag / "backing.npy")
        if np.abs(whole - stored).max() > 1e-3 * np.abs(stored).max():
            raise SystemExit(f"{tag}: the backing built from its tracks is not the stored one")
        own = next(p for p in sorted(d.rglob("*.wav")) if p.name == s["files"]["amps"][0].rsplit("/", 1)[-1])
    else:                                                   # a plugin-made song of the crunch board: no guitar in its backing
        root = DATA / "board-dyn/crunch"
        place = json.loads((root / "songs" / tag / "place.json").read_text())
        le = place["lender"]
        folder, voice = CRUNCH_SESSIONS[le["session"].rsplit("/", 1)[-1]]
        d, vox = DATA / "references" / folder, [voice]
        start = float(le["start_s"]) if le.get("start_s") is not None else float(le["section"].rsplit("@", 1)[1])
        bk, own = np.load(root / "songs" / tag / "backing.npy").astype(np.float64)[:N], None
    find = {p.name: p for p in sorted(d.rglob("*.wav"))}
    g = _track(find[second], start) if second else _track(own, _busiest(own, start))
    out = {"t": np.load(root / "truth" / tag / "guitar.npy").astype(np.float64)[:N], "g": g, "bk": bk, "place": place,
           "take": _track(find[take], start) if take else None, "vox": None,
           "g2": _track(find[SECOND_TAKE[tag]], start) if tag in SECOND_TAKE else None}
    if vox:
        v = find[vox[0].rsplit("/", 1)[-1]]
        out["vox"] = _track(v, _busiest(v, None))
    return out


def build(parts, r, seed, real_pair=False):
    """One built mix (real_pair: the second guitar's other side is its true second take, not a made one). -> (the song
    [N, 2], the song's guitar in its mono sum, the second guitar in its mono sum), the last two
    under the mix's own gain."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import song_aug as SA

    p = parts["place"]
    mid = lambda x: (x[0] + x[1]) / 2                                                                   # noqa: E731
    t, _ = P.dfix_level(parts["t"], p["target_lufs"], SA.lufs)
    if len(r["t"]) == 2:
        k = parts["take"]
        k = second_take(t, seed) if k is None else P.dfix_level(k, p["target_lufs"], SA.lufs)[0]
        a, b = L.place(t, r["t"][0]), L.place(k, r["t"][1])
        T = [a[0] + b[0], a[1] + b[1]]
    else:
        T = list(L.place(t, r["t"][0]))
    k = _db(p["target_lufs"] - _lu(mid(T)))
    T = [x * k for x in T]                                                      # as loud in the mono sum wherever it sits
    lt = p["target_lufs"]
    G = [np.zeros(N), np.zeros(N)]
    for j, (pos, level) in enumerate(r["g"]):
        y = parts["g"] if j == 0 else parts["g2"] if real_pair else second_take(parts["g"], seed + 5)
        a = L.place(y, pos)
        k = _db(lt + level - 3.0 * (len(r["g"]) - 1) - _lu(mid(a)))
        G = [G[0] + a[0] * k, G[1] + a[1] * k]
    if r["room"] is not None:
        for X, sd in ((T, seed + 1), (G, seed + 2)):
            if np.any(X[0]):
                w = room(mid(X), sd)
                k = _db(_lu(mid(X)) + r["room"] - _lu(mid(w)))
                X[0], X[1] = X[0] + w[0] * k, X[1] + w[1] * k
    if r["wide"]:
        w = wide(mid(T), r["wide"])
        T = [T[0] + w[0], T[1] + w[1]]
    gb, bk = _db(p["gains_db"]["gb"]), parts["bk"]
    X = [T[c] + G[c] + bk[:, c] * gb for c in (0, 1)]
    if r["record"] and parts["vox"] is not None:
        v = parts["vox"] * _db(_lu(mid(X)) - 4.0 - _lu(parts["vox"]))
        X = [x + v for x in X]
    ga = _db(-14.0 - _lu(mid(X)))
    X = [x * ga for x in X]
    m = L.master({"L": X[0], "R": X[1], "target": mid(T) * ga, "guitars": mid(G) * ga}, True,
                 DS.master_draw(p["master_example"])[1], SR) if (p["mastered"] or r["record"]) else \
        {"L": X[0], "R": X[1], "target": mid(T) * ga, "guitars": mid(G) * ga}
    l, rr = m["L"], m["R"]
    if r["record"]:
        l, rr = limited(l, rr)
    if r["mono"]:
        l = rr = (l + rr) / 2
    return np.stack([l, rr], 1), m["target"], m["guitars"]


# --- the separations ------------------------------------------------------------------------------------------------------

class Tool:
    """`product_path.StereoCentre`, steered (`sep_s3.cmd_steer`'s steer_xlmdxc). The middle model runs on MPS (equal to
    its CPU run to -130 dB, read on one built song); both nets are the hash-checked ones."""

    def __init__(self, device="mps"):
        from learn import direct_stems as DS
        from learn import stereo_side_screen as SSS

        self.device, self.xl, self.mid = device, DS.XLanceG(device, threads=4), SSS.Centre()
        self.mid.model.to(device)

    def _xl(self, x2):
        import numpy as np

        from learn import direct_stems as DS
        from learn import separator_screen as SCR

        n = x2.shape[1]
        return np.stack([SCR.to48(c, n) for c in DS.xl_run_chunked(self.xl._f, np.stack([SCR.to44(c) for c in x2]))])

    def today(self, x):
        """[N, 2] -> today's stem: X-LANCE on the mono sum."""
        import numpy as np

        return self._xl(np.stack([x.mean(1)] * 2)).mean(0)

    def sides(self, x):
        """[N, 2] -> the guitars in half the difference of the channels: nothing that sits in the middle is in it."""
        import numpy as np

        return self._xl(np.stack([(x[:, 0] - x[:, 1]) / 2] * 2)).mean(0)

    def at(self, x, p):
        """[N, 2] -> the stem of what sits at position p, at the level it has in the mono sum."""
        import numpy as np
        import torch
        from utils.model_utils import demix

        from learn import separator_screen as SCR
        from learn import sep_s3 as S3

        phi = S3.steer_phi(p)
        st = self._xl(np.stack(S3.rotate(x[:, 0], x[:, 1], phi)))
        self.mid.config.inference.num_overlap = self.mid.overlap
        y = np.stack([SCR.to44(np.asarray(c, np.float64)) for c in st]).astype(np.float32)
        with torch.no_grad():
            o = demix(self.mid.config, self.mid.model, y, torch.device(self.device), "mdx23c", pbar=False)["similarity"]
        if self.device == "mps":
            torch.mps.empty_cache()
        return S3.steered_stem(np.stack([SCR.to48(o[c], x.shape[0]) for c in range(2)]).mean(0), phi)


def stem_name(p):
    return "middle" if p == 0 else f"side{p:+.2f}"


def separate_all(tool, x):
    """[N, 2] -> {"today", "sides", "middle", "side-0.30", ...}: every stem the measure reads."""
    out = {"today": tool.today(x), "sides": tool.sides(x)}
    for p in (0.0, *STEERS):
        out[stem_name(p)] = tool.at(x, p)
    return out


def write_stems(d, stems):
    """The stems at 24 kHz, 16 bits (the measure reads them under 10 kHz), and their loudness as separated."""
    import soundfile as sf
    from scipy.signal import resample_poly

    d.mkdir(parents=True, exist_ok=True)
    for k, x in stems.items():
        sf.write(d / f"{k}.flac", resample_poly(x, 1, 2).clip(-1, 1), SR // 2, subtype="PCM_16")
    return {k: _lu(x) for k, x in stems.items()}


def guards():
    import shutil
    import subprocess

    if shutil.disk_usage(DATA).free < 16e9:
        raise SystemExit("DISK GUARD: under 16 GB free")
    # by the programs' own names: `pgrep -f` also finds a command that only mentions the server (a watcher's grep did)
    names = subprocess.run(["ps", "-axo", "comm="], capture_output=True, text=True).stdout.splitlines()
    if any("render_server" in n.rsplit("/", 1)[-1] for n in names):
        raise SystemExit("something renders: separations wait")


def part_levels(stem, t, g):
    """How much of the song's guitar and of the second guitar a stem holds: each third of an octave, the two guitars
    fitted to it together (one complex gain each). -> (the song's guitar in it, the second in it, LUFS)."""
    import numpy as np
    from scipy.signal import istft, stft

    kw = {"fs": SR, "nperseg": 4096, "noverlap": 3072}
    Z, T, G = (stft(x, **kw)[2] for x in (stem, t, g))
    f = np.arange(Z.shape[0]) * SR / 4096
    A, B = np.zeros_like(Z), np.zeros_like(Z)
    e = np.concatenate([[0.0], 60 * 2 ** (np.arange(0, 26) / 3)])
    for a, b in zip(e[:-1], e[1:]):
        i = (f >= a) & (f < b)
        X = np.stack([T[i].ravel(), G[i].ravel()], 1)
        c = np.linalg.lstsq(X, Z[i].ravel(), rcond=1e-6)[0]
        A[i], B[i] = c[0] * T[i], c[1] * G[i]
    return tuple(_lu(istft(q, **{"fs": SR, "nperseg": 4096, "noverlap": 3072})[1][:N]) for q in (A, B))


def cmd_known(args):
    import numpy as np

    tool, root = None, pathlib.Path(args.data)
    for tag in (args.songs.split(",") if args.songs else SONGS):
        parts = None
        for kind in (args.kinds.split(",") if args.kinds else kinds_of(tag)):
            d = root / tag / kind
            if (d / "sides.flac").exists() and (d / "mix.json").exists():
                continue
            guards()
            t0 = time.time()
            tool, parts = tool or Tool(), parts or song_parts(tag)
            r = recipe(tag, kind)
            x, t, g = build(parts, r, int(tag[:8], 16), kind == "pair-real")
            if (d / "mix.json").exists():                    # built before the sides stem was read: only that is added
                old = json.loads((d / "mix.json").read_text())
                if abs(old["mix"]["lufs"] - _lu(x.mean(1))) > 1e-6 or old["recipe"] != json.loads(json.dumps(r)):
                    raise SystemExit(f"{tag}/{kind}: the mix built again is not the stored one")
                old["lufs"].update(write_stems(d, {"sides": tool.sides(x)}))
                (d / "mix.json").write_text(json.dumps(old, indent=1))
                print(tag, kind, "sides added", round(time.time() - t0, 1), "s", flush=True)
                continue
            stems = separate_all(tool, x)
            rec = {"tag": tag, "kind": kind, "group": SONGS[tag][0], "recipe": r, "lufs": write_stems(d, stems),
                   "true": {k: part_levels(v, t, g) for k, v in stems.items()} if np.any(g) else None,
                   "mix": {"lufs": _lu(x.mean(1)), "t": _lu(t), "g": _lu(g) if np.any(g) else None}}
            (d / "mix.json").write_text(json.dumps(rec, indent=1))
            print(tag, kind, r["t"], r["g"], {k: round(v, 1) for k, v in rec["lufs"].items()}, round(time.time() - t0, 1),
                  "s", flush=True)
    print("KNOWN DONE")


def cmd_table(args):
    """How often each kind is called right, dev and held songs apart."""
    import soundfile as sf

    root = pathlib.Path(args.data)
    for group in args.groups.split(","):
        rows = []
        for tag in (t for t in SONGS if SONGS[t][0] == group):
            for kind in kinds_of(tag):
                d = root / tag / kind
                j = json.loads((d / "mix.json").read_text())
                if j["recipe"] != json.loads(json.dumps(recipe(tag, kind))):
                    raise SystemExit(f"{tag}/{kind}: another recipe")
                m = measure({p.stem: sf.read(p)[0] for p in d.glob("*.flac")}, j["lufs"])
                c, t = call(m), truth(kind, j["true"])
                rows.append((tag, kind, counted(t, c["switch"]) if group == "fresh" else t, c, m, j))
        print(f"\n== {group}: {len({r[0] for r in rows})} songs, {len(rows)} mixes. right call -> called")
        for kind in KINDS:
            for t in ("yes", "either", "kept", "no", "side"):
                got = [r[3]["call"] for r in rows if r[1] == kind and r[2] == t]
                if got:
                    print(f"{kind:13s} {t:6s} n {len(got)}  " + "  ".join(f"{c} {got.count(c)}" for c in
                                                                       ("yes", "unclear", "no", "side")))
        rate = {}
        pools = {"yes": ("yes",), "no": ("no",), "side": ("side",)}
        if group == "fresh":                                     # the second definition: every other window is a "not one"
            pools["other"] = ("no", "side", "kept")
        for t, ts in pools.items():
            got = [r[3]["call"] for r in rows if r[2] in ts]
            rate[t] = {c: got.count(c) / len(got) for c in ("yes", "unclear", "no", "side")}
            print(f"all that are {t}: n {len(got)} " + ", ".join(f"{c} {v:.2f}" for c, v in rate[t].items()))
        far = [(abs(r[5]["recipe"]["g"][0][0]), r[3]["at"]) for r in rows if r[2] == "yes" and r[3]["call"] == "yes"
               and len(r[5]["recipe"]["g"]) == 1]
        near = {p: q for p, q in zip(POSITIONS, ((0.3, 0.45), (0.3, 0.45, 0.6), (0.45, 0.6), (1.0,)))}
        print(f"distance right {sum(a == b for a, b in far)} of {len(far)}, right or next to it "
              f"{sum(b in near[a] for a, b in far)}")
        worst = 0.0
        for t in ("no", "other") if group == "fresh" else ("no",):          # fresh: a pass needs both
            for n in range(4, 9):
                o = count_odds(n, rate["yes"], rate[t])
                worst = max(worst, o["error"])
                print(f"true count {n} of 11, the rest as all that are {t}: "
                      + ", ".join(f"{k} {v:.2f}" for k, v in o.items()))
        print("good enough to count:", worst <= GOOD_ENOUGH)
        if args.rows:
            for tag, kind, t, c, m, j in rows:
                if t != "either" and c["call"] != t:
                    print(f"  {tag} {kind}: is {t}, called {c['call']}; own {max(m['own'].values()):.1f}, sides "
                          f"{m['sides']:.1f}, gone {m['gone']:.1f}, keep {m['keep']:.1f}, g {j['recipe']['g']}")


# --- the count's own windows ----------------------------------------------------------------------------------------------

def released_windows():
    """The page's 11 songs in the board's order: [(the song file, the stored window's start, its stored folder)]. Never
    printed."""
    from learn import board_tame as BT

    out = []
    for s in ("released", "released-2"):
        for t in BT.SONG_SETS[s]["songs"]:
            d = DATA / BT.SONG_SETS[s]["dir"] / t
            w = json.loads((d / "window.json").read_text())
            out.append((w["song"], float(w["start_s"]), d))
    if len(out) != 11:
        raise SystemExit(f"{len(out)} windows, not 11")
    return out


def cmd_songs(args):
    """The stems of the 11 stored windows, under numbers only. The log holds progress only: an error is named by its
    kind, never by its text, which could hold a path."""
    import numpy as np

    from learn import product_path as PP

    out, tool, wins, same = pathlib.Path(args.out), None, released_windows(), []
    for i, (song, start, d) in enumerate(wins, 1):
        q = out / f"{i:02d}"
        if not (q / "levels.json").exists():
            guards()
            try:
                x = np.asarray(PP.load_stereo(song, SR, start, N / SR), np.float64)
                x = np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
                w = np.load(d / "window.npz")
                tool = tool or Tool()
                stems = separate_all(tool, x)
                a, b = np.asarray(w["mix"], np.float64)[:N], np.asarray(w["stem"], np.float64)[:N]
                off = [float(10 * np.log10(np.sum((u - v) ** 2) / np.sum(v ** 2) + 1e-20))
                       for u, v in ((x.mean(1), a), (stems["today"], b))]
                lv = {"lufs": write_stems(q, stems), "off_db": off}
            except Exception as e:                                           # noqa: BLE001  (its text could hold a path)
                raise SystemExit(f"window {i} of 11 stopped: {type(e).__name__}") from None
            (q / "levels.json").write_text(json.dumps(lv))
        same.append(json.loads((q / "levels.json").read_text())["off_db"])
        print(f"window {i} of 11 done", flush=True)
    print("SONGS DONE; mix and today's stem against the stored ones, the worst of the 11, dB: "
          f"{max(s[0] for s in same):.0f}, {max(s[1] for s in same):.0f}")


def cmd_count(args):
    """The count, once: totals only, on screen; nothing is written."""
    import soundfile as sf

    out, ms = pathlib.Path(args.out), []
    for i in range(1, 12):
        d = out / f"{i:02d}"
        lufs = json.loads((d / "levels.json").read_text())["lufs"]
        ms.append(measure({p.stem: sf.read(p)[0] for p in d.glob("*.flac")}, lufs))
        print(f"window {i} of 11 measured", flush=True)
    print(json.dumps(totals(ms), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("known")
    p.add_argument("--data", required=True)
    p.add_argument("--songs")
    p.add_argument("--kinds")
    p.set_defaults(fn=cmd_known)
    p = sub.add_parser("songs")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_songs)
    p = sub.add_parser("table")
    p.add_argument("--data", required=True)
    p.add_argument("--groups", default="dev,held")
    p.add_argument("--rows", action="store_true")
    p.set_defaults(fn=cmd_table)
    p = sub.add_parser("count")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_count)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    main()
