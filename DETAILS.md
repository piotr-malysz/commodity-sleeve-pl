# Details

All numbers below come from `results/` (a guide to its files is in [results/README.md](results/README.md)) and
`figures/data/`. The plans are [PLAN.md](PLAN.md) (registered
2026-12-17, commit 79d0518) and [PLAN_v2.md](PLAN_v2.md) (registered 2026-12-19, commit 50f9b06). The US holdout
and the Polish sample were each scored once, at commit 4f300e5 (markers `results/.scored_us_holdout` and
`results/.scored_pl`), and their results were committed before they were read (74337f3). Everything that changed
after the first run, including two fixes found before the holdout was scored, is logged in PLAN.md under "Added
after the first run (not pre-registered)".

Notation: B is the 60/40 baseline (60% equities, 40% 10-year government bonds, rebalanced monthly). B + 10% S
moves 10% of the portfolio, taken pro rata from both legs, into a fully collateralised commodity futures sleeve S,
rebalanced monthly: L is long-only (equal notional weight), T is trend following (sign of the 12-month change, equal
risk per market), M is 50% L and 50% T. Headline variant: static scaling to a 10% sleeve volatility, 1x costs, USD
exposure hedged in Poland.

## Samples

| Sample | Months | Equities | Bonds | Inflation regimes (trough to peak, inflation of 5% or more) |
|---|---|---|---|---|
| US research, 1970-01 to 2009-12 | 480 | S&P 500 futures (proxy history before 1982) | 10-year T-note futures | 1972-74, 1977-80, 1987-90, 2007-08: 125 months |
| US holdout, 2010-01 to 2026-06 | 198 | same | same | 2021-03 to 2022-06: 16 months |
| Poland, 2002-02 to 2026-06 | 293 | WIG (total return) | synthetic 10-year par bond from Polish yields | 2019-04 to 2023-02 (peak 17.2%): 47 months |

## Headline portfolios (w = 10%, static scaling)

| | Sharpe | Max drawdown | CVaR(5%), monthly | Real return in regimes, a year |
|---|---|---|---|---|
| **US 1970-2009** B | 0.38 | 30.0% | 6.00% | -6.5% |
| + L / + T / + M | 0.44 / 0.49 / 0.49 | 28.4% / 26.3% / 27.4% | 5.42% / 5.23% / 5.28% | -3.8% / -4.1% / -3.6% |
| **US 2010-2026** B | 0.90 | 19.6% | 4.94% | -10.4% |
| + L / + T / + M | 0.90 / 0.95 / 0.94 | 16.4% / 16.4% / 15.9% | 4.76% / 4.51% / 4.72% | -8.2% / -8.7% / -7.7% |
| **Poland 2002-2026** B | 0.37 | 46.5% | 7.64% | -7.4% |
| + L / + T / + M (hedged) | 0.40 / 0.41 / 0.42 | 42.9% / 41.1% / 41.8% | 7.04% / 6.78% / 6.93% | -6.1% / -6.8% / -6.1% |

Figure 1 (`figures/fig1_weights.png`) shows the whole grid of weights: in all three samples the Sharpe ratio of B +
w T and B + w M rises and the drawdown falls steadily up to the largest weight tested (20%). B + w L rises less, and
in the US after 2009 its Sharpe ratio is flat and then falls beyond 10%. With 40% equities instead of 60%
(`mix_sensitivity.csv`) every comparison points the same way.

## Registered hypotheses (PLAN.md)

| | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| **H1** B + 10% L beats B in real terms in regimes | +0.22% a month, 95% CI 0.08% to 0.41%, p = 0.013: **holds** | +0.18%, CI -0.09% to 0.47%, p = 0.084: not significant | +0.11%, CI -0.06% to 0.28%, p = 0.096: not significant |
| power of the H1 test at Neville's premium / half of it | 0.74 / 0.23 | 0.44 / 0.18 | 0.70 / 0.19 |
| **H2** Sharpe of B + 10% T above B + 10% L | +0.053, p = 0.061 | +0.045, p = 0.29 | +0.004, p = 0.86 |
| **H3** T: smaller drawdown and CVaR than B | both (CIs exclude 0) | both | both |
| H3 T: smaller than B + 10% L | neither significant | neither significant | neither significant |
| H3 T's correlation with B in B's worst 10% of months | -0.01 (CI -0.37 to 0.20) | -0.13 (-0.52 to 0.22) | -0.24 (-0.55 to 0.06) |
| H3 as a whole | does not hold | does not hold | does not hold |
| **H4** unhedged L has lower CVaR than hedged L | | | -0.31 pp a month, CI -0.58 to -0.08: **holds** |
| H4 USD/PLN with WIG in WIG's worst months | | | -0.42 (CI -0.70 to 0.21) |
| **H5** EWMA does not raise the Sharpe ratio, but lowers the worst month and the outliers: L (Holm p) | 0.74; worst month and outliers lower: holds | 0.20; outliers lower, worst month worse: partly | 0.86; worst month and outliers lower: holds |
| H5 for T (Holm p) | 0.0004, and worst month -16.8% vs -10.5%: fails | 0.20; worst month better, outliers unchanged: partly | 0.024: fails on the Sharpe ratio |
| **H6** H2's sign at 2x costs + 100 bp fee | kept, p = 0.073 | kept, p = 0.33 | kept, p = 0.96 |
| SPA: some variant beats B at B's volatility | p < 0.001 | p = 0.069 | p = 0.028 |

