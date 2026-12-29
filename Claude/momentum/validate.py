"""Test ideas chosen on Swedish data on markets that played no part in choosing them.

    python validate.py --nordic <kapitaali clone> --helsinki <OMXHPI dir> --europe <stocks_eu/1d dir>

Paths are only needed the first time. ROBUST was fixed before any of these markets were run.
"""
import argparse
import glob
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as b
import research as R
from data import CACHE, Panel, _read, clean_returns, load
from strategy import Config, equal_weight, run, stats

FX = {"denmark": 1.45, "finland": 10.5, "norway": 1.0}  # rough SEK value, only for the turnover filter
OFFSETS = (0, 4, 8, 12, 16, 20)
MARKETS = {"Sweden 2016-25 (ideas chosen here)": ("se", 5e6), "Denmark+Finland+Norway 2016-25": ("nordic", 2e6),
           "Helsinki 2001-23": ("helsinki", 1e6), "Europe large caps 2001-26": ("europe", 5e6)}
base = Config()
robust = Config(n_hold=15, sell_rank=30)
half = dict(trend_exit=True, trend_floor=0.5)
TESTS = {
    "Base: your rules": (base, None),
    "Hold 20, sell below 40": (replace(base, n_hold=20, sell_rank=40), None),
    "Residual momentum": (base, "residual"),
    "Smooth climbers only": (base, "smooth"),
    "No new buys in downtrend": (replace(base, no_buys_downtrend=True), None),
    "Trailing stop 15%": (replace(base, stop=.15), None),
    "Half cash in downtrend": (replace(base, **half), None),
    "All cash in downtrend": (replace(base, trend_exit=True), None),
    "20% vol target": (replace(base, vol_target=.2), None),
    "ROBUST stock picking only": (robust, "robust"),
    "ROBUST + half cash in downtrend": (replace(robust, **half), "robust"),
    "ROBUST + all cash in downtrend": (replace(robust, trend_exit=True), "robust"),
}


def _save(name, price, turnover, meta, index):
    for k, v in (("price", price), ("turnover", turnover.fillna(0)), ("meta", meta), ("index", index.to_frame("close"))):
        v.to_parquet(CACHE / f"{name}_{k}.parquet")


def _own_index(price, turnover, floor):
    r = price.pct_change(fill_method=None).where(turnover.rolling(60, min_periods=60).median() >= floor)
    return (1 + r.mean(axis=1).fillna(0)).cumprod()


def build_nordic(root):
    out = []
    for c, fx in FX.items():
        fs = [f for d in (c, c + "-firstnorth") for f in glob.glob(f"{root}/{d}/*.json")]
        for f in fs:
            try:
                r, m = _read(f)
            except (KeyError, ValueError):
                continue        # empty file
            r["turnover"] *= fx
            out.append((r, m))
    long = pd.concat([r for r, _ in out]).drop_duplicates(["id", "date"])
    meta = pd.DataFrame([m for _, m in out]).drop_duplicates("id").set_index("id")
    meta = meta[~meta.index.isin(load().meta.index)]
    o, c, t = (long.pivot(index="date", columns="id", values=k)[meta.index] for k in ("open", "close", "turnover"))
    ret, _ = clean_returns(o, c, t, meta)
    price = (1 + ret.fillna(0)).cumprod().where(c.ffill().notna())
    _save("nordic", price, t, meta, _own_index(price, t.fillna(0), 2e6))


def build_yahoo(name, files, close, fx, floor):
    c, t = {}, {}
    for f in files:
        x = pd.read_csv(f)
        x.index = pd.to_datetime(x.iloc[:, 0].str[:10])
        x = x[~x.index.duplicated()]
        s = os.path.basename(f).rsplit(".", 1)[0]
        c[s], t[s] = x[close].where(x[close] > 0), x["Close"] * x["Volume"] * fx
    c, t = pd.DataFrame(c).sort_index()["2000":], pd.DataFrame(t).sort_index()["2000":]
    c = c[c.notna().sum(axis=1) > 5]
    r = c.ffill().pct_change(fill_method=None)
    bad = (r > 3) | (r < -.9)       # data errors
    price = (1 + r.mask(bad, 0).fillna(0)).cumprod().where(c.ffill().notna())
    t = t.reindex(c.index)
    meta = pd.DataFrame({"symbol": c.columns, "company": c.columns}, index=c.columns)
    print(name, price.shape, "bad ticks removed:", int(bad.sum().sum()))
    _save(name, price, t, meta, _own_index(price, t.fillna(0), floor))


