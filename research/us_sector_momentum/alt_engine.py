"""Alternative sector/industry strategies. Signal at close t, traded at close t+1. Cash earns the T-bill rate."""
import os, re, sys
import numpy as np, pandas as pd
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', '')

def french(f):
    L = open(DATA+f, encoding='latin1').read().splitlines()
    i = next(k for k, l in enumerate(L) if l.startswith(',')); rows = []
    for l in L[i+1:]:
        if not re.match(r'^\s*\d{8},', l): break
        rows.append(l.split(','))
    d = pd.DataFrame(rows, columns=['d']+[c.strip() for c in L[i].split(',')[1:]]).set_index('d').astype(float)
    d.index = pd.to_datetime(d.index.str.strip()); return d.replace([-99.99, -999], np.nan)/100
FF = french('F-F_Research_Data_Factors_daily.csv'); MKT = FF['Mkt-RF']+FF.RF; RF = FF.RF

def sim(R, W, cost=.001, rf=None, borrow=.015, lag=1):
    """W: target weights decided at close t (NaN row = no trade). Executed at close t+1, then drifts."""
    X = np.nan_to_num(R.values); T = W.values; n, k = X.shape; w = np.zeros(k); out = np.zeros(n); tv = np.zeros(n); ex = np.zeros(n)
    rf = RF.reindex(R.index).ffill().fillna(0).values if rf is None else rf
    act = ~np.isnan(T).all(axis=1)
    for t in range(n):
        g = w.sum(); c = 1-g; r = w@X[t]+c*rf[t]-(max(-c, 0)*borrow/252); out[t] = r; ex[t] = g
        if g > 0: w = w*(1+X[t])/(1+r)
        if t >= max(lag, 1) and act[t-lag]:
            z = np.nan_to_num(T[t-lag]); d = np.abs(z-w).sum(); out[t] -= d*cost; tv[t] = d/2; w = z
    return pd.DataFrame({'r': out, 'tv': tv, 'ex': ex}, R.index)

def every(R, W, hold=21, offs=(0, 7, 14), **k):
    """Average of staggered start days."""
    n = len(R); o = []
    for f in offs:
        Z = W.copy(); Z.iloc[np.arange(n) % hold != f] = np.nan; o.append(sim(R, Z, **k))
    return sum(o)/len(o)

idxp = lambda R: (1+R.fillna(0)).cumprod().where(R.notna())
def mom(R, L=252, skip=21):
    c = np.log1p(R.fillna(0)).cumsum(); ok = R.notna().rolling(L).sum() >= .95*L
    return (c.shift(skip)-c.shift(L)).where(ok & R.notna())
def top(S, n, buf=0):
    """Top-n equal weight. (buffer handled in top_buf)"""
    k = S.rank(axis=1, ascending=False, method='first'); return (k <= n).astype(float)/n
def mkt_trend(R, L=210):
    p = (1+MKT.reindex(R.index).fillna(0)).cumprod(); return p > p.rolling(L).mean()
def own_trend(R, L=210):
    p = idxp(R); return p > p.rolling(L, min_periods=int(.95*L)).mean()
def residual(R, L=252, skip=21, w=756):
    m = MKT.reindex(R.index).fillna(0); Y = R
    M = pd.DataFrame(np.repeat(m.values[:, None], R.shape[1], 1), R.index, R.columns).where(R.notna()); mp = w//2
    mx, my = M.rolling(w, mp).mean(), Y.rolling(w, mp).mean()
    b = ((M*Y).rolling(w, mp).mean()-mx*my)/((M*M).rolling(w, mp).mean()-mx*mx); E = Y-b.shift(1)*M
    return E.shift(skip).rolling(L-skip, min_periods=int(.9*(L-skip))).sum()/E.rolling(w, mp).std()
def vol(R, n=63): return R.rolling(n, min_periods=int(.8*n)).std()

def channel(R, up=20, dn=40, km=2*1.4):
    """Zarattini & Antonacci style: breakout above Donchian/Keltner, trailing stop that never falls. Returns in/out state."""
    P = idxp(R); d = P.diff().abs()
    U = np.minimum(P.rolling(up).max(), P.ewm(span=up, adjust=False).mean()+km*d.rolling(up).mean()).shift(1).values
    D = np.maximum(P.rolling(dn).min(), P.ewm(span=dn, adjust=False).mean()-km*d.rolling(dn).mean()).shift(1).values
    p = P.values; S = np.zeros_like(p); st = np.full(p.shape[1], np.nan); on = np.zeros(p.shape[1], bool)
    for t in range(1, len(p)):
        st = np.where(on, np.fmax(st, D[t]), np.nan); out = on & ((p[t] <= st) | np.isnan(p[t])); on &= ~out
        new = ~on & ~out & (p[t] >= U[t]); on |= new; st = np.where(new, D[t], st); S[t] = on
    return pd.DataFrame(S, R.index, R.columns)

def perf(x, a, b, bench=None):
    s = x.r[a:b] if isinstance(x, pd.DataFrame) else x[a:b]; rf = RF.reindex(s.index).ffill().fillna(0); e = s-rf
    m = (MKT if bench is None else bench).reindex(s.index).fillna(0)-rf; q = (1+s).cumprod(); Y = len(s)/252
    X = np.c_[np.ones(len(s)), m]; co = np.linalg.lstsq(X, e, rcond=None)[0]; u = e-X@co; se = np.sqrt(np.linalg.inv(X.T@X)[0, 0]*(u@u)/(len(s)-2))
    return dict(cagr=q.iloc[-1]**(1/Y)-1, vol=s.std()*252**.5, sh=e.mean()/e.std()*252**.5, dd=(q/q.cummax()-1).min(), al=co[0]*252, ta=co[0]/se, beta=co[1],
                to=x.tv[a:b].sum()/Y if isinstance(x, pd.DataFrame) else 0, ex=x.ex[a:b].mean() if isinstance(x, pd.DataFrame) else 1)
def show(name, x, per=(('1927', '1999'), ('2000', '2026'), ('2013', '2026')), bench=None):
    o = f'{name:44}'
    for a, b in per:
        p = perf(x, a, b, bench); o += f"| {p['cagr']*100:5.1f}% v{p['vol']*100:3.0f} sh{p['sh']:5.2f} dd{p['dd']*100:4.0f} al{p['al']*100:5.1f}(t{p['ta']:4.1f}) "
    print(o+f"| to{p['to']:5.1f} ex{p['ex']:.2f}", flush=True)
