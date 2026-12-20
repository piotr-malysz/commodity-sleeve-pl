# Commodities in a PLN multi-asset portfolio: research plan

**Registered on 2026-12-17.** Written before any portfolio was built; the draft of 2026-12-13 was completed by
closing the open decisions listed at the end. Up to registration the only data looked at were the first and last
dates of each series, the checks listed under "Data checks before registration" and the reproduction of an earlier,
published trend result. The commit that removed the bold draft marker from the start of this paragraph is the
registration: from it on, the questions, samples, portfolios, hypotheses, tests and decision rules here are fixed.
Anything added after the first run will be listed at the end under "Added after the first run (not
pre-registered)".

## Question

A Polish multi-asset fund holds Polish equities (WIG) and Polish government bonds in PLN. Should it add commodities,
in what form, how much, and should it hedge the dollar?

1. Does a commodity sleeve improve the risk-adjusted return of a 60/40 portfolio, and its real return when inflation
   surges?
2. Which form works better: long-only, trend (time-series momentum), or a mix of the two?
3. Hedged or unhedged: should the sleeve's dollar exposure be hedged into PLN?
4. Can the answer be held by a UCITS fund, which can reach commodities only through a diversified index?

## What is already known

Commodities as an asset class:
- Gorton and Rouwenhorst (2006), Financial Analysts Journal 62(2), 47-68: an equal-weighted, fully collateralised
  commodity futures index 1959-2004 earned about the equity premium, was negatively correlated with stocks and bonds,
  and was positively correlated with inflation, unexpected inflation and changes in expected inflation.
- Bhardwaj, Gorton and Rouwenhorst (2015), NBER WP 21243: the 2006 findings hold out of sample; the rise in commodity
  correlations during the financial crisis was temporary.
- Levine, Ooi, Richardson and Sasseville (2018), Financial Analysts Journal 74(2), 55-68: futures from 1877; returns
  vary with the business cycle, inflation episodes and backwardation; commodities add value to stock-bond portfolios.
  AQR publishes the index-level data, which serve as a cross-check here.

Inflation regimes:
- Neville, Draaisma, Funnell, Harvey and Van Hemert (2021), Journal of Portfolio Management 47(8), 8-37: 1926-2021
  in the US, UK and Japan. Unexpected inflation hurts stocks and bonds, local inflation most; commodities earn
  positive real returns in inflation surges, with wide dispersion across commodities; among active strategies trend
  following protects most reliably. A regime is a period in which year-on-year headline inflation accelerates and
  reaches 5% or more; the US has eight since 1926.

Trend and volatility scaling:
- Moskowitz, Ooi and Pedersen (2012), Journal of Financial Economics 104(2), 228-250; Hurst, Ooi and Pedersen
  (2017), Journal of Portfolio Management 44(1), 15-29.
- Kim, Tse and Wald (2016), Journal of Financial Markets 30, 103-124: much of time-series momentum's alpha comes from
  volatility scaling. Huang, Li, Wang and Zhou (2020), Journal of Financial Economics 135(3), 774-794: the strategy
  performs about like one based on the historical mean. Both are benchmarks here, not only references.
- Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert (2018), Journal of Portfolio Management 45(1), 14-33:
  for commodities, volatility targeting barely changes the Sharpe ratio but makes extreme returns rarer.
- Baltas and Kosowski, "Demystifying time-series momentum strategies", in Market Momentum: Theory and Practice
  (Wiley, 2020): post-2008 weakness of time-series momentum tied to higher pairwise correlations.

Polish studies (all in sample, none uses investable futures with costs, a holdout or the currency decision):
- Kurach (2012), Financial Internet Quarterly e-Finanse 8(3), 26-36: commodities are moderately correlated with
  equities, and less so in PLN than in USD.
- Potrykus (2016), Finanse 1(9), 257-275 (monthly, 2000-01 to 2015-04): World Bank spot prices of 29
  commodities with WIG; in-sample mean-variance portfolios are dominated by commodities. Spot prices are not
  investable, and in-sample optimisation overstates the case; this project uses futures, costs and a holdout.
- Pruchnicka-Grabias (2022), chapter 7 of Finanse osobiste, PAN, 107-119 (weekly, 2005-01-31 to 2021-11-28): copper
  futures lower the risk of a WIG20TR portfolio, with higher returns only in copper uptrends.
- Dittmann (2023), Annales UMCS sectio H 57(2), 27-50: commodity funds were the fund type suitable for protecting the
  real value of capital in Poland from May 2021 to May 2022.

Own earlier work this plan builds on:
- commodity-momentum-analysis: 12-month time-series momentum on 27 commodities, net Sharpe 0.94 (1990-2021) and 0.77
  (2021-2026) at the assumed costs, without roll costs; a rough roll-cost charge lowers them by 0.03-0.07.
- commodity-vol-targeting: for sizing a trend book, a slow estimator (EWMA half-life 42-63 days) beats GARCH-family
  forecasts; for long-only commodities, no volatility forecast beat static sizing (net Sharpe 0.31 against
  0.25-0.29), and a downside-volatility variant added after the first results reached 0.34.

