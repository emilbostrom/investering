"""The two-step rotation with ETFs that can be bought from Sweden, from February 2012.   python wider_etf.py    (after wider.py --download)

Small companies: ZPRR from November 2014, value: QDVI from October 2016, US funds with the same content before that."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import data
import wider as w

FILE = data.CACHE / "wider_etf.parquet"
MENU = w.SHARES + ("Nasdaq", "US small", "US value")
G = MENU + ("US growth",)
PLANS = {"Today: 7 ETFs, own 3": lambda: w.flat(w.BASE), "One list of 10, own 3": lambda: w.flat(w.BASE + MENU[3:], 3, 4), "Two steps, 6 share ETFs": lambda: w.layered(MENU),
         "Two steps, 6 share ETFs, max 2 US": lambda: w.layered(MENU, max_us=2),
         "Two steps, Nasdaq added only": lambda: w.layered(w.SHARES + ("Nasdaq",)), "Two steps, no Nasdaq": lambda: w.layered(w.SHARES + MENU[4:]),
         "Always Nasdaq instead of USA": lambda: w.flat(tuple("Nasdaq" if a == "USA" else a for a in w.BASE))}


def build():
    px, us = data.load("etf"), pd.read_parquet(w.FILE)
    eur = data.yahoo("EURSEK=X")
    on = lambda s: s.reindex(px.index.union(s.index)).ffill().reindex(px.index)
    for name, t, start, old in (("Nasdaq", "SXRV.DE", "2010-11-01", "Nasdaq"), ("US small", "ZPRR.DE", "2014-11-10", "US small"), ("US value", "QDVI.DE", "2016-10-24", "US value")):
        s = (on(data.yahoo(t)) * on(eur))[start:]
        d = s.pct_change().abs()
        print(name, "largest day", f"{d.max():.0%} on {d.idxmax().date()}", "; correlation of months with the US fund", round(s.resample("ME").last().pct_change().corr(us[old].resample("ME").last().pct_change()), 3))
        px[name] = data.splice(s.dropna(), us[old].dropna()).reindex(px.index)
    # Before the real ETFs exist, the older US funds fill in, so that every asset has a twelve-month history in 2012.
    px["Treasury 20y"] = data.splice(px["Treasury 20y"].dropna(), us["Treasury 20y"].dropna()).reindex(px.index)
    px.to_parquet(FILE)


def job(a):
    n, o, menu = a
    p = PLANS[n]() if menu == "etf" else w.flat(w.BASE) if n == "today" else w.layered(MENU, max_us=2 if "max" in n else None)
    w.START = "2012-01-01" if menu == "etf" else "1997-03-01"
    r, t, log = w.simulate(pd.read_parquet(FILE if menu == "etf" else w.FILE), p, o)
    return n, menu, r, t, log


if __name__ == "__main__":
    build()
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, [(n, o, "etf") for n in PLANS for o in range(20)] + [(n, o, "long") for n in ("today", "wide", "wide, max 2 US") for o in range(20)], chunksize=5))
    for title, names, menu, f, t in (("Real ETFs, February 2012 to December 2026, 20 start days", PLANS, "etf", "2012", "2026"), ("Real ETFs 2012-2018", PLANS, "etf", "2012", "2018"), ("Real ETFs 2019-2026", PLANS, "etf", "2019", "2026"),
                                    ("Same six share markets, long history 1997-2026", ("today", "wide", "wide, max 2 US"), "long", "1997", "2026"), ("long history 1997-2009", ("today", "wide", "wide, max 2 US"), "long", "1997", "2009"), ("long history 2010-2026", ("today", "wide", "wide, max 2 US"), "long", "2010", "2026")):
        print(f"\n{title}\n", pd.DataFrame({n: pd.DataFrame([{**w.measures(r[f:t]), "lowest day %": w.measures(r[f:t])["return %"], "traded %/yr": q * 100} for k, m, r, q, _ in res if k == n and m == menu]).agg({"return %": "mean", "vol %": "mean", "ratio": "mean", "worst fall %": "mean", "lowest day %": "min", "traded %/yr": "mean"}) for n in names}).T.round(2).to_string())
    y = pd.DataFrame({n: pd.concat([(1 + r).groupby(r.index.year).prod() - 1 for k, m, r, *_ in res if k == n and m == "long"], axis=1).mean(axis=1) * 100 for n in ("today", "wide")})
    y["gain"] = y.wide - y.today
    print("\nYears where the wider list mattered most\n", y.loc[y.gain.abs().sort_values(ascending=False).index[:10]].sort_index().round(0).astype(int).to_string(), "\nbetter in", int((y.gain > 0).sum()), "of", len(y), "years")
    own = pd.Series([a for k, m, _, _, log in res if k == "wide" and m == "long" for _, h in log for a in h]).value_counts(normalize=True) * 100
    print("\nHow often each was one of the holdings, wide, long history, %\n", own.round(0).astype(int).to_string())
    last = [log[-1] for k, m, _, _, log in res if k == "Two steps, 6 share ETFs"][:1]
    print("\nlatest", last)
