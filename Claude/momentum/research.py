"""What reduces drawdowns, and why are results so random? Run after backtest.py.

Every idea comes from published work and was listed before looking at results. Each is run on
11 trade days in the month and judged on the average, against the base rules AND against simply
holding part of the money in cash (which also lowers drawdowns).
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as b
from data import load
from strategy import MONTH, Config, Data, equal_weight, run, stats

OFFSETS = tuple(range(0, 21, 2))
B = Config()
F = {}


def init(panel=None):
    b._D = Data(panel or load())
    D, r = b._D, b._D.p.pct_change(fill_method=None)
    mkt = r.where(D.liq >= D.liq_floor).mean(axis=1)
    beta = r.rolling(252, min_periods=150).cov(mkt).div(mkt.rolling(252, min_periods=150).var(), axis=0)
    F.update(
        vol=r.rolling(126, min_periods=100).std(), max=r.rolling(63).max(),
        high=D.p / D.p.rolling(252, min_periods=240).max(), beta=beta,
        smooth=(np.sign(r).rolling(252, min_periods=240).mean()),
        spike=D.liq / D.liq.shift(126), r=r, mkt=mkt)


def score(kind):
    """Ranking / screening variants. Each uses only data up to day d."""
    def f(d, cfg):
        D, s = b._D, b._D.scores(d, cfg)
        ids = s.index
        at = lambda k: F[k].iloc[d][ids]
        if kind == "skip":
            p1 = D.p.iloc[d - MONTH][ids]
            s = sum(p1 / D.p.iloc[d - m * MONTH][ids] - 1 for m in (3, 6, 12)) / 3
        elif kind == "riskadj":
            s = s / at("vol")
        elif kind == "residual":
            w = slice(d - 252, d - MONTH)
            e = F["r"].iloc[w][ids].sub(np.outer(F["mkt"].iloc[w], at("beta")))
            s = e.sum() / e.std()
        elif kind == "robust":     # smooth climbers, ranked on composite and residual momentum together
            s = s[at("smooth") >= at("smooth").median()]
            s = (s.rank(pct=True) + score("residual")(d, cfg).reindex(s.index).rank(pct=True)) / 2
        elif kind == "lowvol":
            s = s[at("vol") <= at("vol").quantile(2 / 3)]
        elif kind == "nolottery":
            s = s[at("max") < 0.15]
        elif kind == "high":
            s = s[at("high") > 0.80]
        elif kind == "smooth":
            s = s[at("smooth") >= at("smooth").median()]
        elif kind == "corr":
            s = s.sort_values(ascending=False)
            c, keep = F["r"].iloc[d - 126:d + 1][s.index[:80]].corr().to_numpy(), []
            for i in range(len(c)):
                if sum(c[i, j] > 0.5 for j in keep) < 2:
                    keep.append(i)
            s = s.iloc[keep]
        return s.dropna().sort_values(ascending=False)
    return f


no_buy = replace(B, no_buys_downtrend=True)
wide = replace(B, n_hold=20, sell_rank=40)
IDEAS = {  # name: (config, ranking)
    "Base: hold 10, sell below 20": (B, None),
    "Hold 20, sell below 40": (wide, None),
    "Hold 30, sell below 60": (replace(B, n_hold=30, sell_rank=60), None),
    "Skip latest month (Jegadeesh)": (B, "skip"),
    "Rank by return / volatility": (B, "riskadj"),
    "Residual momentum (Blitz)": (B, "residual"),
    "Drop most volatile third": (B, "lowvol"),
    "Drop stocks with a +15% day in 3m (lottery)": (B, "nolottery"),
    "Within 20% of 52-week high": (B, "high"),
    "Smooth climbers only (frog in the pan)": (B, "smooth"),
    "Max 2 stocks that move together": (B, "corr"),
    "Trailing stop 15% (Han)": (replace(B, stop=.15), None),
    "Trailing stop 25%": (replace(B, stop=.25), None),
    "No new buys in downtrend (Clenow)": (no_buy, None),
    "All cash in downtrend (Faber)": (replace(B, trend_exit=True), None),
    "Combo: hold 20, return/vol, no buys in downtrend": (replace(wide, no_buys_downtrend=True), "riskadj"),
}


def job(a):
    n, o = a
    if n == "EW":
        return n, o, equal_weight(b._D, replace(B, offset=o)), 0, None
    cfg, kind = IDEAS[n]
    r, t, log = run(b._D, replace(cfg, offset=o), score(kind) if kind else None)
    return n, o, r, t.sum() / 2 / (len(r) / 252), [(l["date"], tuple(l["held"])) for l in log]


def cross(o):
    """Next-month returns of the top 40 momentum stocks, with their characteristics."""
    D, rows = b._D, []
    for d in D.signal_days(o):
        if d + 1 + MONTH >= len(D.dates):
            continue
        s = D.scores(d, B)
        fwd = D.p.iloc[d + 1 + MONTH][s.index] / D.p.iloc[d + 1][s.index] - 1
        x = pd.DataFrame({"fwd": fwd - fwd.mean(), "raw": fwd, "rank": range(1, len(s) + 1), "score": s,
                          **{k: F[k].iloc[d][s.index] for k in ("vol", "max", "high", "smooth", "spike", "beta")}})
        x["month"], x["o"] = D.dates[d].to_period("M"), o
        rows.append(x)
    return pd.concat(rows)


def main():
    D = Data(load())
    with ProcessPoolExecutor(initializer=init) as ex:
        cx = ex.map(cross, OFFSETS)
        res = {(n, o): (r, t, h) for n, o, r, t, h in ex.map(job, [(n, o) for n in [*IDEAS, "EW"] for o in OFFSETS])}
        cx = pd.concat(cx)
    start = max(r.index[0] for r, _, _ in res.values())
    book = {n: pd.concat([res[n, o][0][start:] for o in OFFSETS], axis=1, sort=True).fillna(0) for n in [*IDEAS, "EW"]}
    avg = {n: x.mean(axis=1) for n, x in book.items()}
    base = avg["Base: hold 10, sell below 20"]
    mon = lambda r: (1 + r).resample("ME").prod() - 1
    rows = {}
    for n, r in avg.items():
        st, cg = stats(r), [stats(book[n].iloc[:, i])["CAGR %"] for i in range(len(OFFSETS))]
        dd = [stats(book[n].iloc[:, i])["MaxDD %"] for i in range(len(OFFSETS))]
        k = min(1, st["Vol %"] / stats(base)["Vol %"])
        diff = mon(r) - mon(base)
        h = [stats(r[s])["CAGR %"] - stats(base[s])["CAGR %"] for s in (slice(None, "2021-05"), slice("2021-06", None))]
        rows[n] = {"CAGR": st["CAGR %"], "Vol": st["Vol %"], "Sharpe": st["Sharpe"], "MaxDD": np.mean(dd), "DD worst day": min(dd),
                   "CAGR min": min(cg), "CAGR max": max(cg), "Turnover": np.mean([res[n, o][1] for o in OFFSETS]),
                   "Base+cash same vol: CAGR": stats(base * k)["CAGR %"], "its MaxDD": np.mean([stats(book["Base: hold 10, sell below 20"].iloc[:, i] * k)["MaxDD %"] for i in range(len(OFFSETS))]),
                   "t vs base": diff.mean() / diff.std() * len(diff) ** .5 if diff.std() > 0 else 0, "1st half": h[0], "2nd half": h[1]}
    t = pd.DataFrame(rows).T.round(2)
    t.to_csv(b.OUT / "ideas.csv")
    out = [t.to_string()]

    # --- why so random
    te = (base - avg["EW"]).std() * 252 ** .5
    one = book["Base: hold 10, sell below 20"]
    te1 = one.sub(avg["EW"], axis=0).std().mean() * 252 ** .5
    yrs = len(base) / 252
    gap = stats(base)["CAGR %"] - stats(avg["EW"])["CAGR %"]
    H = {o: {d.to_period("M"): set(h) for d, h in res["Base: hold 10, sell below 20", o][2]} for o in OFFSETS}
    ov = {o: np.mean([len(H[0][m] & H[o][m]) for m in H[0] if m in H[o]]) for o in (2, 10, 20)}
    x = cx[cx["rank"] <= 40]
    out.append(f"Tracking error vs equal weight: {te1 * 100:.0f}%/yr for one trade day -> 95% range of a {yrs:.0f}-year average "
               f"+-{1.96 * te1 / yrs ** .5 * 100:.0f} pp/yr. Years needed for t=2 at a {gap:.1f} pp gap: {(2 * te1 * 100 / gap) ** 2:.0f}\n"
               f"Shared holdings (of 10) with trade day 0, by days apart: { {k: round(v, 1) for k, v in ov.items()} }\n"
               f"Std of next-month return of one top-10 stock vs average stock: {x[x['rank'] <= 10].fwd.std() * 100:.0f}%\n"
               f"Share of top-10 stock-months beating the average stock: {(x[x['rank'] <= 10].fwd > 0).mean() * 100:.0f}%")

    def tab(g, key):
        m = g.groupby([key, "month"], observed=True).fwd.mean().unstack(0)
        q = g.groupby(key, observed=True)
        return pd.DataFrame({"excess %/m": m.mean() * 100, "t": m.mean() / m.std() * m.notna().sum() ** .5, "median %": q.fwd.median() * 100,
                             "std %": q.fwd.std() * 100, "worst 5% raw": q.raw.quantile(.05) * 100}).round(2)
    cx["bucket"] = pd.cut(cx["rank"], [0, 5, 10, 20, 40, 1000], labels=["1-5", "6-10", "11-20", "21-40", "rest"])
    out.append("Next-month return minus average stock, by momentum rank\n" + tab(cx, "bucket").to_string())
    x = cx[cx["rank"] <= 40].copy()
    for k in ("vol", "max", "high", "smooth", "spike", "beta"):
        x[k + "_t"] = x.groupby(["o", "month"])[k].rank(pct=True, method="first").pipe(pd.cut, [0, 1 / 3, 2 / 3, 1], labels=["low", "mid", "high"])
        out.append(f"Top 40 momentum split by {k}\n" + tab(x, k + "_t").reindex(["low", "mid", "high"]).to_string())

    ew = avg["EW"]
    for a, z in (("2018-08", "2018-12"), ("2020-02-19", "2020-03-23"), ("2021-11-15", "2023-10-27")):
        f = lambda r: ((1 + r[a:z]).prod() - 1) * 100
        out.append(f"{a} to {z}: base {f(base):.0f}%, equal weight {f(ew):.0f}%, index {f(D.index.pct_change()):.0f}%")
    text = "\n\n".join(out)
    (b.OUT / "ideas.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
