"""Sector x stock momentum engine. Signal at close t, trade at close t+1, costs per side."""
import os; DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
import pandas as pd,numpy as np,pickle,sys
D=pickle.load(open(DATA+'d.pkl','rb')); R,A,C,V,M,sec=[D[k] for k in('R','A','C','V','M','sec')]
M=M.copy(); M['CPWR']=False
r0=A.ffill(limit=5).pct_change(fill_method=None)
for t in('HIG','WMB','MRNA'): R[t]=r0[t]
cols=[c for c in R.columns if isinstance(sec[c],str)]; R,A,C,V,M=[x[cols] for x in(R,A,C,V,M)]; sec=sec[cols]
idx=R.index; SL=sorted(sec.unique()); si=np.array([SL.index(s) for s in sec])
# lag membership 1 day
RM=R.where(M.shift(1,fill_value=False))
SR=pd.DataFrame({s:RM.loc[:,sec==s].mean(axis=1) for s in SL}); MK=RM.mean(axis=1)
SPY=D['SPY'].pct_change(fill_method=None)
elig=(M & (R.notna().rolling(252).sum()>=245)).values
n200=(D['SPY']>D['SPY'].rolling(200).mean()).values
def lsum(X,L,skip=0):
    c=np.log1p(X.fillna(0)).cumsum(); return c.shift(skip)-c.shift(L)
# residuals: 252d rolling betas to market, and to sector-minus-market (orthogonalised); uses only past data
m=MK.fillna(0)
def rb(Y,x,w=252):
    if isinstance(x,pd.Series): x=pd.DataFrame(np.repeat(x.values[:,None],Y.shape[1],1),Y.index,Y.columns)
    x=x.where(Y.notna()); mp=200
    mx,my=x.rolling(w,mp).mean(),Y.rolling(w,mp).mean()
    b=((x*Y).rolling(w,mp).mean()-mx*my)/((x*x).rolling(w,mp).mean()-mx*mx); return b.shift(1)
B=rb(R,m); E1=R-B.mul(m,axis=0)
sx=(SR.sub(SR.apply(lambda s:0)+0,axis=1)).sub(m,axis=0).fillna(0); X2=pd.DataFrame(sx.values[:,[SL.index(s) for s in sec]],idx,cols)
B2=rb(E1,X2); E2=E1-B2*X2
def rs(E,L,skip=0):
    k=E.shift(skip).rolling(L-skip,min_periods=int(.8*(L-skip))); return k.sum()/E.rolling(252,min_periods=200).std()
def rk(x): return x.where(elig).rank(axis=1,pct=True)
def srk(x): return x.rank(axis=1,pct=True)
sig={}
for n,(L,s) in {'2w':(10,0),'1m':(21,0),'3m':(63,0),'6m':(126,0),'12m':(252,0),'12-1':(252,21),'6-1':(126,21)}.items():
    sig['raw',n]=rk(lsum(R,L,s)); sig['rm',n]=rk(rs(E1,L,s)); sig['rs',n]=rk(rs(E2,L,s))
    sig['sec',n]=srk(lsum(SR,L,s))
for k in('raw','rm','rs','sec'):
    sig[k,'short']=(sig[k,'2w']+sig[k,'1m']+sig[k,'3m'])/3
    sig[k,'mid']=(sig[k,'1m']+sig[k,'3m']+sig[k,'6m'])/3
    sig[k,'long']=(sig[k,'3m']+sig[k,'6m']+sig[k,'12m'])/3
sig['raw','none']=pd.DataFrame(0.,idx,cols).where(elig)
VOL=rk(R.rolling(63,min_periods=50).std())
MA200=(A.ffill(limit=5)>A.ffill(limit=5).rolling(200,min_periods=180).mean()).values
RV=np.nan_to_num(R.values)
def bt(stock,sector,ns=3,nk=3,hold=10,cost=0.001,start='2000-01-01',regime=False,buf=0,sbuf=0,volcap=None,ma=False,offs=None,maxsec=None):
    """ns sectors x nk stocks. sector=None: top ns*nk overall. nk=None: all in sector. buf/sbuf= extra ranks allowed for holdings."""
    Sg=stock.values; Q=sector.values if sector is not None else None
    a0=idx.searchsorted(pd.Timestamp(start)); N=len(idx); offs=offs if offs is not None else range(0,hold,max(1,hold//3)); res=[];tos=[]
    for o in offs:
        w=np.zeros(len(cols)); out=np.zeros(N); to=0; cs=[]; pend=None
        for t in range(a0-1,N):
            r=w@RV[t]; out[t]=r
            if w.any(): w=w*(1+RV[t])/(1+r)
            if pend is not None:
                tr=np.abs(pend-w).sum(); out[t]-=tr*cost; to+=tr/2; w=pend; pend=None
            if (t-a0+1-o)%hold==0 or t==a0-1:
                e=elig[t]&~np.isnan(Sg[t])
                if volcap: e&=(VOL.values[t]<=volcap)
                if ma: e&=MA200[t]
                s=np.where(e,Sg[t],-9); nw=np.zeros(len(cols)); held=w>0
                if regime and not n200[t]: pend=nw; continue
                def pick(mask,k):
                    c=np.where(mask&e)[0]; c=c[np.argsort(-s[c],kind='stable')]
                    if k is None: return list(c)
                    keep=[i for i in c[:k+buf] if held[i]][:k]
                    return keep+[i for i in c if i not in keep][:k-len(keep)]
                if Q is None: p=pick(np.ones(len(cols),bool),ns*nk)
                else:
                    q=np.array([Q[t,j] if (e&(si==j)).sum()>=5 else -9 for j in range(len(SL))]); od=list(np.argsort(-q,kind='stable'))
                    kp=[j for j in od[:ns+sbuf] if j in cs][:ns]; cs=kp+[j for j in od if j not in kp][:ns-len(kp)]
                    p=[i for j in cs for i in pick(si==j,nk)]
                    if nk is None:
                        for j in cs:
                            z=[i for i in p if si[i]==j]; nw[z]=1/ns/len(z)
                        pend=nw; continue
                nw[p]=1/len(p) if p else 0; pend=nw
        res.append(out); tos.append(to/((N-a0)/252))
    return pd.Series(np.mean(res,0),idx)[start:],np.mean(tos)
from french import F
RF=F.RF.reindex(idx).ffill().fillna(0)
def st(s,a,b,bench=None):
    s=s[a:b]; e=s-RF[s.index]; q=(1+s).cumprod(); be=(MK if bench is None else bench)[s.index]; d=s-be
    X=np.c_[np.ones(len(s)),(be-RF[s.index])]; co=np.linalg.lstsq(X,e,rcond=None)[0]; u=e-X@co; al=co[0]; ta=al/(u.std()/len(s)**.5)
    return dict(cagr=q.iloc[-1]**(252/len(s))-1,vol=s.std()*252**.5,sh=e.mean()/e.std()*252**.5,dd=(q/q.cummax()-1).min(),ex=d.mean()*252,t=d.mean()/d.std()*len(d)**.5,alpha=al*252,ta=ta,beta=co[1])
def line(n,s,to):
    o=f'{n:46}'
    for a,b in(('2000','2012'),('2013','2026')):
        x=st(s,a,b); o+=f"| {x['cagr']*100:5.1f}% v{x['vol']*100:3.0f} sh{x['sh']:.2f} dd{x['dd']*100:4.0f} ex{x['ex']*100:5.1f}(t{x['t']:4.1f}) al{x['alpha']*100:5.1f}(t{x['ta']:4.1f}) b{x['beta']:.2f} "
    print(o+f'| to {to:.1f}x',flush=True)
