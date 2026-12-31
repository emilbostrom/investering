"""Why are Börslabbet's backtests so much higher? Move our Swedish test towards theirs one step at a time.
python why_borslabbet.py    (after sweden_long.py). Theirs: 2001-2021, 31.3% a year with quarterly swaps, 10.1% for the exchange.

Each step keeps the ones before it. What can't be copied: the F-Score filter, market value as the size limit, and their list of companies."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from types import MethodType

import pandas as pd

import residual_check as rc
from curves import OFFSETS, RULES
from strategy import Data, equal_weight, run, stats

PERIODS = (("2001", "2021"), ("2001", "2008"), ("2009", "2021"), ("2022", "2026"))
# name: (size limit, changes to the rules, quarterly, ranking)
STEPS = {
    "our old rules, costs, 5 MSEK": (5e6, {}, False, "gain"),
    "+ no costs": (5e6, {"cost": 0.0}, False, "gain"),
    "+ always buy, swap to the top 10 each quarter": (5e6, {"cost": 0.0, "no_buys_downtrend": False, "sell_rank": 10}, True, "gain"),
    "+ smaller shares, 1 MSEK": (1e6, {"cost": 0.0, "no_buys_downtrend": False, "sell_rank": 10}, True, "gain"),
    "+ smaller still, 0.5 MSEK": (5e5, {"cost": 0.0, "no_buys_downtrend": False, "sell_rank": 10}, True, "gain"),
    "the 1 MSEK step with costs of 0.35%": (1e6, {"no_buys_downtrend": False, "sell_rank": 10}, True, "gain"),
    "the 1 MSEK step with costs of 1%": (1e6, {"cost": .01, "no_buys_downtrend": False, "sell_rank": 10}, True, "gain"),
    "the 1 MSEK step, residual ranking": (1e6, {"cost": 0.0, "no_buys_downtrend": False, "sell_rank": 10}, True, "residual"),
    "all shares, 5 MSEK": (5e6, None, False, None),
    "all shares, 1 MSEK": (1e6, None, False, None),
}


def one(n):
    floor, change, quarterly, how = STEPS[n]
    rc.init("selong", floor)
    D = rc.b._D
    if change is None:
        return n, [equal_weight(D, replace(RULES, offset=0, min_turnover=floor))]
    if quarterly:
        D.signal_days = MethodType(lambda self, o=0: [d for d in Data.signal_days(self, o) if self.dates[d].month in (2, 5, 8, 11)], D)
    f = rc.score("residual, 12 months, skip 1 (tested before)") if how == "residual" else None
    return n, [run(D, replace(RULES, offset=o, min_turnover=floor, **change), f)[0] for o in OFFSETS]


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(one, STEPS))
    rows = {}
    for n, v in res.items():
        t = {f"{a}-{z}": sum(stats(r[a:z])["CAGR %"] for r in v) / len(v) for a, z in PERIODS}
        q = pd.DataFrame([stats(r["2001":"2021"]) for r in v])
        rows[n] = {**t, "low-high day 2001-21": f"{q['CAGR %'].min():.0f}-{q['CAGR %'].max():.0f}", "vol 2001-21": q["Vol %"].mean(), "worst fall 2001-21": q["MaxDD %"].mean(),
                   "100 becomes, 2001-21": (1 + v[0]["2001":"2021"]).prod() * 100}
    print("first day", v[0].index[0].date(), "\n", pd.DataFrame(rows).T.to_string(float_format="{:.1f}".format))
