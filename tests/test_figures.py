"""The three README figures draw from synthetic samples and write their data beside them."""

import pandas as pd

from sleeve import analysis, cash, figures

from .conftest import synthetic_prices
from .test_analysis import CFG, _inputs


def test_write_all(sectors, tmp_path):
    prices = synthetic_prices(n_days=3200)
    us = analysis.Sample(_inputs(prices, sectors, pln=False), CFG)
    pl = analysis.Sample(_inputs(prices, sectors, pln=True), CFG)
    grids = {k: pd.concat([analysis.grid(s), cash.table(s).query("sleeve == 'cash'")])
             for k, s in (("US", us), ("Poland", pl))}
    out = figures.write_all(grids, {"US": "usd", "Poland": "hedged"}, {"US": us, "Poland": pl}, pl, tmp_path)
    assert all(p.exists() and p.stat().st_size > 0 for p in out)
    assert {p.name for p in out if p.suffix == ".png"} == {"fig1_weights.png", "fig2_regimes.png",
                                                           "fig3_hedge_poland.png"}
    w = pd.read_csv(tmp_path / "data" / "weights.csv")
    assert list(dict.fromkeys(w["sample"])) == ["US", "Poland"]  # samples keep the order given
    assert set(w["sleeve"]) == {"cash", "L", "T", "M"} and w["weight"].min() == 0.0
    assert w.groupby(["sample", "sleeve"]).size().eq(len(CFG.sleeve_weights)).all()
    cum = pd.read_csv(tmp_path / "data" / "hedge_cumulative.csv", index_col=0)
    assert list(cum.columns) == ["B", "hedged", "unhedged"]
