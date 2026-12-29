"""Each sleeve against the same weight in cash.

Money moved out of a 60/40 portfolio makes the 60/40 part smaller, and with it every drawdown, whatever the money is
put into. What a sleeve itself adds shows only against the same weight in cash: local cash for a US or a hedged sleeve,
dollars for a sleeve whose dollar exposure is left open.

Added on 26 December 2026, after every sample had been scored: a description, with intervals, and not one of the
hypotheses. The table with later trades and other block lengths was added on 29 December."""

from __future__ import annotations

import pandas as pd

from . import currency, evaluate, portfolio
from .analysis import KINDS, Sample, modes

BLOCKS = (3, 6, 12, 24)  # months, the mean block of the bootstrap; the main results use Config.mean_block


def ann_return(x) -> float:
    return float((1.0 + x).prod() ** (evaluate.PERIODS / len(x)) - 1.0)


def leg(s: Sample, mode: str) -> pd.Series:
    """Monthly return of the cash that takes the place of a sleeve held in ``mode``."""
    if mode == "unhedged":
        return s._cut(currency.unhedged(pd.Series(0.0, index=s.months), s._cut(s.inp.cash_usd),
                                        s._cut(s.inp.fx_return)))
    return s._cut(s.inp.cash)


def with_cash(s: Sample, w: float, mode: str) -> pd.Series:
    """(1 - w) B + w cash, rebalanced monthly like the portfolios with a sleeve; trading the cash costs nothing."""
    c = s.cfg
    return portfolio.with_sleeve(s._cut(s.inp.equity), s._cut(s.inp.bond), leg(s, mode), w, c.equity_weight,
                                 c.equity_trade_bps / 1e4, c.bond_trade_bps / 1e4, 0.0)


def table(s: Sample) -> pd.DataFrame:
    """B, and for every weight the portfolio with cash and with each static sleeve."""
    c = s.cfg
    rows = [{"variant": "B", "sleeve": "", "weight": 0.0, "mode": "",
             **evaluate.summary(s.baseline(), s.inp.cash, c.tail_fraction, c.cvar_alpha)}]
    for mode in modes(s.inp):
        for w in c.sleeve_weights:
            if w == 0.0:
                continue
            cases = {"cash": with_cash(s, w, mode), **{f"{k}_static": s.with_sleeve(f"{k}_static", w, mode)
                                                      for k in KINDS}}
            rows += [{"variant": f"{name}|{w:.2f}|{mode}", "sleeve": name, "weight": w, "mode": mode,
                      **evaluate.summary(r, s.inp.cash, c.tail_fraction, c.cvar_alpha)} for name, r in cases.items()]
    return pd.DataFrame(rows)


def differences(s: Sample) -> pd.DataFrame:
    """Each static sleeve minus cash at the headline weight: return a year, Sharpe ratio, CVaR and drawdown, with 95%
    intervals. For CVaR and drawdown a negative number is a smaller loss than with cash."""
    c, rows = s.cfg, []
    kw = {"n_boot": c.n_boot, "seed": c.seed}
    measures = {"ann_return": ann_return,
                "cvar5_loss": lambda x: evaluate.cvar_loss(x, c.cvar_alpha), "max_drawdown": evaluate.max_drawdown}
    for mode in modes(s.inp):
        cash = with_cash(s, c.headline_weight, mode)
        for k in KINDS:
            r = s.with_sleeve(f"{k}_static", c.headline_weight, mode)
            found = {"sharpe": evaluate.ledoit_wolf(s.excess(r), s.excess(cash), c.lw_block, **kw),
                     **{m: evaluate.paired_stat_diff(r, cash, f, c.mean_block, **kw) for m, f in measures.items()}}
            rows += [{"sleeve": f"{k}_static", "weight": c.headline_weight, "mode": mode, "measure": m,
                      **{key: v.get(key) for key in ("diff", "ci_low", "ci_high", "p_value")}}
                     for m, v in found.items()]
    return pd.DataFrame(rows)


def trade_lag(s: Sample, later: Sample) -> pd.DataFrame:
    """Return a year of each static sleeve minus cash at the headline weight: with the trades of the main results, at the
    close of the last session of a month, and in ``later``, the same sample with the sleeves' trades one session later.
    The 95% interval is given for every block length in BLOCKS."""
    c, rows = s.cfg, []
    for mode in modes(s.inp):
        cash = with_cash(s, c.headline_weight, mode)
        for k in KINDS:
            for sessions, sample in ((0, s), (1, later)):
                r = sample.with_sleeve(f"{k}_static", c.headline_weight, mode)
                for block in BLOCKS:
                    v = evaluate.paired_stat_diff(r, cash, ann_return, float(block), n_boot=c.n_boot, seed=c.seed)
                    rows.append({"sleeve": f"{k}_static", "weight": c.headline_weight, "mode": mode,
                                 "trades_later_by": sessions, "block_months": block,
                                 **{key: v[key] for key in ("diff", "ci_low", "ci_high")}})
    return pd.DataFrame(rows)


def run(s: Sample, later: Sample) -> dict[str, pd.DataFrame]:
    return {"cash": table(s), "cash_differences": differences(s), "cash_trade_lag": trade_lag(s, later)}
