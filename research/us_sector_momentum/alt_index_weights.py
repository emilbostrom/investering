"""S&P 500 against the asset rotation at different weights. SEK, costs on every trade, back to the chosen weights each March.
python alt_index_weights.py DIR long|etf    DIR = a copy of Claude/gtaa with its cache built (data.py, wider.py --download, wider_etf.py)"""
import sys; G, src = sys.argv[1:3]; sys.path.insert(0, G); sys.argv = ['x']
import numpy as np, pandas as pd, wider as w
from concurrent.futures import ProcessPoolExecutor
L = pd.read_parquet(w.FILE if src == 'long' else w.data.CACHE/'wider_etf.parquet'); w.START = '1997-03-01' if src == 'long' else '2012-01-01'
MENU = w.SHARES+('Nasdaq', 'US small', 'US value'); OFFS = range(0, 20, 2); WT = [i/10 for i in range(11)]; IDX = L['USA'].ffill().pct_change(fill_method=None).fillna(0)
def rot(a):
    o, c = a; n = w.simulate(L, w.flat(w.BASE), o, cost=c)[0]; z = w.simulate(L, w.layered(MENU, max_us=2), o+10, cost=c)[0]
    d = n.index.intersection(z.index); return o, c, n[d], z[d]
def mix(parts, wt, c):
    """Parts drift apart and are put back to their weights on the first trading day of March. First purchase is charged for the index; the rotation charges its own."""
    X = np.column_stack(parts); idx = parts[0].index; wt = np.array(wt); v = wt.copy(); out = np.empty(len(X)); mar = np.r_[False, (idx.month[1:] == 3) & (idx.month[:-1] != 3)]; v0 = 1.; v[0] *= 1-c
    for t in range(len(X)):
        v = v*(1+X[t]); s = v.sum()
        if mar[t]: s -= np.abs(v-wt*s).sum()*c; v = wt*s
        out[t] = s/v0-1; v0 = s
    return pd.Series(out, idx)
def st(r):
    v = np.r_[1, (1+r).cumprod()]; m = (1+r).resample('ME').prod()-1
    return [(v[-1]**(261/len(r))-1)*100, m.std()*12**.5*100, m.mean()/m.std()*12**.5, (v/np.maximum.accumulate(v)-1).min()*100]
PER = (('1997-04', '2026'), ('1997-04', '2012'), ('2013', '2026'), ('2000-02', '2026'), ('2009-04', '2026')) if src == 'long' else (('2012-03', '2026'), ('2013', '2026'))
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(rot, [(o, c) for c in (.0025, .004) for o in OFFS]))
    for c in (.004, .0025):
        C = {x: [mix([IDX[n.index], n, z], [x, (1-x)/2, (1-x)/2], c) for o, k, n, z in R if k == c] for x in WT}
        for a, b in PER:
            print(f'\n== {src} {a}..{b}, cost {c*100:.2f}%   index%: return (range) | vol | ret/vol | worst (deepest start day)')
            for x in WT: q = np.array([st(r[a:b]) for r in C[x]]); print(f'{x*100:4.0f}  {q[:,0].mean():5.1f} ({q[:,0].min():.1f}-{q[:,0].max():.1f})  {q[:,1].mean():5.1f}  {q[:,2].mean():5.2f}  {q[:,3].mean():5.0f} ({q[:,3].min():.0f})')
        if src == 'long' and c == .004:
            A = pd.DataFrame({x: np.log(sum((1+r).resample('ME').prod() for r in C[x])/len(C[x])) for x in WT}); T = (np.exp(A.rolling(120).sum()/10)-1).dropna()*100
            print('\n10-year periods', len(T)); print(pd.DataFrame({'worst': T.min(), 'median': T.median(), 'best': T.max(), 'beats index %': T.gt(T[1.0], axis=0).mean()*100}).round(1).to_string())
            D = {x: sum(C[x])/len(C[x]) for x in WT}
            for nm, a, b in (('2000-09..2003-03', '2000-09-01', '2003-03-12'), ('2007-10..2009-03', '2007-10-09', '2009-03-09'), ('2020 crash', '2020-02-19', '2020-03-23'), ('2022', '2022-01-03', '2022-12-30')): print(nm, {int(x*100): round(((1+D[x][a:b].iloc[1:]).prod()-1)*100) for x in WT})
            print('check 100% index vs raw', round(st(IDX['1997-04':'2026'])[0], 2), 'monthly corr', round(D[1.0].add(1).resample('ME').prod().corr(D[0.0].add(1).resample('ME').prod()), 2))
