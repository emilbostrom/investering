"""python test_share_test.py    (needs data/)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "momentum"))
import facts
import residual
import share_test as t


def test_same_score_as_the_live_script():
    for d in (700, 2500, 5000):
        ids = t.LIQ.columns[(t.LIQ.iloc[d] >= 5e6) & t.PX.iloc[d].notna()]
        q = residual.residual(t.PX[ids].iloc[:d + 1])
        s = t.strength(d, "residual", 5e6)
        assert (s - q[s.index]).abs().max() < .02 and s.rank().corr(q[s.index].rank()) > .999, (d, (s - q[s.index]).abs().max())


def test_plain_calculation():
    """The simulation against a slow one in shares and kronor."""
    days = t.starts("momentum")[0][100:112]
    r, log, _ = t.simulate(t.momentum, days)
    cash, own = 1.0, {}
    price = lambda x, d: t.FULL[x].iloc[d]
    for d in days:
        order, can = t.momentum(d)
        value = cash + sum(n * price(x, d + 1) for x, n in own.items())
        gone = [x for x in own if x not in order[:30]]
        moved = sum(own[x] * price(x, d + 1) for x in gone)
        cash += moved
        own = {x: n for x, n in own.items() if x not in gone}
        new = [x for x in order[:30] if x not in own and x in can][:10 - len(own)]
        each = cash / (10 - len(own)) if new else 0
        for x in new:
            own[x] = each / price(x, d + 1)
        cash -= each * len(new)
        paid = (moved + each * len(new)) * t.COST / value
        assert sorted(own) == sorted(log[t.DAYS[d]])
        cash, own = cash * (1 - paid), {x: n * (1 - paid) for x, n in own.items()}
    end = cash + sum(n * price(x, len(t.DAYS) - 1) for x, n in own.items())
    assert abs((1 + r).prod() / end - 1) < .002, ((1 + r).prod(), end)


def test_nothing_from_the_future():
    for d in (1000, 3000):
        k = facts.known(t.R, t.DAYS[d])
        assert (k.published < t.DAYS[d]).all() and (k.end < t.DAYS[d]).all()


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