**What this adds:** the decision of a PLN investor, made with investable futures, full costs (trading, roll, hedge,
implementation), a pre-registered holdout, inflation regimes with a power check, the hedge choice, and the UCITS
constraint.

## Information timing

- Decisions are taken at the last common trading day of each month and applied from the next session.
- Trend signals and volatility estimates use data up to the decision day only.
- Inflation is used to deflate returns and to label regimes for evaluation, never as an input to a decision, so
  publication lags do not matter.
- Closing times differ (Warsaw 17:00 CET; US settlements in the afternoon ET; the NBP fixing around midday Warsaw
  time). At a monthly horizon this matters little; a sensitivity run moves the sleeve's trades one session later.

## Data

| source | content | access | handling |
|---|---|---|---|
| ArturSepp/TrendFollowingSystems, commit 6d886c6aa755ab28354ff99d95e2ed6f3ba872b6, file tf_system_data_prices.csv (sha256 454c0292dea4d817...) | back-adjusted generic futures, daily to 2026-07-10: 27-33 commodities; ES1 (S&P 500) and TY1 (10-year T-note) from 1962 | free, GitHub | downloaded at run time, not redistributed; the same file as commodity-momentum-analysis |
| GPW Benchmark, chart service of gpwbenchmark.pl, ISIN PL9999999995 | WIG, daily closes from 1991-04-16 (base 1000); a total return index: prices, dividends and subscription rights (index card) | free, no key; the site's legal notice is a disclaimer only; using GPW indices in business, including as a fund's benchmark, needs an agreement with GPW Benchmark (GPW price list, fee code 146) | downloaded at run time in five-year requests; not redistributed |
| BondSpot, TBSP.Index archive (bondspot.pl/tbsp_index_archiwum) | TBSP.Index, fixed-rate Polish treasury bonds, total return (prices, accrued interest, coupons), month-end closes from 2006-12-29 (base 1000) | free, no key; delayed data are free to receive, but redistributing them, website data included, needs a licence (BondSpot market data policy, §2 and §6); the legal notice is a disclaimer only | the close of the last session listed for each month, read from its day page (about 480 requests, cached); not redistributed |
| FRED / OECD | Poland 10-year yield IRLTLT01PLM156N (2001-01 to 2026-10 at the check); Poland 3-month interbank rate IR3TIB01PLM156N (1991-06 to 2026-10) | free | downloaded at run time |
| FRED | US CPI, headline, not seasonally adjusted (CPIAUCNS, from 1913); 3-month T-bill (TB3MS, from 1934) | public domain | downloaded at run time |
| NBP API (api.nbp.pl) | USD/PLN mid fixing, table A, from 2002-01-02 (earlier dates return no data) | free, no key | downloaded at run time, in 90-day requests |
| Eurostat, dataset prc_hicp_minr (HICP, ECOICOP ver. 2), geo PL, coicop18 TOTAL, unit I25 | Polish inflation, monthly index, 1996-01 to 2026-10 at the check | free | downloaded at run time; the older dataset prc_hicp_midx ends in 2025-12, and the OECD CPI for Poland on FRED (CPALTT01PLM659N) in 2025-03 |
| AQR data library, "Commodities for the Long Run: Index Level Data, Monthly" (updated data of Levine et al. 2018) | equal-weight long-only commodity futures index, monthly, from 1877 | free download; AQR asks users to credit "AQR Capital Management, LLC"; the site's terms of use forbid copying, distributing or publishing its information without AQR's written consent | cross-check only: downloaded at run time and not committed; only the correlation with L is reported, no AQR series or chart; credited to AQR Capital Management, LLC |

Notes:
- ES1 and TY1 start in 1962, before the S&P 500 and 10-year note futures were listed (1982); the pre-listing history
  is a proxy built by the file's author. The US sample therefore also runs from 1983 as a sensitivity.
- Polish bond returns: a synthetic constant-maturity 10-year par bond with annual coupons, bought at par at last
  month's yield and repriced at this month's yield (dirty price), checked against TBSP where both exist (from 2007).
- The OECD yields and interbank rates on FRED are monthly averages, not month-end values, so the synthetic bond and
  the PLN cash return are smoothed approximations; TBSP is the check on the bond.
- Use of the data: data/ is in .gitignore, so no source series is committed or published; the repository publishes
  only statistics computed from them. A fund that used WIG or TBSP.Index as its benchmark, or built a product on
  them, would need an agreement with GPW Benchmark, the administrator of both under the Benchmarks Regulation.

## Samples

| sample | period | role |
|---|---|---|
| US research | 1970-01 to 2009-12 | design and all hypothesis tests on the US baseline |
| US holdout | 2010-01 to 2026-06 | touched once, after the research results are written down |
| Poland | 2002-02 to 2026-06 | the PLN decision (H4) and a one-off confirmation of H1-H3; the first FX return needs the January 2002 fixing |

