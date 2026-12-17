import math

import numpy as np
import pandas as pd
import pytest

from sleeve import evaluate


def _series(n, mu, sd, seed):
    return pd.Series(np.random.default_rng(seed).normal(mu, sd, n))


def test_measures():
    r = pd.Series([0.10, -0.20, 0.05, -0.10, 0.30])
    assert evaluate.max_drawdown(r) == pytest.approx(1 - 0.8 * 1.05 * 0.9 / 1.0, rel=1e-12)
    assert evaluate.cvar_loss(r, 0.2) == pytest.approx(0.20)
    assert evaluate.cvar_loss(r, 0.4) == pytest.approx(0.15)
    x = _series(600, 0.01, 0.04, 1)
    assert evaluate.sharpe(x) == pytest.approx(x.mean() / x.std() * math.sqrt(12))


def test_ledoit_wolf_equal_sharpe_ratios():
    a = _series(240, 0.005, 0.04, 2)
    b = a.mean() + (_series(240, 0, 1, 3) - _series(240, 0, 1, 3).mean()) / _series(240, 0, 1, 3).std() * a.std()
    res = evaluate.ledoit_wolf(a, b, n_boot=499)
    assert abs(res["diff"]) < 1e-9 and res["p_value"] > 0.9


def test_ledoit_wolf_refuses_identical_series():
    a = _series(240, 0.005, 0.04, 2)
    with pytest.raises(ValueError):
        evaluate.ledoit_wolf(a, a, n_boot=9)


def test_ledoit_wolf_detects_a_large_difference():
    noise = _series(480, 0.0, 0.04, 4)
    a, b = noise + 0.02, noise.shift(1).fillna(0.0) * 0.5 + _series(480, 0.0, 0.03, 5)
    res = evaluate.ledoit_wolf(a, b, n_boot=499)
    assert res["diff"] > 0 and res["p_value"] < 0.05 and res["ci_low"] > 0


def test_stationary_bootstrap_blocks():
    idx = evaluate.stationary_indices(10_000, 6.0, np.random.default_rng(0))
    assert idx.min() >= 0 and idx.max() < 10_000
    jumps = (np.diff(idx) != 1) & ~((idx[:-1] == 9_999) & (idx[1:] == 0))
    assert 4.5 < 1.0 / jumps.mean() < 7.5


def test_mean_over_mask():
    n = 360
    d = pd.Series(np.random.default_rng(6).normal(0, 0.01, n))
    mask = pd.Series(np.arange(n) % 10 < 3)
    shifted = d + np.where(mask, 0.01, 0.0)
    res = evaluate.mean_over_mask(shifted, mask, n_boot=499)
    assert res["months"] == mask.sum() and res["ci_low"] > 0 and res["p_one_sided"] < 0.05
    null = evaluate.mean_over_mask(d, mask, n_boot=499)
    assert null["p_one_sided"] > 0.05


def test_spa():
    n = 300
    rng = np.random.default_rng(7)
    bad = pd.DataFrame(rng.normal(-0.002, 0.01, (n, 5)))
    assert evaluate.spa(bad, n_boot=499)["p_consistent"] > 0.2
    good = bad.copy()
    good[5] = rng.normal(0.004, 0.01, n)
    res = evaluate.spa(good, n_boot=499)
    assert res["p_consistent"] < 0.05
    assert res["p_lower"] <= res["p_consistent"] <= res["p_upper"]


def test_vol_matched_differences_scale_to_benchmark():
    b = _series(400, 0.004, 0.02, 8)
    v = pd.DataFrame({"x": 2.0 * b})
    d = evaluate.vol_matched_differences(v, b)
    assert d["x"].abs().max() < 1e-12


def test_holm():
    adj = evaluate.holm({"a": 0.01, "b": 0.04})
    assert adj["a"] == pytest.approx(0.02) and adj["b"] == pytest.approx(0.04)


def test_conditional_corr():
    y = _series(1000, 0, 1, 9)
    assert evaluate.conditional_corr(-y, y, 0.1) == pytest.approx(-1.0)
