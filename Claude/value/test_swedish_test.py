"""python test_swedish_test.py    (needs the cache)"""
import numpy as np
import pandas as pd

import swedish_test as s
import trending_value as tv

close, total, volume, y, info = s.load()
msek = (close * volume).rolling(50, min_periods=30).median() / 1e6
ends = [k for k in np.flatnonzero(close.index.month[:-1] != close.index.month[1:]) if close.index[k] >= pd.Timestamp("2023-04-01")]


def picks(day):
    t = s.table(day, close, total, msek, y, info)
    t = t[(t.value >= 2000) & (t.volume >= 5)]
    t = t.assign(company=t["name"].str.replace(r"-[A-D]\.ST", "", regex=True)).sort_values("volume").drop_duplicates("company", keep="last")
    return list(tv.rank(t.sort_values("name").reset_index(drop=True), .4)["name"][:10])


def test_accounts_in_time():
    """In April the December accounts are known, in March they are not."""
    april, march = ends[0], ends[0] - 25
    n = len(s.table(april, close, total, msek, y, info))
    assert n > 200, n
    assert (y[y.date.dt.to_period("M") <= close.index[march].to_period("M") - 4].date <= "2022-11-30").all()


def test_plain_calculation():
    """April starts, worked out from prices alone, against the engine."""
    s.countries.START, s.countries.COST = s.START, 0
    _, spread, _ = s.countries.simulate(total, picks)
    value, days = 1.0, ends[0::12] + [len(close) - 2]
    for a, b in zip(days, days[1:]):
        p = picks(a)
        value *= (total[p].iloc[b + 1] / total[p].iloc[a + 1]).mean()
    want = (value ** (261 / (len(close) - ends[0] - 1)) - 1) * 100
    assert abs(want - spread[0]) < .1, (want, spread[0])


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
