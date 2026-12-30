"""Short Swedish backtest of trending value on free data.

    python swedish_test.py --download     (first time, a few minutes)
    python swedish_test.py

Yahoo only has the last four annual accounts, so the test starts in May 2023. An account is used from four months after the year ended.
Companies come from ../momentum/cache/meta.parquet and ../momentum/tickers.csv. Those that left the exchange are missing.
"""
import json
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
CACHE = HERE / "cache"
# gtaa first: ../momentum has modules with the same names
sys.path[:0] = [str(HERE), str(HERE.parent / "gtaa"), str(HERE.parent / "countries"), str(HERE.parent / "momentum")]
import countries  # noqa: E402
import trending_value as tv  # noqa: E402

ITEMS = {"ebitda": ["NormalizedEBITDA", "EBITDA"], "profit": ["NetIncomeCommonStockholders", "NetIncome"], "equity": ["CommonStockEquity", "StockholdersEquity"],
         "fcf": ["FreeCashFlow"], "debt": ["TotalDebt"], "cash": ["CashCashEquivalentsAndShortTermInvestments", "CashAndCashEquivalents"],
         "shares": ["OrdinarySharesNumber", "ShareIssued"], "sales": ["TotalRevenue", "OperatingRevenue"], "paid": ["CashDividendsPaid", "CommonStockDividendPaid"]}
START = "2023-05-01"
SPINOFFS = [("EMBRAC-B.ST", "2025-01-30")]  # owners got Asmodee shares, which Yahoo leaves out: that day counts as unchanged


