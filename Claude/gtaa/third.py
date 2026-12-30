"""What adds most to the rotation: more stocks, a third piece, or a more aggressive rotation?  python third.py"""
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

import data
from backtest import OFFSETS, SMALL
from combine import MOM
from fund_backtest import V
from strategy import run

c = V["7 ETFs"][1]


def study(title, px, stocks, start, end, extra):
    m = lambda s: s[start:end].resample("ME").last().pct_change().dropna()
    avg = lambda d: (1 + d.fillna(0)).cumprod().pipe(lambda x: pd.DataFrame({k: m(x[k]) for k in x}).mean(axis=1))
    rot = lambda cfg: pd.DataFrame({o: m(run(px, replace(cfg, offset=o), pd.Timestamp(start) - pd.DateOffset(months=2))[0]) for o in OFFSETS}).mean(axis=1)
    p = {"rot": rot(c), "rot2": rot(replace(c, n=2, sell_rank=3)), "st": avg(stocks), **{k: (m(v) if isinstance(v, pd.Series) else avg(v)) for k, v in extra.items()}}
    p = pd.DataFrame(p).dropna()
    mixes = {"rotation only": {"rot": 1}, "rotation, top 2 only": {"rot2": 1}, "80 rotation / 20 stocks": {"rot": .8, "st": .2}, "70 / 30": {"rot": .7, "st": .3},
             "60 / 40": {"rot": .6, "st": .4}, "50 / 50": {"rot": .5, "st": .5}, "70 rotation / 30 US index": {"rot": .7, "us": .3}, "50 rotation / 25 stocks / 25 US index": {"rot": .5, "st": .25, "us": .25}}
    if "nordic" in p:
        mixes |= {"70 / 15 Swedish / 15 other Nordic": {"rot": .7, "st": .15, "nordic": .15}, "50 / 25 Swedish / 25 other Nordic": {"rot": .5, "st": .25, "nordic": .25}}
    out = {}
    for n, w in mixes.items():
        r = (p[list(w)] * pd.Series(w)).sum(axis=1)  # monthly reset, costs of that ignored
        v = (1 + r).cumprod()
        out[n] = {"return %": (v.iloc[-1] ** (12 / len(r)) - 1) * 100, "swings %": r.std() * 12 ** .5 * 100, "return/swings": r.mean() / r.std() * 12 ** .5,
                  "worst fall % (month ends)": (v / v.cummax().clip(lower=1) - 1).min() * 100}
    print(f"\n{title}, {p.index[0]:%Y-%m} to {p.index[-1]:%Y-%m}\n{pd.DataFrame(out).T.round(2).to_string()}\n{p.corr().round(2).to_string()}")


etf, long = data.load("etf"), data.load("long")
L = lambda n: pd.read_parquet(MOM / f"curves_{n}.parquet")
study("Swedish stocks, real ETFs", etf, L("se"), "2016-12-01", "2025-10-31", {"us": etf["USA"], "nordic": L("nordic"), "swe": etf["Sweden"]})
study("European stand-in, long funds", long, L("europe"), "2001-01-01", "2026-11-30", {"us": long["USA"], "swe": long["Sweden"]})
study("Helsinki stand-in, long funds", long, L("helsinki"), "2001-01-01", "2023-10-31", {"us": long["USA"], "swe": long["Sweden"]})
h = pd.DataFrame([{a: float(a in x) for a in SMALL} for x in run(etf, c, "2016-12-01")[1].values()]).mean()
print("\nshare of months the rotation held each ETF since Dec 2016\n", h.round(2).to_dict())
