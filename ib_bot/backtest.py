import pandas as pd
from backtesting import Backtest
from bot_strategies import AdvancedORB

# --- 1. CONFIG & FILTERS ---
CASH = 10000

# --- 1. CONFIG & FILTERS ---
# Convert strings to Timestamps immediately to avoid the TypeError
START_DATE = pd.to_datetime('2021-01-01').tz_localize('UTC')
END_DATE = pd.to_datetime('2021-12-28').tz_localize('UTC')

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

# --- 3. RUN ---
if long_df.empty:
    print(f"No data found for the range {START_DATE} to {END_DATE}!")
else:
    bt = Backtest(long_df, AdvancedORB, cash=CASH, commission=.0002)
    stats = bt.run()
    print(stats)
    # '15T' or '15min' tells the plotter to group 1-minute bars into 15-minute candles
    bt.plot(filename="orb_backtest.html", open_browser=False, resample='5T')
