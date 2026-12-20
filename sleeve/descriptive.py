"""Measures that PLAN.md ("Hypotheses", "Reported without a threshold"; "Evaluation") lists without a threshold and
the first runs did not write out (PLAN.md log, 2026-12-20): the risk contribution of each leg, the sleeve's
turnover and the cost drag, for every variant of the grid. No test or decision rule uses them.

All measures use the sample's months and the cost model of the scored runs:
- risk shares are Euler contributions to the variance of the portfolio's monthly return at its target weights,
  w_i (C w)_i / w'Cw, with C the covariance of the legs' monthly total returns (sleeve after costs); they sum to 1;
- sleeve turnover is futures notional traded per unit of sleeve capital a year (one way, against the weights after
  a month of drift, scaling changes included: the turnover the trading cost is charged on); the sleeve's first
  month of history, when the whole position is bought, is left out;
- rebalancing turnover is capital traded between the legs per unit of portfolio capital a year;
- cost drag is the portfolio's mean monthly return before all costs minus after them, times 12, split into the
  sleeve's own costs (its weight times its trading, roll and hedge costs) and the rest (rebalancing the legs)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import costs, evaluate
from .analysis import KINDS, SCALINGS, Sample, modes
from .data import month_end_values, monthly_returns

PER_YEAR = 12.0


def _legs(s: Sample, sleeve: str | None, w: float, mode: str) -> tuple[pd.DataFrame, pd.Series]:
    """The portfolio's legs over the sample's months and their target weights, as portfolio.with_sleeve builds them."""
    c = s.cfg
    legs = {"equity": s._cut(s.inp.equity), "bond": s._cut(s.inp.bond)}
    targets = {"equity": (1.0 - w) * c.equity_weight, "bond": (1.0 - w) * (1.0 - c.equity_weight)}
    if sleeve is not None and w > 0:
        legs["sleeve"] = s.sleeve(sleeve, mode)
        targets["sleeve"] = w
    data = pd.concat(legs, axis=1).dropna()
    return data, pd.Series(targets)[data.columns]


def risk_shares(data: pd.DataFrame, targets: pd.Series) -> dict[str, float]:
    shares = evaluate.risk_contribution(targets.to_numpy(), data.cov().to_numpy())
    out = {f"risk_share_{k}": float(v) for k, v in zip(data.columns, shares)}
    out.setdefault("risk_share_sleeve", 0.0)
    return out


def rebalancing_turnover(data: pd.DataFrame, targets: pd.Series) -> float:
    w = pd.DataFrame([targets.to_numpy()] * len(data), index=data.index, columns=data.columns)
    traded = costs.turnover(w, data).sum(axis=1).iloc[1:]  # the starting allocation is not a trade
    return float(traded.mean() * PER_YEAR)


def sleeve_turnover(weights: pd.DataFrame, r_monthly: pd.DataFrame, months: pd.PeriodIndex) -> float:
    traded = costs.turnover(weights, r_monthly).sum(axis=1)
    traded.iloc[0] = np.nan  # the first month buys the whole position
    return float(traded.reindex(months).mean() * PER_YEAR)


def row(s: Sample, sleeve: str | None, w: float, mode: str, r_monthly: pd.DataFrame) -> dict[str, object]:
    c, months = s.cfg, s.months
    data, targets = _legs(s, sleeve, w, mode)
    out: dict[str, object] = {"variant": "B" if sleeve is None else f"{sleeve}|{w:.2f}|{mode}",
                              "sleeve": sleeve or "", "weight": w, "mode": mode if sleeve else ""}
    out.update(risk_shares(data, targets))
    if sleeve is None:
        net, gross = s.baseline(), s.baseline(cost_mult=0.0)
        out.update({"sleeve_turnover_annual": np.nan, "rebalancing_turnover_annual": rebalancing_turnover(data, targets),
                    "sleeve_trading_cost_annual": np.nan, "sleeve_roll_cost_annual": np.nan,
                    "sleeve_hedge_cost_annual": np.nan})
        sleeve_drag = 0.0
    else:
        sl = s.inp.sleeves[sleeve]
        net, gross = s.with_sleeve(sleeve, w, mode), s.with_sleeve(sleeve, w, mode, cost_mult=0.0, fee_bps=0.0)
        own = (s.sleeve(sleeve, mode, cost_mult=0.0, fee_bps=0.0) - s.sleeve(sleeve, mode)).mean() * PER_YEAR
        sleeve_drag = w * float(own)
        out.update({"sleeve_turnover_annual": sleeve_turnover(sl.weights, r_monthly, months),
                    "rebalancing_turnover_annual": rebalancing_turnover(data, targets),
                    "sleeve_trading_cost_annual": float(sl.trade_cost.reindex(months).mean() * PER_YEAR),
                    "sleeve_roll_cost_annual": float(c.roll_mult * sl.roll_cost.reindex(months).mean() * PER_YEAR),
                    "sleeve_hedge_cost_annual": c.hedge_cost_bps / 1e4 * PER_YEAR if mode == "hedged" else 0.0})
    drag = float((gross - net).mean() * PER_YEAR)
    out.update({"cost_drag_annual": drag, "cost_drag_sleeve_annual": sleeve_drag,
                "cost_drag_rebalancing_annual": drag - sleeve_drag})
    return out


def table(s: Sample, lvl: pd.DataFrame) -> pd.DataFrame:
    """Every variant of analysis.grid, in the same order, the baseline first."""
    r_monthly = monthly_returns(month_end_values(lvl))
    rows = [row(s, None, 0.0, "", r_monthly)]
    for sleeve in ["L0"] + [f"{k}_{sc}" for k in KINDS for sc in SCALINGS]:
        for mode in modes(s.inp):
            for w in s.cfg.sleeve_weights:
                if w > 0:
                    rows.append(row(s, sleeve, w, mode, r_monthly))
    return pd.DataFrame(rows)


def check_against_grid(s: Sample, grid: pd.DataFrame) -> dict[str, object]:
    """Recomputes the Sharpe ratio and volatility of every variant and compares them with a stored grid.csv: equal up
    to its six significant digits means the same data and the same portfolios as the run that wrote it."""
    c, diffs = s.cfg, {"sharpe": [], "ann_vol": []}
    for _, g in grid.iterrows():
        if g["variant"] == "B":
            r = s.baseline()
        else:
            r = s.with_sleeve(g["sleeve"], float(g["weight"]), g["mode"])
        now = evaluate.summary(r, s.inp.cash, c.tail_fraction, c.cvar_alpha)
        for k in diffs:
            diffs[k].append(abs(now[k] - float(g[k])))
    return {"variants": len(grid), "max_abs_diff_sharpe": max(diffs["sharpe"]),
            "max_abs_diff_ann_vol": max(diffs["ann_vol"]), "grid_rounding": "6 significant digits"}
