"""Save daily returns of the monthly.py rules (without the F-Score rule), one column per trade day, for ../gtaa/combine.py."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import pandas as pd

import backtest as b
from data import CACHE
from strategy import Config, run
from validate import _init

RULES = Config(sell_rank=30, no_buys_downtrend=True)
OFFSETS = (0, 4, 8, 12, 16)
MARKETS = {"se": 5e6, "europe": 5e6, "helsinki": 1e6, "nordic": 2e6}


def one(a):
    o, floor = a
    return o, run(b._D, replace(RULES, offset=o, min_turnover=floor))[0]


if __name__ == "__main__":
    for m, floor in MARKETS.items():
        with ProcessPoolExecutor(initializer=_init, initargs=(m, floor)) as ex:
            d = pd.DataFrame({str(o): r for o, r in ex.map(one, [(o, floor) for o in OFFSETS])})
        d.to_parquet(CACHE / f"curves_{m}.parquet")
        print(m, d.index[0].date(), d.index[-1].date(), ((1 + d.fillna(0)).prod() ** (252 / len(d)) - 1).mul(100).round(1).to_dict())
