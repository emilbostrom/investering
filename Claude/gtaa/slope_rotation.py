"""The rotation with other ways to measure momentum (see ../momentum/slope.py).   python slope_rotation.py    (after wider_etf.py)"""
import importlib.util
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import wider as w

WAYS = ("yours: gain", "slope", "slope x smoothness (Clenow)", "gain x smoothness", "gain without the biggest day", "gain / volatility")
PX = {"long": (pd.read_parquet(w.FILE), "1997-03-01"), "etf": (pd.read_parquet(w.data.CACHE / "wider_etf.parquet"), "2012-01-01")}
MENU = w.SHARES + ("Nasdaq", "US small", "US value")
PLANS = {"first half": lambda: w.flat(w.BASE), "second half": lambda: w.layered(MENU, max_us=2)}


def window(way, y):
    gain = y[-1] - y[0]
    if way == "yours: gain":
        return np.exp(gain) - 1
    step = np.diff(y, axis=0)
    if way == "gain without the biggest day":
        return np.exp(gain - np.nanmax(np.where(np.isnan(step), -9, step), axis=0)) - 1
    if way == "gain / volatility":
        return (np.exp(gain) - 1) / step.std(axis=0)
    x = np.arange(len(y)) - (len(y) - 1) / 2
    z = y - y.mean(axis=0)
    s, r2 = x @ z / (x @ x) * (len(y) - 1), (x @ z) ** 2 / (x @ x) / (z ** 2).sum(axis=0)
    return {"slope": np.exp(s) - 1, "slope x smoothness (Clenow)": (np.exp(s) - 1) * r2, "gain x smoothness": (np.exp(gain) - 1) * r2}[way]


def job(a):
    data, plan, way, o = a
    px, w.START = PX[data]
    px = px[[a for a in w.BASE + MENU[3:]]]
    y, m = np.log(px.ffill()).to_numpy(), np.full(px.shape, np.nan)
    for d in w.signal_days(px.index, o):
        if d >= 12 * w.M and px.index[d] >= pd.Timestamp(w.START):
            m[d] = sum(window(way, y[d - k * w.M:d + 1]) for k in (3, 6, 12)) / 3
    r, t, _ = w.simulate(px, PLANS[plan](), o, mom=pd.DataFrame(m, px.index, px.columns))
    return *a, r, t


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex:
        res = list(ex.map(job, [(d, p, k, o) for d in PX for p in PLANS for k in WAYS for o in range(0, 20, 2)], chunksize=5))
    for d, f, t in (("long", "1997", "2026"), ("long", "1997", "2009"), ("long", "2010", "2026"), ("etf", "2012", "2026")):
        for p in PLANS:
            print(f"\n{p}, {d} {f}-{t}\n", pd.DataFrame({k: pd.DataFrame([{**w.measures(r[f:t]), "traded %/yr": q * 100} for a, b, c, o, r, q in res if (a, b, c) == (d, p, k)]).mean() for k in WAYS}).T.round(2).to_string())