def panel(name):
    return load() if name == "se" else Panel(*(pd.read_parquet(CACHE / f"{name}_{k}.parquet") for k in ("price", "turnover", "meta")),
                                             pd.read_parquet(CACHE / f"{name}_index.parquet")["close"])


def _init(name, floor):
    R.init(panel(name)) if floor == 5e6 else _init_floor(name, floor)


def _init_floor(name, floor):
    from strategy import Data
    Data.liq_floor = floor
    R.init(panel(name))


def one(a):
    n, o, floor = a
    if n == "EW":
        return n, o, equal_weight(b._D, replace(base, offset=o, min_turnover=floor))
    cfg, kind = TESTS[n]
    return n, o, run(b._D, replace(cfg, offset=o, min_turnover=floor), R.score(kind) if kind else None)[0]


def main():
    ap = argparse.ArgumentParser()
    for k in ("nordic", "helsinki", "europe"):
        ap.add_argument("--" + k)
    a = ap.parse_args()
    if a.nordic: build_nordic(a.nordic)
    if a.helsinki: build_yahoo("helsinki", glob.glob(a.helsinki + "/*.HE.txt"), "Close", 10.5, 1e6)
    if a.europe:    # Frankfurt lines are mostly thin duplicates of foreign shares
        build_yahoo("europe", [f for f in glob.glob(a.europe + "/*.csv") if not f.endswith(".F.csv")], "Adj Close", 1, 5e6)
    # one worker per market would be uneven, so split each market's jobs over the cores in turn
    text, series = [], {}
    for m, (name, floor) in MARKETS.items():
        with ProcessPoolExecutor(initializer=_init, initargs=(name, floor)) as ex:
            res = {(n, o): r for n, o, r in ex.map(one, [(n, o, floor) for n in [*TESTS, "EW"] for o in OFFSETS])}
        start = max(r.index[0] for r in res.values())
        rows = {}
        for n in [*TESTS, "EW"]:
            x = pd.concat([res[n, o][start:] for o in OFFSETS], axis=1, sort=True).fillna(0)
            q = [stats(x.iloc[:, i]) for i in range(len(OFFSETS))]
            avg = x.mean(axis=1)
            series[m, n] = avg
            rows[n] = {"CAGR": np.mean([k["CAGR %"] for k in q]), "CAGR min": min(k["CAGR %"] for k in q), "CAGR max": max(k["CAGR %"] for k in q),
                       "Vol": np.mean([k["Vol %"] for k in q]), "Sharpe": np.mean([k["Sharpe"] for k in q]),
                       "MaxDD": np.mean([k["MaxDD %"] for k in q]), "worst DD": min(k["MaxDD %"] for k in q)}
            for w, (s, e) in {"2008": ("2007-07", "2009-03"), "2020": ("2020-02-19", "2020-03-23")}.items():
                if avg.index[0] < pd.Timestamp(s):
                    rows[n][w] = ((1 + avg[s:e]).prod() - 1) * 100
        t = pd.DataFrame(rows).T.round(2)
        t.to_csv(b.OUT / f"validate_{name}.csv")
        text.append(f"### {m}, from {start.date()}\n{t.to_string()}")
        print(text[-1], flush=True)
    pd.DataFrame(series).to_parquet(CACHE / "validate_series.parquet")
    (b.OUT / "validate.txt").write_text("\n\n".join(text) + "\n")


if __name__ == "__main__":
    main()
