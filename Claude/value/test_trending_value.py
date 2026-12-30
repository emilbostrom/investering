"""python test_trending_value.py"""
import tempfile

import numpy as np
import pandas as pd

from trending_value import cheapness, decide, rank, read_export, universe

HEAD = ('"Börsdata ID";"Bolagsnamn";"Volume - Snitt 50d SEK";"Börsvärde - Senaste";"P/B - Senaste";"P/E - Senaste";"P/S - Senaste";'
        '"EV/EBITDA - Senaste";"P/FCF - Senaste";"Direktav. - Senaste";"Antal Aktier - År. tillv. 1år";"Kursutveck. - Utveck.  3m";'
        '"Kursutveck. - Utveck.  6m";"Kursutveck. - Utveck.  1år"\n')


def frame(n=10, **over):
    x = np.arange(1.0, n + 1)
    d = pd.DataFrame({"name": [f"S{i}" for i in range(1, n + 1)], "volume": 50.0, "value": 5000.0, "pb": x, "pe": x, "ps": x, "ev": x, "pfcf": x,
                      "dividend": x[::-1], "issued": 0.0, "f": np.nan, "m3": x, "m6": x, "m12": x})
    return d.assign(**over)


def test_read():
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8-sig")
    f.write(HEAD + '"1";"A";"1022";"961803";"1,0";"-28,5";"2,1";"35,1";"-32,9";;"19,8%";"-12,7%";"-26,4%";"-8,5%"\n')
    f.close()
    r = read_export(f.name).iloc[0]
    assert (r.volume, r.value, r.pe, r.issued, r.m12) == (1022, 961803, -28.5, 19.8, -8.5) and np.isnan(r.dividend)


def test_order():
    """Company 1 is cheapest on everything; losses are worse than any profit, and a big loss worse than a small one."""
    assert cheapness(frame())[0].idxmax() == 0 and cheapness(frame())[0].idxmin() == 9
    pe = cheapness(frame(4, pe=[-2.0, -50.0, 90.0, 5.0]))[1].pe
    assert list(pe.rank()) == [1, 2, 3, 4]


def test_missing():
    d = frame()
    d.loc[0, "pe"] = np.nan
    assert cheapness(d)[1].pe[0] == 50
    d.loc[0, ["pb", "ps"]] = np.nan
    assert np.isnan(cheapness(d)[0][0])  # two ratios are too few


def test_yield():
    """Buybacks help and new shares hurt, once each. An empty dividend is zero."""
    r = cheapness(frame(3, dividend=[np.nan, 2.0, 3.0], issued=[-5.0, 0.0, 4.0]))[1]["yield"]
    assert list(r.rank()) == [3, 2, 1]
    r = cheapness(frame(3, dividend=[np.nan, 2.0, 3.0], issued=[-5.0, 0.0, 4.0]), False)[1]["yield"]
    assert list(r.rank()) == [1, 2, 3]


def test_value_before_momentum():
    """The strongest share overall is not cheap, so it is never chosen."""
    assert list(rank(frame(), .3)["name"]) == ["S3", "S2", "S1"]


def test_universe():
    d = frame(4, name=["Volvo A", "Volvo B", "Small", "Thin"], volume=[5.0, 90, 50, 1], value=[9e5, 9e5, 100, 9000])
    assert list(universe(d)["name"]) == ["Volvo B"]


def test_decide():
    names = [f"S{i}" for i in range(1, 31)]
    keep, sell, buy = decide(names, ["S20", "S21", "Gone"])
    assert keep == ["S20"] and sell == ["S21", "Gone"] and buy == names[:9]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
