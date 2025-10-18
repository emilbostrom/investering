import numpy as np
import pandas as pd
import yfinance as yf
from scipy.optimize import minimize
import matplotlib.pyplot as plt


# Define the symbols and download the historical prices
symbols = ["FNM.ST", "ADDV-B.ST", "TRMD-A.CO", "EIOF.OL","EUN3.DE"]

data = yf.download(tickers = symbols,  # list of tickers
            period = "2y",         # time period
            interval = "1d",       # trading interval
            prepost = False,       # download pre/post market hours data?
            repair = True)['Adj Close']
returns_df = data.pct_change().dropna()


# Define the expected returns and covariance matrix
expected_returns = returns_df.mean()
cov_matrix = returns_df.cov()


def portfolio_variance(weights, cov_matrix):
    """Calculate the portfolio variance"""
    return np.dot(weights.T, np.dot(cov_matrix, weights))


def sharpe_ratio(weights, expected_returns, cov_matrix, risk_free_rate):
    """Calculate the Sharpe ratio"""
    portfolio_return = np.dot(weights.T, expected_returns)
    portfolio_std_dev = np.sqrt(portfolio_variance(weights, cov_matrix))
    return -(portfolio_return - risk_free_rate) / portfolio_std_dev


def portfolio_return(weights, expected_returns):
    """Calculate the portfolio return"""
    return np.dot(weights.T, expected_returns)


def efficient_frontier(expected_returns, cov_matrix, risk_free_rate, num_portfolios=100):
    """Calculate the efficient frontier"""
    portfolio_weights = []
    portfolio_returns = []
    portfolio_std_devs = []
    portfolio_sharpe_ratios = []

    num_assets = len(expected_returns)

    def constraint(weights):
        """Constraint function"""
        return np.sum(weights) - 1

    for target_return in np.linspace(expected_returns.min(), expected_returns.max(), num_portfolios):
        # Set the bounds for the optimization
        bounds = tuple((0, 1.0) for i in range(num_assets))

        # Set the initial guess for the optimization
        guess = np.ones(num_assets) * (1.0 / num_assets)

        # Define the optimization constraints
        constraints = [{'type': 'eq', 'fun': constraint},
                       {'type': 'eq', 'fun': lambda x: np.dot(x.T, expected_returns) - target_return}]

        # Optimize the portfolio weights
        result = minimize(sharpe_ratio, guess, args=(cov_matrix,),
                          method='SLSQP', bounds=bounds, constraints=constraints)

        # Save the portfolio weights and other portfolio statistics
        portfolio_weights.append(result.x)
        portfolio_returns.append(portfolio_return(result.x, expected_returns))
        portfolio_std_devs.append(np.sqrt(portfolio_variance(result.x, cov_matrix)))
        portfolio_sharpe_ratios.append(sharpe_ratio(result.x, expected_returns, cov_matrix, risk_free_rate))

    return {'weights': portfolio_weights,
            'returns': portfolio_returns,
            'std_devs': portfolio_std_devs,
            'sharpe_ratios': portfolio_sharpe_ratios}


# Calculate the efficient frontier
risk_free_rate = 0.03
efficient_frontier = efficient_frontier(expected_returns, cov_matrix, risk_free_rate, num_portfolios=100)

# Print the efficient frontiereprint('Efficient Frontier:')
efficient_frontier = pd.DataFrame(efficient_frontier)
max_index = np.argmax(pd.DataFrame(efficient_frontier['sharpe_ratios']))
print(efficient_frontier['weights'][max_index])
print(efficient_frontier['sharpe_ratios'][max_index])

plt.plot(efficient_frontier['std_devs'], efficient_frontier['returns'], 'b-', linewidth=2)
plt.xlabel('Portfolio Volatility')
plt.ylabel('Portfolio Return')
plt.title('Efficient Frontier')
plt.show()