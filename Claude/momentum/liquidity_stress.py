"""Hard tests of a lower trading limit, Sweden since 2001 (after liquidity_check.py).
python liquidity_stress.py          own spread for each trade, later trading, holdings that go bankrupt
python liquidity_stress.py --cheap  the same limits among cheap shares (weak five-year return as a stand-in for the value strategy)"""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import residual_check as rc
from curves import OFFSETS, RULES
from strategy import run, stats

LIMITS = (5e6, 2e6, 1e6, 5e5)
FEE = .0015
WAY = "residual, 12 months, skip 1 (tested before)"
# average gap between bid and ask in %, Sweden 2021-2025, by MSEK a day (results/liquidity_spread.txt)
EDGES, GAP = np.array([.25, .5, 1, 2, 5, 20]) * 1e6, np.array([1.79, 1.37, .94, .74, .61, .35, .14]) / 100


def one(a):
    m, floor, cheap = a
    rc.init(m, floor)
    D = rc.b._D
    base, plain = rc.score(WAY), replace(RULES, min_turnover=floor)
    five = D.p / D.p.shift(5 * 252)

    def weak(d, cfg):
        s = base(d, cfg)
        g = five.iloc[d][s.index].dropna()
        return s[s.index.isin(g.nsmallest(int(np.ceil(len(g) * .4))).index)]

    score = weak if cheap else base
    if cheap:
        plain = replace(plain, sell_rank=20, no_buys_downtrend=False)
        first = np.flatnonzero(five.notna().sum(axis=1).to_numpy() > 40)[0]
        days = type(D).signal_days
        D.signal_days = lambda o=0: [d for d in days(D, o) if d >= first and D.dates[d].month % 3 == 0]
    logs = run(D, replace(plain, cost=0), score)[2]
    liq = pd.concat([D.liq.iloc[D.dates.get_loc(x["date"])][x["bought"]] for x in logs if x["bought"]])
    half = GAP[np.searchsorted(EDGES, liq.to_numpy())].mean() / 2
    out = {"cost of a trade": (half + FEE) * 100, "double": (2 * half + FEE) * 100}
    r = {"spread": [run(D, replace(plain, offset=o, cost=half + FEE), score)[0] for o in OFFSETS], "spread x2": [run(D, replace(plain, offset=o, cost=2 * half + FEE), score)[0] for o in OFFSETS]}
    if not cheap:
        old = D.ret
        for wait in (3,):  # the signal is that many days older than usual when the trade is made
            late = lambda d, cfg: score(d - wait, cfg)
            r["three days later"] = [run(D, replace(plain, offset=o, cost=half + FEE), late)[0] for o in OFFSETS]
        for name, yearly in (("2% a year go bankrupt", .02), ("5% a year go bankrupt", .05)):
            rng = np.random.default_rng(1)
            small = (D.liq.to_numpy() < 5e6)
            hit = (rng.random(old.shape) < yearly / 252) & small
            D.ret = np.where(hit, -.9, old)
            r[name] = [run(D, replace(plain, offset=o, cost=half + FEE), score)[0] for o in OFFSETS]
        D.ret = old
    for k, v in r.items():
        out[k] = np.mean([stats(x)["CAGR %"] for x in v])
    q = pd.DataFrame([stats(x) for x in r["spread"]]).mean()
    out |= {"vol": q["Vol %"], "ratio": q["Sharpe"], "worst fall": q["MaxDD %"], "from 2022": np.mean([stats(x["2022":])["CAGR %"] for x in r["spread"]]) if m != "helsinki" else np.nan}
    return (m, f"{floor / 1e6} MSEK"), out


if __name__ == "__main__":
    c = "--cheap" in sys.argv
    with ProcessPoolExecutor(3) as ex:
        res = dict(ex.map(one, [(m, f, c) for m in (("selong", "nordic", "helsinki") if c else ("selong",)) for f in LIMITS]))
    print(pd.DataFrame(res).T.round(2).to_string())