The Polish sample overlaps the US research window in 2002-2009: the commodity sleeves are the same series in both, so
only its 2010-2026 part is new for the sleeves. The sleeve designs come from earlier repos that saw data to 2026, so
the holdout is clean for the portfolio questions (weights, form, currency, regimes), not for the signals themselves.
Prior knowledge to declare: the US inflation regimes (public in Neville et al. and recomputed from CPI on
2026-12-17), and a review of commodity-momentum-analysis on 2026-12-13 that computed daily trend Sharpe ratios
on the same futures for 1978-1990 (1.27) and 1990-2026 (0.94 and 0.77), and those of a 1/3/12-month blend and a
trend-Donchian mix. No stock, bond, currency or inflation series entered that review.

## Portfolios

- **Baseline B:** 60% equities and 40% bonds, rebalanced monthly. US: ES1 and TY1 excess returns plus the T-bill
  rate. Poland: WIG and the synthetic bond. Sensitivity: 40/60, for B and for B + headline weight of each static
  sleeve, with the H2 comparison repeated (results/<sample>/mix_sensitivity.csv).
- **Sleeve S at weight w:** (1 - w) B + w S, with w in {0, 5, 10, 15, 20}%, funded pro rata from both legs.
- **Sleeves:**

| id | sleeve | construction |
|---|---|---|
| L | long-only | equal notional weight across the commodities with at least 24 months of history, rebalanced monthly |
| T | trend | sign of the 252-day change per market, equal risk per market (EWMA span 100, as in commodity-momentum-analysis), rebalanced monthly |
| M | mix | 50% L and 50% T |
| L0 | investable index | L fully collateralised and unscaled: the form a UCITS index would take |

  L, T and M are scaled to 10% annual ex-ante volatility with the expanding-window volatility of the unscaled sleeve
  (static scaling), so that a weight w means the same risk budget for each. **Variant (H5):** scaling with an EWMA
  of 63-day half-life.
- **Currency (Poland only).** Futures returns in the file are USD excess returns.
  - **H, hedged** (PLN collateral): r = r_cash,PLN + r_excess.
  - **U, unhedged** (USD collateral, like holding a USD commodity ETC): r = (1 + r_cash,USD + r_excess)(1 + r_USDPLN) - 1.
  - By construction H - U = (r_cash,PLN - r_cash,USD) - r_USDPLN (1 + r_cash,USD + r_excess): the forward carry
    minus the currency return on the whole USD position. Covered-interest-parity deviations are ignored.
- **Rates as cash returns:** the monthly cash return of month m is (1 + y/100)^(1/12) - 1, with y the rate of month
  m - 1 (known when the month starts).

## Costs

All are assumptions, reported at 0x, 1x and 2x. A trade made at a decision date is charged in the first month it
is held. Turnover is measured against the weights after a month of drift.
- futures trading: round trips of 6 bp (energy, metals), 8 bp (grains, livestock), 10 bp (softs), charged on all
  turnover, scaling changes included;
- rolls: one round trip per roll at those rates; 12 rolls a year for energy, 6 for metals and livestock, 5 for grains
  and softs (0.5x as a sensitivity, for calendar-spread execution);
- FX hedge: monthly forward roll at the interest differential plus 2 bp;
- implementation fee for an index or swap wrapper: 0, 50 and 100 bp a year on the sleeve;
- baseline rebalancing: 10 bp on WIG and 5 bp on bonds per unit traded.

## Regimes and crises

- **Inflation regimes**, after Neville et al. (2021), who define a regime as a period in which year-on-year headline
  inflation accelerates and reaches 5% or more, ending at its peak; a new regime needs inflation to have fallen below
  half of the earlier peak; regimes shorter than six months are dropped. Troughs and peaks are found ex post on the
  full series; the labels only select months for evaluation. US: CPI (CPIAUCNS). Poland: HICP. The regimes found are
  listed in results/regimes.csv before any portfolio return is computed. Operational rule (`regimes.py`):
  - runs of months with inflation at or above 5% are merged unless inflation falls below half of the earlier run's
    peak in between;
  - the peak, which ends the regime, is the month of highest inflation in the merged run;
  - the start is the later of (a) the month after the trough, the lowest month between the previous regime's peak
    (or the start of the series) and the first month of the run, the latest if tied, and (b) the month after
    inflation was last below 2% in that stretch, if it was;
  - regime months run from the start to the peak, inclusive; regimes shorter than six months are dropped.
  - Check (2026-12-17, US CPI only): the rule reproduces the eight US regimes of Neville et al. (Exhibit 1), five
    to the month and three within one month (1966-02 to 1969-12 against 1970-01; 1977-01 against 1977-02;
    1987-02 to 1990-10 against 1990-11). It also finds 1916-01 to 1920-06 (before their sample) and 2021-03 to
    2022-06 (after it). The US research window therefore holds four regimes (1972-07 to 1974-12, 1977-01 to
    1980-03, 1987-02 to 1990-10, 2007-09 to 2008-07; 125 months) and the holdout one (16 months). The Polish
    regimes have not been computed.
- **Crises:** every episode in which the baseline falls more than 10% from a peak, found by rule and not by hand;
  crisis months run from the month after the peak to the trough.

## Hypotheses

Each headline test uses one pre-specified variant: w = 10%, static scaling, 1x costs, hedged in Poland.

