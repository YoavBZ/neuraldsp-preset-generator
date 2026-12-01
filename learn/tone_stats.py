"""brd-search's objectives (U1 of the brd-search plan; the interface in `learn/board_search.py`'s docstring, "U1"; ledger
`board` `phase_board_search`, its `objectives` and `invariance`).

    $MAIN -m learn.tone_stats reproduce DIR [--tol 1e-6]   # zero renders: a stored model-path run's three amp distances
    $MAIN -m learn.tone_stats fit-weights [--data-dir D]   # zero renders: ts-hand's weights from A2's stored mels, once

Every objective is a distance, lower closer, from one target (the song's X-LANCE stem; beside it the true guitar) and
the renders of one candidate preset through a carrier set (the stock dry guitars, `board_search.CARRIER_SETS`):

- **`ts-embed`** (primary): the shipped amp pick's statistic, unchanged (`product_path.cmd_answers`, `cmd_pick`). The
  target's model-level mel is `stem_mel`: the stem brought to the model's level by the **mix's** gain
  (`inference_gain_db(mix, -12.25)`, then `step4_half(stem, mix, "A", g)`); each render's is `render_mel`: its own gain
  to the model's input level (`inference_gain_db(y, model_lufs)`, `step4_half(y, y, "A", g)`), its LUFS rounded to
  float32 as `cmd_render` stores it and `cmd_pick` reads it. The features (the adopted model's body, time mean and
  standard deviation, both seeds averaged, inputs floored at -90 dB) come from the feature process
  (`learn/tone_embed_server.py` under `$TORCH_PY`, `EmbedClient`); the distance is the cosine
  (`product_path.cosine_distance`) averaged over the carriers (`product_path.pick_amp`'s rule).
- **`ts-hand`** (beside): `hand_features` on the same model-level half-A mel, floored at -90 dB, half A's first second
  left out as the model leaves it out (`pretrain_set.MASK_A_FRAMES`), the bands 60 Hz to 8 kHz, active frames only
  (within `ACTIVE_DB` of the loudest frame): the envelope (band means, the signal's own mean removed, DCT-II terms 1 to
  13: term 0 is the level), dynamics (the 10th-to-90th percentile spread of frame level in the low, middle and high
  thirds of those bands; the 95th-less-50th spread overall), clutter (spectral flatness of the 1 to 6 kHz bands in dB,
  median and 90th percentile), decay (the median fall in dB one second after a level peak; 0 when no peak has a second
  after it). The carriers' vectors are averaged, then a weighted Euclidean distance on features divided by their fitted
  spread (`weights.json`, `fit_weights`).
- **`ts-both`** (beside): ts-embed and ts-hand each divided by its scale (the median over the screen's songs of the
  objective's interquartile spread over a song's 12 candidates; `both_scales`), summed.
- **`ts-embed-oof`** (beside, never deciding): ts-embed with a fold model (`board_search.OOF_MODELS`) in place of the
  adopted model, on the same mels (the feature process loads the fold by name).

**The contract** (`board_search.INVARIANCE`, amendment 3): unchanged by a gain on the song (mix and stem together: the
mix's gain cancels it) and by a gain on any render (its own gain cancels it); a non-finite render is the worst (inf).
ts-hand reads the levelled mel, so it stands on the same footing. Tested in tests/test_tone_stats.py.

**The joined carriers** (amendment 4: one render path for the screen, the transfer check and the search): U2's
(`board_carriers.join`, `split`, `carrier_audio`; `JOIN_RULE`). `joined_set` builds a carrier set's one input;
`render_joined` renders a preset through it fresh and primed in one process (`audibility_measure.fresh_render`, as every
board render) and cuts each carrier's trimmed segment back out. `Evaluator` turns one joined render into a search value (the objective plus the band's
weight times its penalty) for `scratch_search.step1_search`.

**ts-hand's weights** (`fit-weights`, zero renders): A2's stored stock-DI half-A mels (`PF/a2/mels`: each unit's model
answer on each amp, from each search half, through the class's two stock DIs), board units and DI files left out. Per
feature, the one-way random-effects split over presets (unit, answer half, amp) with the two stock DIs as replicates:
preset variance = var(preset means) - within / k, share = preset / (preset + within), clipped to 0..1; weight = share,
on the feature divided by its total standard deviation. Written once to `board_search.search_root(data)/weights.json`
with its sha256.

Pure parts take arrays and dicts; numpy is imported inside functions (no numpy at import).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_search as S  # noqa: E402  (stdlib at import)
from learn import product_path as PP  # noqa: E402  (stdlib at import; import only)

HALF = PP.HALF                          # "A": the half the answer and the pick read
FLOOR_U8 = PP.FLOOR_U8                  # 44: -90 dB
ADOPTED = "adopted"
TORCH_PY = pathlib.Path("~/ndsp-presets/tools/demucs-venv/bin/python").expanduser()
FEATURE_THREADS = S.MACHINE["feature_threads"]

HAND_BAND_HZ = (60.0, 8000.0)
FLAT_HZ = (1000.0, 6000.0)
DCT_TERMS = 13                          # terms 1..13 (term 0 is the level, removed)
ACTIVE_DB = 40.0                        # active frames: within this of the loudest frame (implementer call)
DECAY_S = 1.0
PEAK_HALF_S = 0.1                       # a level peak: the loudest frame within +-0.1 s (implementer call)
HAND_NAMES = tuple([f"env{i}" for i in range(1, DCT_TERMS + 1)] + ["dyn_low", "dyn_mid", "dyn_high", "dyn_95_50",
                                                                      "flat_median", "flat_p90", "decay"])
HAND_RULE = ("ts-hand on the model-level half-A mel floored at -90 dB, half A's first second left out "
             f"(MASK_A_FRAMES), bands {HAND_BAND_HZ[0]:.0f} Hz to {HAND_BAND_HZ[1]:.0f} Hz, active frames within "
             f"{ACTIVE_DB:.0f} dB of the loudest: envelope DCT-II terms 1 to {DCT_TERMS} of the band means less their "
             "mean; dynamics p90-p10 of frame level in the low, middle and high thirds, p95-p50 overall; clutter: 1-6 kHz "
             "flatness in dB, median and p90; decay: the median fall in dB 1 s after a level peak (the loudest frame "
             f"within +-{PEAK_HALF_S} s), 0 with no peak; averaged over carriers, weighted Euclidean on each feature over "
             "its fitted spread")
WEIGHTS_FILE = "weights.json"
WEIGHTS_SCHEMA = S.SCHEMAS["weights"]

JOIN_RULE = ("U2's joined path (board_carriers.join, split): each carrier's 10.25-s DI section (0.25-s lead-in, 10-s "
             "section, song_bank.measure) end to end with board_carriers.JOIN_GAP_S (1.0 s) of silence between them, in "
             "a fixed order, rendered fresh and primed in one process; each segment cut at its own start and trimmed "
             "as product_path.cmd_render trims (0.25 s to 10.25 s)")
REPRO_TOL = 1e-6


# --- the model-level mels (amendment 3) ------------------------------------------------------------------------------------

def stem_mel(mix, stem, half=HALF):
    """The target's model-level uint8 mel and LUFS, as `cmd_answers`: the stem at the mix's gain to -12.25 LUFS."""
    import numpy as np

    from learn import direct_existing as DE
    from learn import direct_stems as DS

    mix, stem = np.asarray(mix, np.float64), np.asarray(stem, np.float64)
    g = DE.inference_gain_db(mix, PP.MIX_LEVEL)
    s8, _, ls, _ = DS.step4_half(stem, mix, half, g)
    return s8, float(ls)


def render_mel(y, model_lufs, half=HALF):
    """A render's model-level uint8 mel and LUFS, as `cmd_render` (its own gain to the model's input level) and
    `cmd_pick` (the LUFS through float32). None for a non-finite or silent render."""
    import numpy as np

    from learn import direct_existing as DE
    from learn import direct_stems as DS

    y = np.asarray(y, np.float64)
    if y.size == 0 or not np.isfinite(y).all() or not np.any(y):
        return None
    g = DE.inference_gain_db(y, model_lufs)
    if not math.isfinite(g):
        return None
    m8, _, lu, _ = DS.step4_half(y, y, half, g)
    return m8, float(np.float32(lu))


# --- the distances (pure) -----------------------------------------------------------------------------------------------------

def _ok_vec(v):
    return v is not None and len(v) > 0 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in v)


def ts_embed(target_feat, carrier_feats):
    """The cosine distance of each carrier's features to the target's, averaged over the carriers; inf when any is
    missing (a non-finite render) or none is given."""
    if not carrier_feats or not _ok_vec(target_feat) or not all(_ok_vec(f) for f in carrier_feats):
        return math.inf
    return sum(PP.cosine_distance(target_feat, f) for f in carrier_feats) / len(carrier_feats)


def mean_vec(vecs):
    n = len(vecs)
    return [sum(v[i] for v in vecs) / n for i in range(len(vecs[0]))]


def ts_hand(target_vec, carrier_vecs, weights):
    """The carriers' hand vectors averaged, then sqrt(sum w_f ((a_f - b_f) / sd_f)^2) against the target's; inf when
    any is missing. weights: weights.json's {"names", "sd", "weight"}."""
    if not carrier_vecs or not _ok_vec(target_vec) or not all(_ok_vec(v) for v in carrier_vecs):
        return math.inf
    if list(weights["names"]) != list(HAND_NAMES):
        raise SystemExit("weights.json names another hand feature set")
    m = mean_vec(carrier_vecs)
    s = 0.0
    for a, b, sd, w in zip(m, target_vec, weights["sd"], weights["weight"]):
        if sd > 0 and w > 0:
            s += w * ((a - b) / sd) ** 2
    return math.sqrt(s)


