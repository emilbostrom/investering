"""How much value, quality and trend-following funds beside the rotation and momentum?

    python sleeves.py --french DIR    (first time: folder with Kenneth French's three Europe_25_Portfolios_ME_* csv files)
    python sleeves.py

European shares stand in for Swedish ones. French's portfolios hold hundreds of shares and carry no costs, so 2 points a year are taken
off and the extra swings of owning only ten shares are added back, sized from the momentum strategy's own test.
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

import data
import funds
from backtest import OFFSETS
from combine import MOM
from fund_backtest import V
from strategy import run

FILE = data.CACHE / "sleeves.parquet"
TREND = {"Lynx Dynamic": "192388", "SEB Asset Selection": "73884"}
FEE = .02 / 12


def french(folder, kind):
    """Monthly USD return of the fifth of shares scoring highest, equal parts in the three middle size groups; and of all in those groups."""
    lines = next(Path(folder).rglob(f"Europe_25_Portfolios_ME_{kind}.csv")).read_text().splitlines()
    a = next(i for i, x in enumerate(lines) if "Average Value Weighted Returns -- Monthly" in x) + 2
    rows = []
    for x in lines[a:]:
        p = x.split(",")
        if len(p) != 26 or len(p[0].strip()) != 6:
            break
        rows.append([p[0].strip()] + [float(v) for v in p[1:]])
    d = pd.DataFrame(rows).set_index(0).replace(-99.99, np.nan) / 100
    d.index = pd.to_datetime(d.index, format="%Y%m") + pd.offsets.MonthEnd(0)
    d.columns = range(25)
    return d[[9, 14, 19]].mean(axis=1), d[list(range(5, 20))].mean(axis=1)


def build(folder):
    m = lambda s: s.resample("ME").last().pct_change()
    p = {}
    for name, kind in (("value", "BE-ME"), ("quality", "OP"), ("momentum", "Prior_12_2")):
        p[name], allshares = french(folder, kind)
        if name == "value":
            p["all shares"] = allshares
    long = data.load("long")
    usd = long["USA"] / data.yahoo("VFINX").reindex(long.index).ffill()  # SEK per USD
    p = pd.DataFrame(p)
    p = p.add(1).mul(m(usd) + 1, axis=0) - 1
    funds.FUNDS.update(TREND)
    for n in TREND:
        p[n] = m(funds.fetch(n)[1])
    p["DBMF"] = m(data.yahoo("DBMF").reindex(long.index).ffill() * usd)
    cfg = V["7 ETFs"][1]
    p["rotation"] = pd.DataFrame({o: m(run(long, replace(cfg, offset=o), "1997-02-01")[0]) for o in OFFSETS}).mean(axis=1)
    st = pd.read_parquet(MOM / "curves_europe.parquet")
    one = pd.DataFrame({k: m((1 + st[k].fillna(0)).cumprod()) for k in st})
    p["ten shares"] = one.mean(axis=1)
    p["ten shares, one"] = one.iloc[:, 0]
    p[p.index < long.index[-1] - pd.Timedelta(days=25)].to_parquet(FILE)


def show(p, w, noise=0.0):
    w = pd.Series(w, dtype=float)
    w /= w.sum()
    r = (p[list(w.index)] * w).sum(axis=1) - FEE * w.reindex(["value", "quality", "momentum"]).sum()
    own = sum((w.get(k, 0) * noise) ** 2 for k in ("value", "quality", "momentum"))  # luck in separate share lists is independent
    vol = (r.var() + own) ** .5 * 12 ** .5
    v = (1 + r).cumprod()
    y = lambda x: ((1 + x).prod() ** (12 / len(x)) - 1) * 100
    h = len(r) // 2
    return {"return %": y(r), "volatility %": vol * 100, "return/volatility": r.mean() * 12 / vol, "worst fall %": (v / v.cummax().clip(lower=1) - 1).min() * 100,
            "first half %": y(r[:h]), "second half %": y(r[h:]), "2008 %": ((1 + r["2008"]).prod() - 1) * 100 if "2008" in r.index else np.nan, "2022 %": ((1 + r["2022"]).prod() - 1) * 100}


def main():
    p = pd.read_parquet(FILE)
    a = p["1997-04-30":].drop(columns=[*TREND, "DBMF", "ten shares", "ten shares, one"]).dropna()
    both = p[["ten shares, one", "momentum"]].dropna()
    noise = max(both["ten shares, one"].var() - both["momentum"].var(), 0) ** .5
    print(f"Europe {a.index[0]:%Y-%m} to {a.index[-1]:%Y-%m}, SEK. Luck from owning ten shares: {noise * 12 ** .5 * 100:.1f}% a year\n")
    R, M, W, Q = "rotation", "momentum", "value", "quality"
    mixes = {"rotation only": {R: 1}, "momentum only": {M: 1}, "value only": {W: 1}, "quality only": {Q: 1}, "70 / 30 momentum": {R: 70, M: 30}, "70 / 30 value": {R: 70, W: 30},
             "70 / 20 mom / 10 value": {R: 70, M: 20, W: 10}, "70 / 15 mom / 15 value": {R: 70, M: 15, W: 15}, "70 / 15 mom / 15 quality": {R: 70, M: 15, Q: 15},
             "70 / 10 / 10 / 10": {R: 70, M: 10, W: 10, Q: 10}, "60 / 20 mom / 20 value": {R: 60, M: 20, W: 20}, "50 / 25 mom / 25 value": {R: 50, M: 25, W: 25}, "one third each": {R: 1, M: 1, W: 1}}
    print(pd.DataFrame({k: show(a, w, noise) for k, w in mixes.items()}).T.round(2).to_string())
    print("\ncorrelation\n", a.corr().round(2).to_string())
    x = a.sub(a["all shares"], axis=0)[[M, W, Q]]
    print("\ncorrelation of what each earns beyond all shares\n", x.corr().round(2).to_string(), "\nextra return, % a year\n", (x.mean() * 1200).round(1).to_dict())

    rng, base, new = np.random.default_rng(1), mixes["70 / 30 momentum"], mixes["70 / 15 mom / 15 value"]
    diff = []
    for _ in range(2000):  # two-year blocks
        i = np.concatenate([np.arange(s, s + 24) for s in rng.integers(0, len(a) - 24, len(a) // 24 + 1)])[:len(a)]
        b = a.iloc[i].reset_index(drop=True)
        r = lambda w: (b[list(w)] * pd.Series(w) / 100).sum(axis=1)
        s = lambda w: r(w).mean() * 12 ** .5 / (r(w).var() + sum((w.get(k, 0) / 100 * noise) ** 2 for k in (M, W))) ** .5
        diff.append(s(new) - s(base))
    print(f"\nreturn/volatility of 70/15/15 minus 70/30: middle {np.median(diff):.2f}, 90% range {np.percentile(diff, 5):.2f} to {np.percentile(diff, 95):.2f}, better in {np.mean(np.array(diff) > 0):.0%}")

    print("\nreturn/volatility if luck is larger, or if momentum's lead over all shares shrinks")
    t = {}
    for luck in (noise, .13 / 12 ** .5, .18 / 12 ** .5):
        for left in (1, .5):
            b = a.copy()
            b[M] -= (1 - left) * x[M].mean()
            t[f"luck {luck * 12 ** .5:.0%} a year, {left:.0%} of the lead"] = {k: show(b, mixes[k], luck)["return/volatility"] for k in ("rotation only", "70 / 30 momentum", "70 / 20 mom / 10 value", "70 / 15 mom / 15 value", "70 / 10 / 10 / 10", "50 / 25 mom / 25 value")}
    print(pd.DataFrame(t).T.round(2).to_string())

    print("\nTrend-following funds after their own fees, taken equally from the whole portfolio")
    for f in [*TREND, "DBMF"]:
        b = p[[f, R, M, W]].dropna()
        w = {R: 70, M: 15, W: 15}
        t = {f"{f} alone": {f: 1}, "70 / 15 / 15": w, "with 10% of it": {**{k: v * .9 for k, v in w.items()}, f: 10}, "with 20% of it": {**{k: v * .8 for k, v in w.items()}, f: 20}}
        print(f"\n{b.index[0]:%Y-%m} to {b.index[-1]:%Y-%m}, correlation with the mix {(b[[R, M, W]] * [.7, .15, .15]).sum(axis=1).corr(b[f]):.2f}\n",
              pd.DataFrame({k: show(b, v, noise) for k, v in t.items()}).T.round(2).to_string())


if __name__ == "__main__":
    if "--french" in sys.argv:
        build(sys.argv[sys.argv.index("--french") + 1])
    main()
