# commodity-sleeve-pl

**Commodities in a Polish 60/40 portfolio.**

**Question.** Should a Polish 60/40 portfolio (WIG and Polish government bonds) hold commodities, in what form
(long-only, trend, or a mix), how much, and with or without a dollar hedge?

**Answer.** Probably, but the edge is small: 10-20% in trend following, or in a mix of trend and a long-only index. In
every sample tested trend cushioned a 60/40 portfolio about as well as the same weight in cash would have, and at a weight
of 10% it earned 0.4 to 1.1 percentage points a year more than cash. Only in the US before 2010 does that lead survive
every check. With trades one session later it shrinks by 0.04 to 0.06 of a point, and its 95% interval then includes zero
in the US since 2010 with all four bootstrap block lengths tried and in Poland with two of them. A long-only index alone is
insurance against inflation surprises, and a Polish investor lowers tail losses by leaving the dollar exposure unhedged.

| w = 10%, static scaling | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| Sharpe: B or + cash / + long-only / + trend / + mix | 0.38 / 0.44 / 0.49 / 0.49 | 0.90 / 0.90 / 0.95 / 0.94 | 0.37 / 0.40 / 0.41 / 0.42 |
| Max drawdown: B / + cash / + trend | 30.0% / 27.2% / 26.3% | 19.6% / 17.7% / 16.4% | 46.5% / 42.3% / 41.1% |
| Trend minus cash, return a year (95% interval) | +1.12 pp (0.77 to 1.49) | +0.44 pp (0.01 to 0.91) | +0.43 pp (0.06 to 0.80) |
| The same with trades one session later | +1.07 pp (0.72 to 1.45) | +0.39 pp (-0.06 to 0.87) | +0.37 pp (-0.01 to 0.75) |
| Trend minus cash, max drawdown (95% interval) | -0.9 pp (-4.6 to 0.6) | -1.3 pp (-2.2 to 0.8) | -1.2 pp (-3.3 to 0.9) |
| H1 long-only beats B in real terms in inflation regimes | +2.7 pp a year, p = 0.013 | +2.3 pp, p = 0.08 | +1.3 pp, p = 0.10 |
| H3 trend: smaller drawdown and CVaR than B / than B + long-only | yes / not significant | yes / not significant | yes / not significant |
| H3 as a whole | does not hold | does not hold | does not hold |
| H2 trend's Sharpe above long-only's | p = 0.06 | p = 0.29 | p = 0.86 |
| V3 long-only's gain rises with the inflation surprise | p = 0.0002 (exploratory) | p = 0.003 | p = 0.0004 |
| H4 unhedged dollar exposure: lower CVaR than hedged | | | yes |
| Sleeve's share of the portfolio's variance: long-only / trend | 1.9% / -0.1% | 5.3% / 1.1% | 3.3% / -0.1% |

B is the 60/40 baseline; "+ long-only" moves 10% of it into a fully collateralised long-only commodity futures
sleeve, "+ trend" into a trend-following sleeve, "+ mix" into half of each. "+ cash" is the fair benchmark for the falls:
less in stocks and bonds makes every fall smaller, whatever the money is put into. Every result, the limitations and
"What this means for a portfolio manager" are in [DETAILS.md](DETAILS.md).

![Sharpe ratio and maximum drawdown against the sleeve weight, with cash as the benchmark](figures/fig1_weights.png)

![Real returns in each inflation regime](figures/fig2_regimes.png)

![Hedged against unhedged in Poland](figures/fig3_hedge_poland.png)

## How it was done

