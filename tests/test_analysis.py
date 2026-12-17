"""End-to-end run of one sample on synthetic data: checks the plumbing, not any finding."""

import numpy as np
import pandas as pd
import pytest

from sleeve import analysis, ucits
from sleeve.config import DEFAULT
from sleeve.data import monthly_returns
from sleeve.sleeves import build_sleeves

from .conftest import synthetic_prices

CFG = DEFAULT.with_(min_history_months=12, n_boot=99)



def _inputs(prices, sectors, pln: bool) -> analysis.SampleInputs:
    months = prices.index.to_period("M").unique()
    rng = np.random.default_rng(11)
    n = len(months)
    eq = pd.Series(rng.normal(0.007, 0.045, n), index=months)
    bd = pd.Series(rng.normal(0.004, 0.015, n), index=months)
    cash = pd.Series(0.002, index=months)
    cpi = pd.Series(100.0 * np.cumprod(1 + np.r_[np.full(n // 2, 0.002), np.full(n - n // 2, 0.006)]),
                    index=months)
    groups = ucits.commodity_groups(prices)
    inp = analysis.SampleInputs(
        name="synthetic", equity=eq, bond=bd, cash=cash, inflation=monthly_returns(cpi),
        inflation_yoy=(cpi / cpi.shift(12) - 1).dropna(), sleeves=build_sleeves(prices, sectors, CFG, groups),
        sectors=sectors, window=(str(months[30]), str(months[-1])), ucits_groups=groups)
    if pln:
        inp.cash_usd = pd.Series(0.001, index=months)
        inp.fx_return = pd.Series(rng.normal(0.0, 0.03, n), index=months) - 0.3 * eq
    return inp


@pytest.mark.parametrize("pln", [False, True])
def test_run_sample(sectors, pln):
    prices = synthetic_prices(n_days=3200)
    out = analysis.run_sample(_inputs(prices, sectors, pln), CFG)
    grid = out["grid"]
    n_modes = 2 if pln else 1
    assert len(grid) == 1 + 7 * n_modes * 4  # baseline + (L0 + 3 kinds x 2 scalings) x modes x 4 weights
    assert grid.iloc[0]["variant"] == "B"
    hyp = out["hypotheses"]
    assert {"H1", "H2", "H3_mdd_vs_B", "H5_L", "H5_T", "H6"} <= set(hyp)
    assert ("H4_cvar_unhedged_minus_hedged" in hyp) == pln
    assert 0.0 <= hyp["H2"]["p_value"] <= 1.0
    assert 0.0 <= out["spa"]["p_consistent"] <= 1.0
    assert set(out["ucits"]["sleeve"]) == {"L0", "L0_ucits", "L_static", "T_static", "M_static"}
    u = out["ucits"].set_index("sleeve")
    assert u.loc["L0_ucits", "share_of_months_in_breach_20"] == 0.0
    assert [p["premium_annual"] for p in out["power"]] == [0.20, 0.10]
    mix = out["mix_sensitivity"]
    assert sorted(mix["equity_weight"].unique()) == [0.4, 0.6]
    assert len(mix) == 2 * (1 + 3) and mix["sharpe_diff_T_minus_L"].notna().sum() == 2
    b60 = mix[(mix.equity_weight == 0.6) & (mix.variant == "B")]["sharpe"].iloc[0]
    assert b60 == pytest.approx(grid.iloc[0]["sharpe"])  # the headline mix is the grid's baseline
    costs = out["costs"]
    assert len(costs) == 3 * (1 + 3 * n_modes * 3)
    zero = costs[(costs.variant == "B")].set_index("cost_mult")["sharpe"]
    assert zero.loc[0.0] >= zero.loc[1.0] >= zero.loc[2.0]
    assert len(out["regimes"]) >= 1


def test_common_months_respect_the_window(sectors):
    inp = _inputs(synthetic_prices(n_days=3200), sectors, False)
    s = analysis.Sample(inp, CFG)
    assert s.months[0] >= pd.Period(inp.window[0], freq="M")
    assert s.baseline().index.equals(s.months)


def test_headline_baseline_is_60_40(sectors):
    from sleeve import portfolio

    inp = _inputs(synthetic_prices(n_days=3200), sectors, False)
    s = analysis.Sample(inp, CFG)
    expected = portfolio.baseline(inp.equity.reindex(s.months), inp.bond.reindex(s.months), 0.60,
                                  CFG.equity_trade_bps / 1e4, CFG.bond_trade_bps / 1e4)
    pd.testing.assert_series_equal(s.baseline(), expected)
