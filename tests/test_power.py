import numpy as np
import pandas as pd

from sleeve.power import h1_power


def _data(n=360, seed=0):
    rng = np.random.default_rng(seed)
    b = pd.Series(rng.normal(0.004, 0.03, n))
    s = pd.Series(rng.normal(0.003, 0.03, n))
    mask = pd.Series((np.arange(n) % 60) < 15)
    return b, s, mask


def test_power_grows_with_the_premium():
    b, s, mask = _data()
    big = h1_power(b, s, mask, premium_annual=0.40, n_sim=40, n_boot=99)
    none = h1_power(b, s, mask, premium_annual=0.0, n_sim=40, n_boot=99)
    assert big["power"] > 0.8 and none["power"] < 0.2 and big["regime_months"] == int(mask.sum())


def test_the_samples_own_effect_is_removed():
    b, s, mask = _data()
    s_shifted = s + np.where(mask, 0.05, 0.0)  # a huge effect already in the data
    res = h1_power(b, s_shifted, mask, premium_annual=0.0, n_sim=40, n_boot=99)
    assert res["power"] < 0.2
