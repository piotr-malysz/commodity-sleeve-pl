"""One sample of PLAN.md: the grid of portfolios, the hypotheses H1-H6, the SPA test over the grid, regimes, crises,
UCITS checks and the registered sensitivity runs. Pure functions on prepared monthly inputs; loading and the guards
live in cli.py."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import pandas as pd

from . import currency, evaluate, portfolio, regimes, ucits
from .config import SENSITIVITY_BLOCKS, US_LISTED_FROM, Config
from .sleeves import Sleeve

KINDS = ("L", "T", "M")
SCALINGS = ("static", "ewma")


@dataclass
class SampleInputs:
    name: str
    equity: pd.Series                  # monthly total returns, local currency
    bond: pd.Series
    cash: pd.Series                    # local cash return of each month
    inflation: pd.Series               # local monthly inflation
    inflation_yoy: pd.Series           # full series, for the regime labels
    sleeves: dict[str, Sleeve]
    sectors: dict[str, str]
    window: tuple[str, str]
    cash_usd: pd.Series | None = None  # Poland only
    fx_return: pd.Series | None = None  # USD/PLN, Poland only
    regime_premium: float | None = None  # for the power check
    ucits_groups: pd.DataFrame | None = None
    aqr: pd.Series | None = None        # AQR equal-weight excess returns, for the cross-check of L only
    extra: dict = field(default_factory=dict)

    @property
    def is_pln(self) -> bool:
        return self.fx_return is not None


def modes(inp: SampleInputs) -> tuple[str, ...]:
    return ("hedged", "unhedged") if inp.is_pln else ("usd",)


def sleeve_total(inp: SampleInputs, sl: Sleeve, mode: str, cfg: Config, cost_mult: float, fee_bps: float) -> pd.Series:
    """Local-currency total return of a sleeve held on its own."""
    ex = sl.net(cost_mult, cfg.roll_mult, fee_bps)
    if mode == "usd":
        return (inp.cash.reindex(ex.index) + ex).dropna()
    if mode == "hedged":
        return currency.hedged(ex, inp.cash, cfg.hedge_cost_bps * cost_mult)
    if mode == "unhedged":
        return currency.unhedged(ex, inp.cash_usd, inp.fx_return)
    raise ValueError(mode)


def common_months(inp: SampleInputs) -> pd.PeriodIndex:
    """Months of the window in which every input and every sleeve of the grid has a return."""
    start, end = (pd.Period(x, freq="M") for x in inp.window)
    parts = [inp.equity, inp.bond, inp.cash, inp.inflation]
    parts += [inp.sleeves[f"{k}_{s}"].gross for k in KINDS for s in SCALINGS] + [inp.sleeves["L0"].gross]
    if inp.is_pln:
        parts += [inp.cash_usd, inp.fx_return]
    idx = pd.concat(parts, axis=1).dropna().index
    return idx[(idx >= start) & (idx <= end)]


class Sample:
    """Builds and caches the portfolios of one sample."""

    def __init__(self, inp: SampleInputs, cfg: Config):
        self.inp, self.cfg = inp, cfg
        self.months = common_months(inp)
        if len(self.months) < 36:
            raise ValueError(f"{inp.name}: only {len(self.months)} common months")
        self._cache: dict[tuple, pd.Series] = {}

    def _cut(self, s: pd.Series) -> pd.Series:
        return s.reindex(self.months)

    def baseline(self, cost_mult: float = 1.0) -> pd.Series:
        key = ("B", cost_mult)
        if key not in self._cache:
            c = self.cfg
            self._cache[key] = portfolio.baseline(self._cut(self.inp.equity), self._cut(self.inp.bond),
                                                  c.equity_weight, c.equity_trade_bps / 1e4, c.bond_trade_bps / 1e4,
                                                  cost_mult)
        return self._cache[key]

    def sleeve(self, sleeve: str, mode: str, cost_mult: float = 1.0, fee_bps: float | None = None) -> pd.Series:
        fee = self.cfg.implementation_fee_bps if fee_bps is None else fee_bps
        sl = self.inp.sleeves[sleeve]
        return self._cut(sleeve_total(self.inp, sl, mode, self.cfg, cost_mult, fee))

    def with_sleeve(self, sleeve: str, w: float, mode: str, cost_mult: float = 1.0,
                    fee_bps: float | None = None) -> pd.Series:
        key = (sleeve, w, mode, cost_mult, fee_bps)
        if key not in self._cache:
            c = self.cfg
            unit = self.inp.sleeves[sleeve].unit_cost
            self._cache[key] = portfolio.with_sleeve(
                self._cut(self.inp.equity), self._cut(self.inp.bond), self.sleeve(sleeve, mode, cost_mult, fee_bps),
                w, c.equity_weight, c.equity_trade_bps / 1e4, c.bond_trade_bps / 1e4, unit, cost_mult
            ).rename(f"{sleeve}|{w:.2f}|{mode}")
        return self._cache[key]

    def excess(self, r: pd.Series) -> pd.Series:
        return (r - self.inp.cash.reindex(r.index)).dropna()

    def real(self, r: pd.Series) -> pd.Series:
        return evaluate.real(r, self.inp.inflation)

    # ------------------------------------------------------------------------------------------- labels

    def regime_table(self) -> pd.DataFrame:
        c = self.cfg
        return regimes.inflation_regimes(self.inp.inflation_yoy, c.regime_threshold, c.regime_floor, c.regime_reset,
                                         c.regime_min_months)

    def regime_mask(self) -> pd.Series:
        return regimes.episode_mask(self.months, self.regime_table(), "start", "peak")

    def crisis_table(self) -> pd.DataFrame:
        return regimes.crisis_episodes(self.baseline(), self.cfg.crisis_drawdown)

    def crisis_mask(self) -> pd.Series:
        return regimes.episode_mask(self.months, self.crisis_table(), "start", "trough")


def grid(s: Sample) -> pd.DataFrame:
    """Every variant of the grid with its summary measures, the baseline first."""
    c, inp = s.cfg, s.inp
    b = s.baseline()
    rmask, cmask = s.regime_mask(), s.crisis_mask()
    rows = []

    def add(name: str, r: pd.Series, sleeve_r: pd.Series | None, meta: dict) -> None:
        row = {"variant": name, **meta, **evaluate.summary(r, inp.cash, c.tail_fraction, c.cvar_alpha)}
        real = s.real(r)
        row["real_return_in_regimes"] = float(real[rmask.reindex(real.index, fill_value=False)].mean() * 12)
        row["return_in_crises"] = float(r[cmask.reindex(r.index, fill_value=False)].mean() * 12)
        if sleeve_r is not None:
            row["sleeve_corr_in_B_worst"] = evaluate.conditional_corr(sleeve_r, b, c.tail_fraction)
            row["sleeve_outlier_share"] = evaluate.outlier_share(sleeve_r, c.sigma_outlier)
            row["sleeve_worst_month"] = float(sleeve_r.min())
        rows.append(row)

    add("B", b, None, {"sleeve": "", "weight": 0.0, "mode": ""})
    for sleeve in ["L0"] + [f"{k}_{sc}" for k in KINDS for sc in SCALINGS]:
        for mode in modes(inp):
            sr = s.sleeve(sleeve, mode)
            for w in c.sleeve_weights:
                if w > 0:
                    add(f"{sleeve}|{w:.2f}|{mode}", s.with_sleeve(sleeve, w, mode), sr,
                        {"sleeve": sleeve, "weight": w, "mode": mode})
    return pd.DataFrame(rows)


def hypotheses(s: Sample) -> dict[str, dict]:
    """H1-H6 on the pre-specified variant: w = headline weight, static scaling, 1x costs, hedged in Poland."""
    c, inp = s.cfg, s.inp
    w = c.headline_weight
    mode = "hedged" if inp.is_pln else "usd"
    kw = {"n_boot": c.n_boot, "seed": c.seed}
    b = s.baseline()
    bl, bt = s.with_sleeve("L_static", w, mode), s.with_sleeve("T_static", w, mode)
    out: dict[str, dict] = {}

    d = s.real(bl) - s.real(b)
    out["H1"] = evaluate.mean_over_mask(d, s.regime_mask(), c.mean_block, **kw)

    out["H2"] = evaluate.ledoit_wolf(s.excess(bt), s.excess(bl), c.lw_block, **kw)

    out["H3_mdd_vs_B"] = evaluate.paired_stat_diff(bt, b, evaluate.max_drawdown, c.mean_block, **kw)
    out["H3_mdd_vs_L"] = evaluate.paired_stat_diff(bt, bl, evaluate.max_drawdown, c.mean_block, **kw)
    cv = lambda x: evaluate.cvar_loss(x, c.cvar_alpha)  # noqa: E731
    out["H3_cvar_vs_B"] = evaluate.paired_stat_diff(bt, b, cv, c.mean_block, **kw)
    out["H3_cvar_vs_L"] = evaluate.paired_stat_diff(bt, bl, cv, c.mean_block, **kw)
    out["H3_corr_T_in_B_worst"] = evaluate.conditional_corr_ci(s.sleeve("T_static", mode), b, c.tail_fraction,
                                                               c.mean_block, **kw)

    if inp.is_pln:
        bu = s.with_sleeve("L_static", w, "unhedged")
        out["H4_cvar_unhedged_minus_hedged"] = evaluate.paired_stat_diff(bu, bl, cv, c.mean_block, **kw)
        out["H4_corr_fx_in_wig_worst"] = evaluate.conditional_corr_ci(inp.fx_return.reindex(s.months),
                                                                      inp.equity.reindex(s.months), c.tail_fraction,
                                                                      c.mean_block, **kw)

    pvals = {}
    for k in ("L", "T"):
        static, ewma = s.with_sleeve(f"{k}_static", w, mode), s.with_sleeve(f"{k}_ewma", w, mode)
        res = evaluate.ledoit_wolf(s.excess(ewma), s.excess(static), c.lw_block, **kw)
        ss, se = s.sleeve(f"{k}_static", mode), s.sleeve(f"{k}_ewma", mode)
        res.update({"sleeve_worst_static": float(ss.min()), "sleeve_worst_ewma": float(se.min()),
                    "outliers_static": evaluate.outlier_share(ss, c.sigma_outlier),
                    "outliers_ewma": evaluate.outlier_share(se, c.sigma_outlier)})
        out[f"H5_{k}"] = res
        pvals[f"H5_{k}"] = res["p_value"]
    for k, p in evaluate.holm(pvals).items():
        out[k]["p_holm"] = p

    bt2 = s.with_sleeve("T_static", w, mode, cost_mult=2.0, fee_bps=100.0)
    bl2 = s.with_sleeve("L_static", w, mode, cost_mult=2.0, fee_bps=100.0)
    h6 = evaluate.ledoit_wolf(s.excess(bt2), s.excess(bl2), c.lw_block, **kw)
    h6["same_sign_as_H2"] = bool((h6["diff"] > 0) == (out["H2"]["diff"] > 0))
    out["H6"] = h6
    return out


def spa_over_grid(s: Sample) -> dict[str, float]:
    """Hansen's SPA: does any variant with a sleeve beat the baseline, at the baseline's volatility?"""
    c = s.cfg
    variants = {}
    for k in KINDS:
        for sc in SCALINGS:
            for mode in modes(s.inp):
                for w in c.sleeve_weights:
                    if w > 0:
                        variants[f"{k}_{sc}|{w:.2f}|{mode}"] = s.excess(s.with_sleeve(f"{k}_{sc}", w, mode))
    d = evaluate.vol_matched_differences(pd.DataFrame(variants), s.excess(s.baseline()))
    return evaluate.spa(d, c.mean_block, c.n_boot, c.seed)


def mix_sensitivity(s: Sample) -> pd.DataFrame:
    """B and B + headline weight of each static sleeve at the headline mix and at the alternative mixes
    (PLAN.md, "Portfolios"), with the H2 comparison (T against L) repeated at each mix."""
    c = s.cfg
    w = c.headline_weight
    mode = "hedged" if s.inp.is_pln else "usd"
    rows = []
    for ew in (c.equity_weight, *c.alt_equity_weights):
        alt = s if ew == c.equity_weight else Sample(s.inp, c.with_(equity_weight=ew))
        rmask = alt.regime_mask()
        cases = {"B": alt.baseline(), **{f"{k}_static|{w:.2f}|{mode}": alt.with_sleeve(f"{k}_static", w, mode)
                                        for k in KINDS}}
        t_name, l_name = f"T_static|{w:.2f}|{mode}", f"L_static|{w:.2f}|{mode}"
        lw = evaluate.ledoit_wolf(alt.excess(cases[t_name]), alt.excess(cases[l_name]), c.lw_block, c.n_boot, c.seed)
        for name, r in cases.items():
            real = alt.real(r)
            row = {"equity_weight": ew, "variant": name,
                   **evaluate.summary(r, s.inp.cash, c.tail_fraction, c.cvar_alpha),
                   "real_return_in_regimes": float(real[rmask.reindex(real.index, fill_value=False)].mean() * 12)}
            if name == t_name:
                row.update({"sharpe_diff_T_minus_L": lw["diff"], "p_T_minus_L": lw["p_value"]})
            rows.append(row)
    return pd.DataFrame(rows)


def cost_sensitivity(s: Sample) -> pd.DataFrame:
    """Sharpe ratio of B and of B + headline weight of each static sleeve at 0x, 1x and 2x costs, with the
    implementation fee at 0, 50 and 100 bp a year (PLAN.md, "Costs")."""
    c = s.cfg
    w = c.headline_weight
    rows = []
    for mult in (0.0, 1.0, 2.0):
        rows.append({"variant": "B", "cost_mult": mult, "fee_bps": 0.0,
                     "sharpe": evaluate.sharpe(s.excess(s.baseline(mult)))})
        for k in KINDS:
            for mode in modes(s.inp):
                for fee in (0.0, 50.0, 100.0):
                    r = s.with_sleeve(f"{k}_static", w, mode, cost_mult=mult, fee_bps=fee)
                    rows.append({"variant": f"{k}_static|{w:.2f}|{mode}", "cost_mult": mult, "fee_bps": fee,
                                 "sharpe": evaluate.sharpe(s.excess(r))})
    return pd.DataFrame(rows)


def ucits_checks(s: Sample) -> pd.DataFrame:
    """Per sleeve: how often the index would break the 20% rule (and the 20/35 rule), the typical largest commodity
    exposure and gross notional, and the Sharpe ratio of B + headline weight of the sleeve."""
    c = s.cfg
    w = c.headline_weight
    mode = "hedged" if s.inp.is_pln else "usd"
    rows = []
    for name in ("L0", "L0_ucits", "L_static", "T_static", "M_static"):
        if name not in s.inp.sleeves:
            continue
        sl = s.inp.sleeves[name]
        conc = ucits.concentration(sl.weights.reindex(s.months).dropna(how="all"), s.inp.sectors, s.inp.ucits_groups)
        port = s.with_sleeve(name, w, mode)
        rows.append({"sleeve": name, "months": len(conc),
                     "share_of_months_in_breach_20": float(ucits.breaches(conc).mean()),
                     "share_of_months_in_breach_20_35": float(ucits.breaches(conc, with_exception=True).mean()),
                     "max_single_median": float(conc["max_single"].median()),
                     "max_sector_median": float(conc["max_sector"].median()),
                     "commodities_median": float(conc["commodities"].median()),
                     "gross_notional_median": float(conc["gross_notional"].median()),
                     "fund_gross_at_headline_weight": float(conc["gross_notional"].median() * w),
                     "portfolio_months": len(port),
                     "sharpe_B_plus_headline": evaluate.sharpe(s.excess(port))})
    return pd.DataFrame(rows)


def run_sample(inp: SampleInputs, cfg: Config) -> dict[str, object]:
    s = Sample(inp, cfg)
    out: dict[str, object] = {"months": (str(s.months[0]), str(s.months[-1]), len(s.months)),
                              "regimes": s.regime_table(), "crises": s.crisis_table(), "grid": grid(s),
                              "hypotheses": hypotheses(s), "spa": spa_over_grid(s),
                              "mix_sensitivity": mix_sensitivity(s), "costs": cost_sensitivity(s),
                              "ucits": ucits_checks(s), "pw_blocks": pw_blocks(s)}
    if inp.aqr is not None:
        out["aqr_check"] = aqr_check(s)
    premium = cfg.regime_premium_annual if inp.regime_premium is None else inp.regime_premium
    if premium:
        from .power import h1_power
        b_real = s.real(s.baseline())
        l_real = s.real(s.sleeve("L_static", "hedged" if inp.is_pln else "usd"))
        out["power"] = [h1_power(b_real, l_real, s.regime_mask(), p, cfg.headline_weight, seed=cfg.seed)
                        for p in (premium, premium / 2.0)]
    return out


# ------------------------------------------------------------------------------------------- registered checks

def aqr_check(s: Sample) -> dict[str, object]:
    """Correlation of L (unscaled L0 and the static L) with AQR's equal-weight commodity portfolio, both as monthly
    excess returns before costs, over the sample's months (PLAN.md, "Checks"; only correlations are published)."""
    if s.inp.aqr is None:
        return {}
    a = s.inp.aqr.reindex(s.months).dropna()
    out: dict[str, object] = {"source": "AQR Capital Management, LLC (Commodities for the Long Run, monthly)",
                              "months": len(a), "first": str(a.index[0]) if len(a) else None,
                              "last": str(a.index[-1]) if len(a) else None}
    for name in ("L0", "L_static"):
        g = s.inp.sleeves[name].gross.reindex(a.index)
        out[f"corr_{name}"] = float(g.corr(a))
    return out


