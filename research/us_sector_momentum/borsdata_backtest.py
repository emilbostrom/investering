"""Backtest on the Borsdata list (own industry labels): 2+4+6 month residual momentum, monthly.

Buy the 3 best stocks in the 3 best industries. Sell a stock when its industry leaves the top 5
or the stock leaves the top 6 in its industry. Signal at close t, trade at close t+1.
NB: the list is today's list (survivors, F-Score >= 5 today), so returns are flattered by hindsight.
"""
import os, pickle, sys
import numpy as np, pandas as pd
from french import F
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', '')

L = pd.read_csv(DATA+'borsdata_list.csv', sep=';', keep_default_na=False)
L.columns = ['id','name','t','ind','cap','vol','f','p3','p6','p12']
L['t'] = L.t.str.replace('.', '-')
num = lambda s: pd.to_numeric(s.astype(str).str.replace('\xa0','').str.replace(' ','').str.replace('%','').str.replace(',','.'), errors='coerce')
for c in ('cap','vol','p3','p6','p12'): L[c] = num(L[c])
px = pickle.load(open(DATA+'bd_px.pkl','rb'))
idx = px['SPY'].index
L = L.sort_values('vol', ascending=False)
L_all = L.copy()
L = L[~L.name.duplicated() & L.t.isin(px)]          # one share class per company
cols = list(L.t); ind = L.set_index('t').ind
A, C, V = (pd.DataFrame({t: px[t][k] for t in cols}).reindex(idx) for k in ('a','c','v'))
R = A.ffill(limit=5).pct_change(fill_method=None)
bad = (R > 3) | (R < -.9)                        # data errors and post-bankruptcy ticker reuse
bad['AMC'] = False                                 # its +301% day in January 2021 was real
R = R.mask(bad)
DV = (C*V).rolling(63, min_periods=50).mean()       # split-neutral dollar volume, known at the time
HIST = R.notna().rolling(252).sum() >= 240
SPY = px['SPY'].a.pct_change(); IWM = px['IWM'].a.reindex(idx).pct_change(); RSP = px['RSP'].a.reindex(idx).pct_change()
RF = F.RF.reindex(idx).ffill().fillna(0)
IL = sorted(ind.unique()); si = np.array([IL.index(ind[t]) for t in cols])
RV = np.nan_to_num(R.values)

def beta(Y, X, w=252, mp=200):
    X = X.where(Y.notna()); mx, my = X.rolling(w,mp).mean(), Y.rolling(w,mp).mean()
    return (((X*Y).rolling(w,mp).mean()-mx*my)/((X*X).rolling(w,mp).mean()-mx*mx)).shift(1)
def score(E, looks):
    sd = E.rolling(252, min_periods=200).std()
    return [E.rolling(n, min_periods=int(.8*n)).sum()/sd for n in looks]
def wide(s, like): return pd.DataFrame(np.repeat(s.values[:,None], like.shape[1], 1), like.index, like.columns)

class Setup:
    def __init__(self, min_dv=5e6, looks=(42,84,126), raw_stock=False, raw_sector=False, only=None):
        el = (DV >= min_dv) & HIST & R.notna()
        if only is not None: el &= np.isin(cols, list(only))
        self.el = el; RM = R.where(el.shift(1, fill_value=False))
        self.ew = RM.mean(axis=1).fillna(0)
        SR = RM.T.groupby(si).mean().T.reindex(columns=range(len(IL)))
        sx = SR.sub(self.ew, axis=0)
        if raw_sector: z = [np.log1p(SR.fillna(0)).rolling(n).sum() for n in looks]
        else: z = score(SR - beta(SR, wide(self.ew, SR))*wide(self.ew, SR), looks)
        self.zs = [q.values for q in z]
        if raw_stock: z = [np.log1p(R.fillna(0)).rolling(n).sum() for n in looks]
        else:
            E = R - beta(R, wide(self.ew, R))*wide(self.ew, R)
            X = pd.DataFrame(sx.fillna(0).values[:, si], idx, cols); E = E - beta(E, X)*X
            z = score(E, looks)
        self.S = (sum(q.where(el).rank(axis=1, pct=True) for q in z)/len(looks)).values
        self.elv = el.values

def backtest(s, start='2000-01-01', hold=21, cost=.001, ns=3, nk=3, sec_keep=5, stk_keep=6, minmem=6, offs=range(0,21,3), nosector=False, log=None):
    a0 = idx.searchsorted(pd.Timestamp(start)); N = len(idx); res = []; tos = []; inv = []
    for o in offs:
        w = np.zeros(len(cols)); out = np.zeros(N); to = 0; cs = []; pend = None
        for t in range(a0-1, N):
            r = w@RV[t]; out[t] = r
            if w.any(): w = w*(1+RV[t])/(1+r)
            if pend is not None:
                tr = np.abs(pend-w).sum(); out[t] -= tr*cost; to += tr/2; w = pend; pend = None
            if (t-a0+1-o) % hold == 0 and t >= a0-1+o or t == a0-1:
                e = s.elv[t] & np.isfinite(s.S[t]); held = w > 0; sc = np.where(e, s.S[t], -9)
                if nosector:
                    c = np.argsort(-sc)[:e.sum()]; k = ns*nk; keep = [i for i in c[:2*k] if held[i]][:k]
                    p = keep+[i for i in c if i not in keep][:k-len(keep)]
                else:
                    n = np.bincount(si[e], minlength=len(IL)); ok = n >= minmem
                    q = np.zeros(len(IL))
                    for z in s.zs: q += pd.Series(np.where(ok, z[t], np.nan)).rank(pct=True).values
                    q = np.where(np.isfinite(q), q, -9); od = [j for j in np.argsort(-q, kind='stable') if q[j] > -9]
                    kp = [j for j in od[:sec_keep] if j in cs][:ns]
                    cs = kp+[j for j in od if j not in kp][:ns-len(kp)]; p = []
                    for j in cs:
                        c = np.where(e & (si == j))[0]; c = c[np.argsort(-sc[c], kind='stable')]
                        k = [i for i in c[:stk_keep] if held[i]][:nk]; p += k+[i for i in c if i not in k][:nk-len(k)]
                pend = np.zeros(len(cols)); 
                if p: pend[p] = 1/len(p)
                if log is not None: log.append((idx[t], [IL[j] for j in cs], [cols[i] for i in p]))
        res.append(out); tos.append(to/((N-a0)/252))
    M = pd.DataFrame(np.array(res).T, idx)[start:]
    return M, np.mean(tos)

def stats(s, b):
    e = s-RF[s.index]; q = (1+s).cumprod(); d = s-b[s.index]
    return q.iloc[-1]**(252/len(s))-1, s.std()*252**.5, e.mean()/e.std()*252**.5, (q/q.cummax()-1).min(), d.mean()*252, d.mean()/max(d.std(),1e-12)*len(d)**.5
def line(name, M, to, bench, periods=(('2000','2012'),('2013','2026'))):
    o = f'{name:52}'
    for a, b in periods:
        X = M[a:b]; s = X.mean(axis=1); c, v, sh, dd, ex, t = stats(s, bench)
        each = (1+X).prod()**(252/len(X))-1
        o += f'| {c*100:5.1f}% [{each.min()*100:5.1f},{each.max()*100:5.1f}] v{v*100:3.0f} sh{sh:5.2f} dd{dd*100:4.0f} vsEW{ex*100:6.1f} (t{t:4.1f}) '
    print(o+f'| to {to:.1f}x', flush=True)
