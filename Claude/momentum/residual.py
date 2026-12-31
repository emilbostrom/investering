"""Residual momentum from daily Yahoo prices, used by monthly.py and ../value/trending_value.py.

A share's own strength: its daily returns over twelve months, latest month left out, minus beta times the market, divided by how much they vary.
The market is the average of all shares in the export that trade enough, so the export must hold the weak shares too."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

YEAR, SKIP, LEAST = 252, 21, 150


def residual(px):
    """px: daily prices with dividends, one column per share. Returns the score of each share, NaN with under about seven months of prices."""
    r = px.ffill(limit=5).pct_change(fill_method=None).iloc[-YEAR:]
    m = r.mean(axis=1)
    beta = r.apply(lambda s: s.cov(m) / m[s.notna()].var())
    e = r.sub(pd.DataFrame(np.outer(m, beta), r.index, r.columns)).iloc[:-SKIP]
    return (e.sum() / (e.std() * len(e) ** .5)).where(e.notna().sum() >= LEAST)


def prices(d, known):
    """d: rows of an export with id, name, m3, m6, m12. Returns (one dict per row found, names not found); fills `known` with tickers."""
    from monthly import find
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda r: find(r, known.get(r["id"])), [r for _, r in d.iterrows()]))
    rows, lost = [], []
    for (_, r), (t, px, gap) in zip(d.iterrows(), got):
        if px is None:
            lost.append(r["name"])
            continue
        known[r["id"]] = t
        rows.append({**r, "ticker": t, "gap": gap, "px": px})
    return rows, lost


def scores(rows):
    """Score per company name, and warnings about price data that need a look."""
    p = pd.DataFrame({r["name"]: r["px"]["total"] for r in rows}).sort_index()
    p = p[p.notna().mean(axis=1) > .5]
    jump = p.pct_change(fill_method=None).iloc[-YEAR:]
    odd = {k: f"{jump[k].min():.0%} on {jump[k].idxmin().date()}, a crash or a spin-off?" for k in p if jump[k].min() < -.35}
    return residual(p), odd


def enough(d, least):
    """Rows whose Börsdata volume is high enough; all rows when the export has no real volume."""
    v = d["volume"]
    return d if v.notna().mean() < .8 else d[v / (1e6 if v.median() > 1e4 else 1) >= least]
