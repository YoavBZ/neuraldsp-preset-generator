"""brd-dial's nets (`learn/board_dial.py`; unit U2). `full_space.build_net` changed in two ways, built here (full_space.py
is imported, never edited): no class input, and a class head. dial-p is that net; dial-t adds a lag branch.

**The net.** The same body (residual conv blocks on the stem's and the mix's log-mel, two channels), the same mixture,
switch, mic and amp heads over full_space's layout, the same trunk. The condition joining the trunk is the amp's one-hot
and the two channels' loudness (song_model.cond_vec less the class: 5 values). The class head reads the audio features
alone, as the amp head does, so the class is one answer a song whatever the amp it is run for (the product needs the class
before it picks the amp: the class picks the stock DIs).

**dial-t's lag branch.** Per band of the stem (8 groups of 12 mel bands), the onset envelope (the half-wave rectified
log-mel flux at 100 Hz): its normalised autocorrelation, at its maximum in each of 24 log-spaced lag bins covering 60 to
800 ms, and its modulation spectrum in 24 log-spaced bins from 0.5 to 16 Hz (`lag_features`, numpy, one half). An MLP
joins it to the trunk.

**The loss.** `full_space.loss_fn` on the first six outputs (the switched-off mask, the amp head), plus the class head's
binary cross-entropy on the rows that carry a class (a wide draw carries none: -1).

**The gradient check** (the MPS stft lesson): before any long run, the first real batch's whole flattened gradient on the
device against the CPU's at the real batch (`grad_check`, board_retrain.P5's bounds). Gradients are scaled by hand
(`direct_stems.grad_norm`); `clip_grad_norm_` is never used (it has returned NaN on MPS).

Standard library at import; torch and numpy are imported where used. Tests: tests/test_dial_net.py.
"""

from __future__ import annotations

import math
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

COND = 3 + 2                                       # the amp's one-hot and the two channels' loudness (no class)
LAG_BANDS, LAG_LAGS, LAG_MODS = 8, 24, 24
LAG_MS = (60.0, 800.0)
MOD_HZ = (0.5, 16.0)
ENV_HZ = 100.0                                     # song_aug.HOP at 48 kHz: one frame every 10 ms
LAG_SHAPE = (LAG_BANDS, LAG_LAGS + LAG_MODS)
EPOCHS, PATIENCE, BATCH, LR, GRAD_NORM = 30, 4, 64, 1e-3, 5.0
MAX_SKIP_SHARE = 0.05                              # pretrain_set.MAX_SKIP_SHARE: an epoch skipping more aborts


def cond_vec(amp, lufs):
    """(numpy.) The condition: the amp's one-hot and (LUFS + 20) / 10 of the two channels (song_model.cond_vec's
    scaling, no class)."""
    import numpy as np

    from learn import full_space as F

    v = np.zeros(COND, np.float32)
    v[F.AMPS.index(amp)] = 1
    v[3:] = (np.asarray(lufs, np.float32) + 20.0) / 10.0
    return v


# --- dial-t's lag features (numpy) --------------------------------------------------------------------------------------------

def _log_points(lo, hi, n):
    return [lo * (hi / lo) ** (i / (n - 1)) for i in range(n)]


def lag_frames():
    """(Pure.) The autocorrelation's lags in envelope frames: 24 log-spaced from 60 to 800 ms, rounded (repeats kept so
    the shape is fixed)."""
    return [int(round(ms / 1000.0 * ENV_HZ)) for ms in _log_points(*LAG_MS, LAG_LAGS)]


def lag_edges():
    """(Pure.) Each lag bin's frame range [a, c]: from the midpoint with the lag below to the midpoint with the lag above
    (geometric), so the bins cover every frame from 60 to 800 ms and a period between two centres is not lost."""
    pts = _log_points(*LAG_MS, LAG_LAGS)
    fr = [ms / 1000.0 * ENV_HZ for ms in pts]
    mids = [math.sqrt(fr[i] * fr[i + 1]) for i in range(len(fr) - 1)]
    out = []
    for i in range(len(fr)):
        a = int(math.ceil(mids[i - 1])) if i else int(round(fr[0]))
        c = int(math.floor(mids[i])) if i < len(mids) else int(round(fr[-1]))
        out.append((a, max(a, c)))
    return out