def ts_both(embed, hand, scales):
    """ts-embed / its scale + ts-hand / its scale (`both_scales`); inf when either is not finite."""
    if not (math.isfinite(embed) and math.isfinite(hand)):
        return math.inf
    return embed / scales[S.TS_EMBED] + hand / scales[S.TS_HAND]


def both_scales(values):
    """ts-both's scales: values {objective: [[a song's 12 candidate values], ...]} -> {objective: the median over songs
    of the interquartile spread over its candidates} (`board_search.iqr`, `percentile`)."""
    out = {}
    for o in (S.TS_EMBED, S.TS_HAND):
        iq = [S.iqr(v) for v in values[o]]
        iq = [x for x in iq if x is not None and x > 0]
        if not iq:
            raise SystemExit(f"ts-both: {o} has no spread over any song's candidates")
        out[o] = S.percentile(iq, 0.5)
    return out


def objective_value(objective, target, carriers, weights=None, scales=None):
    """One objective from a target {"embed": features, "hand": vector} (embed under the objective's model for oof) and
    its carriers [{"embed", "hand"}] (None: a non-finite render)."""
    def feats(k):
        return [None if c is None else c.get(k) for c in carriers]

    if objective in (S.TS_EMBED, S.TS_EMBED_OOF):
        return ts_embed(target.get("embed"), feats("embed"))
    if objective == S.TS_HAND:
        return ts_hand(target.get("hand"), feats("hand"), weights)
    if objective == S.TS_BOTH:
        return ts_both(ts_embed(target.get("embed"), feats("embed")), ts_hand(target.get("hand"), feats("hand"),
                                                                              weights), scales)
    raise SystemExit(f"unknown objective {objective!r}")


