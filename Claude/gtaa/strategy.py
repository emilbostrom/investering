"""Monthly asset rotation: hold the n assets with the best average 3/6/12-month return."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

M = 21  # trading days per month
CLASS = {"Sweden": "shares", "USA": "shares", "Europe": "shares", "Japan": "shares", "Emerging": "shares", "World ex US": "shares",
         "US small": "shares", "Swedish small": "shares", "Property": "property", "Commodities": "commodities", "Gold": "gold",
         "Treasury 20y": "bonds", "Treasury 7-10y": "bonds", "Corp bonds": "bonds", "Swedish bonds": "bonds"}


@dataclass(frozen=True)
class Config:
    assets: tuple
    n: int = 3
    lookbacks: tuple = (3, 6, 12)
    trend: str = "none"        # none | sma10 (price above 10-month average) | positive (momentum above zero)
    max_shares: int = 99       # most share markets held at once
    max_bonds: int = 99
    sell_rank: int = 0         # keep a holding until it ranks below this (0 = n)
    fixed: str = ""            # an asset always held in one slot
    cost: float = 0.0025       # per side: commission, spread and currency fee
    cash: float = 0.0          # yearly interest on cash
    costs: tuple = ()          # ((asset, cost per side), ...) where it differs from `cost`
    gap: int = 0               # days new purchases wait in cash for the sale to settle
    offset: int = 0            # trading days after month end when the signal is read


def signal_days(index, offset):
    s = pd.Series(np.arange(len(index)), index)
    last = s.groupby([index.year, index.month]).max().to_numpy()[:-1] + offset
    return last[last < len(index) - 1]


def select(mom, ok, held, c):
    """Assets to hold, best first."""
    order = [a for a in mom.sort_values(ascending=False, kind="stable").index if pd.notna(mom[a])]
    rank = {a: i + 1 for i, a in enumerate(order)}
    keep = [a for a in order if a in held and rank[a] <= max(c.sell_rank, c.n)] if c.sell_rank else []
    out, count = [], {"shares": 0, "bonds": 0}
    cap = {"shares": c.max_shares, "bonds": c.max_bonds}
    for a in ([c.fixed] if c.fixed else []) + keep + order:
        k = CLASS[a]
        if a in out or len(out) == c.n or count.get(k, 0) >= cap.get(k, 99):
            continue
        out.append(a)
        if k in count:
            count[k] += 1
    # A chosen asset that fails the trend rule leaves its share of the money in cash.
    return [a for a in out if ok[a]]


def run(px, c, start=None):
    """Signal at the close of day d, trade at the close of d+1. Returns (daily value, holdings, yearly turnover)."""
    px = px[list(c.assets)]
    mom = sum(px / px.shift(M * k) - 1 for k in c.lookbacks) / len(c.lookbacks)
    if c.trend == "sma10":
        good = px > px.rolling(10 * M).mean()
    elif c.trend == "positive":
        good = mom > 0
    else:
        good = mom.notna()
    P, idx = px.ffill().to_numpy(), px.index
    days = [d for d in signal_days(idx, c.offset) if start is None or idx[d] >= pd.Timestamp(start)]
    value, w = 1.0, np.zeros(px.shape[1])
    out, log, traded = np.full(len(idx), np.nan), {}, 0.0
    out[days[0] + 1] = 1.0
    day_cash = (1 + c.cash) ** (1 / 261) - 1
    fee = np.array([dict(c.costs).get(a, c.cost) for a in px.columns])
    held = []
    for i, d in enumerate(days):
        t, end = d + 1, days[i + 1] + 1 if i + 1 < len(days) else len(idx) - 1
        held = select(mom.iloc[d], good.iloc[d], held, c)
        new = np.array([1 / c.n if a in held else 0.0 for a in px.columns])
        turn = np.abs(new - w).sum()
        value *= 1 - (np.abs(new - w) * fee).sum()
        traded += turn / 2
        log[idx[t]] = held
        seg = P[t:end + 1] / P[t]
        if c.gap and i:
            g = min(c.gap, end - t)
            late = np.ones_like(seg)
            late[g:] = P[t + g:end + 1] / P[t + g]
            part = np.divide(np.minimum(w, new), new, out=np.zeros_like(new), where=new > 0)  # already owned
            seg = seg * part + late * (1 - part)
        cash = (1 - new.sum()) * (1 + day_cash) ** np.arange(end - t + 1)
        grow = np.where(new > 0, np.nan_to_num(seg) * new, 0)
        path = grow.sum(1) + cash
        out[t + 1:end + 1] = value * path[1:]
        w, value = grow[-1] / path[-1], value * path[-1]
    v = pd.Series(out, idx).dropna()
    return v, log, traded / (len(v) / 261)


def hold(px, assets, start, cost=0.0025):
    """Equal weights in every asset, rebalanced each month, for comparison."""
    v, _, t = run(px, Config(tuple(assets), n=len(assets), cost=cost), start)
    return v


def stats(v):
    r = v.pct_change().dropna()
    y = len(r) / 261
    return {"return": (v.iloc[-1] / v.iloc[0]) ** (1 / y) - 1, "vol": r.std() * 261 ** .5, "sharpe0": r.mean() / r.std() * 261 ** .5,
            "worst fall": (v / v.cummax() - 1).min()}
