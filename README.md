# commodity-sleeve-pl

**Commodities in a Polish 60/40 portfolio: a pre-registered test.**

**Question.** Should a Polish 60/40 portfolio (WIG and Polish government bonds) hold commodities, in what form
(long-only, trend, or a mix), how much, and with or without a dollar hedge?

**Answer.** Yes: 10-20% in trend following, or a mix of trend and a long-only index, made a 60/40 portfolio
sturdier in every sample tested; a long-only index alone is insurance against inflation surprises, and a Polish
investor lowers tail losses by leaving its dollar exposure unhedged.

| w = 10%, static scaling | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| Sharpe: B / + long-only / + trend / + mix | 0.38 / 0.44 / 0.49 / 0.49 | 0.90 / 0.90 / 0.95 / 0.94 | 0.37 / 0.40 / 0.41 / 0.42 |
| Max drawdown: B / + trend | 30.0% / 26.3% | 19.6% / 16.4% | 46.5% / 41.1% |
| H1 long-only beats B in real terms in inflation regimes | +2.7 pp a year, p = 0.013 | +2.2 pp, p = 0.08 | +1.3 pp, p = 0.10 |
| H3 trend: smaller drawdown and CVaR than B | yes | yes | yes |
| H2 trend's Sharpe above long-only's | p = 0.06 | p = 0.29 | p = 0.86 |
| V3 long-only's gain rises with the inflation surprise | p = 0.0002 (exploratory) | p = 0.003 | p = 0.0004 |
| H4 unhedged dollar exposure: lower CVaR than hedged | | | yes |
| Sleeve's share of the portfolio's variance: long-only / trend | 1.9% / -0.1% | 5.3% / 1.1% | 3.3% / -0.1% |

B is the 60/40 baseline; "+ long-only" moves 10% of it into a fully collateralised long-only commodity futures
sleeve, "+ trend" into a trend-following sleeve, "+ mix" into half of each. Every result, the limitations and
"What this means for a portfolio manager" are in [DETAILS.md](DETAILS.md).

![Sharpe ratio and maximum drawdown against the sleeve weight](figures/fig1_weights.png)

![Real returns in each inflation regime](figures/fig2_regimes.png)

![Hedged against unhedged in Poland](figures/fig3_hedge_poland.png)

## How it was done

Three sleeves of 27 commodity futures (long-only L, 12-month trend T, and the mix M) are added to a 60/40
portfolio at weights of 0-20%, with static or EWMA volatility scaling, and in Poland hedged or unhedged against the
dollar. Six hypotheses (H1-H6) and their decision rules were fixed in [PLAN.md](PLAN.md) before any portfolio
result was computed; four more (V1-V4) in [PLAN_v2.md](PLAN_v2.md) before the out-of-sample data were scored. The
code refuses to compute results while a plan is a draft, and refuses to score the US holdout or the Polish sample a
second time.

