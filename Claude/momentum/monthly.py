"""Monthly buy and sell list for the Swedish momentum strategy, from a Börsdata export.

    python monthly.py export.csv --held "Yubico,Sectra" --amount 100000

Shares are ranked by residual momentum (residual.py) from Yahoo's daily prices; --rank gain uses the average 3/6/12-month return as before.
Börsdata gives names and 3/6/12-month returns. Trading volume, market value and F-Score come from
Börsdata when the export holds real values, otherwise from Yahoo Finance. Places no orders.
"""
import argparse
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import residual

HERE = Path(__file__).parent
TICKERS = HERE / "tickers.csv"  # Börsdata ID -> Yahoo ticker, found automatically; may be edited by hand
COLUMNS = {"id": r"^b.rsdata id", "name": r"^bolagsnamn", "m3": r"utveck.*\b3m", "m6": r"utveck.*\b6m", "m12": r"utveck.*\b(1år|12m)",
           "volume": r"^volume?n?\b.*sek", "value": r"^börsvärde", "f": r"^f-score"}
ACCOUNTS = ["NetIncome", "NetIncomeCommonStockholders", "TotalAssets", "OperatingCashFlow", "LongTermDebt",
            "LongTermDebtAndCapitalLeaseObligation", "CurrentAssets", "CurrentLiabilities", "OrdinarySharesNumber", "ShareIssued",
            "GrossProfit", "TotalRevenue", "OperatingRevenue", "CostOfRevenue", "ReconciledCostOfRevenue"]


# ---------- Börsdata ----------

def number(s):
    s = s.astype("string").str.replace("\u2212", "-").str.replace(r"[%\s\u00a0]", "", regex=True).str.replace(",", ".")
    return pd.to_numeric(s, errors="coerce").astype(float)


def read_export(path):
    raw = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    out = pd.DataFrame(index=raw.index)
    for k, pat in COLUMNS.items():
        hit = [c for c in raw if re.search(pat, c.strip().lower())]
        if len(hit) > 1:
            raise SystemExit(f"Several columns look like '{k}': {hit}")
        if not hit and k in ("id", "name", "m3", "m6", "m12"):
            raise SystemExit(f"The export has no column for '{k}'. Found: {list(raw)}")
        out[k] = np.nan if not hit else raw[hit[0]].str.strip() if k in ("id", "name") else number(raw[hit[0]])
    lost = out[["m3", "m6", "m12"]].isna().any(axis=1).sum()
    if lost > len(out) / 2:
        raise SystemExit("Most companies lack returns. Export the 3, 6 and 12-month columns.")
    out["momentum"] = out[["m3", "m6", "m12"]].mean(axis=1, skipna=False)
    return out.dropna(subset=["momentum"]).sort_values("momentum", ascending=False).reset_index(drop=True)


# ---------- Yahoo ----------

def fetch(url):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
                return json.load(r)
        except (OSError, ValueError):
            time.sleep(1 + k)
    return None


