"""Does a lower trading limit pay for a small portfolio?   python liquidity_check.py   (after sweden_long.py and validate.py)
python liquidity_check.py --spread <nasdaq archive>    the gap between best bid and ask by how much a share trades

Rules in force (residual momentum, own 10, sell below 30, no buys in a downtrend) with the limit as the only change. Five start days."""
import glob
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import residual_check as rc
from curves import OFFSETS, RULES
from strategy import equal_weight, run, stats

LIMITS = (5e6, 2e6, 1e6, 5e5, 2.5e5)
FEE = .0015
WAY = "residual, 12 months, skip 1 (tested before)"
PERIODS = (("2001", "2026"), ("2001", "2008"), ("2009", "2015"), ("2016", "2021"), ("2022", "2026"))


def one(a):
    m, floor = a
    rc.init(m, floor)
    D, r = rc.b._D, replace(RULES, min_turnover=floor)
    out = {}
    for c in (0, .0035, .0075, .0125, .02):
        out[c] = [run(D, replace(r, offset=o, cost=c), rc.score(WAY)) for o in OFFSETS]
    # how much each held share trades, for its spread
    held = [D.liq.iloc[D.dates.get_loc(x["date"])][x["bought"]] for x in out[0][0][2] if x["bought"]]
    return a, {c: [x[0] for x in v] for c, v in out.items()}, out[0][0][1].sum() / 2 / (len(out[0][0][0]) / 252), equal_weight(D, r), pd.concat(held)


def spread(root):
    rows = []
    for f in glob.glob(f"{root}/sweden*/*.json"):
        try:
            import json
            d = pd.DataFrame(json.load(open(f))["data"]["charts"]["rows"])
            x = d[[c for c in ("bid", "ask", "turnover", "close") if c in d]].apply(lambda s: pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce"))
            x["date"] = pd.to_datetime(d.dateTime)
            x["liq"] = x.sort_values("date").turnover.rolling(60, min_periods=60).median()
            x["gap"] = (x.ask - x.bid) / ((x.ask + x.bid) / 2) * 100
            rows.append(x[(x.gap > 0) & (x.gap < 30)][["date", "liq", "gap"]])
        except (KeyError, ValueError, AttributeError):
            continue
    x = pd.concat(rows).dropna()
    x["MSEK a day"] = pd.cut(x.liq / 1e6, [.1, .25, .5, 1, 2, 5, 20, 1e6])
    for a, z in (("2016", "2020"), ("2021", "2025")):
        q = x[x.date.between(a, z + "-12-31")].groupby("MSEK a day", observed=True).gap
        print(a, z, "\n", pd.DataFrame({"middle gap %": q.median(), "average gap %": q.mean(), "one in four above": q.quantile(.75), "days": q.size()}).round(2).to_string())


def main():
    todo = [(m, f) for m in ("selong", "se", "nordic", "helsinki") for f in LIMITS]
    with ProcessPoolExecutor(4) as ex:
        res = {a: x for a, *x in ex.map(one, todo)}
    avg = lambda v, k: np.mean([stats(r)[k] for r in v])
    for m in ("selong", "se", "nordic", "helsinki"):
        t = {}
        for f in LIMITS:
            r, turn, every, held = res[m, f]
            t[f"{f / 1e6} MSEK"] = {**{f"return, cost {c:.2%}": avg(v, "CAGR %") for c, v in r.items()}, "vol": avg(r[.0035], "Vol %"), "ratio": avg(r[.0035], "Sharpe"), "worst fall": avg(r[.0035], "MaxDD %"),
                                      "all shares": stats(every)["CAGR %"], "swapped/yr": turn, "bought trades under 1 MSEK %": (held < 1e6).mean() * 100}
        print("\n" + m, r[0][0].index[0].date(), r[0][0].index[-1].date(), "\n", pd.DataFrame(t).T.round(2).to_string())
    print("\nSweden since 2001 by period, cost 0.35%, return / volatility (all shares)")
    print(pd.DataFrame({f"{f / 1e6}": {f"{a}-{z}": f"{avg([r[a:z] for r in res['selong', f][0][.0035]], 'CAGR %'):.1f} / {avg([r[a:z] for r in res['selong', f][0][.0035]], 'Vol %'):.0f} ({stats(res['selong', f][2][a:z])['CAGR %']:.1f})"
                                     for a, z in PERIODS} for f in LIMITS}).T.to_string())
    rng = np.random.default_rng(0)
    x = pd.DataFrame({f: (1 + pd.concat(res["selong", f][0][.0035], axis=1, sort=True).fillna(0).mean(axis=1)).resample("ME").prod() - 1 for f in LIMITS})
    T = len(x)
    i = (rng.integers(0, T, (4000, T // 6 + 1))[:, :, None] + np.arange(6)).reshape(4000, -1)[:, :T] % T
    g = (1 + x.to_numpy()[i]).prod(1) ** (12 / T)
    for j, f in enumerate(LIMITS[1:], 1):
        z = (g[:, j] - g[:, 0]) * 100
        print(f"{f / 1e6} MSEK against 5: points a year 5% {np.percentile(z, 5):.1f}, middle {np.median(z):.1f}, 95% {np.percentile(z, 95):.1f}; better in {(z > 0).mean():.0%}")


if __name__ == "__main__":
    spread(sys.argv[2]) if "--spread" in sys.argv else main()