| Date | Step | Commit |
|---|---|---|
| 2026-12-17 | PLAN.md registered | [79d0518](https://github.com/piotr-malysz/commodity-sleeve-pl/commit/79d0518) |
| 2026-12-17 to 19 | US research sample (1970-2009) run; registered checks and exploratory analyses added, each logged in PLAN.md | |
| 2026-12-19 | PLAN_v2.md registered | [50f9b06](https://github.com/piotr-malysz/commodity-sleeve-pl/commit/50f9b06) |
| 2026-12-19 | US holdout (2010-2026) and Polish sample (2002-2026) scored once with the code at this commit | [4f300e5](https://github.com/piotr-malysz/commodity-sleeve-pl/commit/4f300e5) |
| 2026-12-19 | Their results committed before they were read | [74337f3](https://github.com/piotr-malysz/commodity-sleeve-pl/commit/74337f3) |
| 2026-12-20 | Risk contribution, turnover and cost drag, listed in the plan but missed, computed for all three samples; no test changes | [b18e6f9](https://github.com/piotr-malysz/commodity-sleeve-pl/commit/b18e6f9) |

Statistics: Ledoit-Wolf tests of Sharpe differences, stationary bootstrap intervals, Hansen's SPA and Romano-Wolf
StepM over the grid of variants, Holm corrections, and a power check with a known regime premium. Changes made after
the plan was registered are listed in PLAN.md under "Added after the first run (not pre-registered)".

## Repository layout

```
README.md          question, answer, key results, figures
DETAILS.md         every result, UCITS, limitations, what this means for a portfolio manager
PLAN.md            research plan (registered 2026-12-17), references, log of later changes
PLAN_v2.md         second plan (registered 2026-12-19)
results/           every output, one folder per sample; see results/README.md
figures/           the three figures; the numbers behind them in figures/data/
sleeve/            the Python package
    config.py      every pre-registered parameter
    data.py        downloads (Sepp futures, FRED, NBP, Eurostat, GPW Benchmark, BondSpot, AQR) and SHA-256 manifest
    bonds.py       synthetic constant-maturity bonds from yields
    sleeves.py     L, T, M and the capped index L0_ucits; static and EWMA scaling
    currency.py    hedged and unhedged PLN returns
    costs.py       trading, roll, hedge and implementation costs
    portfolio.py   monthly rebalanced portfolios
    regimes.py     inflation regimes (Neville et al. rule) and crisis episodes
    evaluate.py    Sharpe, CVaR, drawdowns; Ledoit-Wolf, stationary bootstrap, SPA, block lengths
    power.py       power of the H1 test
    ucits.py       ESMA 20/35 diversification checks
    analysis.py    one sample: grid, H1-H6, SPA, registered sensitivity runs
    descriptive.py risk contribution, turnover and cost drag of every variant
    explore.py     analyses added after the first run; plan v2's V3 (inflation surprise) and V4 (StepM) reuse them
    v2.py          plan v2's V1 (blended slow and fast trend) and V2 (index roll drag)
    figures.py     the three figures
    guard.py       registration and score-once guards
    report.py      writes results/
    cli.py         the `sleeve` command
tests/             75 tests on synthetic data (look-ahead, currency identity, regimes, statistics, guards)
```

## Reproduce

```bash
pip install -r requirements-lock.txt && pip install -e . --no-deps
pytest -q
sleeve data                       # downloads every source into data/ and prints first and last dates
sleeve check-signal               # reproduces the trend result of commodity-momentum-analysis (0.94 and 0.77)
sleeve run --sample us_research   # the research sample; can be rerun at will
sleeve descriptive --sample us_research   # risk contribution, turnover and cost drag only
sleeve figures                    # the three figures
```

`sleeve run` and `sleeve descriptive` refuse to read `us_holdout` or `pl` again: both samples have been scored.
`--force` overrides this; any such run belongs in the PLAN.md log with its reason and is recorded in the sample's
marker file. The first TBSP download makes about
480 requests and takes about eight minutes; later runs read `data/`.

## Data and credits

- Generic commodity, S&P 500 and 10-year T-note futures: ArturSepp/TrendFollowingSystems (pinned commit,
  SHA-256 checked).
- FRED (US CPI and T-bill; Polish 10-year yield and 3-month rate), NBP (USD/PLN), Eurostat (Polish HICP).
- WIG: GPW Benchmark, the index administrator (total return, daily from April 1991).
- TBSP.Index: BondSpot archive (total return, month-end closes from December 2006).
- AQR Capital Management, LLC, "Commodities for the Long Run" equal-weight index: a correlation check only.

Every download is recorded with its SHA-256 in `data/manifest.json`. No source data are in this repository; the
`data/` folder is filled at run time. Yahoo Finance and Stooq were not used: Yahoo rate-limited automated requests
and Stooq requires a personal API key and a browser check.

## License

MIT. Not investment advice.
