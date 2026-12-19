"""Performance measures and the statistical tests of PLAN.md (Ledoit-Wolf, stationary bootstrap, Hansen's SPA)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

PERIODS = 12


# --------------------------------------------------------------------------------------------------- measures

def sharpe(excess: pd.Series | np.ndarray, periods: int = PERIODS) -> float:
    x = np.asarray(pd.Series(excess).dropna(), dtype=float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * math.sqrt(periods)) if sd > 0 else float("nan")


def cvar_loss(r: pd.Series | np.ndarray, alpha: float = 0.05) -> float:
    """Expected shortfall as a loss: minus the mean of the worst ceil(alpha n) returns."""
    x = np.sort(np.asarray(pd.Series(r).dropna(), dtype=float))
    k = max(1, math.ceil(alpha * len(x)))
    return float(-x[:k].mean())


def max_drawdown(r: pd.Series | np.ndarray) -> float:
    """Largest fall of cumulative wealth from a running peak, as a positive fraction."""
    w = np.cumprod(1.0 + np.asarray(pd.Series(r).dropna(), dtype=float))
    w = np.concatenate([[1.0], w])
    return float(-(w / np.maximum.accumulate(w) - 1.0).min())


def conditional_corr(x: pd.Series, y: pd.Series, frac: float = 0.10) -> float:
    """Correlation of x with y over the months in which y is among its worst `frac`."""
    both = pd.concat([x, y], axis=1).dropna()
    sel = both[both.iloc[:, 1] <= both.iloc[:, 1].quantile(frac)]
    return float(sel.corr().iloc[0, 1]) if len(sel) >= 3 else float("nan")


def outlier_share(r: pd.Series, k: float = 3.0) -> float:
    """Share of months beyond k standard deviations from the mean."""
    x = pd.Series(r).dropna()
    return float(((x - x.mean()).abs() > k * x.std()).mean())


def real(r: pd.Series, monthly_inflation: pd.Series) -> pd.Series:
    both = pd.concat([r, monthly_inflation], axis=1).dropna()
    return ((1.0 + both.iloc[:, 0]) / (1.0 + both.iloc[:, 1]) - 1.0).rename(r.name)


def risk_contribution(weights: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """Shares of portfolio variance: w_i (C w)_i / w'Cw."""
    w = np.asarray(weights, dtype=float)
    cw = cov @ w
    return w * cw / float(w @ cw)


def summary(r: pd.Series, cash: pd.Series, cfg_tail: float = 0.10, alpha: float = 0.05,
            baseline: pd.Series | None = None) -> dict[str, float]:
    ex = (r - cash.reindex(r.index)).dropna()
    out = {"months": len(ex), "ann_return": float((1.0 + r).prod() ** (PERIODS / len(r)) - 1.0),
           "ann_vol": float(r.std() * math.sqrt(PERIODS)), "sharpe": sharpe(ex),
           "cvar5_loss": cvar_loss(r, alpha), "max_drawdown": max_drawdown(r),
           "worst_month": float(r.min())}
    if baseline is not None:
        out["corr_in_baseline_worst"] = conditional_corr(r, baseline, cfg_tail)
    return out


# --------------------------------------------------------------------------------------------------- resampling

