"""brd-dial's nets (`learn/dial_net.py`, unit U2): full_space's net with no class input and a class head (dial-p), the lag
branch (dial-t), the loss, the readout, the gradient check (CPU against CPU here; MPS against CPU at the real batch where
MPS exists), a tiny training run and the lag features. torch and numpy behind importorskip (CI has neither)."""

import ast
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
T_SMALL = 64                                            # frames: a small input for the shape tests
T_REAL = 446                                            # one 4.5-s half at hop 480 (song_aug.logmel, n_fft 2048)


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "dial_net.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "math", "pathlib", "sys"}


def _batch(torch, n=8, t=T_SMALL, lag=False, seed=0, cls=None):
    from learn import dial_net as N
    from learn import full_space as F

    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 2, 96, t, generator=g)
    cond = torch.rand(n, N.COND, generator=g)
    lg = torch.rand(n, *N.LAG_SHAPE, generator=g) if lag else None
    c = torch.rand(n, len(F.CONT), generator=g)
    cm = (torch.rand(n, len(F.CONT), generator=g) > 0.3).float()
    s = (torch.rand(n, len(F.SW), generator=g) > 0.5).float()
    sm = torch.ones(n, len(F.SW))
    k = torch.randint(0, len(F.MICS), (n, len(F.CAT)), generator=g)
    km = torch.ones(n, len(F.CAT))
    a = torch.randint(0, 3, (n,), generator=g)
    yc = torch.tensor(cls if cls is not None else [i % 2 for i in range(n)])
    return (x, cond, lg, c, cm, s, sm, k, km, a, yc)


def test_dial_p_is_full_spaces_net_less_the_class_input_plus_a_class_head():
    torch = pytest.importorskip("torch")
    from learn import dial_net as N
    from learn import full_space as F

    ours = {k: tuple(v.shape) for k, v in N.build_net(False).state_dict().items()}
    theirs = {k: tuple(v.shape) for k, v in F.build_net().state_dict().items()}
    assert set(ours) - set(theirs) == {k for k in ours if k.startswith("cls.")}
    assert set(theirs) <= set(ours)
    diff = {k for k in theirs if ours[k] != theirs[k]}
    assert diff == {"trunk.0.weight"}                                                # 2 class inputs fewer
    assert theirs["trunk.0.weight"][1] - ours["trunk.0.weight"][1] == 2
    del torch


def test_forward_shapes_and_the_class_head_reads_the_audio_only():
    torch = pytest.importorskip("torch")
    from learn import dial_net as N
    from learn import full_space as F

    net = N.build_net(False).eval()
    x, cond, *_ = _batch(torch)
    o = net(x, cond)
    assert len(o) == 7 and o[1].shape[-1] == len(F.CONT) and o[3].shape[-1] == len(F.SW) and o[6].shape == (8,)
    o2 = net(x, cond * 0 + 0.5)
    assert torch.allclose(o[6], o2[6]) and torch.allclose(o[5], o2[5])               # class and amp: audio only
    assert not torch.allclose(o[3], o2[3])                                            # the trunk sees the condition


def test_dial_t_needs_and_uses_its_lag_input():
    torch = pytest.importorskip("torch")
    from learn import dial_net as N

    net = N.build_net(True).eval()
    x, cond, lg, *_ = _batch(torch, lag=True)
    with pytest.raises(ValueError):
        net(x, cond)
    a, b = net(x, cond, lg), net(x, cond, lg * 0)
    assert not torch.allclose(a[3], b[3]) and torch.allclose(a[6], b[6])


def test_the_loss_adds_the_class_term_only_where_a_class_is_known():
    torch = pytest.importorskip("torch")
    from learn import dial_net as N
    from learn import full_space as F

    torch.manual_seed(0)
    net = N.no_dropout(N.build_net(False).train())
    b = _batch(torch)
    x, cond, lg, c, cm, s, sm, k, km, a, yc = b
    out = net(x, cond)
    full = N.loss_fn(out, c, cm, s, sm, k, km, a, yc)
    none = N.loss_fn(out, c, cm, s, sm, k, km, a, -torch.ones_like(yc))
    assert torch.isfinite(full) and float(full.detach()) > float(none.detach())
    assert torch.allclose(none, F.loss_fn(out[:6], c, cm, s, sm, k, km, a))
    full.backward()
    assert all(p.grad is None or torch.isfinite(p.grad).all() for p in net.parameters())


def test_the_readout_adds_the_class_probability():
    torch = pytest.importorskip("torch")
    pytest.importorskip("scipy")
    from learn import dial_net as N

    nets = [N.build_net(False).eval() for _ in range(2)]
    x, cond, *_ = _batch(torch, n=3)
    outs = N.run_nets(nets, x.numpy(), cond.numpy())
    r = N.readout([o[0] for o in outs])
    assert 0.0 < r["cls_p"] < 1.0 and len(r["cls_p_seed"]) == 2 and "a2" in r and "sw_p" in r


def test_the_gradient_check_passes_cpu_against_cpu():
    torch = pytest.importorskip("torch")
    from learn import dial_net as N

    r = N.grad_check(False, _batch(torch), "cpu", seed=3)
    assert r["pass"] and r["rel_l2"] < 1e-6 and r["cos"] > 0.999999


def test_the_gradient_check_mps_against_cpu_at_the_real_batch():
    """The real batch: 64 rows, both channels at one half's full length. Runs only where MPS exists."""
    torch = pytest.importorskip("torch")
    if not torch.backends.mps.is_available():
        pytest.skip("no MPS here")
    from learn import dial_net as N

    r = N.grad_check(False, _batch(torch, n=N.BATCH, t=T_REAL), "mps", seed=4)
    assert r["pass"], r


def test_a_tiny_training_run_returns_its_best_state():
    torch = pytest.importorskip("torch")
    from learn import dial_net as N

    tr = [_batch(torch, n=8, seed=s) for s in range(2)]
    es = [_batch(torch, n=8, seed=9)]
    state, ep, rec = N.train(False, lambda e: iter(tr), lambda: iter(es), seed=1, device="cpu", epochs=3, patience=2)
    assert ep in (0, 1, 2) and len(rec) >= 1 and all("es" in r for r in rec)
    net = N.load(state, False)
    assert not net.training


def test_lag_features_find_a_periodic_onset():
    np = pytest.importorskip("numpy")
    from learn import dial_net as N

    mel = np.full((96, T_REAL), -60.0)
    mel[:, ::30] = 0.0                                                               # an onset every 300 ms
    f = N.lag_features(mel)
    assert f.shape == N.LAG_SHAPE and f.dtype == np.float32
    lags, edges = N.lag_frames(), N.lag_edges()
    lo, hi = edges[int(np.argmax(f[0, :N.LAG_LAGS]))]
    assert lo <= 30 <= hi                                                            # 30 frames is no bin's centre
    assert lags[0] == 6 and lags[-1] == 80
    assert set().union(*(range(a, c + 1) for a, c in edges)) == set(range(6, 81))   # every lag 60-800 ms is in a bin
    with pytest.raises(ValueError):
        N.lag_features(np.zeros((90, 10)))


def test_cond_vec_has_no_class():
    np = pytest.importorskip("numpy")
    from learn import dial_net as N

    v = N.cond_vec("sw50r", [-20.0, -10.0])
    assert v.tolist() == [0.0, 1.0, 0.0, 0.0, 1.0] and v.dtype == np.float32
