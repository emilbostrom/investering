"""Download Yahoo prices for every S&P 500 member since 1999 (run download.sh first)."""
import os; DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
import pandas as pd,requests,time,sys,pickle
from concurrent.futures import ThreadPoolExecutor
S=DATA
iv=pd.read_csv(S+'repo/S&P 500 Ticker Intervals.csv',keep_default_na=False)
iv=iv[(iv.end_date=='')|(iv.end_date>'1999-06-01')]
T=sorted(set(iv.ticker))+['SPY','RSP','XLK','XLF','XLE','XLV','XLI','XLP','XLY','XLB','XLU','XLC','XLRE','MTUM','^VIX']
ses=requests.Session(); ses.headers['User-Agent']='Mozilla/5.0'
def g(t):
    for a in range(4):
        try:
            r=ses.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t.replace(".","-")}',params=dict(period1=883612800,period2=1798761600,interval='1d',events='div,splits'),timeout=40)
            if r.status_code==404: return t,None
            if r.status_code==200:
                j=r.json()['chart']['result'][0]
                if 'timestamp' not in j: return t,None
                q=j['indicators']['quote'][0]; ix=pd.to_datetime(j['timestamp'],unit='s').normalize()
                return t,pd.DataFrame(dict(c=q['close'],v=q['volume'],a=j['indicators']['adjclose'][0]['adjclose']),index=ix)
        except Exception as e: pass
        time.sleep(3*(a+1))
    return t,'ERR'
with ThreadPoolExecutor(5) as ex: out=dict(ex.map(g,T))
ok={k:v for k,v in out.items() if isinstance(v,pd.DataFrame)}
print(len(T),len(ok),'err',sum(isinstance(v,str) for v in out.values()))
pickle.dump(ok,open(S+'px.pkl','wb'))
