"""Synthetic constant-maturity government bond returns from monthly yields."""

from __future__ import annotations

import numpy as np
import pandas as pd


def par_bond_price(coupon: np.ndarray, yld: np.ndarray, maturity: int, elapsed: float) -> np.ndarray:
    """Dirty price per 1 of face of a bond with annual coupons `coupon`, issued at par `elapsed` years ago with
    `maturity` years to run at issue, discounted at the annual yield `yld`."""
    times = np.arange(1, maturity + 1, dtype=float) - elapsed
    disc = (1.0 + yld[:, None]) ** (-times[None, :])
    return coupon * disc.sum(axis=1) + disc[:, -1]


def par_bond_monthly_return(yield_pct: pd.Series, maturity: int = 10) -> pd.Series:
    """Return over month m of a bond bought at par at the end of month m - 1 (coupon equal to that month's yield)
    and revalued at the end of month m at that month's yield, with one month less to run. The price is dirty, so
    the accrued coupon is part of the return. The bond is rebought at par every month (constant maturity).

    With a constant yield y the return is exactly (1 + y)^(1/12) - 1."""
    y = (yield_pct / 100.0).astype(float)
    y_prev = y.shift(1)
    ok = y.notna() & y_prev.notna()
    out = pd.Series(np.nan, index=y.index, name="bond")
    out[ok] = par_bond_price(y_prev[ok].to_numpy(), y[ok].to_numpy(), maturity, 1.0 / 12.0) - 1.0
    return out


def tracking(synthetic: pd.Series, index_returns: pd.Series) -> dict[str, float]:
    """Correlation and annualised tracking error of the synthetic bond against an index (e.g. TBSP)."""
    both = pd.concat([synthetic, index_returns], axis=1).dropna()
    if len(both) < 12:
        return {"n": len(both), "corr": np.nan, "tracking_error": np.nan}
    diff = both.iloc[:, 0] - both.iloc[:, 1]
    return {"n": len(both), "corr": float(both.corr().iloc[0, 1]),
            "tracking_error": float(diff.std() * np.sqrt(12))}
