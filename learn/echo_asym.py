"""brd-delay's time-order measure (unit U1 of the delay detector plan; `docs/board-plan.md`, section "brd-delay";
ledger `board` `phase_board_delay`).

An echo comes after its note, quieter, in the same pitch band, and never before it. Rhythm has no such one-way pattern:
a note repeated at the beat is as often louder as quieter than the one before it. Autocorrelation and the waveform
cepstrum cannot see order (they read rhythm and echo alike), and the cepstrum needs an exact copy of the waveform, which
a tape delay's drift of a fraction of a millisecond smears away. This measure reads order:

1. The recording's energy in BANDS whole-tone pitch bands (F_LO to F_HI), on 1-ms frames.
2. In each band, the strong note starts: a rise of at least RISE_DB over RISE_MS, the largest within PEAK_MS, with its
   level (the band's peak within LEVEL_MS after the start) within FLOOR_DB of the band's loudest. A start weighs its
   rise, capped at RISE_CAP_DB.
3. Every pair of starts in one band, at most LAG_MAX_MS apart, weighted by the product of their rises: "forward" when
   the later one is quieter (by QUIETER_DB to DEPTH_DB), "backward" when the earlier one is.
4. Both lag histograms smoothed by a Gaussian of max(1 ms, SMOOTH_REL x the lag) (a drifting tape delay spreads its
   pairs by a fraction of the lag). The one-way excess X(lag) = (forward - backward) / the sum of squared rises.
5. The delay time is X's highest lag in LAG_MS (60 to 800 ms, `knob_ceiling2`'s range), refined by a parabola.

The features (FEATURES) read that peak: its height and prominence, its one-way share, the rhythm mass at it, the second
repeat at twice the lag, agreement across the halves and across low and high bands, the repeat-to-source level and its
spread, how much duller the repeat is, and the start rate. They feed the fitted on/off classifier and the level
regressors (`learn/board_delay_fit.py`); this module decides nothing alone. `classic_on` is a declared no-learning rule,
a row beside only.

Every constant is declared with its source (CONSTANTS_SOURCE). The review's B4: the planner's constants were chosen on
brd-fx's dev stems in-sample, so dev rows are in-sample for them; later changes come only from the declared
cross-validation on the twins (and E1e as filtered by B2), never from dev or the held-out set.

numpy only, imported inside the functions (nothing at import). Tested in tests/test_echo_asym.py on synthetic signals.
"""

from __future__ import annotations

import math

SR = 48000
N_FFT = 1024                         # 21.3 ms frames
HOP = 48                             # 1 ms
BANDS = 36                           # whole-tone pitch bands
F_LO, F_HI = 100.0, 6400.0           # 6 octaves, 6 bands an octave
RISE_MS = 5                          # a start's rise is read over 5 ms
RISE_DB = 3.0                        # a strong start rises at least 3 dB
RISE_CAP_DB = 30.0                   # a start's weight is its rise capped at 30 dB (a note from silence weighs as a
#                                      strong note, not more)
PEAK_MS = 15                         # the largest rise within +-15 ms
LEVEL_MS = 20                        # a start's level: the band's peak within 20 ms after it
FLOOR_DB = 40.0                      # starts within 40 dB of the band's loudest frame
QUIETER_DB = 1.0                     # a pair is one-way when one start is at least 1 dB quieter ...
DEPTH_DB = 40.0                      # ... and at most 40 dB quieter
LAG_MS = (60.0, 800.0)               # the delay times read (knob_ceiling2.EFFECTS, fx_reader.CEP_RANGE)
LAG_MAX_MS = 1700.0                  # the histogram reaches twice the longest lag (the second repeat)
SMOOTH_REL = 0.01                    # the Gaussian's sigma: 1% of the lag, at least 1 ms
AGREE = 0.10                         # halves and bands agree when their peaks are within 10% (D1's gate)
REP_WIN_REL = 0.02                   # the repeat's level is read on pairs within 2% of the lag (at least 2 ms)
LOW_BANDS = 18                       # bands 0..17 low (100 to 800 Hz), 18..35 high (800 to 6400 Hz)
FILL = {"rep_db": -40.0, "rep_sd": 20.0, "dull_db": 0.0, "fb_db": -40.0}   # a level not readable (no pairs)
CLASSIC = {"prominence": 4.0, "asym": 0.2, "support": 0.6}   # classic_on: halves agree, and these at least

