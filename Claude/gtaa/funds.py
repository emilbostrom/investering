"""Swedish index funds instead of ETFs: fees and daily prices from Avanza's public fund pages.

    python funds.py            download and compare each fund with its ETF
    python fund_backtest.py    backtest
"""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import data

# Avanza id. All except AZ_ZERO were found in Montrose's instrument search on 30 December 2026.
FUNDS = {"LF Sverige Index": "159608", "SEB Sverige Indexnära": "150048", "Avanza Zero": "41567", "LF USA Index": "181108", "DNB USA Index": "1509088",
         "LF Tillväxtmarknad Index": "487076", "DNB Emerging Markets Index": "", "LF Europa Index": "", "LF Japan Index": "", "LF Fastighetsfond": "350", "AMF Räntefond Lång": "",
         "LF Lång Räntefond": "", "SEB Obligationsfond SEK": "2122", "AMF Räntefond Kort": "", "PLUS Småbolag Sverige Index": ""}
LOOKUP = {"DNB Emerging Markets Index": "DNB Emerging Markets Index S", "LF Europa Index": "Länsförsäkringar Europa Index", "LF Japan Index": "Länsförsäkringar Japan Index", "AMF Räntefond Lång": "AMF Räntefond Lång",
          "LF Lång Räntefond": "Länsförsäkringar Lång Räntefond", "AMF Räntefond Kort": "AMF Räntefond Kort", "PLUS Småbolag Sverige Index": "PLUS Småbolag Sverige Index"}


def req(path, body=None):
    for k in range(4):
        try:
            r = urllib.request.Request("https://www.avanza.se/_api/" + path, data=json.dumps(body).encode() if body else None,
                                       headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=20) as f:
                return json.load(f)
        except OSError:
            if k == 3:
                raise
            time.sleep(1 + k)


def series(path):
    d = req(path).get("dataSerie", [])
    s = pd.Series({pd.Timestamp(x["x"], unit="ms", tz="UTC").tz_convert("Europe/Stockholm").tz_localize(None).normalize(): x["y"] for x in d if x["y"] is not None}, dtype=float)
    return 1 + s / 100


def fetch(name):
    i = FUNDS[name]
    if not i:
        hits = req("search/filtered-search", {"query": LOOKUP[name], "searchFilter": {"types": ["FUND"]}, "pagination": {"from": 0, "size": 5}})["hits"]
        i = next(h["orderBookId"] for h in hits if h["title"].startswith(LOOKUP[name]))
    g = req("fund-guide/guide/" + i)
    first = max(series(f"fund-guide/chart/{i}/infinity").index[0], pd.Timestamp("2001-01-01"))
    out, a, today = pd.Series(dtype=float), first, pd.Timestamp.today().normalize()
    while a < today:  # windows under a year give daily values, longer ones weekly
        z = min(a + pd.Timedelta(days=350), today)
        s = series(f"fund-guide/chart/{i}/{a.date()}/{z.date()}")
        a = z
        if len(s):
            out = s if not len(out) else pd.concat([out[out.index < s.index[0]], s / s.iloc[0] * out[:s.index[0]].iloc[-1]])
    return name, out, {"name": g["name"], "isin": g["isin"], "fee %": round(g["productFee"], 2), "currency": g["currency"], "5y %": g.get("developmentFiveYears")}


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(fetch, FUNDS))
    days = data.load("etf").index
    on = lambda s: s.reindex(days.union(s.index)).ffill().reindex(days)
    p = pd.DataFrame({n: on(s) for n, s, _ in res})
    p.to_parquet(data.CACHE / "funds.parquet")
    info = pd.DataFrame({n: m for n, _, m in res}).T
    info["first"] = [s.index[0].date() for _, s, _ in res]
    info["points/year"] = [len(s) / ((s.index[-1] - s.index[0]).days / 365.25) for _, s, _ in res]
    info["biggest day %"] = [s.pct_change().abs().max() * 100 for _, s, _ in res]
    info["my 5y %"] = [(s.iloc[-1] / s[:s.index[-1] - pd.DateOffset(years=5)].iloc[-1] - 1) * 100 for _, s, _ in res]
    info.to_csv(data.CACHE / "funds.csv")
    print(info.to_string())
