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


def test_parse_gpwb_chart_uses_warsaw_dates():
    # 671752800 = 1991-04-16 00:00 CEST (first WIG session); 1577919600 = 2020-01-02 00:00 CET
    rows = [{"t": 1577919600, "o": 2, "c": 65000.5, "h": 2, "l": 2}, {"t": 671752800, "o": 1, "c": 1000, "h": 1, "l": 1}]
    s = data.parse_gpwb_chart(json.dumps([{"data": rows}]).encode())
    assert list(s.index) == [pd.Timestamp("1991-04-16"), pd.Timestamp("2020-01-02")] and s.iloc[-1] == 65000.5
    with pytest.raises(ValueError):
        data.parse_gpwb_chart(b'[{"data": []}]')


SIDEBAR = ("<div>TBSP.Index &reg; 2026-12-16 Warto&#347;&#263; otwarcia: Warto&#347;&#263;: 2278.52 "
           "Warto&#347;&#263; zamkni&#281;cia: Warto&#347;&#263;: 2277.82</div>")


def _day_page(day: str | None) -> bytes:
    table = "<h2>Dane archiwalne TBSP.Index</h2><table><tr><th>Data</th><th>Warto&#347;&#263; otwarcia</th>"
    table += "<th>Warto&#347;&#263; zamkni&#281;cia</th></tr>"
    if day:
        table += f"<tr><td>{day}</td><td>1914.47</td><td>1,912.18</td></tr>"
    return f"<html><script>var x = 'Wartość zamknięcia 1999-01-01 1 2';</script>{SIDEBAR}{table}</table></html>".encode()


def test_parse_tbsp_pages():
    month = (b'<a href="tbsp_index_archiwum?date=20191230&amp;month=12&amp;year=2019">30</a>'
             b'<a href="tbsp_index_archiwum?date=20191202&amp;month=12&amp;year=2019">2</a>')
    assert data.parse_tbsp_month_dates(month) == ["20191202", "20191230"]
    assert data.parse_tbsp_day(_day_page("2019-12-30")) == (pd.Timestamp("2019-12-30"), 1912.18)
    with pytest.raises(ValueError):  # the sidebar's current value must not be read as the archive value
        data.parse_tbsp_day(_day_page(None))


def test_load_tbsp_steps_back_and_resumes(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DATA_DIR", tmp_path)
    monkeypatch.setattr(data, "MANIFEST", tmp_path / "manifest.json")
    monkeypatch.setattr(pd.Timestamp, "today", classmethod(lambda cls: pd.Timestamp("2021-12-05")))
    months = {"11": ["20211126", "20211129", "20211130"], "12": ["20211201", "20211203"]}
    calls = []

    def fake_get(url, **_):
        calls.append(url)
        q = dict(kv.split("=") for kv in url.split("?")[1].split("&"))
        if "date" not in q:
            return "".join(f'<a href="tbsp_index_archiwum?date={d}&amp;month={q["month"]}">' for d in
                           months.get(q["month"], [])).encode()
        d = q["date"]
        return _day_page(None if d == "20211130" else f"{d[:4]}-{d[4:6]}-{d[6:]}")

    monkeypatch.setattr(data, "http_get", fake_get)
    s = data.load_tbsp(first="2021-10", pause=0)
    assert [d.date().isoformat() for d in s.index] == ["2021-11-29", "2021-12-03"]
    assert (tmp_path / "bondspot_tbsp_month_end.csv").exists() and not (tmp_path / "bondspot_tbsp_partial.csv").exists()
    assert "bondspot_tbsp_month_end.csv" in json.loads((tmp_path / "manifest.json").read_text())
    calls.clear()
    assert data.load_tbsp().equals(s) and not calls  # cached: no requests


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
    at_cap = pd.DataFrame({"max_single": [0.1 + 0.1 + 1e-16 * 4, 0.2001], "second_single": [0.2, 0.2]})
    assert at_cap["max_single"].iloc[0] > 0.2  # the rounding case met in the data (1975-76)
    assert list(ucits.breaches(at_cap)) == [False, True]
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
