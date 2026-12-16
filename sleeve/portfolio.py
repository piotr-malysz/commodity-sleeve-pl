"""Monthly rebalanced portfolios of total-return legs (PLAN.md, "Portfolios")."""

from __future__ import annotations

import pandas as pd

from .costs import turnover


def rebalanced(legs: pd.DataFrame, targets: dict[str, float], unit_costs: dict[str, float | pd.Series],
               cost_mult: float = 1.0) -> pd.Series:
    """Net total return of a portfolio rebalanced to fixed targets at the end of every month.

    legs: monthly total returns, one column per leg. unit_costs: one-way cost per unit of capital traded in each leg
    (a number or a monthly series). Turnover is measured against the drifted weights; the cost of the trade at the
    end of month m - 1 is charged in month m. Months where any leg with a positive target is missing are dropped."""
    names = [k for k, v in targets.items() if v != 0.0]
    data = legs[names].dropna()
    w = pd.DataFrame({k: targets[k] for k in names}, index=data.index)
    gross = (w * data).sum(axis=1)
    traded = turnover(w, data)
    traded.iloc[0] = 0.0  # the starting allocation is not charged
    cost = pd.Series(0.0, index=data.index)
    for k in names:
        c = unit_costs.get(k, 0.0)
        c = c.reindex(data.index).fillna(0.0) if isinstance(c, pd.Series) else c
        cost = cost + traded[k] * c
    return (gross - cost_mult * cost).rename("portfolio")


def baseline(equity: pd.Series, bond: pd.Series, equity_weight: float, equity_cost: float, bond_cost: float,
             cost_mult: float = 1.0) -> pd.Series:
    legs = pd.concat({"equity": equity, "bond": bond}, axis=1)
    return rebalanced(legs, {"equity": equity_weight, "bond": 1.0 - equity_weight},
                      {"equity": equity_cost, "bond": bond_cost}, cost_mult).rename("B")


def with_sleeve(equity: pd.Series, bond: pd.Series, sleeve: pd.Series, w: float, equity_weight: float,
                equity_cost: float, bond_cost: float, sleeve_unit_cost: pd.Series | float,
                cost_mult: float = 1.0) -> pd.Series:
    """(1 - w) B + w S with the sleeve funded pro rata from both legs, rebalanced monthly as three legs. With w = 0
    this is the baseline exactly."""
    if w == 0.0:
        return baseline(equity, bond, equity_weight, equity_cost, bond_cost, cost_mult)
    legs = pd.concat({"equity": equity, "bond": bond, "sleeve": sleeve}, axis=1)
    targets = {"equity": (1.0 - w) * equity_weight, "bond": (1.0 - w) * (1.0 - equity_weight), "sleeve": w}
    return rebalanced(legs, targets, {"equity": equity_cost, "bond": bond_cost, "sleeve": sleeve_unit_cost},
                      cost_mult)
