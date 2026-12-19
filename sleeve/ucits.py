"""UCITS checks of a sleeve expressed as an index of futures (PLAN.md, "UCITS constraints"). Modelling constraint,
not legal advice.

ESMA's guidelines on ETFs and other UCITS issues (ESMA/2014/937), section XIII:
- para 50: no single component may have an impact on the index return above the diversification limits, 20%, or 35%
  for one component (Article 53 of the UCITS Directive, in exceptional market conditions disclosed in the
  prospectus, para 49); for a leveraged index the impact is measured after leverage;
- para 51: a commodity index must consist of different commodities; sub-categories of one commodity (from different
  regions or markets, or derived from the same primary product by an industrial process; ESMA's example is WTI,
  Brent, gasoline and heating oil) count as one commodity unless they are not highly correlated, which holds when 75%
  of the correlation observations are below 0.8, the observations being 250-day rolling correlations of daily
  returns over five years. The ESMA Q&A (7k) allows a proxy for up to three of the five years; this code uses no
  proxy and counts a pair without five years of joint history as one commodity, which is the conservative side."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import UCITS_EXCEPTION_CAP, UCITS_SINGLE_CAP
from .data import month_end_values

# Candidate sub-categories of one commodity (para 51). Members are tested pairwise for high correlation.
CANDIDATE_GROUPS: dict[str, list[str]] = {
    "oil": ["wti_crude", "brent_crude", "heating_oil", "gasoil"],
    "wheat": ["wheat", "kc_wheat", "spring_wheat"],
    "soybean": ["soybeans", "soymeal", "soyoil"],
    "sugar": ["sugar", "white_sugar"],
    "cocoa": ["cocoa", "london_cocoa"],
    "cattle": ["live_cattle", "feeder_cattle"],
}
CORR_LEVEL = 0.8
CORR_SHARE = 0.75
CORR_WINDOW = 250
CORR_LOOKBACK = 5 * 250


def not_highly_correlated(r_daily: pd.DataFrame, a: str, b: str, window: int = CORR_WINDOW,
                          lookback: int = CORR_LOOKBACK) -> pd.Series:
    """Daily flag of para 51: True when at least 75% of the 250-day rolling correlations over the last five years are
    below 0.8; NaN until five years of correlations exist."""
    both = r_daily[[a, b]].dropna()
    rc = both[a].rolling(window).corr(both[b]).dropna()
    share = (rc < CORR_LEVEL).astype(float).rolling(lookback, min_periods=lookback).mean()
    return (share >= CORR_SHARE).where(share.notna())


def commodity_groups(lvl: pd.DataFrame) -> pd.DataFrame:
    """Group label of each market for each holding month: sub-categories found highly correlated (or without five
    years of joint history) at the decision date share one label."""
    r = pd.DataFrame({c: lvl[c].dropna().pct_change() for c in lvl.columns}).reindex(lvl.index)
    months = lvl.index.to_period("M").unique()
    labels = pd.DataFrame({c: c for c in lvl.columns}, index=months)
    for members in CANDIDATE_GROUPS.values():
        present = [m for m in members if m in lvl.columns]
        flags = {}
        for i, a in enumerate(present):
            for b in present[i + 1:]:
                f = not_highly_correlated(r, a, b)
                flags[(a, b)] = month_end_values(f.astype(float)).reindex(months) if len(f) else pd.Series(
                    np.nan, index=months)
        for m in months:
            parent = {x: x for x in present}

            def find(x):
                while parent[x] != x:
                    x = parent[x]
                return x

            for (a, b), f in flags.items():
                v = f.loc[m]
                if not (v == 1.0):  # highly correlated, or not yet testable: same commodity
                    parent[find(b)] = find(a)
            for x in present:
                labels.loc[m, x] = find(x)
    labels.index = labels.index + 1  # decided at the end of month m, applies to month m + 1
    return labels


def _labels(groups: pd.DataFrame | None, m, index: pd.Index) -> pd.Series:
    own = pd.Series(index, index=index)
    if groups is None or m not in groups.index:
        return own
    return groups.loc[m].reindex(index).fillna(own)


def concentration(weights: pd.DataFrame, sectors: dict[str, str], groups: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per month, with sub-categories merged by `groups` when given: gross notional; the number of commodities; the
    largest and second-largest commodity exposure per unit of sleeve capital, which is the impact on the index
    return after any leverage (para 50); the largest commodity share of gross notional; the largest sector share."""
    rows = []
    sector_of = pd.Series(sectors)
    for m, row in weights.iterrows():
        a = row.abs().fillna(0.0)
        gross = float(a.sum())
        exp = a.groupby(_labels(groups, m, a.index)).sum().sort_values(ascending=False)
        sec = a.groupby(sector_of.reindex(a.index)).sum()
        rows.append({"month": m, "gross_notional": gross, "commodities": int((exp > 0).sum()),
                     "max_single": float(exp.iloc[0]) if len(exp) else np.nan,
                     "second_single": float(exp.iloc[1]) if len(exp) > 1 else np.nan,
                     "max_share_of_gross": float(exp.iloc[0] / gross) if gross > 0 else np.nan,
                     "max_sector": float(sec.max() / gross) if gross > 0 else np.nan})
    return pd.DataFrame(rows).set_index("month")


