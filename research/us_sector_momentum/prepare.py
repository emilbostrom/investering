"""Build the point-in-time S&P 500 panel; reports data coverage per year."""
import os; DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
import pandas as pd,numpy as np,pickle
S=DATA
px=pickle.load(open(S+'px.pkl','rb'))
spy=px['SPY'].index
iv=pd.read_csv(S+'repo/S&P 500 Ticker Intervals.csv',keep_default_na=False)
iv=iv[(iv.end_date=='')|(iv.end_date>'1999-06-01')]
names=sorted(set(iv.ticker)&set(px))
A=pd.DataFrame({t:px[t].a[~px[t].index.duplicated()] for t in names}).reindex(spy).astype(float)
C=pd.DataFrame({t:px[t].c[~px[t].index.duplicated()] for t in names}).reindex(spy).astype(float)
V=pd.DataFrame({t:px[t].v[~px[t].index.duplicated()] for t in names}).reindex(spy).astype(float)
M=pd.DataFrame(False,index=spy,columns=names); tot=pd.Series(0,index=spy)
for r in iv.itertuples():
    a=pd.Timestamp(r.start_date); b=pd.Timestamp(r.end_date) if r.end_date else spy[-1]+pd.Timedelta(1,'D')
    k=(spy>=a)&(spy<b); tot[k]+=1
    if r.ticker in px: M.loc[k,r.ticker]=True
M&=A.notna()
R=A.ffill(limit=5).pct_change(fill_method=None)
bad=(R>1.0)|(R<-.8); print('extreme prints in-index',(bad&M).sum().sum()); print((bad&M).stack().loc[lambda x:x].index.tolist()[:25])
R=R.mask(bad)
print((M.sum(axis=1)/tot).groupby(spy.year).mean().round(2).to_dict())
cur=pd.read_csv(S+'repo/S&P 500 Current Components.csv').set_index('Symbol')
m={'Information Technology':'XLK','Financials':'XLF','Energy':'XLE','Health Care':'XLV','Industrials':'XLI','Consumer Staples':'XLP','Consumer Discretionary':'XLY','Materials':'XLB','Utilities':'XLU','Communication Services':'XLC','Real Estate':'XLRE'}
sec=cur['GICS Sector'].map(m)
E={e:px[e].a.astype(float).pct_change(fill_method=None).reindex(spy) for e in m.values()}; E=pd.DataFrame(E)
se={}; hit=n=0
RR=pd.DataFrame({s:R[sec.index[(sec==s)&sec.index.isin(names)]].mean(axis=1) for s in m.values()})
mk=RR.mean(axis=1); XR=RR.sub(mk,axis=0)
for t in names:
    mm=M[t]; c=XR[mm].corrwith((R[t]-mk)[mm]) ; g=c.idxmax() if c.notna().any() else None
    if t in sec.index: se[t]=sec[t]; n+=1; hit+=g==sec[t]
    else: se[t]=g
print('sector guess agreement on known names',hit/n,'guessed',len(names)-n)
pickle.dump(dict(R=R,A=A,C=C,V=V,M=M,sec=pd.Series(se),E=E,SPY=px['SPY'].a.astype(float),RSP=px['RSP'].a.astype(float).reindex(spy),sub=cur['GICS Sub-Industry']),open(S+'d.pkl','wb'))
print(pd.Series(se).value_counts().to_dict(), spy[0],spy[-1])
