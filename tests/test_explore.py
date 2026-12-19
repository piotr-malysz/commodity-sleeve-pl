"""Analyses added after the first run (sleeve/explore.py)."""

import numpy as np
import pandas as pd
import pytest

from sleeve import explore

from .conftest import synthetic_prices
from .test_analysis import CFG, _inputs


def test_stepm_finds_only_the_variant_that_beats_the_benchmark():
    rng = np.random.default_rng(11)
    n = 400
    d = pd.DataFrame({"good": 0.01 + rng.normal(0, 0.02, n), "zero_a": rng.normal(0, 0.02, n),
                      "zero_b": rng.normal(0, 0.02, n)})
    out = explore.stepm(d, mean_block=3, n_boot=999, seed=1).set_index("variant")
    assert out.loc["good", "beats_B"] and not out.loc["zero_a", "beats_B"] and not out.loc["zero_b", "beats_B"]
    assert out.loc["good", "p_stepdown"] < 0.01
    ordered = out.sort_values("t", ascending=False)["p_stepdown"].to_numpy()
    assert np.all(np.diff(ordered) >= 0)  # stepdown p-values never fall as t falls
    again = explore.stepm(d, mean_block=3, n_boot=999, seed=1).set_index("variant")
    assert again.equals(out)


def test_slope_ci_recovers_a_known_slope():
    rng = np.random.default_rng(2)
    x = pd.Series(rng.normal(0, 0.03, 300))
    y = 0.5 * x + pd.Series(rng.normal(0, 0.005, 300))
    r = explore.slope_ci(y, x, mean_block=3, n_boot=499, seed=0, per=1.0)
    assert r["slope"] == pytest.approx(0.5, abs=0.03) and r["ci_low"] < 0.5 < r["ci_high"]
    assert r["p_one_sided"] < 0.01 and r["n"] == 300


def _two_markets(r1, r2, start="2001-01-31"):
    idx = pd.date_range(start, periods=len(r1) + 1, freq="ME")
    lvl = pd.DataFrame({"a": 100 * np.cumprod([1.0] + list(1 + np.asarray(r1))),
                        "b": 100 * np.cumprod([1.0] + list(1 + np.asarray(r2)))}, index=idx)
    months = pd.period_range(idx[1].to_period("M"), periods=len(r1), freq="M")
    w = pd.DataFrame(0.5, index=months, columns=["a", "b"])
    return lvl, w


def test_annual_rebalancing_drifts_within_the_year_and_resets_in_january():
    lvl, w = _two_markets([0.10] * 13, [0.0] * 13)  # February 2001 .. February 2002
    gross, wd = explore.annual_rebalanced(w, lvl)
    assert wd.iloc[0].tolist() == [0.5, 0.5]
    assert wd.loc[pd.Period("2001-03"), "a"] == pytest.approx(0.55 / 1.05)  # drifted towards the winner
    assert wd.loc[pd.Period("2002-01")].tolist() == [0.5, 0.5]  # reset in January
    assert gross.loc[pd.Period("2001-03")] == pytest.approx(0.55 / 1.05 * 0.10)
    lvl2, w2 = _two_markets([0.02] * 13, [0.02] * 13)
    same, _ = explore.annual_rebalanced(w2, lvl2)
    assert np.allclose(same, 0.02)  # equal returns: nothing to drift, same as monthly


def test_diversification_return_of_two_opposite_markets():
    a = 0.03
    r1 = [a if i % 2 == 0 else -a for i in range(12)]
    lvl, w = _two_markets(r1, [-x for x in r1], start="2000-12-31")
    dr = explore.diversification_return(w, lvl, w.index)
    # the portfolio never moves, so the whole average variance is the rebalancing return
    assert len(dr) == 1 and dr["dr_annual"].iloc[0] == pytest.approx(0.5 * np.var(r1, ddof=1) * 12)


@pytest.mark.parametrize("pln", [False, True])
def test_run_returns_every_part(sectors, pln):
    prices = synthetic_prices(n_days=3200)
    inp = _inputs(prices, sectors, pln=pln)
    out = explore.run(inp, CFG, prices)
    assert set(out) == {"h1_by_episode", "inflation_measures", "correlation_by_decade", "stepm", "rebalancing"}
    assert out["inflation_measures"]["measure"].iloc[-1] == "inflation surprise (slope)"
    assert out["correlation_by_decade"]["period"].iloc[-1] == "whole sample"
    assert out["stepm"]["beats_B"].dtype == bool
    assert {"L0_monthly", "L0_annual", "diversification_return"} <= set(out["rebalancing"])
    if len(out["h1_by_episode"]):
        assert {"diff_monthly", "without_diff_monthly", "without_p_one_sided"} <= set(out["h1_by_episode"].columns)
