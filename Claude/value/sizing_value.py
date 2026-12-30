"""Should the value shares have different weights?   python sizing_value.py    (needs swedish_test.py --download)

Own 10, review quarterly, sell below 20. A share is sized once, when it is bought. 12 start months."""
import numpy as np
import pandas as pd

import how_often as h

vol = h.P.pct_change(fill_method=None).rolling(60, min_periods=40).std()


def inverse(names, d):
    return (1 / vol.iloc[d][names].fillna(.02).clip(lower=.005)).to_numpy()


def plan(first, size=None, n=10, band=20):
    own, months, curve, traded, scale = {}, h.ends[first:], [], 0, 1
    months = months[::3]
    for j, d in enumerate(months):
        t, end = d + 1, months[j + 1] + 1 if j + 1 < len(months) else len(h.I) - 1
        o = h.order(d)
        keep = [x for x in own if x in o[:band]]
        new = [x for x in o if x not in keep][:n - len(keep)]
        value = sum(own.values()) if own else 1
        free = value - sum(own[x] for x in keep)
        w = np.ones(len(new)) if size is None else size(new, d) if new else np.ones(0)
        goal = {**{x: own[x] for x in keep}, **dict(zip(new, free * w / w.sum()))} if new else {x: own[x] / sum(own[y] for y in keep) * value for x in keep}
        trade = sum(abs(goal.get(x, 0) - own.get(x, 0)) for x in {*goal, *own})
        traded += trade / 2 / value if j else 0
        f = 1 - trade * h.COST / value
        path = sum(h.P[x].iloc[t:end + 1] / h.P[x].iloc[t] * v * f for x, v in goal.items())
        curve.append(path if j == 0 else path.iloc[1:])
        own = {x: v * f * h.P[x].iloc[end] / h.P[x].iloc[t] for x, v in goal.items()}
    v = pd.concat(curve)
    r = v.pct_change().dropna()
    return {"return %": (v.iloc[-1] ** (261 / len(v)) - 1) * 100, "volatility %": r.std() * 261 ** .5 * 100, "ratio": r.mean() / r.std() * 261 ** .5,
            "worst fall %": (v / v.cummax() - 1).min() * 100}


if __name__ == "__main__":
    plans = {"equal": {}, "inverse volatility": dict(size=inverse), "equal, 20 shares": dict(n=20, band=40), "inverse volatility, 20 shares": dict(size=inverse, n=20, band=40)}
    out = {k: pd.DataFrame([plan(f, **a) for f in range(12)]) for k, a in plans.items()}
    print(pd.DataFrame({k: v.mean() for k, v in out.items()}).T.round(2).to_string())
    print("inverse volatility had the better ratio in", int((out["inverse volatility"].ratio > out["equal"].ratio).sum()), "of 12 start months")
    print("check, equal, first start month, how_often.py:", round(h.plan(0, 3, 20)[0], 2), "here:", round(out["equal"]["return %"][0], 2))