- **H1 (inflation hedge).** In inflation-regime months, B + 10% L earns a higher mean real return than B (US
  research sample). Test: mean monthly difference, 95% interval from a stationary bootstrap (mean block 6 months).
- **H2 (form).** B + 10% T has a higher Sharpe ratio than B + 10% L (US research sample). Test: Ledoit and Wolf
  (2008) studentised block bootstrap of the Sharpe difference.
- **H3 (crisis protection).** B + 10% T has a smaller maximum drawdown and a smaller monthly CVaR(5%) than B and than
  B + 10% L, and T's correlation with B in B's worst 10% of months is negative. Test: bootstrap intervals of the
  differences.
- **H4 (currency).** For the Polish baseline, B + 10% L unhedged has a lower CVaR(5%) than B + 10% L hedged, because
  PLN tends to weaken when WIG falls. L is tested because an index is the form a UCITS fund would hold; T and M are
  reported. Test: bootstrap interval of the CVaR difference; also reported: the correlation of USD/PLN with WIG in
  WIG's worst 10% of months.
- **H5 (volatility scaling).** For S = L and S = T separately (Holm correction across the two), EWMA scaling of the
  sleeve does not raise the Sharpe ratio of B + 10% S significantly, but lowers the sleeve's worst month and its
  share of months beyond 3 sigma.
- **H6 (costs).** The Sharpe difference of H2 keeps its sign at 2x costs with the 100 bp implementation fee; its
  Ledoit-Wolf p-value is reported.
- **CVaR(5%)** is a loss: minus the mean of the worst 5% of monthly returns. "Lower" means a smaller loss.
- **Reported without a threshold:** Sharpe, CVaR and drawdown across the whole grid (3 sleeves x 4 weights x 2
  scalings, and x 2 currencies in Poland); risk contribution of the sleeve; turnover and cost drag; real return in
  each regime and each crisis separately; the UCITS checks below.
- **Search over the grid:** any claim that "some variant beats B" is tested with Hansen's (2005) SPA test, on monthly
  return differences of each variant scaled to B's expanding-window volatility.

Prior expectation: from the literature and the earlier repos, L should help in inflation regimes and little
otherwise, and T should do better on Sharpe and in crises; the sign of H4 is open. A null result is reported as a
result.

## Power

The US research sample holds four inflation regimes (125 months), the holdout one, and Poland probably one or two.
Before H1 is read, its test is run on data that hold a known effect: the sample's own difference between B + 10% L
and B in regime months is centred on zero, a known premium is added, and the months are resampled with their
labels (200 simulations). The premium is the gap that Neville et al. (2021, Exhibit 2) report for the US regimes
between commodities (+14% a year, real) and the 60/40 portfolio (-6%), so 20 points a year for the sleeve, which is
2 points a year for the portfolio at w = 10%; the check is repeated at half of it. The share of simulations in which
H1's test rejects is reported beside the result. Their commodity basket is equal-weighted, rebalanced monthly and
fully collateralised, as L0 is here.

## UCITS constraints

A UCITS cannot hold commodity futures; it can reach commodities through derivatives on a financial index. ESMA's
guidelines on ETFs and other UCITS issues (ESMA/2014/937, section XIII) set the rules used here:
- para 50: no component may have an impact on the index return above 20%, or 35% for one component; for a leveraged
  index the impact is measured after leverage. The 35% exception is for exceptional market conditions that the
  prospectus must disclose (para 49), so 20% is the headline limit and 20/35 is reported beside it;
- para 51: the index must consist of different commodities. Sub-categories of one commodity (different regions or
  markets, or products of the same primary product by an industrial process; ESMA's example is WTI, Brent, gasoline
  and heating oil) count as one commodity unless they are not highly correlated, which holds when at least 75% of
  the 250-day rolling correlations of daily returns over five years are below 0.8. The ESMA Q&A (7k) allows a proxy
  for up to three of the five years; no proxy is used here, and a pair without five years of joint history counts
  as one commodity.

Candidate sub-categories tested pairwise at every decision date: oil (WTI, Brent, heating oil, gasoil), wheat (three
contracts), soybean complex (beans, meal, oil), sugar (two), cocoa (two), cattle (live, feeder). For L0, L0_ucits,
L, T and M the code reports month by month: the largest and second-largest commodity exposure per unit of capital
(after leverage), the largest sector share, the number of commodities, gross notional of the sleeve and of the fund,
and the share of months in breach of 20% and of 20/35. L0_ucits is L0 with every commodity capped at 20% (members
of a group scaled together); B + 10% L0_ucits is reported beside B + 10% L0. Check (2026-12-17, structure only): a
compliant L0_ucits exists in every month from 1970 to 2026; the uncapped L0 breaks 20% in 15% of those months,
mostly early, when few commodities trade. ESMA's technical advice of 2025 on the eligible-assets review would apply
a look-through to financial indices and allow derivatives on indices of ineligible assets within a 10% limit; it is
not in force and not modelled.

This is a modelling constraint, not legal advice.

## Evaluation