H1 was registered for the US research sample, where it holds; the later samples point the same way but have little
power, the US holdout above all (one 16-month episode). H3 holds against B everywhere and fails against B + 10% L
everywhere: trend protects a 60/40 portfolio better than nothing, but not measurably better than a long-only sleeve
of the same size.

## Plan v2 (PLAN_v2.md)

| | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| **V1a** blended slow/fast trend lowers CVaR against T | -0.02 pp, CI -0.13 to 0.08: no | -0.01 pp, CI -0.15 to 0.08: no | -0.11 pp, CI -0.21 to -0.02: **yes** |
| **V1b** its Sharpe is not lower | holds (p = 0.95) | holds (p = 0.92) | holds (p = 0.46) |
| **V2** H1 with the capped UCITS index L0_ucits, p at 0 / 3.6% yearly drag | 0.008 / 0.014 | 0.065 / 0.086 | 0.078 / 0.124 |
| V2 Sharpe of B + 10% L0_ucits at 0 / 3.6% drag (B) | 0.44 / 0.40 (0.38) | 0.90 / 0.86 (0.90) | 0.41 / 0.38 (0.37) |
| **V3** H1's difference rises with the inflation surprise | exploratory: p = 0.0002 | **p = 0.003** | **p = 0.0004** |
| **V4** StepM: some T or M variant and no L_static beats B | exploratory: 18 of 24 | 0 of 24: **fails** | 18 of 48: **holds** |

V3 is the most stable result of the project: the long-only sleeve's gain over B grows with unexpected inflation in
every sample. V2's break-even drag is above 3.6% a year in the US research sample; after 2009 and in Poland, H1 is
not significant even without drag.

## Risk, turnover and costs (reported without a threshold)

| w = 10%, static scaling | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| Equities' share of B's variance | 87% | 96% | 92% |
| Sleeve's share of the portfolio's variance: L / T / M | 1.9% / -0.1% / 0.7% | 5.3% / 1.1% / 4.0% | hedged 3.3% / -0.1% / 2.1%; unhedged -2.2% / -5.5% / -3.5% |
| Futures traded a year per unit of sleeve: L / T / M | 57% / 382% / 246% | 53% / 435% / 300% | 55% / 428% / 299% |
| Sleeve's own costs a year, trading + roll: L / T | 2 + 37 bp / 15 + 47 bp | 2 + 39 bp / 17 + 52 bp | 2 + 39 bp / 17 + 50 bp, + 24 bp hedge |
| Portfolio's cost drag a year: B / + L / + T / + M | 1.5 / 5.5 / 7.8 / 5.8 bp | 1.5 / 5.5 / 8.5 / 6.4 bp | 1.9 / 8.4 / 11.0 / 9.3 bp |

Equities carry nearly all of a 60/40 portfolio's risk. A 10% trend sleeve carries almost none of it, because its
returns barely move with the portfolio's; a long-only sleeve carries about 2-5%. Unhedged in Poland, every sleeve has a
negative share, so it lowers the portfolio's variance: H4 seen from the variance side, since the dollar tends to rise
against the zloty when WIG falls. Trend trades about four times its capital in futures a year (about six with EWMA
scaling), long-only about half; the roll, not trading, is the larger cost of every sleeve. Under the cost
assumptions of PLAN.md, a 10% sleeve with static scaling adds 4-9 bp a year of costs to the portfolio.

Risk shares are Euler contributions to the variance of monthly returns at the target weights; turnover and costs
follow the cost model (definitions in `sleeve/descriptive.py`; every variant in `descriptive.csv`). They were computed
on 2026-12-20, after scoring, from the same data files; the recomputed Sharpe ratio and volatility of every variant
match `grid.csv` (`descriptive_check.json`, PLAN.md log). No test uses them.

## Registered checks

- **L against AQR's equal-weight index** (AQR Capital Management, LLC): correlation of monthly returns 0.93 in
  1970-2009, 0.96 in 2010-2025 (the AQR file ends in 2025-05), 0.96 in 2002-2025.
