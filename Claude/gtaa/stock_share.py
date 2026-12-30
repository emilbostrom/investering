"""How large should the stock part be if the stock strategies earn X% a year?   python stock_share.py    (needs sleeves.py --french once)

Real monthly history, April 1997 to October 2026: the rotation, and half momentum / half value in European shares, stretched to the 21%
volatility Börslabbet reports for its Swedish strategies together and moved to the assumed return. Weights are reset every month."""
import pandas as pd

import data

p = pd.read_parquet(data.CACHE / "sleeves.parquet").loc["1997-04-30":, ["rotation", "momentum", "value"]].dropna()
s = p[["momentum", "value"]].mean(axis=1)
s = (s - s.mean()) / s.std() * .207 / 12 ** .5
yearly = lambda r: (1 + r).prod() ** (12 / len(r)) - 1


def moved(target):
    lo, hi = -.05, .1
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if yearly(s + mid) < target else (lo, mid)
    return s + lo


if __name__ == "__main__":
    print(f"rotation {yearly(p.rotation):.1%} a year, correlation with the stock part {p.rotation.corr(s):.2f}, {len(p)} months\n")
    rows = []
    for target in (.09, .12, .15, .18, .259):
        for w in (0, .3, .4, .5, .7, 1):
            r = (1 - w) * p.rotation + w * moved(target)
            v = (1 + r).cumprod()
            rows.append({"stocks earn": f"{target:.0%}", "stock share": f"{w:.0%}", "return %": yearly(r) * 100, "volatility %": r.std() * 12 ** .5 * 100,
                         "return/volatility": r.mean() / r.std() * 12 ** .5, "worst fall %": (v / v.cummax().clip(lower=1) - 1).min() * 100, "2008 %": ((1 + r["2008"]).prod() - 1) * 100})
    d = pd.DataFrame(rows)
    for k in ("return %", "volatility %", "return/volatility", "worst fall %", "2008 %"):
        print(k, "\n", d.pivot(index="stocks earn", columns="stock share", values=k)[["0%", "30%", "40%", "50%", "70%", "100%"]].reindex(["9%", "12%", "15%", "18%", "26%"]).round(2 if "/" in k else 1).to_string(), "\n")
