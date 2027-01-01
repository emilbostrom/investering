"""49 industries since 1964: which lookback and holding period works (gross)."""
from french import *
R=load('49_Industry_Portfolios_Daily.csv'); R=R.loc['1962':]
ew=R.mean(axis=1)
sig={'1w':cum(R,5),'2w':cum(R,10),'1m':cum(R,21),'3m':cum(R,63),'6m':cum(R,126),'12m':cum(R,252),'12-1':cum(R,252,21)}
rk=lambda x:x.rank(axis=1,pct=True)
sig['2w+1m+3m']=(rk(sig['2w'])+rk(sig['1m'])+rk(sig['3m']))/3
sig['1+3+6m']=(rk(sig['1m'])+rk(sig['3m'])+rk(sig['6m']))/3
sig['3+6+12m']=(rk(sig['3m'])+rk(sig['6m'])+rk(sig['12m']))/3
for a,b in [('1964','1999-12-31'),('2000','2026-12-31'),('2010','2026-12-31')]:
    print(a,b,'EW',{k:round(v,3) for k,v in stats(ew.loc[a:b]).items()})
    for k,v in sig.items():
        row=[]
        for h in (5,10,21):
            ss=[run(R.loc[:b],v.loc[:b].values,8,h,a,0,o) for o in ((0,) if h==5 else (0,5) if h==10 else (0,7,14))]
            s=sum(x[0] for x in ss)/len(ss); d=stats(s,ew.loc[a:b]); to=np.mean([x[1] for x in ss])
            be=d['ex']/(2*to)*1e4
            row.append(f"h{h}: ex {d['ex']*100:5.1f}% t{d['t']:5.2f} sh {d['sh']:.2f} dd {d['mdd']*100:4.0f} to {to:4.1f}x be {be:4.0f}bp")
        print(f'{k:9}',' | '.join(row))
