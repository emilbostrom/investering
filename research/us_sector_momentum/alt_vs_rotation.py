"""The user's asset rotation (Claude/gtaa on branch claude/magical-planck-oboy32) against US sector momentum. SEK, same dates and costs.
python alt_vs_rotation.py DIR    DIR = a copy of Claude/gtaa with its cache built (data.py, wider.py --download)"""
import sys; G = sys.argv[1]; sys.path.insert(0, G); sys.argv = ['x', 'none']
import importlib.util, pickle, numpy as np, pandas as pd
import wider as w                                    # from the rotation's folder
from alt_sector_variants import E, AF, SIG, SPDR, DATA
L = pd.read_parquet(w.FILE); usd = L['USA']/w.data.yahoo('VFINX').reindex(L.index).ffill()
P = pickle.load(open(DATA+'etf.pkl', 'rb')); m = P['SPY'].pct_change().fillna(0); E.MKT = m
A = pd.DataFrame({t: P[t] for t in SPDR}).reindex(m.index); R = A.ffill(limit=3).pct_change(fill_method=None).where(A.notna()); S = SIG['9+12m, skip last month'](R); F = AF.filt(R)
w.START = '1999-11-01'; OFFS = range(0, 20, 2)
def sek(r):                                         # daily USD returns -> SEK on the rotation's calendar
    return ((1+r).cumprod().reindex(L.index, method='ffill')*usd).pct_change().fillna(0)
MENU = w.SHARES+('Nasdaq', 'US small', 'US value'); MENU0 = w.SHARES+('US small', 'US value')
def curves(c):
    rot = {}; n = {}
    for o in range(0, 30, 2):
        n[o] = w.simulate(L, w.flat(w.BASE), o, cost=c)[0]; 
    for o in range(0, 30, 2): rot[o] = [w.simulate(L, w.layered(M_, max_us=2), o, cost=c)[0] for M_ in (MENU, MENU0)]
    out = {'S&P 500': [sek(m)]}
    out['Rotation, first half rule'] = [n[o] for o in OFFS]
    out['Rotation, both halves'] = [(n[o]+rot[o+10][0])/2 for o in OFFS]      # second half ten trading days later
    out['Rotation, both halves, no Nasdaq'] = [(n[o]+rot[o+10][1])/2 for o in OFFS]
    out['Hold the same 7 equally'] = [w.simulate(L, lambda mm, h: {a: 1/mm[list(w.BASE)].notna().sum() for a in w.BASE if pd.notna(mm[a])}, o, cost=c)[0] for o in OFFS]
    out['Sector momentum'] = [sek(AF.robust(R, 3, S=S, cost=c, offs=(o,)).r) for o in OFFS]
    out['Sector momentum + filter'] = [sek(AF.robust(R, 3, F, S=S, cost=c, offs=(o,)).r) for o in OFFS]
    for nm, a in (('Half S&P 500, half rotation', 'S&P 500'), ('Half sectors, half rotation', 'Sector momentum')): out[nm] = [(out[a][i % len(out[a])]+x).mul(.5) for i, x in enumerate(out['Rotation, both halves'])]
    return out
def st(r):
    r = r.dropna(); v = (1+r).cumprod(); mm = v.resample('ME').last().pct_change().dropna(); return (v.iloc[-1]**(261/len(r))-1)*100, mm.std()*12**.5*100, mm.mean()/mm.std()*12**.5, (v/v.cummax()-1).min()*100
for c in (.0025, .004):
    C = curves(c)
    for a, b in (('2000-02', '2026'), ('2000-02', '2012'), ('2013', '2026')):
        print(f'\n== {a}..{b}, cost {c*100:.2f}%: return | vol | ret/vol | worst | start-day range')
        for k, v in C.items():
            q = np.array([st(x[a:b]) for x in v]); print(f'{k:36}{q[:,0].mean():6.1f} {q[:,1].mean():5.1f} {q[:,2].mean():6.2f} {q[:,3].mean():6.0f}   {q[:,0].min():.1f}-{q[:,0].max():.1f}')
X = pd.DataFrame({k: sum(x.reindex(L.index) for x in v)/len(v) for k, v in C.items()})['2000-02':].fillna(0)
print('\nCrashes in SEK, 0.4% cost (%):')
for nm, a, b in (('2000-09..2003-03', '2000-09-01', '2003-03-12'), ('2007-10..2009-03', '2007-10-09', '2009-03-09'), ('2007-10..2012-08', '2007-10-09', '2012-08-16'), ('2020-02-19..03-23', '2020-02-19', '2020-03-23'), ('2020-02-19..08-18', '2020-02-19', '2020-08-18'), ('2022', '2022-01-03', '2022-12-30')):
    print(f'{nm:20}', ((1+X[a:b].iloc[1:]).prod()-1).mul(100).round(0).astype(int).to_dict())
Y = ((1+X).groupby(X.index.year).prod()-1).mul(100).round(0).astype(int); print(Y.T.to_string())
M = np.log((1+X).resample('ME').prod()); T = (np.exp(M.rolling(120).sum()/10)-1).dropna(); hit = pd.Series([any(t-pd.DateOffset(months=119) <= pd.Timestamp('2007-12-31') and t >= pd.Timestamp('2009-03-31') for _ in [0]) for t in T.index], T.index)
for nm, g in (('10-year periods containing all of 2008', T[hit]), ('starting after', T[[t-pd.DateOffset(months=119) > pd.Timestamp('2009-03-31') for t in T.index]])):
    print(f'\n{nm}: n {len(g)}'); print(pd.DataFrame({'median %/yr': g.median()*100, 'beats S&P %': g.gt(g['S&P 500'], axis=0).mean()*100}).round(1).T.to_string())
s = np.log1p(X['2007-10-09':'2012-08-16']).sum(); k = np.log1p(X['2013':]).sum()/(len(X['2013':])/261); print('\nreplay 2007-10..2012-08 then 2013-26 pace, %/yr', ((np.exp((s+k*5.15)/10)-1)*100).round(1).to_dict())
print('monthly correlation', (np.exp(M)-1).corr().loc['Rotation, both halves', ['S&P 500', 'Sector momentum']].round(2).to_dict())
