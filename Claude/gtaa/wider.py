"""Does the rotation improve with more share markets to choose from?   python wider.py --download, then python wider.py

Whole groups are added, never single winners: ten US sectors, 17 countries, styles (growth, value, small, Nasdaq). Before December 1998 the sectors
are Fidelity's sector funds, which are actively managed (industrials join a year later). SEK, 0.25% per trade, ten start days a month, April 1997 to December 2026."""
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
import pandas as pd

import data
from strategy import M, Config, run, signal_days

SECTORS = {"Tech": ("XLK", "FSPTX"), "Health": ("XLV", "FSPHX"), "Energy": ("XLE", "FSENX"), "Financials": ("XLF", "FIDSX"), "Utilities": ("XLU", "FSUTX"),
           "Staples": ("XLP", "FDFAX"), "Consumer": ("XLY", "FSCPX"), "Industrials": ("XLI",), "Materials": ("XLB", "FSDPX"), "Communication": ("VOX", "FBMPX")}
COUNTRIES = {"Australia": "EWA", "Austria": "EWO", "Belgium": "EWK", "Canada": "EWC", "France": "EWQ", "Germany": "EWG", "Hong Kong": "EWH", "Italy": "EWI",
             "Japan": "EWJ", "Malaysia": "EWM", "Mexico": "EWW", "Netherlands": "EWN", "Singapore": "EWS", "Spain": "EWP", "Switzerland": "EWL", "UK": "EWU"}
STYLES = {"US growth": ("VIGRX",), "US value": ("VIVAX",), "US small": ("NAESX",), "Nasdaq": ("QQQ", "^NDX")}
BASE = ("Sweden", "USA", "Emerging", "Property", "Commodities", "Gold", "Treasury 20y")
SHARES = ("Sweden", "USA", "Emerging")
OTHER = tuple(a for a in BASE if a not in SHARES)
REGIONS = ("Europe", "Japan ", "World ex US")
FILE = data.CACHE / "wider.parquet"
COST, START = .0025, "1997-03-01"


def download():
    menu = {**SECTORS, **{k: (v,) for k, v in COUNTRIES.items()}, **STYLES}
    with ThreadPoolExecutor(6) as ex:
        raw = dict(zip(sorted({t for v in menu.values() for t in v}), ex.map(data.yahoo, sorted({t for v in menu.values() for t in v}))))
    px = data.load("long")
    usd = px["USA"] / data.yahoo("VFINX").reindex(px.index).ffill()  # the currency series data.py used
    out = {}
    for k, v in menu.items():
        s = raw[v[0]] if len(v) == 1 else data.splice(raw[v[0]], raw[v[1]])
        out[k] = s.reindex(px.index.union(s.index)).ffill().reindex(px.index) * usd
    out = pd.DataFrame(out)
    out["Japan "] = px["Japan"]
    px.drop(columns=["Japan", "US small"]).join(out).to_parquet(FILE)


def order(m, names):
    x = m[list(names)].dropna()
    return list(x.sort_values(ascending=False, kind="stable").index)


US = {"USA", "Nasdaq", "US small", "US value", "US growth", *SECTORS}


def take(rank, held, n, keep, max_us=None):
    """Keep what is held and still ranks among the `keep` best, then fill up from the top, with at most max_us US markets."""
    out = []
    for a in [a for a in rank[:keep] if a in held] + rank:
        if len(out) < n and a not in out and not (max_us is not None and a in US and sum(x in US for x in out) >= max_us):
            out.append(a)
    return out


def flat(menu, n=3, keep=4):
    """One list, own the n strongest."""
    return lambda m, held: {a: 1 / n for a in take(order(m, menu), held, n, keep)}


def layered(menu, per=1, keep=2, max_us=None):
    """Today's rule decides how much goes to shares. That part then goes to the strongest of a wider share menu, `per` markets for each third."""
    state = []

    def f(m, held):
        state[:] = take(order(m, BASE), state, 3, 4)
        k = sum(a in SHARES for a in state)
        w = {a: 1 / 3 for a in state if a not in SHARES}
        return {**w, **{a: 1 / 3 / per for a in take(order(m, menu), held, k * per, max(k * per * keep, 1), max_us)}} if k else w
    f.state = state
    return f


def fixed_shares(menu, n, share, keep=2):
    """A fixed part always in the n strongest share markets, the rest in the two strongest of the four other assets."""
    return lambda m, held: {**{a: share / n for a in take(order(m, menu), held, n, n * keep)}, **{a: (1 - share) / 2 for a in take(order(m, OTHER), held, 2, 3)}}


