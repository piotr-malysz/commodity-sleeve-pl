"""Plan v2 code (sleeve/v2.py): blended trend signal, disagreement months, the run, and its guard."""

import numpy as np
import pandas as pd
import pytest

from sleeve import guard, v2
from sleeve.config import Config

from .conftest import synthetic_prices
from .test_analysis import CFG, _inputs

SMALL = Config(trend_lookback=120, market_vol_span=10, min_scale_days=20)


def _zigzag() -> pd.DataFrame:
    """Market a rises for a year and then falls for two months (slow up, fast down); market b only rises."""
    idx = pd.bdate_range("2010-01-01", periods=300)
    up = np.linspace(0, 0.5, 260)
    a = np.concatenate([up, up[-1] - np.linspace(0.005, 0.1, 40)])
    b = np.linspace(0, 0.6, 300)
    noise = np.random.default_rng(0).normal(0, 0.002, (300, 2))
    return pd.DataFrame(100 * np.exp(np.column_stack([a, b]) + noise), index=idx, columns=["a", "b"])


def test_blended_signal_is_flat_when_slow_and_fast_disagree():
    lvl = _zigzag()
    w = v2.trend_blend_raw(lvl, SMALL, fast=5)
    last = w.iloc[-1]
    assert last["a"] == pytest.approx(0.0)  # rose over the long window, fell over the short one
    assert last["b"] > 0  # both signals long
    mid = w.loc[pd.Period("2010-08")]
    assert mid["a"] > 0 and mid["b"] > 0


def test_disagreement_months_need_more_than_half_of_the_markets():
    lvl = _zigzag()
    m = v2.disagreement_months(lvl, SMALL, fast=5)
    assert not m.iloc[-1]  # one market of two disagrees: not more than half
    lvl3 = lvl.assign(c=lvl["a"])  # now two of three disagree
    assert v2.disagreement_months(lvl3, SMALL, fast=5).iloc[-1]


@pytest.mark.parametrize("pln", [False, True])
def test_run_on_synthetic_inputs(sectors, pln):
    prices = synthetic_prices(n_days=3200)
    inp = _inputs(prices, sectors, pln=pln)
    out = v2.run(inp, CFG, prices)
    assert {"V1a_cvar_blend_minus_T", "V1b_sharpe_blend_minus_T", "V1_disagreement_months", "V2_roll_drag"} <= set(out)
    drag = out["V2_roll_drag"]
    assert list(drag["drag_bps"]) == list(v2.ROLL_DRAG_BPS)
    assert drag["sharpe_B_plus_L0_ucits"].is_monotonic_decreasing  # more drag, lower Sharpe


def test_v2_runs_only_when_its_plan_is_registered(tmp_path):
    plan = tmp_path / "PLAN_v2.md"
    assert not guard.is_registered(plan)
    plan.write_text("# Plan v2\n\n**DRAFT of 2026-12-19.** Not yet.\n")
    assert not guard.is_registered(plan)
    with pytest.raises(guard.PlanNotRegistered, match="PLAN_v2.md is still a draft"):
        guard.require_registered(plan)
    plan.write_text("# Plan v2\n\n**Registered on 2026-12-20.** Fixed.\n")
    assert guard.is_registered(plan)
