"""Why does sector momentum trail the index? Zero-cost returns, equal-weight handicap and technology exposure."""
import sys; sys.argv = ['x', 'none']
from alt_sector_variants import *
P = pickle.load(open(DATA+'etf.pkl', 'rb')); m = P['SPY'].pct_change().fillna(0); E.MKT = m
A = pd.DataFrame({t: P[t] for t in SPDR}).reindex(m.index); R = A.ffill(limit=3).pct_change(fill_method=None).where(A.notna())
eq = lambda R: E.every(R, R.notna().astype(float).div(R.notna().sum(axis=1), axis=0), cost=0)
c = lambda x, a, b: E.perf(x, a, b, m)['cagr']*100
for a, b in (('2002', '2012'), ('2013', '2026')):
    print(f'== {a}-{b}: SPY {c(m,a,b):.1f} | all sectors equal {c(eq(R),a,b):.1f} | equal without tech {c(eq(R.drop(columns="XLK")),a,b):.1f} | XLK {c(R.XLK.fillna(0),a,b):.1f}')
    for s, fn in SIG.items():
        S = fn(R)
        for n in (2, 3):
            for nm, mu in (('hold', 2), ('strict', 1)):
                o = [c(AF.robust(R, n, S=S, cost=k, offs=OFF, mult=mu), a, b) for k in (0, .001, .004)]
                W = pd.concat([AF.buffered(S, n, off=f, mult=mu).ffill() for f in OFF]).groupby(level=0).mean()[a:b].mean()
                print(f'top{n} {s:24}{nm:7} cost 0/0.1/0.4%: {o[0]:5.1f} {o[1]:5.1f} {o[2]:5.1f} | avg tech weight {W.XLK*100:.0f}%')