- Monthly returns; Sharpe ratio on excess returns over local cash (T-bill, PLN 3-month rate), annualised by sqrt(12).
- Real returns deflated by local CPI or HICP.
- CVaR(5%), maximum drawdown, conditional correlation in the baseline's worst 10% of months, risk contribution.
- Intervals: stationary bootstrap (Politis and Romano 1994), mean block 6 months (3 and 12 as sensitivity).
- Sharpe differences: Ledoit and Wolf (2008), studentised circular block bootstrap with block length 6 months; the
  standard error of the original sample uses a Bartlett HAC estimator.
- The US holdout and the Polish sample are scored once, with the code frozen at a tagged commit.

## Code guards

- `sleeve run` reads the first paragraph of this file and stops while it starts with `**DRAFT`.
- Scoring the US holdout or the Polish sample writes `results/.scored_<sample>` with the commit hash and time; a
  second run stops unless `--force` is given, and a forced rerun is listed under "Added after the first run".

## Checks

- The trend signal reproduces commodity-momentum-analysis: net Sharpe 0.94 for 1990-2021 at 1x costs, with its
  daily implementation and without roll costs. Done 2026-12-16 (`sleeve check-signal`, results/check_signal.json):
  0.9426 for 1991-03-26 to 2021-01-29 and 0.7663 for 2021-02-01 to 2026-07-10, against 0.94 and 0.77 published.
- Pipeline smoke test on the real data (2026-12-16), printing date ranges only: sleeves are held from 1961-07 (T),
  1962-07 (L) and 1963-07 (M); the US research sample has 480 common months (1970-01 to 2009-12) and the US holdout
  197 (2010-01 to 2026-06).
- L tracks the AQR equal-weight index over the overlap (correlation reported; a large gap is explained before any
  test).
- The synthetic Polish bond tracks TBSP where both exist (correlation and tracking error reported).
- Currency identity: H - U equals the carry minus the USD/PLN return to machine precision on synthetic data.
- No look-ahead: changing data after month t leaves all weights up to t unchanged (a unit test).
- A constant-price commodity panel gives a sleeve return equal to cash minus costs.
- The ES1/TY1 proxy history: results from 1983 are reported beside those from 1970.

## Repository layout

```
sleeve/
    config.py      every pre-registered parameter in one place
    data.py        Sepp file, FRED, NBP, Eurostat downloads; GPW Benchmark (WIG), BondSpot (TBSP); SHA-256 manifest
    bonds.py       synthetic constant-maturity bond returns from yields; TBSP check
    sleeves.py     L, T, M, L0; static and EWMA scaling; reference daily trend (commodity-momentum-analysis)
    currency.py    hedged and unhedged conversion, forward carry
    costs.py       trading, roll, hedge and implementation costs
    portfolio.py   baseline and sleeve combinations, monthly rebalancing
    regimes.py     inflation regimes (Neville et al. rule), crisis episodes
    evaluate.py    Ledoit-Wolf, stationary bootstrap, SPA, CVaR, drawdowns, risk contributions
    ucits.py       index diversification and exposure checks
    power.py       synthetic regime premium
    analysis.py    one sample: grid, hypotheses H1-H6, SPA
    guard.py       registration and score-once guards
    report.py, cli.py
tests/
results/
PLAN.md, README.md, DETAILS.md
```

README in the usual form: the question, a one-line answer, a table of key results, and three figures:
1. Sharpe ratio and maximum drawdown against the sleeve weight, one line per sleeve;
2. real returns of B, B + L and B + T in each inflation regime, 2021-2023 in Poland included;
3. hedged against unhedged in Poland, cumulative and in the crises.

DETAILS.md ends with "What this means for a portfolio manager": how much, which form, which hedge policy, and what
a UCITS fund can actually hold.

## Data checks before registration (2026-12-13)

Only first and last dates were read (a header printout also showed a few HICP index values from 1996); no return or
regime was computed.
- FRED: TB3MS 1934-01 to 2026-11; CPIAUCNS 1913-01 to 2026-11; IRLTLT01PLM156N 2001-01 to 2026-10;
  IR3TIB01PLM156N 1991-06 to 2026-10; CPALTT01PLM659N ends 2025-03 (so not used).
- Eurostat: prc_hicp_minr, PL, TOTAL, I25: 1996-01 to 2026-10; prc_hicp_midx ends 2025-12.
- NBP: table A USD from 2002-01-02; a request for December 2001 returns "no data".
- Sepp file at the pinned commit: SHA-256 matches; ES1 and TY1 from 1962; data end 2026-07-10.
- Stooq and Yahoo Finance: not used. Stooq needs a personal API key and a browser check; Yahoo refuses requests from
  the build environment (HTTP 429). WIG and TBSP come from the index administrators instead (see below).
