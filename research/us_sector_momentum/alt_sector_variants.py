"""Top 2 / top 3 sectors with 9+12 month (skip last month) and 3+6+12 month momentum on real ETFs. Arg: spdr|ucits|faber|now"""
import sys; g = sys.argv[1]; sys.argv = ['x', 'none', '12']
import pickle, numpy as np, pandas as pd
import alt_engine as E, alt_final as AF
from alt_download import SPDR, UCITS, DATA
rk = lambda x: x.rank(axis=1, pct=True)
SIG = {'9+12m, skip last month': lambda R: (rk(E.mom(R, 189, 21))+rk(E.mom(R, 252, 21)))/2, '3+6+12m': lambda R: sum(rk(E.mom(R, l, 0)) for l in (63, 126, 252))/3}
OFF = range(0, 21, 3)
def row(name, x, a, b, m, each=None):
    p = E.perf(x, a, b, m); c = '' if each is None else f"start-day range {min(each)*100:.1f}-{max(each)*100:.1f}%"
    print(f"{name:52}{p['cagr']*100:6.1f}%  vol {p['vol']*100:.0f}%  Sharpe {p['sh']:.2f}  worst {p['dd']*100:.0f}%  turnover {p['to']:.1f}x  alpha t {p['ta']:.1f}  {c}", flush=True)
def variants(R, m, a, b, cost=.004, ns=(2, 3)):
    keep_ = {}
    for s, fn in SIG.items():
        S = fn(R)
        for n in ns:
            for nm, mult in ((f'keep while in top {2*n}', 2), ('strict', 1)):
                xs = [AF.robust(R, n, S=S, cost=cost, offs=(o,), mult=mult) for o in OFF]; x = sum(xs)/len(xs)
                row(f'top{n} {s}, {nm}', x, a, b, m, [E.perf(z, a, b, m)['cagr'] for z in xs]); keep_[f'{s[:6]} top{n} {"buf" if mult == 2 else "strict"}'] = x.r
    return pd.DataFrame(keep_)
if g == 'now':
    P = pickle.load(open(DATA+'etf.pkl', 'rb')); A = pd.DataFrame({t: P[t] for t in SPDR}).reindex(P['SPY'].index); R = A.pct_change(fill_method=None)
    print(R.index[-1].date()); print(pd.DataFrame({k: f(R).iloc[-1] for k, f in SIG.items()}).assign(**{f'{n}m%': (np.exp(E.mom(R, l, 0).iloc[-1])-1)*100 for n, l in ((3,63),(6,126),(12,252))}).sort_values('9+12m, skip last month', ascending=False).round(2).to_string())
if g in ('spdr', 'ucits'):
    P = pickle.load(open(DATA+'etf.pkl', 'rb')); B, T, a = ('SPY', SPDR, '2013') if g == 'spdr' else ('CSPX.L', [t for t in UCITS if t != 'CSPX.L'], '2019')
    m = P[B].pct_change().fillna(0); E.MKT = m; A = pd.DataFrame({t: P[t] for t in T}).reindex(m.index); R = A.ffill(limit=3).pct_change(fill_method=None).where(A.notna())
    row(B, m, a, '2026', m); row('all sectors equal weight', E.every(R, R.notna().astype(float).div(R.notna().sum(axis=1), axis=0), cost=.004), a, '2026', m)
    Y = variants(R, m, a, '2026'); Y['index'] = m; Y = Y[a:]; print(((1+Y).groupby(Y.index.year).prod()-1).mul(100).round(0).astype(int).T.to_string())
    if g == 'spdr':
        print('--- same with 0.10% cost'); variants(R, m, a, '2026', cost=.001)
if g == 'faber':
    # Faber (2010): 10 French sectors, monthly, top 1-3 on 1/3/6/9/12 months combined, no costs, sample 1928-2009
    R = E.french('10_Industry_Portfolios_Daily.csv').loc['1926':]; S = sum(rk(E.mom(R, l, 0)) for l in (21, 63, 126, 189, 252))/5; m = E.MKT
    ew = E.every(R, R.notna().astype(float).div(R.notna().sum(axis=1), axis=0), cost=0); M200 = E.mkt_trend(R).astype(float)
    for a, b in (('1928', '2009'), ('2010', '2026'), ('1990', '2009'), ('2013', '2026')):
        print(f'=== {a}-{b}'); row('US market', m, a, b, m); row('10 sectors equal weight', ew, a, b, m)
        for n in (1, 2, 3):
            for c in (0, .004):
                x = AF.robust(R, n, S=S, cost=c, offs=(0, 5, 10, 15), mult=1); row(f'Faber top{n}, cost {c*100:.1f}%', x, a, b, m)
        for c in (0, .001, .004): row(f'Faber top3, sell when out of top5, cost {c*100:.1f}%', AF.robust(R, 3, S=S, cost=c, offs=(0, 5, 10, 15), mult=5/3), a, b, m)
        x = AF.robust(R, 3, M200, S=S, cost=0, offs=(0, 5, 10, 15), mult=1); row('Faber top3 + 10-month filter, no cost', x, a, b, m)