def stationary_indices(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """One stationary-bootstrap resample of positions 0..n-1 (Politis and Romano 1994), wrapping around."""
    p = 1.0 / mean_block
    idx = np.empty(n, dtype=np.int64)
    idx[0] = rng.integers(n)
    jumps = rng.random(n) < p
    starts = rng.integers(n, size=n)
    for t in range(1, n):
        idx[t] = starts[t] if jumps[t] else (idx[t - 1] + 1) % n
    return idx


def circular_block_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    k = math.ceil(n / block)
    starts = rng.integers(n, size=k)
    return ((starts[:, None] + np.arange(block)[None, :]) % n).ravel()[:n]


# --------------------------------------------------------------------------------------------------- Ledoit-Wolf

def _sr_diff_parts(x: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """Sharpe difference per period, its gradient with respect to (mu_a, mu_b, E a^2, E b^2), and the moment series."""
    mu = x.mean(axis=0)
    g = (x ** 2).mean(axis=0)
    s2 = g - mu ** 2
    diff = mu[0] / math.sqrt(s2[0]) - mu[1] / math.sqrt(s2[1])
    grad = np.array([g[0] / s2[0] ** 1.5, -g[1] / s2[1] ** 1.5,
                     -mu[0] / (2.0 * s2[0] ** 1.5), mu[1] / (2.0 * s2[1] ** 1.5)])
    y = np.column_stack([x[:, 0], x[:, 1], x[:, 0] ** 2, x[:, 1] ** 2])
    return diff, grad, y - y.mean(axis=0)


def _hac(y: np.ndarray) -> np.ndarray:
    """Bartlett-kernel long-run covariance with the Newey-West lag rule."""
    n = len(y)
    lags = int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    psi = y.T @ y / n
    for k in range(1, lags + 1):
        gk = y[k:].T @ y[:-k] / n
        psi += (1.0 - k / (lags + 1.0)) * (gk + gk.T)
    return psi


def _block_psi(y: np.ndarray, block: int) -> np.ndarray:
    k = len(y) // block
    z = y[:k * block].reshape(k, block, -1).sum(axis=1) / math.sqrt(block)
    return z.T @ z / k


def ledoit_wolf(a: pd.Series, b: pd.Series, block: int = 6, n_boot: int = 4999, seed: int = 0,
                periods: int = PERIODS) -> dict[str, float]:
    """Test of equal Sharpe ratios (Ledoit and Wolf 2008): studentised circular block bootstrap. Returns the
    annualised difference SR_a - SR_b, its HAC standard error, a two-sided p-value and a 95% interval."""
    x = pd.concat([a, b], axis=1).dropna().to_numpy(dtype=float)
    if np.allclose(x[:, 0], x[:, 1], rtol=0.0, atol=1e-12):
        raise ValueError("the two series are the same: their Sharpe difference has no sampling variance")
    n = len(x)
    diff, grad, y = _sr_diff_parts(x)
    var = float(grad @ _hac(y) @ grad / n)
    if not var > 0.0:
        raise ValueError("the Sharpe difference has no sampling variance")
    se = math.sqrt(var)
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for i in range(n_boot):
        xb = x[circular_block_indices(n, block, rng)]
        db, gb, yb = _sr_diff_parts(xb)
        vb = float(gb @ _block_psi(yb, block) @ gb / (len(yb) // block * block))
        stats[i] = abs(db - diff) / math.sqrt(vb) if vb > 0.0 else np.inf
    t = abs(diff) / se
    q = float(np.quantile(stats, 0.95))
    ann = math.sqrt(periods)
    return {"diff": diff * ann, "se": se * ann, "p_value": float((1 + (stats >= t).sum()) / (n_boot + 1)),
            "ci_low": (diff - q * se) * ann, "ci_high": (diff + q * se) * ann, "n": n}


# --------------------------------------------------------------------------------------------------- bootstrap tests

def mean_over_mask(d: pd.Series, mask: pd.Series, mean_block: float = 6.0, n_boot: int = 4999,
                   seed: int = 0) -> dict[str, float]:
    """Mean of d over the months where mask is True, with a stationary-bootstrap 95% interval (the mask moves
    with the resampled months) and a one-sided p-value for H0: mean <= 0. With no masked month (or no resample
    that holds one) there is nothing to test: estimate, interval and p-value are NaN."""
    df = pd.concat([d.rename("d"), mask.rename("m")], axis=1).dropna()
    v, m = df["d"].to_numpy(float), df["m"].to_numpy(bool)
    nan = float("nan")
    if not m.any():
        return {"mean": nan, "ci_low": nan, "ci_high": nan, "p_one_sided": nan, "months": 0}
    est = float(v[m].mean())
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        idx = stationary_indices(len(v), mean_block, rng)
        mb = m[idx]
        if mb.any():
            boots.append(v[idx][mb].mean())
    boots = np.asarray(boots)
    if not len(boots):
        return {"mean": est, "ci_low": nan, "ci_high": nan, "p_one_sided": nan, "months": int(m.sum())}
    p = float((1 + ((boots - est) >= est).sum()) / (len(boots) + 1))
    return {"mean": est, "ci_low": float(np.quantile(boots, 0.025)), "ci_high": float(np.quantile(boots, 0.975)),
            "p_one_sided": p, "months": int(m.sum())}


def paired_stat_diff(a: pd.Series, b: pd.Series, stat, mean_block: float = 6.0, n_boot: int = 4999,
                     seed: int = 0) -> dict[str, float]:
    """stat(a) - stat(b) with a stationary-bootstrap 95% interval over jointly resampled months. For drawdowns the
    resampled paths keep only the block structure of the original."""
    x = pd.concat([a, b], axis=1).dropna().to_numpy(float)
    est = float(stat(x[:, 0]) - stat(x[:, 1]))
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for i in range(n_boot):
        xb = x[stationary_indices(len(x), mean_block, rng)]
        boots[i] = stat(xb[:, 0]) - stat(xb[:, 1])
    return {"diff": est, "ci_low": float(np.quantile(boots, 0.025)), "ci_high": float(np.quantile(boots, 0.975)),
            "n": len(x)}


def conditional_corr_ci(x: pd.Series, y: pd.Series, frac: float = 0.10, mean_block: float = 6.0,
                        n_boot: int = 4999, seed: int = 0) -> dict[str, float]:
    both = pd.concat([x, y], axis=1).dropna().to_numpy(float)
    est = conditional_corr(pd.Series(both[:, 0]), pd.Series(both[:, 1]), frac)
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        b = both[stationary_indices(len(both), mean_block, rng)]
        c = conditional_corr(pd.Series(b[:, 0]), pd.Series(b[:, 1]), frac)
        if np.isfinite(c):
            boots.append(c)
    return {"corr": est, "ci_low": float(np.quantile(boots, 0.025)), "ci_high": float(np.quantile(boots, 0.975))}


# --------------------------------------------------------------------------------------------------- SPA

def vol_matched_differences(variants: pd.DataFrame, benchmark: pd.Series, min_months: int = 36) -> pd.DataFrame:
    """Each variant's excess return scaled to the benchmark's volatility (both estimated on an expanding window up
    to the month before), minus the benchmark's excess return."""
    sb = benchmark.expanding(min_periods=min_months).std().shift(1)
    out = {}
    for c in variants.columns:
        sv = variants[c].expanding(min_periods=min_months).std().shift(1)
        out[c] = variants[c] * (sb / sv) - benchmark
    return pd.DataFrame(out).dropna()


def spa(d: pd.DataFrame, mean_block: float = 6.0, n_boot: int = 4999, seed: int = 0) -> dict[str, float]:
    """Hansen's (2005) test of superior predictive ability. d holds performance differentials (positive = the
    variant beats the benchmark); H0: no variant has a positive mean. Returns the statistic and the lower,
    consistent and upper p-values."""
    x = d.to_numpy(float)
    n, k = x.shape
    dbar = x.mean(axis=0)
    rng = np.random.default_rng(seed)
    boot_means = np.empty((n_boot, k))
    for i in range(n_boot):
        boot_means[i] = x[stationary_indices(n, mean_block, rng)].mean(axis=0)
    omega = np.sqrt(n * boot_means.var(axis=0, ddof=1))
    omega = np.where(omega > 0, omega, np.nan)
    stat = max(0.0, float(np.nanmax(math.sqrt(n) * dbar / omega)))
    thresh = -np.sqrt(2.0 * math.log(math.log(n)))
    mu = {"lower": np.minimum(dbar, 0.0),
          "consistent": np.where(math.sqrt(n) * dbar / omega <= thresh, dbar, 0.0),
          "upper": np.zeros(k)}
    out = {"stat": stat, "n": n, "k": k}
    for name, m in mu.items():
        z = math.sqrt(n) * (boot_means - dbar + m) / omega
        tb = np.maximum(np.nanmax(z, axis=1), 0.0)
        out[f"p_{name}"] = float((tb > stat).mean())
    return out


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m, out, running = len(items), {}, 0.0
    for i, (name, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[name] = running
    return out


def optimal_block_length(x: pd.Series | np.ndarray) -> dict[str, float]:
    """Politis and White (2004) automatic block length, with the correction of Patton, Politis and White (2009),
    for the stationary and the circular block bootstrap. Follows the implementation in the arch package
    (K. Sheppard, arch.bootstrap.optimal_block_length): flat-top lag window, the first run of kn insignificant
    autocorrelations picks the bandwidth, and the result is capped at min(3 sqrt(n), n / 3)."""
    x = np.asarray(pd.Series(x).dropna(), dtype=float)
    n = len(x)
    if n < 10:
        raise ValueError("at least 10 observations are needed")
    eps = x - x.mean()
    b_max = math.ceil(min(3.0 * math.sqrt(n), n / 3.0))
    kn = max(5, int(math.log10(n)))
    m_max = int(math.ceil(math.sqrt(n))) + kn
    cv = 2.0 * math.sqrt(math.log10(n) / n)
    acv = np.zeros(m_max + 1)
    abs_acorr = np.zeros(m_max + 1)
    opt_m = None
    for i in range(m_max + 1):
        v1 = eps[i + 1:] @ eps[i + 1:]
        v2 = eps[: -(i + 1)] @ eps[: -(i + 1)]
        cross = eps[i:] @ eps[: n - i]
        acv[i] = cross / n
        abs_acorr[i] = abs(cross) / math.sqrt(v1 * v2)
        if i >= kn and opt_m is None and np.all(abs_acorr[i - kn: i] < cv):
            opt_m = i - kn
    m = min(2 * max(opt_m, 1) if opt_m is not None else m_max, m_max)
    g, lr = 0.0, acv[0]
    for k in range(1, m + 1):
        lam = 1.0 if k / m <= 0.5 else 2.0 * (1.0 - k / m)
        g += 2.0 * lam * k * acv[k]
        lr += 2.0 * lam * acv[k]
    b_sb = (2.0 * g ** 2 / (2.0 * lr ** 2)) ** (1 / 3) * n ** (1 / 3)
    b_cb = (2.0 * g ** 2 / (4.0 / 3.0 * lr ** 2)) ** (1 / 3) * n ** (1 / 3)
    return {"n": n, "stationary": float(min(b_sb, b_max)), "circular": float(min(b_cb, b_max))}
