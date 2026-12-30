"""Mark Minervini's trend template and tight stop, as rules on top of monthly.py.   python minervini.py    (after validate.py)

Template: price above its 50-, 150- and 200-day averages, 50 > 150 > 200, the 200-day average rising for a month, at least 30% above the year's low
and within 25% of the year's high. His seventh rule, high relative strength, is the momentum ranking itself. Profit growth is not in the data."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import pandas as pd

import backtest as b
from curves import MARKETS, OFFSETS, RULES
from strategy import run, stats
from validate import _init

OK = {}


def template(p):
    a, m, l = (p.rolling(k).mean() for k in (50, 150, 200))
    return (p > a) & (a > m) & (m > l) & (l > l.shift(21)) & (p >= 1.3 * p.rolling(252).min()) & (p >= .75 * p.rolling(252).max())


def init(m, floor):
    _init(m, floor)
    OK["t"] = template(b._D.p.ffill())


def ranked(d, cfg):
    s = b._D.scores(d, cfg)
    return s[OK["t"].iloc[d][s.index]]


PLANS = {"yours": {}, "with his trend template": dict(f=1), "with an 8% trailing stop": dict(stop=.08), "with a 25% trailing stop": dict(stop=.25), "template and 8% stop": dict(f=1, stop=.08)}


def job(a):
    n, o, floor = a
    k = PLANS[n]
    r, t, _ = run(b._D, replace(RULES, offset=o, min_turnover=floor, stop=k.get("stop", 0)), ranked if k.get("f") else None)
    return n, stats(r, t)


if __name__ == "__main__":
    rows = []
    for m, floor in MARKETS.items():
        with ProcessPoolExecutor(3, initializer=init, initargs=(m, floor)) as ex:
            for n, s in ex.map(job, [(n, o, floor) for n in PLANS for o in OFFSETS]):
                rows.append({"market": m, "plan": n, **s})
    d = pd.DataFrame(rows).groupby(["plan", "market"], sort=False).mean()
    print("Average of four markets\n", d.groupby("plan", sort=False).mean().round(2).to_string())
    for c in ("CAGR %", "Sharpe"):
        print("\n", c, "\n", d[c].unstack().round(2).to_string())