def chart(ticker):
    j = fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?range=2y&interval=1d")
    try:
        r = j["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        return pd.DataFrame({"close": q["close"], "volume": q["volume"], "total": r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]},
                         index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna().loc[lambda x: ~x.index.duplicated(keep="last")]
    except (TypeError, KeyError, IndexError):
        return None


def mismatch(px, row):
    """Largest price disagreement with Börsdata's returns, as a share of the price. Also identifies the right ticker."""
    gaps = []
    for k, m in (("m3", 3), ("m6", 6), ("m12", 12)):
        old = px.close[:px.index[-1] - pd.DateOffset(months=m)]
        if len(old):
            gaps.append(abs((px.close.iloc[-1] / old.iloc[-1]) / (1 + row[k] / 100) - 1))
    return max(gaps) if gaps else np.inf


def plain(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def find(row, known):
    """(ticker, prices, mismatch). Of the search hits, the one whose returns fit Börsdata best."""
    if known:
        px = chart(known)
        return (known, px, mismatch(px, row)) if px is not None and len(px) > 60 else (known, None, np.inf)
    short = re.sub(r"\s+(ser\.?\s*)?[A-D]$", "", row["name"])
    seen, best = set(), (None, None, np.inf)
    for q in dict.fromkeys([row["name"], short, plain(short), short.split()[0], plain(short.split()[0])]):
        j = fetch("https://query1.finance.yahoo.com/v1/finance/search?quotesCount=10&newsCount=0&q=" + urllib.parse.quote(q)) or {}
        for t in (x["symbol"] for x in j.get("quotes", []) if x.get("symbol", "").endswith(".ST")):
            if t in seen:
                continue
            seen.add(t)
            px = chart(t)
            if px is not None and len(px) > 60:
                g = mismatch(px, row)
                if g < best[2]:
                    best = (t, px, g)
        if best[2] < .02:
            break
    return best if best[2] < .12 else (None, None, np.inf)


def accounts(ticker):
    j = fetch(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{urllib.parse.quote(ticker)}"
              f"?type={','.join('annual' + a for a in ACCOUNTS)}&period1=1500000000&period2={int(time.time())}")
    o = {}
    for r in ((j or {}).get("timeseries") or {}).get("result") or []:
        k = r["meta"]["type"][0]
        o[k[6:]] = {x["asOfDate"]: x["reportedValue"]["raw"] for x in r.get(k, []) if x}
    d = pd.DataFrame(o)
    d.index = pd.to_datetime(d.index)
    return d.sort_index()


def f_score(d):
    """Piotroski's nine checks on the last two annual accounts: (passed, checks that could be made)."""
    if len(d) < 2 or not 300 < (d.index[-1] - d.index[-2]).days < 430:
        return 0, 0
    d = d.iloc[-2:]
    get = lambda *n: next((d[x] for x in n if x in d and d[x].notna().all()), None)
    assets, profit, cash = get("TotalAssets"), get("NetIncome", "NetIncomeCommonStockholders"), get("OperatingCashFlow")
    debt, ca, cl = get("LongTermDebtAndCapitalLeaseObligation", "LongTermDebt"), get("CurrentAssets"), get("CurrentLiabilities")
    shares, gross, sales = get("OrdinarySharesNumber", "ShareIssued"), get("GrossProfit"), get("TotalRevenue", "OperatingRevenue")
    cost = get("CostOfRevenue", "ReconciledCostOfRevenue")
    if sales is None and gross is not None and cost is not None:
        sales = gross + cost
    up = lambda s: s.iloc[1] > s.iloc[0]
    checks = [([profit], lambda: profit.iloc[1] > 0), ([cash], lambda: cash.iloc[1] > 0), ([profit, assets], lambda: up(profit / assets)),
              ([cash, profit], lambda: cash.iloc[1] > profit.iloc[1]), ([debt, assets], lambda: not up(debt / assets)),
              ([ca, cl], lambda: up(ca / cl)), ([shares], lambda: shares.iloc[1] <= shares.iloc[0] * 1.005),
              ([gross, sales], lambda: up(gross / sales)), ([sales, assets], lambda: up(sales / assets))]
    done = [bool(f()) for need, f in checks if all(x is not None for x in need)]
    return sum(done), len(done)


# ---------- rules ----------

def one_per_company(d):
    """Keep the most traded share class of each company."""
    c = d["name"].str.replace(r"\s+(ser\.?\s*)?[A-D]$", "", regex=True)
    return d.loc[d.groupby(c)["msek"].idxmax().sort_values()]


def decide(d, held, uptrend, n=10, sell_rank=30, min_f=4):
    """d: tradable shares, strongest first, with name, f, checks. Returns (keep, sell, buy, skipped)."""
    rank = {x: i + 1 for i, x in enumerate(d["name"])}
    keep = [x for x in held if rank.get(x, 10**9) <= sell_rank]
    sell = [x for x in held if x not in keep]
    buy, skipped = [], []
    for r in d.itertuples():
        if len(keep) + len(buy) >= n or rank[r.name] > sell_rank or not uptrend:
            break
        if r.name in held:
            continue
        # Fails only when it would fail even if every missing check were passed.
        (skipped if r.f + 9 - r.checks < min_f else buy).append(r.name)
    return keep, sell, buy, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--held", default="", help="names as written in Börsdata, separated by commas")
    ap.add_argument("--amount", type=float, default=0, help="SEK in the whole strategy, to size the positions")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--sell-rank", type=int, default=30)
    ap.add_argument("--min-msek", type=float, default=5, help="lowest trading per day")
    ap.add_argument("--min-f", type=int, default=4)
    ap.add_argument("--rank", choices=("residual", "gain"), default="residual")
    a = ap.parse_args()
    d = read_export(a.export)
    held = [x.strip() for x in a.held.split(",") if x.strip()]
    if set(held) - set(d["name"]):
        raise SystemExit(f"Not in the export: {sorted(set(held) - set(d['name']))}. Use Börsdata's spelling.")
    known = pd.read_csv(TICKERS, dtype=str).set_index("id")["ticker"].to_dict() if TICKERS.exists() else {}

    index = chart("^OMXSPI")
    if index is None or len(index) < 210 or (pd.Timestamp.today() - index.index[-1]).days > 7:
        raise SystemExit("Could not get a current Stockholm index from Yahoo.")
    uptrend = index.close.iloc[-1] > index.close.iloc[-210:].mean()

    own = a.rank == "residual"
    pool = residual.enough(d, a.min_msek) if own else d  # everything is needed to work out the market
    rows, unknown, at = [], [], 0
    if own and len(pool) < 80:
        raise SystemExit(f"Only {len(pool)} shares trade enough. Residual momentum needs an export with the weak shares too.")
    if own:
        found, unknown = residual.prices(pool, known)
        rows = [{**{k: v for k, v in r.items() if k != "px"}, "price": r["px"].close.iloc[-1], "date": r["px"].index[-1], "gain": r["momentum"],
                 "msek": (r["px"].close * r["px"].volume).iloc[-50:].median() / 1e6} for r in found]
        score, odd = residual.scores(found)
    todo = lambda i: i < len(d)
    while not own and todo(at) and sum(r["msek"] >= a.min_msek for r in rows) < a.sell_rank + 5:
        part = d.iloc[at:at + 24]
        at += 24
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(lambda r: find(r, known.get(r["id"])), [r for _, r in part.iterrows()]))
        for (_, r), (t, px, gap) in zip(part.iterrows(), got):
            if px is None:
                unknown.append(r["name"])
                continue
            known[r["id"]] = t
            rows.append({**r, "ticker": t, "price": px.close.iloc[-1], "gap": gap, "date": px.index[-1],
                         "msek": (px.close * px.volume).iloc[-50:].median() / 1e6})
    pd.DataFrame(sorted(known.items(), key=lambda x: int(x[0])), columns=["id", "ticker"]).to_csv(TICKERS, index=False)
    s = pd.DataFrame(rows)
    if s["volume"].notna().mean() > .8:  # Börsdata's own volume; work out whether it is SEK or MSEK
        q = (s["volume"] / s.msek).median()
        unit = 1 if .3 < q < 3 else 1e6 if 3e5 < q < 3e6 else None
        if unit is None:
            raise SystemExit("Börsdata's volume does not fit Yahoo's. Check the unit.")
        s["msek"] = (s["volume"] / unit).fillna(s.msek)
        print("Trading volume: Börsdata")
    else:
        print("Trading volume: Yahoo")
    if own:
        s["momentum"] = s["name"].map(score)
        short = s.loc[s.momentum.isna(), "name"]
        s = s.dropna(subset=["momentum"])
    s = one_per_company(s[s.msek >= a.min_msek]).sort_values("momentum", ascending=False).head(a.sell_rank).reset_index(drop=True)

    own_f = s["f"].notna().mean() > .8
    print("F-Score:", "Börsdata" if own_f else "calculated from Yahoo's annual accounts")
    with ThreadPoolExecutor(6) as ex:
        acc = list(ex.map(accounts, s.ticker))
    calc = [f_score(x) for x in acc]
    s["checks"] = [9 if own_f and pd.notna(f) else c[1] for f, c in zip(s["f"], calc)]
    s["f"] = [int(f) if own_f and pd.notna(f) else c[0] for f, c in zip(s["f"], calc)]
    share = [next((x[k].dropna().iloc[-1] for k in ("OrdinarySharesNumber", "ShareIssued") if k in x and x[k].notna().any()), np.nan) for x in acc]
    s["mvalue"] = s["value"].fillna(pd.Series(share, s.index) * s.price / 1e6)
    old = [len(x) == 0 or (pd.Timestamp.today() - x.index[-1]).days > 550 for x in acc]
    keep, sell, buy, skipped = decide(s, held, uptrend, a.n, a.sell_rank, a.min_f)

    s["note"] = ["; ".join(filter(None, ["F-Score incomplete, look at it yourself" if r.checks < 9 else "", "old accounts" if o and not own_f else "",
                 f"prices differ {r.gap:.0%} from Börsdata" if r.gap > .05 else "", "price is not current" if (pd.Timestamp.today() - r.date).days > 5 else "",
                 odd.get(r.name, "") if own else ""]))
                 for r, o in zip(s.itertuples(), old)]
    s["do"] = ["BUY" if x in buy else "keep" if x in keep else "low F" if x in skipped else "" for x in s["name"]]
    show = pd.DataFrame({"company": s["name"], "ticker": s.ticker, **({"strength": s.momentum.round(2), "gain %": s.gain.round(0)} if own else {"momentum %": s.momentum.round(0)}), "MSEK/day": s.msek.round(0),
                         "value MSEK": s.mvalue.round(0), "F": [f"{f}/{c}" for f, c in zip(s["f"], s.checks)], "price": s.price.round(2), "do": s["do"], "note": s.note})
    show.index += 1
    print(f"Stockholm is {'above' if uptrend else 'below'} its 10-month average: {'new buys allowed' if uptrend else 'no new buys'}\n")
    print(show.to_string())
    print("\nSell:", ", ".join(sell) or "nothing")
    print("Keep:", ", ".join(keep) or "nothing")
    print("Buy: ", ", ".join(buy) or "nothing")
    print("Skipped for low F-Score:", ", ".join(skipped) or "none")
    if a.amount:
        slot = a.amount / a.n
        p = s.set_index("name").price
        print(f"\n{slot:.0f} SEK each:", ", ".join(f"{int(slot // p[x])} {x}" for x in buy))
    cut = -np.inf if own else s.momentum.min()
    miss = [x for x in unknown if x in held or d.set_index("name").momentum[x] > cut]
    if own and len(short):
        print("\nToo short a price history to rank:", ", ".join(short))
    if miss:
        print("\nNot found on Yahoo, so left out. Add their ticker to tickers.csv if you want them:", ", ".join(miss))
    if set(miss) & set(sell):
        print("WARNING: do not sell these before checking them by hand:", ", ".join(set(miss) & set(sell)))


if __name__ == "__main__":
    main()
