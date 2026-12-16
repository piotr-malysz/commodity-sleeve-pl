"""Inflation regimes and crisis episodes (PLAN.md, "Regimes and crises"). Both are evaluation labels, never inputs
to a decision."""

from __future__ import annotations

import pandas as pd


def yoy(cpi: pd.Series) -> pd.Series:
    """Year-on-year inflation from a monthly index."""
    return (cpi / cpi.shift(12) - 1.0).dropna()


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


def inflation_regimes(infl: pd.Series, threshold: float = 0.05, merge_gap: int = 6) -> pd.DataFrame:
    """Regimes after Neville et al. (2021), with the operational rule of PLAN.md:
    runs at or above `threshold` separated by `merge_gap` months or fewer are merged; the peak is the highest month
    of the merged run; the trough is the lowest month between the previous peak (or the start) and the start of the
    run, the latest if tied; the regime runs from the month after the trough to the peak, inclusive."""
    infl = infl.dropna()
    runs = _runs(infl >= threshold)
    merged: list[list[int]] = []
    for s, e in runs:
        if merged and s - merged[-1][1] - 1 <= merge_gap:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    rows, prev_peak = [], -1
    vals = infl.to_numpy()
    for s, e in merged:
        peak = s + int(vals[s:e + 1].argmax())
        lo, hi = prev_peak + 1, s
        window = vals[lo:hi + 1]
        trough = lo + int(len(window) - 1 - window[::-1].argmin())
        if trough >= peak:
            prev_peak = peak
            continue
        rows.append({"trough": infl.index[trough], "start": infl.index[trough + 1], "peak": infl.index[peak],
                     "trough_inflation": float(vals[trough]), "peak_inflation": float(vals[peak]),
                     "months": peak - trough})
        prev_peak = peak
    return pd.DataFrame(rows, columns=["trough", "start", "peak", "trough_inflation", "peak_inflation", "months"])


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
