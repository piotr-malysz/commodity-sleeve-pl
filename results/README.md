# Results

Written by `sleeve run`; read with [DETAILS.md](../DETAILS.md). One folder per sample:

| Folder | Sample | Status |
|---|---|---|
| `us_research/` | US, 1970-01 to 2009-12 | research sample, can be rerun |
| `us_holdout/` | US, 2010-01 to 2026-06 | scored once on 2026-12-19 (`.scored_us_holdout`) |
| `pl/` | Poland, 2002-02 to 2026-06 | scored once on 2026-12-19 (`.scored_pl`) |

`check_signal.json` is the reproduction of the trend benchmark of commodity-momentum-analysis. The `.scored_*` files
record when each score-once sample was scored and the commit of the code that scored it, and any later read of the
sample (the descriptive measures of 2026-12-20).

Variants are named `sleeve_scaling|weight|currency`: for example `T_static|0.10|usd` is B + 10% trend sleeve with
static scaling, in a US sample. B is the 60/40 baseline. The currency is `usd` in the US samples, and `hedged` or
`unhedged` (the sleeve's dollar exposure against the zloty) in Poland. Returns and differences are monthly fractions unless a column says
`annual`; p-values are one-sided where the column says so.

## In each sample folder

| File | Contents | PLAN.md |
|---|---|---|
| `months.json` | first month, last month, number of months | Samples |
| `grid.csv` | every variant: return, volatility, Sharpe, CVaR(5%), drawdown, worst month, real return in regimes, return in crises, the sleeve's tail correlation and outliers | Hypotheses, "Reported without a threshold" |
| `hypotheses.json` | H1-H6: estimate, confidence interval, p-value | Hypotheses |
| `spa.json` | Hansen's SPA test over the grid against B | Hypotheses, "Search over the grid" |
| `power.json` | power of the H1 test at Neville et al.'s premium and at half of it | Power |
| `regimes.csv` | inflation regimes: start, peak, trough, inflation at start and peak, months | Regimes and crises |
| `crises.csv` | falls of B of more than 10% from a peak: peak, trough, depth, recovery | Regimes and crises |
| `costs.csv` | Sharpe ratio of the headline variants at 0x, 1x and 2x costs and 0, 50 and 100 bp fees | Costs, H6 |
| `ucits.csv` | ESMA 20/35 checks of each sleeve as an index | UCITS constraints |
| `mix_sensitivity.csv` | the same comparisons with 40% equities instead of 60% | Portfolios |
| `aqr_check.json` | correlation of L0 and L with AQR's equal-weight index | Checks |
| `pw_blocks.csv` | Politis-White block lengths of the tested series | Checks |
| `price_index_months_interpolated.json` | price-index months filled by interpolation (October 2025 US CPI) | log, 2026-12-19 |
| `descriptive.csv` | every variant: each leg's share of the portfolio's variance, the sleeve's turnover and costs, the portfolio's cost drag (computed 2026-12-20) | Hypotheses, "Reported without a threshold"; Evaluation |
| `descriptive_check.json` | the recomputed Sharpe ratio and volatility of every variant against `grid.csv` | log, 2026-12-20 |
| `bond_tracking_vs_tbsp.json` | Poland only: the synthetic bond leg against TBSP.Index | Data |

## Subfolders

| Folder | Contents |
|---|---|
| `sensitivity/` | the registered checks: `blocks_3/`, `blocks_12/` (bootstrap block length), `trade_lag_1/` (trades one session later), `from_1983/` (US research only, listed futures only); `summary.csv` sets each test beside the main run |
| `exploratory/` | not pre-registered: `h1_by_episode.csv`, `inflation_measures.csv` (its slope on the inflation surprise is V3 of plan v2), `correlation_by_decade.csv`, `stepm.csv` (Romano-Wolf StepM over the grid; V4 of plan v2), `rebalancing.json` |
| `v2/` | plan v2: `V1a_cvar_blend_minus_T.json`, `V1b_sharpe_blend_minus_T.json`, `V1_disagreement_months.json` (blended slow and fast trend against T), `V2_roll_drag.csv` (H1 and Sharpe of the capped index at 0-360 bp yearly roll drag) |

In the US research sample, `exploratory/` and V3 and V4 were computed after the first run, so their p-values there
are exploratory; in the US holdout and Poland, V1-V4 were registered before scoring.
