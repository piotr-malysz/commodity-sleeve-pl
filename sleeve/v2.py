"""Plan v2 (PLAN_v2.md): turning-point trend and the roll cost of an index product. Runs only once PLAN_v2.md is
registered; cli.py checks that before calling `run`."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import evaluate
from .analysis import Sample, SampleInputs
from .config import Config
from .data import month_end_values, monthly_returns
from .sleeves import _own, assemble, daily_returns, scaled, to_holding_month

FAST_SESSIONS = 21                       # one month, the fast signal of Garg et al. (2021)
ROLL_DRAG_BPS = (0, 100, 200, 360)       # extra yearly drag of an index product; 360 = Mou's GSCI-roll estimate


def _signals(lvl: pd.DataFrame, cfg: Config, fast: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    logp = np.log(lvl)
    slow = month_end_values(_own(logp, lambda s: np.sign(s.diff(cfg.trend_lookback))))
    quick = month_end_values(_own(logp, lambda s: np.sign(s.diff(fast))))
    vol = month_end_values(_own(logp, lambda s: s.diff().ewm(span=cfg.market_vol_span,
                                                             min_periods=cfg.market_vol_span).std() * np.sqrt(252.0)))
    return slow, quick, vol


def trend_blend_raw(lvl: pd.DataFrame, cfg: Config, fast: int = FAST_SESSIONS) -> pd.DataFrame:
    """T with a blended signal: per market the average of the signs of the 12-month and the 1-month change, so a
    market is flat when the two disagree (Garg, Goulding, Harvey and Mazzoleni 2021). Same equal-risk sizing as T."""
    slow, quick, vol = _signals(lvl, cfg, fast)
    sig = 0.5 * (slow + quick)
    ok = slow.notna() & quick.notna() & vol.notna() & (vol > 0)
    n = ok.sum(axis=1)
    w = (sig / vol).where(ok, 0.0).div(n.replace(0, np.nan), axis=0).fillna(0.0)
    return to_holding_month(w)


def disagreement_months(lvl: pd.DataFrame, cfg: Config, fast: int = FAST_SESSIONS) -> pd.Series:
    """Holding months whose decision saw opposite slow and fast signs in more than half of the markets."""
    slow, quick, _ = _signals(lvl, cfg, fast)
    both = slow.notna() & quick.notna() & (slow != 0) & (quick != 0)
    share = ((slow != quick) & both).sum(axis=1) / both.sum(axis=1).replace(0, np.nan)
    return to_holding_month((share > 0.5).to_frame("m"))["m"].astype(bool)


def with_blend(inp: SampleInputs, lvl: pd.DataFrame, cfg: Config) -> SampleInputs:
    """The inputs with the static T_blend sleeve added."""
    r_daily, r_monthly = daily_returns(lvl), monthly_returns(month_end_values(lvl))
    wb = scaled(trend_blend_raw(lvl, cfg), r_daily, cfg, "static")
    return replace(inp, sleeves={**inp.sleeves, "Tb_static": assemble("Tb_static", wb, r_monthly, inp.sectors)})


def run(inp: SampleInputs, cfg: Config, lvl: pd.DataFrame) -> dict[str, object]:
    s = Sample(with_blend(inp, lvl, cfg), cfg)
    c, w = s.cfg, s.cfg.headline_weight
    mode = "hedged" if s.inp.is_pln else "usd"
    kw = {"n_boot": c.n_boot, "seed": c.seed}
    bt, bb = s.with_sleeve("T_static", w, mode), s.with_sleeve("Tb_static", w, mode)
    cv = lambda x: evaluate.cvar_loss(x, c.cvar_alpha)  # noqa: E731
    out: dict[str, object] = {
        "V1a_cvar_blend_minus_T": evaluate.paired_stat_diff(bb, bt, cv, c.mean_block, **kw),
        "V1b_sharpe_blend_minus_T": evaluate.ledoit_wolf(s.excess(bb), s.excess(bt), c.lw_block, **kw),
    }
    dis = disagreement_months(lvl, c).reindex(s.months).fillna(False).astype(bool)
    st, sb = s.sleeve("T_static", mode), s.sleeve("Tb_static", mode)
    out["V1_disagreement_months"] = {"months": int(dis.sum()), "T_mean_monthly": float(st[dis].mean()),
                                     "Tb_mean_monthly": float(sb[dis].mean()),
                                     "T_worst": float(st.min()), "Tb_worst": float(sb.min())}
    b = s.baseline()
    rows = []
    for drag in ROLL_DRAG_BPS:
        bl = s.with_sleeve("L0_ucits", w, mode, fee_bps=float(drag))
        h1 = evaluate.mean_over_mask(s.real(bl) - s.real(b), s.regime_mask(), c.mean_block, **kw)
        rows.append({"drag_bps": drag, "h1_diff_monthly": h1["mean"], "h1_ci_low": h1["ci_low"],
                     "h1_ci_high": h1["ci_high"], "h1_p_one_sided": h1["p_one_sided"],
                     "sharpe_B_plus_L0_ucits": evaluate.sharpe(s.excess(bl)), "sharpe_B": evaluate.sharpe(s.excess(b))})
    out["V2_roll_drag"] = pd.DataFrame(rows)
    return out
