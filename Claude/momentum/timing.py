"""Average each variant over five trade days in the month, to strip out timing luck.
Also shows how dependent the base case is on its best few stocks. Run after backtest.py."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import pandas as pd

import backtest as b
from data import load
from strategy import Data, equal_weight, run, stats

OFFSETS = (0, 4, 8, 12, 16)


def job(a):
    n, o = a
    cfg = replace(b.VARIANTS.get(n, b.B), offset=o)
    return n, o, equal_weight(b._D, cfg) if n == "All eligible (EW)" else run(b._D, cfg)[0]


def without(k_syms):
    k, syms = k_syms
    d = b._D
    r, t, _ = run(d, b.B, lambda day, cfg: d.scores(day, cfg).drop(syms, errors="ignore"))
    return k, stats(r)["CAGR %"]


def main():
    names = [*b.VARIANTS, "All eligible (EW)"]
    D = Data(load())
    _, _, log = run(D, b.B)
    contrib = {}
    for x, y in zip(log, log[1:]):
        t0, t1 = (D.dates.get_loc(z["date"]) + 1 for z in (x, y))
        for s in x["held"]:
            contrib[s] = contrib.get(s, 0) + (D.p[s].iloc[t1] / D.p[s].iloc[t0] - 1) / 10
    c = pd.Series(contrib).sort_values(ascending=False)
    with ProcessPoolExecutor(initializer=b._init) as ex:
        drop = ex.map(without, [(k, list(c.index[:k])) for k in (1, 3, 5)])
        res = {(n, o): r for n, o, r in ex.map(job, [(n, o) for n in names for o in OFFSETS])}
        drop = dict(drop)
    start = max(r.index[0] for r in res.values())
    rows = {}
    for n in names:
        rs = pd.concat([res[n, o][start:] for o in OFFSETS], axis=1, sort=True).fillna(0)
        cg = [stats(rs.iloc[:, i])["CAGR %"] for i in range(5)]
        rows[n] = {**{k + " (5 tranches)": v for k, v in stats(rs.mean(axis=1)).items()}, "Lowest CAGR": min(cg), "Highest CAGR": max(cg)}
    t = pd.DataFrame(rows).T.round(2)
    t.to_csv(b.OUT / "timing.csv")
    out = (t.to_string() + "\n\nTop contributors (sum of monthly contributions, pp): "
           + ", ".join(f"{D.meta.symbol[s]} {v * 100:.0f}" for s, v in c.head(8).items())
           + "\nBase CAGR never owning the best 1/3/5: " + " / ".join(f"{drop[k]:.1f}%" for k in (1, 3, 5)))
    (b.OUT / "timing.txt").write_text(out + "\n")
    print(out)


if __name__ == "__main__":
    main()