- 2026-12-17: US inflation regimes recomputed from CPI to check the regime rule (see "Regimes and crises"); ESMA
  commodity groups and the feasibility of a 20%-capped L0 computed from the futures (structure only, see "UCITS
  constraints"). Still no portfolio or sleeve return was computed, and no Polish series beyond its dates.
- 2026-12-17: WIG from GPW Benchmark: 1991-04-16 to 2026-12-16, 8473 sessions, longest gap between sessions 14
  days. TBSP.Index from BondSpot: month-end closes 2006-12-29 to 2026-12-16, 241 months, none missing. The archive
  lists 2021-11-30 but shows no value for it, so 2021-11-29 is used. In four Decembers (2007-2010) the last bond
  session differs from the last stock session by one or two days, because the two markets kept different holidays.
  Besides dates, the only levels seen were the two base values and three TBSP closes used to test the parser; no
  return was computed.
- 2026-12-17: the GPW Benchmark chart service also answers for the TBSP.Index ISIN (PL9999996652), but only from
  2011-03 and with levels that differ from the BondSpot archive by a ratio that is not constant (1353.01 against
  2277.82 on 2026-12-16), and the index card under that ISIN describes GPWB-B1Y3Y; it is not used. Only the levels
  of the two series were compared.
- 2026-12-17: terms of use read for AQR, GPW Benchmark and BondSpot (see "Data"). Reading the AQR spreadsheet's
  tabs printed its first data row (1877-02), which lies outside every sample.

## Open decisions before this plan is committed

1. ~~Baseline mix~~: closed on 2026-12-17, 60/40 as the headline and 40/60 added as a sensitivity (the author's
   choice).
2. ~~Bond leg~~: closed on 2026-12-17, the synthetic 10-year bond for the whole Polish sample (one method from
   2002 on); TBSP is used only to check it (correlation and tracking error, from 2007 when its archive starts).
3. ~~Sleeve volatility target~~: closed on 2026-12-17, 10% a year for L, T and M; L0 keeps its natural volatility.
4. ~~US split point~~: closed on 2026-12-17, 2009-12: research 1970-01 to 2009-12 (480 months), holdout 2010-01 to
   2026-06 (197 months, 2022 included).
5. ~~Polish inflation source~~: closed on 2026-12-13, Eurostat prc_hicp_minr (the only source that is both current
   and monthly back to 2002).
6. ~~Remaining data checks~~: closed on 2026-12-17. WIG from GPW Benchmark and TBSP.Index from BondSpot; the terms
   of use of AQR, GPW Benchmark and BondSpot are recorded under "Data" (no source data are redistributed, AQR is
   credited, only its correlation with L is published); both PAN publications are identified under "References".
7. ~~UCITS limits~~: closed on 2026-12-17 against ESMA/2014/937 paras 49-51 and the ESMA Q&A 7k (see "UCITS
   constraints").
8. ~~Power premium~~: closed on 2026-12-17, 20 points a year for the sleeve against the baseline (Neville et al.,
   Exhibit 2: commodities +14%, 60/40 -6%, US regimes, real), and half of it. The regime rule was aligned with
   theirs at the same time (see "Regimes and crises").

## References

- AQR Capital Management, LLC, Commodities for the Long Run: Index Level Data, Monthly, AQR data library
  (aqr.com/Insights/Datasets), updated monthly.
- Baltas, N. and Kosowski, R. (2020), Demystifying time-series momentum strategies, in Market Momentum: Theory and
  Practice, Wiley.
- Bhardwaj, G., Gorton, G. and Rouwenhorst, K. G. (2015), Facts and fantasies about commodity futures ten years
  later, NBER Working Paper 21243.
- Cederburg, S., O'Doherty, M. S., Wang, F. and Yan, X. S. (2020), On the performance of volatility-managed
  portfolios, Journal of Financial Economics 138(1), 95-117.
- Dimson, E., Marsh, P. and Staunton, M. (2023), Credit Suisse Global Investment Returns Yearbook 2023, chapter 8
  (commodities and inflation).
- Dittmann, I. (2023), Commodity market funds - the only ones suitable for a Polish investor in the conditions of
  rising inflation and increased interest rates?, Annales UMCS sectio H 57(2), 27-50.
- Erb, C. B. and Harvey, C. R. (2006), The strategic and tactical value of commodity futures, Financial Analysts
  Journal 62(2), 69-97.
- Gorton, G. and Rouwenhorst, K. G. (2006), Facts and fantasies about commodity futures, Financial Analysts Journal
  62(2), 47-68.
- Hansen, P. R. (2005), A test for superior predictive ability, Journal of Business and Economic Statistics 23(4),
  365-380.
- Harvey, C. R., Hoyle, E., Korgaonkar, R., Rattray, S., Sargaison, M. and Van Hemert, O. (2018), The impact of
  volatility targeting, Journal of Portfolio Management 45(1), 14-33.
- Huang, D., Li, J., Wang, L. and Zhou, G. (2020), Time series momentum: is it there?, Journal of Financial
  Economics 135(3), 774-794.
- Hurst, B., Ooi, Y. H. and Pedersen, L. H. (2017), A century of evidence on trend-following investing, Journal of
  Portfolio Management 44(1), 15-29.
- Janardanan, R., Qiao, X. and Rouwenhorst, K. G. (2026), An index of commodity futures returns since 1871,
  SSRN working paper 6276738.
- Kim, A. Y., Tse, Y. and Wald, J. K. (2016), Time series momentum and volatility scaling, Journal of Financial
  Markets 30, 103-124.
- Kurach, R. (2012), Seeking the diversification benefits with foreign equities and commodities: the case of Polish
  investor, Financial Internet Quarterly e-Finanse 8(3), 26-36.
- Ledoit, O. and Wolf, M. (2008), Robust performance hypothesis testing with the Sharpe ratio, Journal of Empirical
  Finance 15(5), 850-859.
- Levine, A., Ooi, Y. H., Richardson, M. and Sasseville, C. (2018), Commodities for the long run, Financial Analysts
  Journal 74(2), 55-68.
- Liu, C., Zhang, X. and Zhou, Z. (2023), Are commodity futures a hedge against inflation? A Markov-switching
  approach, International Review of Financial Analysis 86, 102492.
- Moskowitz, T., Ooi, Y. H. and Pedersen, L. H. (2012), Time series momentum, Journal of Financial Economics
  104(2), 228-250.
- Neville, H., Draaisma, T., Funnell, B., Harvey, C. R. and Van Hemert, O. (2021), The best strategies for
  inflationary times, Journal of Portfolio Management 47(8), 8-37.
- Patton, A., Politis, D. N. and White, H. (2009), Correction to "Automatic block-length selection for the
  dependent bootstrap", Econometric Reviews 28(4), 372-375.
- Politis, D. N. and Romano, J. P. (1994), The stationary bootstrap, Journal of the American Statistical Association
  89(428), 1303-1313.
- Politis, D. N. and White, H. (2004), Automatic block-length selection for the dependent bootstrap, Econometric
  Reviews 23(1), 53-70.
- Potrykus, M. (2016), Inwestycje w surowce w połączeniu z polskim rynkiem kapitałowym. Analiza ryzyka
  i efektywności, Finanse: Czasopismo Komitetu Nauk o Finansach PAN 1(9), 257-275.
- Pruchnicka-Grabias, I. (2022), Miedź w dywersyfikacji portfela inwestycyjnego, chapter 7 in K. Waliszewski (ed.),
  Finanse osobiste, series Finanse 2(14), Polska Akademia Nauk, Warsaw, 107-119. ISBN 978-83-66847-27-9; CC BY 4.0.
- Qiao, X. and Rouwenhorst, K. G. (2026), Commodity risk premiums everywhere, working paper (December 2026 version,
  AEA 2027 preliminary programme).
- Romano, J. P. and Wolf, M. (2005), Stepwise multiple testing as formalized data snooping, Econometrica 73(4),
  1237-1282.
- Romano, J. P. and Wolf, M. (2016), Efficient computation of adjusted p-values for resampling-based stepdown
  multiple testing, Statistics and Probability Letters 113, 38-40.

## Added after the first run (not pre-registered)

- 2026-12-17, first run of the US research sample (results/us_research). A reporting bug was corrected; the method
  did not change. The UCITS breach test compared exposures with a strict ">", so L0_ucits, which sits exactly on
  the 20% cap in 1975-76, counted as a breach in 18 months through floating-point rounding (0.20000000000000004).
  The test now allows 1e-9; on the rerun only ucits.csv changed (L0_ucits: 3.75% of months in breach before, 0%
  after). Every other file was identical.
- Registered checks not yet run at the first run: L against the AQR index (the plan asks for it before any test;
  it was not coded in time), results from 1983, block lengths 3 and 12, and trades one session later. They will be
  added before the holdout is scored.
- 2026-12-19: those four checks were coded and run on the US research sample (results/us_research/aqr_check.json
  and sensitivity/, with summary.csv beside the main run). `sleeve run` now makes them part of every sample's run,
  so the holdout and the Polish sample get them at their single scoring. The main results were identical bit for
  bit. The AQR check came after the main tests, not before as registered; its correlation with L0 is 0.93 and
  with the static L 0.92 over the 480 months, so no gap needed explaining. The AQR file is read with openpyxl, now a
  dependency.
- 2026-12-19, not pre-registered: Politis and White (2004) block lengths, with the correction of Patton, Politis
  and White (2009), for the series behind the main tests (results/us_research/pw_blocks.csv). They only show
  whether the registered 3, 6 and 12 months bracket what the data suggest; no test uses them.
- 2026-12-19, not pre-registered: analyses chosen after the first run and the literature review, in
  sleeve/explore.py, written by every run to results/<sample>/exploratory/. They help to read the registered
  results and change none of them. On the US research sample:
  - H1 by episode and without each episode (h1_by_episode.csv). The difference is 0.62% a month in 1972-74
    (p = 0.007), 0.11% in 1977-80 (p = 0.034), 0.03% in 1987-90 (p = 0.29) and 0.31% in 2007-08 (p = 0.026). H1
    stays significant without any one episode (one-sided p from 0.006 to 0.021), so it does not rest on a single
    episode; it is weak in mild episodes, which is why it fails from 1983.
  - Other definitions of an inflationary environment, after Dimson, Marsh and Staunton (2023)
    (inflation_measures.csv): any month with inflation of 5% or more, p = 0.17; inflation above its level a year
    earlier, p = 0.074; slope on the inflation surprise, positive with p = 0.0002. The sleeve pays off while
    inflation rises or surprises, which the registered regimes (trough to peak) capture, and not in high but
    falling inflation. Markov-switching regimes (Liu, Zhang and Zhou 2023) were not tried.
  - Correlation by decade (correlation_by_decade.csv): L with equities -0.18 in the 1970s, 0.14, 0.09 and 0.25 in
    the three decades after; T negative in every decade (-0.10 to -0.21). Qiao and Rouwenhorst (2026) put the
    long-run commodity-equity correlation at 0.29 and tie the low correlations of earlier studies to 1960-2004,
    which the research sample mostly covers. The holdout is the fairer test of L's diversification. Survivorship:
    the 27 markets of the Sepp file are contracts that survived; Qiao and Rouwenhorst's 230 contracts include
    183 defunct ones. Not correctable with these data; Janardanan, Qiao and Rouwenhorst (2026) publish a
    survivorship-free index that could replace or join the AQR cross-check.
  - Romano and Wolf's StepM over the SPA family (stepm.csv): 18 of 24 variants beat B at B's volatility with the
    family-wise error at 5%: every T and M variant, L_ewma at 5% and 10%; no L_static variant (stepdown p 0.059 to
    0.073). The SPA rejection comes from trend and mix, not from the long-only sleeve.
  - Rebalancing (rebalancing.json): the variance estimate of L0's diversification return is 3.6% a year (median
    3.1%) against a geometric excess return of 5.7% (Erb and Harvey 2006; Willenbrock 2011). Rebalancing once a
    year instead of monthly raised L0's mean excess return from 6.8% to 8.3% a year, in every decade (most in the
    1970s), because within a year commodity winners keep winning; sugar drifted to 32% of the sleeve in December
    1974, which a UCITS fund could not hold. H1 is the same with either (0.24% and 0.26% a month).
