"""Power of the H1 test (PLAN.md, "Power"): how often the test finds a known regime premium."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .evaluate import mean_over_mask, stationary_indices


def h1_power(baseline_real: pd.Series, sleeve_real: pd.Series, mask: pd.Series, premium_annual: float,
             weight: float = 0.10, n_sim: int = 200, n_boot: int = 499, mean_block: float = 6.0,
             level: float = 0.05, seed: int = 0) -> dict[str, float]:
    """Share of simulations in which the H1 test rejects 'no gain' when the true gain is known.

    The H1 statistic is the mean over regime months of d = weight * (sleeve - baseline), in real terms. The sample's
    own regime effect is removed first (d is centred on zero in regime months), then a known premium of
    weight * premium_annual / 12 is added in regime months, so the data hold exactly the effect being looked for.
    The months are resampled jointly with their regime labels (stationary bootstrap) and the test is rerun."""
    df = pd.concat([baseline_real.rename("b"), sleeve_real.rename("s"), mask.rename("m")], axis=1).dropna()
    m = df["m"].to_numpy(bool)
    d = weight * (df["s"] - df["b"]).to_numpy(float)
    d[m] = d[m] - d[m].mean() + weight * premium_annual / 12.0
    rng = np.random.default_rng(seed)
    hits = 0
    for i in range(n_sim):
        idx = stationary_indices(len(d), mean_block, rng)
        res = mean_over_mask(pd.Series(d[idx]), pd.Series(m[idx]), mean_block, n_boot, seed=seed + 1 + i)
        hits += res["p_one_sided"] < level
    return {"premium_annual": premium_annual, "power": hits / n_sim, "n_sim": n_sim, "regime_months": int(m.sum())}
