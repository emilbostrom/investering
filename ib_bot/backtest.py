import pandas as pd
from backtesting import Backtest, Strategy
import numpy as np
from backtesting.lib import resample_apply

# --- 1. CONFIG & FILTERS ---
CASH = 10000
RISK_PC = 0.01

# --- 1. CONFIG & FILTERS ---
# Convert strings to Timestamps immediately to avoid the TypeError
START_DATE = pd.to_datetime('2023-01-01').tz_localize('UTC')
END_DATE = pd.to_datetime('2023-01-15').tz_localize('UTC')

def load_and_filter(filename, start, end):
    df = pd.read_csv(filename)

    # 1. Parse the CSV data as UTC (IBKR standard)
    df['date'] = pd.to_datetime(df['date'], utc=True)
    df.set_index('date', inplace=True)

    # 2. Convert the entire Index to Berlin time
    df.index = df.index.tz_convert('Europe/Berlin')

    df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'}, inplace=True)

    # 3. Handle Start/End dates
    # We create them as UTC first, THEN convert them to Berlin to match the index
    start_dt = pd.to_datetime(start, utc=True).tz_convert('Europe/Berlin')
    end_dt = pd.to_datetime(end, utc=True).tz_convert('Europe/Berlin')

    df = df.sort_index()

    # Optional: Sanity check print
    print(f"Loading {filename}: {start} to {end}")
    filtered_df = df.loc[start_dt:end_dt]
    print(f"Rows loaded: {len(filtered_df)}")

    return filtered_df

# Load and align
long_df = load_and_filter('dax_long_10y_min.csv', START_DATE, END_DATE)
short_df = load_and_filter('dax_short_10y_min.csv', START_DATE, END_DATE)

common_index = long_df.index.intersection(short_df.index)
long_df = long_df.loc[common_index]
short_df = short_df.loc[common_index]


class AdvancedORB(Strategy):
    risk_pc = 0.01
    rr_ratio = 1.5
    
    def init(self):
        # Calculate the 20 SMA on 15-minute bars
        # This is automatically aligned to your 1-minute data
        self.sma20 = resample_apply('15min', lambda x: x.rolling(20).mean(), self.data.Close)
        
        # This tells backtesting.py to draw the SMA on the chart
        self.I(lambda: self.sma20, name="15m SMA 20")

        self.daily_high = {}
        self.daily_low = {}
        self.day_bias = {} 
        self.scaled_out = False # Track if we hit the first TP

        for day, day_data in self.data.df.groupby(self.data.df.index.date):
            orb_window = day_data.between_time('09:00', '09:14')
            if not orb_window.empty:
                self.daily_high[day] = orb_window['High'].max()
                self.daily_low[day] = orb_window['Low'].min()
                self.day_bias[day] = orb_window.iloc[0]['Close'] > orb_window.iloc[0]['Open']

    def next(self):
        curr_time = self.data.index[-1]
        curr_day = curr_time.date()
        
        # 1. EOD EXIT
        if self.position and curr_time.time() >= pd.Timestamp("17:25").time():
            self.position.close()
            self.scaled_out = False
            return

        # 2. TRADE MANAGEMENT (Corrected Attributes)
        if self.position:
            # Get the entry price from the first trade in the position
            entry_p = self.trades[0].entry_price
            
            # LONG MANAGEMENT
            if self.position.is_long:
                risk = entry_p - self.daily_low[curr_day]
                tp1 = entry_p + (risk * self.rr_ratio)
                
                # Part A: Scale out 50%
                if not self.scaled_out and self.data.High[-1] >= tp1:
                    self.position.close(portion=0.5)
                    self.scaled_out = True
                
                # Part B: Trailing Stop / Breakeven
                if self.scaled_out:
                    # Move stop to MAX of entry price or 15m SMA20
                    # We manually close if price drops below our new "virtual" stop
                    new_stop = max(entry_p, self.sma20[-1])
                    if self.data.Close[-1] < new_stop:
                        self.position.close()
            
            # SHORT MANAGEMENT
            else:
                risk = self.daily_high[curr_day] - entry_p
                tp1 = entry_p - (risk * self.rr_ratio)
                
                if not self.scaled_out and self.data.Low[-1] <= tp1:
                    self.position.close(portion=0.5)
                    self.scaled_out = True
                
                if self.scaled_out:
                    # Move stop to MIN of entry price or 15m SMA20
                    new_stop = min(entry_p, self.sma20[-1])
                    if self.data.Close[-1] > new_stop:
                        self.position.close()
            return

        # 3. ENTRY LOGIC (Confirmed Breakout)
        if curr_day not in self.daily_high:
            return
            
        # Entry window 09:15 - 12:00
        if not (pd.Timestamp("09:15").time() <= curr_time.time() <= pd.Timestamp("12:00").time()):
            return
            
        orb_h = self.daily_high[curr_day]
        orb_l = self.daily_low[curr_day]
        is_bullish = self.day_bias[curr_day]
        
        # We look for CLOSE > HIGH (Confirmed breakout)
        # This prevents entering on the second candle unless it actually CLOSES outside.
        if is_bullish and self.data.Close[-1] > orb_h:
            risk = self.data.Close[-1] - orb_l
            size = int((self.equity * self.risk_pc) / risk)
            if size > 0:
                self.buy(size=size) # Manual management, so no sl/tp params here
                self.scaled_out = False

        elif not is_bullish and self.data.Close[-1] < orb_l:
            risk = orb_h - self.data.Close[-1]
            size = int((self.equity * self.risk_pc) / risk)
            if size > 0:
                self.sell(size=size)
                self.scaled_out = False


# --- 3. RUN ---
if long_df.empty:
    print(f"No data found for the range {START_DATE} to {END_DATE}!")
else:
    bt = Backtest(long_df, AdvancedORB, cash=CASH, commission=.0002)
    stats = bt.run()
    print(stats)
    # '15T' or '15min' tells the plotter to group 1-minute bars into 15-minute candles
    bt.plot(filename="orb_backtest.html", open_browser=False, resample='15T')