- 2026-12-19, reading H5: EWMA scaling raised the Sharpe ratio of B + 10% T in the research sample and from 1983
  (Holm p = 0.0004 in both), but Cederburg, O'Doherty, Wang and Yan (2020) find that volatility-managed portfolios
  do not systematically beat unmanaged ones in direct comparisons. The holdout decides; in July 1975 the EWMA
  scaling had raised T's exposure to about 1.6 times the static one just before the trends reversed.
- 2026-12-19: PLAN_v2.md drafted (turning-point trend, the roll cost of an index product, and the inflation
  surprise and StepM as confirmatory tests for the holdout and Poland), with its code in sleeve/v2.py. Its three
  open decisions were closed and it was registered the same day, before the holdout was scored and before any of
  it was computed.
- 2026-12-19, found by a data check before the holdout was scored (coverage only, no returns): FRED has no US CPI
  for October 2025, because BLS collected no October data during the 2025 federal shutdown and published no
  all-items index for that month. The code dropped the empty row, so November 2025's "monthly" inflation was the
  change since September, and year-on-year inflation from November 2025 compared thirteen months. Fixed: a missing
  interior month of a price index is filled by geometric interpolation between its neighbours (the change across
  the gap is kept; data.fill_index_gaps; the months filled are written to price_index_months_interpolated.json),
  monthly inflation is computed on a regular monthly index, and year-on-year inflation is matched by calendar
  month. The research sample is unaffected (results equal up to rounding in the sixteenth digit). The Polish HICP
  has no gaps. The AQR file ends in 2025-05, so the holdout's AQR check covers 2010-01 to 2025-05.
