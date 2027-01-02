# Details

All numbers below come from `results/` (a guide to its files is in [results/README.md](results/README.md)) and
`figures/data/`. The US holdout and the Polish sample were each scored once, at commit 4f300e5 (markers
`results/.scored_us_holdout` and `results/.scored_pl`), and their results were committed before they were read
(74337f3). On 25 December 2026 they were scored once more, at commit 57eccb9, because the source file lacked returns
of WTI and heating oil ([Corrections](#corrections)). No rule or parameter changed, and these results too were
committed before they were read (1157832). On 26 and 29 December they were read again, only
for the comparison with cash.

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

**The futures file was withdrawn.** On 5 December 2026 version 2.0.0 of TrendFollowingSystems [removed its historical
market data](https://github.com/ArturSepp/TrendFollowingSystems/blob/main/CHANGELOG.md) and asks users to bring their
own licensed files. The pinned commit is no longer on any branch or tag of that repository. It could still be downloaded
on 2 January 2027, but that can end at any time. The code looks for `data/sepp_prices.csv` first and uses it if its
SHA-256 hash is `454c0292dea4d817526042ff10db9e7b35b6c5c1ebb210f97ca97a449a739ace`. The tests run on synthetic data and
need no file. The file is not in this repository and is not passed on.

**Roll days of WTI and heating oil.** On the first session after a contract expires the futures file repeats the last
price of these two, so the move of that day is missing from every later price. It is computed instead from the EIA's
daily futures settlements: contract 1 on the day over contract 2 on the session before, which are the same contract.
Every price from that day on is scaled by the ratio of the two. `sleeve/roll_returns.csv` lists both settlements
behind each filled day, 605 for WTI and 406 for heating oil (and RBOB, not used here); 334 of them, nine in ten before
1994, are other days on which the file repeats a price. The table comes from `fill_missing` in
[refining-margins](https://github.com/piotr-malysz/refining-margins), which checks it against the file. Where the EIA
lacks one of the two prices the move stays missing and counts as zero: on 17 roll days of WTI and 158 of heating oil,
most of them before 2004, and on every roll day after April 2024, when the EIA stopped publishing futures prices.

## Headline portfolios (w = 10%, static scaling)

| | Sharpe | Max drawdown | CVaR(5%), monthly | Real return in regimes, a year |
|---|---|---|---|---|
| **US 1970-2009** B | 0.38 | 30.0% | 6.00% | -6.4% |
| + L / + T / + M | 0.44 / 0.49 / 0.49 | 28.5% / 26.3% / 27.4% | 5.42% / 5.24% / 5.28% | -3.8% / -4.1% / -3.6% |
| **US 2010-2026** B | 0.90 | 19.6% | 4.94% | -10.4% |
| + L / + T / + M | 0.90 / 0.95 / 0.94 | 16.4% / 16.4% / 15.8% | 4.76% / 4.52% / 4.72% | -8.1% / -8.6% / -7.6% |
| **Poland 2002-2026** B | 0.37 | 46.5% | 7.64% | -7.4% |
| + L / + T / + M (hedged) | 0.40 / 0.41 / 0.42 | 42.9% / 41.1% / 41.8% | 7.04% / 6.78% / 6.94% | -6.1% / -6.7% / -6.1% |

Figure 1 (`figures/fig1_weights.png`) shows the whole grid of weights: in all three samples the Sharpe ratio of B +
w T and B + w M rises and the drawdown falls steadily up to the largest weight tested (20%). B + w L rises less, and
in the US after 2009 its Sharpe ratio is flat and then falls beyond 10%. With 40% equities instead of 60%
(`mix_sensitivity.csv`) every comparison points the same way.

## Against the same weight in cash

Money moved out of a 60/40 portfolio makes every fall smaller, whatever it is put into. So B is too easy a benchmark for
drawdowns and tail losses. The fair one is the same 10% in cash (`cash.csv`, `cash_differences.csv`). This comparison was
added on 26 December 2026, after all samples had been scored, and is not one of the hypotheses.

| w = 10%, static scaling | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| Return a year: B / + cash / + T | 9.27% / 8.95% / 10.07% | 9.37% / 8.58% / 9.03% | 8.15% / 7.81% / 8.24% |
| Max drawdown: B / + cash / + T | 30.0% / 27.2% / 26.3% | 19.6% / 17.7% / 16.4% | 46.5% / 42.3% / 41.1% |
| **T minus cash**, return a year (95% CI) | +1.12 pp (0.77 to 1.49) | +0.44 pp (0.01 to 0.91) | +0.43 pp (0.06 to 0.80) |
| T minus cash, Sharpe | +0.11, p < 0.001 | +0.05, p = 0.12 | +0.04, p = 0.036 |
| T minus cash, CVaR(5%), monthly | -0.11 pp (-0.23 to 0.01) | +0.09 pp (-0.15 to 0.33) | -0.06 pp (-0.26 to 0.14) |
| T minus cash, max drawdown | -0.9 pp (-4.6 to 0.6) | -1.3 pp (-2.2 to 0.8) | -1.2 pp (-3.3 to 0.9) |
| **M minus cash**, return a year / max drawdown | +1.11 / +0.2 pp | +0.60 / -1.9 pp | +0.70 / -0.5 pp |
| **L minus cash**, return a year / max drawdown | +0.65 / +1.3 pp | +0.37 / -1.3 pp | +0.50 / +0.6 pp |

In Poland cash alone brings 4.2 of the 5.4 points by which trend makes the drawdown smaller. What trend adds to cash is
return at the same volatility, not protection: no interval for CVaR or the drawdown excludes zero, and all three for the
return do, the one of 2010-2026 only just. These are single tests. StepM, which corrects for having tried the whole grid,
finds no trend variant with static scaling in Poland (V4).

**Trades one session later.** The main results trade at the last close of the month, the close from which the signal itself
is computed. In practice an order goes in after it. This comparison was added on 29 December 2026 (`cash_trade_lag.csv`):

| T minus cash, return a year (95% CI) | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| Trades at the last close of the month | +1.12 pp (0.77 to 1.49) | +0.44 pp (0.01 to 0.91) | +0.43 pp (0.06 to 0.80) |
| Trades one session later | +1.07 pp (0.72 to 1.45) | +0.39 pp (-0.06 to 0.87) | +0.37 pp (-0.01 to 0.75) |

Trend loses only 0.04 to 0.06 pp a year, and the largest falls change by less than 0.1 pp. But a lead of 0.4 pp is not
certain any more. The table uses bootstrap blocks of 6 months; blocks of 3, 12 and 24 months were tried as well. In the US
after 2010 the interval of the later trades includes zero with all four lengths, in Poland with 3 and 6 months. The lead of
the mix falls to 1.07, 0.56 and 0.65 pp. Its interval stays above zero in 1970-2009 and in Poland with all four lengths, in
2010-2026 only with blocks of 3 months.

With the dollar exposure left open the fair benchmark is dollars in cash. They alone cut the Polish drawdown to 40.5%;
unhedged trend cut it to 39.3% (difference -1.2 pp, CI -3.4 to 0.9) and earned 0.44 pp a year more (0.08 to 0.81).

## Hypotheses

| | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| **H1** B + 10% L beats B in real terms in regimes | +0.22% a month, 95% CI 0.08% to 0.41%, p = 0.013: **holds** | +0.19%, CI -0.09% to 0.49%, p = 0.082: not significant | +0.11%, CI -0.06% to 0.29%, p = 0.096: not significant |
| power of the H1 test at Neville's premium / half of it | 0.74 / 0.23 | 0.43 / 0.18 | 0.69 / 0.20 |
| **H2** Sharpe of B + 10% T above B + 10% L | +0.052, p = 0.064 | +0.045, p = 0.29 | +0.004, p = 0.86 |
| **H3** T: smaller drawdown and CVaR than B | both (CIs exclude 0) | both | both |
| H3 T: smaller than B + 10% L | neither significant | neither significant | neither significant |
| H3 T's correlation with B in B's worst 10% of months | 0.00 (CI -0.35 to 0.21) | -0.13 (-0.51 to 0.21) | -0.24 (-0.55 to 0.05) |
| H3 as a whole | does not hold | does not hold | does not hold |
| **H4** unhedged L has lower CVaR than hedged L | | | -0.31 pp a month, CI -0.58 to -0.08: **holds** |
| H4 USD/PLN with WIG in WIG's worst months | | | -0.42 (CI -0.70 to 0.21) |
| **H5** EWMA does not raise the Sharpe ratio, but lowers the worst month and the outliers: L (Holm p) | 0.77; worst month and outliers lower: holds | 0.18; outliers lower, worst month worse: partly | 0.84; worst month and outliers lower: holds |
| H5 for T (Holm p) | 0.0004, and worst month -16.8% vs -10.5%: fails | 0.18; worst month better, outliers higher: partly | 0.029: fails on the Sharpe ratio |
| **H6** H2's sign at 2x costs + 100 bp fee | kept, p = 0.080 | kept, p = 0.34 | kept, p = 0.96 |
| SPA: some variant beats B at B's volatility | p < 0.001 | p = 0.086 | p = 0.035 |

H1 holds in the US research sample; the later samples point the same way but have little
power, the US holdout above all (one 16-month episode). H3 holds against B everywhere and fails against B + 10% L
everywhere: trend protects a 60/40 portfolio better than nothing, but not measurably better than a long-only sleeve
of the same size, or than [cash](#against-the-same-weight-in-cash).

## Follow-up tests (V1-V4)

| | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| **V1a** blended slow/fast trend lowers CVaR against T | -0.03 pp, CI -0.14 to 0.07: no | -0.01 pp, CI -0.15 to 0.08: no | -0.11 pp, CI -0.21 to -0.03: **yes** |
| **V1b** its Sharpe is not lower | holds (p = 0.99) | holds (p = 0.96) | holds (p = 0.44) |
| **V2** H1 with the capped UCITS index L0_ucits, p at 0 / 3.6% yearly drag | 0.008 / 0.014 | 0.062 / 0.081 | 0.079 / 0.122 |
| V2 Sharpe of B + 10% L0_ucits at 0 / 3.6% drag (B) | 0.44 / 0.40 (0.38) | 0.90 / 0.86 (0.90) | 0.41 / 0.38 (0.37) |
| **V3** H1's difference rises with the inflation surprise | exploratory: p = 0.0002 | **p = 0.003** | **p = 0.0004** |
| **V4** StepM: some T or M variant and no L_static beats B | exploratory: 19 of 24 | 0 of 24: **fails** | 8 of 48: **holds** |

V4 holds in Poland by a small margin: 8 of 48 variants, with p between 0.035 and 0.049, and none of them is trend
with static scaling. V3 is the most stable result of the project: the long-only sleeve's gain over B grows with
unexpected inflation in every sample. V2's break-even drag is above 3.6% a year in the US research sample; after
2009 and in Poland, H1 is not significant even without drag.

## Risk, turnover and costs (reported without a threshold)

| w = 10%, static scaling | US 1970-2009 | US 2010-2026 | Poland 2002-2026 |
|---|---|---|---|
| Equities' share of B's variance | 87% | 96% | 92% |
| Sleeve's share of the portfolio's variance: L / T / M | 1.9% / -0.1% / 0.8% | 5.3% / 1.1% / 4.0% | hedged 3.3% / -0.1% / 2.1%; unhedged -2.2% / -5.5% / -3.5% |
| Futures traded a year per unit of sleeve: L / T / M | 57% / 381% / 246% | 53% / 441% / 304% | 55% / 432% / 301% |
| Sleeve's own costs a year, trading + roll: L / T | 2 + 37 bp / 15 + 47 bp | 2 + 38 bp / 17 + 52 bp | 2 + 39 bp / 17 + 50 bp, + 24 bp hedge |
| Portfolio's cost drag a year: B / + L / + T / + M | 1.5 / 5.5 / 7.8 / 5.7 bp | 1.5 / 5.5 / 8.5 / 6.4 bp | 1.9 / 8.4 / 11.0 / 9.3 bp |

Equities carry nearly all of a 60/40 portfolio's risk. A 10% trend sleeve carries almost none of it, because its
returns barely move with the portfolio's; a long-only sleeve carries about 2-5%. Unhedged in Poland, every sleeve has a
negative share, so it lowers the portfolio's variance: H4 seen from the variance side, since the dollar tends to rise
against the zloty when WIG falls. Trend trades about four times its capital in futures a year (about six with EWMA
scaling), long-only about half; the roll, not trading, is the larger cost of every sleeve. Under the cost
model (`sleeve/costs.py`), a 10% sleeve with static scaling adds 4-9 bp a year of costs to the portfolio.

Risk shares are Euler contributions to the variance of monthly returns at the target weights; turnover and costs
follow the cost model (definitions in `sleeve/descriptive.py`; every variant in `descriptive.csv`). They were added on
2026-12-20, after the first scores; the recomputed Sharpe ratio and volatility of every variant match `grid.csv`
(`descriptive_check.json`). No test uses them.

## Checks

- **L against AQR's equal-weight index** (AQR Capital Management, LLC): correlation of monthly returns 0.93 in
  1970-2009, 0.96 in 2010-2025 (the AQR file ends in 2025-05), 0.96 in 2002-2025.
- **Blocks of 3 and 12 months** and **trades one session later** (`sensitivity/summary.csv`): one conclusion changes.
  In Poland, with trades one session later, EWMA scaling no longer raises trend's Sharpe ratio significantly
  (p = 0.062 instead of 0.029).
- **US sample from 1983** (listed futures only): H1 is no longer significant (p = 0.11; only the mild 1987-90 and
  2007-08 regimes remain), and H2 becomes significant (+0.069, p = 0.025).

## Further analyses

- **H1 by episode** (US research): 1972-74 +0.62% a month, 1977-80 +0.11%, 1987-90 +0.04%, 2007-08 +0.30%; H1 stays
  significant without any one of them. Figure 2 (`figures/fig2_regimes.png`) shows each regime's real returns, in
  all three samples.
- **Other inflation measures**: the gain is clear while inflation rises or surprises, not in high but falling
  inflation (US research: any month with inflation of 5% or more, p = 0.17).
- **Correlation with equities by decade**: L rose from -0.18 in the 1970s to 0.25 in the 2000s, 0.47 in the 2010s
  and 0.32 in the 2020s (US), and 0.21 to 0.36 in Poland; T stayed between -0.21 and 0.13 in every decade.
- **Rebalancing**: the diversification return of the equal-weight sleeve is about 3.6% a year (US research); a
  yearly rebalance did better than a monthly one within the year, but let single markets grow past UCITS limits.

## UCITS

| Share of months in which one commodity exceeds 20% of the sleeve after leverage | 1970-2009 | 2010-2026 | 2002-2026 |
|---|---|---|---|
| L, uncapped equal weight | 21% | 0% | 0% |
| L0_ucits (20%-capped index) | 0% | 0% | 0% |
| T | 25% (8% even beyond the 35% exception) | 3% | 2% |
| M | 6% | 1% | 1% |

With today's breadth of markets an equal-weight long-only index meets the 20/35 rule on its own; a trend index
needs a cap, but the cap binds rarely after 2009.

## Limitations

- Few inflation episodes: four in the US research sample, one in the US holdout, one in Poland. The H1 test has a
  power of 0.43 in the US holdout and 0.69 in Poland even for an effect as large as Neville et al.'s.
- The 1970s carry H1, and before 1982 the equity and bond futures are a proxy history.
- The 27 markets are contracts that survived; defunct contracts are missing (Qiao and Rouwenhorst 2026).
- The Polish bond leg is a synthetic par bond built from monthly average yields; it tracks TBSP.Index with a
  correlation of 0.76 and a tracking error of 4.7% a year (2007-2026).
- Costs are modelled, not observed; the roll cost of a published index is priced (V2), not measured.
- October 2025 US CPI was not published; it is interpolated.
- After April 2024 the roll-day returns of WTI and heating oil, about 12 a year each, are missing and count as zero.

## Corrections

**2 January 2027.** The README answered "Yes" although the lead of trend over cash is uncertain after 2010 and in Poland
once trades are made one session later. It now answers "Probably, but the edge is small" and says with which bootstrap
block lengths the interval includes zero. No result changed.

**29 December 2026.** The comparison with cash gave trend the close from which its signal is computed. With trades one
session later its lead over cash falls from 0.44 to 0.39 pp a year in the US after 2010 and from 0.43 to 0.37 pp in Poland,
and both 95% intervals then include zero ([comparison with cash](#against-the-same-weight-in-cash)). The texts now say so.
No earlier result changed.

**26 December 2026.** The texts credited trend with the whole fall of the drawdown, in Poland from 46.5% to 41.1%, and
rested the case for it on protection. The same weight in cash gives 42.3%. The
[comparison with cash](#against-the-same-weight-in-cash) was added, and the case now rests on the return. No earlier
result changed.

**25 December 2026.** The returns of WTI and heating oil that the futures file lacks were filled in
([Samples](#samples)), and all three samples were run again, the US holdout and Poland with `--force`; their markers
record it. No rule or parameter changed. What moved most:

| | Before | Now |
|---|---|---|
| V4, variants that beat B in StepM: US 1970-2009 / Poland | 18 of 24 / 18 of 48 | 19 of 24 / 8 of 48 |
| SPA, p: US 2010-2026 / Poland | 0.069 / 0.028 | 0.086 / 0.035 |
| H5 for T in Poland, Holm p: main run / trades one session later | 0.024 / 0.047 | 0.029 / 0.062 |
| H1, US 2010-2026 | +0.18% a month, p = 0.084 | +0.19%, p = 0.082 |
| H2, US 1970-2009 | +0.053, p = 0.061 | +0.052, p = 0.064 |

No Sharpe ratio of a headline portfolio changed in the second decimal, and every hypothesis keeps its verdict. The
evidence that trend beats B in Poland is weaker than it looked: before the correction 18 variants passed StepM, two of
them trend with static scaling; now 8 do, none of them trend with static scaling.

## What this means for a portfolio manager

**How much.** 10% is a sound default and up to 20% was better still in every sample for the trend and mixed sleeves
(Figure 1); the grid stops at 20%, so nothing here supports more. A long-only sleeve beyond 10% added nothing to the
Sharpe ratio after 2009. A risk budget does not bind at these weights: a 10% trend sleeve with static scaling carried at
most 1.1% of the portfolio's variance, and equities 87-96%.

**Which form.** Trend following, or the mix. Both cushioned a 60/40 portfolio about as well as cash and earned more than
cash in all three samples, trend 0.4 to 1.1 points a year. The lead of trend after 2010 and in Poland is small enough that
trading one session later makes it uncertain. If smaller falls are the only aim, less in stocks and bonds does most of the
job without futures. StepM found trend and mix variants beating B in the US research sample
and, by a small margin, in Poland, but no long-only variant with static scaling anywhere. A long-only index is
inflation insurance, not a return engine: it pays when inflation surprises upward, as in 1973-74 or 2021-22, and
costs a little otherwise. The mix holds both and was never the worst of the three. Trend did not beat long-only
significantly on its own (H2), so the case for it rests on its return against cash first and on StepM second.
EWMA scaling helped trend in two samples of three but made its worst month worse in 1975; static scaling is the
safer default.

**Which hedge policy (Poland).** Leaving the USD exposure of the sleeve unhedged lowered tail losses (H4) and lost
less in each of the four crises of the Polish 60/40 (Figure 3), because the zloty tends to fall when WIG falls. The
hedged version earned more over 2002-2026 (7.02 against 6.76 per zloty): hedging collected the gap between PLN and
USD interest rates (2.3 percentage points a year on average), and the zloty gained 9% on the dollar over the
period. Unhedged suits a sleeve held as protection; hedged suits one held for return. Partial hedges were not
tested.

**What a UCITS fund can hold.** Not single commodities: only diversified commodity indices that meet ESMA's 20/35
rule, through swaps or ETCs on such indices. A capped equal-weight index (L0_ucits) complied in every month and kept
its inflation hedge in the US research sample even after a 3.6% yearly roll drag, but after 2009 its gain was not
significant. A trend sleeve has to come as a capped trend index; after 2009 the cap would have bound in 2-3% of
months.

Not investment advice.
