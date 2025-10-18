import yfinance as yf
import datetime as dt
import statistics
import numpy as np
from scipy.optimize import minimize

stocks = {
        'CN1G.DE': "Amundi MSCI Nordic",
        '^GSPC': "AVA SP500 TRACKER",
        'BTC-USD': "Bitcoin",
        '4COP.DE': "Global X Copper Miners",
        'IS04.DE': "iShares $ Treasury Bond 20+yr",
        'IBCQ.DE': "iShares Global Corp Bond",
        'IHYA.L': "iShares High Yield Corp",
        'IUSN.DE': "iShares MSCI World Small Cap",
        'SPYX.DE': "SPDR MSCI Emerging Markets Small Cap",
        'XACT-OBLIGATION.ST': "XACT Obligation",
        'XACT-SMABOLAG.ST': "Xact smabolag",
        'AAAU': "Xetra gold",
        'D5BK.DE': "Xtrackers FTSE Developed Europe Real Estate",
        'XDW0.DE': "Xtrackers MSCI World Energy"
        }

stock_data = {}
returns = {}
average_returns = {}
ma_positive = {}
for symbol, etf in stocks.items():
    try:
        data = yf.download(tickers = symbol,  # list of tickers
                period = "1y",         # time period
                interval = "1d",       # trading interval
                prepost = False,       # download pre/post market hours data?
                repair = True,) 
    except:
        print("skipped: ",symbol)
        continue
    stock_data[symbol] = data
    # Calculate the daily returns
    returns[symbol] = stock_data[symbol]["Adj Close"].pct_change().dropna()

    # Calculate 3-month, 6-month, and 12-month changes
    today = dt.date.today()
    one_months_ago = today - dt.timedelta(days=30)
    three_months_ago = today - dt.timedelta(days=90)
    six_months_ago = today - dt.timedelta(days=180)
    twelve_months_ago = today - dt.timedelta(days=365)
   
    one_month_change = ((1 + returns[symbol].loc[one_months_ago:today]).prod() - 1)*100
    three_month_change = ((1 + returns[symbol].loc[three_months_ago:today]).prod() - 1)*100
    six_month_change = ((1 + returns[symbol].loc[six_months_ago:today]).prod() - 1)*100
    twelve_month_change = ((1 + returns[symbol].loc[twelve_months_ago:today]).prod() - 1)*100
    print(f"{etf}:")
    print(f"1-Month Change: {one_month_change:.2f}%")
    print(f"3-Month Change: {three_month_change:.2f}%")
    print(f"6-Month Change: {six_month_change:.2f}%")
    print(f"12-Month Change: {twelve_month_change:.2f}%")

    average_returns[symbol] = statistics.mean([one_month_change, three_month_change, six_month_change, twelve_month_change])

    moving_average_200 = stock_data[symbol]["Adj Close"].rolling(window=200).mean()[-1]
    moving_average_200_diff = stock_data[symbol]["Adj Close"][-1] - moving_average_200
    ma_positive[symbol] = moving_average_200_diff > 0
        
average_returns = dict(sorted(average_returns.items(), key=lambda item: item[1],reverse=True)[:5])

for key, values in average_returns.items():
    print(f"{key}: {values}: {ma_positive[key]}")

# Define the objective function
def objective(weights, cov_matrix):
    portfolio_variance = np.dot(weights.T, np.dot(cov_matrix, weights))
    return portfolio_variance

# Define the constraint function
def constraint(weights):
    return np.sum(weights) - 1.0

data = yf.download(tickers = list(average_returns.keys()),  # list of tickers
            period = "3y",         # time period
            interval = "1d",       # trading interval
            prepost = False,       # download pre/post market hours data?
            repair = True) 

returns = data['Adj Close'].pct_change()*100
cov_matrix = returns.cov()
print(cov_matrix)

# Set the initial guess for the weights
n_assets = len(average_returns)
weights_guess = np.ones(n_assets) / n_assets

# Define the bounds for the weights
bounds = ((0.10, 0.25),) * n_assets

# Perform the optimization
result = minimize(objective, weights_guess, args=(cov_matrix,), constraints=({'type': 'eq', 'fun': constraint}), bounds=bounds)
result = [round(x, 2) for x in result.x]

keys = list(average_returns.keys())
keys.sort()
average_returns = {i: average_returns[i] for i in keys}
money = 120000
for idx, key in enumerate(average_returns.keys()):
    print(stocks[key],result[idx],int(result[idx]*money))
