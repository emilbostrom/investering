"""Is residual momentum robust?   python residual_check.py se    (one market per run; after validate.py)
python residual_check.py --sum    puts the markets together, with a bootstrap. --cheap europe (or selong): only among cheap shares.
python residual_check.py --sweden 5    Sweden since 2001, shares trading over 5 MSEK a day (after sweden_long.py).

The rules of monthly.py, five start days, 0.35% per trade. Residual = daily return minus beta x market, beta from the last year, the market being the average of
all shares that pass the size limit. Every variant was listed before any was run."""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as b
from curves import MARKETS, OFFSETS, RULES
from strategy import MONTH, equal_weight, run, stats
from validate import _init

F = {}
# name: (months of residuals used, latest month skipped, divided by volatility, market removed, days for beta)
WAYS = {"yours: gain 3, 6, 12": None, "residual, 12 months, skip 1 (tested before)": ((12,), 1, 1, 1, 252), "residual, no skipped month": ((12,), 0, 1, 1, 252),
        "residual, 6 months": ((6,), 0, 1, 1, 252), "residual, 3, 6, 12 average": ((3, 6, 12), 0, 1, 1, 252), "residual, 9 months, skip 1": ((9,), 1, 1, 1, 252),
        "residual, beta from 2 years": ((12,), 1, 1, 1, 504), "residual, beta always 1": ((12,), 1, 1, 1, 0),
        "residual, not divided by volatility": ((12,), 1, 0, 1, 252), "market kept, divided by volatility": ((12,), 1, 1, 0, 252), "market kept, 3, 6, 12, divided": ((3, 6, 12), 0, 1, 0, 252)}


def init(m, floor):
    _init(m, floor)
    D = b._D
    r = D.p.pct_change(fill_method=None)
    mkt = r.where(D.liq >= floor).mean(axis=1)
    F.update(r=r.to_numpy(), mkt=mkt.fillna(0).to_numpy(), col={k: i for i, k in enumerate(D.p.columns)})
    for k in (252, 504):
        F[k] = r.rolling(k, min_periods=150).cov(mkt).div(mkt.rolling(k, min_periods=150).var(), axis=0).to_numpy()


def score(way):
    months, skip, divide, remove, days = WAYS[way]

    def f(d, cfg):
        ids = b._D.scores(d, cfg).index
        i = [F["col"][k] for k in ids]
        out = 0
        for m in months:
            w = slice(d - m * MONTH + 1, d - skip * MONTH + 1)
            e = F["r"][w][:, i]
            if remove:
                e = e - np.outer(F["mkt"][w], F[days][d, i] if days else np.ones(len(i)))
            with np.errstate(all="ignore"):
                s = np.nansum(e, axis=0) / (np.nanstd(e, axis=0) * len(e) ** .5 if divide else 1)
            out = out + pd.Series(s, ids).replace([np.inf, -np.inf], np.nan).rank(pct=True)
        return out.dropna().sort_values(ascending=False, kind="stable")
    return f


def job(a):
    n, o, floor = a
    r, t, _ = run(b._D, replace(RULES, offset=o, min_turnover=floor), score(n) if WAYS[n] else None)
    return n, o, r


