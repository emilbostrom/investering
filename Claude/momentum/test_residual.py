"""python test_residual.py"""
import numpy as np
import pandas as pd

from residual import enough, residual


def test_own_strength():
    """The market's part is removed: a share with twice the market's swings and nothing of its own scores near zero."""
    rng, n = np.random.default_rng(0), 300
    m = rng.normal(.001, .01, n)
    r = pd.DataFrame({f"S{i}": m + rng.normal(0, .01, n) for i in range(40)})
    r["double"] = 2 * m + rng.normal(0, .001, n)
    r["strong"] = m + .004 + rng.normal(0, .01, n)
    r["latest month only"] = m + np.where(np.arange(n) >= n - 21, .03, 0) + rng.normal(0, .001, n)
    r["new"] = np.where(np.arange(n) < n - 100, np.nan, r["strong"])
    s = residual((1 + r).cumprod())
    assert s.drop("new").idxmax() == "strong" and s["strong"] > 2
    assert pd.isna(s["new"])
    assert s["latest month only"] < s["strong"]
    calm = residual((1 + r[[c for c in r if c != "strong"]]).cumprod())
    assert abs(calm["double"]) < 3


def test_enough():
    d = pd.DataFrame({"name": list("ABCDE"), "volume": [1.0, 6, 7, 8, 9]})
    assert list(enough(d, 5)["name"]) == list("BCDE")
    assert list(enough(d.assign(volume=d.volume * 1e6), 5)["name"]) == list("BCDE")
    assert len(enough(d.assign(volume=np.nan), 5)) == 5


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
