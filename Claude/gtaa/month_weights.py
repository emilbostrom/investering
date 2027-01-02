"""Do other weights on the 3, 6 and 12-month returns work better? First half's rule, ten trade days.   python month_weights.py"""
import numpy as np
import pandas as pd

import data
from strategy import M, Config, select, stats, run
from today import ASSETS
import strategy

WAYS = {"equal (now)": (1, 1, 1), "more on 3 (3-2-1)": (3, 2, 1), "more on 6 (1-2-1)": (1, 2, 1), "more on 12 (1-2-3)": (1, 2, 3), "per month (4-2-1)": (4, 2, 1),
        "only 3": (1, 0, 0), "only 6": (0, 1, 0), "only 12": (0, 0, 1), "3 and 12": (1, 0, 1), "6 and 12": (0, 1, 1), "3 and 6": (1, 1, 0)}


def one(px, w, start):
    """strategy.run averages the returns over `lookbacks`, so a weight is a lookback repeated that many times."""
    look = tuple(m for m, k in zip((3, 6, 12), w) for _ in range(k))
    return [run(px, Config(ASSETS, n=3, sell_rank=4, lookbacks=look, offset=o), start)[0] for o in range(0, 20, 2)]


if __name__ == "__main__":
    for name, start, cuts in (("long", "1997-04-01", (("1997", "2004"), ("2005", "2011"), ("2012", "2018"), ("2019", "2026"))), ("etf", "2012-01-01", (("2012", "2018"), ("2019", "2026")))):
        px, t = data.load(name), {}
        for k, w in WAYS.items():
            vs = one(px, w, start)
            q = pd.DataFrame([stats(v) for v in vs])
            t[k] = {"return": q["return"].mean() * 100, "lowest day": q["return"].min() * 100, "highest day": q["return"].max() * 100, "ratio": q.sharpe0.mean(), "worst fall": q["worst fall"].mean() * 100,
                    **{f"{a}-{z}": np.mean([stats(v[a:z])["return"] for v in vs]) * 100 for a, z in cuts}}
        t = pd.DataFrame(t).T
        print(f"\n{name}\n{t.round(2).to_string()}\nrank of each period's best:", {c: t[c].idxmax() for c in t.columns if "-" in c})
