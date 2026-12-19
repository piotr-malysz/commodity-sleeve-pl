# Plan v2: turning points, index roll cost, and two tests carried over to the holdout

**Registered on 2026-12-19.** Written after the first run of PLAN.md on the US research sample (1970-2009) and
before the US holdout or the Polish sample was scored; drafted the same day, with its three open decisions closed
before registration. Nothing in it had been computed. The commit that removed the bold draft marker from the start
of this paragraph is the registration: from it on, the hypotheses, samples, tests and decision rules here are fixed,
and `sleeve run` runs them. The holdout and the Polish sample test PLAN.md and this plan in one run. PLAN.md stays
as registered; nothing here changes its hypotheses, tests or decision rules.

## Why a second plan

The first run, its registered checks and the analyses added after it (PLAN.md, "Added after the first run") left
four open points:

- The trend sleeve's worst month came at a turning point (July 1975: short almost everything when frost in Brazil
  and Soviet grain purchases reversed the trends), and EWMA scaling made it worse (-16.8% against -10.5%).
- A long-only sleeve sold as an index product rolls on a published calendar, and other traders can trade ahead of
  that calendar. The generic futures series used here cannot move the roll, so this cost is not in any result yet.
- H1's difference grows with the inflation surprise (slope p = 0.0002) but is small in months of high but falling
  inflation. The registered regimes capture the rising phase. Whether the surprise relation holds after 2009 is
  untested.
- The SPA test says that some variant beats B at B's volatility; Romano and Wolf's StepM says which: all T and M
  variants, L_ewma at 5% and 10%, no L_static variant. That too is untested after 2009.

## What is already known

- Goulding, Harvey and Mazzoleni (2023), "Momentum Turning Points", Journal of Financial Economics: when the slow
  (12-month) and the fast (1-month) signals disagree, a market is more often at a turning point, and
  intermediate-speed strategies that blend the two improve on either. Goulding, Harvey and Mazzoleni (2024),
  "Breaking Bad Trends", Financial Analysts Journal: turning points became more frequent after 2008.
- Mou (2011), "Limits to Arbitrage and Commodity Index Investment: Front-Running the Goldman Roll": through the
  price impact of the published GSCI roll, index investors gave up 3.6% a year (January 1980 to March 2010).
- Koijen, Moskowitz, Pedersen and Vrugt (2018), "Carry", Journal of Financial Economics; Qiao and Rouwenhorst
  (2026), "Commodity Risk Premiums Everywhere": carry predicts commodity returns, but its time-series power faded
  after 2004.
- Dimson, Marsh and Staunton (2023), Credit Suisse Global Investment Returns Yearbook, chapter 8 (commodities and
  inflation): commodity futures did well when inflation was high, unexpected or rising.
- Romano and Wolf (2005), Econometrica; Romano and Wolf (2016), Statistics and Probability Letters: StepM and its
  adjusted p-values.

## Hypotheses

All at the PLAN.md headline: w = 10%, static scaling, 1x costs, hedged in Poland. Same samples, bootstrap, seeds
and block lengths as PLAN.md.

**V1, turning points.** T_blend is T with each market's signal replaced by the average of the signs of its
12-month and its 1-month (21 sessions) log-price change, so a market is flat when the two disagree: the
intermediate speed of Goulding, Harvey and Mazzoleni (2023) with equal weights. Same equal-risk sizing and static
scaling as T.

- V1a: B + 10% T_blend has a smaller CVaR loss (5%) than B + 10% T. Paired stationary bootstrap; holds when the 95%
  interval of the difference lies below zero.
- V1b: the Sharpe ratio of B + 10% T_blend is not lower than that of B + 10% T. Ledoit-Wolf, two-sided 5%; fails
  only if the difference is significantly negative.
- Reported, not tested: the mean sleeve return of T and T_blend in disagreement months (more than half of the
  markets with opposite slow and fast signs at the decision), and each sleeve's worst month.

**V2, the roll cost of an index product.** No hypothesis; a decision aid. L0_ucits (the 20%-capped equal-weight
long-only index) replaces L in H1, with an extra yearly drag of 0, 1, 2 and 3.6% (Mou's estimate). Reported: H1's
difference, interval and one-sided p for each drag, and the Sharpe ratio of B + 10% L0_ucits against B's. The
break-even drag is the smallest of the four at which H1's one-sided p exceeds 5%.

**V3, inflation surprise (holdout and Poland).** The slope of H1's difference on the inflation surprise (this
month's inflation, annualised, minus the average of the previous twelve months) is positive. One-sided 5%,
stationary bootstrap; computed by `exploratory/inflation_measures.csv`.

**V4, which variants beat B (holdout and Poland).** StepM over the SPA family at a family-wise error of 5%
(`exploratory/stepm.csv`). Prediction from the research sample: every T and M variant beats B, no L_static variant
does. The prediction holds if the set of variants that beat B contains at least one T or M variant and no L_static
variant.

## What this plan cannot test

- Carry: the Sepp file holds only the first generic contract of each market, so the slope of the futures curve is
  not available. It needs second-contract prices, which free sources used here do not carry.
- Moving the roll itself (rolling before or after the published window, as Mou suggests): it needs individual
  contract prices. V2 prices the cost instead.

## Code and outputs

`sleeve/v2.py` (T_blend, disagreement months, the roll-drag table), run by `sleeve run` only while this plan is
registered (`guard.is_registered`); outputs in `results/<sample>/v2/`. V3 and V4 come from `results/<sample>/
exploratory/`, which every run writes. Tests: `tests/test_v2.py`.

## Open decisions

All three closed on 2026-12-19, accepted by the author as proposed.

1. ~~The fast signal~~: 21 sessions (one month), as in Goulding, Harvey and Mazzoleni (2023), with equal weights on
   the two speeds.
2. ~~The drag grid~~: 0, 1, 2 and 3.6% a year.
3. ~~Whether V3 and V4 are confirmatory~~: yes, for the US holdout and the Polish sample; on the research sample
   they stay exploratory, since they were chosen after seeing it.

## References

- Dimson, E., Marsh, P., Staunton, M. (2023), Credit Suisse Global Investment Returns Yearbook 2023, chapter 8.
- Goulding, C. L., Harvey, C. R., Mazzoleni, M. G. (2023), Momentum Turning Points, Journal of Financial Economics
  149(3), 378-406.
- Goulding, C. L., Harvey, C. R., Mazzoleni, M. G. (2024), Breaking Bad Trends, Financial Analysts Journal 80(1),
  84-98.
- Koijen, R. S. J., Moskowitz, T. J., Pedersen, L. H., Vrugt, E. B. (2018), Carry, Journal of Financial Economics
  127(2).
- Mou, Y. (2011), Limits to Arbitrage and Commodity Index Investment: Front-Running the Goldman Roll, SSRN working
  paper 1716841; PhD thesis, Columbia University.
- Qiao, X., Rouwenhorst, K. G. (2026), Commodity Risk Premiums Everywhere, working paper (December 2026 version,
  AEA 2027 preliminary programme).
- Romano, J. P., Wolf, M. (2005), Stepwise Multiple Testing as Formalized Data Snooping, Econometrica 73(4).
- Romano, J. P., Wolf, M. (2016), Efficient computation of adjusted p-values for resampling-based stepdown multiple
  testing, Statistics and Probability Letters 113.
