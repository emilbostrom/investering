"""One trade day a month, or two halves about two weeks apart?   python two_days.py

Two halves: each keeps its own holdings and follows the normal monthly rules, ten trading days after the other. The halves are never evened out."""
from dataclasses import replace

import numpy as np
import pandas as pd

import data
from combine import MOM
from fund_backtest import V
from strategy import run

cfg = V["7 ETFs"][1]


def show(title, curves, step):
    """curves: {start day in the month: daily value}. Pairs are `step` places apart."""
    k = sorted(curves)
    c = pd.DataFrame(curves)[k].dropna()
    c = c / c.iloc[0]
    half = pd.DataFrame({(a, b): (c[a] + c[b]) / 2 for a, b in zip(k, k[step:])})
    out = {}
    for n, d in (("one day", c), ("two halves", half)):
        y = (d.iloc[-1] ** (261 / len(d)) - 1) * 100
        m = d.resample("ME").last()
        three = ((m / m.shift(36)) ** (1 / 3) - 1).dropna() * 100
        out[n] = {"return %": y.mean(), "worst day": y.min(), "best day": y.max(), "volatility %": m.pct_change().std().mean() * 12 ** .5 * 100,
                  "worst fall %": (d / d.cummax() - 1).min().mean() * 100, "gap best-worst day over 3 years, points/yr": (three.max(axis=1) - three.min(axis=1)).mean()}
    print(f"\n{title}, {c.index[0]:%Y-%m} to {c.index[-1]:%Y-%m}, {len(k)} start days\n{pd.DataFrame(out).T.round(1).to_string()}")


if __name__ == "__main__":
    for name, start in (("long", "1997-02-01"), ("etf", "2012-01-01")):
        px = data.load(name)
        res = {o: run(px, replace(cfg, offset=o), start) for o in range(20)}
        show(f"Rotation, {name}", {o: r[0] for o, r in res.items()}, 10)
        same = np.mean([len(set(a) & set(b)) / 3 for x, y in ((res[o][1], res[o + 10][1]) for o in range(10)) for a, b in zip(x.values(), y.values())])
        print(f"share of the holdings that are the same in both halves: {same:.0%}")
    for m in ("se", "europe", "helsinki", "nordic"):
        d = pd.read_parquet(MOM / f"curves_{m}.parquet")
        show(f"Momentum, {m}", {int(k): (1 + d[k].fillna(0)).cumprod() for k in d}, 2)  # start days 0, 4, 8, 12, 16: pairs 8 days apart
