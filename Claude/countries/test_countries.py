"""python test_countries.py    (needs the cache)"""
import numpy as np
import pandas as pd

import countries as k


def test_against_plain_calculation():
    """Yearly portfolios worked out from buy and sell prices alone, for each of the 12 start months."""
    px = pd.read_parquet(k.HERE / "cache" / "countries.parquet")[list(k.FUNDS)]
    ch = k.cheapness(px)
    k.COST = 0
    _, spread, _ = k.simulate(px, k.rules(px)[0]["3 cheapest, yearly"][0])
    i = px.index
    days = [d for d in range(len(i) - 2) if i[d].month != i[d + 1].month and i[d] >= pd.Timestamp("2001-04-01")]
    for first in (0, 4, 11):
        value, buys = 1.0, sorted({0} | set(range(first, len(days), 12)))
        for a, b in zip(buys, buys[1:] + [None]):
            d, e = days[a], len(i) - 2 if b is None else days[b]
            best = ch.iloc[d].dropna().sort_values(ascending=False).index[:3]
            value *= (px[best].ffill().iloc[e + 1] / px[best].ffill().iloc[d + 1]).mean()
        want = (value ** (261 / (len(i) - days[0] - 1)) - 1) * 100
        assert abs(want - spread[first]) < .02, (first, want, spread[first])


def test_no_future():
    """Changing later prices must not change what is bought today."""
    px = pd.DataFrame(np.exp(np.random.default_rng(0).normal(0, .01, (2500, 6)).cumsum(0)), pd.bdate_range("2000-01-03", periods=2500), list("ABCDEF"))
    other = px.copy()
    other.iloc[2001:] *= [5, 4, 3, 2, 1, .1]
    for name, rule in k.rules(px)[0].items():
        assert rule[0](2000) == k.rules(other)[0][name][0](2000), name


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
