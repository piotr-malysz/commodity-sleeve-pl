"""Analyses added after the first run (PLAN.md, "Added after the first run (not pre-registered)"). They help to read
the registered results; none of them changes a hypothesis, a test or a decision rule. The literature behind each is
in PLAN.md."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import evaluate
from .analysis import KINDS, SCALINGS, Sample, SampleInputs, modes
from .config import Config
from .data import month_end_values, monthly_returns
from .sleeves import Sleeve


def _h1_diff(s: Sample) -> tuple[pd.Series, pd.Series, pd.Series]:
    """The series behind H1: real(B + w L) - real(B), with B and B + w L."""
    mode = "hedged" if s.inp.is_pln else "usd"
    b = s.baseline()
    bl = s.with_sleeve("L_static", s.cfg.headline_weight, mode)
    return s.real(bl) - s.real(b), b, bl


def _episodes(s: Sample) -> pd.DataFrame:
    t = s.regime_table()
    lo, hi = s.months[0], s.months[-1]
    keep = [(r.start, r.peak) for r in t.itertuples() if r.peak >= lo and r.start <= hi]
    return pd.DataFrame(keep, columns=["start", "peak"])


def _mean_over(d: pd.Series, mask: pd.Series, c: Config) -> dict[str, float]:
    """evaluate.mean_over_mask, or NaNs when the mask is empty (leaving out the only episode)."""
    if not mask.any():
        return {"mean": float("nan"), "ci_low": float("nan"), "ci_high": float("nan"), "p_one_sided": float("nan"),
                "months": 0}
    return evaluate.mean_over_mask(d, mask, c.mean_block, c.n_boot, c.seed)


def _mask(months: pd.PeriodIndex, spans) -> pd.Series:
    m = pd.Series(False, index=months)
    for a, b in spans:
        m.loc[max(a, months[0]):min(b, months[-1])] = True
    return m


# ------------------------------------------------------------------------------------------- point 2: H1 by episode

def h1_by_episode(s: Sample) -> pd.DataFrame:
    """H1 in each inflation episode on its own, and H1 without each episode in turn (leave one out)."""
    c = s.cfg
    d, b, bl = _h1_diff(s)
    eps = _episodes(s)
    spans = list(zip(eps["start"], eps["peak"]))
    rb, rbl = s.real(b), s.real(bl)
    rows = []
    for i, (a, z) in enumerate(spans):
        only = _mask(s.months, [(a, z)])
        without = _mask(s.months, spans[:i] + spans[i + 1:])
        one = _mean_over(d, only, c)
        loo = _mean_over(d, without, c)
        rows.append({"episode": f"{a}..{z}", "months": one["months"],
                     "B_real_annual": float(rb[only].mean() * 12), "B_plus_L_real_annual": float(rbl[only].mean() * 12),
                     "diff_monthly": one["mean"], "diff_ci_low": one["ci_low"], "diff_ci_high": one["ci_high"],
                     "p_one_sided": one["p_one_sided"],
                     "without_months": loo["months"], "without_diff_monthly": loo["mean"],
                     "without_ci_low": loo["ci_low"], "without_ci_high": loo["ci_high"],
                     "without_p_one_sided": loo["p_one_sided"]})
    return pd.DataFrame(rows)


def inflation_measures(s: Sample) -> pd.DataFrame:
    """H1's difference under other definitions of an inflationary environment (Dimson, Marsh and Staunton): any month
    with inflation of 5% or more, months when inflation is above its level a year earlier, and the slope on the
    inflation surprise (this month's inflation, annualised, minus the average of the previous twelve months)."""
    c = s.cfg
    d, _, _ = _h1_diff(s)
    yoy = s.inp.inflation_yoy.reindex(s.months)
    pi = s.inp.inflation
    rows = []
    masks = {"regimes (registered H1)": s.regime_mask(),
             "inflation >= 5% (any month)": (yoy >= c.regime_threshold),
             "inflation rising (above a year earlier)": (yoy > s.inp.inflation_yoy.shift(12).reindex(s.months))}
    for name, m in masks.items():
        r = _mean_over(d, m.fillna(False).astype(bool), c)
        rows.append({"measure": name, "estimate": r["mean"], "ci_low": r["ci_low"], "ci_high": r["ci_high"],
                     "p_one_sided": r["p_one_sided"], "months": r["months"], "unit": "mean monthly difference"})
    surprise = (12 * (pi - pi.rolling(12).mean().shift(1))).reindex(s.months)
    r = slope_ci(d, surprise, c.mean_block, c.n_boot, c.seed)
    rows.append({"measure": "inflation surprise (slope)", "estimate": r["slope"], "ci_low": r["ci_low"],
                 "ci_high": r["ci_high"], "p_one_sided": r["p_one_sided"], "months": r["n"],
                 "unit": "monthly difference per 1 pp of annualised surprise"})
    return pd.DataFrame(rows)


def slope_ci(y: pd.Series, x: pd.Series, mean_block: float = 6.0, n_boot: int = 4999, seed: int = 0,
             per: float = 0.01) -> dict[str, float]:
    """OLS slope of y on x (per `per` units of x), with a stationary-bootstrap 95% interval over (y, x) pairs and a
    one-sided p-value for H0: slope <= 0."""
    df = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
    yy, xx = df["y"].to_numpy(float), df["x"].to_numpy(float)

    def beta(a, b):
        b = b - b.mean()
        return float((b @ (a - a.mean())) / (b @ b)) * per

    est = beta(yy, xx)
    rng = np.random.default_rng(seed)
    boots = np.array([beta(yy[i], xx[i]) for i in (evaluate.stationary_indices(len(yy), mean_block, rng)
                                                   for _ in range(n_boot))])
    p = float((1 + ((boots - est) >= est).sum()) / (n_boot + 1))
    return {"slope": est, "ci_low": float(np.quantile(boots, 0.025)), "ci_high": float(np.quantile(boots, 0.975)),
            "p_one_sided": p, "n": len(yy), "corr": float(np.corrcoef(yy, xx)[0, 1])}


# ------------------------------------------------------------------------------- point 3: correlation by decade

def correlation_by_decade(s: Sample) -> pd.DataFrame:
    """Correlation of the static L and T sleeves with equities and with B, by decade (Qiao and Rouwenhorst: the low
    commodity-equity correlations of earlier studies belong to 1960-2004)."""
    mode = "hedged" if s.inp.is_pln else "usd"
    df = pd.DataFrame({"L": s.sleeve("L_static", mode), "T": s.sleeve("T_static", mode),
                       "equity": s.inp.equity.reindex(s.months), "B": s.baseline()}).dropna()
    df["decade"] = [f"{(p.year // 10) * 10}s" for p in df.index]
    rows = []
    for dec, g in list(df.groupby("decade")) + [("whole sample", df)]:
        rows.append({"period": dec, "months": len(g), "corr_L_equity": g["L"].corr(g["equity"]),
                     "corr_T_equity": g["T"].corr(g["equity"]), "corr_L_B": g["L"].corr(g["B"]),
                     "corr_T_B": g["T"].corr(g["B"])})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------- point 4: Romano-Wolf StepM

def stepm(d: pd.DataFrame, mean_block: float = 6.0, n_boot: int = 4999, seed: int = 0,
          alpha: float = 0.05) -> pd.DataFrame:
    """Romano and Wolf (2005) studentised stepdown test: which variants have a positive mean differential, with the
    family-wise error rate held at alpha. Studentised with the bootstrap standard error, as in `evaluate.spa`, and
    with the same draws for the same seed. Adjusted p-values by the stepdown rule (Romano and Wolf 2016)."""
    x = d.to_numpy(float)
    n, k = x.shape
    dbar = x.mean(axis=0)
    rng = np.random.default_rng(seed)
    boot_means = np.empty((n_boot, k))
    for i in range(n_boot):
        boot_means[i] = x[evaluate.stationary_indices(n, mean_block, rng)].mean(axis=0)
    omega = np.sqrt(n * boot_means.var(axis=0, ddof=1))
    t = np.sqrt(n) * dbar / omega
    z = np.sqrt(n) * (boot_means - dbar) / omega
    order = np.argsort(-t)
    p_adj = np.empty(k)
    running = 0.0
    for j, col in enumerate(order):
        rest = order[j:]
        p = float((z[:, rest].max(axis=1) >= t[col]).mean())
        running = max(running, p)
        p_adj[col] = running
    reject = np.zeros(k, dtype=bool)
    active = np.ones(k, dtype=bool)
    while active.any():
        crit = np.quantile(z[:, active].max(axis=1), 1.0 - alpha)
        new = active & (t > crit)
        if not new.any():
            break
        reject |= new
        active &= ~new
    return pd.DataFrame({"variant": d.columns, "mean_diff_annual": dbar * 12, "t": t, "p_stepdown": p_adj,
                         "beats_B": reject}).sort_values("t", ascending=False).reset_index(drop=True)


def stepm_over_grid(s: Sample) -> pd.DataFrame:
    """StepM on the SPA family: every variant with a sleeve, at the baseline's volatility, against the baseline."""
    c = s.cfg
    variants = {}
    for kind in KINDS:
        for sc in SCALINGS:
            for mode in modes(s.inp):
                for w in c.sleeve_weights:
                    if w > 0:
                        variants[f"{kind}_{sc}|{w:.2f}|{mode}"] = s.excess(s.with_sleeve(f"{kind}_{sc}", w, mode))
    d = evaluate.vol_matched_differences(pd.DataFrame(variants), s.excess(s.baseline()))
    return stepm(d, c.mean_block, c.n_boot, c.seed)


# ------------------------------------------------------------------------------- point 8: rebalancing return

def annual_rebalanced(weights: pd.DataFrame, lvl: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """The same long-only sleeve rebalanced once a year: January's weights drift with each market's month-end
    returns until December. Returns the gross monthly excess return and the drifted weights."""
    r = monthly_returns(month_end_values(lvl[weights.columns]))
    r = r.reindex(weights.index).fillna(0.0)
    w_out = pd.DataFrame(0.0, index=weights.index, columns=weights.columns)
    current = None
    for m in weights.index:
        if current is None or m.month == 1:
            current = weights.loc[m].to_numpy(float).copy()
        w_out.loc[m] = current
        rm = r.loc[m].to_numpy(float)
        nav = 1.0 + float(current @ rm)
        current = current * (1.0 + rm) / nav
    gross = (w_out * r).sum(axis=1)
    return gross, w_out


def diversification_return(weights: pd.DataFrame, lvl: pd.DataFrame, months: pd.PeriodIndex) -> pd.DataFrame:
    """Variance estimate of the rebalancing (diversification) return of an equal-weight sleeve, year by year:
    0.5 (sum_i w_i var_i - var_p), annualised (Erb and Harvey 2006; Willenbrock 2011)."""
    r = monthly_returns(month_end_values(lvl[weights.columns]))
    rows = []
    for y in sorted({m.year for m in months}):
        ms = [m for m in months if m.year == y and m in weights.index]
        if len(ms) < 12:
            continue
        w = weights.loc[ms[0]]
        names = w[w > 0].index
        ry = r.reindex(ms)[names].dropna(axis=1)
        if ry.shape[1] < 2:
            continue
        wy = w[ry.columns] / w[ry.columns].sum()
        rp = ry @ wy
        rows.append({"year": y, "markets": ry.shape[1],
                     "dr_annual": 0.5 * float((wy * ry.var()).sum() - rp.var()) * 12})
    return pd.DataFrame(rows)


def rebalancing(s: Sample, lvl: pd.DataFrame) -> dict[str, object]:
    """How much of L comes from monthly rebalancing: L0 rebalanced monthly against once a year (both before costs),
    their mean excess returns, and H1's difference with each; plus the variance estimate of the diversification
    return."""
    c = s.cfg
    l0 = s.inp.sleeves["L0"]
    gross_a, w_a = annual_rebalanced(l0.weights, lvl)
    zero = l0.gross * 0.0
    sl = {"L0_monthly": Sleeve("L0_monthly", l0.weights, l0.gross, zero, zero, zero),
          "L0_annual": Sleeve("L0_annual", w_a, gross_a.rename("L0_annual"), zero, zero, zero)}
    alt = Sample(replace(s.inp, sleeves={**s.inp.sleeves, **sl}), c)
    mode = "hedged" if s.inp.is_pln else "usd"
    b = alt.baseline()
    out: dict[str, object] = {}
    for name in sl:
        g = sl[name].gross.reindex(s.months)
        d = alt.real(alt.with_sleeve(name, c.headline_weight, mode)) - alt.real(b)
        h1 = evaluate.mean_over_mask(d, alt.regime_mask(), c.mean_block, c.n_boot, c.seed)
        out[name] = {"mean_excess_annual": float(g.mean() * 12),
                     "geometric_excess_annual": float(np.prod(1 + g) ** (12 / len(g)) - 1),
                     "h1_diff_monthly": h1["mean"], "h1_ci_low": h1["ci_low"], "h1_ci_high": h1["ci_high"],
                     "h1_p_one_sided": h1["p_one_sided"]}
    dr = diversification_return(l0.weights, lvl, s.months)
    out["diversification_return"] = {"years": len(dr), "mean_annual": float(dr["dr_annual"].mean()),
                                     "median_annual": float(dr["dr_annual"].median())}
    return out


# ------------------------------------------------------------------------------------------- all of it

def run(inp: SampleInputs, cfg: Config, lvl: pd.DataFrame) -> dict[str, object]:
    s = Sample(inp, cfg)
    return {"h1_by_episode": h1_by_episode(s), "inflation_measures": inflation_measures(s),
            "correlation_by_decade": correlation_by_decade(s), "stepm": stepm_over_grid(s),
            "rebalancing": rebalancing(s, lvl)}