def sweden(floor):
    """Swedish shares from Yahoo since 2001, see sweden_long.py."""
    init("selong", floor)
    ways = [k for k in WAYS if k in ("yours: gain 3, 6, 12", "residual, 12 months, skip 1 (tested before)", "residual, 9 months, skip 1", "market kept, divided by volatility")]
    res = {n: [job((n, o, floor))[2] for o in OFFSETS] for n in ways}
    res["all shares"] = [equal_weight(b._D, replace(RULES, offset=0, min_turnover=floor))]
    for a, z in (("2001", "2026"), ("2001", "2008"), ("2009", "2015"), ("2016", "2026")):
        t = {n: {**(q := pd.DataFrame([stats(r[a:z]) for r in v])).mean(), "lowest day": q["CAGR %"].min()} for n, v in res.items()}
        print(f"\nSweden, over {floor / 1e6:.0f} MSEK a day, {a}-{z}, from {res[ways[0]][0][a:z].index[0].date()}\n", pd.DataFrame(t).T.drop(columns="Worst mth %").round(2).to_string())
    y = pd.DataFrame({n: pd.concat(v, axis=1, sort=True).fillna(0).mean(axis=1) for n, v in res.items()})
    y = (1 + y).groupby(y.index.year).prod() - 1
    print("\nyears, residual better than gain in", int((y.iloc[:, 1] > y.iloc[:, 0]).sum()), "of", len(y), "\n", (y.iloc[:, [0, 1, 4]] * 100).round(0).astype(int).T.to_string())
    x = pd.DataFrame({n: (1 + pd.concat(res[n], axis=1, sort=True).fillna(0).mean(axis=1)).resample("ME").prod() - 1 for n in ways})
    rng, T = np.random.default_rng(0), len(x)
    i = (rng.integers(0, T, (4000, T // 6 + 1))[:, :, None] + np.arange(6)).reshape(4000, -1)[:, :T] % T
    k = x.to_numpy()[i]
    q, g = k.mean(1) / k.std(1), (1 + k).prod(1)
    print("bootstrap, better than gain in % of draws (return, ratio):", {n: (round((g[:, j] > g[:, 0]).mean() * 100), round((q[:, j] > q[:, 0]).mean() * 100)) for j, n in enumerate(ways) if j})


def cheap(m):
    """Trending value over a long time. No accounts are available, so "cheap" is the 40% with the weakest five-year return, latest year left out."""
    floor = {**MARKETS, "selong": 1e6}[m]
    init(m, floor)
    p = b._D.p.ffill()
    five, out = (p.shift(252) / p.shift(5 * 252)).to_numpy(), {}
    for k in ("yours: gain 3, 6, 12", "residual, 12 months, skip 1 (tested before)"):
        def f(d, cfg, k=k):
            s = score(k)(d, cfg) if WAYS[k] else b._D.scores(d, cfg)
            v = pd.Series(five[d, [F["col"][x] for x in s.index]], s.index).dropna()
            return s[s.index.isin(v.nsmallest(int(len(v) * .4)).index)]
        cfg = replace(RULES, min_turnover=floor, sell_rank=20, no_buys_downtrend=False)
        out[k] = pd.DataFrame([stats(run(b._D, replace(cfg, offset=o), f)[0][p.index[5 * 252 + 30]:]) for o in OFFSETS]).mean()
    print(f"\n{m}, 'cheap' by weak five-year return, from {p.index[5 * 252 + 30]:%Y-%m}\n", pd.DataFrame(out).T.round(2).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "--sweden":
        sweden(float(sys.argv[2]) * 1e6)
        sys.exit()
    if sys.argv[1] == "--cheap":
        cheap(sys.argv[2])
        sys.exit()
    if sys.argv[1] != "--sum":
        m, floor = sys.argv[1], MARKETS[sys.argv[1]]
        with ProcessPoolExecutor(1, initializer=init, initargs=(m, floor)) as ex:
            pd.DataFrame({f"{n}|{o}": r for n, o, r in ex.map(job, [(n, o, floor) for n in WAYS for o in OFFSETS])}).to_parquet(f"cache/residual_{m}.parquet")
        sys.exit()
    d = {m: pd.read_parquet(f"cache/residual_{m}.parquet") for m in MARKETS}
    get = lambda m, n, a=None, z=None: [d[m][f"{n}|{o}"].dropna()[a:z] for o in OFFSETS]
    rows = {n: {"return": 0} for n in WAYS}
    for n in WAYS:
        t = pd.DataFrame({m: pd.DataFrame([stats(r) for r in get(m, n)]).mean() for m in MARKETS})
        rows[n] = {"return": t.loc["CAGR %"].mean(), "vol": t.loc["Vol %"].mean(), "ratio": t.loc["Sharpe"].mean(), "worst fall": t.loc["MaxDD %"].mean(), **{f"ratio {m}": t.loc["Sharpe", m] for m in MARKETS}, **{f"return {m}": t.loc["CAGR %", m] for m in MARKETS}}
    t = pd.DataFrame(rows).T
    print("Average of four markets\n", t.iloc[:, :4].round(2).to_string(), "\n\nReturn/volatility\n", t.iloc[:, 4:8].round(2).to_string(), "\n\nReturn\n", t.iloc[:, 8:].round(1).to_string())
    print("\nReturn/volatility by period")
    for m, cuts in (("se", ("2016", "2021-05", "2025")), ("nordic", ("2016", "2021-05", "2025")), ("helsinki", ("2001", "2008", "2015", "2023")), ("europe", ("2001", "2009", "2017", "2026"))):
        q = {f"{a}-{z}": {n: np.mean([stats(r)["Sharpe"] for r in get(m, n, a if j == 0 else str(pd.Period(a) + 1), z)]) for n in list(WAYS)[:5] + list(WAYS)[-2:]} for j, (a, z) in enumerate(zip(cuts, cuts[1:]))}
        print(m, "\n", pd.DataFrame(q).round(2).to_string())
    rng, gain, ret = np.random.default_rng(0), [], []
    for m in MARKETS:
        x = pd.DataFrame({n: (1 + pd.concat(get(m, n), axis=1, sort=True).fillna(0).mean(axis=1)).resample("ME").prod() - 1 for n in WAYS})
        T = len(x)
        i = (rng.integers(0, T, (3000, T // 6 + 1))[:, :, None] + np.arange(6)).reshape(3000, -1)[:, :T] % T
        z = x.to_numpy()[i]
        q, g = z.mean(1) / z.std(1) * 12 ** .5, ((1 + z).prod(1) ** (12 / T) - 1) * 100
        gain.append(q - q[:, [0]])
        ret.append(g - g[:, [0]])
    a, g = np.mean(gain, axis=0), np.mean(ret, axis=0)
    print("\nAgainst yours, four markets together\n", pd.DataFrame({"ratio gain": a.mean(0), "5%": np.percentile(a, 5, 0), "95%": np.percentile(a, 95, 0), "better ratio in % of draws": (a > 0).mean(0) * 100, "higher return in %": (g > 0).mean(0) * 100}, list(WAYS)).round(2).to_string())
