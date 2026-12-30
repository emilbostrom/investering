"""python test_monthly.py"""
import tempfile

import pandas as pd

from monthly import decide, f_score, mismatch, one_per_company, read_export

HEAD = '"Börsdata ID";"Bolagsnamn";"Volume - Snitt 50d SEK";"Börsvärde - Senaste";"F-Score - Poäng";"Kursutveck. - Utveck.  3m";"Kursutveck. - Utveck.  6m";"Kursutveck. - Utveck.  1år";"Portfölj"\n'


def export(body):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8-sig")
    f.write(HEAD + body)
    f.close()
    return read_export(f.name)


def test_read():
    d = export('"1";"A";"-Premium-";"-Premium-";"-Premium-";"-3,0%";"6,0%";"1 012,0%";\n"2";"Bö";"12,5";"1 300,0";"7";"900,0%";"900,0%";"900,0%";"1"\n')
    assert list(d["name"]) == ["Bö", "A"]
    assert abs(d.momentum[1] - (1012 + 6 - 3) / 3) < 1e-9
    assert d.volume[0] == 12.5 and d["value"][0] == 1300 and d["f"][0] == 7 and pd.isna(d.volume[1])


def shares(n=40, f=6, checks=9):
    return pd.DataFrame({"name": [f"S{i}" for i in range(1, n + 1)], "f": f, "checks": checks})


def test_rules():
    d = shares()
    assert decide(d, [], True)[2] == [f"S{i}" for i in range(1, 11)]
    keep, sell, buy, _ = decide(d, ["S30", "S31", "Gone"], True)
    assert keep == ["S30"] and sell == ["S31", "Gone"] and len(buy) == 9
    assert decide(d, ["S5"], False)[2] == []
    d.loc[0, "f"] = 3
    assert decide(d, [], True)[3] == ["S1"] and "S11" in decide(d, [], True)[2]
    assert decide(d, ["S1"], True)[0] == ["S1"]  # a low score blocks buying, it does not force a sale
    d.loc[0, "checks"] = 7
    assert "S1" in decide(d, [], True)[2]


def test_classes():
    d = pd.DataFrame({"name": ["Volvo A", "Volvo B", "SKF B"], "msek": [5, 90, 40]})
    assert sorted(one_per_company(d)["name"]) == ["SKF B", "Volvo B"]


def test_f_score():
    """Mips 2024 and 2025, worked by hand: 5 of 9."""
    d = pd.DataFrame({"NetIncome": [141, 120], "TotalAssets": [739, 1307], "OperatingCashFlow": [142, 148], "LongTermDebtAndCapitalLeaseObligation": [6, 319],
                      "CurrentAssets": [575, 432], "CurrentLiabilities": [78, 148], "OrdinarySharesNumber": [26491122.0, 26491120.0], "GrossProfit": [350, 391],
                      "OperatingRevenue": [483, 533]}, index=pd.to_datetime(["2024-12-31", "2025-12-31"]))
    assert f_score(d) == (5, 9)
    assert f_score(d.drop(columns=["GrossProfit"])) == (4, 8)
    assert f_score(d.iloc[:1]) == (0, 0)


def test_mismatch():
    px = pd.DataFrame({"close": 100.0}, index=pd.bdate_range("2025-01-01", periods=500))
    px.iloc[-1] = 150
    assert mismatch(px, {"m3": 50, "m6": 50, "m12": 50}) < 1e-9
    assert mismatch(px, {"m3": 50, "m6": 50, "m12": 0}) > .4


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
