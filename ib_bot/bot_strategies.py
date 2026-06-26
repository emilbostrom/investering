from backtesting import Strategy
import numpy as np
from backtesting.lib import resample_apply
import pandas as pd

RISK_PC = 0.01
RR_RATIO = 1.0
CANDLE_SIZE = 5  # 5-minute candles
SMA_EXIT_PERIOD = 10

def is_candle_closed(self, timestamp):
    """
    Returns True if the timestamp is at a 5-minute candle close.
    5-min candles close at :04, :09, :14, :19, :24, :29, :34, :39, :44, :49, :54, :59 (end of 5-min period).
    """
    bucket = timestamp.floor(f"{CANDLE_SIZE}min")

    if self._last_5m_bucket != bucket:
        self._last_5m_bucket = bucket
        self.curr_candle_open = float(self.data.Open[-1])
        self.curr_candle_high = float(self.data.High[-1])
        self.curr_candle_low = float(self.data.Low[-1])

    # Update running values each minute
    self.curr_candle_high = max(self.curr_candle_high, float(self.data.High[-1]))
    self.curr_candle_low = min(self.curr_candle_low, float(self.data.Low[-1]))
    self.curr_candle_close = float(self.data.Close[-1])
    return timestamp.minute % CANDLE_SIZE == (CANDLE_SIZE - 1) and timestamp.second == 0


class AdvancedORB(Strategy):    
    def init(self):
        self.risk_pc = RISK_PC
        self.rr_ratio = RR_RATIO

        # Calculate the 20 SMA on 5-minute bars
        # This is automatically aligned to your 1-minute data
        self.sma_exit = resample_apply(f'{CANDLE_SIZE}min', lambda x: x.rolling(SMA_EXIT_PERIOD).mean(), self.data.Close)
        self.sma_10 = resample_apply(f'{CANDLE_SIZE}min', lambda x: x.rolling(10).mean(), self.data.Close)
        self.sma_50 = resample_apply(f'{CANDLE_SIZE}min', lambda x: x.rolling(50).mean(), self.data.Close)

        # This tells backtesting.py to draw the SMA on the chart
        self.I(lambda: self.sma_exit, name=f"{CANDLE_SIZE}m SMA exit")

        self.opening_range_high = {}
        self.opening_range_low = {}
        self.day_bias = {} 
        self.traded_today = False
        self._last_day = None
        self.bars_above_high = 0
        self.bars_below_low = 0

        self._last_5m_bucket = None
        self.curr_candle_open = 0
        self.curr_candle_high = 0
        self.curr_candle_low = 0
        self.curr_candle_close = 0

        for day, day_data in self.data.df.groupby(self.data.df.index.date):
            orb_window = day_data.between_time('09:00', '09:04')
            if not orb_window.empty:
                self.opening_range_high[day] = orb_window['High'].max()
                self.opening_range_low[day] = orb_window['Low'].min()
                self.day_bias[day] = orb_window.iloc[-1]['Close'] > orb_window.iloc[0]['Open']

    def next(self):
        curr_time = self.data.index[-1]
        curr_day = curr_time.date()
        
        # --- New day reset ---
        if self._last_day != curr_day:
            self._last_day = curr_day
            self.traded_today = False

        # Only evaluate on 15-minute candle closes
        if not is_candle_closed(self, curr_time):
            return
        
        # 1. EOD EXIT
        if self.position and curr_time.time() >= pd.Timestamp("17:14").time():
            self.position.close()
            return

        # 2. TRADE MANAGEMENT (Corrected Attributes)
        if self.position:            
            # LONG MANAGEMENT
            if self.position.is_long:
                if self.data.Close[-1] <= self.stop_price:
                    self.position.close()

                if self.data.Close[-1] >= self.target_price:
                    self.position.close()
            
            # SHORT MANAGEMENT
            else:
                if self.data.Low[-1] >= self.stop_price:
                    self.position.close()

                if self.data.Low[-1] <= self.target_price:
                    self.position.close()
            return

        # 3. ENTRY LOGIC (Confirmed Breakout)
        if curr_day not in self.opening_range_high:
            return
        
        # Entry window 09:15 - 11:00
        if not (pd.Timestamp("09:05").time() <= curr_time.time() <= pd.Timestamp("09:44").time()) or self.traded_today:
            return

        orb_h = self.opening_range_high[curr_day]
        orb_l = self.opening_range_low[curr_day]
        is_bullish = self.day_bias[curr_day]

        # We look for CLOSE > HIGH (Confirmed breakout)
        # This prevents entering on the second candle unless it actually CLOSES outside.
        # if is_bullish and self.data.Close[-1] > orb_h:
        max_shares = int(self.equity / self.data.Close[-1])  # Max shares we can buy with current equity
        if (self.curr_candle_close > orb_h) and (self.curr_candle_open > orb_h) and (self.curr_candle_close > self.curr_candle_open) and self.curr_candle_close > self.sma_50[-1]:
            risk = self.data.Close[-1] - orb_h
            number_of_shares = min(max_shares, max(int((self.equity * self.risk_pc) / risk), 1))
            if number_of_shares > 0:
                print(f"Entering LONG position at day {curr_day} time {curr_time.time()} at {self.data.Close[-1]}, Risk: {risk}, number_of_shares: {number_of_shares}")
                self.buy(size=number_of_shares)
                self.stop_price = orb_h  # Initial stop is the opening range high
                self.target_price = self.data.Close[-1] + (risk * self.rr_ratio)
                self.traded_today = True
        elif (self.curr_candle_close < orb_l) and (self.curr_candle_open < orb_l) and (self.curr_candle_close < self.curr_candle_open) and self.curr_candle_close < self.sma_50[-1]:
            risk = orb_l - self.data.Close[-1]
            number_of_shares = min(max_shares, max(1, int((self.equity * self.risk_pc) / risk)))
            if number_of_shares > 0:
                print(f"Entering SHORT position at day {curr_day} time {curr_time.time()} at {self.data.Close[-1]}, Risk: {risk}, number_of_shares: {number_of_shares}")
                self.sell(size=number_of_shares)
                self.stop_price = orb_l  # Initial stop is the opening range high
                self.target_price = self.data.Close[-1] - (risk * self.rr_ratio)
                self.traded_today = True


