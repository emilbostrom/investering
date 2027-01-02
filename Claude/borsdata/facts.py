"""What was known about each company on a given day: F-Score, market value and value measures, from Börsdata's reports.
python facts.py <momentum export> <value export>    compares the latest figures with Börsdata's own"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data"


def reports():
    """Every report with its F-Score, compared with the same report a year earlier. Rolling reports are used when there is one, otherwise annual accounts.
    Of about 5,000 definitions tried, this one agrees best with Börsdata's own score: the same for 89% and within one for 94% of 194 companies. Its margin is the operating margin."""
    r = pd.read_parquet(DATA / "reports.parquet")
    r = r.sort_values(["id", "type", "end"])
    r["month"] = r.end.dt.year * 12 + r.end.dt.month
    r = r.drop_duplicates(["id", "type", "month"], keep="last")
    b = r.drop(columns=["report", "currency", "guessed", "published", "end"]).copy()
    b["month"] += 12
    x = r.merge(b, on=["id", "type", "month"], how="left", suffixes=("", "_b"))
    have = lambda *c: x[list(c)].notna().all(axis=1)
    div = lambda a, b: x[a] / x[b].where(x[b] != 0)
    test = [x.profit > 0, x.cfo > 0, div("profit", "assets") > div("profit_b", "assets_b"), x.cfo > x.profit,
            div("long_debt", "assets") < div("long_debt_b", "assets_b"), div("current", "short_debt") > div("current_b", "short_debt_b"), x.shares <= x.shares_b * 1.02,
            div("ebit", "sales") > div("ebit_b", "sales_b"), div("sales", "assets") > div("sales_b", "assets_b")]
    x["f"] = sum(t.astype(int) for t in test).where(have("assets_b", "assets"))
    x["issued"] = (x.shares / x.shares_b - 1) * 100
    return x[["id", "type", "end", "published", "guessed", "shares", "issued", "f", "profit", "equity", "sales", "ebit", "fcf", "net_debt", "dividend", "assets"]]


def known(r, day, oldest=18):
    """The newest report of each company published before `day`. On a tie the rolling one wins."""
    k = r[(r.published < day) & (r.end > day - pd.DateOffset(months=oldest))]
    k = k.assign(rolling=k.type == "R12").sort_values(["id", "end", "rolling"]).groupby("id").tail(1).set_index("id")
    year = r[(r.type == "Year") & (r.published < day)].sort_values("end").groupby("id").tail(1).set_index("id")
    k["dividend"] = year.dividend.reindex(k.index)
    return k


def measures(k, close):
    """Value measures at today's price. EV/EBIT stands in for EV/EBITDA, which the reports lack."""
    cap = (close.reindex(k.index) * k.shares).where(k.shares > 0)
    return pd.DataFrame({"value": cap, "pe": cap / k.profit, "pb": cap / k.equity, "ps": cap / k.sales, "ev": (cap + k.net_debt) / k.ebit, "pfcf": cap / k.fcf,
                         "dividend": k.dividend / close.reindex(k.index) * 100, "issued": k.issued, "f": k.f}).replace([np.inf, -np.inf], np.nan)


if __name__ == "__main__":
    sys.path[:0] = [str(Path(__file__).parent.parent / x) for x in ("momentum", "value")]
    r = reports()
    p = pd.read_parquet(DATA / "prices.parquet")
    day = p.date.max()
    m = measures(known(r, day + pd.Timedelta(days=1)), p[p.date == day].set_index("id").close)
    for f in sys.argv[1:]:
        d = pd.read_csv(f, sep=";", encoding="utf-8-sig", dtype=str).set_index("Börsdata ID")
        d.index = d.index.astype(int)
        num = lambda s: pd.to_numeric(s.str.replace("%", "").str.replace("\xa0", "").str.replace(" ", "").str.replace(".", "").str.replace(",", "."), errors="coerce")
        for c, k in (("F-Score - Poäng", "f"), ("Börsvärde - Senaste", "value"), ("P/B - Senaste", "pb"), ("P/E - Senaste", "pe"), ("P/S - Senaste", "ps"), ("P/FCF - Senaste", "pfcf"),
                     ("Direktav. - Senaste", "dividend"), ("EV/EBITDA - Senaste", "ev"), ("Antal Aktier - År. tillv. 1år", "issued")):
            if c in d:
                q = pd.DataFrame({"theirs": num(d[c]), "ours": m[k]}).dropna()
                gap = (q.ours - q.theirs).abs()
                print(f"{k:9} {len(q)} companies, rank correlation {q.theirs.rank().corr(q.ours.rank()):.3f},", f"same {np.mean(gap == 0):.0%}, within one {np.mean(gap <= 1):.0%}" if k == "f" else
                      f"within 5% or 0.1: {np.mean((gap <= q.theirs.abs() * .05) | (gap <= .1)):.0%}")
