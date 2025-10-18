import matplotlib.pyplot as plt
import yfinance as yf
from pulp import *
from pandas_datareader import data
import numpy as np
from scipy.optimize import minimize
import pandas as pd

# Define the objective function
def objective(weights, cov_matrix):
    portfolio_variance = np.dot(weights.T, np.dot(cov_matrix, weights))
    return portfolio_variance

# Define the constraint function
def constraint(weights):
    return np.sum(weights) - 1.0

stocks = ["AQ.ST", "ARP.ST", "ATT.ST", "FNM.ST", "KIND-SDB.ST", "LUG.ST", "PDX.ST", "8TRA.ST"]
stocks_multiple =  np.multiply(np.diag([0,0,0,0,0   ,0,0,0]),0.25) # if stock occurs more than once in strategy

# Get the data for the stock AAPL
data = yf.download(tickers = stocks,  # list of tickers
            period = "1y",         # time period
            interval = "1d",       # trading interval
            prepost = False,       # download pre/post market hours data?
            repair = True) 

# Plot the close price of the AAPL
returns = data['Adj Close'].pct_change()*100

cov_matrix = returns.cov()
print(cov_matrix)
cov_matrix = np.subtract(cov_matrix, np.multiply(stocks_multiple,cov_matrix))
print(cov_matrix)

# Set the initial guess for the weights
n_assets = len(stocks)
weights_guess = np.ones(n_assets) / n_assets

# Define the bounds for the weights
bounds = ((1/(2*n_assets), 2/n_assets),) * n_assets

# Perform the optimization
result = minimize(objective, weights_guess, args=(cov_matrix,), constraints=({'type': 'eq', 'fun': constraint}), bounds=bounds)

# Print the optimized weights
print(result.x)

#returns.plot()
#plt.show()
