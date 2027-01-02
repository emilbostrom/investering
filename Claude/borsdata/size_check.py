"""Does 1 MSEK a day with at least 2,000 MSEK in market value beat 5 MSEK a day for momentum, with dearer trades and without the best shares?   python -W ignore size_check.py"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import share_test as t

NEW = {"floor": 1e6, "cap": 2000}


def go(a):
    name, k, cost, skip = a
    def rule(d):
        order, can = t.momentum(d, **k)
        return [x for x in order if x not in skip], can
    got = [t.simulate(rule, s, cost=cost) for s in t.starts("momentum")]
    cut = lambda a, z: np.mean([t.stats(r[a:z])["return"] for r, *_ in got])
    gain = {}
    for _, log, _ in got:
        d = list(log)
        for i, x in enumerate(d[:-1]):
            p = t.FULL.iloc[[t.DAYS.get_loc(x) + 1, t.DAYS.get_loc(d[i + 1]) + 1]][log[x]]
            for s, g in (p.iloc[1] / p.iloc[0] - 1).items():
                gain[s] = gain.get(s, 0) + g * 10 / len(got)
    thin = np.mean([t.LIQ.iloc[t.DAYS.get_loc(x)][v].lt(5e6).mean() for x, v in got[0][1].items() if v and x.year < 2019]), np.mean([t.LIQ.iloc[t.DAYS.get_loc(x)][v].lt(5e6).mean() for x, v in got[0][1].items() if v and x.year >= 2019])
    return name, {"return": cut("2008", "2026"), "2008-2012": cut("2008", "2012"), "2013-2018": cut("2013", "2018"), "2019-2026": cut("2019", "2026"), "owned under 5 MSEK to 2018": thin[0] * 100, "from 2019": thin[1] * 100}, gain


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        a = list(ex.map(go, [("now", {}, .0035, ()), ("new", NEW, .0035, ()), ("new, cost 0.7%", NEW, .007, ()), ("new, cost 1%", NEW, .01, ())]))
        best = {n: list(pd.Series(g).nlargest(10).index) for n, _, g in a}
        for n in ("now", "new"):
            print(n, "most helpful shares:", ", ".join(t.COMPANY.name[x] for x in best[n]))
        b = list(ex.map(go, [(f"{n}, without its {m} best", k, .0035, tuple(best[n][:m])) for m in (5, 10) for n, k in (("now", {}), ("new", NEW))]))
    print(pd.DataFrame({n: r for n, r, _ in a + b}).T.round(1).to_string())