# --- ts-hand's features (numpy) ---------------------------------------------------------------------------------------------

def band_centres():
    """The 96 mel bands' centre frequencies (`song_aug.mel_matrix`'s edges)."""
    import numpy as np

    from learn import song_aug as SA

    def hz_to_mel(f):
        return 2595 * np.log10(1 + f / 700)

    def mel_to_hz(m):
        return 700 * (10 ** (m / 2595) - 1)

    edges = mel_to_hz(np.linspace(hz_to_mel(SA.FMIN), hz_to_mel(SA.FMAX), SA.MELS + 2))
    return edges[1:-1]


def dct2(x, terms):
    """Orthonormal DCT-II terms 1..terms of x (term 0 left out)."""
    import numpy as np

    n = len(x)
    k = np.arange(1, terms + 1)[:, None]
    i = np.arange(n)[None, :]
    return (np.sqrt(2.0 / n) * (np.cos(np.pi * k * (2 * i + 1) / (2 * n)) * x[None, :]).sum(1)).tolist()


def hand_features(m8, half=HALF):
    """ts-hand's fixed-length vector (`HAND_NAMES`) from one model-level uint8 mel [96, frames]; finite on any input
    (silence gives zeros and a flat 0 dB)."""
    import numpy as np

    from learn import pretrain_set as PS

    db = PS.dequant(np.maximum(np.asarray(m8, np.uint8), FLOOR_U8)).astype(np.float64)
    if half == "A":
        db = db[:, PS.MASK_A_FRAMES:]
    if db.shape[1] < 2:
        raise SystemExit(f"a mel of {db.shape[1]} frames after the mask")
    fc = band_centres()
    sel = (fc >= HAND_BAND_HZ[0]) & (fc <= HAND_BAND_HZ[1])
    p = 10 ** (db[sel] / 10)
    lvl = 10 * np.log10(p.mean(0))
    act = lvl >= lvl.max() - ACTIVE_DB
    pa = p[:, act]
    env = 10 * np.log10(pa.mean(1))
    feats = dct2(env - env.mean(), DCT_TERMS)
    thirds = np.array_split(np.arange(p.shape[0]), 3)
    for t in thirds:
        lt = 10 * np.log10(p[t][:, act].mean(0))
        feats.append(float(np.percentile(lt, 90) - np.percentile(lt, 10)))
    la = lvl[act]
    feats.append(float(np.percentile(la, 95) - np.percentile(la, 50)))
    fsel = (fc[sel] >= FLAT_HZ[0]) & (fc[sel] <= FLAT_HZ[1])
    pf = pa[fsel]
    flat = 10 * np.log10(np.exp(np.log(pf).mean(0)) / pf.mean(0))
    feats += [float(np.median(flat)), float(np.percentile(flat, 90))]
    from learn import song_aug as SA

    fps = SA.SR / SA.HOP
    d, w = int(round(DECAY_S * fps)), int(round(PEAK_HALF_S * fps))
    falls = []
    for t in range(len(lvl) - d):
        if lvl[t] < lvl.max() - ACTIVE_DB:
            continue
        lo, hi = max(0, t - w), min(len(lvl), t + w + 1)
        if lvl[t] == lvl[lo:hi].max() and (t == lo or lvl[t] > lvl[lo:t].max()):
            falls.append(lvl[t] - lvl[t + d])
    feats.append(float(np.median(falls)) if falls else 0.0)
    out = [float(x) for x in feats]
    if len(out) != len(HAND_NAMES) or not all(math.isfinite(x) for x in out):
        raise SystemExit("hand features: not the declared length or not finite")
    return out


