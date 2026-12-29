# Swedish momentum, run monthly with Claude and Montrose

**Status: first backtest done. Promising, but not proven enough to put real money on yet.**

Rules tested: once a month, rank Swedish stocks by the average of their 3, 6 and 12 month returns. Buy the
top 10, sell anything that drops out of the top 20, and skip stocks that trade less than 5 MSEK a day.

## Results, December 2016 to November 2025

After 0.35% cost per trade side, without dividends. Each row averages five different trade days in the month,
because a single trade day is mostly luck (see below).

| Variant | Yearly return | Volatility | Worst fall | Return range by trade day |
|---|---|---|---|---|
| **Your rules** | 11.3% | 28% | -57% | 7.0% to 13.7% |
| Only stocks with positive momentum (Antonacci) | 11.3% | 28% | -57% | 7.0% to 13.7% |
| **No new buys when the market is in a downtrend (Clenow)** | **12.6%** | 25% | -51% | 9.8% to 14.4% |
| Smaller positions in volatile stocks (Clenow) | 10.5% | 23% | -46% | 7.1% to 14.3% |
| 20% volatility target (Barroso & Santa-Clara) | 7.4% | 21% | -47% | 3.9% to 9.7% |
| All cash in a downtrend (Faber) | 5.3% | 22% | -53% | 0.9% to 7.6% |
| Volatility target and all cash | 3.5% | 17% | -44% | 0.5% to 5.8% |
| *Benchmark: all eligible stocks, equal weight, no costs* | 7.0% | 19% | -42% | 6.8% to 7.1% |

The OMX Nordic index (SEK, no dividends) returned 7.7% a year with a -31% worst fall, using month-end dates.

![Equity curve](results/equity.png)

The chart shows the month-end trade day only, which was one of the luckier days.

### What this says

- **There was an edge over the average stock**, about 4 percentage points a year. The month-end version beat 96%
  of 400 random 10-stock portfolios.
- **It is not statistically solid.** The t-stat for the month-end version is 1.2; about 2 is the usual minimum.
- **It hangs on a few winners.** Without its best 5 stocks (G5, Sinch, Hexatronic, Bonesupport, Stillfront) the
  month-end version falls from 13.8% to 2.6% a year.
- **Capital preservation is the weak point.** Every variant had a worst fall of more than 40%. Going to cash sold
  after the 2020 crash and missed the rebound.
- **Holding buys back in downtrends was the best protection here**, and it also lowers trading. It was picked after
  seeing the results, so treat it as a candidate to test on other data.

### Problems with the data

1. **Survivorship bias.** The archive holds only stocks still listed in November 2025. Bankruptcies and buyouts are
   missing, so absolute returns are probably too high. The benchmark has the same flaw, so the gap to it is the
   more useful number, though not free of bias.
2. **No market cap or fundamentals.** Daily turnover stands in for company size, and quality filters are untested.
3. **Splits and spin-offs** were not consistently adjusted. 75 were corrected by rule or by hand (`data.py`).
   Smaller ones may remain.
4. **Only nine years**, no dividends, and cash earns 0%. The market filter uses a Nordic index, not a Stockholm one.
5. **Incomplete First North coverage** (100 listings).

## Can it be automated?

| Step | Automated? | How |
|---|---|---|
| Fetch prices and fundamentals | Yes | Script against a data source, below |
| Rank, apply filters, decide trades | Yes | This code. Claude should run it, not pick stocks itself |
| Read current holdings | Yes | Montrose MCP |
| Sanity check: buyouts, profit warnings, odd data | Partly | Claude flags, you decide |
| Prepare orders | Yes | Montrose MCP prepares a ticket |
| **Approve orders** | **No** | Montrose requires you to approve every order yourself |
| Renew the Montrose connection | No | Sources disagree: every 7 or every 90 days |

A realistic month: a scheduled Claude run produces the trade list and prepares orders, then you spend a few minutes
approving them. Buyout targets need a manual rule, since a bid makes a stock rank high with no upside left.

Nordnet started a beta on 17 December 2026 where an AI can trade without approval for each order. It is limited to
selected customers. Approving by hand is the safer choice while the strategy is unproven.

## Data sources

| Source | Cost | Good for | Catch |
|---|---|---|---|
| [Nasdaq Nordic archive](https://github.com/kapitaali/nordic-eod-stock-data) | Free | This backtest | Ends November 2025, survivors only |
| Yahoo Finance (`yfinance`) | Free | Monthly live ranking | Unofficial, can break; few delisted stocks. Not tested here |
| Börsdata API | Pro+, listed at 59/month (currency not confirmed) | Live ranking, market cap, quality, 20 years | Ask whether delisted stocks are included |
| EODHD | Paid, one plan listed at about $54/month | Delisted stocks | Stockholm coverage not confirmed |

Free data is enough to run this monthly. A trustworthy backtest needs paid data that includes delisted stocks.

## Next steps

1. Rerun on Börsdata: real market cap, longer history, delisted stocks if available.
2. Test a quality filter (Piotroski, or your existing quality measures) and "no new buys in downtrend" on that data.
3. Split the portfolio over two or more trade days a month to reduce timing luck.
4. Paper trade for a few months before using real money.

## Run it

```bash
pip install -r requirements.txt
git clone --depth 1 https://github.com/kapitaali/nordic-eod-stock-data /path/to/data
python backtest.py --data /path/to/data   # variants, robustness, chart
python timing.py                          # trade-day averages, dependence on top stocks
python test_strategy.py
```

`data.py` loads and cleans prices, `strategy.py` holds the rules, and `results/` has all output, including every
monthly portfolio in `holdings.csv`. For Börsdata, only `data.py` needs a new loader.

## Sources

- Montrose MCP: [Montrose guide](https://www.montrose.io/blogg/montrose-mcp-koppla-portfoljen-till-ai),
  [FF News](https://ffnews.com/newsarticle/fintech/montrose-first-in-europe-to-let-customers-connect-their-portfolio-to-their-own-ai-interface),
  [Agent Broker Index](https://agentbrokerindex.com/p/montrose/)
- Nordnet beta: [Finance Magnates](https://www.financemagnates.com/forex/brokers/nordnet-lets-customers-ai-assistants-trade-stocks-without-approving-each-order/)
- Data: [Börsdata prices](https://borsdata.se/en/pricetable), [Börsdata API](https://borsdata.se/en/info/api/api_page),
  [EODHD delisted data](https://eodhd.com/financial-apis/landing-delisted/)
- Momentum crashes and volatility scaling: [Alpha Architect](https://alphaarchitect.com/volatility-management-momentum-crashes/)

The Antonacci, Clenow and Faber rules are implemented from general knowledge of their published work, simplified.
These pages were read through web search summaries, not in full. This is research, not financial advice.
