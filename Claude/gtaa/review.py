"""The chosen plan against simple portfolios.   python review.py    (after sleeves.py --french once)

Monthly returns in SEK. World shares = the fund ACWI from May 2008, before that 55% US and 45% rest of the world, reset yearly.
The share strategies are European portfolios of many shares less 2 points a year for costs, as in sleeves.py (the luck of owning ten is not in the volatility)."""
from dataclasses import replace

import numpy as np
import pandas as pd

import data
from fund_backtest import V
from strategy import run

cfg = V["7 ETFs"][1]
FEE = {"world": .002, "bonds": .001, "gold": .002}


def hold(r, w, months=12):
    """Buy and hold with weights w, reset every `months` months."""
    r = r[list(w)]
    w, out, x = np.array(list(w.values())), [], None
    for i, row in enumerate(r.to_numpy()):
        x = w.copy() if i % months == 0 else x
        g = x * (1 + row)
        out.append(g.sum() / x.sum() - 1)
        x = g / g.sum()
    return pd.Series(out, r.index)


def monthly_bill(index):
    """US three-month bill rate, a stand-in for what borrowing costs before the lender's margin."""
    return data.yahoo("^IRX").resample("ME").mean().shift(1).reindex(index).ffill() / 1200


def build():
    px = data.load("long")
    rot = pd.DataFrame({o: run(px, replace(cfg, offset=o), "1997-02-01")[0] for o in range(20)}).ffill().pct_change()
    monthly = lambda d: (1 + d.fillna(0)).resample("ME").prod() - 1
    m = monthly(px.pct_change(fill_method=None))
    s = pd.read_parquet(data.CACHE / "sleeves.parquet")
    b = pd.DataFrame({"rotation": monthly(rot.mean(axis=1)), "momentum": s.momentum - .02 / 12, "value": s.value - .02 / 12}).loc["1997-04":"2026-11"]
    b["world"] = hold(m.loc["1997-04":"2026-11"], {"USA": .55, "World ex US": .45}) - FEE["world"] / 12 + .0025 / 12  # the old funds' own fees are about .0025
    acwi = monthly((data.yahoo("ACWI") * data.yahoo("SEK=X")).dropna().pct_change())
    b.loc["2008-05":, "world"] = acwi.reindex(b.loc["2008-05":].index)
    b["bill"] = monthly_bill(b.index)
    b["bonds"], b["gold"], b["USA"], b["Sweden"] = (m[k].reindex(b.index) for k in ("Treasury 7-10y", "Gold", "USA", "Sweden"))
    b["gold"] -= FEE["gold"] / 12
    b["seven"] = hold(m.loc["1997-04":"2026-11"].fillna(0), {a: 1 / 7 for a in cfg.assets})
    return b.dropna(), px


def plans(b):
    h = lambda **w: hold(b, w)
    w = b.world
    v = (1 + w).cumprod()
    up = (v > v.rolling(10).mean()).shift(1).fillna(True).astype(bool)
    return pd.DataFrame({
        "World index": w, "World 80 / bonds 20": h(world=.8, bonds=.2), "World 60 / bonds 40": h(world=.6, bonds=.4),
        "World 60 / bonds 20 / gold 20": h(world=.6, bonds=.2, gold=.2), "Hold the seven assets": b.seven, "World, cash below 10-month average": w.where(up, 0) - up.astype(int).diff().abs().fillna(0) * .0025,
        "Rotation only": b.rotation, "PLAN 70/15/15": h(rotation=.7, momentum=.15, value=.15), "World 50 / rotation 50": h(world=.5, rotation=.5),
        "World 50 / rotation 30 / stocks 20": h(world=.5, rotation=.3, momentum=.1, value=.1), "World 40 / rotation 40 / stocks 20": h(world=.4, rotation=.4, momentum=.1, value=.1),
        "World 70 / rotation 30": h(world=.7, rotation=.3),
        "World 60/20/20 borrowed to 1.25x": 1.25 * h(world=.6, bonds=.2, gold=.2) - .25 * (b.bill + .02 / 12)})


