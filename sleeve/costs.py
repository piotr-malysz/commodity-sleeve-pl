"""Cost model (PLAN.md, "Costs"). All costs are fractions of capital per month. A trade made at a decision date is
charged in the first month it is held."""

from __future__ import annotations

import pandas as pd

from .config import ROLLS_PER_YEAR, SECTOR_COST_BPS


def round_trip(sectors: dict[str, str], columns) -> pd.Series:
    """Round-trip cost per unit of notional, by market."""
    return pd.Series({c: SECTOR_COST_BPS[sectors[c]] / 1e4 for c in columns})


def rolls_per_month(sectors: dict[str, str], columns) -> pd.Series:
    return pd.Series({c: ROLLS_PER_YEAR[sectors[c]] / 12.0 for c in columns})


def drifted(weights: pd.DataFrame, asset_returns: pd.DataFrame) -> pd.DataFrame:
    """Weights at the end of each holding month after a month of drift, before rebalancing.

    weights.loc[m] are held over month m (set at the end of m - 1); asset_returns.loc[m] are the returns of month m.
    For futures the notional of market i grows by (1 + r_i) and the capital by (1 + sum_j w_j r_j)."""
    r = asset_returns.reindex(index=weights.index, columns=weights.columns).fillna(0.0)
    port = (weights * r).sum(axis=1)
    return (weights * (1.0 + r)).div(1.0 + port, axis=0)


def turnover(weights: pd.DataFrame, asset_returns: pd.DataFrame) -> pd.DataFrame:
    """Per-market traded notional when moving into the weights of month m from the drifted weights of month m - 1.
    The first month counts the full position as traded."""
    prev = drifted(weights, asset_returns).shift(1).fillna(0.0)
    return (weights.fillna(0.0) - prev).abs()


def trading_cost(weights: pd.DataFrame, asset_returns: pd.DataFrame, rt: pd.Series) -> pd.Series:
    """Half the round trip per unit traded, charged in the month the new weights are first held."""
    return (turnover(weights, asset_returns) * rt.reindex(weights.columns) / 2.0).sum(axis=1)


def roll_cost(weights: pd.DataFrame, rt: pd.Series, rolls_m: pd.Series) -> pd.Series:
    """One round trip per roll on the absolute notional held."""
    return (weights.abs().fillna(0.0) * (rt * rolls_m).reindex(weights.columns)).sum(axis=1)


def unit_trade_cost(weights: pd.DataFrame, rt: pd.Series) -> pd.Series:
    """One-way cost of moving one unit of capital into or out of the sleeve as it stands: every futures position is
    scaled in proportion, so the cost is the sum of |w_i| times half the round trip."""
    return (weights.abs().fillna(0.0) * rt.reindex(weights.columns) / 2.0).sum(axis=1)
