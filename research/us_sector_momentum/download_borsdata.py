"""Download daily prices from Yahoo for every ticker in data/borsdata_list.csv."""
import pandas as pd,requests,time,json,pickle,numpy as np
from concurrent.futures import ThreadPoolExecutor
import os; B=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')

T=sorted(set(pd.read_csv(B+'borsdata_list.csv',sep=';',keep_default_na=False)['Info - Yahoo'].str.replace('.','-'))|{'SPY','RSP','IWM'})
ses=requests.Session(); ses.headers['User-Agent']='Mozilla/5.0'
def g(t):
    for a in range(4):
        try:
            r=ses.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}',params=dict(period1=915148800,period2=1798848000,interval='1d',events='div,splits'),timeout=40)
            if r.status_code==404: return t,None
            if r.status_code==200:
                j=r.json()['chart']['result'][0]
                if 'timestamp' not in j: return t,None
                q=j['indicators']['quote'][0]; x=pd.DataFrame(dict(c=q['close'],v=q['volume'],a=j['indicators']['adjclose'][0]['adjclose']),index=pd.to_datetime(j['timestamp'],unit='s').normalize(),dtype='float64')
                return t,x[~x.index.duplicated()].dropna()
        except Exception: pass
        time.sleep(2*(a+1))
    return t,'ERR'
with ThreadPoolExecutor(8) as ex: o=dict(ex.map(g,T))
print(len(T),'missing',[a for a,v in o.items() if v is None][:30],'err',[k for k,v in o.items() if isinstance(v,str)][:20]); pickle.dump({k:v for k,v in o.items() if isinstance(v,pd.DataFrame)},open(B+'bd_px.pkl','wb'))