def table(r):
    v = (1 + r).cumprod()
    ex = r.mean() * 12
    sd = r.std() * 12 ** .5
    return pd.DataFrame({"return": ((1 + r).prod() ** (12 / len(r)) - 1) * 100, "volatility": sd * 100, "ratio": ex / sd, "worst fall": (v / v.cummax().clip(lower=1) - 1).min() * 100})


if __name__ == "__main__":
    b, px = build()
    r = plans(b)
    out = {n: table(r.loc[f:t]) for n, f, t in (("1997-04 to 2026-11", "1997", "2026"), ("1997-04 to 2007-04", "1997", "2007-04"), ("After Faber's paper, 2007-05 on", "2007-05", "2026"),
                                              ("2010 on", "2010", "2026"), ("Last ten years", "2016-12", "2026"))}
    for n, t in out.items():
        print(f"\n{n}\n{t.round(2).to_string()}")
    f = (1 + r).rolling(120).apply(np.prod, raw=True) ** .1 - 1
    print("\nTen-year periods: lowest and middle return %, share of them better than the world index\n",
          pd.DataFrame({"lowest": f.min() * 100, "middle": f.median() * 100, "beat world %": f.dropna().gt(f["World index"].dropna(), axis=0).mean() * 100}).round(1).to_string())
    x = (1 + r).cumprod()
    rel = x.div(x["World index"], axis=0)
    under = {c: max((len(g) for _, g in rel[c].groupby((rel[c] == rel[c].cummax()).cumsum())), default=0) - 1 for c in rel}
    print("\nLongest time behind the world index since a previous best, months:", {k: v for k, v in under.items() if k in ("Rotation only", "PLAN 70/15/15", "World 50 / rotation 50")})
    y = (1 + r[["World index", "Rotation only", "PLAN 70/15/15", "World 60 / bonds 20 / gold 20"]]).groupby(r.index.year).prod() - 1
    print("\nYears\n", (y * 100).round(0).astype(int).to_string())
    print("\nRotation's correlation with world", round(b.rotation.corr(b.world), 2), "; last ten years", round(b.rotation["2016-12":].corr(b.world["2016-12":]), 2))
    rng = np.random.default_rng(1)
    T, k = len(r), 12
    i = (rng.integers(0, T, (4000, T // k + 1))[:, :, None] + np.arange(k)).reshape(4000, -1)[:, :120] % T  # ten-year futures
    for cut in (0, .015, .03):
        z = r.copy()
        z["Rotation only"] -= cut / 12
        z["PLAN 70/15/15"] -= cut / 12
        z["World 50 / rotation 50"] -= cut / 24
        g = (1 + z.to_numpy()[i]).prod(axis=1) ** .1 - 1
        c = {n: j for j, n in enumerate(z)}
        w = g[:, [c["World index"]]]
        print(f"ten-year draws, active parts earn {cut:.1%} less than tested: beats world in %", {n: round(float((g[:, c[n]] > w[:, 0]).mean() * 100)) for n in ("Rotation only", "PLAN 70/15/15", "World 50 / rotation 50")})
    print("\nThe rotation against the world index since its best point, March 2009:", {n: round(float(((1 + r[n]["2009-03":]).prod() ** (12 / len(r["2009-03":])) - 1) * 100), 1) for n in ("World index", "Rotation only", "PLAN 70/15/15")})
    print("\nReal funds, yearly return %, volatility %, worst fall % (month ends), in the fund's own currency")
    for t, w in (("GMOM", "ACWI"), ("GMOM", "AOM"), ("IWMO.L", "IWDA.L"), ("IWVL.L", "IWDA.L"), ("GVAL", "ACWI"), ("QVAL", "ACWI"), ("QMOM", "ACWI")):
        try:
            z = pd.concat([data.yahoo(q) for q in (t, w)], axis=1, keys=(t, w), sort=True).ffill().resample("ME").last().dropna().iloc[:-1].pct_change().dropna()
            print(f"{z.index[0]:%Y-%m}", "|", " | ".join(f"{q} {k['return']:.1f} {k.volatility:.1f} {k['worst fall']:.0f}" for q, k in table(z).iterrows()))
        except Exception as e:
            print(t, w, "failed", type(e).__name__)
