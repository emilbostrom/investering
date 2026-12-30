"""Would buying cheap countries add anything to the rotation and the stock strategy?

    python countries.py --download    (first time)
    python countries.py

Country CAPE history is not freely downloadable by script, so cheapness is approximated by a poor return over about five years,
the value measure Asness, Moskowitz and Pedersen use where accounting figures are missing. Needs ../gtaa and ../momentum caches.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "gtaa"))
import data  # noqa: E402

FUNDS = {"Australia": "EWA", "Austria": "EWO", "Belgium": "EWK", "Brazil": "EWZ", "Canada": "EWC", "Chile": "ECH", "China": "FXI",
         "Denmark": "EDEN", "Finland": "EFNL", "France": "EWQ", "Germany": "EWG", "Greece": "GREK", "Hong Kong": "EWH", "India": "INDY",
         "Indonesia": "EIDO", "Ireland": "EIRL", "Israel": "EIS", "Italy": "EWI", "Japan": "EWJ", "Korea": "EWY", "Malaysia": "EWM",
         "Mexico": "EWW", "Netherlands": "EWN", "New Zealand": "ENZL", "Norway": "NORW", "Peru": "EPU", "Philippines": "EPHE", "Poland": "EPOL",
         "Singapore": "EWS", "South Africa": "EZA", "Spain": "EWP", "Sweden": "EWD", "Switzerland": "EWL", "Taiwan": "EWT", "Thailand": "THD",
         "Turkey": "TUR", "UK": "EWU", "USA": "SPY"}
OTHER = {"GVAL": "GVAL", "World ex US": "ACWX", "World": "ACWI"}
START, COST, M = "2001-05-01", .003, 21


def download():
    names = {**FUNDS, **OTHER}
    with ThreadPoolExecutor(6) as ex:
        d = pd.DataFrame(dict(zip(names, ex.map(data.yahoo, names.values()))))
    long = data.load("long")
    usd = long["Sweden"] / d["Sweden"].reindex(d.index.union(long.index)).ffill().reindex(long.index)  # SEK per USD
    d = d.reindex(d.index.union(long.index)).ffill(limit=5).reindex(long.index)
    (HERE / "cache").mkdir(exist_ok=True)
    d.mul(usd, axis=0).to_parquet(HERE / "cache" / "countries.parquet")


def cheapness(px):
    """Average price 4.5-5.5 years ago over today's price: high = has fallen behind."""
    return px.rolling(252, min_periods=200).mean().shift(int(4.5 * 252)) / px


def momentum(px):
    return sum(px / px.shift(M * k) - 1 for k in (3, 6, 12)) / 3


def simulate(px, pick, months=12, keep=None):
    """Average of `months` portfolios started one month apart, each rebuilt every `months` months. Equal slots, empty ones in cash.
    pick(day) -> list of (country or None); keep(day, country) -> False sells to cash at a monthly check. Trades the next close."""
    i = px.index
    ends = np.flatnonzero(i.month[:-1] != i.month[1:])
    ends = ends[(i[ends] >= pd.Timestamp(START) - pd.DateOffset(months=1)) & (ends < len(i) - 2)]
    R = px.pct_change(fill_method=None).fillna(0).to_numpy()
    col = {c: k for k, c in enumerate(px)}
    curves, held = [], []
    for first in range(months):
        value, out, slots, own = 1.0, np.full(len(i), np.nan), None, []
        out[ends[0] + 1] = 1.0
        for j, d in enumerate(ends):
            stop = ends[j + 1] + 1 if j + 1 < len(ends) else len(i) - 1
            if slots is None or j % months == first:
                new = pick(d)
                old = {} if slots is None else {c: v for c, v in zip(own, slots) if c}
                goal = {}
                for c in new:
                    if c:
                        goal[c] = value / len(new)
                fee = COST * sum(abs(goal.get(c, 0) - old.get(c, 0)) for c in set(goal) | set(old))
                own, slots = list(new), [value / len(new) * (1 - fee / value)] * len(new)
            elif keep:
                for k, c in enumerate(own):
                    if c and not keep(d, c):
                        own[k], slots[k] = None, slots[k] * (1 - COST)
            held.append([c for c in own if c])
            path = np.zeros(stop - d - 1)
            for k, c in enumerate(own):
                g = np.cumprod(1 + R[d + 2:stop + 1, col[c]]) if c else np.ones(stop - d - 1)
                path += slots[k] * g
                slots[k] *= g[-1]
            out[d + 2:stop + 1], value = path, path[-1]
        curves.append(pd.Series(out, i).dropna())
    r = pd.DataFrame(curves).T.pct_change().mean(axis=1).fillna(0)  # equal money in each start month
    spread = [(c.iloc[-1] ** (261 / len(c)) - 1) * 100 for c in curves]
    return (1 + r).cumprod(), spread, pd.Series([c for h in held for c in h]).value_counts() / len(held)


def summary(v):
    m = v.resample("ME").last().pct_change().dropna()
    return {"return %": ((v.iloc[-1] / v.iloc[0]) ** (261 / len(v)) - 1) * 100, "volatility %": m.std() * 12 ** .5 * 100, "worst fall %": (v / v.cummax() - 1).min() * 100}


