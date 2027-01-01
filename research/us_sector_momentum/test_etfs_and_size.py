"""SPDR sector ETFs, MTUM, and French size x momentum portfolios (no survivorship bias)."""
import os; DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
from french import *
import pickle
px=pickle.load(open(DATA+'px.pkl','rb'))
g=lambda t:px[t].a.astype(float).pct_change(fill_method=None)
X=pd.DataFrame({t:g(t) for t in['XLK','XLF','XLE','XLV','XLI','XLP','XLY','XLB','XLU','XLRE','XLC']}); spy=g('SPY'); mt=g('MTUM').dropna()
ew=X.mean(axis=1); rk=lambda x:x.rank(axis=1,pct=True)
sg={'2w+1m+3m':sum(rk(cum(X,l)) for l in(10,21,63))/3,'3+6+12m':sum(rk(cum(X,l)) for l in(63,126,252))/3,'12-1':rk(cum(X,252,21))}
print('SPDR ETFs top3, 2bp/side; ex vs EW sectors / vs SPY')
for a,b in(('2000','2012'),('2013','2026')):
    print(a,'SPY',stats(spy.loc[a:b])['cagr'].round(3),'EW',stats(ew.loc[a:b])['cagr'].round(3))
    for k,v in sg.items():
        for h in(10,21):
            z=[run(X.loc[:b],v.loc[:b].values,3,h,a,.0002,o) for o in(0,5)]; s=sum(q[0] for q in z)/2; d=stats(s,ew.loc[a:b]); d2=stats(s,spy.loc[a:b]); print(f"  {k} h{h}: cagr {d['cagr']*100:.1f} sh {d['sh']:.2f} dd {d['mdd']*100:.0f} exEW {d['ex']*100:.1f} t{d['t']:.1f} exSPY {d2['ex']*100:.1f} t{d2['t']:.1f} to {z[0][1]:.1f}")
s0=mt.index[0]; print('MTUM since',s0.date(),stats(mt,spy.loc[s0:]),'SPY',stats(spy.loc[s0:]))
def ff(f):
    L=open(S+f,encoding='latin1').read().splitlines(); i=next(k for k,l in enumerate(L) if l.startswith(',')); rows=[]
    for l in L[i+1:]:
        if not re.match(r'^\s*\d{6},',l): break
        rows.append([float(x) for x in l.split(',')])
    d=pd.DataFrame(rows).set_index(0); d.index=pd.to_datetime(d.index.astype(int).astype(str),format='%Y%m'); return d/100
import glob
for f,n in(('25_Portfolios_ME_Prior_12_2','12-2'),('25_Portfolios_ME_Prior_1_0','last month')):
    fn=[q for q in glob.glob(S+'*') if q.lower().endswith(f.lower()+'.csv')][0].split('/')[-1]; d=ff(fn)
    for a,b in(('1964','1999'),('2000','2026'),('2013','2026')):
        o=f'{n:11}{a}-{b}: '
        for z,nm in((0,'small'),(1,'2'),(2,'mid'),(3,'4'),(4,'big')):
            q=d.iloc[:,z*5:z*5+5].loc[a:b]; e=q.iloc[:,4]-q.mean(axis=1); o+=f"{nm} {e.mean()*1200:5.1f}%(t{e.mean()/e.std()*len(e)**.5:4.1f})  "
        print(o)