CONSTANTS_SOURCE = {
    "planner's look (2026-12-09), chosen on brd-fx's dev stems in-sample (B4)": [
        "BANDS 36 pitch bands", "the strong-start rule (a rise, the largest nearby)",
        "the 5% and 10% time gates (AGREE 0.10; the screen's within-5% row)"],
    "the implementer, a priori, before any data was read (checked on synthetic signals only)": [
        "N_FFT 1024", "HOP 48 (1 ms)", "F_LO 100, F_HI 6400 (whole tones)", "RISE_MS 5", "RISE_DB 3", "RISE_CAP_DB 30",
        "PEAK_MS 15",
        "LEVEL_MS 20", "FLOOR_DB 40", "QUIETER_DB 1", "DEPTH_DB 40", "LAG_MAX_MS 1700", "SMOOTH_REL 0.01",
        "REP_WIN_REL 0.02", "LOW_BANDS 18", "FILL", "CLASSIC (prominence 4, one-way share 0.2, band support 0.6)",
        "the band-support feature (an echo repeats every band a note sounds in at one lag; two partials beating in one "
        "band rise and decay at their own period, band by band)"],
    "declared elsewhere": ["LAG_MS 60 to 800 (knob_ceiling2.EFFECTS, fx_reader.CEP_RANGE)"],
}

FEATURES = ("excess", "prominence", "asym", "rhythm", "second", "halves_dev", "bands_dev", "halves_agree",
            "bands_agree", "support", "rep_db", "rep_sd", "dull_db", "fb_db", "starts_per_s")


# --- the bands and the starts ---------------------------------------------------------------------------------------------

def _mono(y):
    import numpy as np

    y = np.asarray(y, np.float64)
    return y.mean(1) if y.ndim == 2 else y


def band_edges():
    """(Pure.) BANDS + 1 log-spaced edges in Hz from F_LO to F_HI."""
    return [F_LO * (F_HI / F_LO) ** (i / BANDS) for i in range(BANDS + 1)]


def band_levels(y, sr=SR):
    """Each band's level per frame in dB. -> [frames, BANDS] float64 (frames HOP apart, N_FFT long)."""
    import numpy as np

    y = _mono(y)
    if len(y) < N_FFT:
        y = np.pad(y, (0, N_FFT - len(y)))
    fr = np.lib.stride_tricks.sliding_window_view(y.astype(np.float64), N_FFT)[::HOP]   # float64 throughout (N6)
    win = np.hanning(N_FFT)
    f = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    edges = band_edges()
    m = np.zeros((len(f), BANDS), np.float64)
    for b in range(BANDS):
        m[(f >= edges[b]) & (f < edges[b + 1]), b] = 1.0
    out = np.empty((len(fr), BANDS), np.float64)
    step = 2048
    for s in range(0, len(fr), step):
        X = np.fft.rfft(fr[s:s + step] * win, axis=1)
        out[s:s + step] = (X.real ** 2 + X.imag ** 2) @ m
    top = float(out.max()) if out.size else 0.0
    return 10.0 * np.log10(out + 1e-10 * top + 1e-30)


def starts(L, frame_ms=None):
    """The strong note starts (rule 2). L: [frames, BANDS] dB. -> {"band", "t" (frames), "rise" (dB), "level" (dB)}."""
    import numpy as np

    fm = frame_ms or 1000.0 * HOP / SR
    k = max(1, int(round(RISE_MS / fm)))
    pk = max(1, int(round(PEAK_MS / fm)))
    lv = max(1, int(round(LEVEL_MS / fm)))
    nf = L.shape[0]
    out = {"band": [], "t": [], "rise": [], "level": []}
    if nf <= k + 1:
        return {n: np.array(v) for n, v in out.items()}
    D = np.zeros_like(L)
    D[k:] = L[k:] - L[:-k]
    Dp = np.pad(D, ((pk, pk), (0, 0)), constant_values=-np.inf)
    local = np.lib.stride_tricks.sliding_window_view(Dp, 2 * pk + 1, axis=0).max(axis=2)
    Lp = np.pad(L, ((0, lv), (0, 0)), mode="edge")
    after = np.lib.stride_tricks.sliding_window_view(Lp, lv + 1, axis=0).max(axis=2)[:nf]
    top = L.max(axis=0)
    for b in range(L.shape[1]):
        hit = (D[:, b] >= RISE_DB) & (D[:, b] >= local[:, b]) & (after[:, b] >= top[b] - FLOOR_DB)
        idx = np.flatnonzero(hit)
        if len(idx) > 1:                                       # a plateau of equal maxima: keep its first frame
            keep = np.concatenate([[True], np.diff(idx) > pk])
            idx = idx[keep]
        out["band"].append(np.full(len(idx), b))
        out["t"].append(idx)
        out["rise"].append(np.minimum(D[idx, b], RISE_CAP_DB))
        out["level"].append(after[idx, b])
    return {n: np.concatenate(v) if v else np.array([]) for n, v in out.items()}


