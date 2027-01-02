"""The whole plan on Börsdata's accounts, and our copy of Börslabbet's momentum portfolio against the real one.   python -W ignore together.py"""
import io
import json
import subprocess
import sys

import numpy as np
import pandas as pd

import share_test as t

months = lambda v: pd.concat([(1 + r).resample("ME").prod() - 1 for r in v], axis=1, sort=True).mean(axis=1)


def line(m):
    m = m.dropna()
    c = (1 + m).cumprod()
    cut = lambda a, z: ((1 + m[a:z]).prod() ** (12 / len(m[a:z])) - 1) * 100
    return {"return": (c.iloc[-1] ** (12 / len(m)) - 1) * 100, "vol": m.std() * 12 ** .5 * 100, "ratio": m.mean() / m.std() * 12 ** .5, "worst fall": (c / np.maximum(c.cummax(), 1) - 1).min() * 100, **{f"{a}-{z}": cut(a, z) for a, z in t.PERIODS}}


if __name__ == "__main__":
    # the rotation's modules share names with others, so it runs by itself
    code = "import data,pandas as pd;from strategy import Config,run;from today import ASSETS;px=data.load('long');" \
           "r=pd.concat([run(px,Config(ASSETS,n=3,sell_rank=4,offset=o),'2007-06-01')[0].resample('ME').last().pct_change() for o in (0,10)],axis=1).mean(axis=1);" \
           "print(pd.DataFrame({'rotation':r,'sweden':px['Sweden'].resample('ME').last().pct_change()}).to_json())"
    x = pd.read_json(io.StringIO(subprocess.run([sys.executable, "-W", "ignore", "-c", code], cwd=t.HERE.parent / "gtaa", capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]))
    x.index = pd.to_datetime(x.index, unit="ms") if not isinstance(x.index, pd.DatetimeIndex) else x.index
    m = months([t.simulate(t.momentum, s)[0] for s in t.starts("momentum")])
    v = months([t.simulate(t.value, s, sell=20)[0] for s in t.starts("value")])
    d = pd.DataFrame({"rotation": x.rotation, "momentum": m, "value": v, "Swedish exchange": x.sweden})["2008-10":].dropna()
    w = {"rotation only": (1, 0, 0), "70 / 15 / 15 (your plan)": (.7, .15, .15), "60 / 20 / 20": (.6, .2, .2), "50 / 25 / 25": (.5, .25, .25), "70 / 30 / 0": (.7, .3, 0), "70 / 0 / 30": (.7, 0, .3), "0 / 50 / 50": (0, .5, .5)}
    rows = {"momentum": line(d.momentum), "value": line(d.value), "Swedish exchange": line(d["Swedish exchange"]), **{k: line(d[["rotation", "momentum", "value"]] @ np.array(a)) for k, a in w.items()}}
    print("from", d.index[0].date(), "to", d.index[-1].date(), "\n", pd.DataFrame(rows).T.round(2).to_string(), "\n", d.corr().round(2).to_string())

    s = json.loads((t.HERE.parent / "momentum" / "results" / "borslabbet_live.json").read_text())["portfolio"]
    real = pd.Series([b for _, b in s], pd.PeriodIndex([a[:7] for a, _ in s], freq="M"))
    real = (real.shift(-1) / real - 1).dropna()
    print("\nBörslabbet's real portfolio, 2025-26:", f"{((1 + real).prod() - 1) * 100:.0f}%")
    for how in ("gain", "residual"):
        for f in (0, 3, 4, 5, 6):
            out = []
            for o in (0, 1, 2, 3, 4):
                days = [e + o for e in t.ENDS if t.DAYS[e] >= pd.Timestamp("2024-12-28") and e + o < len(t.DAYS) - 3]
                out.append(t.simulate(lambda d: t.momentum(d, how=how, floor=1e6, cap=2000, min_f=f, trend=False), days, sell=20, cost=.0025)[0])
            q = months(out)
            q.index = q.index.to_period("M")
            print(f"copy, {how}, F-Score at least {f}: {np.mean([(1 + r).prod() - 1 for r in out]) * 100:.0f}% ({min((1 + r).prod() - 1 for r in out) * 100:.0f} to {max((1 + r).prod() - 1 for r in out) * 100:.0f}), monthly correlation {q.corr(real):.2f}")
