"""Run: python test_strategy.py"""
import numpy as np
import pandas as pd

from data import Panel, clean_returns
from strategy import Config, Data, run, select, stats


def toy(n=600, k=40, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-01", periods=n)
    ids = [f"S{i}" for i in range(k)]
    p = pd.DataFrame(np.cumprod(1 + rng.normal(0.0003, 0.02, (n, k)), 0), dates, ids)
    meta = pd.DataFrame({"symbol": ids, "company": [f"Co{i}" for i in range(k)]}, ids)
    return Panel(p, pd.DataFrame(1e8, dates, ids), meta, p.mean(axis=1))


def test_buffer():
    r = pd.Series(range(40, 0, -1), [f"S{i}" for i in range(40)], dtype=float)
    kept, bought = select(r, ["S19", "S20", "S5"], Config())
    assert kept == ["S19", "S5"] and len(bought) == 8 and "S20" not in bought and bought[0] == "S0"


def test_no_lookahead():
    """Scrambling all prices after a date must not change returns up to it."""
    a = toy(); cut = 450
    p2 = a.price.copy(); p2.iloc[cut + 1:] *= np.random.default_rng(1).uniform(.5, 2, p2.iloc[cut + 1:].shape)
    b = Panel(p2, a.turnover, a.meta, p2.mean(axis=1))
    for cfg in (Config(), Config(trend_exit=True, vol_target=.2, absolute=True, inverse_vol=True, no_buys_downtrend=True),
                Config(stop=.15)):
        ra, rb = run(Data(a), cfg)[0], run(Data(b), cfg)[0]
        d = a.price.index[cut]
        assert np.allclose(ra[:d], rb[:d])


def test_independent_accounting():
    """Re-simulate with share counts and SEK cash; must match the weight-based engine."""
    pan = toy(seed=3); D = Data(pan); cfg = Config()
    r, _, log = run(D, cfg)
    sh, cash, eq = {}, 1.0, []
    trades = {D.dates[D.dates.get_loc(l["date"]) + 1]: l for l in log}
    for t in D.dates[D.dates.get_loc(log[0]["date"]) + 1:]:
        px = pan.price.loc[t]
        if t in trades:
            l = trades[t]; E = cash + sum(n * px[s] for s, n in sh.items()); vol = 0
            for s in l["sold"]:
                v = sh.pop(s) * px[s]; cash += v; vol += v
            size = min(E / 10, cash / max(len(l["bought"]), 1))
            for s in l["bought"]:
                sh[s] = size / px[s]; cash -= size; vol += size
            scale = 1 - vol * cfg.cost / E      # engine charges cost pro rata on the book
            sh = {s: n * scale for s, n in sh.items()}; cash *= scale
        eq.append(cash + sum(n * px[s] for s, n in sh.items()))
    assert abs(eq[-1] / (1 + r).prod() - 1) < 1e-6, (eq[-1], (1 + r).prod())


def test_stop():
    pan = toy(seed=5); D = Data(pan)
    assert np.allclose(run(D, Config(stop=.99))[0], run(D, Config())[0])      # never hit = no effect
    calm, base = run(D, Config(stop=.05))[0], run(D, Config())[0]
    assert calm.std() < base.std()                                            # hit often = more cash


def test_frequency_engine_matches():
    """The rule engine in frequency.py must reproduce the main engine for the base rule."""
    import frequency as f
    D = Data(toy(seed=7)); cfg = Config(); first = 252
    f.G.update(D=D, cfg=cfg, first=first, up=D.trend(10))
    f.G["R"] = f._ranks(range(first, len(D.dates)))
    days = list(range(first + 21, len(D.dates) - 2, 21))
    D.signal_days = lambda offset=0: days
    a, b = run(D, cfg)[0], f.simulate(21, f.cliff(), 0)[0]
    i = a.index.intersection(b.index)
    assert len(i) > 250 and np.allclose(a[i], b[i], atol=2e-5), np.abs(a[i] - b[i]).max()
    f.G["R"][-40:] = 9999.0                                        # scrambled future ranks
    c = f.simulate(21, f.fade(), 0)[0]; f.G["R"] = f._ranks(range(first, len(D.dates)))
    assert np.allclose(c[:-65], f.simulate(21, f.fade(), 0)[0][:-65])


def test_split_vs_crash():
    d = pd.bdate_range("2020-01-01", periods=60); c = pd.DataFrame({"a": [100.] * 50 + [10.] * 10, "b": [100.] * 50 + [10.] * 10}, d)
    t = pd.DataFrame(1e6, d, ["a", "b"]); t.loc[d[50], "b"] = 5e7
    r, act = clean_returns(c, c, t, pd.DataFrame({"symbol": ["A", "B"]}, ["a", "b"]))
    assert abs(r.loc[d[50], "a"]) < 1e-9 and abs(r.loc[d[50], "b"] + .9) < 1e-9


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
