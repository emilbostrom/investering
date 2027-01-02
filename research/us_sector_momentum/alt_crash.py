"""Does sector momentum beat the index when a 2008-style crash happens? Top 3, 9+12m skip last month, hold rule, 0.40% per trade."""
import sys; sys.argv = ['x', 'none']
from alt_sector_variants import *
def build(R, c=.004):
    S = SIG['9+12m, skip last month'](R); f = AF.filt(R)
    return pd.DataFrame({'mom': AF.robust(R, 3, S=S, cost=c, offs=OFF).r, 'filt': AF.robust(R, 3, f, S=S, cost=c, offs=OFF).r})
R = E.french('12_Industry_Portfolios_Daily.csv').loc['1926':]; x = build(R); x['mkt'] = E.MKT; x = x.dropna()['1928-01':]
def crash(x, pk, tr, rec):
    g = lambda a, b: ((1+x[a:b].iloc[1:]).prod()-1)*100
    d, r, z = g(pk, tr), g(tr, rec), g(pk, rec); print(f'{pk}..{tr}..{rec}: fall mkt {d.mkt:.0f} mom {d.mom:.0f} filt {d.filt:.0f} | recovery mkt {r.mkt:.0f} mom {r.mom:.0f} filt {r.filt:.0f} | whole mkt {z.mkt:.0f} mom {z.mom:.0f} filt {z.filt:.0f}')
print('12 industries: market crashes of 30%+ (peak, trough, market back at old peak)')
q = (1+x.mkt).cumprod(); pk = q.cummax(); u = q < pk; grp = (~u).cumsum()
ep = []
for k, s in (q/pk-1)[u].groupby(grp[u]):
    if s.min() <= -.30: p = q.index[q.index.get_loc(s.index[0])-1]; e = q.index[min(q.index.get_loc(s.index[-1])+1, len(q)-1)]; ep.append((p, s.idxmin())); crash(x, str(p.date()), str(s.idxmin().date()), str(e.date()))
M = (1+x).resample('ME').prod(); L = np.log(M)
def windows(name, lo, hi, a='1928'):
    o = []
    for i in range(0, len(M)-119):
        w = x.loc[M.index[i].replace(day=1):M.index[i+119]] if False else None; y = L.iloc[i:i+120]
        if y.index[0] < pd.Timestamp(a): continue
        c = y.mkt.cumsum(); dd = np.exp((c-np.maximum(c.cummax(), 0)).min())-1
        if lo <= dd < hi: o.append(np.exp(y.sum()/10)-1)
    o = pd.DataFrame(o); print(f'{name:42} n {len(o)}: median/yr mkt {o.mkt.median()*100:.1f} mom {o.mom.median()*100:.1f} filt {o.filt.median()*100:.1f} | beats mkt: mom {(o.mom>o.mkt).mean()*100:.0f}% filt {(o.filt>o.mkt).mean()*100:.0f}% | median gap mom {(o.mom-o.mkt).median()*100:.1f} filt {(o.filt-o.mkt).median()*100:.1f}')
for a in ('1928', '1960', '1990'):
    print('10-year periods starting', a+'-'); windows('with a 40%+ fall (month-end)', -1, -.4, a); windows('without (fall under 30%)', -.3, .01, a)
P = pickle.load(open(DATA+'etf.pkl', 'rb')); m = P['SPY'].pct_change().fillna(0); E.MKT = m
A = pd.DataFrame({t: P[t] for t in SPDR}).reindex(m.index); R = A.ffill(limit=3).pct_change(fill_method=None).where(A.notna()); e = build(R); e['mkt'] = m; e = e['2002':]
print('ETFs'); crash(e, '2007-10-09', '2009-03-09', '2012-08-16'); crash(e, '2020-02-19', '2020-03-23', '2020-08-18'); crash(e, '2022-01-03', '2022-10-12', '2023-12-13')
s = np.log1p(e['2007-10-09':'2012-08-16']).sum(); yrs = (pd.Timestamp('2012-08-16')-pd.Timestamp('2007-10-09')).days/365.25; cg = np.log1p(e['2013':]).sum()/(len(e['2013':])/252)
for nm, k in (('then 2013-26 returns', cg), ('then same return for all', cg*0+.09)): t = s+k*(10-yrs); print(f'scenario: 2007-12 replay ({yrs:.1f}y) {nm}: per year', ((np.exp(t/10)-1)*100).round(1).to_dict())
