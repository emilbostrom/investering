"""This month's ranking and what to buy or sell, from live ETF prices.

    python today.py --held "Gold,Sweden,USA"        (last month end; add --now for today's prices)
    python today.py --wide                          (two steps, see README: six share ETFs to choose from; from the second time add --held and --since)
"""
import argparse

import pandas as pd

import data
import wider
from strategy import M, Config, select

ASSETS = ("Sweden", "USA", "Emerging", "Property", "Commodities", "Gold", "Treasury 20y")
RULES = Config(ASSETS, n=3, sell_rank=4)
MORE = {"Nasdaq": ("SXRV.DE", "EUR"), "US small": ("ZPRR.DE", "EUR"), "US value": ("QDVI.DE", "EUR")}


def two_steps(px, held, since):
    """Step 1 (how many thirds go to shares) remembers its earlier choices, so it is replayed from the month you first bought. Then pick the shares."""
    plan = wider.layered(wider.SHARES + tuple(MORE), max_us=2)
    last = px.index[-1]
    mom = sum(px / px.shift(M * k) - 1 for k in (3, 6, 12)) / 3
    months = (last.year - since.year) * 12 + last.month - since.month if since is not None else 0
    month_end = (last + pd.offsets.BDay(2)).month != last.month  # two, as the last weekday can be a holiday
    for back in range(months, -1, -1):
        d = last - pd.DateOffset(months=back)
        d = d + pd.offsets.BMonthEnd(0) if month_end else d
        own = plan(mom[:d].iloc[-1], set() if back else set(held))
    return [a for a in mom.columns if a in own]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--held", default="")
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--since", type=pd.Timestamp, help="with --wide: the date of the prices behind your first purchase, e.g. 2026-12-31")
    a = ap.parse_args()
    if a.wide and a.held and a.since is None:
        raise SystemExit("--wide with --held also needs --since")
    ETF = {**{k: data.ETF[k] for k in ASSETS}, **(MORE if a.wide else {})}
    held = [x.strip() for x in a.held.split(",") if x.strip()]
    if set(held) - set(ETF):
        raise SystemExit(f"Unknown asset in --held. Use: {', '.join(ETF)}")
    raw = {k: data.yahoo(ETF[k][0]) for k in ETF}
    eur = data.yahoo("EURSEK=X")
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=1200 if a.wide else 400)
    on = lambda s: s.reindex(days.union(s.index)).ffill().reindex(days)
    px = pd.DataFrame({k: on(s) * (on(eur) if ETF[k][1] == "EUR" else 1) for k, s in raw.items()})
    if not a.now:
        px = px[:days[-1].replace(day=1) - pd.Timedelta(days=1)]
    traded = [d for d in px.index[-15:] if sum(d in s.index for s in raw.values()) > len(raw) / 2]
    px = px[:traded[-1]]  # the last day the exchanges were open, not a holiday such as New Year's Eve
    old = {k: s.index[s.index <= px.index[-1]][-1] for k, s in raw.items()}
    late = [k for k, d in old.items() if (px.index[-1] - d).days > 5]
    if late:
        raise SystemExit(f"Prices are too old for: {', '.join(late)}")
    odd = px.iloc[-260:].pct_change(fill_method=None).abs().max().loc[lambda s: s > .15]
    if len(odd):
        raise SystemExit(f"Price jump above 15% in a day, check the data: {odd.round(2).to_dict()}")
    r = pd.DataFrame({f"{k} months %": px.iloc[-1] / px.iloc[-1 - M * k] - 1 for k in (3, 6, 12)})
    r["average %"] = r.mean(axis=1)
    pick = two_steps(px, held, a.since) if a.wide else select(r["average %"], pd.Series(True, r.index), held, RULES)
    r = (r * 100).round(1).sort_values("average %", ascending=False)
    r.insert(0, "ETF", [ETF[k][0] for k in r.index])
    r["hold"] = ["yes" if k in pick else "" for k in r.index]
    print(f"Prices up to {px.index[-1].date()}, in SEK\n{r.to_string()}\n")
    print("Sell:", ", ".join(k for k in held if k not in pick) or "nothing")
    print("Buy: ", ", ".join(k for k in pick if k not in held) or "nothing")
