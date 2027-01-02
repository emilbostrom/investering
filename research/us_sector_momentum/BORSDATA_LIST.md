# The rule tested on the Börsdata list

*2 January 2027. Research, not investment advice. Background: [README](README.md).*

## Conclusion

The rule returned **18.8% a year in 2013–2026** against 14.3% for the S&P 500, but that overstates what you could have earned.
Excluding GameStop (January 2021) gives **16.6%**, and the list itself carries hindsight worth perhaps another 3 points.
After Swedish-level costs, nothing convincing is left over the index. In 2000–2012 the rule lagged its own list by about 6 points a year.

Without GameStop, and at 0.40% per trade, the rule returned 12.0% a year.

## Exact rules tested

- Universe: 1,725 companies (three duplicate share classes removed), Börsdata's own industry labels.
- Tradable on each date: at least $5m average daily trading over 63 days, and one year of price history.
- Stock score: residual return against the market and its own industry, over 2, 4 and 6 months, divided by its volatility. Average rank of the three.
- Industry score: the same, measured against the market. Industries need at least 6 tradable stocks, otherwise "top 6" means nothing. 54 of 68 qualify today.
- Once a month: best 3 stocks in the best 3 industries, equal weight. Sell when the industry leaves the top 5 or the stock leaves the top 6 in its industry.
- Signal at the close, trade at the next day's close. Results average 7 different start days. The range shows how much the start day alone matters.

Price data matched the file: the median difference in 3 and 6-month returns was 0.0 points.

## Results, 2013–2026

"vs list" compares with equal weight of all tradable stocks on the list. |t| below about 2 cannot be told apart from luck.

| Strategy | Return/yr | Range by start day | Volatility | Sharpe | Worst fall | vs list (t) |
|---|---:|---:|---:|---:|---:|---:|
| **Your rule, 0.10% per trade** | **18.8%** | 15.7–20.1 | 25% | 0.73 | −35% | +4.6 (0.9) |
| Your rule, 0.40% per trade | 14.0% | 10.9–15.4 | 25% | 0.57 | −37% | +0.6 (0.1) |
| All stocks on the list, equal weight | 14.8% | – | 20% | 0.70 | −42% | – |
| S&P 500 (SPY) | 14.3% | – | 17% | 0.77 | −34% | −1.0 |
| Small caps (IWM) | 9.8% | – | 21% | 0.46 | −41% | −4.1 |

In 2000–2012 the rule returned 6.2% against 12.5% for the whole list (coverage is thin in the first years).

## What drives the result

- **A few stocks.** Without the five best contributors the return is 13.9%. Picking those out is itself hindsight, but it shows how dependent nine positions are on rare winners.
- **Hindsight in the list.** Everything on it exists today and has an F-Score of 5+ today. Bankrupt and declining companies are missing. I ran the same rule on historical S&P 500 members, with 11 broad sectors: 15.2% a year on all available members, 18.0% on only those on your list, 12.0% on those not on it. So the list adds about 3 points there, and probably more among small companies.

## Variations (2013–2026, 0.10% cost)

| Change | Return/yr | Sharpe |
|---|---:|---:|
| Base rule | 18.8% | 0.73 |
| 1+2+3 months | 13.1% | 0.56 |
| 3+6+12 months | 21.6% | 0.69 |
| Ordinary instead of residual momentum | 19.0% | 0.67 |
| No buffer (strict top 3 / top 3) | 18.3% | 0.72 |
| Every two weeks | 19.2% | 0.71 |
| 5 industries × 4 stocks (keep to top 8/8) | 18.8% | 0.77 |
| No industry step, 9 best stocks | 12.6% | 0.53 |
| 3 best industries, all their stocks | 14.2% | 0.64 |
| At least $1m traded per day | 19.7% | 0.72 |
| At least $20m traded per day | 12.6% | 0.53 |
| At least $50m traded per day | 17.3% | 0.61 |
| Only companies above $10bn today | 14.8% | 0.68 |

- Industry *and* stock selection together did better than either alone, unlike with 11 broad sectors. Narrow industries look like the right direction.
- 5×4 gave the same return with slightly less risk, and depends less on single stocks.
- Results swing between 12.6% and 19.7% with the trading-volume limit alone. That is noise, and a warning against trusting any single number.

## Next step

The open question is hindsight, and only data with delisted companies and historical F-Scores can settle it.
Otherwise, paper trade it, preferably as 5×4, and compare with SPY.

## Run it

Save the Börsdata export as `data/borsdata_list.csv`. Prices are expected in `data/bd_px.pkl` (`python download_borsdata.py`).

```bash
python borsdata_tests.py 0      # 0-7
python hindsight_test.py        # needs the S&P 500 data from README
python borsdata_current.py      # current ranking
```
