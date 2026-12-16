import numpy as np
import pandas as pd

from sleeve import currency
from sleeve.bonds import par_bond_monthly_return


def test_constant_yield_earns_the_yield():
    idx = pd.period_range("2001-01", periods=24, freq="M")
    r = par_bond_monthly_return(pd.Series(6.0, index=idx), maturity=10).dropna()
    assert np.allclose(r, 1.06 ** (1 / 12) - 1, atol=1e-14)


def test_rising_yield_loses_about_duration_times_the_move():
    idx = pd.period_range("2001-01", periods=2, freq="M")
    r = par_bond_monthly_return(pd.Series([5.0, 5.5], index=idx), maturity=10).iloc[-1]
    mod_duration = 7.72  # 10-year 5% par bond, annual coupons
    carry = 1.05 ** (1 / 12) - 1
    assert -0.005 * mod_duration * 1.05 < r - carry < -0.005 * mod_duration * 0.95


def test_currency_identity():
    rng = np.random.default_rng(3)
    idx = pd.period_range("2010-01", periods=120, freq="M")
    ex, pln, usd, fx = (pd.Series(rng.normal(m, s, len(idx)), index=idx)
                        for m, s in ((0.003, 0.04), (0.004, 0.001), (0.001, 0.001), (0.0, 0.03)))
    gap = currency.hedged(ex, pln) - currency.unhedged(ex, usd, fx)
    assert np.allclose(gap, currency.hedge_gap(ex, pln, usd, fx), atol=1e-15)


def test_hedge_cost_is_subtracted_monthly():
    idx = pd.period_range("2010-01", periods=3, freq="M")
    z = pd.Series(0.0, index=idx)
    assert np.allclose(currency.hedged(z, z, hedge_cost_bps=2.0), -0.0002)
