"""Ken French data loader + simple top-N rotation backtest for industry/sector return panels."""
import os; DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
import pandas as pd,numpy as np,io,re,itertools
S=DATA
def load(f):
    L=open(S+f,encoding='latin1').read().splitlines()
    i=next(k for k,l in enumerate(L) if l.startswith(',') )
    rows=[]
    for l in L[i+1:]:
        if not re.match(r'^\s*\d{8},',l): break
        rows.append([x.strip() for x in l.split(',')])
    d=pd.DataFrame(rows,columns=['d']+[c.strip() for c in L[i].split(',')[1:]]).set_index('d').astype(float)
    d.index=pd.to_datetime(d.index); return d.replace([-99.99,-999],np.nan)/100
F=load('F-F_Research_Data_Factors_daily.csv')
def run(R,score_fn,topn,hold,start,cost=0.0,offset=0,lag=1,regime=None):
    """weights set at close t+lag using data thru t; drifted daily; cost per $ traded"""
    X=R.values; n,k=X.shape; s0=max(offset,0)
    w=np.zeros(k); out=np.full(n,np.nan); to=0; pend=None
    for t in range(n):
        x=np.nan_to_num(X[t]); r=w@x; out[t]=r
        if w.sum()>0: w=w*(1+x); w/= (1+r) 
        if pend is not None and t>=pend[0]:
            tr=np.abs(pend[1]-w).sum(); out[t]-=tr*cost; to+=tr/2 if R.index[t]>=pd.Timestamp(start) else 0; w=pend[1]; pend=None
        if t>=300 and (t-offset)%hold==0:
            sc=score_fn[t]; ok=~np.isnan(sc)
            if ok.sum()>=topn:
                idx=np.argsort(-np.where(ok,sc,-9e9))[:topn]; nw=np.zeros(k); nw[idx]=1/topn
                pend=(t+lag,nw) 
                if lag==0:
                    tr=np.abs(nw-w).sum(); out[t]-=tr*cost; to+=tr/2; w=nw; pend=None
    s=pd.Series(out,R.index).loc[start:]; return s,to/(len(s)/252)
def stats(s,bench=None):
    rf=F.RF.reindex(s.index).fillna(0); e=s-rf; eq=(1+s).cumprod()
    d=dict(cagr=eq.iloc[-1]**(252/len(s))-1,vol=s.std()*252**.5,sh=e.mean()/e.std()*252**.5,mdd=(eq/eq.cummax()-1).min())
    if bench is not None:
        a=s-bench.reindex(s.index); d['ex']=a.mean()*252; d['t']=a.mean()/a.std()*len(a)**.5
    return d
def cum(R,L,skip=0):
    c=np.log1p(R.fillna(0)).cumsum(); m=(c.shift(skip)-c.shift(L)); return m.where(R.notna())
