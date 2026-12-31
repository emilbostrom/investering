"""Trending value for Swedish shares, from a Börsdata export: the cheapest companies first, then the strongest of those.

    python trending_value.py export.csv --held "Karnov,Ambea" --amount 100000

The strongest are chosen by residual momentum from Yahoo's daily prices (../momentum/residual.py); --rank gain uses the export's average
3/6/12-month return instead. Places no orders. Rules and sources are in README.md.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = {"id": r"^b.rsdata id", "name": r"^bolagsnamn", "volume": r"^volume?n?\b.*sek", "value": r"^börsvärde",
           "pb": r"^p/b\b", "pe": r"^p/e\b", "ps": r"^p/s\b", "ev": r"^ev/ebitda\b", "pfcf": r"^p/fcf\b",
           "dividend": r"^direktav", "issued": r"^antal aktier.*1år", "f": r"^f-score",
           "m3": r"utveck.*\b3m", "m6": r"utveck.*\b6m", "m12": r"utveck.*\b(1år|12m)"}
OPTIONAL = ("f",)
RATIOS = ["pe", "pb", "ps", "ev", "pfcf"]
CLASS = r"\s+(ser\.?\s*)?[A-D]$"


def number(s):
    s = s.astype("string").str.replace("\u2212", "-").str.replace(r"[%\s\u00a0]", "", regex=True).str.replace(",", ".")
    return pd.to_numeric(s, errors="coerce").astype(float)


def read_export(path):
    raw = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    out = pd.DataFrame(index=raw.index)
    for k, pat in COLUMNS.items():
        hit = [c for c in raw if re.search(pat, c.strip().lower())]
        if len(hit) > 1 or not hit and k not in OPTIONAL:
            raise SystemExit(f"Expected one column for '{k}', found {hit}. The export has: {list(raw)}")
        out[k] = np.nan if not hit else raw[hit[0]].str.strip() if k in ("id", "name") else number(raw[hit[0]])
        if k not in OPTIONAL and k != "dividend" and out[k].isna().mean() > .5:
            raise SystemExit(f"Most companies lack '{hit[0]}'. Is it a -Premium- column?")
    return out


def universe(d, min_value=2000, min_msek=5):
    """Large and liquid enough, one share class per company (the most traded)."""
    d = d[(d.value >= min_value) & (d.volume >= min_msek)]
    company = d["name"].str.replace(CLASS, "", regex=True)
    return d.loc[d.groupby(company)["volume"].idxmax()].sort_values("name").reset_index(drop=True)


def cheapness(d, shareholder_yield=True):
    """Value composite, 1-100 where 100 is cheapest: the mean of six percentile ranks, ranked again.

    Ratios are ranked by their inverse (earnings yield instead of P/E), so losses come last without special rules.
    A missing ratio counts as neutral, 50. An empty dividend means that none was paid."""
    parts = pd.DataFrame({k: 1 / d[k].replace(0, np.nan) for k in RATIOS})
    parts["yield"] = d.dividend.fillna(0)
    if shareholder_yield:  # dividend plus buybacks; new shares count against the company
        parts["yield"] = parts["yield"] - d.issued.fillna(0)
    ranks = (parts.rank(pct=True) * 100).fillna(50)
    ranks[parts.notna().sum(axis=1) < 4] = np.nan  # too little to judge (the yield is always there)
    return ranks.mean(axis=1).rank(pct=True) * 100, ranks


def rank(d, share=.4, shareholder_yield=True, strength=None):
    """The cheapest `share` of the companies, strongest first by `strength` (score per name), or by the average 3/6/12-month return."""
    d = d.assign(cheap=cheapness(d, shareholder_yield)[0], momentum=d[["m3", "m6", "m12"]].mean(axis=1, skipna=False))
    if strength is not None:
        d["gain"], d["momentum"] = d.momentum, d["name"].map(strength)
    d = d.nlargest(int(np.ceil(len(d) * share)), "cheap")
    return d.dropna(subset=["momentum"]).sort_values("momentum", ascending=False).reset_index(drop=True)


def decide(names, held, n=10, sell_rank=20):
    """names: the cheap companies, strongest first. Returns (keep, sell, buy)."""
    keep = [x for x in held if x in names[:sell_rank]]
    return keep, [x for x in held if x not in keep], [x for x in names if x not in held][:max(0, n - len(keep))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--held", default="", help="names as written in Börsdata, separated by commas")
    ap.add_argument("--amount", type=float, default=0, help="SEK in the whole strategy, to size the positions")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--sell-rank", type=int, default=20)
    ap.add_argument("--cheapest", type=float, default=40, help="percent of the companies that count as cheap")
    ap.add_argument("--min-value", type=float, default=2000, help="lowest market value, MSEK")
    ap.add_argument("--min-msek", type=float, default=5, help="lowest trading per day, MSEK")
    ap.add_argument("--dividend-only", action="store_true", help="leave out buybacks and new shares, as Börslabbet does")
    ap.add_argument("--exclude", default="", help="companies to leave out, for example financials")
    ap.add_argument("--rank", choices=("residual", "gain"), default="residual")
    a = ap.parse_args()
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    d, held, out = read_export(a.export), split(a.held), split(a.exclude)
    if set(held + out) - set(d["name"]):
        raise SystemExit(f"Not in the export: {sorted(set(held + out) - set(d['name']))}. Use Börsdata's spelling.")
    u = universe(d[~d["name"].isin(out)], a.min_value, a.min_msek)
    score, odd = None, {}
    if a.rank == "residual":
        sys.path.append(str(Path(__file__).parent.parent / "momentum"))
        import monthly
        import residual
        pool = residual.enough(d, a.min_msek)
        if len(pool) < 80:
            raise SystemExit(f"Only {len(pool)} shares trade enough. Residual momentum needs an export with the weak and expensive shares too.")
        known = pd.read_csv(monthly.TICKERS, dtype=str).set_index("id")["ticker"].to_dict()
        found, _ = residual.prices(pool, known)
        pd.DataFrame(sorted(known.items(), key=lambda x: int(x[0])), columns=["id", "ticker"]).to_csv(monthly.TICKERS, index=False)
        score, odd = residual.scores(found)
    s = rank(u, a.cheapest / 100, not a.dividend_only, score)
    keep, sell, buy = decide(list(s["name"]), held, a.n, a.sell_rank)
    s["do"] = ["BUY" if x in buy else "keep" if x in keep else "" for x in s["name"]]
    lost = lambda r: [k for k in ("pe", "ev", "pfcf") if getattr(r, k) < 0]
    label = {"pe": "loss", "ev": "negative EV/EBITDA", "pfcf": "negative cash flow"}
    s["note"] = [", ".join([label[k] for k in lost(r)] + ([f"{r.issued:.0f}% new shares"] if r.issued > 5 else [])
                           + ([f"F-Score {r.f:.0f}"] if r.f < 4 else []) + ([odd[r.name]] if r.name in odd else [])) for r in s.itertuples()]
    own = score is not None
    show = s[["name", "cheap", "momentum", *(["gain"] if own else []), "pe", "pb", "ps", "ev", "pfcf", "dividend", "issued", "value", "do", "note"]].round(
        {"cheap": 0, "momentum": 2 if own else 0, "gain": 0})
    show.columns = ["company", "cheap", *(["strength", "gain %"] if own else ["momentum %"]), "P/E", "P/B", "P/S", "EV/EBITDA", "P/FCF", "div %", "new shares %", "MSEK", "do", "note"]
    show.index += 1
    print(f"{len(d)} rows, {len(u)} companies pass size and trading, the {a.cheapest:g}% cheapest are {int(np.ceil(len(u) * a.cheapest / 100))}\n")
    print(show.to_string(na_rep="-"))
    print("\nSell:", ", ".join(sell) or "nothing")
    print("Keep:", ", ".join(keep) or "nothing")
    print("Buy: ", ", ".join(buy) or "nothing")
    cheap = rank(u, a.cheapest / 100, not a.dividend_only)["name"]
    gone = [x for x in cheap if x not in set(s["name"])]
    if gone:
        print("\nCheap, but without enough price history on Yahoo:", ", ".join(gone), "\nWARNING: check any of these that you own by hand." if set(gone) & set(held) else "")
    if a.amount:
        print(f"About {a.amount / a.n:.0f} SEK each")


if __name__ == "__main__":
    main()
