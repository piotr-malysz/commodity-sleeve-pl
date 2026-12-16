"""Power of the H1 test (PLAN.md, "Power"): how often the test finds a known regime premium."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .evaluate import mean_over_mask, stationary_indices


def h1_power(baseline_real: pd.Series, sleeve_real: pd.Series, mask: pd.Series, premium_annual: float,
             weight: float = 0.10, n_sim: int = 200, n_boot: int = 499, mean_block: float = 6.0,
             level: float = 0.05, seed: int = 0) -> dict[str, float]:
    """Resamples (baseline, sleeve, regime label) jointly, adds premium_annual / 12 to the sleeve in regime
    months, and runs the H1 test on the portfolio difference weight * (sleeve - baseline). Returns the share of
    simulations in which H0 (no gain) is rejected at `level`."""
    df = pd.concat([baseline_real.rename("b"), sleeve_real.rename("s"), mask.rename("m")], axis=1).dropna()
    b, s, m = df["b"].to_numpy(float), df["s"].to_numpy(float), df["m"].to_numpy(bool)
    rng = np.random.default_rng(seed)
    hits = 0
    for i in range(n_sim):
        idx = stationary_indices(len(df), mean_block, rng)
        mb = m[idx]
        sb = s[idx] + np.where(mb, premium_annual / 12.0, 0.0)
        d = pd.Series(weight * (sb - b[idx]))
        res = mean_over_mask(d, pd.Series(mb), mean_block, n_boot, seed=seed + 1 + i)
        hits += res["p_one_sided"] < level
    return {"premium_annual": premium_annual, "power": hits / n_sim, "n_sim": n_sim, "months": int(m.sum())}