# --- the one-way pairs ---------------------------------------------------------------------------------------------------

def pairs(ev, max_lag, bands=None, t_range=None):
    """Every pair of starts in one band at most max_lag frames apart (i before j). bands: the bands to use (all by
    default); t_range: (lo, hi) frames both starts must fall in. -> {"lag", "w", "fwd", "bwd", "diff"} arrays (diff:
    the later start's level less the earlier's, dB)."""
    import numpy as np

    lags, ws, fw, bw, df, bs = [], [], [], [], [], []
    bset = range(BANDS) if bands is None else bands
    for b in bset:
        sel = ev["band"] == b
        if t_range is not None:
            sel &= (ev["t"] >= t_range[0]) & (ev["t"] < t_range[1])
        t, r, lv = ev["t"][sel], ev["rise"][sel], ev["level"][sel]
        if len(t) < 2:
            continue
        o = np.argsort(t, kind="stable")
        t, r, lv = t[o], r[o], lv[o]
        i, j = np.triu_indices(len(t), 1)
        lag = t[j] - t[i]
        ok = (lag > 0) & (lag <= max_lag)
        i, j, lag = i[ok], j[ok], lag[ok]
        d = lv[j] - lv[i]
        lags.append(lag)
        ws.append(r[i] * r[j])
        fw.append((d <= -QUIETER_DB) & (d >= -DEPTH_DB))
        bw.append((d >= QUIETER_DB) & (d <= DEPTH_DB))
        df.append(d)
        bs.append(np.full(len(d), b))
    if not lags:
        z = np.array([])
        return {"lag": z.astype(int), "w": z, "fwd": z.astype(bool), "bwd": z.astype(bool), "diff": z,
                "band": z.astype(int)}
    return {"lag": np.concatenate(lags).astype(int), "w": np.concatenate(ws), "fwd": np.concatenate(fw),
            "bwd": np.concatenate(bw), "diff": np.concatenate(df), "band": np.concatenate(bs).astype(int)}


def sigma_frames(lag, frame_ms):
    """(Pure.) The smoothing's sigma at a lag, in frames: max(1 ms, SMOOTH_REL x the lag)."""
    return max(1.0 / frame_ms, SMOOTH_REL * lag)


_KERNELS = {}


def kernel(n, frame_ms):
    """The smoothing matrix K[lag, k] = exp(-(k - lag)^2 / (2 sigma(lag)^2)) within 4 sigma (cached per shape)."""
    import numpy as np

    key = (int(n), float(frame_ms))
    if key not in _KERNELS:
        tau = np.arange(n, dtype=np.float64)[:, None]
        k = np.arange(n, dtype=np.float64)[None, :]
        s = np.maximum(1.0 / frame_ms, SMOOTH_REL * tau)
        u = (k - tau) / s
        _KERNELS[key] = np.where(np.abs(u) <= 4.0, np.exp(-0.5 * u ** 2), 0.0)
    return _KERNELS[key]


def smooth(h, frame_ms):
    """The lag histogram smoothed by a Gaussian whose sigma grows with the lag (sigma_frames). -> same length."""
    import numpy as np

    h = np.asarray(h, np.float64)
    return kernel(len(h), frame_ms) @ h


