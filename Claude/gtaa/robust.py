"""Is it luck? Asset choice, chance, Börslabbet's published figures, real ETFs.

    python robust.py assets|chance|published|etf|combine
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import data
from backtest import BL, OFFSETS, OUT, SMALL, SPLIT, START, WIDE, V, job, row, show
from strategy import CLASS, Config, hold, run, stats


def many(d):
    with ProcessPoolExecutor() as ex:
        return {n: (v, t) for n, v, t, _ in ex.map(job, d.items())}


def table(d):
    return pd.DataFrame({n: row(v, t) for n, (v, t) in many(d).items()}).T


def assets():
    """Random sets of 7 of the 11 assets, always with Sweden. Rotation against just holding the same set."""
    rng, sets = np.random.default_rng(3), set()
    while len(sets) < 80:
        s = ("Sweden",) + tuple(sorted(rng.choice(WIDE[1:], 6, replace=False)))
        if len({CLASS[a] for a in s}) >= 4:
            sets.add(s)
    sets = sorted(sets)
    px = data.load("long")
    res = many({" ".join(s): Config(s) for s in sets})
    d = pd.DataFrame([{**row(res[" ".join(s)][0]), "hold": stats(hold(px, s, START))["return"], "hold fall": stats(hold(px, s, START))["worst fall"],
                       "hold 12-26": stats(hold(px, s, START)[SPLIT:])["return"], "hold 97-11": stats(hold(px, s, START)[:SPLIT])["return"]} for s in sets])
    print((d[["return", "worst fall", "97-11", "12-26", "hold", "hold fall", "hold 97-11", "hold 12-26"]].quantile([.05, .25, .5, .75, .95]) * 100).round(1).to_string())
    print(f"rotation beat holding the same assets: whole period {np.mean(d['return'] > d['hold']):.0%}, 97-11 {np.mean(d['97-11'] > d['hold 97-11']):.0%}, 12-26 {np.mean(d['12-26'] > d['hold 12-26']):.0%}")
    print(f"rank correlation of the sets between halves: {d['97-11'].rank().corr(d['12-26'].rank()):.2f}")
    me = row(many({'x': Config(SMALL)})['x'][0])
    print(f"my 7-asset set: {np.mean(d['return'] < me['return']):.0%} of random sets were worse; 97-11 {np.mean(d['97-11'] < me['97-11']):.0%}, 12-26 {np.mean(d['12-26'] < me['12-26']):.0%}")


def boot(a, b, n=4000, block=12):
    """Yearly return difference a-b with a 90% range from resampled 12-month blocks."""
    m = pd.concat([a, b], axis=1, sort=True).resample("ME").last().pct_change(fill_method=None).dropna()
    x = np.log1p(m).to_numpy()
    rng, k = np.random.default_rng(0), len(x)
    st = rng.integers(0, k, (n, k // block + 1))
    ix = ((st[:, :, None] + np.arange(block)) % k).reshape(n, -1)[:, :k]
    y = np.expm1(x[ix].mean(1) * 12)
    d = y[:, 0] - y[:, 1]
    p = np.expm1(x.mean(0) * 12)
    return p[0] - p[1], np.quantile(d, .05), np.quantile(d, .95), (d > 0).mean()


def chance():
    c, px = pd.read_parquet(data.CACHE / "curves.parquet"), data.load("long")
    base = c["Base: 11 assets, top 3"]
    pairs = [(n, c[n], base) for n in c if n != base.name and not n.startswith("Cost")]
    seven = c["Assets: 7, one or two per class"]
    pairs += [("7 assets top 3 minus holding the 7", seven, hold(px, SMALL, START)), ("7 assets top 3 minus Swedish shares", seven, px["Sweden"][START:]),
              ("7 assets top 3 minus US shares", seven, px["USA"][START:]), ("base minus holding the 11", base, hold(px, WIDE, START))]
    for n, a, b in pairs:
        d, lo, hi, p = boot(a, b)
        print(f"{n:40s} {d*100:+5.1f}  90% range {lo*100:+5.1f} to {hi*100:+5.1f}   better in {p:.0%}")


def published():
    """Börslabbet's study has no costs. Mine lacks Swedish small caps and short rates."""
    px = data.load("long")
    v = run(px, Config(BL, cost=0), START)[0].resample("ME").last()
    w = run(px, Config(BL, cost=.0025), START)[0].resample("ME").last()
    for a, b, r, f in (("1999-12", "2009-12", 13.2, None), ("2009-12", "2019-12", 9.9, None), ("2019-12", "2025-12", 9.6, None), ("2009-12", "2025-12", 10.6, -12)):
        out = []
        for x in (v, w):
            s = x[a:b]
            out.append(f"{((s.iloc[-1]/s.iloc[0])**(12/(len(s)-1))-1)*100:5.1f}% / {(s/s.cummax()-1).min()*100:5.1f}%")
        print(f"{a} to {b}: Börslabbet {r}% / {f}   mine without costs {out[0]}   with costs {out[1]}")


