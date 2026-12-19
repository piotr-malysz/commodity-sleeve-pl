"""Commodity sleeves (PLAN.md, "Portfolios"): L (long-only, equal notional), T (12-month trend, equal risk),
M (half and half) and L0 (L unscaled and fully collateralised).

Conventions. Weights are indexed by the month in which they are held; they are set at the last session of the month
before, from data up to and including that session. Returns are excess returns of fully collateralised futures
(the Sepp file holds back-adjusted generic contracts)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import costs, ucits
from .config import SECTOR_COST_BPS, Config
from .data import month_end_values, monthly_returns


@dataclass
class Sleeve:
    name: str
    weights: pd.DataFrame          # notional per unit of sleeve capital, by holding month
    gross: pd.Series               # monthly excess return before costs
    trade_cost: pd.Series
    roll_cost: pd.Series
    unit_cost: pd.Series           # one-way cost of moving one unit of capital into or out of the sleeve

    def net(self, cost_mult: float = 1.0, roll_mult: float = 1.0, fee_bps: float = 0.0) -> pd.Series:
        """Monthly excess return after trading and roll costs and an annual implementation fee."""
        return (self.gross - cost_mult * (self.trade_cost + roll_mult * self.roll_cost)
                - fee_bps / 1e4 / 12.0).rename(self.name)

    @property
    def gross_notional(self) -> pd.Series:
        return self.weights.abs().sum(axis=1)


# --------------------------------------------------------------------------------------------------- building blocks

def daily_returns(lvl: pd.DataFrame) -> pd.DataFrame:
    """Simple daily returns of each market on its own trading days."""
    return pd.DataFrame({c: lvl[c].dropna().pct_change() for c in lvl.columns}).reindex(lvl.index)


def _own(lvl: pd.DataFrame, fn) -> pd.DataFrame:
    """Applies fn to each market's own series (its trading days only) and aligns the results on the full index."""
    return pd.DataFrame({c: fn(lvl[c].dropna()) for c in lvl.columns}).reindex(lvl.index)


