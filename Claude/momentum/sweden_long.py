"""Swedish shares from 2000 with daily prices from Yahoo, for a longer test than the Nasdaq archive (2015-2025).
python sweden_long.py    downloads and saves cache/selong_*.parquet, then prints what the data looks like.

Only companies that are listed today: worse survivorship bias the further back you go. Prices include dividends."""
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from data import CACHE
from monthly import TICKERS, fetch


def one(t):
    c = fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=915148800&period2={int(time.time())}&interval=1d")
    try:
        r = c["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        d = pd.DataFrame({"close": q["close"], "volume": q["volume"], "total": r["indicators"]["adjclose"][0]["adjclose"]}, index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
        return t, d[~d.index.duplicated(keep="last")], r["meta"].get("longName") or r["meta"].get("shortName") or t
    except (TypeError, KeyError, IndexError):
        return None


def clean(d):
    """Daily returns without price errors: dividends booked wrongly (the return with dividends is far from the one without), moves of over 60% that are
    reversed within five days, and gains of over 100% in a day. Large falls are kept, since most are real."""
    p = d.total.where(d.total > 0)
    r, plain = p.pct_change(fill_method=None), d.close.pct_change(fill_method=None)
    r = r.where((r - plain).abs() < .25, plain)
    back = p.shift(-5) / p.shift(1) - 1
    bad = (r.abs() > .6) & (back.abs() < .25) | (r > 1) | (r < -.95)
    fix = bad | bad.shift(1, fill_value=False) & (r.abs() > .35)
    return r.mask(fix, 0), int(fix.sum())


if __name__ == "__main__":
    meta = pd.read_parquet(CACHE / "meta.parquet")
    names = sorted({s.strip().replace(" ", "-") + ".ST" for s in meta.symbol} | set(pd.read_csv(TICKERS).ticker.dropna()))
    with ThreadPoolExecutor(8) as ex:
        got = [x for x in ex.map(one, names) if x and len(x[1]) > 300]
    days = pd.DatetimeIndex(sorted(set().union(*(d.index for _, d, _ in got))))
    n = pd.Series(0, days)
    for _, d, _ in got:
        n[d.index] += 1
    days = days[days >= "2000-06-15"]  # wrong prices for some shares in the spring of 2000
    n = n[days]
    days = days[(n > .3 * n.rolling(20, center=True, min_periods=1).median()).to_numpy()]
    price, turn, fixed = {}, {}, {}
    for t, d, _ in got:
        r, fixed[t] = clean(d)
        v = (1 + r.fillna(0)).cumprod()
        price[t] = v.reindex(days).ffill(limit=5)
        turn[t] = (d.close * d.volume).reindex(days)
    price, turn = pd.DataFrame(price), pd.DataFrame(turn).fillna(0)
    m = pd.DataFrame({"company": {t: t[:-3].rsplit("-", 1)[0] + (" " + t[:-3].rsplit("-", 1)[1] if "-" in t and len(t[:-3].rsplit("-", 1)[1]) == 1 else "") for t, _, _ in got}})
    ok = price.pct_change(fill_method=None).where(turn.rolling(60, min_periods=60).median() >= 5e6)
    index = (1 + ok.mean(axis=1).fillna(0)).cumprod()
    for k, v in (("price", price), ("turnover", turn), ("meta", m), ("index", index.to_frame("close"))):
        v.to_parquet(CACHE / f"selong_{k}.parquet")
    big = (turn.rolling(60, min_periods=60).median() >= 5e6).sum(axis=1)
    print(len(got), "shares of", len(names), "; corrected days", sum(fixed.values()), "in", sum(v > 0 for v in fixed.values()), "shares")
    print("shares with prices / trading 5 MSEK a day:", {y: (int(price.loc[str(y)].notna().sum(axis=1).median()), int(big.loc[str(y)].median())) for y in range(2001, 2027, 5)})
