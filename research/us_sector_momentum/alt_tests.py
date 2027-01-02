"""Battery of published sector strategies on 49 and 12 French industries. Usage: alt_tests.py <49|12> <A-D>"""
from alt_engine import *
K, g = sys.argv[1], sys.argv[2]
R = french(f'{K}_Industry_Portfolios_Daily.csv').loc['1926':]; N = R.shape[1]; n = 8 if K == '49' else 3
valid = R.notna().astype(float); ew = valid.div(valid.sum(axis=1), axis=0); M = mkt_trend(R).astype(float); O = own_trend(R).astype(float)
S = mom(R); iv = lambda W: (W/vol(R)).div((W/vol(R)).sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
p = f'{K}: '
if g == 'A':
    show('US market', MKT); show(p+'equal weight', every(R, ew)); W = top(S, n); show(p+f'A1 12-1 momentum top{n}', every(R, W))
    show(p+'A2  + market 10m trend filter', every(R, W.mul(M, axis=0))); show(p+'A3  + own absolute momentum', every(R, W*(mom(R, 252, 0).gt(RF.reindex(R.index).rolling(252).sum(), axis=0))))
if g == 'B':
    show(p+'B1 residual 12-1 momentum', every(R, top(residual(R), n))); show(p+'B2  + market trend filter', every(R, top(residual(R), n).mul(M, axis=0)))
    show(p+'B3 Novy-Marx 12-7 momentum', every(R, top(mom(R, 252, 126), n))); C = sum(mom(R, l, 0).rank(axis=1, pct=True) for l in (63, 126, 189, 252)); show(p+'B4 3/6/9/12m composite', every(R, top(C, n)))
if g == 'C':
    show(p+'C1 own 10m trend, equal slots, rest cash', every(R, ew*O)); W = iv(valid)*O; show(p+'C2 own 10m trend, inverse vol slots', every(R, W))
    W = top(S, n)*O; show(p+'C3 top momentum + own trend', every(R, W)); W = top(S, 2*n)*O; show(p+f'C4 top{2*n} momentum + own trend', every(R, W))
    b = every(R, top(S, n)); rv = b.r.rolling(126).std()*252**.5; lev = (.15/rv).clip(upper=1); show(p+'C5 momentum, 15% vol cap, no leverage', every(R, top(S, n).mul(lev, axis=0)))
if g == 'D':
    H = channel(R); s14 = R.rolling(14).std(); tgt = (.015/valid.sum(axis=1)).values[:, None]/s14
    for cap in (2, 1):
        W = (H*tgt).fillna(0); z = W.sum(axis=1); W = W.mul((cap/z).clip(upper=1), axis=0)
        show(p+f'D1 channel trend, daily, max {cap*100}%', sim(R, W)); 
        if cap == 1: show(p+'D2  same, traded weekly', every(R, W, hold=5, offs=(0, 2, 4)))
    show(p+'D3 channel trend, equal slots, weekly', every(R, ew*H, hold=5, offs=(0, 2, 4)))
