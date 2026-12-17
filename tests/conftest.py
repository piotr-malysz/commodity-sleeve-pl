import numpy as np
import pandas as pd
import pytest

SECTORS = {"oil": "energy", "gas": "energy", "gold": "metals", "corn": "grains", "coffee": "softs",
           "cattle": "livestock"}


def synthetic_prices(n_days: int = 2600, seed: int = 1, drift: float = 0.0) -> pd.DataFrame:
    """Business-day prices of six markets with some trend and different volatilities; one starts late."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2000-01-03", periods=n_days)
    vols = np.array([0.020, 0.030, 0.010, 0.015, 0.020, 0.008])
    eps = rng.standard_normal((n_days, len(vols)))
    ar = np.zeros_like(eps)
    for t in range(1, n_days):
        ar[t] = 0.05 * ar[t - 1] + eps[t]
    logp = np.cumsum(drift + vols * ar, axis=0)
    df = pd.DataFrame(100.0 * np.exp(logp), index=idx, columns=list(SECTORS))
    df.iloc[:300, 5] = np.nan
    return df


@pytest.fixture
def prices() -> pd.DataFrame:
    return synthetic_prices()


@pytest.fixture
def sectors() -> dict[str, str]:
    return dict(SECTORS)
