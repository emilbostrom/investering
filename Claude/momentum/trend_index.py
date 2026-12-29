"""Market filters on the Stockholm index itself, 1987-2026. Usage: python trend_index.py <OMXS30 xlsx>"""
import sys

import pandas as pd
x=pd.read_excel(sys.argv[1]).set_index('Date')['Price'].sort_index(); x=x[~x.index.duplicated()]; r=x.pct_change().fillna(0)
print('big moves',(r.abs()>.12).sum(), 'maxgap', x.index.to_series().diff().max())
me=x.groupby(x.index.to_period('M')).tail(1).index
def ev(sig, c=.001):
    e=sig.reindex(x.index).ffill().shift(1).fillna(1).astype(float)
    return e.shift(1).fillna(1)*r-e.diff().abs().fillna(0)*c
sma=lambda n:(x>x.rolling(n).mean())[me].astype(float)
mom=lambda n:(x>x.shift(n))[me].astype(float)
S={'Buy & hold':pd.Series(1.,me),'10m SMA':sma(210),'200d SMA':sma(200),'6m SMA':sma(126),'12m momentum':mom(252),
 'Average of 4 signals':(sma(210)+sma(126)+mom(252)+mom(126))/4,
 'Vol target 15% (cap 1)':(.15/(r.rolling(126).std()*252**.5)).clip(upper=1)[me].fillna(1),
 'Half when below 10m SMA':.5+.5*sma(210)}
P=[('1987','2026'),('1987','1996'),('1997','2006'),('2007','2015'),('2016','2026')]
for n,s in S.items():
    q=ev(s);o=[]
    for a,b in P:
        z=q[a:b];eq=(1+z).cumprod();o.append(f"{(eq.iloc[-1]**(252/len(z))-1)*100:5.1f}/{(eq/eq.cummax()-1).min()*100:4.0f}")
    print(f'{n:26}',' | '.join(o))
print('columns: CAGR/MaxDD for',P)