Three sleeves of 27 commodity futures (long-only L, 12-month trend T, and the mix M) are added to a 60/40
portfolio at weights of 0-20%, with static or EWMA volatility scaling, and in Poland hedged or unhedged against the
dollar. Six hypotheses (H1-H6) and four follow-up tests (V1-V4) carry decision rules. The US holdout and the
Polish sample were each scored once, and once more on 25 December 2026, when missing returns in the source file had
been filled in ([Corrections](DETAILS.md#corrections)); no rule changed. The comparison with cash was added a day later, and
the one with later trades on 29 December, so both are descriptions and not hypotheses. The code refuses another score
without `--force`, and records it.

Statistics: Ledoit-Wolf tests of Sharpe differences, stationary bootstrap intervals, Hansen's SPA and Romano-Wolf
StepM over the grid of variants, Holm corrections, and a power check with a known regime premium.

## Repository layout

```
README.md          question, answer, key results, figures
DETAILS.md         every result, UCITS, limitations, what this means for a portfolio manager
results/           every output, one folder per sample; see results/README.md
figures/           the three figures; the numbers behind them in figures/data/
sleeve/            the Python package
    config.py      every parameter of the study
    data.py        downloads (Sepp futures, FRED, NBP, Eurostat, GPW Benchmark, BondSpot, AQR) and SHA-256 manifest
    roll_returns.csv  EIA settlements behind the returns of WTI and heating oil that the Sepp file lacks
    bonds.py       synthetic constant-maturity bonds from yields
    sleeves.py     L, T, M and the capped index L0_ucits; static and EWMA scaling
    currency.py    hedged and unhedged PLN returns
    costs.py       trading, roll, hedge and implementation costs
    portfolio.py   monthly rebalanced portfolios
    regimes.py     inflation regimes (Neville et al. rule) and crisis episodes
    evaluate.py    Sharpe, CVaR, drawdowns; Ledoit-Wolf, stationary bootstrap, SPA, block lengths
    power.py       power of the H1 test
    ucits.py       ESMA 20/35 diversification checks
    analysis.py    one sample: grid, H1-H6, SPA, sensitivity runs
    descriptive.py risk contribution, turnover and cost drag of every variant
    cash.py        each sleeve against the same weight in cash
    explore.py     further analyses; V3 (inflation surprise) and V4 (StepM) reuse them
    v2.py          V1 (blended slow and fast trend) and V2 (index roll drag)
    figures.py     the three figures
    guard.py       score-once guard
    report.py      writes results/
    cli.py         the `sleeve` command
tests/             82 tests on synthetic data (look-ahead, currency identity, regimes, statistics, guard)
```

## Reproduce

```bash
pip install -r requirements-lock.txt && pip install -e . --no-deps
pytest -q
sleeve data                       # downloads every source into data/ and prints first and last dates
sleeve check-signal               # trend benchmark of commodity-momentum-analysis before roll costs (0.94, 0.76)
sleeve run --sample us_research   # the research sample; can be rerun at will
sleeve descriptive --sample us_research   # risk contribution, turnover and cost drag only
sleeve cash --sample us_research  # each sleeve against the same weight in cash only
sleeve figures                    # the three figures
```

`sleeve run`, `sleeve descriptive` and `sleeve cash` refuse to read `us_holdout` or `pl` again: both samples have been
scored.
`--force` overrides this, and the run is recorded in the sample's marker file (`results/.scored_*`). The first
TBSP download makes about 480 requests and takes about eight minutes; later runs read `data/`.

## Data and credits

- Generic commodity, S&P 500 and 10-year T-note futures: ArturSepp/TrendFollowingSystems (pinned commit,
  SHA-256 checked). It has no return for WTI and heating oil on the day after a contract expires; that return is
  computed from the EIA's futures settlements (`sleeve/roll_returns.csv`).
  **The author [withdrew the futures file](https://github.com/ArturSepp/TrendFollowingSystems/blob/main/CHANGELOG.md) on
  5 December 2026** and now asks for licensed data. The pinned commit could still be downloaded on 2 January 2027 but
  may stop working; a copy with the same hash at `data/sepp_prices.csv` is used instead ([details](DETAILS.md#samples)).
- FRED (US CPI and T-bill; Polish 10-year yield and 3-month rate), NBP (USD/PLN), Eurostat (Polish HICP).
- WIG: GPW Benchmark, the index administrator (total return, daily from April 1991).
- TBSP.Index: BondSpot archive (total return, month-end closes from December 2006).
- AQR Capital Management, LLC, "Commodities for the Long Run" equal-weight index: a correlation check only.

Every download is recorded with its SHA-256 in `data/manifest.json`. Apart from the EIA settlements no source
data are in this repository; the `data/` folder is filled at run time. Yahoo Finance and Stooq were not used:
Yahoo rate-limited automated requests and Stooq requires a personal API key and a browser check.

## License

MIT. Not investment advice.
