"""Daily total-return prices for US and UCITS sector ETFs from Yahoo."""
import os, pickle, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', '')
SPDR = 'XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY'.split()
SSGA = SPDR+'XBI KRE XRT XOP XHB KBE XME KIE XSD XAR XES KCE XNTK XHE XSW XPH XTN XHS XITK XTL'.split()     # Zarattini & Antonacci's list
UCITS = 'IUIT.L IUHC.L IUFS.L IUES.L IUCD.L IUCS.L IUIS.L IUMS.L IUUS.L IUCM.L CSPX.L'.split()
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0'
def g(t):
    for a in range(4):
        r = S.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=883612800, period2=1798848000, interval='1d', events='div,splits'), timeout=40)
        if r.status_code == 200:
            j = r.json()['chart']['result'][0]; s = pd.Series(j['indicators']['adjclose'][0]['adjclose'], pd.to_datetime(j['timestamp'], unit='s').normalize(), dtype=float).dropna()
            return t, s[~s.index.duplicated()], j['meta'].get('currency'), j['meta'].get('longName')
        time.sleep(2)
    return t, None, r.status_code, None
if __name__ == "__main__":
  with ThreadPoolExecutor(6) as ex: o = list(ex.map(g, sorted(set(SSGA+UCITS+['SPY','RSP','MTUM','BIL','USDSEK=X','SXR8.DE','URTH']))))
  for t, s, c, n in o: print(t, c, n, None if s is None else (s.index[0].date(), len(s), round(s.iloc[-1], 2)))
  pickle.dump({t: s for t, s, c, n in o if s is not None}, open(DATA+'etf.pkl', 'wb'))
