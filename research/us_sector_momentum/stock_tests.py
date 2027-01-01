"""3x3 rule and variants. Usage: python stock_tests.py horizons|design <0-3>, or costs"""
from engine import *
suite=sys.argv[1]; g=sys.argv[2] if len(sys.argv)>2 else "0"
if suite=='horizons':
    if g=='0':
        for n,s in(('EW universe',MK),('SPY',SPY),('RSP',D['RSP'].pct_change(fill_method=None).fillna(0))): line(n,s.fillna(0)['2000':],0)
        for k in('raw','rm','rs'): line(f'3x3 {k} short/short 2wk (USER RULE)',*bt(sig[k,'short'],sig['sec','short']))
        line('top3 sectors only, short',*bt(sig['raw','none'],sig['sec','short'],nk=None))
        for z in('mid','long','12-1'): line(f'top3 sectors only, {z}',*bt(sig['raw','none'],sig['sec',z],nk=None))
    if g=='1':
        for k in('raw','rm','rs'):
            for z in('short','long','12-1'): line(f'stock only top9 {k} {z}',*bt(sig[k,z],None))
    if g=='2':
        for k in('raw','rs'):
            for z in('2w','1m','3m','6m','12-1','long'): line(f'3x3 stock {k} {z} / sector short',*bt(sig[k,z],sig['sec','short']))
    if g=='3':
        for q in('1m','3m','long','12-1'):
            for k,z in(('rs','short'),('rs','12-1'),('raw','12-1')): line(f'3x3 stock {k} {z} / sector {q}',*bt(sig[k,z],sig['sec',q]))
if suite=='design':
    if g=='0':
        for n,kw in {'base: sector long x rs long, 2wk':{},'+monthly':dict(hold=21),'+buffer(stock+3,sector+2)':dict(buf=3,sbuf=2),'+monthly+buffer':dict(hold=21,buf=3,sbuf=2)}.items(): line(n,*bt(sig['rs','long'],sig['sec','long'],**kw))
    if g=='1':
        k0=dict(hold=21,buf=3,sbuf=2)
        for n,kw in {'mb +SPY200d cash':dict(regime=True),'mb +drop top20% vol':dict(volcap=.8),'mb +stock>200d':dict(ma=True),'mb 4 sectors x 5':dict(ns=4,nk=5,hold=21,buf=5,sbuf=2),}.items(): line(n,*bt(sig['rs','long'],sig['sec','long'],**{**k0,**kw}))
    if g=='2':
        for n,kw in {'stock-only top20 rs long monthly buf20':dict(ns=4,nk=5,hold=21,buf=20),'  same +SPY200d':dict(ns=4,nk=5,hold=21,buf=20,regime=True),'  same 2wk':dict(ns=4,nk=5,hold=10,buf=20)}.items(): line(n,*bt(sig['rs','long'],None,**kw))
        line('stock-only top20 rs 12-1 monthly buf20',*bt(sig['rs','12-1'],None,ns=4,nk=5,hold=21,buf=20)); line('stock-only top20 raw long monthly buf20',*bt(sig['raw','long'],None,ns=4,nk=5,hold=21,buf=20))
        line('stock-only top20 raw 12-1 monthly buf20',*bt(sig['raw','12-1'],None,ns=4,nk=5,hold=21,buf=20))
    if g=='3':
        s0,t0=bt(sig['rs','short'],sig['sec','short'],cost=0); line('USER RULE zero cost',s0,t0); s0,t0=bt(sig['rs','short'],sig['sec','short'],cost=.0005); line('USER RULE 5bp',s0,t0)
        line('USER RULE weekly',*bt(sig['rs','short'],sig['sec','short'],hold=5)); line('USER RULE +buffer',*bt(sig['rs','short'],sig['sec','short'],buf=3,sbuf=2)); line('USER RULE +SPY200d',*bt(sig['rs','short'],sig['sec','short'],regime=True))
        dv=(C*V).rolling(63,min_periods=50).mean().where(elig).rank(axis=1,ascending=False); z=sig['raw','short'].where(dv<=100); line('USER RULE raw, 100 most-traded stocks',*bt(z,sig['sec','short']))
        u,_=bt(sig['rs','short'],sig['sec','short']); y=pd.DataFrame({'rule':u,'ew':MK[u.index],'spy':SPY[u.index]}).loc['2013':]; print(((1+y).groupby(y.index.year).prod()-1).mul(100).round(1).T.to_string())
if suite=='costs':
    for c in(.0005,.004):
        line(f'USER RULE cost {c*1e4:.0f}bp/side',*bt(sig['rs','short'],sig['sec','short'],cost=c))
        line(f'monthly+buffer 3x3 long {c*1e4:.0f}bp',*bt(sig['rs','long'],sig['sec','long'],cost=c,hold=21,buf=3,sbuf=2))
    c=.004
    line('stock-only top20 rs long buf 40bp',*bt(sig['rs','long'],None,cost=c,ns=4,nk=5,hold=21,buf=20))
    a,_=bt(sig['rs','long'],sig['sec','long'],hold=21,buf=3,sbuf=2); b,_=bt(sig['rs','short'],sig['sec','short']); d=(a-b)['2000':]
    for p in(('2000','2012'),('2013','2026'),('2000','2026')): z=d[p[0]:p[1]]; print('long-monthly-buffer minus user rule',p,round(z.mean()*25200,1),'t',round(z.mean()/z.std()*len(z)**.5,2))
