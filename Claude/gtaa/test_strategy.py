"""python test_strategy.py"""
import numpy as np
import pandas as pd

from strategy import Config, run, select, signal_days

rng = np.random.default_rng(1)
idx = pd.bdate_range("2000-01-03", periods=1500)
A = ("Sweden", "USA", "Emerging", "Gold", "Treasury 20y", "Commodities")
px = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(.0003, .012, (1500, 6)), 0)), idx, list(A))


def test_no_lookahead():
    for tr in ("none", "sma10", "positive"):
        c = Config(A, trend=tr)
        v, h, _ = run(px, c, "2001-03-01")
        cut = idx[900]
        p2 = px.copy()
        p2.loc[cut:] *= np.exp(np.cumsum(rng.normal(0, .05, (600, 6)), 0))
        v2, h2, _ = run(p2, c, "2001-03-01")
        assert np.allclose(v[:idx[899]], v2[:idx[899]])
        assert all(h[k] == h2[k] for k in h if k < cut)


def test_accounting():
    """Same result from a plain share-count simulation."""
    c = Config(A, cost=.003, trend="sma10")
    v, h, _ = run(px, c, "2001-03-01")
    cash, sh = 1.0, pd.Series(0.0, list(A))
    for d in v.index:
        if d in h:
            tot = cash + (sh * px.loc[d]).sum()
            tgt = pd.Series({a: 1 / 3 if a in h[d] else 0.0 for a in A})
            fee = (tgt - sh * px.loc[d] / tot).abs().sum() * .003
            tot *= 1 - fee
            sh, cash = tgt * tot / px.loc[d], tot * (1 - tgt.sum())
        if d != v.index[0]:
            now = cash + (sh * px.loc[d]).sum()
            if d not in h:
                assert abs(now / v[d] - 1) < 1e-9, d
    # On trade days run() reports the value before costs, so compare after the next day only.


def test_signal():
    c = Config(A)
    _, h, _ = run(px, c, "2001-03-01")
    d = signal_days(idx, 0)[20]
    r = sum(px.iloc[d] / px.iloc[d - 21 * k] - 1 for k in (3, 6, 12)) / 3
    assert idx[d].month != idx[d + 1].month
    assert set(h[idx[d + 1]]) == set(r.nlargest(3).index)


def test_rules():
    m = pd.Series({"Sweden": .5, "USA": .4, "Emerging": .3, "Gold": .2, "Treasury 20y": .1, "Commodities": 0})
    ok = pd.Series(True, m.index)
    assert select(m, ok, [], Config(A)) == ["Sweden", "USA", "Emerging"]
    assert select(m, ok, [], Config(A, max_shares=1)) == ["Sweden", "Gold", "Treasury 20y"]
    assert set(select(m, ok, ["Gold"], Config(A, sell_rank=4))) == {"Gold", "Sweden", "USA"}
    assert select(m, ok, ["Treasury 20y"], Config(A, sell_rank=4)) == ["Sweden", "USA", "Emerging"]
    ok["USA"] = False
    assert select(m, ok, [], Config(A)) == ["Sweden", "Emerging"]


def test_costs_and_gap():
    base, h, _ = run(px, Config(A, cost=.002), "2001-03-01")
    same = run(px, Config(A, cost=9, costs=tuple((a, .002) for a in A)), "2001-03-01")[0]
    assert np.allclose(base, same)
    # With a gap, a purchase earns nothing for the first days while an old holding does.
    c0, c3 = (run(px, Config(A, n=1, cost=0, gap=g), "2001-03-01")[0] for g in (0, 3))
    k = list(h1 := run(px, Config(A, n=1, cost=0), "2001-03-01")[1])
    i = next(j for j in range(1, len(k)) if h1[k[j]] != h1[k[j - 1]])
    j = px.index.get_loc(k[i])
    assert abs(c3.loc[px.index[j + 3]] / c3.loc[k[i]] - 1) < 1e-12
    assert np.allclose(c3.loc[px.index[j + 3]:px.index[j + 9]].pct_change()[1:], c0.loc[px.index[j + 3]:px.index[j + 9]].pct_change()[1:])


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
