"""Do the better designs in wider.py depend on tech, on luck or on costs?   python wider_check.py    (after wider.py)"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import wider as w

PX = pd.read_parquet(w.FILE)
T0 = "Today: 7 assets, own 3"
no = lambda menu, *x: tuple(a for a in menu if a not in x)
EXTRA = {
    "Two steps, styles, no Nasdaq": lambda: w.layered(w.SHARES + no(w.Y, "Nasdaq")),
    "Two steps, styles, no Nasdaq or growth": lambda: w.layered(w.SHARES + no(w.Y, "Nasdaq", "US growth")),
    "Two steps, sectors, 2 per third, no tech": lambda: w.layered(w.SHARES + no(w.S, "Tech"), 2),
    "Two steps, sectors, 2 per third, no tech or communication": lambda: w.layered(w.SHARES + no(w.S, "Tech", "Communication"), 2),
    "60% shares always, sectors, no tech": lambda: w.fixed_shares(w.SHARES + no(w.S, "Tech"), 3, .6),
    "+ Nasdaq only, own 3": lambda: w.flat(w.BASE + ("Nasdaq",), 3, 4),
    "Two steps, sectors + Nasdaq, 2 per third": lambda: w.layered(w.SHARES + w.S + ("Nasdaq",), 2),
    "Two steps, sectors + styles, 2 per third": lambda: w.layered(w.SHARES + w.S + w.Y, 2),
}
DROP = [(k, x) for k, m in (("sectors", w.S), ("styles", w.Y)) for x in m]


def job(a):
    kind, k, o = a
    if kind == "extra":
        p, c = EXTRA[k](), w.COST
    elif kind == "cost":
        p, c = w.PLANS[k](), .005
    else:
        g, x = k
        p, c = w.layered(w.SHARES + no(w.S if g == "sectors" else w.Y, x), 2 if g == "sectors" else 1), w.COST
    return kind, k, o, w.simulate(PX, p, o, c)[0]


if __name__ == "__main__":
    good = [T0, "Two steps, styles", "+ styles, own 3", "Two steps, sectors, 2 per third", "+ sectors, own 5", "60% shares always, sectors, 3"]
    todo = [("extra", k, o) for k in EXTRA for o in range(0, 20, 2)] + [("cost", k, o) for k in good for o in range(0, 20, 5)] + [("drop", k, o) for k in DROP for o in range(0, 20, 5)]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, todo, chunksize=4))
    cur = pd.read_parquet(w.data.CACHE / "wider_curves.parquet")
    f = lambda rs: {f"{n} {c}": np.mean([w.measures(r[a:b])[c] for r in rs]) for n, a, b in (("all", "1997", "2026"), ("-2009", "1997", "2009"), ("2010-", "2010", "2026")) for c in ("return %", "ratio")}
    print("Different menus\n", pd.DataFrame({k: f([r for q, x, o, r in res if q == "extra" and x == k]) for k in EXTRA}).T.round(2).to_string())
    print("\nTwice the cost\n", pd.DataFrame({k: f([r for q, x, o, r in res if q == "cost" and x == k]) for k in good}).T.round(2).to_string())
    print("\nTwo steps, one market left out at a time (4 start days)\n", pd.DataFrame({f"{k[0]} without {k[1]}": f([r for q, x, o, r in res if q == "drop" and x == k]) for k in DROP}).T.round(2).to_string())
    m = {n: (1 + cur[[c for c in cur if c.split("|")[0] == n]].mean(axis=1)).resample("ME").prod() - 1 for n in w.PLANS}
    m = pd.DataFrame(m)
    rng, T = np.random.default_rng(3), len(m)
    i = (rng.integers(0, T, (4000, T // 12 + 1))[:, :, None] + np.arange(12)).reshape(4000, -1)[:, :T] % T
    x = m.to_numpy()[i]
    g, q = (1 + x).prod(axis=1) ** (12 / T) - 1, x.mean(axis=1) / x.std(axis=1)
    print("\nBootstrap against today's rule, % of draws with a higher return and a higher ratio\n", pd.DataFrame({"return": (g > g[:, [0]]).mean(axis=0) * 100, "ratio": (q > q[:, [0]]).mean(axis=0) * 100}, m.columns).round(0).to_string())
