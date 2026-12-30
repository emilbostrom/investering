"""Where the world index's lead comes from, and an All Weather style mix.   python why_index.py"""
from dataclasses import replace

import numpy as np
import pandas as pd

import data
import review
from strategy import CLASS, run

if __name__ == "__main__":
    b, px = review.build()
    m = (1 + px.pct_change(fill_method=None).fillna(0)).resample("ME").prod() - 1
    b["rest of world"] = m["World ex US"].reindex(b.index)
    vol = px[list(review.cfg.assets)].pct_change(fill_method=None).rolling(261).std().resample("ME").last().shift(1)
    vol = vol[["USA", "Emerging", "Treasury 20y", "Gold", "Commodities"]].reindex(b.index)
    w = 1 / vol
    w = w.div(w.sum(axis=1), axis=0)
    b["equal risk (Dalio style)"] = (w * m[w.columns].reindex(b.index)).sum(axis=1) - .001 / 12
    b["equal risk, borrowed 1.5x"] = 1.5 * b["equal risk (Dalio style)"] - .5 * (b.bill + .01 / 12)
    b["plan"] = review.hold(b, dict(rotation=.7, momentum=.15, value=.15))
    c = ["world", "USA", "rest of world", "rotation", "momentum", "value", "plan", "equal risk (Dalio style)", "equal risk, borrowed 1.5x"]
    for f, t in (("1997", "2026"), ("1997", "2009-02"), ("2000", "2009"), ("2009-03", "2026"), ("2010", "2026"), ("2016-12", "2026")):
        print(f"\n{f} to {t}\n{review.table(b.loc[f:t, c]).round(1).to_string()}")
    held = {}
    for o in range(20):
        for d, a in run(px, replace(review.cfg, offset=o), "1997-02-01")[1].items():
            held.setdefault(pd.Timestamp(d).year, []).append(pd.Series([CLASS[k] for k in a]).value_counts() / 3)
    h = pd.DataFrame({y: pd.DataFrame(v).fillna(0).mean() for y, v in held.items()}).T.fillna(0) * 100
    print("\nWhat the rotation owned, % of the money\n", pd.DataFrame({"all years": h.mean(), "1997-2009": h.loc[:2009].mean(), "2010 on": h.loc[2010:].mean()}).round(0).to_string())
