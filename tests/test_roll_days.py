import pandas as pd
import pytest

from sleeve import data


def test_roll_returns_are_those_of_one_contract():
    payload = data.ROLL_RETURNS.read_bytes()
    assert data.sha256_of(payload) == "d5b5e33886e57e9dd1adc37747f4ae3ce0da03dbd1b8b71c5517b343b469cb26"
    table = pd.read_csv(data.ROLL_RETURNS, parse_dates=["date"]).set_index(["date", "market"])
    assert (table[["settlement", "before"]] > 0).all().all() and not table.index.duplicated().any()
    # 1 March 2022: the April heating oil contract went from 2.931 (contract 2 on 28 February) to 3.151 (contract 1)
    day = table.loc[(pd.Timestamp("2022-03-01"), "HO1 Comdty")]
    assert day.kind == "roll" and (day.before, day.settlement) == (2.931, 3.151)


def test_repeated_prices_get_the_move_of_the_contract():
    idx = pd.DatetimeIndex(["2022-02-25", "2022-02-28", "2022-03-01", "2022-03-02"])
    prices = pd.DataFrame({"HO1 Comdty": [100.0, 102.0, 102.0, 110.0], "NG1 Comdty": [50.0, 51.0, 51.0, 52.0]}, index=idx)
    filled = data.fill_roll_days(prices)
    r = filled["HO1 Comdty"].pct_change()
    assert r["2022-03-01"] == pytest.approx(3.151 / 2.931 - 1)
    assert r["2022-03-02"] == pytest.approx(110 / 102 - 1)  # the file's own return of the next session is kept
    pd.testing.assert_frame_equal(filled.loc[:"2022-02-28"], prices.loc[:"2022-02-28"])
    pd.testing.assert_series_equal(filled["NG1 Comdty"], prices["NG1 Comdty"])  # an unchanged price elsewhere stays
