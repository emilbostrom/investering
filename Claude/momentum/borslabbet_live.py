"""Can our data repeat Börslabbet's real momentum portfolio (61.9% from January 2025 to December 2026)?
python borslabbet_live.py --download    (needs sweden_long.py and ../value/swedish_test.py --download first), then without it. --limits tests the F-Score limit and luck.

Adds what borslabbet_portfolio.py lacks: market value over 2,000 MSEK, no financial companies and the F-Score, all as known at the time.
Yahoo has four annual accounts, so scores exist from about May 2023, once a year instead of each quarter."""
import json
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from monthly import f_score, fetch

VALUE = Path(__file__).parent.parent / "value" / "cache"
CACHE = Path(__file__).parent / "cache"
NAMES = ["TotalAssets", "NetIncome", "NetIncomeCommonStockholders", "OperatingCashFlow", "LongTermDebtAndCapitalLeaseObligation", "LongTermDebt", "CurrentAssets", "CurrentLiabilities",
         "OrdinarySharesNumber", "ShareIssued", "GrossProfit", "TotalRevenue", "OperatingRevenue", "CostOfRevenue", "ReconciledCostOfRevenue"]
# Value of 100 at the start of each month, read from the chart at https://borslabbet.se/backtest-av-borslabbets-momentumportfolj/ on 31 December 2026
THEIRS = json.loads((Path(__file__).parent / "results" / "borslabbet_live.json").read_text())


