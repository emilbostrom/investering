from ib_insync import *
import pandas as pd
import time

def download_data(symbol, exchange, duration_years=10):
    ib = IB()
    ib.connect('127.0.0.1', 7497, clientId=10)
    
    contract = Stock(symbol, exchange, 'EUR')
    ib.qualifyContracts(contract)
    
    all_bars = []
    # End date starts today
    end_dt = '' 
    
    print(f"Downloading {duration_years} years for {symbol}...")
    
    # IB limits 1-min bars; we fetch in 1-day chunks to be safe
    for _ in range(duration_years * 252): 
        bars = ib.reqHistoricalData(
            contract, endDateTime=end_dt, durationStr='1 D',
            barSizeSetting='1 min', whatToShow='TRADES', useRTH=True)
        
        if not bars:
            break
            
        all_bars.extend(bars)
        # Set next end date to the start of the current batch
        end_dt = bars[0].date 
        print(f"Fetched up to: {end_dt}")
        time.sleep(1) # Respect IB pacing
        
    df = util.df(all_bars)
    df.to_csv(f"{symbol}_10y_1min.csv", index=False)
    ib.disconnect()

# download_data('LVD', 'IBIS') # Long 2x DAX
# download_data('XS2D', 'IBIS') # Short 2x DAX