def breaches(conc: pd.DataFrame, single_cap: float = UCITS_SINGLE_CAP,
             exception_cap: float = UCITS_EXCEPTION_CAP, with_exception: bool = False, tol: float = 1e-9) -> pd.Series:
    """True where the index breaks the 20% rule, or, with_exception, the rule 'one component up to 35%, the rest
    up to 20%'. An exposure equal to a cap up to rounding (tol) is not a breach: capped weights land on the cap
    with floating-point error (0.20000000000000004)."""
    if with_exception:
        return (conc["max_single"] > exception_cap + tol) | (conc["second_single"] > single_cap + tol)
    return conc["max_single"] > single_cap + tol


def cap_shares(shares: np.ndarray, single_cap: float = UCITS_SINGLE_CAP, exception_cap: float | None = None,
               tol: float = 1e-12) -> np.ndarray:
    """Caps non-negative shares that sum to one at single_cap (the largest at exception_cap if given). The excess
    is spread over the uncapped components in proportion to their shares. Raises if the caps cannot hold."""
    s = np.asarray(shares, dtype=float).copy()
    if s.sum() <= 0:
        return s
    s = s / s.sum()
    caps = np.full_like(s, single_cap)
    if exception_cap is not None:
        caps[int(np.argmax(s))] = exception_cap
    if caps[s > 0].sum() < 1.0 - tol:
        raise ValueError("caps cannot hold: too few components")
    for _ in range(len(s) + 1):
        over = s > caps + tol
        if not over.any():
            break
        excess = (s[over] - caps[over]).sum()
        s[over] = caps[over]
        free = (~over) & (s < caps - tol) & (s > 0)
        s[free] += excess * s[free] / s[free].sum()
    return s


def capped_weights(weights: pd.DataFrame, groups: pd.DataFrame | None = None,
                   single_cap: float = UCITS_SINGLE_CAP) -> pd.DataFrame:
    """Caps each commodity (sub-categories merged by `groups`) at single_cap of gross notional, month by month,
    keeping signs and gross notional and scaling the members of a group together. Meant for the unlevered L0, where
    a share of gross notional is the exposure per unit of capital. Months in which the caps cannot hold (too few
    commodities) are NaN: no compliant index exists then."""
    out = []
    for m, row in weights.fillna(0.0).iterrows():
        a = row.abs()
        g = a.sum()
        if g <= 0:
            out.append(row.to_numpy())
            continue
        labels = _labels(groups, m, row.index)
        tot = (a / g).groupby(labels).sum()
        live = tot[tot > 0]
        try:
            capped = pd.Series(cap_shares(live.to_numpy(), single_cap), index=live.index)
        except ValueError:
            out.append(np.full(len(row), np.nan))
            continue
        scale = (capped / live).reindex(labels.to_numpy()).fillna(1.0).to_numpy()
        out.append(row.to_numpy() * scale)
    return pd.DataFrame(out, index=weights.index, columns=weights.columns)
