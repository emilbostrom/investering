"""Both share strategies on Börsdata's accounts, as they were known at the time, April 2008 to December 2026.

python share_test.py momentum | value | limits       (after build.py)

Accounts count from the day after they were published. Up to 2016 there are only annual accounts, after that rolling twelve months. Trades are made at the close of the day after
the signal and cost 0.35%. Every result is an average over several start days. Companies that have left the exchange are missing, so all returns are too high."""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "value")]
import facts  # noqa: E402
import trending_value as tv  # noqa: E402

START, COST = "2008-03-31", .0035
PERIODS = (("2008", "2012"), ("2013", "2018"), ("2019", "2026"))
PX = pd.read_parquet(facts.DATA / "daily_total.parquet")
PX.columns = PX.columns.astype(int)
TURN = pd.read_parquet(facts.DATA / "daily_turnover.parquet")
TURN.columns = TURN.columns.astype(int)
DAYS = PX.index
LIQ = TURN.rolling(50, min_periods=40).median()
RET = PX.pct_change(fill_method=None)
FULL = PX.ffill()
R = facts.reports()
COMPANY = pd.read_parquet(facts.DATA / "companies.parquet").set_index("id")
NAME = COMPANY.name.str.replace(r"\s+(ser\.?\s*)?[A-D]$", "", regex=True)
MONTHLY = pd.read_parquet(facts.DATA / "prices.parquet").pivot(index="date", columns="id", values="close").reindex(columns=PX.columns).ffill(limit=2)
ENDS = np.flatnonzero(DAYS.to_period("M")[:-1] != DAYS.to_period("M")[1:])


@lru_cache(None)
def facts_on(d):
    day = DAYS[d]
    m = MONTHLY.index[MONTHLY.index <= day][-1]
    at = DAYS.searchsorted(m, side="right") - 1
    return facts.measures(facts.known(R, day), MONTHLY.loc[m] * (FULL.iloc[d] / FULL.iloc[at]).fillna(1))


@lru_cache(None)
def strength(d, how, floor):
    """Higher is stronger. Residual momentum is ../momentum/residual.py on all shares above the trading limit."""
    ids = LIQ.columns[(LIQ.iloc[d] >= floor) & PX.iloc[d].notna()]
    if how == "gain":
        s = sum(FULL.iloc[d] / FULL.iloc[d - k] - 1 for k in (63, 126, 252))[ids]
    else:
        r = RET.iloc[d - 251:d + 1][ids].to_numpy()
        ok = ~np.isnan(r)
        m = np.nanmean(r, axis=1)
        z, n = np.where(ok, r, 0), ok.sum(0)
        mm = np.where(ok, m[:, None], 0)
        beta = ((z * mm).sum(0) / n - z.sum(0) / n * mm.sum(0) / n) / ((mm ** 2).sum(0) / n - (mm.sum(0) / n) ** 2)
        e = (r - m[:, None] * beta)[:-21]
        with np.errstate(all="ignore"):
            s = pd.Series(np.nansum(e, 0) / (np.nanstd(e, axis=0, ddof=1) * len(e) ** .5), ids).where(ok[:-21].sum(0) >= 150)
    s = s.dropna().sort_values(ascending=False)
    return s[~NAME[s.index].duplicated().to_numpy()]


@lru_cache(None)
def uptrend(d):
    """Is the average share's index above its ten-month average? It stands in for the Stockholm index."""
    return bool(INDEX.iloc[d] > INDEX.iloc[d - 209:d + 1].mean())


INDEX = (1 + RET.where(LIQ >= 5e6).mean(axis=1).fillna(0)).cumprod()


def momentum(d, how="residual", floor=5e6, min_f=4, cap=0, trend=True):
    s = list(strength(d, how, floor).index)
    f = facts_on(d)
    if cap:
        s = [x for x in s if f.value.get(x, 0) >= cap]
    if not (uptrend(d) or not trend):
        return s, set()
    return s, {x for x in s if not min_f or f.f.get(x, np.nan) >= min_f}