def pw_blocks(s: Sample) -> pd.DataFrame:
    """Politis-White block lengths of the series behind the main tests (an addition after the first run, not
    pre-registered): they show whether the registered 3, 6 and 12 months bracket what the data suggest."""
    c = s.cfg
    w = c.headline_weight
    mode = "hedged" if s.inp.is_pln else "usd"
    b = s.baseline()
    bl, bt = s.with_sleeve("L_static", w, mode), s.with_sleeve("T_static", w, mode)
    series = {"H1: real(B+L) - real(B)": s.real(bl) - s.real(b),
              "H2: excess(B+T) - excess(B+L)": s.excess(bt) - s.excess(bl),
              "H3: (B+T) - B": bt - b,
              "B excess return": s.excess(b),
              "T sleeve": s.sleeve("T_static", mode)}
    return pd.DataFrame([{"series": k, **evaluate.optimal_block_length(v)} for k, v in series.items()])


def headline(s: Sample) -> pd.DataFrame:
    """The grid rows of the baseline and of every sleeve at the headline weight."""
    g = grid(s)
    return g[(g["weight"] == 0.0) | (g["weight"] == s.cfg.headline_weight)].reset_index(drop=True)


def sensitivities(inp: SampleInputs, cfg: Config, lagged: SampleInputs | None = None) -> dict[str, dict]:
    """The registered sensitivity runs: the US sample from 1983 (listed futures only), blocks of 3 and 12 months,
    and the sleeve's trades one session later."""
    out: dict[str, dict] = {}
    if pd.Period(inp.window[0], freq="M") < pd.Period(US_LISTED_FROM, freq="M"):
        alt = Sample(replace(inp, window=(US_LISTED_FROM, inp.window[1])), cfg)
        out["from_1983"] = {"months": (str(alt.months[0]), str(alt.months[-1]), len(alt.months)),
                            "hypotheses": hypotheses(alt), "headline": headline(alt)}
    for blk in SENSITIVITY_BLOCKS:
        alt = Sample(inp, cfg.with_(mean_block=blk, lw_block=blk))
        out[f"blocks_{blk}"] = {"hypotheses": hypotheses(alt), "spa": spa_over_grid(alt)}
    if lagged is not None:
        alt = Sample(lagged, cfg)
        out["trade_lag_1"] = {"months": (str(alt.months[0]), str(alt.months[-1]), len(alt.months)),
                              "hypotheses": hypotheses(alt), "headline": headline(alt)}
    return out


_MAIN = {"mean": "estimate", "diff": "estimate", "corr": "estimate"}


def sensitivity_summary(base: dict[str, dict], base_spa: dict, sens: dict[str, dict]) -> pd.DataFrame:
    """One row per hypothesis statistic: its estimate, interval and p-value in the main run and in each sensitivity
    run, side by side."""
    runs = {"main": {"hypotheses": base, "spa": base_spa}, **sens}
    rows = []
    for key in base:
        row = {"statistic": key}
        for run, res in runs.items():
            h = res["hypotheses"].get(key, {})
            est = next((h[f] for f in _MAIN if f in h), None)
            p = h.get("p_one_sided", h.get("p_holm", h.get("p_value")))
            row.update({f"{run}_estimate": est, f"{run}_ci_low": h.get("ci_low"), f"{run}_ci_high": h.get("ci_high"),
                        f"{run}_p": p})
        rows.append(row)
    row = {"statistic": "SPA (p_consistent)"}
    for run, res in runs.items():
        if "spa" in res:
            row[f"{run}_p"] = res["spa"]["p_consistent"]
    rows.append(row)
    return pd.DataFrame(rows)
