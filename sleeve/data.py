"""Data sources. Every series is downloaded at run time into data/ and recorded with its SHA-256 in
data/manifest.json. Nothing is redistributed. WIG comes from GPW Benchmark, the index administrator; TBSP.Index from
the BondSpot archive.

Parsing is kept apart from downloading so that the tests can run on small fixtures without a network."""

from __future__ import annotations

import hashlib
import html as html_lib
import http.client
import io
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from .config import AQR_URL, COMMODITIES, EUROSTAT_HICP, FRED_SERIES, NBP_START, SEPP_SHA256, SEPP_URL

DATA_DIR = Path("data")
MANIFEST = DATA_DIR / "manifest.json"
# Settlements behind the returns that the Sepp file lacks for WTI, heating oil and RBOB (EIA, contracts 1 and 2)
ROLL_RETURNS = Path(__file__).with_name("roll_returns.csv")


# --------------------------------------------------------------------------------------------------- bookkeeping

def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record(name: str, source: str, payload: bytes, manifest: Path | None = None) -> str:
    """Adds or replaces one entry of the manifest and returns the SHA-256 of the payload."""
    manifest = MANIFEST if manifest is None else manifest
    digest = sha256_of(payload)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    entries = json.loads(manifest.read_text()) if manifest.exists() else {}
    entries[name] = {"source": source, "sha256": digest, "bytes": len(payload),
                     "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    manifest.write_text(json.dumps(entries, indent=2, sort_keys=True) + "\n")
    return digest


def http_get(url: str, timeout: float = 60.0, attempts: int = 3) -> bytes:
    """Plain GET with Python's default user agent (FRED drops connections from some custom agents), retried on
    dropped or truncated replies."""
    for i in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == attempts - 1:
                raise
            time.sleep(2.0 * (i + 1))
        except (http.client.IncompleteRead, urllib.error.URLError, ConnectionError, TimeoutError):
            if i == attempts - 1:
                raise
            time.sleep(2.0 * (i + 1))
    raise RuntimeError("unreachable")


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


def parse_gpwb_chart(payload: bytes) -> pd.Series:
    """GPW Benchmark chart-json reply: daily bars with a Unix time stamp at local (Warsaw) midnight; returns closes."""
    rows = json.loads(payload)[0]["data"]
    if not rows:
        raise ValueError("GPW Benchmark returned no data")
    warsaw = ZoneInfo("Europe/Warsaw")
    idx = pd.DatetimeIndex([datetime.fromtimestamp(r["t"], warsaw).date() for r in rows])
    s = pd.Series([float(r["c"]) for r in rows], index=idx, name="close")
    return s[~s.index.duplicated(keep="last")].sort_index()


def _page_text(payload: bytes) -> str:
    h = payload.decode("utf-8", "ignore")
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", h)))


def parse_tbsp_month_dates(payload: bytes) -> list[str]:
    """Session dates (YYYYMMDD) listed in a month view of the BondSpot TBSP.Index archive."""
    return sorted(set(re.findall(r"tbsp_index_archiwum\?date=(\d{8})", payload.decode("utf-8", "ignore"))))


def parse_tbsp_day(payload: bytes) -> tuple[pd.Timestamp, float]:
    """Date and closing value from a day view of the archive ('Data Wartość otwarcia Wartość zamknięcia' table)."""
    m = re.search(r"Wartość zamknięcia (\d{4}-\d{2}-\d{2}) (?:[\d.,]+|-) ([\d.,]+)", _page_text(payload))
    if m is None:
        raise ValueError("no TBSP.Index value in the page")
    return pd.Timestamp(m.group(1)), float(m.group(2).replace(",", ""))


def parse_aqr_xlsx(payload: bytes) -> pd.Series:
    """Monthly excess return of AQR's equal-weight commodity futures portfolio ("Commodities for the Long Run:
    Index Level Data, Monthly"), indexed by month. Finds the header row by its column title."""
    raw = pd.read_excel(io.BytesIO(payload), sheet_name=0, header=None)
    title = "Excess return of equal-weight commodities portfolio"
    hits = [(i, j) for i in range(min(len(raw), 60)) for j in range(raw.shape[1]) if str(raw.iat[i, j]).strip() == title]
    if not hits:
        raise ValueError("AQR file: column not found")
    i, j = hits[0]
    body = raw.iloc[i + 1:, [0, j]].copy()
    body.columns = ["date", "ew_excess"]
    body["date"] = pd.to_datetime(body["date"].astype(str).str[:10], errors="coerce", format="%Y-%m-%d")
    body["ew_excess"] = pd.to_numeric(body["ew_excess"], errors="coerce")
    body = body.dropna()
    s = pd.Series(body["ew_excess"].to_numpy(), index=pd.PeriodIndex(body["date"], freq="M"), name="aqr_ew_excess")
    return s[~s.index.duplicated(keep="last")].sort_index()


# --------------------------------------------------------------------------------------------------- loaders

def fill_roll_days(prices: pd.DataFrame, path: Path = ROLL_RETURNS) -> pd.DataFrame:
    """Prices with the moves put back that the Sepp file leaves out.

    On the first session after a contract expires the file repeats the last price of WTI, heating oil and RBOB, so the
    move of that day is missing from every later price; mostly before 1994 the same happens on some days around the
    expiry. The table holds the EIA's settlement of the contract on such a day and on the session before: contract 1
    over contract 2 after an expiry (`kind` roll), contract 1 over contract 1 otherwise. Every price from that day on
    is scaled by the ratio of the two."""
    table = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    out = prices.copy()
    for col, t in table.groupby("market"):
        if col in out.columns:
            out[col] = out[col] * (t.settlement / t.before).reindex(out.index).fillna(1.0).cumprod()
    return out


def load_sepp(refresh: bool = False) -> pd.DataFrame:
    return fill_roll_days(parse_sepp(cached("sepp_prices.csv", SEPP_URL, refresh, sha256=SEPP_SHA256)))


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


def load_wig(refresh: bool = False) -> pd.Series:
    """WIG (total return: prices, dividends and subscription rights), daily closes from 16 April 1991, from the chart
    service of GPW Benchmark (gpwbenchmark.pl), the index administrator."""
    path = DATA_DIR / "gpwb_wig.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0].rename("wig")
    parts = []
    for y0 in range(1991, date.today().year + 1, 5):
        req = [{"isin": "PL9999999995", "mode": "RANGE", "from": f"{y0}-01-01", "to": f"{y0 + 4}-12-31"}]
        url = "https://gpwbenchmark.pl/chart-json.php?req=" + quote(json.dumps(req, separators=(",", ":")))
        parts.append(parse_gpwb_chart(http_get(url)))
        time.sleep(0.5)
    s = pd.concat(parts).sort_index()
    s = s[~s.index.duplicated(keep="last")].rename("wig")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    s.to_csv(path)
    record(path.name, "https://gpwbenchmark.pl/chart-json.php (ISIN PL9999999995, RANGE)", path.read_bytes())
    return s


def load_tbsp(refresh: bool = False, first: str = "2006-12", pause: float = 0.2) -> pd.Series:
    """TBSP.Index month-end closes from the BondSpot archive (bondspot.pl/tbsp_index_archiwum): for each month the
    month view gives the session dates and the day view of the last one gives the close."""
    path = DATA_DIR / "bondspot_tbsp_month_end.csv"
    partial = DATA_DIR / "bondspot_tbsp_partial.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0].rename("tbsp")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out: dict[pd.Timestamp, float] = {}
    if partial.exists():
        out = pd.read_csv(partial, index_col=0, parse_dates=True).iloc[:, 0].to_dict()
    done = {t.to_period("M") for t in out}
    base = "https://www.bondspot.pl/tbsp_index_archiwum"
    current = pd.Timestamp.today().to_period("M")
    for p in pd.period_range(first, current, freq="M"):
        if p in done and p != current:
            continue
        dates = parse_tbsp_month_dates(http_get(f"{base}?month={p.month:02d}&year={p.year}"))
        time.sleep(pause)
        dates = [d for d in dates if d[:6] == f"{p.year}{p.month:02d}"]
        for d in reversed(dates):  # last session first; step back if its page carries no value
            url = f"{base}?date={d}&month={p.month:02d}&year={p.year}"
            time.sleep(pause)
            try:
                day, close = parse_tbsp_day(http_get(url))
            except ValueError:
                continue
            if day.strftime("%Y%m%d") != d:
                raise ValueError(f"{url} returned the value for {day.date()}")
            out = {k: v for k, v in out.items() if k.to_period("M") != p}
            out[day] = close
            pd.Series(out, name="tbsp").sort_index().to_csv(partial)
            break
        else:
            if dates:
                raise ValueError(f"no TBSP.Index value for any session of {p}")
    s = pd.Series(out, name="tbsp").sort_index()
    s.index.name = "date"
    s.to_csv(path)
    partial.unlink(missing_ok=True)
    record(path.name, base, path.read_bytes())
    return s


def load_aqr(refresh: bool = False) -> pd.Series:
    """AQR equal-weight commodity portfolio, monthly excess returns, for the cross-check of L only
    (downloaded at run time, never committed, credited to AQR Capital Management, LLC)."""
    return parse_aqr_xlsx(cached("aqr_commodities_long_run.xlsx", AQR_URL, refresh))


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
    """First and last dates of each series."""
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


def regular_months(s: pd.Series) -> pd.Series:
    """The series on every month from its first to its last, missing months as NaN."""
    return s.reindex(pd.period_range(s.index.min(), s.index.max(), freq="M"))


def fill_index_gaps(index: pd.Series) -> tuple[pd.Series, list[str]]:
    """A price index with interior missing months filled by geometric interpolation between their neighbours, and
    the months filled. The change across the gap is kept exactly; only its split between the months is assumed.
    (FRED has no US CPI for October 2025: BLS collected no October data during the 2025 shutdown.)"""
    s = regular_months(index.dropna())
    missing = [str(p) for p in s.index[s.isna()]]
    if missing:
        s = np.exp(np.log(s).interpolate(method="linear", limit_area="inside"))
    return s, missing


def inflation_monthly(cpi: pd.Series) -> pd.Series:
    """Monthly change of a price index on a regular monthly index: a missing month gives NaN for itself and the
    month after, never a two-month change labelled as one."""
    return regular_months(cpi).pct_change(fill_method=None)
