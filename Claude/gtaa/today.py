"""This month's ranking and what to buy or sell, from live ETF prices.

    python today.py --held "Gold,Sweden,USA"        (last month end; add --now for today's prices)
"""
import argparse

import pandas as pd

import data
from strategy import M, Config, select

ASSETS = ("Sweden", "USA", "Emerging", "Property", "Commodities", "Gold", "Treasury 20y")
RULES = Config(ASSETS, n=3, max_shares=2, sell_rank=4)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--held", default="")
    ap.add_argument("--now", action="store_true")
    a = ap.parse_args()
    held = [x.strip() for x in a.held.split(",") if x.strip()]
    if set(held) - set(ASSETS):
        raise SystemExit(f"Unknown asset in --held. Use: {', '.join(ASSETS)}")
    raw = {k: data.yahoo(data.ETF[k][0]) for k in ASSETS}
    eur = data.yahoo("EURSEK=X")
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=400)
    on = lambda s: s.reindex(days.union(s.index)).ffill().reindex(days)
    px = pd.DataFrame({k: on(s) * (on(eur) if data.ETF[k][1] == "EUR" else 1) for k, s in raw.items()})
    if not a.now:
        px = px[:days[-1].replace(day=1) - pd.Timedelta(days=1)]
    old = {k: s.index[s.index <= px.index[-1]][-1] for k, s in raw.items()}
    late = [k for k, d in old.items() if (px.index[-1] - d).days > 5]
    if late:
        raise SystemExit(f"Prices are too old for: {', '.join(late)}")
    odd = px.iloc[-260:].pct_change(fill_method=None).abs().max().loc[lambda s: s > .15]
    if len(odd):
        raise SystemExit(f"Price jump above 15% in a day, check the data: {odd.round(2).to_dict()}")
    r = pd.DataFrame({f"{k} months %": px.iloc[-1] / px.iloc[-1 - M * k] - 1 for k in (3, 6, 12)})
    r["average %"] = r.mean(axis=1)
    pick = select(r["average %"], pd.Series(True, r.index), held, RULES)
    r = (r * 100).round(1).sort_values("average %", ascending=False)
    r.insert(0, "ETF", [data.ETF[k][0] for k in r.index])
    r["hold"] = ["yes" if k in pick else "" for k in r.index]
    print(f"Prices up to {px.index[-1].date()}, in SEK\n{r.to_string()}\n")
    print("Sell:", ", ".join(k for k in held if k not in pick) or "nothing")
    print("Buy: ", ", ".join(k for k in pick if k not in held) or "nothing")