- **Blocks of 3 and 12 months** and **trades one session later**: no conclusion changes in any sample
  (`sensitivity/summary.csv`).
- **US sample from 1983** (listed futures only): H1 is no longer significant (p = 0.11; only the mild 1987-90 and
  2007-08 regimes remain), and H2 becomes significant (+0.071, p = 0.021).

## Analyses added after the first run (not pre-registered)

- **H1 by episode** (US research): 1972-74 +0.62% a month, 1977-80 +0.11%, 1987-90 +0.03%, 2007-08 +0.31%; H1 stays
  significant without any one of them. Figure 2 (`figures/fig2_regimes.png`) shows each regime's real returns, in
  all three samples.
- **Other inflation measures**: the gain is clear while inflation rises or surprises, not in high but falling
  inflation (US research: any month with inflation of 5% or more, p = 0.17).
- **Correlation with equities by decade**: L rose from -0.18 in the 1970s to 0.25 in the 2000s, 0.46 in the 2010s
  and 0.32 in the 2020s (US), and 0.21 to 0.36 in Poland; T stayed between -0.21 and 0.12 in every decade.
- **Rebalancing**: the diversification return of the equal-weight sleeve is about 3.6% a year (US research); a
  yearly rebalance did better than a monthly one within the year, but let single markets grow past UCITS limits.

## UCITS

| Share of months in which one commodity exceeds 20% of the sleeve after leverage | 1970-2009 | 2010-2026 | 2002-2026 |
|---|---|---|---|
| L, uncapped equal weight | 21% | 0% | 0% |
| L0_ucits (20%-capped index) | 0% | 0% | 0% |
| T | 26% (8% even beyond the 35% exception) | 3% | 2% |
| M | 6% | 1% | 1% |

With today's breadth of markets an equal-weight long-only index meets the 20/35 rule on its own; a trend index
needs a cap, but the cap binds rarely after 2009.

## Limitations

- Few inflation episodes: four in the US research sample, one in the US holdout, one in Poland. The H1 test has a
  power of 0.44 in the US holdout and 0.70 in Poland even for an effect as large as Neville et al.'s.
- The 1970s carry H1, and before 1982 the equity and bond futures are a proxy history.
- The 27 markets are contracts that survived; defunct contracts are missing (Qiao and Rouwenhorst 2026).
- The Polish bond leg is a synthetic par bond built from monthly average yields; it tracks TBSP.Index with a
  correlation of 0.76 and a tracking error of 4.7% a year (2007-2026).
- Costs are modelled, not observed; the roll cost of a published index is priced (V2), not measured.
- October 2025 US CPI was not published; it is interpolated (PLAN.md log).

## What this means for a portfolio manager

**How much.** 10% is a sound default and up to 20% was better still in every sample for the trend and mixed sleeves
(Figure 1); the grid stops at 20%, so nothing here supports more. A long-only sleeve beyond 10% added nothing to the
Sharpe ratio after 2009. A risk budget does not bind at these weights: a 10% trend sleeve with static scaling carried at
most 1.1% of the portfolio's variance, and equities 87-96%.

**Which form.** Trend following, or the mix, if the job is to make a 60/40 portfolio sturdier: it cut drawdowns and
tail losses against B in all three samples, and StepM found trend and mix variants beating B in the US research
sample and in Poland, but no long-only variant with static scaling anywhere. A long-only
index is inflation insurance, not a return engine: it pays when inflation surprises upward, as in 1973-74 or
2021-22, and costs a little otherwise. The mix holds both and was never the worst of the three. Trend did not beat
long-only significantly on its own (H2), so the case for it rests on drawdowns and on StepM, not on Sharpe alone.
EWMA scaling helped trend in two samples of three but made its worst month worse in 1975; static scaling is the
safer default.

**Which hedge policy (Poland).** Leaving the USD exposure of the sleeve unhedged lowered tail losses (H4) and lost
less in each of the four crises of the Polish 60/40 (Figure 3), because the zloty tends to fall when WIG falls. The
hedged version earned more over 2002-2026 (7.03 against 6.77 per zloty): hedging collected the gap between PLN and
USD interest rates (2.3 percentage points a year on average), and the zloty gained 9% on the dollar over the
period. Unhedged suits a sleeve held as protection; hedged suits one held for return. Partial hedges were not
tested.

**What a UCITS fund can hold.** Not single commodities: only diversified commodity indices that meet ESMA's 20/35
rule, through swaps or ETCs on such indices. A capped equal-weight index (L0_ucits) complied in every month and kept
its inflation hedge in the US research sample even after a 3.6% yearly roll drag, but after 2009 its gain was not
significant. A trend sleeve has to come as a capped trend index; after 2009 the cap would have bound in 2-3% of
months.

Not investment advice.
