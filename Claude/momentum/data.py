"""Load Nasdaq Nordic end-of-day data for Swedish listings into clean price panels.

Source (free): https://github.com/kapitaali/nordic-eod-stock-data
To swap in Börsdata later, write another function that returns the same `Panel`.
"""
import glob
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

CACHE = Path(__file__).parent / "cache"
MARKET_INDEX = "IX3326"  # OMX Nordic SEK PI (no Stockholm-only index in the archive)

# Spin-offs that had high turnover, so the automatic rule below misses them.
KNOWN_ACTIONS = {
    ("NCC A", "2016-06-03"), ("NCC B", "2016-06-03"),      # Bonava
    ("SCA A", "2017-06-12"), ("SCA B", "2017-06-12"),      # Essity
    ("KFAST B", "2021-06-07"), ("K2A B", "2021-10-21"), ("LOGI A", "2021-11-12"),  # splits
    ("TOBII", "2021-12-06"),                               # Tobii Dynavox
    ("DORO", "2021-12-06"),                                # Careium
    ("EMBRAC B", "2025-02-04"),                            # Asmodee
}


@dataclass
class Panel:
    price: pd.DataFrame     # date x id, corrected for splits/spin-offs, no dividends
    turnover: pd.DataFrame  # date x id, SEK per day
    meta: pd.DataFrame      # id -> symbol, company
    index: pd.Series        # market index level


def _read(path):
    d = json.load(open(path))["data"]
    c, r = d["chartData"], pd.DataFrame(d["charts"]["rows"])
    cols = [x for x in ("open", "close", "turnover") if x in r]
    out = r[cols].apply(lambda s: pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce"))
    out["date"], out["id"] = pd.to_datetime(r["dateTime"]), c["orderbookId"]
    return out, {"id": c["orderbookId"], "symbol": c["symbol"], "company": c["company"], "isin": c["isin"]}


def clean_returns(open_, close, turnover, meta):
    """Daily returns where split/spin-off gaps are replaced by the open-to-close return.

    A price gap beyond -28% / +60% on ordinary turnover (<3x the 60-day median) is a
    corporate action. Real crashes trade at many times normal turnover.
    """
    prev = close.ffill().shift()
    ret = close / prev - 1
    gap = open_ / prev - 1
    mult = turnover / turnover.rolling(60, min_periods=20).median().shift()
    action = ((gap < -0.28) | (gap > 0.60)) & (mult < 3)
    by_symbol = {s: i for i, s in meta["symbol"].items()}
    for sym, day in KNOWN_ACTIONS:
        if sym in by_symbol:
            action.loc[pd.Timestamp(day), by_symbol[sym]] = True
    return ret.mask(action, close / open_ - 1), action


def load(root=None, refresh=False) -> Panel:
    files = [CACHE / f"{n}.parquet" for n in ("price", "turnover", "meta", "index")]
    if refresh or not all(f.exists() for f in files):
        if not root:
            raise SystemExit("No cache yet: clone the data repo and pass --data <path>")
        paths = [p for d in ("sweden", "sweden-firstnorth") for p in glob.glob(f"{root}/{d}/*.json")]
        with ProcessPoolExecutor() as ex:
            res = list(ex.map(_read, paths, chunksize=8))
        long = pd.concat([r for r, _ in res])
        meta = pd.DataFrame([m for _, m in res]).set_index("id")
        meta = meta[meta["isin"].str.startswith("SE")]
        o, c, t = (long.pivot(index="date", columns="id", values=k)[meta.index] for k in ("open", "close", "turnover"))
        ret, action = clean_returns(o, c, t, meta)
        price = (1 + ret.fillna(0)).cumprod().where(c.ffill().notna())
        ix = _read(f"{root}/indexes/{MARKET_INDEX}.json")[0].set_index("date")["close"].sort_index()
        CACHE.mkdir(exist_ok=True)
        ix = ix[~ix.index.duplicated()].reindex(price.index).ffill()
        for f, df in zip(files, (price, t.fillna(0), meta, ix.to_frame("close"))):
            df.to_parquet(f)
        print(f"{len(meta)} stocks, {len(price)} days, {int(action.sum().sum())} corporate actions corrected")
    p, t, m, i = (pd.read_parquet(f) for f in files)
    return Panel(p, t, m, i["close"])
