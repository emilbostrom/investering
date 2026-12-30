"""ETFs against Swedish index funds, same rules. Run funds.py first.

    python fund_backtest.py
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import data
from backtest import OFFSETS, SMALL
from strategy import Config, hold, run, stats

XACT, XETRA = .001, .0025  # per trade: spread only, and commission + spread + currency fee. Funds have none of these.
PAIRS = {"Sweden": ("LF Sverige Index", "SEB Sverige Indexnära", "Avanza Zero"), "USA": ("LF USA Index", "DNB USA Index"), "Emerging": ("LF Tillväxtmarknad Index", "DNB Emerging Markets Index"),
         "Europe": ("LF Europa Index",), "Japan": ("LF Japan Index",), "Property": ("LF Fastighetsfond",),
         "Treasury 20y": ("AMF Räntefond Lång",), "Swedish bonds": ("AMF Räntefond Lång", "SEB Obligationsfond SEK", "LF Lång Räntefond")}


def panels():
    etf, f = data.load("etf"), pd.read_parquet(data.CACHE / "funds.parquet")
    em = data.splice(f["LF Tillväxtmarknad Index"].dropna(), etf["Emerging"].dropna())  # the ETF before the fund started in 2014
    fund = pd.DataFrame({"Sweden": f["LF Sverige Index"], "USA": f["LF USA Index"], "Emerging": em, "Europe": f["LF Europa Index"], "Japan": f["LF Japan Index"],
                         "Property": f["LF Fastighetsfond"], "Swedish bonds": f["AMF Räntefond Lång"]})
    mix = pd.concat([fund[["Sweden", "USA", "Emerging", "Swedish bonds"]], etf[["Property", "Commodities", "Gold", "Treasury 20y"]]], axis=1)
    two = mix.assign(Emerging=etf["Emerging"])
    return {"etf": etf, "two": two, "fund": fund, "mix": mix, "fund+gold": pd.concat([fund, etf[["Gold"]]], axis=1)}


FUND0 = tuple((a, 0.0) for a in ("Sweden", "USA", "Emerging", "Europe", "Japan", "Swedish bonds"))
R = dict(sell_rank=4, cost=XETRA)
sb = tuple("Swedish bonds" if a == "Treasury 20y" else a for a in SMALL)
V = {
    "7 ETFs": ("etf", Config(SMALL, costs=(("Sweden", XACT),), **R)),
    "Funds for the 3 share markets, 4 ETFs": ("mix", Config(SMALL, costs=FUND0, gap=3, **R)),
    "  same, no waiting days": ("mix", Config(SMALL, costs=FUND0, gap=0, **R)),
    "  same, 5 waiting days": ("mix", Config(SMALL, costs=FUND0, gap=5, **R)),
    "Funds for Sweden and USA, 5 ETFs": ("two", Config(SMALL, costs=FUND0[:2], gap=3, **R)),
    "Funds for shares and bonds, 3 ETFs": ("mix", Config(sb, costs=FUND0, gap=3, **R)),
    "Only funds (7)": ("fund", Config(("Sweden", "USA", "Emerging", "Europe", "Japan", "Property", "Swedish bonds"), costs=FUND0 + (("Property", 0.),), gap=3, **R)),
    "Only funds, no property (6)": ("fund", Config(("Sweden", "USA", "Emerging", "Europe", "Japan", "Swedish bonds"), costs=FUND0, gap=3, **R)),
    "Funds + gold ETF (7)": ("fund+gold", Config(("Sweden", "USA", "Emerging", "Europe", "Japan", "Swedish bonds", "Gold"), costs=FUND0, gap=3, **R)),
}


def job(a):
    name, (p, c), start = a
    from dataclasses import replace
    q = [run(panels()[p], replace(c, offset=o), start) for o in OFFSETS]
    s = pd.DataFrame([stats(v) for v, _, _ in q])
    return {"variant": name, "return %": s["return"].mean() * 100, "low": s["return"].min() * 100, "high": s["return"].max() * 100,
            "worst fall %": s["worst fall"].mean() * 100, "turnover %": np.mean([t for _, _, t in q]) * 100}


if __name__ == "__main__":
    P = panels()
    f, etf = pd.read_parquet(data.CACHE / "funds.parquet"), data.load("etf")
    print("Fund against ETF, yearly return in SEK after fees, over the time both existed")
    for a, names in PAIRS.items():
        for n in names:
            d = pd.concat([etf[a], f[n]], axis=1).dropna()
            m = d.resample("ME").last().iloc[:-1].pct_change().dropna()
            y = ((1 + m).prod() ** (12 / len(m)) - 1) * 100
            print(f"  {a:14s} {data.ETF[a][0]:18s} {y.iloc[0]:5.1f}   {n:26s} {y.iloc[1]:5.1f}   from {m.index[0]:%Y-%m}   correlation {m.corr().iloc[0, 1]:.2f}")
    for start in ("2011-12-01", "2017-03-01"):
        with ProcessPoolExecutor() as ex:
            t = pd.DataFrame(ex.map(job, [(n, v, start) for n, v in V.items()])).set_index("variant")
        t.loc["Hold the 7 ETFs"] = [100 * x for x in (lambda s: (s["return"], np.nan, np.nan, s["worst fall"], np.nan))(stats(hold(etf, SMALL, start)))]
        print(f"\nFrom {start}\n{t.round(1).to_string()}")
    # Same prices, only the trading terms differ: long history with fund-like costs for the share markets.
    long = data.load("long")
    print("\nSame price data since 1997, only trading terms differ")
    for n, c in {"ETF terms": Config(SMALL, costs=(("Sweden", XACT),), **R), "share markets free, 3 waiting days": Config(SMALL, costs=FUND0, gap=3, **R),
                 "share markets free, no waiting": Config(SMALL, costs=FUND0, **R)}.items():
        from dataclasses import replace
        print(f"  {n:36s} {np.mean([stats(run(long, replace(c, offset=o), '1997-04-01')[0])['return'] for o in OFFSETS]) * 100:.1f}%")