def excess_curve(ev, n_lags, frame_ms, bands=None, t_range=None):
    """(forward, backward, X) over lags 0..n_lags-1 frames: the smoothed one-way histograms and the excess X =
    (forward - backward) / the sum of squared rises of the starts used."""
    import numpy as np

    p = pairs(ev, n_lags - 1, bands, t_range)
    hf = np.bincount(p["lag"][p["fwd"]], weights=p["w"][p["fwd"]], minlength=n_lags)[:n_lags]
    hb = np.bincount(p["lag"][p["bwd"]], weights=p["w"][p["bwd"]], minlength=n_lags)[:n_lags]
    sel = np.ones(len(ev["t"]), bool)
    if bands is not None:
        sel &= np.isin(ev["band"], list(bands))
    if t_range is not None:
        sel &= (ev["t"] >= t_range[0]) & (ev["t"] < t_range[1])
    z = float(np.sum(ev["rise"][sel] ** 2)) if sel.any() else 0.0
    sf, sb = smooth(hf, frame_ms), smooth(hb, frame_ms)
    x = (sf - sb) / z if z > 0 else np.zeros(n_lags)
    return sf, sb, x, p


def peak(x, lo, hi):
    """(The lag of x's highest value in [lo, hi] frames, refined by a parabola; the value there.)"""
    import numpy as np

    lo, hi = int(max(lo, 1)), int(min(hi, len(x) - 2))
    if hi < lo:
        return float("nan"), float("nan")
    k = lo + int(np.argmax(x[lo:hi + 1]))
    a, b, c = x[k - 1], x[k], x[k + 1]
    den = a - 2 * b + c
    off = 0.5 * (a - c) / den if den < 0 else 0.0
    return float(k + max(-0.5, min(0.5, off))), float(b)


def _rel(a, b):
    if not (math.isfinite(a) and math.isfinite(b)) or b <= 0:
        return 1.0
    return abs(a - b) / b


def _support(p, lag, frame_ms):
    """The share of bands, among those with a pair near the lag (REP_WIN_REL), whose forward weight there exceeds the
    backward weight. 0 when no band has a pair."""
    import numpy as np

    if not math.isfinite(lag):
        return 0.0
    win = max(2.0 / frame_ms, REP_WIN_REL * lag)
    near = np.abs(p["lag"] - lag) <= win
    if not near.any():
        return 0.0
    net = np.bincount(p["band"][near], weights=p["w"][near] * (p["fwd"][near].astype(float)
                                                                - p["bwd"][near].astype(float)), minlength=BANDS)
    has = np.bincount(p["band"][near], minlength=BANDS) > 0
    return float(np.sum((net > 0) & has) / np.sum(has))


def _level(p, lag, frame_ms, bands_sel=None):
    """The weighted mean and sd of the forward pairs' level difference near a lag (REP_WIN_REL), or (None, None)."""
    import numpy as np

    if not math.isfinite(lag):
        return None, None
    win = max(2.0 / frame_ms, REP_WIN_REL * lag)
    sel = p["fwd"] & (np.abs(p["lag"] - lag) <= win)
    if bands_sel is not None:
        sel &= bands_sel
    w = p["w"][sel]
    if not len(w) or float(w.sum()) <= 0:
        return None, None
    d = p["diff"][sel]
    m = float(np.average(d, weights=w))
    return m, float(math.sqrt(max(0.0, float(np.average((d - m) ** 2, weights=w)))))