def to_holding_month(decided: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """Values decided at the end of month m - 1 (indexed by m - 1) re-indexed by the month m they apply to."""
    out = decided.copy()
    out.index = out.index + 1
    return out


def long_only_raw(lvl: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Equal notional weight across markets with a price in the decision month and at least
    `min_history_months` month-end prices up to it."""
    m_end = month_end_values(lvl)
    eligible = m_end.notna() & (m_end.notna().cumsum() >= cfg.min_history_months)
    n = eligible.sum(axis=1)
    w = eligible.astype(float).div(n.replace(0, np.nan), axis=0).fillna(0.0)
    return to_holding_month(w)


def trend_raw(lvl: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Sign of the `trend_lookback`-session change of the log price over annualised EWMA volatility (span
    `market_vol_span`), averaged over the markets with both values (equal risk per market)."""
    logp = np.log(lvl)
    sig = _own(logp, lambda s: np.sign(s.diff(cfg.trend_lookback)))
    vol = _own(logp, lambda s: s.diff().ewm(span=cfg.market_vol_span, min_periods=cfg.market_vol_span).std()
               * np.sqrt(252.0))
    sig_m, vol_m = month_end_values(sig), month_end_values(vol)
    ok = sig_m.notna() & vol_m.notna() & (vol_m > 0)
    n = ok.sum(axis=1)
    w = (sig_m / vol_m).where(ok, 0.0).div(n.replace(0, np.nan), axis=0).fillna(0.0)
    return to_holding_month(w)


def daily_sleeve_returns(weights: pd.DataFrame, r_daily: pd.DataFrame) -> pd.Series:
    """Daily returns of a sleeve holding each month's weights through that month."""
    months = r_daily.index.to_period("M")
    w = weights.reindex(index=months, columns=r_daily.columns).fillna(0.0)
    w.index = r_daily.index
    held = w.ne(0.0).any(axis=1)
    out = (w * r_daily.fillna(0.0)).sum(axis=1)
    return out[held & r_daily.notna().any(axis=1)]


def scale_factors(daily: pd.Series, cfg: Config, method: str) -> pd.Series:
    """vol_target over the sleeve's annualised volatility, estimated at the last session of each month from the
    returns up to it, and re-indexed by the month it applies to. 'static' uses the expanding window, 'ewma' an EWMA
    with half-life `ewma_halflife` sessions; both need `min_scale_days` sessions."""
    if method == "static":
        sd = daily.expanding(min_periods=cfg.min_scale_days).std()
    elif method == "ewma":
        sd = daily.ewm(halflife=cfg.ewma_halflife, min_periods=cfg.min_scale_days).std()
    else:
        raise ValueError(f"unknown scaling {method!r}")
    vol = month_end_values(sd * np.sqrt(252.0))
    return to_holding_month(cfg.vol_target / vol.replace(0.0, np.nan))


def scaled(raw: pd.DataFrame, r_daily: pd.DataFrame, cfg: Config, method: str) -> pd.DataFrame:
    k = scale_factors(daily_sleeve_returns(raw, r_daily), cfg, method)
    w = raw.mul(k.reindex(raw.index), axis=0)
    return w.dropna(how="all")


def assemble(name: str, weights: pd.DataFrame, r_monthly: pd.DataFrame, sectors: dict[str, str]) -> Sleeve:
    weights = weights.loc[weights.abs().sum(axis=1) > 0]
    r = r_monthly.reindex(index=weights.index, columns=weights.columns)
    gross = (weights * r.fillna(0.0)).sum(axis=1)
    rt = costs.round_trip(sectors, weights.columns)
    rolls = costs.rolls_per_month(sectors, weights.columns)
    return Sleeve(name=name, weights=weights, gross=gross.rename(name),
                  trade_cost=costs.trading_cost(weights, r_monthly, rt),
                  roll_cost=costs.roll_cost(weights, rt, rolls),
                  unit_cost=costs.unit_trade_cost(weights, rt))


def build_sleeves(lvl: pd.DataFrame, sectors: dict[str, str], cfg: Config,
                  groups: pd.DataFrame | None = None) -> dict[str, Sleeve]:
    """All sleeves of the plan: L0, and L, T, M under 'static' and 'ewma' scaling (keys like 'T_static'). With the
    UCITS commodity groups, also L0_ucits: L0 with every commodity capped at 20% (PLAN.md, "UCITS constraints")."""
    r_daily = daily_returns(lvl)
    r_monthly = monthly_returns(month_end_values(lvl))
    raw_l, raw_t = long_only_raw(lvl, cfg), trend_raw(lvl, cfg)
    out = {"L0": assemble("L0", raw_l, r_monthly, sectors)}
    if groups is not None:
        out["L0_ucits"] = assemble("L0_ucits", ucits.capped_weights(raw_l, groups), r_monthly, sectors)
    for method in ("static", "ewma"):
        wl = scaled(raw_l, r_daily, cfg, method)
        wt = scaled(raw_t, r_daily, cfg, method)
        both = wl.index.intersection(wt.index)
        raw_m = 0.5 * wl.loc[both].fillna(0.0) + 0.5 * wt.loc[both].fillna(0.0)
        wm = scaled(raw_m, r_daily, cfg, method)
        for kind, w in (("L", wl), ("T", wt), ("M", wm)):
            out[f"{kind}_{method}"] = assemble(f"{kind}_{method}", w, r_monthly, sectors)
    return out


def first_session_split(lvl: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per market and month: the return from the last close of the previous month to the close of the month's
    first session, and from that close to the month's last close (each market on its own trading days)."""
    first, rest = {}, {}
    for c in lvl.columns:
        s = lvl[c].dropna()
        g = s.groupby(s.index.to_period("M"))
        f, last = g.first(), g.last()
        first[c] = f / last.shift(1) - 1.0
        rest[c] = last / f - 1.0
    return pd.DataFrame(first), pd.DataFrame(rest)


def lagged_gross(weights: pd.DataFrame, lvl: pd.DataFrame, sessions: int = 1) -> pd.Series:
    """Gross monthly return of a sleeve whose trades go through one session after the decision: in the first
    session of month m the sleeve still holds month m - 1's weights, and month m's weights from its close on.
    Positions are fixed notionals within the month, as in `assemble`."""
    if sessions != 1:
        raise NotImplementedError("only a one-session lag is registered")
    r_first, r_rest = first_session_split(lvl[weights.columns])
    full = pd.period_range(weights.index.min() - 1, weights.index.max(), freq="M")
    w = weights.reindex(full).fillna(0.0)
    prev = w.shift(1).fillna(0.0)
    rf = r_first.reindex(index=full, columns=w.columns).fillna(0.0)
    rr = r_rest.reindex(index=full, columns=w.columns).fillna(0.0)
    out = (prev * rf).sum(axis=1) + (w * rr).sum(axis=1)
    return out.reindex(weights.index)


def relag(sleeves: dict[str, Sleeve], lvl: pd.DataFrame, sessions: int = 1) -> dict[str, Sleeve]:
    """The same sleeves (same decisions, weights and costs) with their trades executed `sessions` later."""
    return {k: Sleeve(name=s.name, weights=s.weights, gross=lagged_gross(s.weights, lvl, sessions).rename(s.name),
                      trade_cost=s.trade_cost, roll_cost=s.roll_cost, unit_cost=s.unit_cost)
            for k, s in sleeves.items()}


# --------------------------------------------------------------------------------------------------- reference check

def reference_tsmom_daily(lvl: pd.DataFrame, sectors: dict[str, str], lookback: int = 252, span: int = 100,
                          holdout_frac: float = 0.15) -> tuple[pd.Series, pd.Timestamp]:
    """The daily time-series momentum benchmark of commodity-momentum-analysis, rebuilt here: common window of all
    markets, log prices, sign of the 252-session change known at the previous close, position signal/sigma with
    an EWMA (span 100) of daily log returns, half the round trip per unit of signal traded, equal-risk average over
    markets with a position. Returns the daily portfolio and the first session of its holdout (last 15%)."""
    start = max(lvl[c].first_valid_index() for c in lvl.columns)
    end = min(lvl[c].last_valid_index() for c in lvl.columns)
    logp = np.log(lvl.loc[start:end])
    ret = pd.DataFrame({c: logp[c].dropna().diff() for c in logp.columns}).reindex(logp.index)
    vol = ret.ewm(span=span, min_periods=span).std().shift(1)
    sig = np.sign(logp.diff(lookback)).shift(1)
    cost = pd.Series({c: SECTOR_COST_BPS[sectors[c]] / 1e4 for c in logp.columns})
    trade = sig.diff().abs().fillna(sig.abs())
    pnl = sig / vol * ret - trade * cost / 2.0 / vol
    live = pnl.notna() & sig.ne(0)
    port = pnl.where(live).mean(axis=1).dropna()
    idx = logp.index
    return port, idx[int(len(idx) * (1.0 - holdout_frac))]
