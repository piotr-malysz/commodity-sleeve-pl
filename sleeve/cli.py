"""Command line: sleeve data | check-signal | regimes | run | descriptive | cash | figures."""

from __future__ import annotations

import argparse
import functools
import json
import math
from dataclasses import replace
from pathlib import Path

import pandas as pd

from . import analysis, cash, data, descriptive, explore, guard, regimes, report, ucits, v2
from .bonds import par_bond_monthly_return, tracking
from .config import DEFAULT, SAMPLES, TRADE_LAG_SESSIONS, US_BOND, US_EQUITY
from .sleeves import build_sleeves, reference_tsmom_daily, relag

RESULTS = Path("results")


@functools.lru_cache(maxsize=1)
def _sepp():
    prices = data.load_sepp()
    lvl, sectors = data.commodity_prices(prices)
    return prices, lvl, sectors


def cmd_data(args) -> None:
    prices, lvl, _ = _sepp()
    series = {"commodities": lvl, "us_equity": prices[US_EQUITY], "us_bond": prices[US_BOND]}
    for key in ("us_cpi", "us_tbill", "pl_10y", "pl_3m"):
        series[key] = data.load_fred(key)
    series["pl_hicp"] = data.load_hicp_pl()
    series["usdpln"] = data.load_usdpln()
    series["wig"] = data.load_wig()
    series["tbsp"] = data.load_tbsp()
    series["aqr_ew_excess"] = data.load_aqr()
    cov = data.coverage(series)
    with pd.option_context("display.max_rows", 200, "display.width", 140):
        print(cov.to_string(index=False))
    print(f"\nManifest: {data.MANIFEST}")


def cmd_check_signal(args) -> None:
    """Reproduces the daily trend benchmark of commodity-momentum-analysis before roll costs (0.94, holdout 0.76)."""
    _, lvl, sectors = _sepp()
    port, hold = reference_tsmom_daily(lvl, sectors)
    res = {}
    for name, part in (("research", port[port.index < hold]), ("holdout", port[port.index >= hold])):
        res[name] = {"start": str(part.index[0].date()), "end": str(part.index[-1].date()),
                     "sharpe": round(float(part.mean() / part.std() * math.sqrt(252)), 4)}
    res["expected"] = {"research": 0.94, "holdout": 0.76}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "check_signal.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


def us_inputs(cfg, sample: str) -> analysis.SampleInputs:
    prices, lvl, sectors = _sepp()
    cash = data.rate_to_cash_return(data.load_fred("us_tbill"))
    eq = data.monthly_returns(data.month_end_values(prices[US_EQUITY].dropna()))
    bd = data.monthly_returns(data.month_end_values(prices[US_BOND].dropna()))
    cpi, filled = data.fill_index_gaps(data.load_fred("us_cpi"))
    return analysis.SampleInputs(
        name=sample, equity=(eq + cash).dropna(), bond=(bd + cash).dropna(), cash=cash,
        inflation=data.inflation_monthly(cpi), inflation_yoy=regimes.yoy(cpi),
        sleeves=build_sleeves(lvl, sectors, cfg, groups := ucits.commodity_groups(lvl)), sectors=sectors,
        window=SAMPLES[sample], ucits_groups=groups, aqr=data.load_aqr(),
        extra={"price_index_months_interpolated": filled})


def pl_inputs(cfg, sample: str) -> analysis.SampleInputs:
    _, lvl, sectors = _sepp()
    equity = data.monthly_returns(data.month_end_values(data.load_wig()))
    bond = par_bond_monthly_return(data.load_fred("pl_10y"), cfg.bond_maturity)
    tb = data.monthly_returns(data.month_end_values(data.load_tbsp()))
    extra = {"bond_tracking_vs_tbsp": tracking(bond.loc[SAMPLES[sample][0]:SAMPLES[sample][1]], tb)}
    hicp, filled = data.fill_index_gaps(data.load_hicp_pl())
    extra["price_index_months_interpolated"] = filled
    fx = data.monthly_returns(data.month_end_values(data.load_usdpln()))
    return analysis.SampleInputs(
        name=sample, equity=equity, bond=bond, cash=data.rate_to_cash_return(data.load_fred("pl_3m")),
        inflation=data.inflation_monthly(hicp), inflation_yoy=regimes.yoy(hicp),
        sleeves=build_sleeves(lvl, sectors, cfg, groups := ucits.commodity_groups(lvl)), sectors=sectors,
        window=SAMPLES[sample], cash_usd=data.rate_to_cash_return(data.load_fred("us_tbill")), fx_return=fx,
        extra=extra, ucits_groups=groups, aqr=data.load_aqr())


def cmd_regimes(args) -> None:
    c = DEFAULT
    rule = (c.regime_threshold, c.regime_floor, c.regime_reset, c.regime_min_months)
    us = regimes.inflation_regimes(regimes.yoy(data.load_fred("us_cpi")), *rule)
    pl = regimes.inflation_regimes(regimes.yoy(data.load_hicp_pl()), *rule)
    table = pd.concat({"US": us, "PL": pl}, names=["country", "n"]).reset_index(level=0)
    RESULTS.mkdir(exist_ok=True)
    table.to_csv(RESULTS / "regimes.csv", index=False)
    print(table.to_string(index=False))


def _inputs(cfg, sample: str) -> analysis.SampleInputs:
    return us_inputs(cfg, sample) if sample.startswith("us") else pl_inputs(cfg, sample)


def _later(inp: analysis.SampleInputs) -> analysis.SampleInputs:
    """The same inputs with the sleeves' trades one session later."""
    _, lvl, _ = _sepp()
    return replace(inp, sleeves=relag(inp.sleeves, lvl, TRADE_LAG_SESSIONS))


