"""Data sources. Public series are downloaded at run time into data/ and recorded with their SHA-256 in
data/manifest.json; Stooq exports (WIG, TBSP) are read from files the user supplies. Nothing is redistributed.

Parsing is kept apart from downloading so that the tests can run on small fixtures without a network."""

from __future__ import annotations

import hashlib
import io
import json
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import COMMODITIES, EUROSTAT_HICP, FRED_SERIES, NBP_START, SEPP_SHA256, SEPP_URL

DATA_DIR = Path("data")
MANIFEST = DATA_DIR / "manifest.json"


# --------------------------------------------------------------------------------------------------- bookkeeping

def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record(name: str, source: str, payload: bytes, manifest: Path = MANIFEST) -> str:
    """Adds or replaces one entry of the manifest and returns the SHA-256 of the payload."""
    digest = sha256_of(payload)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    entries = json.loads(manifest.read_text()) if manifest.exists() else {}
    entries[name] = {"source": source, "sha256": digest, "bytes": len(payload),
                     "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    manifest.write_text(json.dumps(entries, indent=2, sort_keys=True) + "\n")
    return digest


def http_get(url: str, timeout: float = 60.0) -> bytes:
    """Plain GET with Python's default user agent (FRED drops connections from some custom agents)."""
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read()


def cached(name: str, url: str, refresh: bool = False, sha256: str | None = None) -> bytes:
    """Returns the bytes of data/<name>, downloading them first if needed; checks a pinned checksum if given."""
    path = DATA_DIR / name
    if path.exists() and not refresh:
        payload = path.read_bytes()
    else:
        payload = http_get(url)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        record(name, url, payload)
    if sha256 is not None and sha256_of(payload) != sha256:
        raise RuntimeError(f"checksum mismatch for {name}: expected {sha256}, got {sha256_of(payload)}")
    return payload


# --------------------------------------------------------------------------------------------------- parsers

def parse_sepp(payload: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(payload), index_col=0, parse_dates=True)
    return df.sort_index()


def parse_fred_csv(payload: bytes) -> pd.Series:
    """FRED's fredgraph.csv: a date column and one value column, '.' for missing. Returns a monthly PeriodIndex."""
    df = pd.read_csv(io.BytesIO(payload), na_values=["."])
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(),
                  index=pd.PeriodIndex(pd.to_datetime(df.iloc[:, 0]), freq="M"), name=df.columns[1])
    return s.dropna()


def parse_nbp_json(payload: bytes) -> pd.Series:
    rates = json.loads(payload)["rates"]
    return pd.Series([r["mid"] for r in rates], index=pd.to_datetime([r["effectiveDate"] for r in rates]),
                     name="usdpln", dtype=float)


def parse_eurostat_json(payload: bytes) -> pd.Series:
    """JSON-stat 2.0 for one geo, one item, one unit: the value keys are positions on the time dimension."""
    d = json.loads(payload)
    sizes = d["size"]
    if int(np.prod(sizes)) != sizes[d["id"].index("time")]:
        raise ValueError("expected a single series (one value on every dimension but time)")
    pos = d["dimension"]["time"]["category"]["index"]
    values = d["value"]
    out = {pd.Period(t, freq="M"): float(values[str(i)]) for t, i in pos.items() if str(i) in values}
    return pd.Series(out, name="hicp").sort_index()


def parse_stooq_csv(payload: bytes) -> pd.Series:
    """A Stooq daily export with English (Date, Close) or Polish (Data, Zamkniecie) headers."""
    df = pd.read_csv(io.BytesIO(payload))
    cols = {c.strip().lower(): c for c in df.columns}
    date_col = cols.get("date") or cols.get("data")
    close_col = cols.get("close") or cols.get("zamkniecie") or cols.get("zamknięcie")
    if date_col is None or close_col is None:
        raise ValueError(f"unrecognised Stooq columns: {list(df.columns)}")
    s = pd.Series(pd.to_numeric(df[close_col], errors="coerce").to_numpy(),
                  index=pd.to_datetime(df[date_col]), name="close")
    return s.dropna().sort_index()


