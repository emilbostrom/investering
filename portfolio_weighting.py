
import numpy as np
import pandas as pd
import yfinance as yf

def get_volatility(ticker, period='1y'):
    """Fetch historical data and compute daily volatility."""

    data = yf.download(ticker, period=period, interval='1d')['Close']
    returns = data.pct_change().dropna()
    std = returns.std().values[0]
    return std  # Daily volatility (no annualization)

def calculate_weights(tickers, total_cash=0):
    """Calculate portfolio weights based on inverse volatility and apply cash allocation."""
    volatilities = {ticker: get_volatility(ticker) for ticker in tickers}
    volatilities = {k: v for k, v in volatilities.items() if v is not None}
    
    if not volatilities:
        raise ValueError("No valid tickers with volatility data available.")
    
    inv_vol = {ticker: 1 / v for ticker, v in volatilities.items()}
    total_inv_vol = sum(inv_vol.values())
    weights = {ticker: inv / total_inv_vol for ticker, inv in inv_vol.items()}
    
    df = pd.DataFrame.from_dict(weights, orient='index', columns=['Weight'])
    if total_cash > 0:
        df['Allocation_SEK'] = df['Weight'] * total_cash
    return df

tickers = [
    "SANION.ST",
    "ATIC.ST",
    "NELLY.ST",
    "CANTA.ST",
    "ACAST.ST",
    "LUG.ST",
    "CHEF.ST",
    "BERNER-B.ST",
    "GOMX.ST",
    "SVIK.ST"
]

total_cash = 46000  # Set your total investment amount here

try:
    weights_df = calculate_weights(tickers, total_cash=total_cash)
    weights_df['Weight (%)'] = (weights_df['Weight'] * 100).round(1)
    print(weights_df[['Weight (%)', 'Allocation_SEK']])
except ValueError as e:
    print(f"Error: {e}")