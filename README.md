# Commodities in a PLN multi-asset portfolio

**Question.** Should a Polish 60/40 portfolio (WIG and Polish government bonds) hold commodities, in what form
(long-only, trend, or a mix), how much, and with or without a dollar hedge?

**Answer.** Not known yet. The research plan in [PLAN.md](PLAN.md) was registered on 2026-12-17, before any
portfolio result was computed; the results will be reported against it, and anything added later is marked as not
pre-registered.

## Status

- [x] Research plan (draft)
- [x] Package: data loaders, synthetic bonds, sleeves, currency, costs, portfolios, regimes, statistics (Ledoit-Wolf,
      stationary bootstrap, SPA), UCITS checks, power check, cost sensitivity, run guards
- [x] Tests on synthetic data (look-ahead, currency identity, constant prices, regimes, crises, statistics, guards)
- [x] Check: the trend signal reproduces commodity-momentum-analysis (0.94 and 0.77, `results/check_signal.json`)
- [x] Regime rule aligned with Neville et al. (2021) and checked against their eight US regimes
- [x] UCITS rules from ESMA/2014/937 (20% per commodity after leverage, correlated sub-categories merged) and a
      20%-capped index variant
- [x] Power check with a known premium (Neville et al.: commodities +14% against 60/40 -6% in US regimes)
- [x] Baseline mix: 60/40 as the headline, 40/60 added as a sensitivity (`mix_sensitivity.csv`)
- [x] Data sources and terms: WIG from GPW Benchmark, TBSP.Index from BondSpot, AQR credited; no source data
      committed
- [x] Registered checks, part of every run: the AQR cross-check, the US sample from 1983, blocks of 3 and 12 months,
      trades one session later (`sensitivity/summary.csv`)
- [x] Plan registered (2026-12-17)
- [x] US research sample, first run 2026-12-17, checks 2026-12-19 (`results/us_research/`)
- [x] Analyses added after the first run, not pre-registered (`exploratory/`): H1 by episode, other inflation
      measures, correlation by decade, Romano-Wolf StepM, rebalancing return
- [x] [PLAN_v2.md](PLAN_v2.md) (turning points, index roll cost) registered on 2026-12-19, before the holdout is
      scored
- [ ] Plan v2 on the US research sample
- [ ] US holdout (scored once)
- [ ] Polish sample (scored once)
- [ ] Figures, DETAILS.md, "What this means for a portfolio manager"

## Quick start

```bash
pip install -e ".[dev]"
pytest -q
sleeve data                       # downloads every source into data/ and prints first and last dates
sleeve check-signal               # reproduces the earlier trend result
sleeve run --sample us_research   # runs only once PLAN.md is registered
```

WIG comes from GPW Benchmark, the index administrator (total return: prices, dividends and subscription rights;
daily from 16 April 1991). TBSP.Index comes from the BondSpot archive (total return; month-end closes from December
2006). The first TBSP download makes about 480 requests and takes about eight minutes; later runs read `data/`.
Yahoo Finance and Stooq are not used: Yahoo refuses requests from the build environment (HTTP 429) and Stooq needs a
personal API key and a browser check.

## Data

Generic commodity, S&P 500 and 10-year T-note futures (ArturSepp/TrendFollowingSystems, pinned commit, SHA-256
checked), FRED (US CPI and T-bill; Polish 10-year yield and 3-month rate), NBP (USD/PLN), Eurostat (Polish HICP),
GPW Benchmark (WIG), BondSpot (TBSP.Index). Every download is recorded with its SHA-256 in `data/manifest.json`. Nothing is
redistributed.

Not investment advice.

## License

MIT
