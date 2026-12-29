"""Choose among a few simple rule sets on all four markets, and check the choice by
picking on three markets and testing on the fourth. Run after validate.py has built its caches."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as b
import validate as v
from strategy import Config, equal_weight, run, stats

OFFSETS = (0, 5, 10, 15)
PROTECT = {"none": {}, "no buys": dict(no_buys_downtrend=True), "half cash": dict(trend_exit=True, trend_floor=.5),
           "no buys+half": dict(no_buys_downtrend=True, trend_exit=True, trend_floor=.5), "all cash": dict(trend_exit=True)}
GRID = {f"hold {n}, {p}": Config(n_hold=n, sell_rank=2 * n, **k) for n in (10, 15, 20) for p, k in PROTECT.items()}
LENGTH = {f"hold 15, half cash, {m}m trend": Config(n_hold=15, sell_rank=30, trend_months=m, **PROTECT["half cash"]) for m in (6, 8, 12)}
SHORT = ["Sweden", "Nordic", "Helsinki", "Europe"]


def one(a):
    n, o, floor = a
    if n == "EW":
        return n, o, equal_weight(b._D, Config(offset=o, min_turnover=floor))
    return n, o, run(b._D, replace({**GRID, **LENGTH}[n], offset=o, min_turnover=floor))[0]


def main():
    names, S, single = [*GRID, *LENGTH, "EW"], {}, {}
    for m, (name, floor) in zip(SHORT, v.MARKETS.values()):
        with ProcessPoolExecutor(initializer=v._init, initargs=(name, floor)) as ex:
            res = {(n, o): r for n, o, r in ex.map(one, [(n, o, floor) for n in names for o in OFFSETS])}
        start = max(r.index[0] for r in res.values())
        for n in names:
            x = pd.concat([res[n, o][start:] for o in OFFSETS], axis=1, sort=True).fillna(0)
            S[n, m] = x
            q = [stats(x.iloc[:, i]) for i in range(4)]
            single[n, m] = {"CAGR": np.mean([k["CAGR %"] for k in q]), "Sharpe": np.mean([k["Sharpe"] for k in q]),
                            "MaxDD": np.mean([k["MaxDD %"] for k in q]), "spread": np.ptp([k["CAGR %"] for k in q])}
    T = pd.DataFrame(single).T
    out = []
    for k in ("CAGR", "MaxDD", "Sharpe", "spread"):
        t = T[k].unstack()[SHORT].loc[names]
        t["average"] = t.mean(axis=1)
        t.round(2).to_csv(b.OUT / f"choose_{k.lower()}.csv")
        out.append(f"{k}\n{t.round(2).to_string()}")
    g = T.loc[list(GRID)]
    for lab, f in (("Sharpe", g["Sharpe"]), ("CAGR/MaxDD", g["CAGR"] / -g["MaxDD"])):
        f = f.unstack()[SHORT]
        rel = f.div(f.loc["hold 10, none"])
        rows = []
        for m in SHORT:
            pick = rel.drop(columns=m).mean(axis=1).idxmax()
            rows.append(f"  test {m}: picked '{pick}', scored {f.loc[pick, m]:.2f} vs {f.loc['hold 10, none', m]:.2f} for your rules (rank {int(f[m].rank(ascending=False)[pick])} of {len(f)})")
        out.append(f"Pick on three markets, test on the fourth, by {lab}\n" + "\n".join(rows))
    rows = {}
    for n in ("hold 10, none", "hold 15, half cash", "hold 20, half cash"):
        for m in SHORT:
            x = S[n, m]
            rows[n, m] = {"1 trade day: CAGR spread": np.ptp([stats(x.iloc[:, i])["CAGR %"] for i in range(4)]),
                          "2 trade days": abs(stats(x.iloc[:, [0, 2]].mean(axis=1))["CAGR %"] - stats(x.iloc[:, [1, 3]].mean(axis=1))["CAGR %"]),
                          **{f"MaxDD with {w:.0%} in cash": stats(x.mean(axis=1) * (1 - w))["MaxDD %"] for w in (0, .3, .5)},
                          **{f"CAGR with {w:.0%} in cash": stats(x.mean(axis=1) * (1 - w))["CAGR %"] for w in (0, .3, .5)}}
    t = pd.DataFrame(rows).T.round(1)
    t.to_csv(b.OUT / "choose_cash_and_tranches.csv")
    out.append(t.to_string())
    rows = []
    for m in SHORT:
        for n in ("hold 10, none", "hold 15, half cash"):
            d = (1 + S[n, m].mean(axis=1)).resample("ME").prod() - (1 + S["EW", m].mean(axis=1)).resample("ME").prod()
            rows.append(f"  {m:9} {n:20} excess vs equal weight {d.mean() * 100:.2f}%/month, t {d.mean() / d.std() * len(d) ** .5:.1f}")
    out.append("Is the momentum edge real?\n" + "\n".join(rows))
    (b.OUT / "choose.txt").write_text("\n\n".join(out) + "\n")
    print("\n\n".join(out))


if __name__ == "__main__":
    main()
