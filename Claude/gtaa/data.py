"""Daily total-return prices in SEK. Yahoo Finance, plus two free files for the years before 2001.

    python data.py --fx exchange_rates.csv --gold Daily_Gold_Price_on_World.csv
"""
import argparse
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

CACHE = Path(__file__).parent / "cache"

# Asset -> long-running fund in USD standing in for the ETF you would buy.
LONG = {"Sweden": "EWD", "USA": "VFINX", "Europe": "VEURX", "Japan": "EWJ", "Emerging": "VEIEX", "World ex US": "VGTSX",
        "US small": "NAESX", "Property": "VGSIX", "Commodities": ["PCRIX", "DBC"], "Gold": ["GC=F", "GLD"],
        "Treasury 20y": "VUSTX", "Treasury 7-10y": "VFITX", "Corp bonds": "VWESX"}
# Asset -> ETF tradable from Sweden: (Yahoo ticker, currency). Gold is 4GLD because Yahoo mixes
# another currency into the history of 8PSG.DE.
ETF = {"Sweden": ("XACT-SVERIGE.ST", "SEK"), "USA": ("SXR8.DE", "EUR"), "Europe": ("EUNK.DE", "EUR"), "Japan": ("EUNN.DE", "EUR"),
       "Emerging": ("EUNM.DE", "EUR"), "Swedish small": ("XACT-SMABOLAG.ST", "SEK"), "Property": ("SPYJ.DE", "EUR"),
       "Commodities": ("SXRS.DE", "EUR"), "Gold": ("4GLD.DE", "EUR"), "Treasury 20y": ("IS04.DE", "EUR"),
       "Treasury 7-10y": ("IUSM.DE", "EUR"), "Swedish bonds": ("XACT-OBLIGATION.ST", "SEK")}
# A near-identical older fund, for the years before the ETF started.
OLDER = {"SPYJ.DE": "IQQ6.DE", "SXRS.DE": "EXXY.DE"}


def yahoo(t):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=0&period2={int(time.time())}&interval=1d&events=div"
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                d = json.load(r)["chart"]["result"][0]
            break
        except OSError:
            if k == 3:
                raise
            time.sleep(2 ** k)
    q = d["indicators"]
    px = q["adjclose"][0]["adjclose"] if "adjclose" in q else q["quote"][0]["close"]
    i = pd.to_datetime(d["timestamp"], unit="s", utc=True).tz_convert(d["meta"]["exchangeTimezoneName"]).tz_localize(None).normalize()
    s = pd.Series(px, i, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")]


def splice(new, old):
    """Extend `new` backwards with the returns of `old`."""
    t = new.index[0]
    o = old[:t]
    return pd.concat([o[:-1] * new.iloc[0] / o.iloc[-1], new]) if len(o) > 1 else new


def build(fx_file, gold_file):
    names = {x for v in LONG.values() for x in ([v] if isinstance(v, str) else v)} | {t for t, _ in ETF.values()} | set(OLDER.values()) | {"SEK=X", "EURSEK=X"}
    with ThreadPoolExecutor(6) as ex:
        raw = dict(zip(names, ex.map(yahoo, names)))
    fed = pd.read_csv(fx_file, skiprows=lambda i: i in range(1, 6), index_col=0, low_memory=False)
    col = [c for c in fed.columns if "SWEDEN" in c.upper()][0]
    fed = pd.to_numeric(fed[col], errors="coerce")
    fed.index = pd.to_datetime(fed.index, errors="coerce")
    fed = fed[fed.index.notna()].dropna().where(lambda s: s > 0).dropna()
    gold = pd.read_csv(gold_file, index_col=0, parse_dates=True)["US dollar (USD)"].dropna()
    usd, eur = splice(raw["SEK=X"], fed), raw["EURSEK=X"]
    raw["SXR8.DE"] = raw["SXR8.DE"]["2010-11-01":]  # quoted in another currency before this
    for t, o in OLDER.items():
        raw[t] = splice(raw[t], raw[o])
    days = pd.bdate_range("1995-01-02", max(s.index[-1] for s in raw.values()))
    on = lambda s: s.reindex(days.union(s.index)).ffill().reindex(days)
    long = {}
    for a, t in LONG.items():
        s = raw[t] if isinstance(t, str) else splice(raw[t[1]], raw[t[0]])
        if a == "Gold":
            s = splice(s, gold)
        long[a] = on(s) * on(usd)
    # Swedish bonds: the ETF from 2016. Earlier, US 7-10y Treasury returns without the currency move,
    # a rough stand-in for a currency-hedged government bond. No free Swedish series was found.
    long["Swedish bonds"] = on(splice(raw["XACT-OBLIGATION.ST"], raw["VFITX"]))
    etf = {a: on(raw[t]) * (on(eur) if c == "EUR" else 1) for a, (t, c) in ETF.items()}
    CACHE.mkdir(exist_ok=True)
    pd.DataFrame(long).to_parquet(CACHE / "long.parquet")
    pd.DataFrame(etf).to_parquet(CACHE / "etf.parquet")


def load(name="long"):
    return pd.read_parquet(CACHE / f"{name}.parquet")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fx", required=True, help="Kaggle federalreserve/exchange-rates")
    ap.add_argument("--gold", required=True, help="Kaggle jishnukoliyadan/gold-price-1979-present, daily file")
    a = ap.parse_args()
    build(a.fx, a.gold)
    for n in ("long", "etf"):
        x = load(n)
        r = x.pct_change(fill_method=None)
        print(pd.DataFrame({"first": x.apply(lambda s: s.first_valid_index().date()), "last": x.iloc[-1].round(1), "worst day %": r.min() * 100,
                            "best day %": r.max() * 100, "CAGR %": x.apply(lambda s: ((s.dropna().iloc[-1] / s.dropna().iloc[0]) ** (261 / s.notna().sum()) - 1) * 100)}).round(1).to_string())