def one(t):
    from monthly import fetch
    q = urllib.parse.quote(t)
    c = fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?range=10y&interval=1d&events=div,splits")
    s = fetch(f"https://query1.finance.yahoo.com/v1/finance/search?quotesCount=5&newsCount=0&q={q}")
    names = [x for v in ITEMS.values() for x in v]
    a = fetch(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{q}?type={','.join('annual' + x for x in names)}&period1=0&period2={int(time.time())}")
    try:
        r = c["chart"]["result"][0]
        i = pd.to_datetime(r["timestamp"], unit="s").normalize()
        k = r["indicators"]
        px = pd.DataFrame({"close": k["quote"][0]["close"], "total": k["adjclose"][0]["adjclose"], "volume": k["quote"][0]["volume"]}, index=i).dropna()
        px = px[~px.index.duplicated(keep="last")]
        splits = [(pd.Timestamp(x["date"], unit="s"), x["numerator"] / x["denominator"]) for x in r.get("events", {}).get("splits", {}).values()]
        sector = next((x.get("sector", "") for x in s["quotes"] if x["symbol"] == t), "")
        name = r["meta"].get("shortName") or t
        rows = [{"ticker": t, "item": z["meta"]["type"][0][6:], "date": x["asOfDate"], "value": x["reportedValue"]["raw"], "currency": x.get("currencyCode")}
                for z in a["timeseries"]["result"] for x in z.get(z["meta"]["type"][0], []) if x]
        return t, name, sector, px, splits, rows
    except (TypeError, KeyError, IndexError, ValueError):
        return None


def download():
    meta = pd.read_parquet(HERE.parent / "momentum" / "cache" / "meta.parquet")
    names = {s.strip().replace(" ", "-") + ".ST" for s in meta.symbol} | set(pd.read_csv(HERE.parent / "momentum" / "tickers.csv").ticker.dropna())
    with ThreadPoolExecutor(8) as ex:
        got = [x for x in ex.map(one, sorted(names)) if x]
    print(f"{len(got)} of {len(names)} tickers found")
    CACHE.mkdir(exist_ok=True)
    for f in ("close", "total", "volume"):
        pd.DataFrame({t: px[f] for t, _, _, px, _, _ in got}).sort_index().to_parquet(CACHE / f"{f}.parquet")
    pd.DataFrame([r for x in got for r in x[5]]).to_parquet(CACHE / "accounts.parquet")
    (CACHE / "info.json").write_text(json.dumps({t: {"name": n, "sector": s, "splits": [(str(d), k) for d, k in sp]} for t, n, s, _, sp, _ in got}))


def load():
    """Prices, and yearly accounts in SEK with split-adjusted share numbers."""
    import data
    close, total, volume = (pd.read_parquet(CACHE / f"{f}.parquet") for f in ("close", "total", "volume"))
    info = json.loads((CACHE / "info.json").read_text())
    a = pd.read_parquet(CACHE / "accounts.parquet")
    a["date"] = pd.to_datetime(a.date)
    a = a[a.currency != "ISK"]  # one company, no exchange rate on Yahoo
    fx = {c: data.yahoo("SEK=X" if c == "USD" else f"{c}SEK=X") for c in a.currency.dropna().unique() if c != "SEK"}
    share = a["item"].isin(ITEMS["shares"])
    a["rate"] = [1.0 if s or c == "SEK" or c is None else fx[c][:d].iloc[-1] for s, c, d in zip(share, a.currency, a.date)]
    a["value"] = a.value * a.rate
    w = a.pivot_table(index=["ticker", "date"], columns="item", values="value", aggfunc="last")
    y = pd.DataFrame({k: w.reindex(columns=v).bfill(axis=1).iloc[:, 0] for k, v in ITEMS.items()}).reset_index()
    y["shares"] = [n * np.prod([k for d, k in info[t]["splits"] if pd.Timestamp(d) > at] or [1.0]) for t, at, n in zip(y.ticker, y.date, y.shares)]
    y = y.sort_values(["ticker", "date"])
    y["issued"] = y.groupby("ticker").shares.pct_change(fill_method=None) * 100
    y.loc[~y.issued.between(-40, 300), "issued"] = np.nan  # a split Yahoo has handled differently
    for t, d in SPINOFFS:
        i = total[t].dropna().index
        k = i.get_loc(pd.Timestamp(d))
        total.loc[:i[k - 1], t] *= total.loc[i[k], t] / total.loc[i[k - 1], t]
    return close.ffill(limit=5), total.ffill(limit=5), volume, y, info


def table(day, close, total, msek, y, info):
    """What a Börsdata export would have shown on `day`."""
    at = close.index[day]
    # Whole months: accounts for December may be used from the last trading day of April, when they must be published.
    known = y[y.date.dt.to_period("M") <= at.to_period("M") - 4].groupby("ticker").tail(1).set_index("ticker")
    known = known[known.date > at - pd.DateOffset(months=18)]
    ok = [t for t in known.index if info[t]["sector"] not in ("Financial Services", "Real Estate", "") and pd.notna(close[t].iloc[day])]
    k, p = known.loc[ok], close.iloc[day]
    cap = p[ok] * k.shares
    back = lambda m: (total.iloc[day] / total.iloc[max(day - 21 * m, 0)] - 1)[ok] * 100
    return pd.DataFrame({"name": ok, "volume": msek.iloc[day][ok], "value": cap / 1e6, "pe": cap / k.profit, "pb": cap / k.equity, "ps": cap / k.sales,
                         "ev": (cap + k.debt.fillna(0) - k.cash.fillna(0)) / k.ebitda, "pfcf": cap / k.fcf, "dividend": k.paid.abs() / cap * 100, "issued": k.issued,
                         "f": np.nan, "m3": back(3), "m6": back(6), "m12": back(12)}).replace([np.inf, -np.inf], np.nan).reset_index(drop=True)


def main():
    close, total, volume, y, info = load()
    msek = (close * volume).rolling(50, min_periods=30).median() / 1e6
    cache = {}

    def u(day):
        if day not in cache:
            t = table(day, close, total, msek, y, info)
            t["name"] = t["name"].str.replace(".ST", "", regex=False).str.replace(r"-([A-D])$", r" \1", regex=True)
            t = tv.universe(t)
            t["name"] = t["name"].str.replace(r" ([A-D])$", r"-\1", regex=True) + ".ST"
            cache[day] = t
        return cache[day]

    val = lambda share: lambda d: list(tv.rank(u(d), share)["name"][:10])
    cheap = lambda d: list(u(d).assign(c=tv.cheapness(u(d))[0]).nlargest(10, "c")["name"])
    part = lambda best: lambda d: list(getattr(u(d).assign(c=tv.cheapness(u(d))[0]), "nlargest" if best else "nsmallest")(int(len(u(d)) * .4), "c")["name"])
    own = []

    def mom(d):  # own 10, sell below rank 30, as in ../momentum
        order = list(u(d).assign(m=u(d)[["m3", "m6", "m12"]].mean(axis=1)).nlargest(30, "m")["name"])
        keep = [x for x in own if x in order]
        own[:] = keep + [x for x in order if x not in keep][:10 - len(keep)]
        return list(own)

    countries.START, countries.COST = START, .0035
    clean = total.where(total.pct_change(fill_method=None).abs() < 3)
    rules = {"trending value, cheapest 40%": (val(.4),), "trending value, cheapest 20%": (val(.2),), "10 cheapest, no momentum": (cheap,),
             "momentum, monthly": (mom, 1), "cheapest 40%, all of them": (part(True),), "most expensive 40%, all of them": (part(False),), "all companies, yearly": (lambda d: list(u(d)["name"]),)}
    done = {k: countries.simulate(clean, *v) for k, v in rules.items()}
    import data
    from dataclasses import replace
    from backtest import OFFSETS
    from fund_backtest import V
    from strategy import run
    etf = data.load("etf")
    index = etf["Sweden"][done["momentum, monthly"][0].index[0]:]
    rows = {k: {**countries.summary(v), "start month, low": min(s), "high": max(s)} for k, (v, s, _) in done.items()}
    rows["Swedish index (ETF)"] = countries.summary(index)
    first = np.flatnonzero(total.index >= pd.Timestamp(START))[0]
    print(f"{len(u(first))} companies in {total.index[first]:%Y-%m}, {len(u(len(total) - 1))} now. {index.index[0]:%Y-%m-%d} to {index.index[-1]:%Y-%m-%d}\n")
    print(pd.DataFrame(rows).T.round(1).to_string(na_rep=""))
    m = lambda v: v.resample("ME").last().pct_change().dropna()
    rot = pd.DataFrame({o: m(run(etf, replace(V["7 ETFs"][1], offset=o), pd.Timestamp(START) - pd.DateOffset(months=2))[0]) for o in OFFSETS}).mean(axis=1)
    p = pd.DataFrame({"rotation": rot, "momentum": m(done["momentum, monthly"][0]), "value 40%": m(done["trending value, cheapest 40%"][0]),
                      "value 20%": m(done["trending value, cheapest 20%"][0]), "index": m(index)}).loc["2023-06":].dropna()
    print("\ncorrelation\n", p.corr().round(2).to_string())
    mixes = {"70 / 30 / 0": (.7, .3, 0), "70 / 20 / 10": (.7, .2, .1), "70 / 15 / 15": (.7, .15, .15), "100 / 0 / 0": (1, 0, 0)}
    out = {}
    for v in ("value 40%", "value 20%"):
        for k, w in mixes.items():
            r = (p[["rotation", "momentum", v]] * list(w)).sum(axis=1)
            c = (1 + r).cumprod()
            out[f"{k}, {v}"] = {"return %": (c.iloc[-1] ** (12 / len(r)) - 1) * 100, "volatility %": r.std() * 12 ** .5 * 100, "return/volatility": r.mean() / r.std() * 12 ** .5,
                                "worst fall, month ends %": (c / c.cummax().clip(lower=1) - 1).min() * 100}
    print("\nrotation / momentum / value\n", pd.DataFrame(out).T.round(2).to_string())


if __name__ == "__main__":
    download() if "--download" in sys.argv else main()
