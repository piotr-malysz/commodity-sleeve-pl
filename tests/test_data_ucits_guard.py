import json

import numpy as np
import pandas as pd
import pytest

from sleeve import data, guard, ucits


def test_parse_fred_csv():
    s = data.parse_fred_csv(b"observation_date,TB3MS\n2020-01-01,1.5\n2020-02-01,.\n2020-03-01,0.3\n")
    assert list(s.index.astype(str)) == ["2020-01", "2020-03"] and s.iloc[-1] == 0.3


def test_parse_nbp_json():
    payload = json.dumps({"rates": [{"effectiveDate": "2002-01-02", "mid": 3.948},
                                    {"effectiveDate": "2002-01-03", "mid": 3.9574}]}).encode()
    s = data.parse_nbp_json(payload)
    assert s.index[0] == pd.Timestamp("2002-01-02") and s.iloc[1] == 3.9574


def test_parse_eurostat_json():
    payload = json.dumps({"id": ["freq", "unit", "coicop18", "geo", "time"], "size": [1, 1, 1, 1, 3],
                          "dimension": {"time": {"category": {"index": {"1996-01": 0, "1996-02": 1, "1996-03": 2}}}},
                          "value": {"0": 27.95, "2": 28.81}}).encode()
    s = data.parse_eurostat_json(payload)
    assert list(s.index.astype(str)) == ["1996-01", "1996-03"] and s.iloc[0] == 27.95


@pytest.mark.parametrize("header", ["Date,Open,High,Low,Close,Volume", "Data,Otwarcie,Najwyzszy,Najnizszy,Zamkniecie,Wolumen"])
def test_parse_stooq_csv(header):
    s = data.parse_stooq_csv(f"{header}\n2020-01-02,1,2,0.5,1.5,10\n2020-01-03,1,2,0.5,1.6,10\n".encode())
    assert s.iloc[-1] == 1.6 and s.index[0] == pd.Timestamp("2020-01-02")


def test_cash_return_uses_last_months_rate():
    rate = pd.Series([12.0, 0.0], index=pd.period_range("2020-01", periods=2, freq="M"))
    cash = data.rate_to_cash_return(rate)
    assert cash.loc[pd.Period("2020-02", freq="M")] == pytest.approx(1.12 ** (1 / 12) - 1)


def test_manifest_records_sha(tmp_path):
    m = tmp_path / "manifest.json"
    digest = data.record("x.csv", "test", b"abc", manifest=m)
    assert json.loads(m.read_text())["x.csv"]["sha256"] == digest == data.sha256_of(b"abc")


def test_cap_shares():
    s = ucits.cap_shares(np.array([0.5, 0.3, 0.1, 0.05, 0.05, 0.0]))
    assert s.sum() == pytest.approx(1.0) and s.max() <= 0.20 + 1e-12
    e = ucits.cap_shares(np.array([0.5, 0.3, 0.1, 0.05, 0.05]), exception_cap=0.35)
    assert e.max() <= 0.35 + 1e-12 and np.sort(e)[-2] <= 0.20 + 1e-12 and e.sum() == pytest.approx(1.0)
    with pytest.raises(ValueError):
        ucits.cap_shares(np.array([0.6, 0.4]))


def _two_markets(rho, n=1700, seed=0):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n, 2))
    r = np.column_stack([z[:, 0], rho * z[:, 0] + np.sqrt(1 - rho ** 2) * z[:, 1]]) * 0.01
    idx = pd.bdate_range("2000-01-03", periods=n)
    return pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), index=idx)


def test_para_51_correlation_rule():
    hi = _two_markets(0.95).set_axis(["wti_crude", "brent_crude"], axis=1)
    lo = _two_markets(0.2, seed=1).set_axis(["wheat", "kc_wheat"], axis=1)
    r = pd.concat([hi, lo], axis=1).pct_change()
    f_hi, f_lo = ucits.not_highly_correlated(r, "wti_crude", "brent_crude"), ucits.not_highly_correlated(r, "wheat", "kc_wheat")
    assert f_hi.dropna().eq(False).all() and f_lo.dropna().eq(True).all()
    assert f_hi.isna().sum() > 0  # nothing to say before five years of correlations
    groups = ucits.commodity_groups(pd.concat([hi, lo], axis=1))
    last, first = groups.iloc[-1], groups.iloc[0]
    assert last["wti_crude"] == last["brent_crude"] and last["wheat"] != last["kc_wheat"]
    assert first["wheat"] == first["kc_wheat"]  # untestable early on: counted as one commodity


def test_concentration_and_breaches():
    w = pd.DataFrame({"a": [0.5, 0.25], "b": [-0.3, 0.25], "c": [0.2, 0.25], "d": [0.0, 0.25]},
                     index=pd.period_range("2010-01", periods=2, freq="M"))
    sectors = {"a": "energy", "b": "energy", "c": "metals", "d": "grains"}
    conc = ucits.concentration(w, sectors)
    assert conc["max_single"].iloc[0] == pytest.approx(0.5) and conc["max_sector"].iloc[0] == pytest.approx(0.8)
    assert list(ucits.breaches(conc)) == [True, True]
    groups = pd.DataFrame({"a": "a", "b": "a", "c": "c", "d": "d"}, index=w.index)
    merged = ucits.concentration(w, sectors, groups)
    assert merged["max_single"].iloc[0] == pytest.approx(0.8) and merged["commodities"].iloc[0] == 2
    levered = ucits.concentration(2.0 * w.iloc[[1]], sectors)
    assert levered["max_single"].iloc[0] == pytest.approx(0.5) and levered["max_share_of_gross"].iloc[0] == 0.25


def test_capped_weights():
    idx = pd.period_range("2010-01", periods=2, freq="M")
    wide = pd.DataFrame([[0.4, -0.2, 0.1, 0.1, 0.1, 0.1], [0.5, 0.5, 0.0, 0.0, 0.0, 0.0]], columns=list("abcdef"),
                        index=idx)
    capped = ucits.capped_weights(wide)
    sectors = {c: "energy" for c in wide.columns}
    assert not ucits.breaches(ucits.concentration(capped.iloc[[0]], sectors)).any()
    assert capped.iloc[0].abs().sum() == pytest.approx(1.0) and capped["b"].iloc[0] < 0
    assert capped.iloc[1].isna().all()  # two commodities cannot meet a 20% cap
    groups = pd.DataFrame({"a": "a", "b": "a", "c": "c", "d": "d", "e": "e", "f": "f"}, index=idx)
    g = ucits.capped_weights(wide.iloc[[0]], groups)
    assert (g[["a", "b"]].abs().sum(axis=1).iloc[0]) == pytest.approx(0.2)
    assert g["a"].iloc[0] / g["b"].iloc[0] == pytest.approx(-2.0)  # members scaled together


def test_guard_blocks_drafts_and_second_scoring(tmp_path):
    plan = tmp_path / "PLAN.md"
    plan.write_text("# Plan\n\n**DRAFT of today.** Not yet.\nMore.\n\n## Question\n")
    with pytest.raises(guard.PlanNotRegistered):
        guard.require_registered(plan)
    plan.write_text("# Plan\n\nRegistered on 2026-12-20. The word DRAFT may appear later.\n")
    guard.require_registered(plan)
    res = tmp_path / "results"
    guard.require_unscored("us_holdout", results=res)
    guard.mark_scored("us_holdout", results=res)
    with pytest.raises(guard.AlreadyScored):
        guard.require_unscored("us_holdout", results=res)
    guard.require_unscored("us_holdout", force=True, results=res)
    guard.require_unscored("us_research", results=res)  # research may be rerun