# --------------------------------------------------------------------------------------------------- loaders

def load_sepp(refresh: bool = False) -> pd.DataFrame:
    return parse_sepp(cached("sepp_prices.csv", SEPP_URL, refresh, sha256=SEPP_SHA256))


def load_fred(key: str, refresh: bool = False) -> pd.Series:
    sid = FRED_SERIES[key]
    return parse_fred_csv(cached(f"fred_{sid}.csv", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}",
                                 refresh))


def load_hicp_pl(refresh: bool = False) -> pd.Series:
    e = EUROSTAT_HICP
    url = (f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{e['dataset']}"
           f"?geo={e['geo']}&coicop18={e['coicop18']}&unit={e['unit']}&format=JSON")
    return parse_eurostat_json(cached(f"eurostat_{e['dataset']}_{e['geo']}.json", url, refresh))


def load_usdpln(end: str | None = None, refresh: bool = False) -> pd.Series:
    """Daily NBP mid fixings, requested in 90-day windows."""
    path = DATA_DIR / "nbp_usdpln.csv"
    if path.exists() and not refresh:
        s = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
        return s.rename("usdpln")
    start = date.fromisoformat(NBP_START)
    stop = date.fromisoformat(end) if end else date.today()
    parts, chunks = [], []
    while start <= stop:
        upto = min(start + timedelta(days=89), stop)
        url = f"https://api.nbp.pl/api/exchangerates/rates/a/usd/{start}/{upto}/?format=json"
        try:
            payload = http_get(url)
        except urllib.error.HTTPError as exc:  # 404 means no fixing in the window (holidays)
            if exc.code != 404:
                raise
        else:
            chunks.append(payload)
            parts.append(parse_nbp_json(payload))
        start = upto + timedelta(days=1)
    s = pd.concat(parts).sort_index()
    s = s[~s.index.duplicated()]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    s.to_csv(path)
    record("nbp_usdpln.csv", "https://api.nbp.pl (table A, USD)", path.read_bytes())
    return s


def load_stooq_file(path: str | Path, name: str) -> pd.Series:
    payload = Path(path).read_bytes()
    record(f"stooq_{name}.csv", f"local file {Path(path).name}", payload)
    return parse_stooq_csv(payload).rename(name)


def commodity_prices(prices: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Positive closes of the commodity universe, one column per market, and each market's sector."""
    out, sectors = {}, {}
    for name, (col, sector) in COMMODITIES.items():
        if col not in prices.columns:
            continue
        s = prices[col].dropna()
        out[name] = s[s > 0]
        sectors[name] = sector
    return pd.DataFrame(out).sort_index(), sectors


def coverage(series: dict[str, pd.Series | pd.DataFrame]) -> pd.DataFrame:
    """First and last dates only: what may be printed before the plan is registered."""
    rows = []
    for name, s in series.items():
        if isinstance(s, pd.DataFrame):
            for c in s.columns:
                v = s[c].dropna()
                rows.append({"series": f"{name}:{c}", "first": v.index.min(), "last": v.index.max(), "n": len(v)})
        else:
            v = s.dropna()
            rows.append({"series": name, "first": v.index.min(), "last": v.index.max(), "n": len(v)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------------- monthly helpers

def month_end_values(s: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    """Last available observation in each calendar month (per column), on a monthly PeriodIndex."""
    return s.groupby(s.index.to_period("M")).last()


def monthly_returns(levels_m: pd.Series | pd.DataFrame) -> pd.Series | pd.DataFrame:
    return levels_m.pct_change(fill_method=None)


def rate_to_cash_return(rate_pct: pd.Series) -> pd.Series:
    """Cash return of month m from the annual rate (in percent) of month m - 1, known when month m starts."""
    r = (1.0 + rate_pct / 100.0) ** (1.0 / 12.0) - 1.0
    return r.shift(1, freq="M") if isinstance(r.index, pd.PeriodIndex) else r.shift(1)


def inflation_monthly(cpi: pd.Series) -> pd.Series:
    return cpi.pct_change(fill_method=None)
