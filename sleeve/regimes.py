"""Inflation regimes and crisis episodes (PLAN.md, "Regimes and crises"). Both are evaluation labels, never inputs
to a decision."""

from __future__ import annotations

import pandas as pd


def yoy(cpi: pd.Series) -> pd.Series:
    """Year-on-year inflation from a monthly index, matched by calendar month (a missing month cannot shift it)."""
    s = cpi.reindex(pd.period_range(cpi.index.min(), cpi.index.max(), freq="M"))
    return (s / s.shift(12) - 1.0).dropna()


def _runs(flags: pd.Series) -> list[tuple[int, int]]:
    """Positions (start, end), inclusive, of the runs of True."""
    out, start = [], None
    vals = flags.to_numpy()
    for i, v in enumerate(vals):
        if v and start is None:
            start = i
        if not v and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(vals) - 1))
    return out


def inflation_regimes(infl: pd.Series, threshold: float = 0.05, floor: float = 0.02, reset: float = 0.5,
                      min_months: int = 6) -> pd.DataFrame:
    """Regimes after Neville et al. (2021), with the operational rule of PLAN.md:

    - runs of months with inflation at or above `threshold` are merged unless inflation falls below `reset` times
      the peak of the earlier run in between (a new episode needs inflation to have halved);
    - the peak, which ends the regime, is the month of highest inflation in the merged run;
    - the start is the later of the month after the trough (the lowest month between the previous regime's peak, or
      the start of the series, and the first month of the run, the latest if tied) and the month after inflation
      was last below `floor` in that stretch, if it was;
    - regimes shorter than `min_months` from start to peak, inclusive, are dropped."""
    infl = infl.dropna()
    vals = infl.to_numpy()
    merged: list[list[int]] = []
    for s, e in _runs(infl >= threshold):
        if merged:
            ps, pe = merged[-1]
            peak_val = vals[ps:pe + 1].max()
            if vals[pe + 1:s].min() >= reset * peak_val:
                merged[-1][1] = e
                continue
        merged.append([s, e])
    rows, prev_peak = [], -1
    for s, e in merged:
        peak = s + int(vals[s:e + 1].argmax())
        lo = prev_peak + 1
        window = vals[lo:s + 1]
        trough = lo + int(len(window) - 1 - window[::-1].argmin())
        start = trough + 1
        below = [lo + i for i, v in enumerate(vals[lo:s]) if v < floor]
        if below:
            start = max(start, below[-1] + 1)
        prev_peak = peak
        if peak - start + 1 < min_months:
            continue
        rows.append({"start": infl.index[start], "peak": infl.index[peak], "trough": infl.index[trough],
                     "start_inflation": float(vals[start]), "peak_inflation": float(vals[peak]),
                     "months": peak - start + 1})
    return pd.DataFrame(rows, columns=["start", "peak", "trough", "start_inflation", "peak_inflation", "months"])


def episode_mask(index: pd.Index, episodes: pd.DataFrame, start_col: str, end_col: str) -> pd.Series:
    """True for months that fall inside any episode (from start_col to end_col, inclusive)."""
    mask = pd.Series(False, index=index)
    for _, row in episodes.iterrows():
        mask |= (index >= row[start_col]) & (index <= row[end_col])
    return mask


def crisis_episodes(returns: pd.Series, threshold: float = 0.10) -> pd.DataFrame:
    """Every fall of more than `threshold` from a running peak of cumulative wealth, from the peak to the trough
    before the next new high. Crisis months run from the month after the peak to the trough."""
    r = returns.dropna()
    wealth = (1.0 + r).cumprod()
    wealth = pd.concat([pd.Series([1.0], index=[r.index[0] - 1]), wealth])
    peak_val, peak_pos, rows = wealth.iloc[0], 0, []
    trough_val, trough_pos = peak_val, 0
    vals = wealth.to_numpy()
    for i in range(1, len(vals)):
        if vals[i] >= peak_val:
            if trough_val / peak_val - 1.0 <= -threshold:
                rows.append((peak_pos, trough_pos, trough_val / peak_val - 1.0, i))
            peak_val, peak_pos, trough_val, trough_pos = vals[i], i, vals[i], i
        elif vals[i] < trough_val:
            trough_val, trough_pos = vals[i], i
    if trough_val / peak_val - 1.0 <= -threshold:
        rows.append((peak_pos, trough_pos, trough_val / peak_val - 1.0, None))
    idx = wealth.index
    return pd.DataFrame([{"peak": idx[p], "start": idx[p + 1], "trough": idx[t], "depth": d,
                          "recovered": idx[rcv] if rcv is not None else None} for p, t, d, rcv in rows],
                        columns=["peak", "start", "trough", "depth", "recovered"])