def cmd_run(args) -> None:
    guard.require_unscored(args.sample, args.force)
    cfg = DEFAULT
    inp = _inputs(cfg, args.sample)
    inp.regime_premium = args.regime_premium
    out = analysis.run_sample(inp, cfg)
    out.update(inp.extra)
    folder = RESULTS / args.sample
    for p in report.write_sample(out, folder):
        print(p)
    _, lvl, _ = _sepp()
    s, lagged = analysis.Sample(inp, cfg), _later(inp)
    for p in report.write_sample({"descriptive": descriptive.table(s, lvl),
                                  **cash.run(s, analysis.Sample(lagged, cfg))}, folder):
        print(p)
    sens = analysis.sensitivities(inp, cfg, lagged)
    for name, res in sens.items():
        for p in report.write_sample(res, folder / "sensitivity" / name):
            print(p)
    summary = analysis.sensitivity_summary(out["hypotheses"], out["spa"], sens)
    for p in report.write_sample({"summary": summary}, folder / "sensitivity"):
        print(p)
    for p in report.write_sample(explore.run(inp, cfg, lvl), folder / "exploratory"):
        print(p)
    for p in report.write_sample(v2.run(inp, cfg, lvl), folder / "v2"):
        print(p)
    guard.mark_scored(args.sample)


def cmd_descriptive(args) -> None:
    """Risk contribution, turnover and cost drag (sleeve/descriptive.py) for a sample already run, with a check that
    the recomputed portfolios match its grid.csv; no test is run. A scored sample needs --force, and the rerun is
    recorded in its marker."""
    folder = RESULTS / args.sample
    if not (folder / "grid.csv").exists():
        raise SystemExit(f"run the sample first: {folder / 'grid.csv'} not found")
    guard.require_unscored(args.sample, args.force)
    cfg = DEFAULT
    s = analysis.Sample(_inputs(cfg, args.sample), cfg)
    _, lvl, _ = _sepp()
    out = {"descriptive": descriptive.table(s, lvl),
           "descriptive_check": descriptive.check_against_grid(s, pd.read_csv(folder / "grid.csv"))}
    for p in report.write_sample(out, folder):
        print(p)
    print(json.dumps(out["descriptive_check"], indent=2))
    guard.note_rerun(args.sample, "descriptive measures")


def cmd_cash(args) -> None:
    """Each sleeve against the same weight in cash (sleeve/cash.py), for a sample already run. A scored sample needs
    --force, and the rerun is recorded in its marker."""
    folder = RESULTS / args.sample
    if not (folder / "grid.csv").exists():
        raise SystemExit(f"run the sample first: {folder / 'grid.csv'} not found")
    guard.require_unscored(args.sample, args.force)
    inp = _inputs(DEFAULT, args.sample)
    for p in report.write_sample(cash.run(analysis.Sample(inp, DEFAULT), analysis.Sample(_later(inp), DEFAULT)), folder):
        print(p)
    guard.note_rerun(args.sample, "comparison with cash")


LABELS = {"us_research": "US 1970-2009", "us_holdout": "US 2010-2026", "pl": "Poland 2002-2026"}


def cmd_figures(args) -> None:
    """The three README figures, from the scored results (grid.csv, cash.csv) and, for the regime and currency figures,
    the same inputs as the scored runs; no test is run."""
    from . import figures
    missing = [k for k in LABELS if not all((RESULTS / k / f).exists() for f in ("grid.csv", "cash.csv"))]
    if missing:
        raise SystemExit(f"score these samples first: {', '.join(missing)}")
    cfg = DEFAULT
    grids = {LABELS[k]: pd.concat([pd.read_csv(RESULTS / k / "grid.csv"),
                                   pd.read_csv(RESULTS / k / "cash.csv").query("sleeve == 'cash'")]) for k in LABELS}
    modes = {LABELS[k]: ("hedged" if k == "pl" else "usd") for k in LABELS}
    samples = {LABELS["us_research"]: analysis.Sample(us_inputs(cfg, "us_research"), cfg),
               LABELS["us_holdout"]: analysis.Sample(us_inputs(cfg, "us_holdout"), cfg),
               LABELS["pl"]: analysis.Sample(pl_inputs(cfg, "pl"), cfg)}
    for p in figures.write_all(grids, modes, samples, samples[LABELS["pl"]], Path("figures")):
        print(p)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="sleeve", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("data", help="download the public sources and print their first and last dates")
    p.set_defaults(fn=cmd_data)
    p = sub.add_parser("check-signal", help="reproduce the trend benchmark of commodity-momentum-analysis")
    p.set_defaults(fn=cmd_check_signal)
    p = sub.add_parser("regimes", help="list the inflation regimes")
    p.set_defaults(fn=cmd_regimes)
    p = sub.add_parser("run", help="score one sample")
    p.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    p.add_argument("--regime-premium", type=float, default=None,
                   help="sleeve-minus-baseline real return in regimes, a year, for the power check "
                        "(default: the config value from Neville et al.)")
    p.add_argument("--force", action="store_true", help="rescore a score-once sample")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("descriptive", help="risk contribution, turnover and cost drag of a sample already run")
    p.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    p.add_argument("--force", action="store_true", help="read a score-once sample again")
    p.set_defaults(fn=cmd_descriptive)
    p = sub.add_parser("cash", help="each sleeve against the same weight in cash, for a sample already run")
    p.add_argument("--sample", choices=sorted(SAMPLES), required=True)
    p.add_argument("--force", action="store_true", help="read a score-once sample again")
    p.set_defaults(fn=cmd_cash)
    p = sub.add_parser("figures", help="draw the three README figures from the scored samples")
    p.set_defaults(fn=cmd_figures)
    args = ap.parse_args(argv)
    try:
        args.fn(args)
    except guard.AlreadyScored as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