class MaStrategy(Strategy):    
    def init(self):
        self.risk_pc = RISK_PC
        self.rr_ratio = RR_RATIO

        # Calculate the 20 SMA on 5-minute bars
        # This is automatically aligned to your 1-minute data
        self.sma_exit = resample_apply(f'{CANDLE_SIZE}min', lambda x: x.rolling(SMA_EXIT_PERIOD).mean(), self.data.Close)
        self.sma_10 = resample_apply(f'{CANDLE_SIZE}min', lambda x: x.rolling(10).mean(), self.data.Close)
        self.sma_50 = resample_apply(f'{CANDLE_SIZE}min', lambda x: x.rolling(50).mean(), self.data.Close)

        # This tells backtesting.py to draw the SMA on the chart
        self.I(lambda: self.sma_exit, name=f"{CANDLE_SIZE}m SMA exit")

        self.opening_range_high = {}
        self.opening_range_low = {}
        self.day_bias = {} 
        self.traded_today = False
        self._last_day = None
        self.bars_above_high = 0
        self.bars_below_low = 0

        self._last_5m_bucket = None
        self.curr_candle_open = 0
        self.curr_candle_high = 0
        self.curr_candle_low = 0
        self.curr_candle_close = 0

        for day, day_data in self.data.df.groupby(self.data.df.index.date):
            orb_window = day_data.between_time('09:00', '09:04')
            if not orb_window.empty:
                self.opening_range_high[day] = orb_window['High'].max()
                self.opening_range_low[day] = orb_window['Low'].min()
                self.day_bias[day] = orb_window.iloc[-1]['Close'] > orb_window.iloc[0]['Open']
