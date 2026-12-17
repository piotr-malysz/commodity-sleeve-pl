"""PLN returns of a USD futures sleeve (PLAN.md, "Portfolios", Currency)."""

from __future__ import annotations

import pandas as pd


def hedged(excess: pd.Series, cash_pln: pd.Series, hedge_cost_bps: float = 0.0) -> pd.Series:
    """PLN collateral: the futures excess return plus the PLN cash return, less the monthly cost of rolling the
    currency forward."""
    return (cash_pln + excess - hedge_cost_bps / 1e4).dropna()


def unhedged(excess: pd.Series, cash_usd: pd.Series, fx_return: pd.Series) -> pd.Series:
    """USD collateral, as when holding a USD commodity ETC: (1 + r_cash,USD + r_excess)(1 + r_USDPLN) - 1."""
    return ((1.0 + cash_usd + excess) * (1.0 + fx_return) - 1.0).dropna()


def hedge_gap(excess: pd.Series, cash_pln: pd.Series, cash_usd: pd.Series, fx_return: pd.Series) -> pd.Series:
    """Hedged minus unhedged before hedge costs, written out: (r_PLN - r_USD) - r_FX (1 + r_USD + r_excess)."""
    return ((cash_pln - cash_usd) - fx_return * (1.0 + cash_usd + excess)).dropna()
