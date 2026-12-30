"""Does trading more often, or selling gradually instead of at a rank cliff, help?
Run after validate.py has built its caches.

Every rule is run on five start days per market. "Check every N days" is how often ranks are
looked at; the trade happens at the next close. Costs are 0.35% of each trade's value.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import backtest as b
import validate as v
from strategy import MONTH, Config, Data, stats

COST = 0.0035
PHASES = 5
SHORT = ["Sweden", "Nordic", "Helsinki", "Europe"]
G = {}


def cliff(n=10, sell=20):
    """Buy the best until n are held, sell everything ranked below `sell`."""
    def f(rank, w, units, cash):
        w = np.where(rank > sell, 0.0, w)
        cash = 1 - w.sum()
        new = [i for i in np.argsort(rank)[:sell] if w[i] == 0 and rank[i] <= sell][:max(n - np.count_nonzero(w), 0)]
        if new:
            w[new] = min(1 / n, max(cash, 0) / len(new))
        return w, units
    return f


def fade(n=10, start=15, end=30):
    """Full position to rank `start`, then sold in steps down to zero at rank `end`."""
    def f(rank, w, units, cash):
        full = np.clip((end - rank) / (end - start), 0, 1)
        full = np.ceil(full * 4) / 4                    # quarters, to avoid tiny orders
        held = w > 0
        cut = held & (full < units)
        w = np.where(cut, w * full / np.where(units > 0, units, 1), w)
        units = np.where(cut, full, units)
        units = np.where(w > 0, units, 0.0)
        cash = 1 - w.sum()
        for i in np.argsort(rank)[:start]:
            if cash < 0.5 / n:
                break
            if units[i] < 1 and rank[i] <= start:       # new, or topped back up
                x = min((1 - units[i]) / n, cash)
                w[i] += x
                units[i] = 1.0
                cash -= x
        return w, units
    return f


def glide(k=20, speed=1.0, band=0.0):
    """Weight falls in a straight line with rank, reaching zero at rank k. Each time, move
    `speed` of the way to the target, but only for positions more than `band` away from it."""
    def f(rank, w, units, cash):
        t = np.clip(1 - (rank - 1) / k, 0, None)
        t = t / max(t.sum(), 1e-12)
        d = speed * (t - w)
        d = np.where((t == 0) & (w < 0.02), -w, d)      # clear out leftovers
        d = np.where((np.abs(t - w) < band) & ~((t == 0) & (w < 0.02)), 0, d)
        new = w + d
        s = new.sum()
        if s > 1 + 1e-9:                                     # never borrow: shrink the buys
            buy = d > 0
            new = np.where(buy, w + d * max(0, 1 - (s - 1) / d[buy].sum()), new)
        return np.clip(new, 0, None), units
    return f


RULES = {  # name: (days between checks, rule, options)
    "Monthly, sell below 20 (your rule)": (21, cliff(), {}),
    "Quarterly, sell below 20": (63, cliff(), {}),
    "Every 2 weeks, sell below 20": (10, cliff(), {}),
    "Weekly, sell below 20": (5, cliff(), {}),
    "Daily, sell below 20": (1, cliff(), {}),
    "Weekly, sell below 10": (5, cliff(10, 10), {}),
    "Weekly, sell below 30": (5, cliff(10, 30), {}),
    "Weekly, sell below 40": (5, cliff(10, 40), {}),
    "Monthly, sell below 10": (21, cliff(10, 10), {}),
    "Monthly, sell below 30": (21, cliff(10, 30), {}),
    "Monthly, sell below 40": (21, cliff(10, 40), {}),
    "Monthly, fade out rank 15-30": (21, fade(), {}),
    "Monthly, fade out rank 10-20": (21, fade(10, 10, 20), {}),
    "Monthly, fade out rank 10-30": (21, fade(10, 10, 30), {}),
    "Monthly, fade out rank 15-40": (21, fade(10, 15, 40), {}),
    "Monthly, fade out rank 20-40": (21, fade(10, 20, 40), {}),
    "Monthly, fade 15-30, no buys in downtrend": (21, fade(), {"trend": True}),
    "Weekly, fade out rank 15-30": (5, fade(), {}),
    "Weekly, fade out rank 10-40": (5, fade(10, 10, 40), {}),
    "Monthly, weight by rank": (21, glide(), {}),
    "Weekly, weight by rank": (5, glide(), {}),
    "Weekly, weight by rank, move 25%": (5, glide(speed=.25), {}),
    "Weekly, weight by rank, only if >3% off": (5, glide(band=.03), {}),
    "Monthly, weight by rank, move 50%": (21, glide(speed=.5), {}),
    "Weekly, 4-week average rank, sell below 20": (5, cliff(), {"smooth": 4}),
    "Monthly, no buys in downtrend": (21, cliff(), {"trend": True}),
    "Weekly, no buys in downtrend": (5, cliff(), {"trend": True}),
    "Monthly, ranks 1 week old": (21, cliff(), {"lag": 5}),
    "Monthly, ranks 2 weeks old": (21, cliff(), {"lag": 10}),
    "Monthly, ranks 1 month old": (21, cliff(), {"lag": 21}),
}


def _ranks(ds):
    D, cfg = G["D"], G["cfg"]
    out = np.full((len(ds), D.p.shape[1]), 9999.0)
    for k, d in enumerate(ds):
        s = D.scores(d, cfg)
        out[k, D.p.columns.get_indexer(s.index)] = np.arange(1, len(s) + 1)
    return out


def simulate(step, rule, phase, smooth=1, trend=False, lag=0, cost=COST):
    D, R, first = G["D"], G["R"], G["first"]
    n = len(D.dates)
    # common start: 21 days of slack so every phase and lag has ranks
    days = range(first + 21 + round(phase * step / PHASES), n - 2, step)
    w, units, gross, net, traded, orders, inv = np.zeros(R.shape[1]), np.zeros(R.shape[1]), [], [], 0.0, 0, []
    for d in days:
        t0, t1 = d + 1, min(d + step, n - 2) + 1
        rank = R[d - lag - first]
        if smooth > 1:
            a = np.mean([R[d - 5 * j - first] for j in range(smooth)], axis=0)
            rank = np.where(rank < 9999, a.argsort().argsort() + 1.0, 9999)
        new, units = rule(rank, w.copy(), units, 1 - w.sum())
        if trend and not G["up"][d]:                    # sells go ahead, buys wait
            new = np.minimum(new, w)
            units = np.where(new > 0, units, 0)
        dw = np.abs(new - w)
        traded += dw.sum()
        orders += int((dw > 1e-9).sum())
        inv.append(new.sum())
        idx = np.flatnonzero(new)
        g = np.cumprod(1 + D.ret[t0 + 1:t1 + 1][:, idx], axis=0) * new[idx]
        eq = g.sum(axis=1) + 1 - new.sum()
        r = eq / np.concatenate([[1.0], eq[:-1]]) - 1
        gross.append(r)
        q = r.copy()
        q[0] = (1 + q[0]) * (1 - dw.sum() * cost) - 1
        net.append(q)
        w = np.zeros_like(new)
        w[idx] = g[-1] / eq[-1]
    i = D.dates[days[0] + 2:][:sum(map(len, net))]
    yrs = len(i) / 252
    return pd.Series(np.concatenate(net), i), pd.Series(np.concatenate(gross), i), traded / 2 / yrs, orders / yrs, np.mean(inv)


def one(a):
    name, ph = a
    step, rule, kw = RULES[name]
    return name, ph, simulate(step, rule, ph, **kw)


def main():
    rows, monthly = [], {}
    for m, (name, floor) in zip(SHORT, v.MARKETS.values()):
        Data.liq_floor = floor
        D = Data(v.panel(name))
        G.update(D=D, cfg=Config(min_turnover=floor), first=12 * MONTH, up=D.trend(10))
        with ProcessPoolExecutor() as ex:               # workers inherit G
            G["R"] = np.vstack(list(ex.map(_ranks, np.array_split(range(12 * MONTH, len(D.dates)), 16))))
        with ProcessPoolExecutor() as ex:
            res = {(n, p): r for n, p, r in ex.map(one, [(n, p) for n in RULES for p in range(PHASES)], chunksize=2)}
        start = max(r[0].index[0] for r in res.values())      # same period for every rule
        res = {k: (r[0][start:], r[1][start:], *r[2:]) for k, r in res.items()}
        for n in RULES:
            q = [res[n, p] for p in range(PHASES)]
            s, g = [stats(x[0]) for x in q], [stats(x[1])["CAGR %"] for x in q]
            c = [k["CAGR %"] for k in s]
            rows.append({"rule": n, "market": m, "net": np.mean(c), "gross": np.mean(g), "MaxDD": np.mean([k["MaxDD %"] for k in s]),
                         "Sharpe": np.mean([k["Sharpe"] for k in s]), "spread": np.ptp(c), "turnover": np.mean([x[2] for x in q]),
                         "orders/yr": np.mean([x[3] for x in q]), "invested": np.mean([x[4] for x in q])})
            avg = pd.concat([x[0] for x in q], axis=1, sort=True).fillna(0).mean(axis=1)
            monthly[n, m] = (1 + avg).resample("ME").prod() - 1
    T = pd.DataFrame(rows).set_index(["rule", "market"])
    avg = T.groupby("rule").mean().loc[list(RULES)]
    base = list(RULES)[0]
    avg["better in"] = [(T.loc[n]["net"] > T.loc[base]["net"]).sum() for n in RULES]
    ts = []
    for n in RULES:                                     # pooled over markets, by calendar month
        d = pd.concat([monthly[n, m] - monthly[base, m] for m in SHORT], axis=1, sort=True).mean(axis=1)
        ts.append(d.mean() / d.std() * len(d) ** .5 if d.std() > 0 else 0)
    avg["t vs yours"] = ts
    text = avg.round(2).to_string() + "\n\nNet yearly return by market\n" + T["net"].unstack()[SHORT].loc[list(RULES)].round(1).to_string() \
        + "\n\nWorst fall by market\n" + T["MaxDD"].unstack()[SHORT].loc[list(RULES)].round(0).to_string()
    avg.round(3).to_csv(b.OUT / "frequency.csv")
    (b.OUT / "frequency.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
