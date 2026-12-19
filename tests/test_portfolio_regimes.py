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


def _months(n, start="1970-01"):
    return pd.period_range(start, periods=n, freq="M")


def test_regime_runs_from_after_the_trough_to_the_peak():
    x = np.full(120, 0.03)
    x[30:61] = np.linspace(0.03, 0.12, 31)
    x[61:90] = np.linspace(0.12, 0.03, 29)
    infl = pd.Series(x, index=_months(120))
    reg = regimes.inflation_regimes(infl)
    assert len(reg) == 1
    assert reg.iloc[0]["peak"] == infl.index[60]
    assert reg.iloc[0]["trough"] == infl.index[30]  # latest month at the minimum before the run
    assert reg.iloc[0]["start"] == infl.index[31]
    assert regimes.episode_mask(infl.index, reg, "start", "peak").sum() == 30


def test_start_waits_for_inflation_to_leave_two_percent():
    x = np.r_[np.full(21, -0.01), np.full(19, 0.03), [0.019], np.full(9, 0.025), np.linspace(0.03, 0.08, 11),
              np.full(20, 0.03)]
    infl = pd.Series(x, index=_months(len(x)))
    reg = regimes.inflation_regimes(infl)
    assert reg.iloc[0]["trough"] == infl.index[20]
    assert reg.iloc[0]["start"] == infl.index[41]  # the month after the last month below 2%


def test_runs_merge_unless_inflation_halves():
    def series(dip, rise_from):
        x = np.full(80, 0.03)
        x[5:20] = np.linspace(0.03, 0.08, 15)
        x[20:26] = dip
        x[26:36] = np.linspace(rise_from, 0.07, 10)
        return pd.Series(x, index=_months(80))
    one = regimes.inflation_regimes(series(0.045, 0.045))  # stays above half of the 8% peak: one regime
    assert len(one) == 1 and one.iloc[0]["peak_inflation"] == pytest.approx(0.08)
    two = regimes.inflation_regimes(series(0.03, 0.035))   # falls below 4%: a new regime
    assert len(two) == 2 and two.iloc[1]["start"] == pd.Period("1972-03", freq="M")


def test_short_regimes_are_dropped():
    x = np.full(60, 0.03)
    x[20:24] = [0.04, 0.05, 0.06, 0.03]
    assert regimes.inflation_regimes(pd.Series(x, index=_months(60))).empty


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


def test_a_missing_price_month_is_filled_and_cannot_shift_inflation():
    from sleeve import data
    from sleeve.regimes import yoy
    months = pd.period_range("2024-01", "2026-03", freq="M")
    cpi = pd.Series(100.0 * 1.01 ** np.arange(len(months)), index=months)
    gap = cpi.drop(pd.Period("2025-10"))  # as on FRED for the US CPI
    # without filling: NaN for the gap and the month after, never a two-month change
    m = data.inflation_monthly(gap)
    assert np.isnan(m.loc[pd.Period("2025-10")]) and np.isnan(m.loc[pd.Period("2025-11")])
    assert m.loc[pd.Period("2025-12")] == pytest.approx(0.01)
    # year on year matched by calendar month, gap or not
    y = yoy(gap)
    assert y.loc[pd.Period("2026-03")] == pytest.approx(1.01 ** 12 - 1)
    assert pd.Period("2025-10") not in y.index
    # geometric fill: exact here, and the change across the gap is kept
    filled, which = data.fill_index_gaps(gap)
    assert which == ["2025-10"] and filled.loc[pd.Period("2025-10")] == pytest.approx(cpi.loc[pd.Period("2025-10")])
    assert np.allclose(data.inflation_monthly(filled).dropna(), 0.01)
    assert data.fill_index_gaps(cpi)[1] == []
