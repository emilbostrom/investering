"""The two strategies alone and together. Run ../momentum/curves.py first.

    python combine.py
"""
from dataclasses import replace
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

import data
from backtest import OFFSETS, SMALL
from fund_backtest import V
from strategy import Config, hold, run, stats

MOM = Path(__file__).parent.parent / "momentum" / "cache"
SWITCH = .003  # cost of moving money between the strategies


def mix(a, b, w, months=12):
    """Daily value of w in a and 1-w in b, both daily values, reset to those weights every `months` months."""
    x = pd.concat([a, b], axis=1, sort=True).ffill().dropna()
    r, wt, val, out = x.pct_change().fillna(0).to_numpy(), np.array([w, 1 - w]), 1.0, []
    m = (x.index.year * 12 + x.index.month).to_numpy()
    last = m[0]
    pos = wt * val
    for i in range(len(x)):
        pos = pos * (1 + r[i])
        if m[i] >= last + months:
            tot = pos.sum()
            tot -= np.abs(pos - wt * tot).sum() * SWITCH if 0 < w < 1 else 0
            pos, last = wt * tot, m[i]
        out.append(pos.sum())
    return pd.Series(out, x.index)


def row(vs):
    q = pd.DataFrame([stats(v) for v in vs])
    yr = lambda v: v.resample("ME").last().pct_change(12).min()
    under = lambda v: (v < v.cummax() * .9).mean()
    return {"return %": q["return"].mean() * 100, "low": q["return"].min() * 100, "high": q["return"].max() * 100, "swings %": np.mean([v.resample("ME").last().pct_change().std() for v in vs]) * 12 ** .5 * 100,
            "worst fall %": q["worst fall"].mean() * 100, "worst 12 months %": np.mean([yr(v) for v in vs]) * 100, "days >10% down %": np.mean([under(v) for v in vs]) * 100}


def study(title, mom, gt, start, end, other):
    val = lambda r: (1 + r[start:end].fillna(0)).cumprod()
    M, G = [val(mom[c]) for c in mom], [g[start:end] for g in gt]
    pairs = list(product(M, G))
    t = {f"{w:.0%} stocks / {1 - w:.0%} rotation": row([mix(a, b, w) for a, b in pairs]) for w in (1, .75, .5, .25, 0)}
    cash = pd.Series(1.0, M[0].index)
    t["50% stocks / 50% cash"] = row([mix(a, cash, .5) for a in M])
    for n, s in other.items():
        s = s[start:end]
        t[n] = row([s])
        t[f"50% stocks / 50% {n}"] = row([mix(a, s, .5) for a in M])
    r = lambda v: v.resample("ME").last().pct_change().dropna()
    c = np.mean([r(a).corr(r(b)) for a, b in pairs])
    both = pd.concat([r(sum(M) / len(M)), r(sum(G) / len(G))], axis=1).dropna()
    bad = both[both.iloc[:, 0] < both.iloc[:, 0].quantile(.1)]
    print(f"\n{title}, {start} to {end}\n{pd.DataFrame(t).T.round(1).to_string()}")
    print(f"Monthly correlation {c:.2f}. In the worst tenth of stock months ({bad.iloc[:, 0].mean():.1%} on average) rotation made {bad.iloc[:, 1].mean():.1%}")
    a = both.groupby(both.index.year).apply(lambda d: (1 + d).prod() - 1) * 100
    a.columns = ["stocks", "rotation"]
    print("Years:", "  ".join(f"{y} {s:.0f}/{g:.0f}" for y, s, g in a.itertuples()))


if __name__ == "__main__":
    etf, long = data.load("etf"), data.load("long")
    c = V["7 ETFs"][1]
    get = lambda p, s: [run(p, replace(c, offset=o), s)[0] for o in OFFSETS]
    load = lambda m: pd.read_parquet(MOM / f"curves_{m}.parquet")
    se, eu, he = load("se"), load("europe"), load("helsinki")
    s0 = max(se.index[0], pd.Timestamp("2016-12-01"))
    study("Swedish momentum + rotation with the real ETFs", se, get(etf, s0 - pd.DateOffset(months=2)), str(s0.date()), str(se.index[-1].date()),
          {"Swedish index": etf["Sweden"], "hold the 7 ETFs": hold(etf, SMALL, s0 - pd.DateOffset(months=2))})
    for n, m in (("European large-company momentum (stand-in)", eu), ("Helsinki momentum (stand-in)", he)):
        a = m.index[0]
        study(n + " + rotation with long funds", m, get(long, a - pd.DateOffset(months=2)), str(a.date()), str(m.index[-1].date()), {"Swedish index": long["Sweden"]})
