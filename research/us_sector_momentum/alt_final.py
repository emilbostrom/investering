"""The robust version: several momentum signals, three filter lengths, four weekly sleeves. Arg: main|luck|boot|decades  49|12"""
from alt_engine import *
g, K = sys.argv[1], sys.argv[2]; R = french(f'{K}_Industry_Portfolios_Daily.csv').loc['1926':]; n = 8 if K == '49' else 3
def composite(R): return sum(x.rank(axis=1, pct=True) for x in (mom(R), mom(R, 189, 21), residual(R)))/3
def filt(R): return sum(mkt_trend(R, l).astype(float) for l in (150, 200, 250))/3
def buffered(S, n, hold=21, off=0, mult=2):
    """Monthly top-n, a holding stays while ranked within mult*n. NaN rows between trade days."""
    k = S.rank(axis=1, ascending=False, method='first').values; W = np.full(k.shape, np.nan); cur = np.zeros(k.shape[1], bool)
    for t in range(off, len(k), hold):
        if np.isfinite(k[t]).sum() < n: continue
        keep = np.where(cur & (k[t] <= mult*n))[0]; keep = keep[np.argsort(k[t][keep])][:n]; cur = np.zeros_like(cur); cur[keep] = True
        for i in np.argsort(np.nan_to_num(k[t], nan=1e9)):
            if cur.sum() >= n: break
            cur[i] = True
        W[t] = cur/n
    return pd.DataFrame(W, S.index, S.columns)
def robust(R, n, f=None, offs=(0, 5, 10, 15), mult=2, S=None, **k):
    S = composite(R) if S is None else S; o = []
    for a in offs:
        W = buffered(S, n, off=a, mult=mult)
        if f is not None: W = W.mul(f, axis=0)
        o.append(sim(R, W, **k))
    return sum(o)/len(o)
if __name__ == '__main__':
    S = composite(R); f = filt(R); per = (('1929','1999'),('2000','2026'),('2013','2026'))
    if g == 'main':
        show('market', MKT, per); z = (1+MKT).cumprod(); W = pd.DataFrame({'m': f}); W[np.arange(len(W)) % 5 != 0] = np.nan
        show('market + filter only', sim(MKT.reindex(R.index).fillna(0).to_frame('m'), W), per)
        for c in (.001, .0025, .004): show(f'{K} robust, always invested, {c*1e4:.0f}bp', robust(R, n, S=S, cost=c), per); show(f'{K} robust + filter, {c*1e4:.0f}bp', robust(R, n, f, S=S, cost=c), per)
    if g == 'luck':
        for nm, sg, fl in (('simple 12-1 + 210d filter', top(mom(R), n), mkt_trend(R).astype(float)), ):
            p = [perf(every(R, sg.mul(fl, axis=0), offs=(o,)), '2000', '2026') for o in range(21)]; d = pd.DataFrame(p); print(nm, 'one start day each:\n', d[['cagr','sh','dd']].describe().loc[['min','50%','max']].round(3).to_string())
        d = pd.DataFrame([perf(robust(R, n, f, S=S, offs=(o,)), '2000', '2026') for o in range(21)]); print('robust, one start day each:\n', d[['cagr','sh','dd']].describe().loc[['min','50%','max']].round(3).to_string())
    if g == 'boot':
        rng = np.random.default_rng(1)
        for nm, x in (('always invested', robust(R, n, S=S).r), ('with filter', robust(R, n, f, S=S).r)):
            for a in ('1929', '2000', '2013'):
                e = pd.DataFrame({'s': x-RF, 'm': MKT-RF}).dropna()[a:]; X = e.resample('ME').sum().values; T = len(X); out = []
                for _ in range(4000):
                    st = rng.integers(0, T, T//12+1); i = ((st[:, None]+np.arange(12)) % T).ravel()[:T]; q = X[i]; s = q.mean(0)/q.std(0)*12**.5; out.append((s[0]-s[1], (q[:,0]-q[:,1]).mean()*12))
                o = np.array(out); print(f'{K} {nm} {a}-: chance Sharpe beats market {np.mean(o[:,0]>0):.2f}, chance return beats market {np.mean(o[:,1]>0):.2f}, Sharpe diff 90% range {np.percentile(o[:,0],[5,95]).round(2)}')
    if g == 'decades':
        d = pd.DataFrame({'market': MKT, 'invested': robust(R, n, S=S).r, 'filter': robust(R, n, f, S=S).r}).dropna()['1930':]; q = (1+d).groupby((d.index.year//10)*10).agg(lambda s: s.prod()**(252/len(s))-1); print((q*100).round(1).to_string())
        y = ((1+d).groupby(d.index.year).prod()-1)['invested':] if False else (1+d).groupby(d.index.year).prod()-1; print((y.loc[2000:]*100).round(0).astype(int).T.to_string())