def one(t):
    c = fetch(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{urllib.parse.quote(t)}?type={','.join('annual' + x for x in NAMES)}&period1=0&period2={int(time.time())}")
    try:
        return [{"ticker": t, "item": z["meta"]["type"][0][6:], "date": x["asOfDate"], "value": x["reportedValue"]["raw"]} for z in c["timeseries"]["result"] for x in z.get(z["meta"]["type"][0], []) if x]
    except (TypeError, KeyError, IndexError):
        return []


def limits(sim, ends, days, facts, known, price):
    """How much the F-Score limit, the trading day and luck matter, January 2025 to December 2026."""
    total = lambda x: ((1 + x).prod() - 1) * 100
    base = list(ends)
    first = next(e for e in base if days[e] >= pd.Timestamp("2024-12-28"))
    for off in (0, -5, -10, -15, 3, 6):
        ends[:] = [e + off for e in base if e + off < len(days) - 2]
        known.update({d: facts(d) for d in ends if days[d] >= pd.Timestamp("2024-11-15") and d not in known})
        print("trading day", off, "F-Score limit none, 4, 5, 6, 7:", [round(total(sim(str(days[first + off].date()), "2,000 MSEK value", f, "gain")[0])) for f in (0, 4, 5, 6, 7)], flush=True)
    ends[:] = base
    rng = np.random.default_rng(1)
    for f in (5, 6, 7):
        z = [total(sim("2024-12-28", "2,000 MSEK value", f, "gain", without=set(price.columns[rng.random(len(price.columns)) < .25]))[0]) for _ in range(100)]
        print("a random quarter of the shares left out, F-Score limit", f, "5%, middle, 95%, best:", np.percentile(z, [5, 50, 95, 100]).round())


def main():
    price = pd.read_parquet(CACHE / "selong_price.parquet")
    if "--download" in sys.argv:
        with ThreadPoolExecutor(8) as ex:
            pd.DataFrame([r for x in ex.map(one, price.columns) for r in x]).to_parquet(CACHE / "live_accounts.parquet")
    turn = pd.read_parquet(CACHE / "selong_turnover.parquet").rolling(60, min_periods=60).median()
    a = pd.read_parquet(CACHE / "live_accounts.parquet")
    a["date"] = pd.to_datetime(a.date)
    books = {t: g.pivot_table(index="date", columns="item", values="value", aggfunc="last").sort_index() for t, g in a.groupby("ticker")}
    info = json.loads((VALUE / "info.json").read_text())
    close = pd.read_parquet(VALUE / "close.parquet").ffill(limit=5)
    days = price.index
    company = pd.Series({t: t[:-3].rsplit("-", 1)[0] for t in price})
    ends = [d for d in np.flatnonzero(days.to_period("M")[:-1] != days.to_period("M")[1:])]
    r = price.ffill().pct_change(fill_method=None)

    def facts(d):
        """Market value in MSEK, F-Score out of nine and the number of checks, from accounts at least four months old."""
        at, out = days[d], {}
        px = close.loc[:at].iloc[-1]
        for t, b in books.items():
            k = b[b.index.to_period("M") <= at.to_period("M") - 4]
            if len(k) and k.index[-1] > at - pd.DateOffset(months=18) and t in px:
                n = k.iloc[-1].reindex(["OrdinarySharesNumber", "ShareIssued"]).dropna()
                split = np.prod([m for day, m in info.get(t, {}).get("splits", []) if pd.Timestamp(day) > k.index[-1]] or [1.0])
                out[t] = (px[t] * n.iloc[0] * split / 1e6 if len(n) else np.nan, *f_score(k))
        return pd.DataFrame(out, index=["cap", "f", "checks"]).T

    known = {d: facts(d) for d in ends if days[d] >= pd.Timestamp("2023-04-01")}

    def order(d, big, scored, how):
        px = price.iloc[d]
        liq = turn.iloc[d]
        if how == "gain":
            s = sum(px / price.iloc[d - m * 21] - 1 for m in (3, 6, 12))
        else:
            w = r.iloc[d - 251:d + 1].loc[:, liq >= 5e6]
            m = w.mean(axis=1)
            x = r.iloc[d - 251:d + 1]
            beta = x.apply(lambda c: c.cov(m) / m[c.notna()].var())
            e = x.sub(pd.DataFrame(np.outer(m, beta), x.index, x.columns)).iloc[:-21]
            s = (e.sum() / e.std()).where(e.notna().sum() >= 150)
        s = s[(liq >= (5e6 if big == "5 MSEK a day" else 1e6)) & s.notna()]
        f = known[d]
        if big != "5 MSEK a day" and big != "1 MSEK a day":
            s = s[[t in f.index and f.cap[t] >= 2000 and info.get(t, {}).get("sector") != "Financial Services" for t in s.index]]
        if scored:  # the share of passed checks; an unknown score is left out
            s = s[[t in f.index and f.checks[t] >= 6 and f.f[t] / f.checks[t] * 9 >= scored for t in s.index]]
        s = s.sort_values(ascending=False)
        return list(s[~company[s.index].duplicated().to_numpy()].index)

    seen = {}

    def sim(start, *rule, sell=20, cost=.0025, without=()):
        run = [d for d in ends if days[d] >= pd.Timestamp(start)]
        w, cash, out, names = {}, 1.0, {}, {}
        for d, z in zip(run, [*run[1:], len(days) - 2]):
            if (d, rule) not in seen:
                seen[d, rule] = order(d, *rule)
            o = [x for x in seen[d, rule] if x not in without]
            keep = [x for x in w if x in o[:sell]]
            sold = sum(v for x, v in w.items() if x not in keep)
            cash += sold
            w = {x: w[x] for x in keep}
            new = [x for x in o if x not in w][:10 - len(w)]
            for x in new:
                w[x] = cash / (10 - len(keep))
            cash -= sum(w[x] for x in new)
            g = {x: v * price[x].ffill().iloc[z + 1] / price[x].ffill().iloc[d + 1] for x, v in w.items()}
            eq = sum(g.values()) + cash
            m = days[min(d + 5, len(days) - 1)].to_period("M")
            out[m] = eq * (1 - 2 * sold * cost) - 1
            names[m] = (list(w), pd.Series({x: g[x] / w[x] - 1 for x in w if w[x] > 0}))
            w, cash = {x: v / eq for x, v in g.items()}, cash / eq
        return pd.Series(out), names

    t = pd.Series([v for _, v in THEIRS["portfolio"]], index=pd.PeriodIndex([d[:7] for d, _ in THEIRS["portfolio"]], freq="M"))
    t = (t.shift(-1) / t - 1).dropna()
    if "--limits" in sys.argv:
        return limits(sim, ends, days, facts, known, price)
    rules = {f"{how}, {big}, F-Score {f or 'not used'}": (big, f, how) for how, big, f in (
        ("gain", "1 MSEK a day", 0), ("gain", "2,000 MSEK value", 0), ("gain", "2,000 MSEK value", 4), ("gain", "2,000 MSEK value", 5), ("gain", "2,000 MSEK value", 6),
        ("gain", "5 MSEK a day", 0), ("gain", "5 MSEK a day", 4), ("residual", "5 MSEK a day", 0), ("residual", "5 MSEK a day", 4), ("residual", "2,000 MSEK value", 4))}
    rows, best = {}, None
    for n, k in rules.items():
        x, names = sim("2024-12-28", *k)
        long, _ = sim("2023-04-20", *k)
        rows[n] = {"2025-26 %": ((1 + x).prod() - 1) * 100, "2025 %": ((1 + x["2025"]).prod() - 1) * 100, "2026 %": ((1 + x["2026"]).prod() - 1) * 100, "monthly correlation with theirs": x.corr(t),
                   "May 2023 to 2024 %": ((1 + long[:"2024-12"]).prod() - 1) * 100}
        if k == ("2,000 MSEK value", 4, "gain"):
            best = (x, names)
    rows["Börslabbet's real portfolio"] = {"2025-26 %": ((1 + t).prod() - 1) * 100, "2025 %": ((1 + t["2025"]).prod() - 1) * 100, "2026 %": ((1 + t["2026"]).prod() - 1) * 100}
    print(pd.DataFrame(rows).T.round(2).to_string())
    rng = np.random.default_rng(0)
    for k in (("2,000 MSEK value", 0, "gain"), ("2,000 MSEK value", 4, "gain")):
        z = [((1 + sim("2024-12-28", *k, without=set(price.columns[rng.random(len(price.columns)) < .25]))[0]).prod() - 1) * 100 for _ in range(200)]
        print(f"\nluck: {k[2]}, {k[0]}, F-Score {k[1]}, a random quarter of the shares left out, 200 draws: 5% {np.percentile(z, 5):.0f}, middle {np.median(z):.0f}, 95% {np.percentile(z, 95):.0f}, "
              f"best {max(z):.0f}, above theirs {np.mean(np.array(z) > 61.9):.1%}")
    print("\ntradable on", days[ends[-1]].date(), "companies with a score:", int((known[ends[-1]].checks >= 6).sum()), "of", len(price.columns))
    print(pd.DataFrame({"ours": best[0] * 100, "theirs": t * 100}).round(1).T.to_string())
    for m, (w, g) in best[1].items():
        print(m, " ".join(f"{x[:-3]} {v:+.0%}" for x, v in g.items()))


if __name__ == "__main__":
    main()
