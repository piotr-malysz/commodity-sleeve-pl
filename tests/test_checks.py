"""The registered checks: AQR cross-check, block lengths, trades one session later, the US sample from 1983."""

import io
from datetime import datetime

import numpy as np
import openpyxl
import pandas as pd
import pytest

from sleeve import analysis, data
from sleeve.evaluate import optimal_block_length
from sleeve.sleeves import Sleeve, lagged_gross, relag

from .conftest import synthetic_prices
from .test_analysis import CFG, _inputs


def _ar1(n: int, phi: float, seed: int) -> np.ndarray:
    e = np.random.default_rng(seed).normal(size=n)
    x = np.empty(n)
    x[0] = e[0]
    for t in range(1, n):
        x[t] = phi * x[t - 1] + e[t]
    return x


def test_optimal_block_length_matches_arch():
    # reference values from arch 9.0.0, arch.bootstrap.optimal_block_length, on the same series
    ar = optimal_block_length(_ar1(400, 0.6, 7))
    assert ar["stationary"] == pytest.approx(10.14330069768747, rel=1e-12)
    assert ar["circular"] == pytest.approx(11.611180775143996, rel=1e-12)
    wn = optimal_block_length(np.random.default_rng(3).normal(size=300))
    assert wn["stationary"] == pytest.approx(2.0069233572085405, rel=1e-12)
    with pytest.raises(ValueError):
        optimal_block_length(np.arange(5.0))


def _aqr_workbook() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws["A1"] = "AQR Capital Management, LLC - Commodities for the Long Run: Index Level Data, Monthly"
    ws.cell(row=11, column=2, value="Excess return of equal-weight commodities portfolio")
    ws.cell(row=11, column=3, value="Excess spot return of equal-weight commodities portfolio")
    rows = [("1877-02-28", 0.01, 9.0), ("1877-03-30", -0.02, 9.0), (datetime(2025, 5, 30), 0.03, 9.0)]
    for i, (d, x, y) in enumerate(rows, start=12):
        ws.cell(row=i, column=1, value=d)
        ws.cell(row=i, column=2, value=x)
        ws.cell(row=i, column=3, value=y)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_parse_aqr_xlsx_reads_the_equal_weight_column():
    s = data.parse_aqr_xlsx(_aqr_workbook())
    assert list(s.index.astype(str)) == ["1877-02", "1877-03", "2025-05"]  # string and datetime dates both read
    assert list(s) == [0.01, -0.02, 0.03]


def test_lagged_gross_holds_old_weights_for_the_first_session():
    idx = pd.to_datetime(["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04", "2020-02-28",
                          "2020-03-02", "2020-03-31"])
    # +10% on the first session of February, flat after it; +5% from March's first session to its end
    lvl = pd.DataFrame({"a": [100, 100, 110, 110, 110, 110, 115.5]}, index=idx, dtype=float)
    w = pd.DataFrame({"a": [1.0, 0.0]}, index=pd.PeriodIndex(["2020-02", "2020-03"], freq="M"))
    g = lagged_gross(w, lvl)
    # February: the first session is still held at January's weight (none); March: first session at February's
    # weight (1.0, flat), the rest at March's weight (0.0)
    assert g.loc[pd.Period("2020-02")] == pytest.approx(0.0)
    assert g.loc[pd.Period("2020-03")] == pytest.approx(0.0)
    w2 = pd.DataFrame({"a": [0.0, 1.0]}, index=w.index)
    g2 = lagged_gross(w2, lvl)
    assert g2.loc[pd.Period("2020-03")] == pytest.approx(0.05)  # March's weight from the first close on
    sl = Sleeve("x", w2, g2, g2 * 0, g2 * 0, g2 * 0)
    assert relag({"x": sl}, lvl)["x"].gross.equals(g2.rename("x"))
    with pytest.raises(NotImplementedError):
        lagged_gross(w, lvl, sessions=2)


@pytest.mark.parametrize("pln", [False, True])
def test_sensitivities_and_summary(sectors, monkeypatch, pln):
    prices = synthetic_prices(n_days=3200)
    inp = _inputs(prices, sectors, pln=pln)
    months = prices.index.to_period("M").unique()
    inp.aqr = pd.Series(np.random.default_rng(5).normal(0, 0.04, len(months)), index=months)
    monkeypatch.setattr(analysis, "US_LISTED_FROM", str(months[60]))  # inside the synthetic window
    lagged = analysis.replace(inp, sleeves=relag(inp.sleeves, prices))
    sens = analysis.sensitivities(inp, CFG, lagged)
    assert set(sens) == {"from_1983", "blocks_3", "blocks_12", "trade_lag_1"}
    assert sens["from_1983"]["months"][0] == str(months[60])
    assert {"H1", "H2", "H6"} <= set(sens["blocks_12"]["hypotheses"])
    out = analysis.run_sample(inp, CFG)
    assert {"corr_L0", "corr_L_static", "months", "source"} <= set(out["aqr_check"])
    assert set(out["pw_blocks"]["series"]) >= {"H1: real(B+L) - real(B)", "T sleeve"}
    summary = analysis.sensitivity_summary(out["hypotheses"], out["spa"], sens)
    assert summary["statistic"].iloc[-1] == "SPA (p_consistent)"
    h2 = summary.set_index("statistic").loc["H2"]
    assert h2["main_estimate"] == pytest.approx(out["hypotheses"]["H2"]["diff"])
    assert h2["blocks_3_estimate"] == pytest.approx(h2["main_estimate"])  # blocks change intervals, not estimates
    assert not np.isclose(h2["trade_lag_1_estimate"], h2["main_estimate"])
