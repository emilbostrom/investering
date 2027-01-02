"""Turn the sheet made by collect.gs into small tables in data/ (private, never committed), and fetch daily prices from Yahoo.
python build.py <downloaded xlsx>        reports, month-end prices and companies
python build.py --daily                  daily prices with dividends for every Swedish share"""
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data"
NAMES = {"Type": "type", "Report": "report", "Total intäkter": "revenue", "Omsättning": "sales", "Bruttoresultat": "gross", "Rörelseresultat": "ebit", "Resultat Före Skatt": "pretax",
         "Resultat Hänföring Aktieägare": "profit", "Antal Aktier": "shares", "Utdelning": "dividend", "Immateriella tillgångar": "intangible", "Materiella tillgångar": "tangible",
         "Summa Anläggningstillgångar": "fixed", "Kassa/Bank": "cash", "Summa Omsättningstillgångar": "current", "Summa Tillgångar": "assets", "Summa Eget Kapital": "equity",
         "Långfristiga skulder": "long_debt", "Kortfristiga skulder": "short_debt", "Nettoskuld": "net_debt", "Kassaf LöpandeVerk": "cfo", "Kassaf Investeringsverk": "cfi", "Kassaf Finansieringsverk": "cff",
         "FrittKassaflöde": "fcf", "Rapport slutdatum": "end", "Rapport Datum": "published", "Valuta": "currency", "Valuta konvertering": "rate", "InstrumentId": "id"}


def sheet(path):
    b = {k: pd.read_excel(path, sheet_name=k, engine="calamine") for k in ("reports", "prices", "companies")}
    r = b["reports"].rename(columns=lambda c: c.strip())[list(NAMES)].rename(columns=NAMES)
    for c in ("end", "published"):
        r[c] = pd.to_datetime(r[c], errors="coerce")
    wrong = r.published.isna() | (r.published < r.end) | (r.published > r.end + pd.Timedelta(days=250))
    r["guessed"] = wrong  # no usable date: assume four months after the year and three after a quarter
    r.loc[wrong, "published"] = r.end[wrong] + pd.to_timedelta(np.where(r.type[wrong] == "Year", 120, 90), unit="D")
    for c in r.columns.difference(["type", "report", "end", "published", "currency", "guessed"]):
        r[c] = pd.to_numeric(r[c], errors="coerce")
    r["report"] = r.report.astype(str)
    p = b["prices"].rename(columns={"InstrumentId": "id", "Date": "date", "Close": "close", "Volume": "volume"})
    p["date"] = pd.to_datetime(p.date)
    c = b["companies"][["InstrumentId", "Name", "Instrument", "Ticker", "Country", "Sector", "Market", "Branch", "ListingDate"]].rename(columns=lambda x: {"InstrumentId": "id"}.get(x, x.lower()))
    c["ticker"] = c.ticker.astype(str)
    c["listingdate"] = c.listingdate.astype(str)
    DATA.mkdir(exist_ok=True)
    for n, t in (("reports", r), ("prices", p), ("companies", c)):
        t.to_parquet(DATA / f"{n}.parquet", compression="zstd")
        print(n, len(t))
    print("reports without a usable date:", f"{wrong.mean():.0%}")


def daily():
    sys.path.insert(0, str(HERE.parent / "momentum"))
    from monthly import fetch
    from sweden_long import clean
    c = pd.read_parquet(DATA / "companies.parquet")
    c = c[(c.country == "Sverige") & (c.instrument == "Aktier")]

    def one(r):
        t = r.ticker.strip().replace(" ", "-") + ".ST"
        x = fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=1104537600&period2={int(time.time())}&interval=1d")
        try:
            y = x["chart"]["result"][0]
            q = y["indicators"]["quote"][0]
            d = pd.DataFrame({"close": q["close"], "volume": q["volume"], "total": y["indicators"]["adjclose"][0]["adjclose"]}, index=pd.to_datetime(y["timestamp"], unit="s").normalize()).dropna()
            return r.id, d[~d.index.duplicated(keep="last")]
        except (TypeError, KeyError, IndexError):
            return None

    with ThreadPoolExecutor(8) as ex:
        got = dict(x for x in ex.map(one, c.itertuples()) if x and len(x[1]) > 60)
    n = pd.concat([pd.Series(1, d.index) for d in got.values()], axis=1, sort=True).sum(axis=1)
    days = n.index[(n > .3 * n.rolling(20, center=True, min_periods=1).median()).to_numpy()]
    total, turn, fixed = {}, {}, 0
    for i, d in got.items():
        r, k = clean(d)
        fixed += k
        total[str(i)] = (1 + r.fillna(0)).cumprod().reindex(days).ffill(limit=5)
        turn[str(i)] = (d.close * d.volume).reindex(days).fillna(0)
    pd.DataFrame(total).to_parquet(DATA / "daily_total.parquet", compression="zstd")
    pd.DataFrame(turn).to_parquet(DATA / "daily_turnover.parquet", compression="zstd")
    print(len(got), "of", len(c), "shares,", len(days), "days,", fixed, "days corrected")


if __name__ == "__main__":
    daily() if "--daily" in sys.argv else sheet(sys.argv[1])