S, C, Y = tuple(SECTORS), tuple(COUNTRIES), tuple(STYLES)
ALL = SHARES + S + C + Y
PLANS = {
    "Today: 7 assets, own 3": lambda: flat(BASE),
    "+ Europe, Japan, world ex US, own 3": lambda: flat(BASE + REGIONS, 3, 5),
    "+ styles, own 3": lambda: flat(BASE + Y, 3, 5),
    "+ sectors, own 3": lambda: flat(BASE + S, 3, 6),
    "+ sectors, own 5": lambda: flat(BASE + S, 5, 10),
    "+ countries, own 3": lambda: flat(BASE + C, 3, 6),
    "+ countries, own 5": lambda: flat(BASE + C, 5, 10),
    "+ everything, own 5": lambda: flat(BASE + S + C + Y, 5, 10),
    "Two steps, styles": lambda: layered(SHARES + Y, 1),
    "Two steps, sectors, 1 per third": lambda: layered(SHARES + S, 1),
    "Two steps, sectors, 2 per third": lambda: layered(SHARES + S, 2),
    "Two steps, countries, 2 per third": lambda: layered(SHARES + C, 2),
    "Two steps, everything, 2 per third": lambda: layered(ALL, 2),
    "60% shares always, sectors, 3": lambda: fixed_shares(SHARES + S, 3, .6),
    "60% shares always, everything, 4": lambda: fixed_shares(ALL, 4, .6),
}


def simulate(px, plan, offset, cost=COST, mom=None):
    r = px.ffill().pct_change(fill_method=None).fillna(0).to_numpy()
    mom = sum(px / px.shift(M * k) - 1 for k in (3, 6, 12)) / 3 if mom is None else mom
    col = {a: i for i, a in enumerate(px)}
    days = [d for d in signal_days(px.index, offset) if px.index[d] >= pd.Timestamp(START)]  # every month all holdings go back to their target weight
    w, out, traded, log = {}, {}, 0, []
    for j, d in enumerate(days):
        a, z = d + 1, days[j + 1] + 1 if j + 1 < len(days) else len(px) - 1
        goal = plan(mom.iloc[d], set(w))
        old = dict(w)
        t = sum(abs(goal.get(x, 0) - old.get(x, 0)) for x in {*goal, *old})
        traded += t / 2
        names = list(goal)
        g = np.cumprod(1 + r[a + 1:z + 1][:, [col[x] for x in names]], axis=0) * np.array([goal[x] for x in names])
        v = g.sum(axis=1) + 1 - sum(goal.values())
        q = v / np.concatenate([[1.0], v[:-1]]) - 1
        if len(q):
            q[0] = (1 + q[0]) * (1 - t * cost) - 1
            out.update(zip(px.index[a + 1:z + 1], q))
            w = dict(zip(names, g[-1] / v[-1]))
        log.append((px.index[d], tuple(sorted(goal))))
    return pd.Series(out), traded / len(out) * 261, log


def job(a):
    n, o = a
    r, t, _ = simulate(PX, PLANS[n](), o)
    return n, o, r, t


def measures(r):
    v = (1 + r).cumprod()
    m = v.resample("ME").last().pct_change().dropna()
    return {"return %": (v.iloc[-1] ** (261 / len(r)) - 1) * 100, "vol %": m.std() * 12 ** .5 * 100, "ratio": m.mean() / m.std() * 12 ** .5, "worst fall %": (v / v.cummax() - 1).min() * 100}


if __name__ == "__main__":
    if "--download" in sys.argv:
        download()
        sys.exit()
    PX = pd.read_parquet(FILE)
    print("first prices after 1996-06:", {k: str(v.date()) for k, v in PX.apply(lambda s: s.first_valid_index()).items() if v > pd.Timestamp("1996-06-01")})
    old = run(data.load("long"), Config(BASE, n=3, sell_rank=4, cost=COST), START)[0].dropna()
    new = simulate(PX, PLANS["Today: 7 assets, own 3"](), 0)[0]
    print("check, old and new engine, % a year:", *(round((x ** (261 / k) - 1) * 100, 2) for x, k in ((old.iloc[-1], len(old)), ((1 + new).prod(), len(new)))))
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, [(n, o) for n in PLANS for o in range(0, 20, 2)], chunksize=5))
    pd.DataFrame({f"{n}|{o}": r for n, o, r, _ in res}).to_parquet(data.CACHE / "wider_curves.parquet")
    for name, f, t in (("1997-2026", "1997", "2026"), ("1997-2009", "1997", "2009"), ("2010-2026", "2010", "2026"), ("last ten years", "2017", "2026")):
        print(f"\n{name}\n", pd.DataFrame({n: pd.DataFrame([{**measures(r[f:t]), "traded %/yr": q * 100} for k, o, r, q in res if k == n]).mean() for n in PLANS}).T.round(2).to_string())
