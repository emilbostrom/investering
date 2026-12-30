"""Should the ten shares have different weights?   python sizing.py    (after validate.py)

The rules of monthly.py (own 10, sell below rank 30, no new buys in a downtrend), five start days per market, 0.35% per trade.
Volatility is the last 60 trading days. "at purchase" sizes a share once; "every month" moves all shares back to their target."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as b
from curves import MARKETS, OFFSETS, RULES
from strategy import run, select, stats
from validate import _init

COST = .0035


def equal(i, d, x):
    return np.ones(len(i))


def inverse(i, d, x):
    return 1 / x["vol"][d, i].clip(.005)


def mild(i, d, x):
    """Inverse volatility, but no share gets less than 2/3 or more than 1.5 times the normal size."""
    w = inverse(i, d, x)
    return np.clip(w / np.median(1 / x["vol"][d, x["top"]].clip(.005)), 2 / 3, 1.5)


def score(i, d, x):
    """More in the stronger shares: 1.5 times for rank 1 down to 0.5 times for rank 10."""
    return np.interp([x["rank"][k] for k in i], [0, 9], [1.5, .5])


def least(i, d, x):
    """Least volatile mix of the shares from one year of daily returns, half-way shrunk to its diagonal, 3-20% each."""
    if len(i) == 1:
        return np.ones(1)
    r = x["ret"][d - 251:d + 1][:, i]
    c = np.cov(r.T)
    c = (c + np.diag(np.diag(c))) / 2
    n = len(i)
    lo, hi = min(.03, 1 / n), max(.2, 1 / n)
    w, step = np.full(n, 1 / n), 1 / np.linalg.eigvalsh(c)[-1]
    for _ in range(300):
        y = w - step * c @ w
        a, z = y.min() - hi, y.max() - lo
        for _ in range(40):  # shift so that the clipped weights add up to 1
            m = (a + z) / 2
            a, z = (m, z) if np.clip(y - m, lo, hi).sum() > 1 else (a, m)
        w = np.clip(y - m, lo, hi)
    return w


def simulate(data, cfg, size=equal, every=False, cap=None):
    """every: reset all weights monthly. cap: trim shares above this weight once a month."""
    col = {s: i for i, s in enumerate(data.p.columns)}
    x = {"vol": np.nan_to_num(data.vol.to_numpy(), nan=.03), "ret": data.ret}
    days, trend = data.signal_days(cfg.offset), data.trend(cfg.trend_months)
    w, cash, out, traded, big = {}, 1.0, {}, 0.0, []
    for k, d in enumerate(days):
        t0, t1 = d + 1, days[k + 1] + 1 if k + 1 < len(days) else len(data.dates) - 1
        ranked = data.scores(d, cfg)
        kept, new = select(ranked, list(w), cfg, bool(trend[d]))
        top = list(ranked.index[:cfg.sell_rank])
        x["rank"], x["top"] = {col[s]: j for j, s in enumerate(top)}, [col[s] for s in top]
        goal = {s: w[s] for s in kept}
        free = 1 - sum(goal.values())
        if every and kept + new:
            names = kept + new
            v = size([col[s] for s in names], d, x)
            goal = dict(zip(names, v / v.sum() * len(names) / cfg.n_hold))
        elif new:
            ref = size(x["top"][:max(cfg.n_hold, 1)], d, x).mean()
            v = size([col[s] for s in new], d, x) / ref / cfg.n_hold
            goal.update(zip(new, v * min(1, free / v.sum())))
        if cap:
            goal = {s: min(z, cap) for s, z in goal.items()}
        trade = sum(abs(goal.get(s, 0) - w.get(s, 0)) for s in {*goal, *w})
        traded += trade / 2
        cash = 1 - sum(goal.values())
        names = list(goal)
        pos = np.array([goal[s] for s in names])
        big.append(pos.max() if names else 0)
        g = np.cumprod(1 + data.ret[t0 + 1:t1 + 1][:, [col[s] for s in names]], axis=0) * pos
        eq = g.sum(axis=1) + cash
        r = eq / np.concatenate([[1.0], eq[:-1]]) - 1
        if len(r):
            r[0] = (1 + r[0]) * (1 - trade * COST) - 1
            out.update(zip(data.dates[t0 + 1:t1 + 1], r))
            w, cash = dict(zip(names, g[-1] / eq[-1])), cash / eq[-1]
    return pd.Series(out), traded / len(out) * 252, np.mean(big)


T20 = replace(RULES, n_hold=20, sell_rank=60)
PLANS = {"Equal at purchase (yours)": (RULES, {}), "Equal, reset every month": (RULES, dict(every=True)), "Equal, trim above 15%": (RULES, dict(cap=.15)),
         "Inverse volatility, at purchase": (RULES, dict(size=inverse)), "Mild inverse volatility, at purchase": (RULES, dict(size=mild)),
         "Inverse volatility, every month": (RULES, dict(size=inverse, every=True)), "Least volatile mix, every month": (RULES, dict(size=least, every=True)),
         "More in the strongest, at purchase": (RULES, dict(size=score)), "Equal, 15 shares": (replace(RULES, n_hold=15, sell_rank=45), {}),
         "Equal, 20 shares": (T20, {}), "Inverse volatility, 20 shares": (T20, dict(size=inverse))}


def job(a):
    name, o, floor = a
    cfg, kw = PLANS[name]
    return name, o, *simulate(b._D, replace(cfg, offset=o, min_turnover=floor), **kw)


if __name__ == "__main__":
    save, rows = {}, []
    for m, floor in MARKETS.items():
        with ProcessPoolExecutor(4, initializer=_init, initargs=(m, floor)) as ex:
            res = list(ex.map(job, [(n, o, floor) for n in PLANS for o in OFFSETS]))
        if m == "se":  # the engine must reproduce the one used so far
            _init(m, floor)
            old = run(b._D, replace(RULES, offset=0, min_turnover=floor))[0]
            new = next(r for n, o, r, *_ in res if o == 0)
            print(f"check, Sweden, old and new engine: {stats(old)['CAGR %']:.2f} {stats(new)['CAGR %']:.2f}")
        for n in PLANS:
            s = [stats(r) | {"turn": t, "big": g} for q, _, r, t, g in res if q == n]
            rows.append({"market": m, "plan": n, **pd.DataFrame(s).mean()})
        for n, o, r, *_ in res:
            save[f"{m}|{n}|{o}"] = r
    pd.DataFrame(save).to_parquet("cache/sizing.parquet")
    d = pd.DataFrame(rows)
    t = d.groupby("plan", sort=False)[["CAGR %", "Vol %", "Sharpe", "MaxDD %", "turn", "big"]].mean()
    base = d[d.plan == list(PLANS)[0]].set_index("market").Sharpe
    t["better ratio in, of 4"] = d.groupby("plan").apply(lambda g: (g.set_index("market").Sharpe > base + .005).sum(), include_groups=False)
    print("\nAverage of four markets\n", t.round(2).to_string())
    for c in ("CAGR %", "Vol %", "Sharpe", "MaxDD %"):
        print("\n", c, "\n", d.pivot(index="plan", columns="market", values=c).reindex(PLANS)[list(MARKETS)].round(2).to_string())
