"""How often to renew the trending value shares?  python how_often.py    (needs swedish_test.py --download)

Every plan is run from each possible start month. Turnover is the share of the money replaced per year."""
import numpy as np
import pandas as pd

import swedish_test as s
import trending_value as tv

COST = .0035
close, total, volume, y, info = s.load()
msek = (close * volume).rolling(50, min_periods=30).median() / 1e6
I, P = close.index, total.ffill()
ends = [k for k in np.flatnonzero(I.month[:-1] != I.month[1:]) if I[k] >= pd.Timestamp("2023-04-01")]
lists = {}


def order(day):
    if day not in lists:
        t = s.table(day, close, total, msek, y, info)
        t["name"] = t["name"].str.replace(".ST", "", regex=False).str.replace(r"-([A-D])$", r" \1", regex=True)
        r = tv.rank(tv.universe(t), .4)["name"]
        lists[day] = list(r.str.replace(r" ([A-D])$", r"-\1", regex=True) + ".ST")
    return lists[day]


def plan(first, every, band=0, groups=1, n=10):
    """Return (yearly return, worst fall, turnover). groups > 1: that many sets of n shares, one renewed at each review."""
    months = ends[first:]
    sets, cash, traded, curve = [{} for _ in range(groups)], [1 / groups] * groups, 0.0, []
    for j, d in enumerate(months):
        t, end = d + 1, (months[j + 1] + 1 if j + 1 < len(months) else len(I) - 1)
        if j % every == 0:
            g = (j // every) % groups
            todo = range(groups) if j == 0 else [g]  # everything is bought at the start
            for k in todo:
                o, old = order(d), sets[k]
                keep = [x for x in old if x in o[:band]] if band else []
                skip = 0 if groups == 1 or j else k * n  # at the start the sets take the next names on the list
                rest = [x for x in o if x not in keep]
                new = keep + rest[skip:][:n - len(keep)]
                value = sum(old.values()) + cash[k]
                goal = {x: value / n for x in new}
                if band and old:  # leave the kept ones alone, spread the freed money
                    free = value - sum(old[x] for x in keep)
                    goal = {**{x: old[x] for x in keep}, **{x: free / (n - len(keep)) for x in new if x not in keep}}
                trade = sum(abs(goal.get(x, 0) - old.get(x, 0)) for x in set(goal) | set(old))
                if j:
                    traded += trade / 2 / sum(sum(q.values()) for q in sets)
                f = 1 - trade * COST / value
                sets[k], cash[k] = {x: v * f for x, v in goal.items()}, 0
        path = sum(P[x].iloc[t:end + 1] / P[x].iloc[t] * v for q in sets for x, v in q.items())
        curve.append(path if j == 0 else path.iloc[1:])
        sets = [{x: v * P[x].iloc[end] / P[x].iloc[t] for x, v in q.items()} for q in sets]
    v = pd.concat(curve)
    years = len(v) / 261
    m = v.resample("ME").last().pct_change().dropna()
    return (v.iloc[-1] ** (1 / years) - 1) * 100, m.std() * 12 ** .5 * 100, (v / v.cummax() - 1).min() * 100, traded / years * 100


if __name__ == "__main__":
    plans = {"10 shares, all renewed yearly": dict(every=12), "10 shares, yearly, sell below 20": dict(every=12, band=20), "10 shares, all renewed quarterly": dict(every=3),
             "10 shares, quarterly, sell below 20": dict(every=3, band=20), "10 shares, quarterly, sell below 30": dict(every=3, band=30),
             "4 sets of 3, one renewed per quarter": dict(every=3, groups=4, n=3)}
    out = {}
    for k, a in plans.items():
        r = np.array([plan(f, **a) for f in range(12)])
        out[k] = {"return %": r[:, 0].mean(), "lowest start": r[:, 0].min(), "highest start": r[:, 0].max(), "spread": r[:, 0].std(), "volatility %": r[:, 1].mean(),
                  "worst fall %": r[:, 2].mean(), "replaced per year %": r[:, 3].mean()}
    print("12 start months, May 2023 to April 2024, all until December 2026\n", pd.DataFrame(out).T.round(1).to_string())