def fit_weights(groups, names=HAND_NAMES):
    """(Pure.) ts-hand's weights from presets rendered through the same carriers: groups [[vector per carrier] per
    preset], every preset with the same k >= 2 carriers. Per feature the one-way random-effects split: within = the
    mean over presets of the carriers' variance (ddof 1); preset = var(preset means, ddof 1) - within / k (floored at 0);
    share = preset / (preset + within); sd = the standard deviation over every value (ddof 1); weight = share."""
    ks = {len(g) for g in groups}
    if len(groups) < 3 or len(ks) != 1 or min(ks) < 2:
        raise SystemExit(f"fit_weights: {len(groups)} presets with carriers {sorted(ks)}: at least 3, the same k >= 2")
    k = ks.pop()

    def var(v):
        m = sum(v) / len(v)
        return sum((x - m) ** 2 for x in v) / (len(v) - 1)

    sd, share = [], []
    for f in range(len(names)):
        within = sum(var([c[f] for c in g]) for g in groups) / len(groups)
        means = [sum(c[f] for c in g) / k for g in groups]
        pre = max(var(means) - within / k, 0.0)
        tot = math.sqrt(var([c[f] for g in groups for c in g]))
        sd.append(tot)
        share.append(pre / (pre + within) if pre + within > 0 else 0.0)
    return {"names": list(names), "sd": sd, "share": share, "weight": [min(max(s, 0.0), 1.0) for s in share],
            "presets": len(groups), "carriers": k}


