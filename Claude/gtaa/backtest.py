"""Every variant on every trade day of the month. The list was fixed before looking at results.

    python backtest.py
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

import data
from strategy import Config, hold, run, stats

OUT = Path(__file__).parent / "results"
START, SPLIT = "1997-04-01", "2012-01-01"
OFFSETS = range(0, 20, 2)

WIDE = ("Sweden", "USA", "Europe", "Japan", "Emerging", "Property", "Commodities", "Gold", "Treasury 20y", "Treasury 7-10y", "Corp bonds")
SMALL = ("Sweden", "USA", "Emerging", "Property", "Commodities", "Gold", "Treasury 20y")
FABER5 = ("Sweden", "USA", "World ex US", "Property", "Commodities", "Treasury 7-10y")
BL = ("Sweden", "USA", "Europe", "Japan", "Emerging", "Gold", "Swedish bonds")
B = Config(WIDE)
less = lambda *x: tuple(a for a in WIDE if a not in x)
V = {
    "Base: 11 assets, top 3": B,
    "Assets: Faber's 5 + Sweden": Config(FABER5), "Assets: 7, one or two per class": Config(SMALL),
    "Assets: Börslabbet style (7)": Config(BL), "Assets: Börslabbet + commodities": Config(BL + ("Commodities",)),
    "Without Sweden": Config(less("Sweden")), "Without gold": Config(less("Gold")), "Without commodities": Config(less("Commodities")),
    "Without property": Config(less("Property")), "Without bonds": Config(less("Treasury 20y", "Treasury 7-10y", "Corp bonds")),
    "Swedish bonds instead of US": Config(less("Treasury 20y", "Treasury 7-10y", "Corp bonds") + ("Swedish bonds",)),
    **{f"Top {n}": replace(B, n=n) for n in (1, 2, 4, 5, 6)},
    "Momentum 1+3+6+12": replace(B, lookbacks=(1, 3, 6, 12)), "Momentum 3": replace(B, lookbacks=(3,)),
    "Momentum 6": replace(B, lookbacks=(6,)), "Momentum 12": replace(B, lookbacks=(12,)),
    "Trend: above 10-month average": replace(B, trend="sma10"), "Trend: momentum above zero": replace(B, trend="positive"),
    "At most 2 share markets": replace(B, max_shares=2), "At most 1 share market": replace(B, max_shares=1),
    "One per class (1 share, 1 bond)": replace(B, max_shares=1, max_bonds=1), "At most 2 shares, 1 bond": replace(B, max_shares=2, max_bonds=1),
    "Sweden always one of the 3": replace(B, fixed="Sweden"),
    "Sell below rank 4": replace(B, sell_rank=4), "Sell below rank 5": replace(B, sell_rank=5), "Sell below rank 6": replace(B, sell_rank=6),
    "Cost 0.10% per trade": replace(B, cost=.001), "Cost 0.50% per trade": replace(B, cost=.005),
}


def job(a):
    name, c = a
    px = data.load("long")
    vs, t, held = [], [], pd.Series(0.0, list(c.assets))
    for o in OFFSETS:
        v, h, tn = run(px, replace(c, offset=o), START)
        vs.append(v), t.append(tn)
        held = held.add(pd.Series([x for q in h.values() for x in q]).value_counts() / len(h) / len(OFFSETS), fill_value=0)
    return name, vs, np.mean(t), held


def row(vs, turn=np.nan):
    f = pd.DataFrame([stats(v) for v in vs])
    part = lambda a, b: np.mean([stats(v[a:b])["return"] for v in vs])
    fall = lambda a, b: np.mean([stats(v[a:b])["worst fall"] for v in vs])
    return {"return": f["return"].mean(), "low": f["return"].min(), "high": f["return"].max(), "worst fall": f["worst fall"].mean(),
            "vol": f.vol.mean(), "return/vol": f.sharpe0.mean(), "97-11": part(None, SPLIT), "fall 97-11": fall(None, SPLIT),
            "12-26": part(SPLIT, None), "fall 12-26": fall(SPLIT, None), "turnover": turn}


def show(d):
    p = d.copy()
    for c in p:
        p[c] = p[c].map((lambda x: f"{x:.2f}") if c == "return/vol" else (lambda x: "" if pd.isna(x) else f"{x*100:.1f}%"))
    return p.to_string()


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    px = data.load("long")
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(job, V.items()))
    rows = {n: row(v, t) for n, v, t, _ in res}
    bench = {"Hold all 11, equal": [hold(px, WIDE, START)], "Hold the 7, equal": [hold(px, SMALL, START)],
             "Swedish shares": [px["Sweden"][START:]], "US shares": [px["USA"][START:]],
             "60% shares (half Sweden, half US), 40% Swedish bonds": [
                 (px[["Sweden", "USA", "Swedish bonds"]][START:].resample("ME").last().pct_change(fill_method=None).dropna() @ [.3, .3, .4] + 1).cumprod()]}
    for n, v in bench.items():
        if n.startswith("60"):
            continue
        rows[n] = row(v)
    d = pd.DataFrame(rows).T
    d.to_csv(OUT / "variants.csv", float_format="%.4f")
    print(show(d))
    print("\nshare of months held, base"); print((res[0][3].sort_values(ascending=False) * 100).round(0).to_string())
    pd.concat({n: pd.concat(v, axis=1, sort=True).mean(axis=1) for n, v, *_ in res}, axis=1, sort=True).to_parquet(data.CACHE / "curves.parquet")
