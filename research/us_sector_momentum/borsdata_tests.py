"""Tests for the Borsdata strategy. Usage: python borsdata_tests.py <0-7>   (groups are independent, run in parallel)"""
from borsdata_backtest import *
g = sys.argv[1]
def run(n, s, b=None, **k): line(n, *backtest(s, **k), s.ew if b is None else b)
if g == '0':
    s = Setup()
    for n, b in (('Equal weight, this list',s.ew),('SPY',SPY),('IWM (small caps)',IWM),('RSP (equal-weight S&P)',RSP)): line(n, pd.DataFrame({0:b.fillna(0)})['2000':], 0, s.ew)
    log = []; M, to = backtest(s, log=log); line('YOUR RULE, 0.10% cost', M, to, s.ew); m = M.mean(axis=1)
    run('YOUR RULE, 0.40% cost', s, cost=.004); run('YOUR RULE, zero cost', s, cost=0)
    y = pd.DataFrame({'rule':m,'list EW':s.ew[m.index],'SPY':SPY[m.index]}); print(((1+y).groupby(y.index.year).prod()-1).mul(100).round(0).astype(int).T.to_string())
    x = m['2013':]-s.ew['2013':]; ym = x.groupby([x.index.year,x.index.month]).sum().sort_values(ascending=False); print('sum of monthly excess 2013-', round(ym.sum()*100), 'best 5 months', round(ym.head(5).sum()*100))
    M1, _ = backtest(s, offs=[0], log=(lg:=[])); print('last selection', lg[-1])
    print(pd.Series([i for d,c,p in log for i in c if d.year>=2013]).value_counts(normalize=True).head(12).round(3).to_dict())
if g == '1':
    for d in (1e6, 2e7, 5e7): run(f'min ${d/1e6:.0f}m traded/day', Setup(min_dv=d))
if g == '2':
    run('ordinary momentum (stock+industry)', Setup(raw_stock=True, raw_sector=True)); run('residual stock, ordinary industry', Setup(raw_sector=True))
if g == '3':
    s = Setup(); run('industries with >=3 stocks', s, minmem=3); run('industries with >=10 stocks', s, minmem=10); run('no hold buffer (strict top3/top3)', s, sec_keep=3, stk_keep=3); run('5 industries x 4 stocks', s, ns=5, nk=4, sec_keep=8, stk_keep=8)
if g == '4':
    s = Setup(); run('no industry step: top 9 stocks', s, nosector=True); run('3 best industries, all stocks', s, nk=500, stk_keep=500); run('traded every 2 weeks', s, hold=10, offs=range(0,10,2))
if g == '5':
    run('1+2+3 month', Setup(looks=(21,42,63))); run('3+6+12 month', Setup(looks=(63,126,252)))
if g == '6':
    s = Setup(only=L.t[L.cap >= 10000]); run('only companies >$10bn today', s)
    s = Setup(only=L.t[L.f >= 7]); run('only F-Score >=7 today', s); s = Setup(only=L.t[L.f <= 6]); run('only F-Score 5-6 today', s)
if g == '7': s = Setup(only=set(cols)-{'GME'}); run('without GameStop, 0.10% cost', s); run('without GameStop, 0.40% cost', s, cost=.004)