def etf():
    """The real ETFs. Before an ETF existed it cannot be chosen."""
    px, long = data.load("etf"), data.load("long")
    A7 = SMALL
    for start, sets in (("2011-12-01", {"7 assets": A7}), ("2017-03-01", {"7 assets": A7, "7 + Swedish small": A7 + ("Swedish small",),
                        "Börslabbet style": BL, "Börslabbet + Swedish small": BL + ("Swedish small",)})):
        print("from", start)
        for n, s in sets.items():
            for lab, src in (("ETF", px), ("long fund", long)):
                if any(a not in src for a in s):
                    continue
                for r in (0, 4):
                    f = [run(src, Config(s, offset=o, sell_rank=r, max_shares=2), start) for o in OFFSETS]
                    q = pd.DataFrame([stats(x[0]) for x in f])
                    print(f"  {n:28s} {lab:9s} {'sell below 4' if r else 'sell below 3'}  {q['return'].mean()*100:5.1f}% ({q['return'].min()*100:.1f} to {q['return'].max()*100:.1f})  worst fall {q['worst fall'].mean()*100:.0f}%")
            q = stats(hold(px, s, start)); print(f"  {n:28s} ETF       just hold     {q['return']*100:5.1f}%  worst fall {q['worst fall']*100:.0f}%")
        for a in ("Sweden", "USA"):
            q = stats(px[a][start:]); print(f"  {a} ETF {q['return']*100:.1f}%  worst fall {q['worst fall']*100:.0f}%")


def combine():
    S = Config(SMALL)
    sw = lambda old, new: tuple(new if a == old else a for a in SMALL)
    d = table({
        "7 assets, top 3": S, "sell below rank 4": replace(S, sell_rank=4), "sell below rank 5": replace(S, sell_rank=5),
        "trend: 10-month average": replace(S, trend="sma10"), "sell<4 + trend": replace(S, sell_rank=4, trend="sma10"),
        "trend, cash earning 2%": replace(S, trend="sma10", cash=.02), "max 2 share markets": replace(S, max_shares=2), "max 1 share market": replace(S, max_shares=1),
        "max 2 share markets, sell<4": replace(S, max_shares=2, sell_rank=4), "max 2 shares, sell<4, trend": replace(S, max_shares=2, sell_rank=4, trend="sma10"),
        "max 2 shares, sell<4, + Swedish bonds": replace(S, max_shares=2, sell_rank=4, assets=SMALL + ("Swedish bonds",)),
        "max 1 share market, sell<4": replace(S, max_shares=1, sell_rank=4),
        "7-10y Treasury instead of 20y": replace(S, assets=sw("Treasury 20y", "Treasury 7-10y")), "Swedish bonds instead of 20y": replace(S, assets=sw("Treasury 20y", "Swedish bonds")),
        "World ex US instead of USA": replace(S, assets=sw("USA", "World ex US")), "+ Europe": replace(S, assets=SMALL + ("Europe",)), "+ Japan": replace(S, assets=SMALL + ("Japan",)),
        "- property": replace(S, assets=tuple(a for a in SMALL if a != "Property")), "- gold": replace(S, assets=tuple(a for a in SMALL if a != "Gold")),
        "- commodities": replace(S, assets=tuple(a for a in SMALL if a != "Commodities")), "- Sweden": replace(S, assets=tuple(a for a in SMALL if a != "Sweden")),
        "- bonds": replace(S, assets=tuple(a for a in SMALL if a != "Treasury 20y")),
        "top 2": replace(S, n=2), "top 4": replace(S, n=4), "1+3+6+12": replace(S, lookbacks=(1, 3, 6, 12)), "12 only": replace(S, lookbacks=(12,)),
        "cost 0.10%": replace(S, cost=.001), "cost 0.50%": replace(S, cost=.005)})
    d.to_csv(OUT / "seven_assets.csv", float_format="%.4f")
    print(show(d))


if __name__ == "__main__":
    {f.__name__: f for f in (assets, chance, published, etf, combine)}[sys.argv[1]]()
