"""3+6+12 month composite momentum: hold 10, sell when a stock leaves the top 20."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

MONTH = 21


@dataclass(frozen=True)
class Config:
    n_hold: int = 10
    sell_rank: int = 20
    min_turnover: float = 5e6   # SEK/day, 60-day median; stand-in for company size
    cost: float = 0.0035        # commission + half spread, per trade side
    lookbacks: tuple = (3, 6, 12)
    offset: int = 0             # signal this many trading days before month end
    absolute: bool = False      # Antonacci: only own stocks with positive momentum
    no_buys_downtrend: bool = False  # Clenow: no new buys when index is below its trend
    inverse_vol: bool = False   # size new positions by 1/volatility
    trend_exit: bool = False    # Faber: all cash when index is below its 10-month average
    trend_months: int = 10      # length of the index average that defines a downtrend
    trend_floor: float = 0.0    # share kept invested when trend_exit triggers (0.5 = half)
    stop: float = 0.0           # sell a stock this far below its peak since purchase (next close)
    vol_target: float = 0.0     # Barroso & Santa-Clara: scale exposure down when vol is high


class Data:
    """Panels plus the precomputed inputs every variant shares."""

    liq_floor = 5e6

    def __init__(self, panel):
        self.p = panel.price
        self.meta = panel.meta
        self.ret = self.p.pct_change(fill_method=None).fillna(0).to_numpy()
        self.dates = self.p.index
        self.liq = panel.turnover.rolling(60, min_periods=60).median()
        self.vol = self.p.pct_change(fill_method=None).rolling(60).std()
        self.index = panel.index
        self.company = panel.meta["company"].str.replace(r"\s+(ser\.?\s*)?[A-D]$", "", regex=True).reindex(self.p.columns)

    def trend(self, months):
        """True where the index is above its average of the last `months` months."""
        return (self.index > self.index.rolling(months * MONTH).mean()).to_numpy()

    def signal_days(self, offset=0):
        """Row numbers of the last trading day of each complete month (minus offset)."""
        ym = self.dates.to_period("M")
        last = np.flatnonzero(ym[:-1] != ym[1:]) - offset
        return [d for d in last if d >= 12 * MONTH]

    def scores(self, d, cfg):
        """Composite momentum for stocks passing the preconditions on day d."""
        px = self.p.iloc[d]
        s = sum(px / self.p.iloc[d - m * MONTH] - 1 for m in cfg.lookbacks) / len(cfg.lookbacks)
        liq = self.liq.iloc[d]
        s = s[(liq >= cfg.min_turnover) & s.notna()]
        # one share class per company: the most traded
        keep = liq[s.index].groupby(self.company[s.index]).idxmax()
        return s[keep.to_numpy()].sort_values(ascending=False)


def select(ranked, held, cfg, allow_buys=True):
    """Apply the buy-top-10 / sell-below-20 rule. Returns (kept, bought)."""
    if cfg.absolute:
        ranked = ranked[ranked > 0]
    top = list(ranked.index[:cfg.sell_rank])
    kept = [s for s in held if s in top]
    room = cfg.n_hold - len(kept) if allow_buys else 0
    return kept, [s for s in top if s not in kept][:room]


def run(data, cfg=Config(), score_fn=None):
    """Signal at close of day d, trade at close of d+1. Returns daily net returns, trades, holdings."""
    days, trend = data.signal_days(cfg.offset), data.trend(cfg.trend_months)
    col = {s: i for i, s in enumerate(data.p.columns)}
    peak = {}                   # price peak since purchase, relative to the current price
    w, cash = {}, 1.0           # fractions of current equity
    out, traded, log = {}, {}, []
    for k, d in enumerate(days):
        t0 = d + 1
        t1 = days[k + 1] + 1 if k + 1 < len(days) else len(data.dates) - 1
        ranked = (score_fn or data.scores)(d, cfg)
        up = bool(trend[d])
        kept, bought = select(ranked, list(w), cfg, up or not cfg.no_buys_downtrend)
        sold = [s for s in w if s not in kept]
        proceeds = sum(w.pop(s) for s in sold)
        cash += proceeds
        if bought:
            tilt = np.ones(len(bought))
            if cfg.inverse_vol:
                iv = 1 / data.vol.iloc[d][bought].clip(lower=0.005).to_numpy()
                tilt = iv / (1 / data.vol.iloc[d][ranked.index[:cfg.sell_rank]].clip(lower=0.005)).mean()
            target = tilt / cfg.n_hold
            target *= min(1.0, cash / target.sum()) if target.sum() > 0 else 0
            for s, x in zip(bought, target):
                w[s] = x
                cash -= x
        value = proceeds + sum(w[s] for s in bought)
        traded[data.dates[t0]] = value
        cost = value * cfg.cost
        names = list(w)
        idx = [col[s] for s in names]
        pos = np.array([w[s] for s in names])
        growth = np.cumprod(1 + data.ret[t0 + 1:t1 + 1][:, idx], axis=0)
        stopped = []
        if cfg.stop:
            peak = {s: peak.get(s, 1.0) for s in names}
            for j, s in enumerate(names):
                g = growth[:, j]
                high = np.maximum.accumulate(np.maximum(g, peak[s]))
                hit = np.flatnonzero(g < high * (1 - cfg.stop))
                if len(hit) and hit[0] + 1 < len(g):    # seen at one close, sold at the next
                    x = hit[0] + 1
                    growth[x:, j] = g[x] * (1 - cfg.cost)
                    stopped.append(s)
                peak[s] = high[-1] / g[-1]
        eq = (growth * pos).sum(axis=1) + cash if names else np.full(t1 - t0, cash)
        daily = eq / np.concatenate([[1.0], eq[:-1]]) - 1
        if len(daily):
            daily[0] = (1 + daily[0]) * (1 - cost) - 1
            out.update(zip(data.dates[t0 + 1:t1 + 1], daily))
            w = dict(zip(names, pos * growth[-1] / eq[-1])) if names else {}
            cash = cash / eq[-1]
            for s in stopped:
                cash += w.pop(s)
                peak.pop(s)
        log.append({"date": data.dates[d], "held": names, "bought": bought, "sold": sold,
                    "eligible": len(ranked), "uptrend": up})
    r = pd.Series(out)
    turnover = pd.Series(traded)
    return overlay(r, data, cfg, days), turnover, log


def overlay(r, data, cfg, days):
    """Scale the whole stock book down to cash (cash earns 0%)."""
    if not (cfg.trend_exit or cfg.vol_target):
        return r
    exp, trend = pd.Series(np.nan, index=r.index), data.trend(cfg.trend_months)
    for d in days:
        t = data.dates[d]
        e = 1.0
        if cfg.trend_exit and not trend[d]:
            e = cfg.trend_floor
        past = r[r.index <= t].tail(6 * MONTH)
        if cfg.vol_target and len(past) >= 60:
            e *= min(1.0, cfg.vol_target / (past.std() * np.sqrt(252)))
        if d + 2 < len(data.dates) and data.dates[d + 2] in exp.index:
            exp[data.dates[d + 2]] = e
    exp = exp.ffill().fillna(1.0)
    return exp * r - exp.diff().abs().fillna(0) * cfg.cost


def equal_weight(data, cfg=Config()):
    """Benchmark: every eligible stock, equal weight, monthly, no costs. Same survivorship bias."""
    days, out = data.signal_days(cfg.offset), {}
    col = {s: i for i, s in enumerate(data.p.columns)}
    for k, d in enumerate(days):
        t0, t1 = d + 1, (days[k + 1] + 1 if k + 1 < len(days) else len(data.dates) - 1)
        idx = [col[s] for s in data.scores(d, cfg).index]
        if not idx:
            continue
        eq = np.cumprod(1 + data.ret[t0 + 1:t1 + 1][:, idx], axis=0).mean(axis=1)
        out.update(zip(data.dates[t0 + 1:t1 + 1], eq / np.concatenate([[1.0], eq[:-1]]) - 1))
    return pd.Series(out)


def stats(r, turnover=None):
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    m = (1 + r).resample("ME").prod() - 1
    peak = np.maximum(eq.cummax(), 1.0)
    out = {"CAGR %": (eq.iloc[-1] ** (1 / yrs) - 1) * 100, "Vol %": r.std() * 252 ** .5 * 100,
           "Sharpe": r.mean() / r.std() * 252 ** .5, "MaxDD %": (eq / peak - 1).min() * 100,
           "Worst mth %": m.min() * 100}
    if turnover is not None:
        out["Turnover x/yr"] = turnover.sum() / 2 / yrs
    return out