def value(d, how="residual", floor=5e6, min_f=0, share=.4, cap=2000, best="cheap"):
    f = facts_on(d)
    f = f[(f.value >= cap) & (COMPANY.sector.reindex(f.index) != "Finans & Fastighet")]
    s = strength(d, how, floor)
    f = f[f.index.isin(s.index)]
    if share < 1:
        c = tv.cheapness(f.assign(name=f.index))[0]
        f = f.loc[(c if best == "cheap" else -c).nlargest(int(np.ceil(len(f) * share))).index]
    s = [x for x in s.index if x in f.index]
    return s, {x for x in s if not min_f or f.f.get(x, np.nan) >= min_f}


def simulate(rule, days, n=10, sell=30, cost=COST):
    """Own n shares, sell those ranked below `sell`, split the free money equally between new ones. Returns daily returns, holdings and yearly turnover."""
    w, cash, out, log, traded = {}, 1.0, {}, {}, 0
    for d, z in zip(days, [*days[1:], len(DAYS) - 2]):
        order, can = rule(d)
        keep = [x for x in w if x in order[:sell]]
        sold = sum(v for x, v in w.items() if x not in keep)
        cash += sold
        w = {x: w[x] for x in keep}
        new = [x for x in order[:sell] if x not in w and x in can][:n - len(w)]
        each = cash / (n - len(keep)) if new else 0
        w |= {x: each for x in new}
        cash -= each * len(new)
        fee = (sold + each * len(new)) * cost
        traded += sold
        names = list(w)
        log[DAYS[d]] = names
        g = (FULL[names].iloc[d + 1:z + 2] / FULL[names].iloc[d + 1]).to_numpy() * np.array([w[x] for x in names]) if names else np.zeros((z + 1 - d, 0))
        eq = g.sum(1) + cash
        r = eq[1:] / eq[:-1] - 1
        if len(r):
            r[0] -= fee
            out.update(zip(DAYS[d + 2:z + 2], r))
        w, cash = {x: g[-1, i] / eq[-1] for i, x in enumerate(names)}, cash / eq[-1]
    r = pd.Series(out)
    return r, log, traded / (len(r) / 252)


def everyone(rule, days):
    """All shares the rule could choose between, equal weights at every review, no costs."""
    out = []
    for d, z in zip(days, [*days[1:], len(DAYS) - 2]):
        eq = (FULL[rule(d)[0]].iloc[d + 1:z + 2] / FULL[rule(d)[0]].iloc[d + 1]).mean(axis=1)
        out.append((eq / eq.shift() - 1).iloc[1:])
    return pd.concat(out)


def stats(r):
    eq = (1 + r).cumprod()
    return {"return": (eq.iloc[-1] ** (252 / len(r)) - 1) * 100, "vol": r.std() * 252 ** .5 * 100, "ratio": r.mean() / r.std() * 252 ** .5, "worst fall": (eq / np.maximum(eq.cummax(), 1) - 1).min() * 100}


def starts(kind):
    first = np.flatnonzero(DAYS[ENDS] >= pd.Timestamp(START))[0]
    e = ENDS[first:]
    if kind == "momentum":
        return [[d + o for d in e if d + o < len(DAYS) - 3] for o in (0, 4, 8, 12, 16)]
    return [[d + o for d in e[k::3] if d + o < len(DAYS) - 3] for k in range(3) for o in (0, 8)]


TESTS = {
    "momentum": {"RULES IN FORCE: residual, F at least 4": {}, **{f"residual, F at least {f}": {"min_f": f} for f in (0, 3, 5, 6, 7)}, **{f"gain 3-6-12, F at least {f}": {"min_f": f, "how": "gain"} for f in (0, 4, 5, 6)},
                 "always buy": {"trend": False}, "always buy, no F": {"trend": False, "min_f": 0}},
    "value": {"RULES IN FORCE: cheapest 40%, residual": {}, "cheapest 40%, gain 3-6-12": {"how": "gain"}, **{f"F at least {f}": {"min_f": f} for f in (4, 5, 6)},
              **{f"cheapest {int(s * 100)}%": {"share": s} for s in (.1, .2, .3, .5, .7)}, "no value rule": {"share": 1}, "most expensive 40%": {"best": "dear"}},
    "limits": {**{f"momentum, {f} MSEK a day": {"floor": f * 1e6} for f in (5, 2, 1, .5)}, **{f"momentum, {f} MSEK a day, over {c:,} MSEK": {"floor": f * 1e6, "cap": c} for f, c in ((5, 1000), (5, 2000), (5, 4000), (2, 2000), (1, 1000), (1, 2000), (1, 4000), (.5, 2000))},
               "momentum, 5 MSEK a day, company size known": {"cap": 1},
               **{f"value, {f} MSEK a day": {"floor": f * 1e6} for f in (5, 2, 1, .5)}, **{f"value, {f} MSEK a day, over {c:,} MSEK": {"floor": f * 1e6, "cap": c} for f, c in ((5, 1000), (5, 500), (1, 1000), (1, 500))}},
}