def measure(y, sr=SR):
    """The measure on one mono (or stereo, averaged) recording. -> {"time_ms", "features": {FEATURES}, "curve": X over
    0..LAG_MAX_MS (1-ms frames), "starts": count}. A recording with no starts gives time None and the fills."""
    import numpy as np

    y = _mono(y)
    frame_ms = 1000.0 * HOP / sr
    L = band_levels(y, sr)
    ev = starts(L, frame_ms)
    n_lags = int(round(LAG_MAX_MS / frame_ms)) + 1
    lo, hi = LAG_MS[0] / frame_ms, LAG_MS[1] / frame_ms
    sf, sb, x, p = excess_curve(ev, n_lags, frame_ms)
    secs = len(y) / sr
    feats = {f: 0.0 for f in FEATURES}
    feats.update({k: FILL[k] for k in FILL})
    feats["halves_dev"] = feats["bands_dev"] = 1.0
    feats["starts_per_s"] = len(ev["t"]) / secs if secs > 0 else 0.0
    if len(ev["t"]) < 2 or not np.any(sf + sb):
        return {"time_ms": None, "features": feats, "curve": x, "starts": int(len(ev["t"]))}
    tau, xv = peak(x, lo, hi)
    rng = x[int(lo):int(hi) + 1]
    med = float(np.median(rng))
    mad = 1.4826 * float(np.median(np.abs(rng - med)))
    k = int(round(tau))
    tot = float(sf[k] + sb[k])
    feats["excess"] = xv
    feats["prominence"] = (xv - med) / (mad + 1e-12) if mad > 0 else 0.0
    feats["asym"] = float((sf[k] - sb[k]) / tot) if tot > 0 else 0.0
    z = float(np.sum(ev["rise"] ** 2))
    feats["rhythm"] = tot / z if z > 0 else 0.0
    k2 = int(round(2 * tau))
    feats["second"] = float(max(-1.0, min(2.0, x[k2] / xv))) if k2 < n_lags and xv > 0 else 0.0
    half = int(L.shape[0] // 2)
    ta, _ = peak(excess_curve(ev, n_lags, frame_ms, t_range=(0, half))[2], lo, hi)
    tb, _ = peak(excess_curve(ev, n_lags, frame_ms, t_range=(half, L.shape[0]))[2], lo, hi)
    tl, _ = peak(excess_curve(ev, n_lags, frame_ms, bands=range(LOW_BANDS))[2], lo, hi)
    th, _ = peak(excess_curve(ev, n_lags, frame_ms, bands=range(LOW_BANDS, BANDS))[2], lo, hi)
    feats["halves_dev"] = min(1.0, _rel(ta, tb))
    feats["bands_dev"] = min(1.0, _rel(tl, th))
    feats["halves_agree"] = float(feats["halves_dev"] <= AGREE)
    feats["bands_agree"] = float(feats["bands_dev"] <= AGREE)
    feats["support"] = _support(p, tau, frame_ms)
    m, s = _level(p, tau, frame_ms)
    if m is not None:
        feats["rep_db"], feats["rep_sd"] = m, s
    ml, _ = _level(p, tau, frame_ms, p["band"] < LOW_BANDS)
    mh, _ = _level(p, tau, frame_ms, p["band"] >= LOW_BANDS)
    if ml is not None and mh is not None:
        feats["dull_db"] = mh - ml
    m2, _ = _level(p, 2 * tau, frame_ms)
    if m is not None and m2 is not None:
        feats["fb_db"] = m2 - m
    return {"time_ms": tau * frame_ms, "features": feats, "curve": x, "starts": int(len(ev["t"]))}


def features(y, sr=SR):
    """-> (time_ms or None, [FEATURES values in order])."""
    m = measure(y, sr)
    return m["time_ms"], [float(m["features"][f]) for f in FEATURES]


def classic_on(feats):
    """(Pure.) The declared no-learning rule, a row beside only: on when the halves agree and the prominence, the
    one-way share and the band support are at least CLASSIC's."""
    return bool(feats["halves_agree"] >= 1.0 and all(feats[k] >= v for k, v in CLASSIC.items()))


def time_hit(read_ms, true_ms, tol=AGREE):
    """(Pure.) Is a read time within tol (10% by default; the screen's 5% row passes 0.05) of the true time?"""
    if read_ms is None or true_ms is None or not (math.isfinite(read_ms) and math.isfinite(true_ms)) or true_ms <= 0:
        return False
    return abs(read_ms - true_ms) <= tol * true_ms


def declaration():
    """The measure's constants and their sources, for the ledger (`board_delay.declaration`)."""
    return {"features": list(FEATURES), "sr": SR, "n_fft": N_FFT, "hop": HOP, "bands": BANDS, "f_lo": F_LO,
            "f_hi": F_HI, "rise_ms": RISE_MS, "rise_db": RISE_DB, "peak_ms": PEAK_MS, "level_ms": LEVEL_MS,
            "rise_cap_db": RISE_CAP_DB, "floor_db": FLOOR_DB, "quieter_db": QUIETER_DB, "depth_db": DEPTH_DB, "lag_ms": list(LAG_MS),
            "lag_max_ms": LAG_MAX_MS, "smooth_rel": SMOOTH_REL, "agree": AGREE, "rep_win_rel": REP_WIN_REL,
            "low_bands": LOW_BANDS, "fill": dict(FILL), "classic": dict(CLASSIC), "source": CONSTANTS_SOURCE}
