"""Is momentum + market filter a plateau or a lucky setting? All 49/12-industry settings, design vs test period. Arg: 49|12"""
from alt_engine import *
K = sys.argv[1]; R = french(f'{K}_Industry_Portfolios_Daily.csv').loc['1926':]; rows = []; ALL = {}
Ss = {'6-0': mom(R,126,0), '9-1': mom(R,189,21), '12-0': mom(R,252,0), '12-1': mom(R), '12-7': mom(R,252,126), 'resid12-1': residual(R), '3m': mom(R,63,0), '1m': mom(R,21,0)}
Ms = {0: None, 150: mkt_trend(R,150), 210: mkt_trend(R), 250: mkt_trend(R,250)}
for s, X in Ss.items():
    for n in ((5,8,12) if K == '49' else (2,3,4)):
        for m, f in Ms.items():
            W = top(X, n); W = W if f is None else W.mul(f.astype(float), axis=0); x = every(R, W, offs=(0, 10)); ALL[s, n, m] = x.r; r = dict(sig=s, n=n, filt=m)
            for nm, a, b in (('des','1927','1999'),('test','2000','2026')):
                q = perf(x, a, b); r.update({nm+k: q[k] for k in ('cagr','sh','dd','ta')})
            rows.append(r)
d = pd.DataFrame(rows); d['f'] = d.filt > 0; pd.set_option('display.width', 200)
print(K, 'medians by signal x filter\n', d.groupby(['sig','f'])[['descagr','dessh','desdd','testcagr','testsh','testdd','testta']].median().round(3).to_string())
print('filter length medians\n', d.groupby('filt')[['dessh','testsh','testcagr','testdd']].median().round(3).to_string()); print('n\n', d.groupby('n')[['dessh','testsh','testcagr','testdd']].median().round(3).to_string())
g = d[d.f]; print('filtered settings with test Sharpe > market 0.41:', (g.testsh > .41).mean().round(2), 'of', len(g), '| corr design-test Sharpe', g.dessh.corr(g.testsh).round(2))
b = g.sort_values('dessh').iloc[-1]; print('best on DESIGN period ->', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in b.items()})
# walk-forward: every January pick the setting with the best Sharpe on all earlier data, hold it for the year
A = pd.DataFrame(ALL); E = A.sub(RF.reindex(A.index), axis=0); o = []; ch = []
for y in range(1960, 2027):
    p = E[:str(y-1)]; c = (p.mean()/p.std()).idxmax(); ch.append(c); o.append(A.loc[str(y), c])
w = pd.concat(o); show('walk-forward choice', w, per=(('1960','1999'),('2000','2026'),('2013','2026'))) ; show('market', MKT, per=(('1960','1999'),('2000','2026'),('2013','2026')))
print('settings chosen since 2000:', pd.Series(ch[40:]).value_counts().to_dict())
