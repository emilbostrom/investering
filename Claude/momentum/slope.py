"""Other ways to measure momentum: slope of the curve, smoothness, without the biggest jump, residual.   python slope.py se europe    (after validate.py)

The rules of monthly.py (own 10, sell below rank 30, no new buys in a downtrend), five start days, 0.35% per trade. All ways use the average of
3, 6 and 12 months and were listed before any was run. Slope = straight line through the logarithm of the price, stated as the gain over the window."""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as b
import research as R
from curves import MARKETS, OFFSETS, RULES
from strategy import MONTH, run, stats
from validate import _init

L = {}
WAYS = ("yours: gain", "slope", "slope x smoothness (Clenow)", "gain x smoothness", "gain without the biggest day", "residual", "gain and residual, half each")


def line(y):
    """Slope over the window and R2 (how straight the line is) for each column of log prices."""
    x = np.arange(len(y)) - (len(y) - 1) / 2
    z = y - y.mean(axis=0)
    k = x @ z / (x @ x)
    with np.errstate(divide="ignore", invalid="ignore"):
        r2 = (x @ z) ** 2 / (x @ x) / (z ** 2).sum(axis=0)
    return k * (len(y) - 1), np.nan_to_num(r2)


def value(way, y):
    """One window of log prices, days x shares."""
    gain = y[-1] - y[0]
    if way == "yours: gain":
        return np.exp(gain) - 1
    if way == "gain without the biggest day":
        return np.exp(gain - np.diff(y, axis=0).max(axis=0)) - 1
    s, r2 = line(y)
    return {"slope": np.exp(s) - 1, "slope x smoothness (Clenow)": (np.exp(s) - 1) * r2, "gain x smoothness": (np.exp(gain) - 1) * r2}[way]


def score(way):
    def f(d, cfg):
        s = b._D.scores(d, cfg)
        if way == "residual":
            return R.score("residual")(d, cfg)
        if way == "gain and residual, half each":
            e = R.score("residual")(d, cfg)
            return ((s.rank(pct=True) + e.reindex(s.index).rank(pct=True)) / 2).dropna().sort_values(ascending=False)
        i = [L["col"][k] for k in s.index]
        v = sum(value(way, L["p"][d - m * MONTH:d + 1, i]) for m in (3, 6, 12)) / 3
        return pd.Series(v, s.index).dropna().sort_values(ascending=False)
    return f


def init(m, floor):
    _init(m, floor)
    D, r = b._D, b._D.p.pct_change(fill_method=None)
    mkt = r.where(D.liq >= floor).mean(axis=1)
    R.F.update(r=r, mkt=mkt, beta=r.rolling(252, min_periods=150).cov(mkt).div(mkt.rolling(252, min_periods=150).var(), axis=0))
    L.update(p=np.log(D.p.ffill()).to_numpy(), col={k: i for i, k in enumerate(D.p.columns)})


def job(a):
    way, o, floor = a
    r, t, _ = run(b._D, replace(RULES, offset=o, min_turnover=floor), score(way))
    return way, o, r, t


def jumps(o):
    """The 30 strongest shares each month: does it matter how much of the six-month gain came from one day?"""
    D, out, cfg = b._D, [], replace(RULES, min_turnover=FLOOR[0])
    for d in D.signal_days(o):
        if d + 2 + 3 * MONTH >= len(D.dates):
            continue
        s = D.scores(d, cfg)[:30]
        if len(s) < 15:
            continue
        y = L["p"][d - 6 * MONTH:d + 1, [L["col"][k] for k in s.index]]
        big = np.diff(y, axis=0).max(axis=0) / np.maximum(y[-1] - y[0], .05)
        nxt = {k: D.p.iloc[d + 1 + k * MONTH][s.index] / D.p.iloc[d + 1][s.index] - 1 for k in (1, 3)}
        x = pd.DataFrame({"jump": big, "score": s.to_numpy(), "one": nxt[1].to_numpy(), "three": nxt[3].to_numpy()})
        x["group"] = pd.qcut(x.jump.rank(method="first"), 3, labels=["steady", "middle", "one jump"])
        x["month"] = d
        out.append(x)
    return pd.concat(out)


FLOOR = [0]


def init2(m, floor):
    init(m, floor)
    FLOOR[0] = floor


if __name__ == "__main__":
    for m in sys.argv[1:]:
        floor = MARKETS[m]
        with ProcessPoolExecutor(2, initializer=init2, initargs=(m, floor)) as ex:
            res = list(ex.map(job, [(k, o, floor) for k in WAYS for o in OFFSETS]))
            x = pd.concat(ex.map(jumps, OFFSETS))
        t = {}
        for k in WAYS:
            q = [stats(r, u) for w, _, r, u in res if w == k]
            c = pd.DataFrame(q)
            t[k] = {**c.mean(), "lowest day": c["CAGR %"].min()}
        t = pd.DataFrame(t).T
        t.insert(0, "market", m)
        t.to_csv(f"results/slope_{m}.csv")
        print(f"\n{m}\n{t.drop(columns=['market', 'Worst mth %']).round(2).to_string()}")
        g = x.groupby(["month", "group"], observed=True)[["one", "three"]].mean().unstack()
        diff = (g["three"]["one jump"] - g["three"]["steady"])
        print("30 strongest shares by how much of the six-month gain came on one day: average gain after 1 and 3 months, %\n", (x.groupby("group", observed=True)[["one", "three"]].mean() * 100).round(2).to_string(),
              f"\none jump minus steady after 3 months: {diff.mean() * 100:.2f} points, t about {diff.mean() / diff.std() * (len(diff) / 15) ** .5:.1f}", "\nbiggest day's share of the gain, median per group", x.groupby("group", observed=True).jump.median().round(2).to_dict())
