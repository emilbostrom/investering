"""What does each of the seven assets add? Leave one out at a time (own 3, sell below 4).   python commodities.py"""
import numpy as np
import pandas as pd

import data
from strategy import Config, run, stats
from today import ASSETS

for name, start in (("long", "2004-01-01"), ("etf", "2012-01-01")):
    px = data.load(name)
    res, held = {}, []
    for out in ("nothing", *ASSETS):
        vs = []
        for o in range(0, 20, 2):
            v, h, _ = run(px, Config(tuple(a for a in ASSETS if a != out), n=3, sell_rank=4, offset=o), start)
            vs.append(v)
            if out == "nothing":
                held += [x for q in h.values() for x in q]
        cut = lambda a, b: np.mean([stats(v[a:b])["return"] for v in vs]) * 100
        q = pd.DataFrame([stats(v) for v in vs]).mean()
        res[out] = {"return": q["return"] * 100, "vol": q.vol * 100, "ratio": q.sharpe0, "worst fall": q["worst fall"] * 100, "to 2011": cut(None, "2011") if name == "long" else np.nan,
                    "2012-2019": cut("2012", "2019"), "2020-": cut("2020", None), "2022": np.mean([v["2022"].iloc[-1] / v[:"2021"].iloc[-1] - 1 for v in vs]) * 100}
    print(f"\n{name}, left out:\n", pd.DataFrame(res).T.round(2).to_string())
    print("share of the months held:", (pd.Series(held).value_counts() / len(held) * 3).round(2).to_dict())
    r = px[list(ASSETS)][start:].resample("ME").last().pct_change()
    p = px[list(ASSETS)][start:].dropna()
    print("on its own, % a year:", ((p.iloc[-1] / p.iloc[0]) ** (261 / len(p)) * 100 - 100).round(1).to_dict(), "\ncommodities' correlation:", r.corr()["Commodities"].round(2).to_dict())
