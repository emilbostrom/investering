"""Robust sector momentum on real ETFs. Arg: spdr|ssga|ucits|now"""
import pickle, sys
import numpy as np, pandas as pd
import alt_engine as E
g = sys.argv.pop(1); sys.argv += ['none', '12']
from alt_download import SPDR, SSGA, UCITS, DATA
P = pickle.load(open(DATA+'etf.pkl', 'rb'))
def setup(tick, bench):
    b = P[bench]; i = b.index; r = b.pct_change(); E.MKT = r.fillna(0)
    A = pd.DataFrame({t: P[t] for t in tick}).reindex(i); return A.ffill(limit=3).pct_change(fill_method=None).where(A.notna()), E.MKT
import alt_final as AF
if g in ('spdr', 'ssga', 'ucits'):
    T, n, B, per = {'spdr': (SPDR, 3, 'SPY', (('2002','2012'),('2013','2026'),('2002','2026'))), 'ssga': (SSGA, 6, 'SPY', (('2009','2012'),('2013','2026'),('2009','2026'))),
                    'ucits': ([t for t in UCITS if t in P and t != 'CSPX.L'], 3, 'CSPX.L', (('2019','2026'),))}[g]
    R, m = setup(T, B); S = AF.composite(R); f = AF.filt(R)
    E.show(B, m, per, bench=m); E.show('equal weight '+g, E.every(R, R.notna().astype(float).div(R.notna().sum(axis=1), axis=0)), per, bench=m)
    for c in (.0005, .002, .004):
        E.show(f'{g} top{n} always invested {c*1e4:.0f}bp', AF.robust(R, n, S=S, cost=c), per, bench=m); E.show(f'{g} top{n} + filter {c*1e4:.0f}bp', AF.robust(R, n, f, S=S, cost=c), per, bench=m)
    x = pd.DataFrame({'mkt': m, 'inv': AF.robust(R, n, S=S).r, 'filt': AF.robust(R, n, f, S=S).r})[per[0][0]:]; print((((1+x).groupby(x.index.year).prod()-1)*100).round(0).astype(int).T.to_string())
if g == 'now':
    for nm, T in (('11 sectors', SPDR), ('31 State Street sectors/industries', SSGA)):
        R, m = setup(T, 'SPY'); S = AF.composite(R); print(nm, S.index[-1].date()); d = pd.DataFrame({'score': S.iloc[-1], '12-1m%': (np.exp(E.mom(R).iloc[-1])-1)*100, '1m%': ((1+R.iloc[-21:]).prod()-1)*100}).sort_values('score', ascending=False); print(d.head(10).round(2).to_string())
    p = (1+m).cumprod(); print('SPY vs averages', {l: round((p.iloc[-1]/p.rolling(l).mean().iloc[-1]-1)*100, 1) for l in (150, 200, 250)})
