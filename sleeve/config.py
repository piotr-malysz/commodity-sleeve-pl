"""Every pre-registered parameter in one place (PLAN.md). Changing a value here after registration is a change of
plan and goes under "Added after the first run (not pre-registered)"."""

from __future__ import annotations

from dataclasses import dataclass, replace

SEPP_COMMIT = "6d886c6aa755ab28354ff99d95e2ed6f3ba872b6"
SEPP_URL = (f"https://raw.githubusercontent.com/ArturSepp/TrendFollowingSystems/{SEPP_COMMIT}/"
            "src/trendfollowing/resources/futures/tf_system_data_prices.csv")
SEPP_SHA256 = "454c0292dea4d817526042ff10db9e7b35b6c5c1ebb210f97ca97a449a739ace"

# name: (column in the Sepp file, sector); the universe of commodity-momentum-analysis
COMMODITIES: dict[str, tuple[str, str]] = {
    "wti_crude": ("CL1 Comdty", "energy"), "brent_crude": ("CO1 Comdty", "energy"),
    "heating_oil": ("HO1 Comdty", "energy"), "gasoil": ("QS1 Comdty", "energy"),
    "natural_gas": ("NG1 Comdty", "energy"),
    "gold": ("GC1 Comdty", "metals"), "silver": ("SI1 Comdty", "metals"),
    "platinum": ("PL1 Comdty", "metals"), "palladium": ("PA1 Comdty", "metals"),
    "copper": ("HG1 Comdty", "metals"),
    "corn": ("C 1 Comdty", "grains"), "wheat": ("W 1 Comdty", "grains"),
    "kc_wheat": ("KW1 Comdty", "grains"), "spring_wheat": ("MWE1 Comdty", "grains"),
    "soybeans": ("S 1 Comdty", "grains"), "soymeal": ("SM1 Comdty", "grains"),
    "soyoil": ("BO1 Comdty", "grains"), "canola": ("RS1 Comdty", "grains"),
    "sugar": ("SB1 Comdty", "softs"), "white_sugar": ("QW1 Comdty", "softs"),
    "coffee": ("KC1 Comdty", "softs"), "cocoa": ("CC1 Comdty", "softs"),
    "london_cocoa": ("QC1 Comdty", "softs"), "cotton": ("CT1 Comdty", "softs"),
    "live_cattle": ("LC1 Comdty", "livestock"), "lean_hogs": ("LH1 Comdty", "livestock"),
    "feeder_cattle": ("FC1 Comdty", "livestock"),
}
US_EQUITY = "ES1 Index"
US_BOND = "TY1 Comdty"

SECTOR_COST_BPS = {"energy": 6.0, "metals": 6.0, "grains": 8.0, "softs": 10.0, "livestock": 8.0}
ROLLS_PER_YEAR = {"energy": 12, "metals": 6, "grains": 5, "softs": 5, "livestock": 6}

FRED_SERIES = {
    "us_cpi": "CPIAUCNS",
    "us_tbill": "TB3MS",
    "pl_10y": "IRLTLT01PLM156N",
    "pl_3m": "IR3TIB01PLM156N",
}
EUROSTAT_HICP = {"dataset": "prc_hicp_minr", "geo": "PL", "coicop18": "TOTAL", "unit": "I25"}
NBP_START = "2002-01-02"

SAMPLES = {
    "us_research": ("1970-01", "2009-12"),
    "us_holdout": ("2010-01", "2026-06"),
    "pl": ("2002-02", "2026-06"),
}
SCORE_ONCE = ("us_holdout", "pl")

# Registered checks (PLAN.md, "Checks", "Evaluation", "Information timing", "Data")
AQR_URL = ("https://images.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/"
           "Commodities-for-the-Long-Run-Index-Level-Data-Monthly.xlsx")
US_LISTED_FROM = "1983-01"         # ES1/TY1 before 1982 are the file author's proxy history
SENSITIVITY_BLOCKS = (3, 12)       # around the 6-month block of the main results
TRADE_LAG_SESSIONS = 1             # the sleeve's trades one session later

# UCITS index diversification, ESMA/2014/937 para 50: 20% per component, 35% for one in exceptional conditions
UCITS_SINGLE_CAP = 0.20
UCITS_EXCEPTION_CAP = 0.35


@dataclass(frozen=True)
class Config:
    equity_weight: float = 0.60
    alt_equity_weights: tuple[float, ...] = (0.40,)
    sleeve_weights: tuple[float, ...] = (0.0, 0.05, 0.10, 0.15, 0.20)
    headline_weight: float = 0.10
    vol_target: float = 0.10
    ewma_halflife: int = 63
    min_scale_days: int = 252
    trend_lookback: int = 252
    market_vol_span: int = 100
    min_history_months: int = 24
    cost_mult: float = 1.0
    roll_mult: float = 1.0
    hedge_cost_bps: float = 2.0
    implementation_fee_bps: float = 0.0
    equity_trade_bps: float = 10.0
    bond_trade_bps: float = 5.0
    bond_maturity: int = 10
    regime_threshold: float = 0.05
    regime_floor: float = 0.02
    regime_reset: float = 0.5
    regime_min_months: int = 6
    # Power check: commodities minus the 60/40 portfolio, annualised real return in US inflation regimes, from
    # Neville et al. (2021), Exhibit 2: +14% against -6%. The check also runs at half of it.
    regime_premium_annual: float = 0.20
    crisis_drawdown: float = 0.10
    tail_fraction: float = 0.10
    cvar_alpha: float = 0.05
    sigma_outlier: float = 3.0
    mean_block: float = 6.0
    lw_block: int = 6
    n_boot: int = 4999
    seed: int = 20261213

    def with_(self, **kw) -> "Config":
        return replace(self, **kw)


DEFAULT = Config()
