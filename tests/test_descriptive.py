"""Risk contribution, turnover and cost drag (sleeve/descriptive.py)."""

import numpy as np
import pandas as pd
import pytest

from sleeve import analysis, descriptive, guard

from .conftest import synthetic_prices
from .test_analysis import CFG, _inputs


def test_risk_shares_of_uncorrelated_legs_follow_weight_squared_times_variance():
    rng = np.random.default_rng(0)
    data = pd.DataFrame({"equity": rng.normal(0, 0.04, 20000), "bond": rng.normal(0, 0.02, 20000)})
    out = descriptive.risk_shares(data, pd.Series({"equity": 0.6, "bond": 0.4}))
    var_e, var_b = 0.6**2 * 0.04**2, 0.4**2 * 0.02**2
    assert out["risk_share_equity"] == pytest.approx(var_e / (var_e + var_b), abs=0.01)
    assert out["risk_share_equity"] + out["risk_share_bond"] == pytest.approx(1.0)
    assert out["risk_share_sleeve"] == 0.0


def test_rebalancing_turnover_of_a_known_drift():
    months = pd.period_range("2001-01", periods=3, freq="M")
    data = pd.DataFrame({"equity": [0.10] * 3, "bond": [0.0] * 3}, index=months)
    # each month equity drifts from 0.5 to 0.55 / 1.05 and is traded back: 2 x (0.55 / 1.05 - 0.5) a month
    expected = 2 * (0.55 / 1.05 - 0.5) * 12
    got = descriptive.rebalancing_turnover(data, pd.Series({"equity": 0.5, "bond": 0.5}))
    assert got == pytest.approx(expected)


def test_sleeve_turnover_leaves_out_the_first_purchase_and_counts_sign_flips():
    months = pd.period_range("2001-01", periods=5, freq="M")
    r = pd.DataFrame({"a": 0.0}, index=months)
    still = pd.DataFrame({"a": 0.3}, index=months)
    assert descriptive.sleeve_turnover(still, r, months) == 0.0
    flip = pd.DataFrame({"a": [0.3, -0.3, 0.3, -0.3, 0.3]}, index=months)
    assert descriptive.sleeve_turnover(flip, r, months) == pytest.approx(0.6 * 12)


@pytest.mark.parametrize("pln", [False, True])
def test_table_covers_the_grid_and_its_costs_add_up(sectors, pln):
    inp = _inputs(synthetic_prices(n_days=3200), sectors, pln)
    s = analysis.Sample(inp, CFG)
    lvl = synthetic_prices(n_days=3200)
    t = descriptive.table(s, lvl)
    g = analysis.grid(s)
    assert t["variant"].tolist() == g["variant"].tolist()
    shares = t[["risk_share_equity", "risk_share_bond", "risk_share_sleeve"]].sum(axis=1)
    assert np.allclose(shares, 1.0)
    assert t.loc[0, "risk_share_sleeve"] == 0.0 and t.loc[0, "cost_drag_sleeve_annual"] == 0.0
    assert (t["cost_drag_annual"] > 0).all() and (t["rebalancing_turnover_annual"] > 0).all()
    rest = t.iloc[1:]
    assert (rest["sleeve_turnover_annual"] > 0).all()
    additive = rest[rest["mode"] != "unhedged"]  # unhedged costs are carried by the currency return too
    own = additive[["sleeve_trading_cost_annual", "sleeve_roll_cost_annual", "sleeve_hedge_cost_annual"]].sum(axis=1)
    assert np.allclose(additive["cost_drag_sleeve_annual"], additive["weight"] * own)
    check = descriptive.check_against_grid(s, g)
    assert check["variants"] == len(g) and check["max_abs_diff_sharpe"] < 1e-12
    rounded = g.copy()
    rounded[["sharpe", "ann_vol"]] = rounded[["sharpe", "ann_vol"]].map(lambda x: float(f"{x:.6g}"))
    assert descriptive.check_against_grid(s, rounded)["max_abs_diff_sharpe"] < 1e-5


def test_note_rerun_appends_to_a_scored_marker_only(tmp_path):
    guard.note_rerun("pl", "descriptive", tmp_path)
    assert not guard.marker("pl", tmp_path).exists()  # never scored: nothing to note
    guard.mark_scored("pl", tmp_path)
    guard.note_rerun("pl", "descriptive", tmp_path)
    lines = guard.marker("pl", tmp_path).read_text().splitlines()
    assert len(lines) == 2 and lines[0].startswith("commit ") and lines[1].startswith("descriptive: commit ")
    guard.note_rerun("us_research", "descriptive", tmp_path)
    assert not guard.marker("us_research", tmp_path).exists()