def one(a):
    group, name = a
    k = TESTS[group][name]
    kind = group if group != "limits" else name.split(",")[0]
    fn = momentum if kind == "momentum" else value
    got = [simulate(lambda d: fn(d, **k), s, sell=30 if kind == "momentum" else 20) for s in starts(kind)]
    log = got[0][1]
    d = [DAYS.get_loc(x) for x in log]
    return name, [x[0] for x in got], np.mean([x[2] for x in got]), np.mean([len(x) for x in log.values()]), [len(fn(x, **k)[0]) for x in (d[0], d[len(d) // 2], d[-1])]


def main(group):
    with ProcessPoolExecutor(4) as ex:
        res = {n: x for n, *x in ex.map(one, [(group, n) for n in TESTS[group]])}
    rows = {}
    for n, (v, turn, own, size) in res.items():
        q = pd.DataFrame([stats(r) for r in v])
        cut = lambda a, z: np.mean([stats(r[a:z])["return"] for r in v])
        rows[n] = {"return": q["return"].mean(), "low": q["return"].min(), "high": q["return"].max(), "vol": q.vol.mean(), "ratio": q.ratio.mean(), "worst fall": q["worst fall"].mean(),
                   **{f"{a}-{z}": cut(a, z) for a, z in PERIODS}, "2022-24": cut("2022", "2024"), "2025-26": cut("2025", "2026"), "swapped": turn, "owned": own, "choice": "/".join(map(str, size))}
    print(group, "from", v[0].index[0].date(), "\n", pd.DataFrame(rows).T.to_string(float_format="{:.2f}".format))
    if group != "limits":
        fn = momentum if group == "momentum" else value
        for n, r in (("all the shares it can choose from", everyone(lambda d: fn(d, **({"share": 1} if group == "value" else {})), starts(group)[0])), ("the cheapest 40%, all", everyone(value, starts("value")[0])), ("the dearest 40%, all", everyone(lambda d: value(d, best="dear"), starts("value")[0])))[:1 if group == "momentum" else 3]:
            print(f"{n}: {({k: round(float(x), 2) for k, x in stats(r).items()})}", [round(stats(r[a:z])["return"], 1) for a, z in PERIODS])
    m = pd.DataFrame({n: (1 + pd.concat(x[0], axis=1, sort=True).mean(axis=1)).resample("ME").prod() - 1 for n, x in res.items()}).dropna()
    rng, T = np.random.default_rng(0), len(m)
    i = (rng.integers(0, T, (3000, T // 6 + 1))[:, :, None] + np.arange(6)).reshape(3000, -1)[:, :T] % T
    k = m.to_numpy()[i]
    g, q = (1 + k).prod(1) ** (12 / T) * 100, k.mean(1) / k.std(1)
    base = 0
    print("against the first row, resampled: points a year (5%, middle, 95%), better return in, better ratio in")
    for j, n in enumerate(m.columns[1:], 1):
        if group == "limits" and n.startswith("value"):
            base = list(m.columns).index("value, 5 MSEK a day")
        if j != base:
            x = g[:, j] - g[:, base]
            print(f"  {n:45} {np.percentile(x, 5):6.1f} {np.median(x):6.1f} {np.percentile(x, 95):6.1f}   {(x > 0).mean():.0%}  {(q[:, j] > q[:, base]).mean():.0%}")
    m.to_parquet(facts.DATA / f"monthly_{group}.parquet")


if __name__ == "__main__":
    main(sys.argv[1])
