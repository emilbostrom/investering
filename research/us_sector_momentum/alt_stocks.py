"""Stock version: 3 strongest sectors (signal from sector ETFs), stocks from point-in-time S&P 500 members. Arg: 0|1"""
import sys; g = sys.argv[1]
from engine import *
import alt_engine as AE, pickle
P = pickle.load(open(DATA+'etf.pkl', 'rb')); b = P['SPY']; AE.MKT = b.pct_change().fillna(0); sys.argv = ['x', 'none', '12']
import alt_final as AF
Rs = pd.DataFrame({t: P[t] for t in SL}).reindex(idx).pct_change(fill_method=None); S_ = AF.composite(Rs); f = AF.filt(Rs).values
DVr = (C*V).rolling(63, min_periods=50).mean().values; mo = sig['rs', '12-1'].values; RS = R.fillna(0)
def run(name, k, how, flt=False, cost=.001):
    o = []
    for off in (0, 5, 10, 15):
        Wk = AF.buffered(S_, 3, off=off); W = np.full((len(idx), len(cols)), np.nan); cur = np.zeros(len(cols), bool)
        for t in np.where(Wk.notna().any(axis=1))[0]:
            new = np.zeros(len(cols), bool)
            for j in np.where(Wk.values[t] > 0)[0]:
                c = np.where(elig[t] & (si == j))[0]; q = DVr[t, c] if how != 'mom' else np.nan_to_num(mo[t, c], nan=-1); c = c[np.argsort(-np.nan_to_num(q))]
                keep = [i for i in c[:2*k] if cur[i]][:k]; new[(keep+[i for i in c if i not in keep])[:k]] = True
            cur = new; w = cur/max(cur.sum(), 1); W[t] = w*(f[t] if flt else 1)
        o.append(AE.sim(RS, pd.DataFrame(W, idx, cols), cost=cost))
    AE.show(name, sum(o)/4, (('2002', '2012'), ('2013', '2026')), bench=AE.MKT)
if g == '0':
    AE.show('SPY', AE.MKT, (('2002','2012'),('2013','2026')), bench=AE.MKT); AE.show('equal weight all', MK, (('2002','2012'),('2013','2026')), bench=AE.MKT)
    for k in (3, 5, 10): run(f'top3 sectors x {k} most traded', k, 'big')
if g == '1':
    for k in (3, 5, 10): run(f'top3 sectors x {k} residual momentum', k, 'mom')
    run('top3 x 5 most traded + filter', 5, 'big', True); run('top3 x 5 most traded, 40bp', 5, 'big', cost=.004)
