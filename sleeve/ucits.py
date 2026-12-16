"""UCITS checks of a sleeve expressed as an index of futures (PLAN.md, "UCITS constraints"). The limits are
placeholders until they are confirmed against the ESMA guidelines; this is a modelling constraint, not legal advice."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import UCITS_EXCEPTION_CAP, UCITS_SINGLE_CAP


def concentration(weights: pd.DataFrame, sectors: dict[str, str]) -> pd.DataFrame:
    """Per month: gross notional, the largest single-market share and the largest sector share of gross notional."""
    a = weights.abs().fillna(0.0)
    gross = a.sum(axis=1)
    share = a.div(gross.replace(0.0, np.nan), axis=0)
    by_sector = share.T.groupby(pd.Series(sectors)).sum().T
    second = share.apply(lambda r: r.nlargest(2).iloc[-1] if r.notna().sum() > 1 else np.nan, axis=1)
    return pd.DataFrame({"gross_notional": gross, "max_single": share.max(axis=1), "second_single": second,
                         "max_sector": by_sector.max(axis=1)})


def breaches(conc: pd.DataFrame, single_cap: float = UCITS_SINGLE_CAP,
             exception_cap: float = UCITS_EXCEPTION_CAP) -> pd.Series:
    """True where the index would break the rule 'no component above single_cap, except one up to exception_cap'."""
    return (conc["max_single"] > exception_cap) | (conc["second_single"] > single_cap)


def cap_shares(shares: np.ndarray, single_cap: float = UCITS_SINGLE_CAP,
               exception_cap: float = UCITS_EXCEPTION_CAP, tol: float = 1e-12) -> np.ndarray:
    """Caps non-negative shares that sum to one: the largest may reach exception_cap, the others single_cap. The
    excess is spread over the uncapped components in proportion to their shares."""
    s = np.asarray(shares, dtype=float).copy()
    if s.sum() <= 0:
        return s
    s = s / s.sum()
    caps = np.full_like(s, single_cap)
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


def capped_weights(weights: pd.DataFrame) -> pd.DataFrame:
    """Applies cap_shares month by month to the absolute weights and keeps signs and gross notional."""
    out = []
    for _, row in weights.fillna(0.0).iterrows():
        a = row.abs().to_numpy()
        g = a.sum()
        out.append(np.sign(row.to_numpy()) * cap_shares(a) * g if g > 0 else row.to_numpy())
    return pd.DataFrame(out, index=weights.index, columns=weights.columns)
