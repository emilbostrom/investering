"""Residual momentum instead of 3/6/12 months in trending value.   python residual_value.py    (needs swedish_test.py --download)
A longer test with a stand-in for value: ../momentum/residual_check.py --cheap europe

Own 10, review quarterly, sell below 20, cheapest 40%. 12 start months. The last block is the momentum strategy on the same shares."""
import numpy as np
import pandas as pd

import how_often as h
import trending_value as tv

r = h.P.pct_change(fill_method=None)
r = r.where(r.abs() < 3)
big = h.msek.ffill() >= 5
mkt = r.where(big).mean(axis=1)
beta = r.rolling(252, min_periods=150).cov(mkt).div(mkt.rolling(252, min_periods=150).var(), axis=0)


def residual(d, names):
    e = r.iloc[max(d - 251, 0):d - 20][names]
    e = e.sub(np.outer(mkt.iloc[max(d - 251, 0):d - 20], beta.iloc[d][names]))
    ok = e.notna().sum() >= 150
    return (e.sum() / (e.std() * len(e) ** .5)).where(ok)


def base(day):
    t = h.s.table(day, h.close, h.total, h.msek, h.y, h.info)
    t["name"] = t["name"].str.replace(".ST", "", regex=False).str.replace(r"-([A-D])$", r" \1", regex=True)
    t = tv.universe(t)
    t["name"] = t["name"].str.replace(r" ([A-D])$", r"-\1", regex=True) + ".ST"
    return t.reset_index(drop=True)


def value_order(way):
    memo = {}

    def f(day):
        if day not in memo:
            t = base(day)
            t["c"] = tv.cheapness(t)[0]
            t = t.nlargest(int(np.ceil(len(t) * .4)), "c")
            res = residual(day, list(t["name"])).to_numpy()
            gain = t[["m3", "m6", "m12"]].mean(axis=1).to_numpy()
            t["m"] = {"gain": gain, "residual": res, "both": pd.Series(gain).rank(pct=True).to_numpy() + pd.Series(res).rank(pct=True).to_numpy()}[way]
            memo[day] = list(t.dropna(subset=["m"]).sort_values("m", ascending=False)["name"])
        return memo[day]
    return f


def share_order(way):
    memo = {}

    def f(day):
        if day not in memo:
            t = base(day)
            t["m"] = residual(day, list(t["name"])).to_numpy() if way == "residual" else t[["m3", "m6", "m12"]].mean(axis=1)
            memo[day] = list(t.dropna(subset=["m"]).sort_values("m", ascending=False)["name"])
        return memo[day]
    return f


def show(title, orders, **plan):
    old, out = h.order, {}
    for k, f in orders.items():
        h.order = f
        q = np.array([h.plan(a, **plan) for a in range(12)])
        out[k] = {"return %": q[:, 0].mean(), "lowest": q[:, 0].min(), "highest": q[:, 0].max(), "volatility %": q[:, 1].mean(), "worst fall %": q[:, 2].mean(), "replaced %/yr": q[:, 3].mean(), "q": q}
    h.order = old
    a, b = out["gain"]["q"], out["residual"]["q"]
    print(f"\n{title}\n", pd.DataFrame({k: {i: j for i, j in v.items() if i != "q"} for k, v in out.items()}).T.round(1).to_string(), f"\nresidual better in {int((b[:, 0] > a[:, 0]).sum())} of 12 start months")


if __name__ == "__main__":
    print("size of the lists, value, first and last review:", [len(value_order("residual")(d)) for d in (h.ends[0], h.ends[-1])])
    show("Trending value, Sweden, May 2023 to December 2026", {k: value_order(k) for k in ("gain", "residual", "both")}, every=3, band=20)
    show("Momentum, Sweden, the same years and shares", {k: share_order(k) for k in ("gain", "residual")}, every=1, band=30)
    import pandas as pd
    q = {}
    for k in ("gain", "residual"):  # after the older price archive ends
        f, own, v = share_order(k), [], []
        days = [d for d in h.ends if h.I[d] >= pd.Timestamp("2025-10-31")]
        for d, z in zip(days, [*days[1:], len(h.I) - 2]):
            o = f(d)
            own = [x for x in own if x in o[:30]]
            own += [x for x in o if x not in own][:10 - len(own)]
            v.append((h.P[own].iloc[z + 1] / h.P[own].iloc[d + 1] - 1).mean())
        q[k] = round((np.prod([1 + x for x in v]) - 1) * 100, 1)
    print("\nMomentum on data newer than the archive used so far, November 2025 to December 2026, equal weights, before costs, %:", q)
