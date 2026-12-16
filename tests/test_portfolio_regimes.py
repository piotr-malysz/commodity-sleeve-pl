import numpy as np
import pandas as pd
import pytest

from sleeve import portfolio, regimes


def _legs(n=60, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.period_range("2000-01", periods=n, freq="M")
    return (pd.Series(rng.normal(0.007, 0.05, n), index=idx), pd.Series(rng.normal(0.004, 0.02, n), index=idx),
            pd.Series(rng.normal(0.003, 0.03, n), index=idx))


def test_zero_weight_is_the_baseline():
    eq, bd, sl = _legs()
    b = portfolio.baseline(eq, bd, 0.6, 0.001, 0.0005)
    pd.testing.assert_series_equal(portfolio.with_sleeve(eq, bd, sl, 0.0, 0.6, 0.001, 0.0005, 0.0), b)


def test_without_costs_monthly_rebalancing_is_the_weighted_sum():
    eq, bd, sl = _legs()
    r = portfolio.with_sleeve(eq, bd, sl, 0.1, 0.6, 0.0, 0.0, 0.0)
    assert np.allclose(r, 0.54 * eq + 0.36 * bd + 0.1 * sl)


def test_rebalancing_costs_are_charged_on_drift():
    eq, bd, _ = _legs()
    net = portfolio.baseline(eq, bd, 0.6, 0.001, 0.0005)
    gross = portfolio.baseline(eq, bd, 0.6, 0.0, 0.0)
    gap = gross - net
    assert gap.iloc[0] == 0.0 and (gap.iloc[1:] > 0).all() and gap.max() < 0.001


def _hill(n, start, peak, top, base=0.02):
    x = np.full(n, base)
    x[start:peak + 1] = np.linspace(base, top, peak - start + 1)
    down = np.linspace(top, base, peak - start + 1)
    x[peak:peak + len(down)] = down[:len(x[peak:peak + len(down)])]
    return x


def test_regimes_find_trough_and_peak():
    n = 240
    x = _hill(n, 30, 60, 0.12) + np.where(np.arange(n) > 140, _hill(n, 150, 170, 0.04) - 0.02, 0.0)
    x += np.where(np.arange(n) > 180, _hill(n, 190, 215, 0.08) - 0.02, 0.0)
    infl = pd.Series(x, index=pd.period_range("1970-01", periods=n, freq="M"))
    reg = regimes.inflation_regimes(infl, 0.05, 6)
    assert len(reg) == 2  # the 4% hill does not count
    assert reg.iloc[0]["peak"] == infl.index[60]
    assert reg.iloc[0]["trough"] == infl.index[30]  # latest month at the minimum before the run
    assert reg.iloc[1]["peak"] == infl.index[215]
    mask = regimes.episode_mask(infl.index, reg, "start", "peak")
    assert mask.sum() == (60 - 30) + (215 - reg.iloc[1]["trough"].ordinal + infl.index[0].ordinal)


def test_close_runs_are_merged():
    x = np.full(60, 0.02)
    x[10:20], x[23:30] = 0.06, 0.07
    reg = regimes.inflation_regimes(pd.Series(x, index=pd.period_range("1980-01", periods=60, freq="M")), 0.05, 6)
    assert len(reg) == 1 and reg.iloc[0]["peak_inflation"] == pytest.approx(0.07)


def test_crisis_episodes():
    idx = pd.period_range("2000-01", periods=12, freq="M")
    r = pd.Series([0.05, -0.08, -0.06, 0.02, 0.15, 0.01, -0.03, 0.01, 0.0, 0.0, 0.0, 0.0], index=idx)
    ep = regimes.crisis_episodes(r, 0.10)
    assert len(ep) == 1
    assert ep.iloc[0]["peak"] == idx[0] and ep.iloc[0]["trough"] == idx[2]
    assert ep.iloc[0]["depth"] == pytest.approx(0.92 * 0.94 - 1)
    assert ep.iloc[0]["recovered"] == idx[4]


def test_yoy():
    cpi = pd.Series(np.arange(100, 130, dtype=float), index=pd.period_range("2000-01", periods=30, freq="M"))
    y = regimes.yoy(cpi)
    assert y.index[0] == pd.Period("2001-01", freq="M") and y.iloc[0] == pytest.approx(112 / 100 - 1)
