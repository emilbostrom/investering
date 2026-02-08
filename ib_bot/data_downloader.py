from ib_insync import *
import pandas as pd
import time
from datetime import datetime

# --- CONFIG ---
PORT = 4002
CLIENT_ID = 30
# LYY8 = Leveraged Long (2x), LYQL = Leveraged Short (-2x)
TICKERS = {'LONG': 'LU0252634307', 'SHORT': 'FR0010869495'} 

ib = IB()

def download_bulk_data(name, isin):
    print(f"\n--- Starting Bulk Download for {name} ({isin}) ---")
    ib.connect('127.0.0.1', PORT, clientId=CLIENT_ID, timeout=20)
    
    # Find the contract on Xetra (IBIS)
    matches = ib.reqMatchingSymbols(isin)
    contract = next((m.contract for m in matches if m.contract.primaryExchange == 'IBIS'), matches[0].contract)
    ib.qualifyContracts(contract)
    
    all_bars = []
    end_dt = '' # Start from right now
    
    # We will loop 520 times (52 weeks * 10 years)
    # Note: Minute data for some ETFs might only go back ~5-7 years depending on IBKR's cache
    for i in range(520):
        print(f"[{name}] Fetching week {i+1}... End Date: {end_dt if end_dt else 'Now'}")
        
        bars = ib.reqHistoricalData(
            contract,
            endDateTime=end_dt,
            durationStr='1 W',
            barSizeSetting='1 min',
            whatToShow='MIDPOINT',
            useRTH=True,
            formatDate=1
        )
        
        if not bars:
            print(f"No more data found for {name} at week {i}.")
            break
            
        all_bars.extend(bars)
        # Set the next request to end where this one started
        end_dt = bars[0].date
        
        # Pacing: IBKR will throttle you if you go too fast
        time.sleep(1) 

    if all_bars:
        df = util.df(all_bars)
        # Drop duplicates and sort by date
        df = df.drop_duplicates(subset=['date']).sort_values('date')
        filename = f"dax_{name.lower()}_10y_min.csv"
        df.to_csv(filename, index=False)
        print(f"SUCCESS: Saved {len(df)} rows to {filename}")

    ib.disconnect()

if __name__ == "__main__":
    for name, isin in TICKERS.items():
        download_bulk_data(name, isin)
        time.sleep(5) # Gap between symbols