def lag_features(mel_db):
    """dial-t's input from one half's log-mel in dB ([96, frames]; `song_aug.logmel` or dequantised `halves_mel`).
    -> float32 [8, 48]: per band the onset envelope's autocorrelation (normalised by lag 0), its maximum over each lag
    bin (`lag_edges`, centred on `lag_frames()`), then its
    modulation spectrum (log1p of the mean |FFT| in 24 log-spaced bins, 0.5-16 Hz, scaled to unit maximum)."""
    import numpy as np

    m = np.asarray(mel_db, np.float64)
    if m.ndim != 2 or m.shape[0] % LAG_BANDS:
        raise ValueError(f"mel {m.shape}: need [{LAG_BANDS} x k, frames]")
    bands = m.reshape(LAG_BANDS, m.shape[0] // LAG_BANDS, m.shape[1]).mean(1)
    env = np.maximum(np.diff(bands, axis=1), 0.0)
    env = env - env.mean(1, keepdims=True)
    n = env.shape[1]
    out = np.zeros(LAG_SHAPE, np.float32)
    lags = lag_frames()
    spec = np.abs(np.fft.rfft(env, axis=1))
    freqs = np.fft.rfftfreq(n, 1.0 / ENV_HZ)
    edges = _log_points(MOD_HZ[0], MOD_HZ[1], LAG_MODS + 1)
    lo_k, hi_k = lags[0], lags[-1]
    edges_k = lag_edges()
    for b in range(LAG_BANDS):
        e = env[b]
        z = float(np.dot(e, e))
        if z > 0:
            ac = {k: (float(np.dot(e[:n - k], e[k:]) / z) if k < n else 0.0) for k in range(lo_k, hi_k + 1)}
            out[b, :LAG_LAGS] = [max(ac[k] for k in range(a, c + 1)) for a, c in edges_k]
        mod = []
        for j in range(LAG_MODS):
            sel = (freqs >= edges[j]) & (freqs < edges[j + 1])
            mod.append(float(spec[b, sel].mean()) if sel.any() else 0.0)
        mod = np.log1p(np.asarray(mod))
        out[b, LAG_LAGS:] = mod / mod.max() if mod.max() > 0 else mod
    return out


# --- the nets ----------------------------------------------------------------------------------------------------------------

def build_net(lag=False, width=None):
    """dial-p (lag False) or dial-t (lag True). forward(x [N, 2, 96, T], cond [N, 5], lag [N, 8, 48] or None) ->
    (logpi, mu, ls, switch logits, [mic logits], amp logits, class logit [N])."""
    import torch
    import torch.nn as nn

    from learn import full_space as F
    from learn import pretrain_set as PS
    from learn import song_model as SM

    width = width or PS.WIDTHS

    class Block(nn.Module):                         # full_space.build_net's block, unchanged
        def __init__(self, i, o):
            super().__init__()
            self.net = nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(),
                                     nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU())
            self.skip = nn.Conv2d(i, o, 1)
            self.pool = nn.AvgPool2d(2)

        def forward(self, x):
            return self.pool(self.net(x) + self.skip(x))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            c = (2, *width)
            self.lag_on = bool(lag)
            self.body = nn.Sequential(*[Block(c[j], c[j + 1]) for j in range(len(width))])
            feat = width[-1] * (96 // 2 ** len(width)) * 2
            lag_dim = 128 if lag else 0
            if lag:
                self.lag = nn.Sequential(nn.Flatten(), nn.Linear(LAG_BANDS * (LAG_LAGS + LAG_MODS), 256), nn.ReLU(),
                                         nn.Linear(256, lag_dim), nn.ReLU())
            d = feat + COND + lag_dim
            self.amp = nn.Sequential(nn.Linear(feat, 256), nn.ReLU(), nn.Linear(256, len(F.AMPS)))
            self.cls = nn.Sequential(nn.Linear(feat, 256), nn.ReLU(), nn.Linear(256, 1))
            self.trunk = nn.Sequential(nn.Linear(d, 256), nn.ReLU(), nn.Dropout(0.2), nn.Linear(256, 256), nn.ReLU())
            n = len(F.CONT)
            self.pi = nn.Linear(256, SM.K_MIX)
            self.mu = nn.Linear(256, SM.K_MIX * n)
            self.ls = nn.Linear(256, SM.K_MIX * n)
            self.sw = nn.Linear(256, len(F.SW))
            self.cat = nn.ModuleList([nn.Linear(256, len(F.MICS)) for _ in F.CAT])

        def forward(self, x, cond, lag_x=None):
            h = self.body(x)
            h = torch.cat([h.mean(-1), h.std(-1)], dim=1).flatten(1)
            amp = self.amp(h)                                   # the audio only
            cls = self.cls(h).squeeze(-1)                       # the audio only: one class a song
            parts = [h, cond]
            if self.lag_on:
                if lag_x is None:
                    raise ValueError("dial-t needs its lag input")
                parts.append(self.lag(lag_x))
            h = self.trunk(torch.cat(parts, dim=1))
            n = len(F.CONT)
            return (torch.log_softmax(self.pi(h), -1), torch.sigmoid(self.mu(h)).view(-1, SM.K_MIX, n),
                    self.ls(h).view(-1, SM.K_MIX, n).clamp(-6, 1), self.sw(h), [c(h) for c in self.cat], amp, cls)

    return Net()


def loss_fn(out, c, cm, s, sm, k, km, a, y_cls):
    """`full_space.loss_fn` (imported) on the first six outputs, plus the class head's BCE where y_cls >= 0."""
    import torch.nn.functional as Fn

    from learn import full_space as F

    base = F.loss_fn(out[:6], c, cm, s, sm, k, km, a)
    keep = y_cls >= 0
    if keep.any():
        return base + Fn.binary_cross_entropy_with_logits(out[6][keep], y_cls[keep].float())
    return base + out[6].sum() * 0.0


def run_nets(nets, X, C, L=None, batch=128):
    """-> per seed, per row: full_space.run_nets' six outputs as numpy, and the class logit."""
    import numpy as np
    import torch

    outs = [[] for _ in nets]
    with torch.no_grad():
        for j in range(0, len(X), batch):
            x = torch.tensor(np.asarray(X[j:j + batch], np.float32))
            c = torch.tensor(np.asarray(C[j:j + batch], np.float32))
            lg = None if L is None else torch.tensor(np.asarray(L[j:j + batch], np.float32))
            for k, net in enumerate(nets):
                o = net(x, c, lg)
                for n in range(len(x)):
                    outs[k].append((o[0][n].numpy(), o[1][n].numpy(), o[2][n].numpy(), o[3][n].numpy(),
                                    [z[n].numpy() for z in o[4]], o[5][n].numpy(), float(o[6][n])))
    return outs


def readout(outs):
    """One input's readout: `full_space.readout` on the six outputs (mixture medians, switch probabilities, mics, amp),
    plus "cls_p": the mean p(crunch) over seeds and "cls_p_seed"."""
    from learn import full_space as F

    r = F.readout([o[:6] for o in outs])
    ps = [1.0 / (1.0 + math.exp(-float(o[6]))) for o in outs]
    r["cls_p"] = sum(ps) / len(ps)
    r["cls_p_seed"] = ps
    return r


# --- the gradient check (MPS against CPU, at the real batch) ---------------------------------------------------------------------

def flat_grad(net):
    import torch

    return torch.cat([p.grad.detach().cpu().double().flatten() for p in net.parameters() if p.grad is not None])


def no_dropout(net):
    import torch.nn as nn

    for m in net.modules():
        if isinstance(m, nn.Dropout):
            m.eval()
    return net


def grad_check(lag, batch, device, seed=0):
    """The first real batch's whole flattened gradient on `device` against the CPU's (the same weights, dropout off,
    batch norm in training mode), and the loss's relative difference. batch: (x, cond, lag_x or None, c, cm, s, sm, k, km,
    a, y_cls) as CPU tensors. -> {"rel_l2", "cos", "loss_cpu", "loss_dev", "loss_rel", "pass"} by board_retrain.P5's
    bounds (relative L2 at most 1%, cosine at least 0.999, loss within 0.5%)."""
    import numpy as np
    import torch

    from learn import board_retrain as T

    torch.manual_seed(seed)
    ref = no_dropout(build_net(lag).train())
    state = {k: v.detach().clone() for k, v in ref.state_dict().items()}

    def one(dev):
        net = no_dropout(build_net(lag).train())
        net.load_state_dict(state)
        net = net.to(dev)
        b = [None if t is None else t.to(dev) for t in batch]
        x, cond, lg, c, cm, s, sm, k, km, a, yc = b
        loss = loss_fn(net(x, cond, lg), c, cm, s, sm, k, km, a, yc)
        net.zero_grad()
        loss.backward()
        return float(loss.detach().cpu()), flat_grad(net).numpy()
    lc, gc = one(torch.device("cpu"))
    ld, gd = one(torch.device(device))
    if not (np.isfinite(gc).all() and np.isfinite(gd).all() and math.isfinite(lc) and math.isfinite(ld)):
        return {"rel_l2": None, "cos": None, "loss_cpu": lc, "loss_dev": ld, "loss_rel": None, "pass": False}
    na, nb = float(np.linalg.norm(gc)), float(np.linalg.norm(gd))
    rel = float(np.linalg.norm(gc - gd) / (na + 1e-30))
    cos = float(gc @ gd / (na * nb + 1e-30))
    lrel = abs(ld - lc) / abs(lc) if lc else math.inf
    return {"rel_l2": rel, "cos": cos, "loss_cpu": lc, "loss_dev": ld, "loss_rel": lrel,
            "pass": T.grad_check(rel, cos) and lrel <= T.P5["mps_cpu_val_rel"]}


# --- training (part C's recipe, the device's own loop) ---------------------------------------------------------------------------

def train(lag, batches, es_batches, seed, device, epochs=EPOCHS, patience=PATIENCE, log=None, init=None):
    """Adam (LR), gradients scaled to norm GRAD_NORM by hand, early stopping on the early-stopping batches' mean loss
    (patience), at most `epochs`. batches(epoch) -> iterable of batch tuples (`grad_check`'s order, CPU tensors);
    es_batches() -> the same, fixed. -> (best state on the CPU, best epoch, [epoch records])."""
    import torch

    from learn import direct_stems as DS

    torch.manual_seed(seed)
    dev = torch.device(device)
    net = build_net(lag)
    if init is not None:
        net.load_state_dict(init)
    net = net.to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    best, best_state, best_ep, bad, rec = math.inf, None, None, 0, []

    def on(b):
        return [None if t is None else t.to(dev) for t in b]
    for ep in range(epochs):
        net.train()
        tl, skipped, steps = [], 0, 0
        for b in batches(ep):
            x, cond, lg, c, cm, s, sm, k, km, a, yc = on(b)
            loss = loss_fn(net(x, cond, lg), c, cm, s, sm, k, km, a, yc)
            opt.zero_grad()
            loss.backward()
            g = DS.grad_norm(net.parameters())
            steps += 1
            if torch.isfinite(g) and torch.isfinite(loss):
                for q in net.parameters():
                    if q.grad is not None:
                        q.grad.mul_(min(1.0, GRAD_NORM / (float(g) + 1e-9)))
                opt.step()
                tl.append(float(loss.detach()))
            else:
                skipped += 1
        if skipped > MAX_SKIP_SHARE * max(1, steps):
            raise SystemExit(f"epoch {ep}: {skipped} of {steps} steps non-finite")
        net.eval()
        with torch.no_grad():
            el = [float(loss_fn(net(x, cond, lg), c, cm, s, sm, k, km, a, yc))
                  for x, cond, lg, c, cm, s, sm, k, km, a, yc in (on(b) for b in es_batches())]
        v = sum(el) / len(el) if el else math.inf
        rec.append({"epoch": ep, "train": sum(tl) / max(1, len(tl)), "es": v, "skipped": skipped})
        if log:
            log(rec[-1])
        if math.isfinite(v) and v < best - 1e-4:
            best, best_ep, bad = v, ep, 0
            best_state = {k: t.detach().cpu().clone() for k, t in net.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    if best_state is None:
        raise SystemExit("no finite early-stopping loss")
    return best_state, best_ep, rec


def load(state, lag):
    net = build_net(lag)
    net.load_state_dict(state)
    return net.eval()
