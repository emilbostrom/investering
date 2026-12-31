"""Börslabbet's momentum portfolio (monthly, own 10, sell below 20, 0.5% per swap) on our Swedish data, against its live period from January 2025.
python borslabbet_portfolio.py    (after sweden_long.py)"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import pandas as pd

import residual_check as rc
from curves import RULES
from strategy import run

DAYS = range(0, 20, 2)
WAYS = [(f, h) for f in (5e6, 2e6, 1e6, 5e5) for h in ("theirs", "ours")]


def one(a):
    floor, how = a
    rc.init("selong", floor)
    theirs = how == "theirs"
    rules = replace(RULES, min_turnover=floor, **({"sell_rank": 20, "no_buys_downtrend": False, "cost": .0025} if theirs else {}))
    f = None if theirs else rc.score("residual, 12 months, skip 1 (tested before)")
    return a, [run(rc.b._D, replace(rules, offset=o), f) for o in DAYS]


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(one, WAYS))
    total = lambda r: ((1 + r).prod() - 1) * 100
    rows = {}
    for (floor, how), v in res.items():
        r = [x[0] for x in v]
        live = pd.Series([total(x["2025":]) for x in r])
        rows[f"{how}, {floor / 1e6} MSEK"] = {
            "2001-2025 a year": sum(((1 + x[:"2025"]).prod() ** (252 / len(x[:"2025"])) - 1) * 100 for x in r) / len(r),
            **{y: sum(total(x[y]) for x in r) / len(r) for y in ("2022", "2023", "2024", "2025", "2026")}, "2025-26 total": live.mean(), "lowest day": live.min(), "highest day": live.max(),
            "month end": live[0], "best point month end": ((1 + r[0]["2025":]).cumprod().max() - 1) * 100}
    print(pd.DataFrame(rows).T.round(1).to_string())
    log = res[(1e6, "theirs")][0][2]
    print("\n", *(f"{x['date'].date()} {' '.join(s[:-3] for s in x['held'])}\n" for x in log if x["date"] >= pd.Timestamp("2024-12-01")))
