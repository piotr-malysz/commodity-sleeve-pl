"""Each sleeve against the same weight in cash (sleeve/cash.py)."""

import numpy as np
import pytest

from sleeve import analysis, cash, evaluate

from .conftest import synthetic_prices
from .test_analysis import CFG, _inputs


def _sample(sectors, pln: bool) -> analysis.Sample:
    return analysis.Sample(_inputs(synthetic_prices(n_days=3200), sectors, pln), CFG)


def test_cash_only_shrinks_the_portfolio(sectors):
    s = _sample(sectors, False)
    b, c = s.baseline(), cash.with_cash(s, 0.20, "usd")
    assert np.allclose(s.excess(c), 0.8 * s.excess(b), atol=2e-5)  # up to the cost of moving money into cash
    assert evaluate.sharpe(s.excess(c)) == pytest.approx(evaluate.sharpe(s.excess(b)), abs=0.005)
    assert evaluate.max_drawdown(c) < evaluate.max_drawdown(b)


def test_open_dollars_are_the_cash_of_an_unhedged_sleeve(sectors):
    s = _sample(sectors, True)
    usd, fx = s.inp.cash_usd.reindex(s.months), s.inp.fx_return.reindex(s.months)
    assert np.allclose(cash.leg(s, "unhedged"), (1 + usd) * (1 + fx) - 1)
    assert np.allclose(cash.leg(s, "hedged"), s.inp.cash.reindex(s.months))


@pytest.mark.parametrize("pln", [False, True])
def test_the_tables_agree_with_the_grid_and_with_each_other(sectors, pln):
    s = _sample(sectors, pln)
    out = cash.run(s)
    t, d = out["cash"].set_index("variant"), out["cash_differences"]
    n_modes = 2 if pln else 1
    assert len(t) == 1 + n_modes * 4 * 4 and len(d) == n_modes * 3 * 4  # weights x (cash, L, T, M); sleeves x measures
    g = analysis.grid(s).set_index("variant")
    same = t.index.intersection(g.index)
    assert len(same) == 1 + n_modes * 4 * 3
    for k in ("sharpe", "max_drawdown", "cvar5_loss", "ann_return"):
        assert np.allclose(t.loc[same, k], g.loc[same, k])
    for r in d.itertuples():
        tail = f"{r.weight:.2f}|{r.mode}"
        expected = t.loc[f"{r.sleeve}|{tail}", r.measure] - t.loc[f"cash|{tail}", r.measure]
        assert r.diff == pytest.approx(expected, rel=0.01 if r.measure == "sharpe" else 1e-9)  # the test divides by n
        assert r.ci_low <= r.ci_high