# --- the feature process (client side) ------------------------------------------------------------------------------------

class FeatureFailure(SystemExit):
    """The feature process failed or answered with an error (`board_search.FALLBACK_REASONS[2]`)."""


class EmbedClient:
    """The feature process (`learn/tone_embed_server.py`) under `$TORCH_PY` (or NDSP_TORCH_PY), torch at `threads`
    (at most `board_search.MACHINE["feature_threads"]`), loaded with `models` ("adopted" and/or fold names). `feats`
    sends model-level uint8 mels and gets the features back; calls and seconds are counted for the feature time."""

    def __init__(self, models=(ADOPTED,), threads=FEATURE_THREADS, python=None, stub=False):
        if not 1 <= threads <= FEATURE_THREADS:
            raise SystemExit(f"feature threads in 1..{FEATURE_THREADS}")
        from learn import tone_embed_server as TS

        self.TS = TS
        py = str(python or os.environ.get("NDSP_TORCH_PY") or TORCH_PY)
        cmd = [py, "-m", "learn.tone_embed_server", "--models", ",".join(models), "--threads", str(threads)]
        if stub:
            cmd.append("--stub")
        env = dict(os.environ, OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads))
        self.proc = subprocess.Popen(cmd, cwd=str(PLUGIN_ROOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
        line = self.proc.stdout.readline()
        if not line:
            raise FeatureFailure(f"the feature process ended before its handshake (exit {self.proc.poll()})")
        hello = TS.decode_header(line)
        if not hello.get("ready"):
            raise FeatureFailure(f"the feature process is not ready: {hello}")
        self.hello, self.models = hello, tuple(models)
        self.model_lufs = hello.get("model_lufs")
        self.pid = self.proc.pid
        self.calls, self.items, self.seconds = 0, 0, 0.0

    def feats(self, items):
        """items: [(model, cls, lufs, uint8 mel)] -> [features]. Refuses (FeatureFailure) on any error."""
        if not items:
            return []
        t0 = time.time()
        try:
            self.proc.stdin.write(self.TS.encode_request(items))
            self.proc.stdin.flush()
            head = self.TS.decode_header(self.proc.stdout.readline() or b"{}")
            if not head.get("ok"):
                raise FeatureFailure(f"the feature process: {head.get('error') or 'no answer'}")
            out = self.TS.decode_answer(head, self.TS.read_exact(self.proc.stdout, 8 * int(head["n"]) * int(head["dim"])))
        except (OSError, EOFError, ValueError) as e:
            raise FeatureFailure(f"the feature process failed: {e}") from e
        self.calls += 1
        self.items += len(items)
        self.seconds += time.time() - t0
        return out

    def timing(self):
        return {"calls": self.calls, "items": self.items, "seconds": round(self.seconds, 3),
                "seconds_per_item": round(self.seconds / self.items, 5) if self.items else None, "pid": self.pid}

    def close(self):
        try:
            if self.proc.poll() is None:
                self.proc.stdin.write(b'{"op": "quit"}\n')
                self.proc.stdin.flush()
                self.proc.wait(timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            if self.proc.poll() is None:
                self.proc.kill()                       # our own child, by the PID we launched

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# --- the joined carriers (amendment 4) ---------------------------------------------------------------------------------------

def joined_set(rows):
    """A carrier set's one render input, by U2's joined path: each carrier as the product loads a stock DI
    (`board_carriers.carrier_audio`), end to end with `board_carriers.JOIN_GAP_S` of silence between them
    (`board_carriers.join`). rows: pool or fixed-2 rows ({"path", "start_s", ...}). -> (joined float32, layout)."""
    from learn import board_carriers as BC

    return BC.join([BC.carrier_audio(r) for r in rows])


def split_joined(y, layout):
    """A joined render -> each carrier's segment trimmed as `product_path.cmd_render` trims (`board_carriers.split`);
    refuses a render too short for the layout."""
    from learn import board_carriers as BC

    end = layout[-1][0] + layout[-1][1] if layout else 0
    if len(y) < end:
        raise SystemExit(f"a joined render of {len(y)} samples is short of its layout ({end})")
    return BC.split(y, layout)


def dry_refusal(settings):
    """(Pure apart from the board's helper.) The joined path renders dry presets only (time effects ring across the
    gap): the time effects on, or None."""
    from learn import board as B

    on = B.time_effects_on(settings)
    return f"time effects on: {on}" if on else None


def render_joined(select, settings, joined, layout, make=None):
    """One preset through a joined carrier set, fresh and primed in its own process (`audibility_measure.fresh_render`).
    -> the carriers' trimmed segments. settings: {"module/key": stored}."""
    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import local_objective as LO

    why = dry_refusal(settings)
    if why:
        raise SystemExit(f"the joined path is dry only: {why}")
    st = LO.tdict(settings)
    return split_joined(AM.fresh_render(make or CB.new_renderer, joined, int(select), st, st), layout)


def segment_record(seg, model_lufs, halves=("A",)):
    """One carrier segment -> {"mel": {half: uint8}, "lufs": {half: LUFS}, "peak_dbfs", "sha256"}; mel None when the
    render is not finite."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import audibility_measure as AM

    y = np.asarray(seg, np.float64)
    out = {"peak_dbfs": A.peak_dbfs(y, trim_s=0.0) if np.isfinite(y).all() else None,
           "sha256": AM.audio_sha(np.nan_to_num(y)), "mel": {}, "lufs": {}}
    for h in halves:
        r = render_mel(y, model_lufs, h)
        out["mel"][h], out["lufs"][h] = (r[0], r[1]) if r else (None, None)
    return out


class Evaluator:
    """One song's search value on a joined render (the board run's, the transfer check's): the objective (stem against
    the carriers' segments) plus the band's weight times its penalty. target: {"embed": adopted features, "hand":
    vector}; cls: the class the features are conditioned on; band: the (class, amp) cell (`board_search.band_of`'s
    form) or None; weight: the frozen band weight. `value(segments, settings)` -> (value, peak dBFS, sha256, detail)."""

    def __init__(self, objective, target, cls, client, model_lufs, weights=None, scales=None, band=None, weight=0.0):
        if objective not in S.OBJECTIVES:
            raise SystemExit(f"the search's objective is one of {S.OBJECTIVES}, not {objective!r}")
        if objective in (S.TS_HAND, S.TS_BOTH) and weights is None:
            raise SystemExit(f"{objective} needs ts-hand's weights")
        if objective == S.TS_BOTH and not scales:
            raise SystemExit("ts-both needs its scales")
        self.objective, self.target, self.cls, self.client = objective, target, cls, client
        self.model_lufs, self.weights, self.scales, self.band, self.weight = model_lufs, weights, scales, band, weight

    def carriers_of(self, segments):
        recs = [segment_record(y, self.model_lufs) for y in segments]
        need_embed = self.objective in (S.TS_EMBED, S.TS_BOTH)
        ok = [r for r in recs if r["mel"]["A"] is not None]
        feats = self.client.feats([(ADOPTED, self.cls, r["lufs"]["A"], r["mel"]["A"]) for r in ok]) if need_embed else []
        out, j = [], 0
        for r in recs:
            if r["mel"]["A"] is None:
                out.append(None)
                continue
            c = {"hand": hand_features(r["mel"]["A"]) if self.objective != S.TS_EMBED else None}
            if need_embed:
                c["embed"] = feats[j]
                j += 1
            out.append(c)
        return out, recs

    def value(self, segments, settings):
        carriers, recs = self.carriers_of(segments)
        obj = objective_value(self.objective, self.target, carriers, self.weights, self.scales)
        pen = S.penalty(settings, self.band) if self.band else 0.0
        v = obj + self.weight * pen if math.isfinite(obj) else math.inf
        pk = [r["peak_dbfs"] for r in recs]
        peak = max(pk) if pk and all(p is not None for p in pk) else None
        sha = hashlib.sha256("".join(r["sha256"] for r in recs).encode()).hexdigest()
        return v, peak, sha, {"objective": obj, "penalty": pen}


_CLIENTS = {}


def shared_client(threads=FEATURE_THREADS):
    """One feature process per python process and thread count, reused across songs (closed at exit)."""
    import atexit

    c = _CLIENTS.get(threads)
    if c is None or c.proc.poll() is not None:
        c = _CLIENTS[threads] = EmbedClient(threads=threads)
        atexit.register(c.close)
    return c


class SongObjective:
    """U4's objective for one song (`board_search_run.default_objective_for`): `value(segments)` -> the objective of
    one candidate's carrier segments (`board_carriers.split`'s) against the song's stem, without the band (U4 adds
    weight * penalty). The stem is levelled by the mix's gain (`stem_mel`). The features read the mel alone
    (`direct_stems.model_input`'s class and LUFS go to the conditioning vector, which `_feats` does not read), so the
    class is not needed. ts-hand and ts-both read weights.json; ts-both also needs the screen's scales."""

    def __init__(self, name, stem, mix, client=None, weights=None, scales=None, threads=FEATURE_THREADS, data=None,
                 cls="clean"):
        if name not in S.OBJECTIVES:
            raise SystemExit(f"the search's objective is one of {S.OBJECTIVES}, not {name!r}")
        if name in (S.TS_HAND, S.TS_BOTH) and weights is None:
            weights = load_weights(data)
        if name == S.TS_BOTH and not scales:
            raise SystemExit("ts-both needs the screen's scales (phase_board_search_plan's)")
        self.client = client if client is not None else shared_client(threads)   # also the model's input level
        s8, ls = stem_mel(mix, stem)
        tgt = {"hand": hand_features(s8)}
        if name != S.TS_HAND:
            tgt["embed"] = self.client.feats([(ADOPTED, cls, ls, s8)])[0]
        self.ev = Evaluator(name, tgt, cls, self.client, self.client.model_lufs, weights, scales)

    def value(self, segments):
        return self.ev.value(segments, {})[0]


def song_objective(name, stem, mix, threads=FEATURE_THREADS, **kw):
    """U4's entry point (`board_search_run.default_objective_for`): a `SongObjective`."""
    return SongObjective(name, stem, mix, threads=threads, **kw)


# --- the commands --------------------------------------------------------------------------------------------------------------

def reproduce(run_dir, client):
    """A stored model-path run's three amp distances, recomputed from its window.npz (the stem's mel, `stem_mel`) and
    renders.npz (the renders' stored mels) through the feature process. -> {"stored", "now", "max_abs_diff",
    "stem_feat_max_abs_diff"}."""
    import numpy as np

    d = pathlib.Path(run_dir)
    w = np.load(d / "window.npz")
    ans = json.loads((d / "answers.json").read_text())
    pre = json.loads((d / "preset.json").read_text())
    rec = json.loads((d / "renders.json").read_text())
    z = np.load(d / "renders.npz")
    s8, ls = stem_mel(w["mix"], w["stem"])
    tf = client.feats([(ADOPTED, ans["cls"], ls, s8)])[0]
    now = {}
    for a in PP.AMPS:
        fs = client.feats([(ADOPTED, ans["cls"], float(z[f"{a}_{j}_lufs"][0]), z[f"{a}_{j}"])
                           for j in range(len(rec["stock"]))])
        now[a] = ts_embed(tf, fs)
    diff = max(abs(now[a] - pre["distances"][a]) for a in PP.AMPS)
    fdiff = max(abs(x - y) for x, y in zip(tf, ans["stem_feat"]))
    return {"stored": pre["distances"], "now": now, "max_abs_diff": diff, "stem_feat_max_abs_diff": fdiff,
            "picked_stored": pre["amp"], "picked_now": min(sorted(now), key=lambda a: now[a])}


def cmd_reproduce(args):
    with EmbedClient(threads=args.threads) as c:
        r = reproduce(args.dir, c)
    print(json.dumps(r, indent=1))
    ok = r["max_abs_diff"] <= args.tol and r["picked_now"] == r["picked_stored"]
    print(f"TS-EMBED REPRODUCTION {'PASSES' if ok else 'FAILS'}: max |distance difference| {r['max_abs_diff']:.3g} "
          f"(tolerance {args.tol:g}); stem features {r['stem_feat_max_abs_diff']:.3g}; zero renders")
    if not ok:
        raise SystemExit(1)


def a2_groups(a2_dir, leave_out_units=(), leave_out_files=(), half=HALF):
    """A2's stored mels as fit groups: per (unit, answer half, amp) the two stock DIs' hand vectors on `half`; units in
    leave_out_units, or whose DI file (the unit before its '@') is in leave_out_files, left out. -> (groups, counts)."""
    import numpy as np

    a2_dir = pathlib.Path(a2_dir)
    lu, lf = set(leave_out_units), set(leave_out_files)
    groups, used, out = [], 0, 0
    for sp in sorted((a2_dir / "shapes").glob("*.json")):
        r = json.loads(sp.read_text())
        u = r["unit"]
        if u in lu or u.split("@")[0] in lf:
            out += 1
            continue
        mp = a2_dir / "mels" / f"{r['set']}__{u.replace('/', '__')}.npz"
        if not mp.exists():
            raise SystemExit(f"A2: {mp.name} missing for a rendered unit")
        z = np.load(mp)
        used += 1
        for sh in ("A", "B"):
            for a in PP.AMPS:
                g, j = [], 0
                while f"{sh}_{a}_{j}_{half}" in z.files:
                    g.append(hand_features(z[f"{sh}_{a}_{j}_{half}"], half))
                    j += 1
                if g:
                    groups.append(g)
    return groups, {"units_used": used, "units_left_out": out, "presets": len(groups)}


def weights_path(data=None):
    return S.search_root(data) / WEIGHTS_FILE


def load_weights(data=None, sha=None):
    """weights.json, refused when missing or (with `sha`) not the sealed file."""
    from learn import board as B

    p = weights_path(data)
    if not p.exists():
        raise SystemExit(f"{p}: no ts-hand weights (`learn.tone_stats fit-weights`)")
    if sha is not None and B.file_sha(p) != sha:
        raise SystemExit(f"{p} is not the sealed weights file")
    return json.loads(p.read_text())


def cmd_fit_weights(args):
    from learn import board as B
    from learn import pipeline_fix as P

    out = weights_path(args.data_dir)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    draw = json.loads(B.draw_json(B.board_root(args.data_dir)).read_text())
    units = {s["unit"] for s in draw["songs"]}
    files = {s["cluster"] for s in draw["songs"]}
    a2 = P.out_dir() / "a2"
    groups, counts = a2_groups(a2, units, files)
    w = fit_weights(groups)
    doc = {"schema": WEIGHTS_SCHEMA, **w, "rule": HAND_RULE, "source": "PF/a2 stored stock-DI half-A mels",
           "counts": counts, "left_out": "the board's drawn units and their DI files (hygiene; not truth)",
           "fit": ("one-way random effects per feature, presets (unit, answer half, amp) x the class's two stock DIs: "
                   "preset = var(means) - within / k, share = preset / (preset + within), weight = share, on the "
                   "feature over its total sd"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1) + "\n")
    print("\n".join(f"  {n:12s} share {s:.3f} sd {d:.4g}" for n, s, d in zip(w["names"], w["share"], w["sd"])))
    print(f"TS-HAND WEIGHTS: {counts}; {out}; sha256 {B.file_sha(out)} (into {S.KEY_SCREEN_DRAW})")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.tone_stats", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("reproduce")
    p.add_argument("dir")
    p.add_argument("--tol", type=float, default=REPRO_TOL)
    p.add_argument("--threads", type=int, default=FEATURE_THREADS)
    p.set_defaults(fn=cmd_reproduce)
    p = sub.add_parser("fit-weights")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_fit_weights)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
