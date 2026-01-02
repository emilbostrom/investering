import json
import numpy as np
import pandas as pd
import yfinance as yf

from sklearn.covariance import LedoitWolf
from scipy.optimize import minimize

with open("strategies_json/value.json", "r") as f:
    config = json.load(f)

# Configuration parameters
TICKERS = config["tickers"]
START_DATE = config["start_date"]
FREQ = config.get("rebalance_frequency", "ME")
HOLDINGS_SEK = config["previous_holdings_sek"]
TOTAL_VALUE = config["total_portfolio_value_sek"]

# Tuning parameters
TC_LAMBDA = 0.0075  # Tuning parameter: transaction cost parameter (0.75% per trade)
RISKFREE_RATE = 0.0 / 12  # Tuning parameter: assumed risk-free rate

# Utility functions
def sek_to_weights(holdings_sek: dict, tickers: list, total_value: float) -> pd.Series:
    w = pd.Series(holdings_sek, dtype=float).reindex(tickers).fillna(0.0)
    return w / total_value

def weights_to_sek(weights: pd.Series, total_value: float) -> pd.Series:
    return weights * total_value

def last_n_months(returns: pd.DataFrame, n: int) -> pd.DataFrame:
    return returns.iloc[-n:]

def build_bounds(tickers, bounds_config):
    bounds = []

    for t in tickers:
        if t not in bounds_config:
            bounds.append((0.0, 1.0))
            continue

        b = bounds_config[t]
        w_min = float(b.get("min", 0.0))
        w_max = float(b.get("max", 1.0))

        if w_min < 0 or w_max > 1 or w_min > w_max:
            raise ValueError(f"Invalid bounds for {t}: {b}")

        bounds.append((w_min, w_max))

    return bounds

def annual_to_period_return(r_annual, freq="D"):
    if freq == "D":
        return (1 + r_annual) ** (1 / 252) - 1  # daily trading days
    elif freq == "ME":
        return (1 + r_annual) ** (1 / 12) - 1
    else:
        raise ValueError("Unsupported frequency")


# Main functions
def download_prices(tickers, start):
    data = yf.download(
        tickers,
        start=start,
        auto_adjust=True,
        progress=False
    )["Close"]

    if isinstance(data, pd.Series):
        data = data.to_frame()

    return data.dropna(how="all")

def compute_returns(prices: pd.DataFrame, freq="D") -> pd.DataFrame:
    if freq == "D":
        returns = prices.pct_change().dropna()
    else:
        returns = prices.resample(freq).last().pct_change().dropna()
    return returns


def build_expected_returns(
    asset_groups: dict,
    group_expected_perf: dict
) -> pd.Series:

    mu = {}

    for ticker, group in asset_groups.items():
        r_annual = group_expected_perf[group]
        mu[ticker] = annual_to_period_return(r_annual, FREQ)

    return pd.Series(mu)

def shrinked_covariance(returns: pd.DataFrame, freq="D") -> pd.DataFrame:
    lw = LedoitWolf()
    lw.fit(returns.values)
    cov = lw.covariance_

    if freq == "D":
        cov = cov * 252  # annualize daily covariance
    elif freq == "ME":
        cov = cov * 12  # annualize monthly covariance

    return pd.DataFrame(
        cov,
        index=returns.columns,
        columns=returns.columns
    )


def max_sharpe_with_transaction_cost(
    mu: pd.Series,
    Sigma: pd.DataFrame,
    w_prev: pd.Series
) -> pd.Series:

    def objective(w):
        returns = w @ mu.values
        vol = np.sqrt(w @ Sigma.values @ w)
        sharpe = (returns - RISKFREE_RATE) / vol
        turnover = np.sum(np.abs(w - w_prev.values))
        return -sharpe + TC_LAMBDA * turnover

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

    bounds = build_bounds(TICKERS, config["bounds"])

    result = minimize(
        objective,
        w_prev.values,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"ftol": 1e-9}
    )

    return pd.Series(result.x, index=mu.index)

def run_optimizer(prices, prev_weights):

    asset_returns = compute_returns(prices, FREQ)

    # Enforce fixed lookback window
    LOOKBACK_DAYS = 36 * 21  # approximate trading days per month
    asset_returns = last_n_months(asset_returns, LOOKBACK_DAYS)

    mu = build_expected_returns(
        asset_groups=config.get("asset_groups", {}),
        group_expected_perf=config.get("group_expected_performance", {})
    )

    Sigma = shrinked_covariance(asset_returns)

    w_new = max_sharpe_with_transaction_cost(
        mu=mu,
        Sigma=Sigma,
        w_prev=prev_weights
    )

    return w_new

# Run the optimizer
w_prev = sek_to_weights(HOLDINGS_SEK, TICKERS, TOTAL_VALUE)

prices = download_prices(TICKERS, START_DATE)

target_weights = run_optimizer(
    prices=prices,
    prev_weights=w_prev
)

target_holdings_sek = weights_to_sek(
    target_weights,
    TOTAL_VALUE
)

print("Target weights:")
print(target_holdings_sek.round(4))
print("Sum:", target_holdings_sek.sum())
