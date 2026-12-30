"""python test_wider.py"""
import pandas as pd

import wider as w


def test_two_steps():
    m = pd.Series({"Gold": .5, "USA": .4, "Sweden": .3, "Property": .2, "Emerging": .1, "Commodities": 0, "Treasury 20y": -.1, "Nasdaq": .6, "US value": .35})
    menu = w.SHARES + ("Nasdaq", "US value")
    assert w.layered(menu)(m, set()) == {"Gold": 1 / 3, "Nasdaq": 1 / 3, "USA": 1 / 3}  # two thirds to shares, the two strongest of the wide menu
    assert set(w.layered(menu)(m, {"US value", "Sweden"})) == {"Gold", "US value", "Sweden"}  # ranks 3 and 4 of 5 are kept
    m[list(menu)] = -1
    assert not set(w.layered(menu)(m, {"USA"})) & {"Nasdaq", "US value"}  # no share market strong: at most none of the wide menu
    assert sum(w.layered(menu)(m, set()).values()) > .999


def test_max_us():
    m = pd.Series({"USA": .5, "Sweden": .4, "Emerging": .3, "Gold": 0, "Property": 0, "Commodities": 0, "Treasury 20y": 0, "Nasdaq": .8, "US small": .7, "US value": .6})
    menu = w.SHARES + ("Nasdaq", "US small", "US value")
    assert set(w.layered(menu)(m, set())) == {"Nasdaq", "US small", "US value"}
    assert set(w.layered(menu, max_us=2)(m, set())) == {"Nasdaq", "US small", "Sweden"}
    assert set(w.layered(menu, max_us=2)(m, {"USA", "Sweden"})) == {"USA", "Sweden", "Nasdaq"}


def test_step_one_remembers():
    m = pd.Series({"Gold": .5, "Property": .4, "Commodities": .3, "USA": .2, "Sweden": 0, "Emerging": 0, "Treasury 20y": 0})
    p = w.layered(w.SHARES)
    assert "USA" not in p(m, set())
    m["USA"] = .35  # now third, but Commodities is still in the top four and stays
    assert "USA" not in p(m, {"Gold", "Property", "Commodities"})


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