def rules(px):
    ch, mo, up = cheapness(px), momentum(px), px > px.rolling(210).mean()
    ok = lambda d: ch.iloc[d].dropna()
    fill = lambda x, n=3: list(x) + [None] * (n - len(x))
    cheap = lambda n: lambda d: list(ok(d).nlargest(n).index)
    third = lambda d: ok(d).nlargest(int(np.ceil(len(ok(d)) / 3))).index
    rising = lambda d, c: bool(up[c].iloc[d])
    rng = np.random.default_rng(1)
    return {
        "3 cheapest, yearly": (cheap(3),), "5 cheapest, yearly": (cheap(5),),
        "3 cheapest, cash if falling when bought": (lambda d: [c if rising(d, c) else None for c in cheap(3)(d)],),
        "3 cheapest of those rising, yearly": (lambda d: fill(list(ok(d)[up.iloc[d][ok(d).index]].nlargest(3).index)),),
        "same, sold monthly if it starts falling": (lambda d: fill(list(ok(d)[up.iloc[d][ok(d).index]].nlargest(3).index)), 12, rising),
        "cheapest third, 3 strongest, yearly": (lambda d: list(mo.iloc[d][third(d)].nlargest(3).index),),
        "cheapest third, 3 strongest, monthly": (lambda d: list(mo.iloc[d][third(d)].nlargest(3).index), 1),
        "3 strongest countries, monthly": (lambda d: list(mo.iloc[d][ok(d).index].nlargest(3).index), 1),
        "3 most expensive, yearly": (lambda d: list(ok(d).nsmallest(3).index),),
        "all countries, yearly": (lambda d: list(ok(d).index),),
    }, lambda: (lambda d: list(rng.choice(ok(d).index, 3, replace=False)),)


def main():
    from backtest import OFFSETS
    from combine import MOM
    from fund_backtest import V
    from strategy import run
    px = pd.read_parquet(HERE / "cache" / "countries.parquet")
    c = px[list(FUNDS)]
    n = cheapness(c).loc[START:].notna().sum(axis=1)
    print(f"countries to choose from: {n.iloc[0]} in 2001, {n['2010-01-04']} in 2010, {n.iloc[-1]} now\n")
    todo, chance = rules(c)
    done = {k: simulate(c, *v) for k, v in todo.items()}
    usa = px["USA"][START:].dropna()
    rows = {k: {**summary(v), **{f"{a[:4]}-{b[:4]}": summary(v[a:b])["return %"] for a, b in (("2001", "2013"), ("2014", "2026"))},
                "start month, low": min(s), "high": max(s)} for k, (v, s, _) in done.items()}
    rows["USA"] = {**summary(usa), "2001-2013": summary(usa["2001":"2013"])["return %"], "2014-2026": summary(usa["2014":"2026"])["return %"]}
    print(pd.DataFrame(rows).T.round(1).to_string(na_rep=""))
    luck = [summary(simulate(c, *chance())[0])["return %"] for _ in range(40)]
    print("\n3 random countries, yearly, 40 tries: return % 5th/50th/95th", np.percentile(luck, [5, 50, 95]).round(1))
    print("\nheld most by '3 cheapest':", done["3 cheapest, yearly"][2].head(8).round(2).to_dict())

    live = px[["GVAL", "World ex US", "World", "USA"]].dropna()
    print(f"\nFaber's own fund, GVAL, in SEK since {live.index[0]:%Y-%m}\n", pd.DataFrame({k: summary(live[k]) for k in live}).T.round(1).to_string())

    cfg, long, etf = V["7 ETFs"][1], data.load("long"), data.load("etf")
    m = lambda v: v.resample("ME").last().pct_change().dropna()
    for title, prices, stock, a, b in (("long funds, European stock stand-in", long, "europe", "2001-06", "2026-11"), ("real ETFs, Swedish stocks", etf, "se", "2017-01", "2025-10")):
        rot = pd.DataFrame({o: m(run(prices, replace(cfg, offset=o), pd.Timestamp(a) - pd.DateOffset(months=3))[0]) for o in OFFSETS}).mean(axis=1)
        st = pd.read_parquet(MOM / f"curves_{stock}.parquet")
        st = pd.DataFrame({k: m((1 + st[k].fillna(0)).cumprod()) for k in st}).mean(axis=1)
        p = {"rotation": rot, "stocks": st, "cheap 3": m(done["3 cheapest, yearly"][0]), "cheap 3 rising": m(done["3 cheapest of those rising, yearly"][0]),
             "cheap+strong": m(done["cheapest third, 3 strongest, yearly"][0]), "USA": m(prices["USA"][START:].dropna())}
        if stock == "se":
            p["GVAL"] = m(px["GVAL"].dropna())
        p = pd.DataFrame(p).loc[a:b].dropna()
        out = {}
        for name in ["70 rotation / 30 stocks"] + [k for k in p if k not in ("rotation", "stocks")]:
            w = {"rotation": .7, "stocks": .3} if "/" in name else {"rotation": .55, "stocks": .3, name: .15}
            r = (p[list(w)] * pd.Series(w)).sum(axis=1)
            v = (1 + r).cumprod()
            out[name if "/" in name else f"55 / 30 / 15 {name}"] = {"return %": (v.iloc[-1] ** (12 / len(r)) - 1) * 100, "volatility %": r.std() * 12 ** .5 * 100,
                      "return/volatility": r.mean() / r.std() * 12 ** .5, "worst fall, month ends %": (v / v.cummax().clip(lower=1) - 1).min() * 100}
        print(f"\n{title}, {a} to {b}\n{pd.DataFrame(out).T.round(2).to_string()}\ncorrelation\n{p.corr().round(2).to_string()}")


if __name__ == "__main__":
    download() if "--download" in sys.argv else main()
