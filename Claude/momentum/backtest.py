"""Run the strategy, its capital-preservation variants and robustness checks.

    python backtest.py --data /path/to/nordic-eod-stock-data
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data import load
from strategy import Config, Data, equal_weight, run, stats

OUT = Path(__file__).parent / "results"
B = Config()
VARIANTS = {
    "Base: your rules": B,
    "+ positive momentum only": replace(B, absolute=True),
    "+ no new buys in downtrend": replace(B, no_buys_downtrend=True),
    "+ inverse-vol sizing": replace(B, inverse_vol=True),
    "+ cash in downtrend": replace(B, trend_exit=True),
    "+ 20% vol target": replace(B, vol_target=0.20),
    "+ vol target & cash in downtrend": replace(B, vol_target=0.20, trend_exit=True),
}
ROBUST = {
    **{f"Cost {c:.2%}/side": replace(B, cost=c) for c in (0, 0.002, 0.0075, 0.015)},
    **{f"Min turnover {m:g} MSEK/day": replace(B, min_turnover=m * 1e6) for m in (1, 2, 10, 20, 50)},
    **{f"Signal {o} days before month end": replace(B, offset=o) for o in (4, 8, 12, 16)},
    **{f"Hold {n}, sell below {s}": replace(B, n_hold=n, sell_rank=s) for n, s in ((5, 10), (10, 10), (10, 30), (20, 40))},
    **{f"Lookback {'+'.join(map(str, l))}m": replace(B, lookbacks=l) for l in ((3,), (6,), (12,))},
}
_D = None


def _init():
    global _D
    _D = Data(load())


def _run(item):
    name, cfg = item
    r, t, _ = run(_D, cfg)
    return name, r, t


def _random(seeds):
    """CAGR of 10 random eligible stocks held a year or so (same churn rule), no skill."""
    out = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        z = pd.Series(rng.normal(size=_D.p.shape[1]), _D.p.columns)

        def score(d, cfg):
            nonlocal z
            z = 0.95 * z + 0.31 * rng.normal(size=len(z))
            return z[_D.scores(d, cfg).index].sort_values(ascending=False)
        r, t, _ = run(_D, B, score)
        out.append((stats(r)["CAGR %"], stats(r)["MaxDD %"], t.sum() / 2 / (len(r) / 252)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="clone of kapitaali/nordic-eod-stock-data (first run only)")
    ap.add_argument("--random", type=int, default=400, help="number of random portfolios")
    a = ap.parse_args()
    D = Data(load(a.data))
    OUT.mkdir(exist_ok=True)

    with ProcessPoolExecutor(initializer=_init) as ex:
        rand = ex.map(_random, np.array_split(range(a.random), 32))
        res = {n: (r, t) for n, r, t in ex.map(_run, {**VARIANTS, **ROBUST}.items())}
        rand = pd.DataFrame([x for c in rand for x in c], columns=["cagr", "dd", "to"])

    base = res["Base: your rules"][0]
    ew, ix = equal_weight(D), D.index.pct_change().reindex(base.index)
    table = lambda names: pd.DataFrame({n: stats(*res[n]) for n in names}).T.round(2)
    main_t = pd.concat([table(VARIANTS), pd.DataFrame({
        "Benchmark: all eligible stocks, equal weight": stats(ew), "Benchmark: OMX Nordic index (SEK)": stats(ix)}).T.round(2)])
    rob_t = table(ROBUST)
    allr = pd.DataFrame({**{n: res[n][0] for n in VARIANTS}, "All eligible (EW)": ew, "OMX Nordic": ix})
    yearly = ((1 + allr).groupby(allr.index.year).prod() - 1).mul(100).round(1)

    monthly = (1 + allr).resample("ME").prod() - 1
    ex_ret = monthly["Base: your rules"] - monthly["All eligible (EW)"]
    tstat = ex_ret.mean() / ex_ret.std() * len(ex_ret) ** .5
    halves = {k: stats(base[s]) ["CAGR %"] - stats(ew[s])["CAGR %"] for k, s in
              (("to 2021-05", slice(None, "2021-05")), ("from 2021-06", slice("2021-06", None)))}
    pct = (rand["cagr"] < stats(base)["CAGR %"]).mean() * 100

    main_t.to_csv(OUT / "variants.csv"); rob_t.to_csv(OUT / "robustness.csv"); yearly.to_csv(OUT / "yearly.csv")
    _, _, log = run(D, B)
    sym = D.meta["symbol"]
    pd.DataFrame([{"date": l["date"].date(), "eligible": l["eligible"], "uptrend": l["uptrend"],
                   **{k: " ".join(sym[s].replace(" ", "-") for s in l[k]) for k in ("held", "bought", "sold")}}
                  for l in log]).to_csv(OUT / "holdings.csv", index=False)
    text = [f"Period {base.index[0].date()} to {base.index[-1].date()}", main_t.to_string(), yearly.to_string(), rob_t.to_string(),
            f"Excess vs equal weight: {ex_ret.mean() * 100:.2f}%/month, t-stat {tstat:.2f}, {len(ex_ret)} months",
            f"CAGR excess by half (pp): { {k: round(v, 1) for k, v in halves.items()} }",
            f"Random portfolios ({len(rand)}): CAGR 5/50/95 pct {np.percentile(rand.cagr, [5, 50, 95]).round(1)}, "
            f"median MaxDD {rand.dd.median():.1f}, turnover {rand.to.median():.1f}; base beats {pct:.0f}%"]
    (OUT / "summary.txt").write_text("\n\n".join(text) + "\n")
    print("\n\n".join(text))
    chart(allr)


def chart(r):
    show = {"Base: your rules": ("#2a78d6", "Your rules"), "+ vol target & cash in downtrend": ("#1baf7a", "Vol target + cash"),
            "All eligible (EW)": ("#8a8984", "All eligible stocks")}
    fig, (a, b) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True, height_ratios=[2, 1], layout="constrained")
    ends = {}
    for n, (c, lab) in show.items():
        eq = 100 * (1 + r[n].fillna(0)).cumprod()
        a.plot(eq, color=c, lw=2, label=lab); ends[lab] = eq.iloc[-1]
        b.plot((eq / eq.cummax() - 1) * 100, color=c, lw=1.5)
    a.set_yscale("log"); a.set_yticks([50, 100, 200, 400], ["50", "100", "200", "400"]); a.minorticks_off()
    a.set_title("Growth of 100 SEK, after trading costs (log scale)", loc="left", fontsize=11)
    b.set_title("Drawdown from previous peak, %", loc="left", fontsize=11)
    a.legend(frameon=False, loc="upper left")
    for x in (a, b):
        x.grid(axis="y", color="#e6e5e0", lw=.8); x.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "equity.png", dpi=160)


if __name__ == "__main__":
    main()