- 2026-12-19: the first attempt to score the US holdout (at 93d6340) stopped with an error before any result file
  was written, so nothing was computed to the end or seen and no scoring marker was set. The power check resamples
  the holdout's 198 months, and with a single 16-month regime episode some resamples hold no regime month; the
  H1 test then had no months to average and failed. Fixed: with no regime month the H1 test returns NaN (nothing
  to test), and in the power check such a resample counts as no rejection, which can only lower the power
  reported; the count of such resamples is reported. The research sample never produced such a resample.
- 2026-12-20, found while tidying the repository after scoring: three measures that "Hypotheses" lists as reported
  without a threshold were never written out: the sleeve's risk contribution, turnover, and cost drag as a yearly
  figure (costs.csv gives only the Sharpe ratio at 0x, 1x and 2x costs). No test or decision rule depends on them.
  They are not reported for any sample; computing them for the US holdout and Poland would mean a second run of
  those samples and would be logged here. "Evaluation" also asks for the code to be frozen at a tagged commit: the
  scoring commit (4f300e5) is recorded in results/.scored_us_holdout and results/.scored_pl rather than by a tag.
- 2026-12-20, decided by the project owner after the entry above: the three measures are computed for all three
  samples by `sleeve descriptive` (sleeve/descriptive.py, whose docstring defines them) and written to
  descriptive.csv; `sleeve run` now writes that file too. The data files are those of the scored runs (every
  SHA-256 in data/manifest.json checked), and descriptive_check.json shows that the Sharpe ratio and volatility of
  every variant, recomputed, equal grid.csv to its six significant digits. No test, threshold or scored result
  file changes. Reading the US holdout and Poland again needs --force; each such run is recorded in the sample's
  marker file.
