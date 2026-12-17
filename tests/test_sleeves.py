import numpy as np
import pandas as pd
import pytest

from sleeve import costs
from sleeve.config import DEFAULT, SECTOR_COST_BPS
from sleeve.data import month_end_values, monthly_returns
from sleeve.sleeves import build_sleeves, daily_returns, long_only_raw, scaled, trend_raw

CFG = DEFAULT.with_(min_history_months=12)


def test_long_only_is_equal_weight_over_eligible_markets(prices):
    w = long_only_raw(prices, CFG)
    assert np.allclose(w.sum(axis=1)[w.sum(axis=1) > 0], 1.0)
    first_cattle = w["cattle"].gt(0).idxmax()
    first_obs = prices["cattle"].first_valid_index().to_period("M")
    assert first_cattle >= first_obs + CFG.min_history_months  # needs 12 month-ends, then applies a month later


def test_trend_sign_follows_the_12_month_change(prices):
    w = trend_raw(prices, CFG)
    m_end = month_end_values(np.log(prices))
    for col in ("oil", "gold"):
        held = w[col][w[col] != 0]
        month = held.index[-1]
        decided = month - 1
        own = np.log(prices[col].dropna())
        last = own[own.index.to_period("M") <= decided]
        change = last.iloc[-1] - last.iloc[-1 - CFG.trend_lookback]
        assert np.sign(held.iloc[-1]) == np.sign(change)
    assert m_end.notna().any().all()


@pytest.mark.parametrize("method", ["static", "ewma"])
def test_no_look_ahead(prices, method):
    """Changing prices after a cut leaves every weight held up to the month after the cut unchanged."""
    cut = pd.Timestamp("2006-06-30")
    shocked = prices.copy()
    after = shocked.index > cut
    shocked.loc[after] = shocked.loc[after] * np.linspace(1.0, 3.0, after.sum())[:, None]
    for raw_fn in (long_only_raw, trend_raw):
        a = scaled(raw_fn(prices, CFG), daily_returns(prices), CFG, method)
        b = scaled(raw_fn(shocked, CFG), daily_returns(shocked), CFG, method)
        upto = cut.to_period("M") + 1
        pd.testing.assert_frame_equal(a.loc[:upto], b.loc[:upto])


def test_scaling_hits_the_target_on_average(prices, sectors):
    sl = build_sleeves(prices, sectors, CFG)["T_static"]
    realised = sl.gross.iloc[24:].std() * np.sqrt(12)
    assert 0.06 < realised < 0.15


def test_constant_prices_leave_only_costs(sectors):
    idx = pd.bdate_range("2000-01-03", periods=900)
    flat = pd.DataFrame(100.0, index=idx, columns=list(sectors))
    w = long_only_raw(flat, CFG)
    w = w.loc[w.sum(axis=1) > 0]
    r_m = monthly_returns(month_end_values(flat))
    rt = costs.round_trip(sectors, w.columns)
    assert (w * r_m.reindex(w.index)).sum(axis=1).abs().max() == 0.0
    tc = costs.trading_cost(w, r_m, rt)
    assert tc.iloc[0] == pytest.approx((w.iloc[0] * rt / 2).sum())
    assert tc.iloc[1:].abs().max() < 1e-15  # equal weights on flat prices: no drift, no trade


def test_roll_cost_matches_the_schedule(sectors):
    w = pd.DataFrame({"oil": [1.0], "corn": [0.0]}, index=pd.period_range("2010-01", periods=1, freq="M"))
    rt = costs.round_trip(sectors, w.columns)
    rc = costs.roll_cost(w, rt, costs.rolls_per_month(sectors, w.columns))
    assert rc.iloc[0] == pytest.approx(SECTOR_COST_BPS["energy"] / 1e4 * 12 / 12)


def test_net_return_subtracts_costs_and_fee(prices, sectors):
    sl = build_sleeves(prices, sectors, CFG)["L_static"]
    diff = sl.gross - sl.net(cost_mult=2.0, roll_mult=0.5, fee_bps=120.0)
    assert np.allclose(diff, 2.0 * (sl.trade_cost + 0.5 * sl.roll_cost) + 0.012 / 12)
