"""What share weights do to the whole portfolio, and whether the gain is luck.   python sizing_whole.py    (after ../momentum/sizing.py)

70% rotation (average of 20 start days), 30% momentum, reset monthly. Bootstrap: blocks of 6 months, 2000 draws."""
from dataclasses import replace

import numpy as np
import pandas as pd

import data
from combine import MOM
from fund_backtest import V
from strategy import run

cfg = V["7 ETFs"][1]
px = data.load("long")
rot = pd.DataFrame({o: run(px, replace(cfg, offset=o), "1997-02-01")[0] for o in range(20)}).ffill().pct_change()
rot = (1 + rot.mean(axis=1)).resample("ME").prod() - 1
s = pd.read_parquet(MOM / "sizing.parquet")
names = ["Equal at purchase (yours)", "Equal, trim above 15%", "Equal, 15 shares", "Inverse volatility, at purchase", "Inverse volatility, every month", "Least volatile mix, every month"]
ratio = lambda r: r.mean(axis=0) / r.std(axis=0) * 12 ** .5
rng = np.random.default_rng(0)
for m in ("se", "nordic", "helsinki", "europe"):
    c = [k for k in s if k.startswith(m + "|")]
    d = s[c].dropna(how="all").fillna(0)
    d = (1 + d).resample("ME").prod() - 1
    a = pd.DataFrame({n: d[[k for k in c if k.split("|")[1] == n]].mean(axis=1) for n in names}).iloc[1:-1]
    r = rot.reindex(a.index)
    a, r = a[r.notna()], r.dropna()
    w = a.mul(.3).add(r * .7, axis=0)
    T, b = len(a), 6
    i = (rng.integers(0, T, (2000, T // b + 1))[:, :, None] + np.arange(b)).reshape(2000, -1)[:, :T] % T
    x = a.to_numpy()[i]
    q = x.mean(axis=1) / x.std(axis=1) * 12 ** .5
    v = (1 + w).cumprod()
    print(f"\n{m}, {a.index[0]:%Y-%m} to {a.index[-1]:%Y-%m}, average start day\n", pd.DataFrame({
        "momentum volatility %": a.std() * 12 ** .5 * 100, "momentum ratio": ratio(a), "better than equal in % of draws": (q > q[:, [0]]).mean(axis=0) * 100,
        "whole return %": ((1 + w).prod() ** (12 / T) - 1) * 100, "whole volatility %": w.std() * 12 ** .5 * 100, "whole worst fall %": (v / v.cummax() - 1).min() * 100}).round(2).to_string())
