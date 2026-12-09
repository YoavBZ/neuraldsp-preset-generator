"""The time-order echo measure (`learn/echo_asym.py`, brd-delay's unit U1) on made-up synthetic notes: a digital echo
timed within 5%, a drifting (tape-like) echo still timed while the stem cepstrum loses it, a steady rhythm with no echo
scoring no one-way excess at its own period, dry notes off by the classic rule, and determinism. Standard library at
the measure's import; numpy only inside."""

import math

import pytest

from learn import echo_asym as EA

SR = 48000


def _notes(np, seed, secs=10.0, regular=None, jitter_db=3.0):
    rng = np.random.default_rng(seed)
    n = int(secs * SR)
    y = np.zeros(n)
    t = 0.05
    L = int(0.8 * SR)
    tt = np.arange(L) / SR
    env = np.minimum(tt / 0.005, 1) * np.exp(-tt / 0.3)
    while t < secs - 0.2:
        f0 = rng.uniform(110, 660)
        amp = 10 ** (rng.uniform(-jitter_db, jitter_db) / 20) if jitter_db else 1.0
        x = sum((0.6 ** h) * np.sin(2 * np.pi * f0 * (h + 1) * tt + rng.uniform(0, 6.28)) for h in range(6)) * env * amp
        s = int(t * SR)
        e = min(n, s + L)
        y[s:e] += x[:e - s]
        t += regular if regular else rng.uniform(0.15, 0.6)
    return y


def _echo(np, y, ms, mix=0.35, fb=0.3, drift=0.0, reps=4):
    n = len(y)
    t = np.arange(n) / SR
    out = y.copy()
    src = np.arange(n, dtype=float)
    for k in range(1, reps + 1):
        d = k * ms / 1000 * SR * (1 + drift * np.sin(2 * np.pi * 0.5 * t))
        out += mix * fb ** (k - 1) * np.interp(src - d, src, y, left=0, right=0)
    return out


@pytest.fixture(scope="module")
def np():
    return pytest.importorskip("numpy")


@pytest.fixture(scope="module")
def dry(np):
    return _notes(np, 1)


def test_the_constants_and_the_features_are_declared():
    d = EA.declaration()
    assert d["features"] == list(EA.FEATURES) and len(set(EA.FEATURES)) == len(EA.FEATURES)
    assert set(EA.FILL) <= set(EA.FEATURES) and set(EA.CLASSIC) <= set(EA.FEATURES)
    assert EA.LAG_MS == (60, 800) and EA.LAG_MAX_MS > EA.LAG_MS[1]


def test_time_hit_on_its_edges():
    assert EA.time_hit(110.0, 100.0) and EA.time_hit(90.0, 100.0)
    assert not EA.time_hit(111.0, 100.0) and not EA.time_hit(None, 100.0) and not EA.time_hit(100.0, None)
    assert not EA.time_hit(math.nan, 100.0) and not EA.time_hit(104.0, 0.0)
    assert EA.time_hit(104.9, 100.0, 0.05) and not EA.time_hit(105.1, 100.0, 0.05)


@pytest.mark.parametrize("ms,mix,fb", [(350, 0.35, 0.3), (180, 0.10, 0.3), (90, 0.20, 0.3), (700, 0.30, 0.2)])
def test_a_digital_echo_is_timed_within_5_percent(np, dry, ms, mix, fb):
    m = EA.measure(_echo(np, dry, ms, mix, fb))
    assert EA.time_hit(m["time_ms"], ms, 0.05), m["time_ms"]
    assert EA.classic_on(m["features"])


def test_a_drifting_echo_is_timed_while_the_cepstrum_loses_it(np, dry):
    from learn import fx_reader as FX

    y = _echo(np, dry, 350, drift=0.003)
    m = EA.measure(y)
    assert EA.time_hit(m["time_ms"], 350, 0.05), m["time_ms"]
    still = FX.cep_pick(FX.cepstrum(_echo(np, dry, 350)))
    lost = FX.cep_pick(FX.cepstrum(y))
    assert abs(still[0] - 350) <= 0.05 * 350                     # the cepstrum times the steady echo
    assert abs(lost[0] - 350) > 0.10 * 350 or lost[1] < 0.5 * still[1]   # and loses the drifting one


def test_a_steady_rhythm_has_no_one_way_excess_at_its_period(np):
    m = EA.measure(_notes(np, 2, regular=0.4, jitter_db=2.0))
    assert m["curve"][400] <= 1e-3, m["curve"][400]               # forward and backward balance at the rhythm's period


@pytest.mark.parametrize("seed", [1, 3, 4])
def test_dry_notes_are_off_by_the_classic_rule(np, seed):
    m = EA.measure(_notes(np, seed))
    assert not EA.classic_on(m["features"])
    assert all(math.isfinite(v) for v in m["features"].values())


def test_silence_gives_no_time_and_the_fills(np):
    m = EA.measure(np.zeros(SR * 2))
    assert m["time_ms"] is None and m["starts"] == 0
    assert all(m["features"][k] == v for k, v in EA.FILL.items())


def test_the_measure_is_deterministic(np, dry):
    y = _echo(np, dry, 250)
    a, b = EA.features(y), EA.features(y.copy())
    assert a == b
