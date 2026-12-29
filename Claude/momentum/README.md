# Swedish momentum, run monthly with Claude and Montrose

**Status: tested on four markets. Suitable for paper trading, not yet for a large share of real money.**

Rules tested: once a month, rank Swedish stocks by the average of their 3, 6 and 12 month returns. Buy the
top 10, sell anything that drops out of the top 20, and skip stocks that trade less than 5 MSEK a day.

## Conclusions so far

1. **The momentum rule looks real but modest.** It beat the average stock in all four markets tested.
2. **No tested rule keeps worst falls small.** Sweden still fell about 50% whatever the rules.
3. **Best simple version:** your rules, plus no new buys while the market is below its 10-month average, plus
   splitting the portfolio over two trade days a month. Keep the drawdown you can stand by limiting how much of your
   money goes in.
4. **Fancier versions failed when tested on other markets.** Do not add them.

## The four-market test

Ideas were chosen on Swedish data, then tested on markets that had no part in choosing them. After 0.35% cost per
trade side, averaged over several trade days. Cash earns 0%.

| Yearly return / worst fall | Sweden 2016-25 | Denmark, Finland, Norway 2016-25 | Helsinki 2001-23 | Europe large caps 2001-26 | Average |
|---|---|---|---|---|---|
| **Your rules** | 13.6% / -53% | 14.7% / -40% | 11.5% / -67% | 11.7% / -56% | 12.8% / -54% |
| **+ no new buys in downtrend** | 13.3% / -51% | 9.0% / -40% | 12.7% / -49% | 13.5% / -38% | 12.1% / -45% |
| + half cash in downtrend | 10.0% / -53% | 9.9% / -34% | 12.1% / -47% | 11.3% / -40% | 10.9% / -43% |
| + all cash in downtrend | 5.8% / -54% | 4.9% / -37% | 12.3% / -36% | 10.5% / -40% | 8.4% / -42% |
| *Average stock, no costs* | 7.0% / -42% | 5.2% / -36% | 7.7% / -64% | 9.0% / -54% | 7.2% / -49% |

Source: `results/choose.txt` (trade days 0, 5, 10 and 15 before month end). Other files use other sets of trade days,
so the same rule can differ by a point or two. That is the timing noise described below.

### Which ideas survived

| Idea | Sweden | Other three markets | Verdict |
|---|---|---|---|
| No new buys in downtrend (Clenow) | Helped slightly | Much smaller falls in two, lower return in one | **Use** |
| Two trade days a month (Hoffstein) | Less luck | Less luck in all | **Use** |
| Hold 20 instead of 10 | Less luck, lower return | Same | Optional |
| Half cash in downtrend (Faber) | Cost return | Smaller falls in all three | Optional |
| Residual momentum (Blitz) | Clearly better | Better in one, worse in two | Unproven |
| Smooth climbers (frog in the pan) | Best of all | **Worse in all three** | Drop, a fluke |
| Trailing stop 15% (Han) | Lower return | Lower return in all | Drop |
| Drop volatile or "lottery" stocks | Much lower return | Not tested | Drop |

A "robust" stock picker (smooth climbers plus residual momentum, hold 15) was fixed before the other markets were run.
It did worse than your plain rules in all of them, so it was dropped.

As a final overfitting check, 15 rule sets were ranked on three markets and the winner tested on the fourth. The winner
ranked from 3rd to 14th of 15. **Further tuning on this data would be fitting noise.**

### Trend filters over 40 years

On OMXS30 itself, 1987-2026, moving to cash below the 10-month average cut the worst fall from -73% to -38%, with about
the same return (8.8% against 8.4%). Since 2016 it gave 4.4% against 7.3%, because crashes were short and rebounded
quickly. A trend filter is insurance against long bear markets: it pays rarely and costs a little otherwise.

### Position size is the reliable control

| Your rules, share of money kept in cash | Average yearly return | Average worst fall |
|---|---|---|
| 0% | 13.0% | -54% |
| 30% | 9.5% | -41% |
| 50% | 7.0% | -31% |

## Why results vary so much with the trade day

- **Ten stocks is very few.** A top-10 stock's monthly return differs from the average stock's by about 15 percentage
  points (one standard deviation).
- **Most picks do not beat the average.** Only 48% of stock-months did. The profit comes from a few big winners, so
  catching or missing one changes the result.
- **Small differences grow.** Portfolios traded 10 trading days apart share about 8 of 10 stocks. The other two are
  enough to separate them over the years.
- **The ranking is weak in the middle.** The edge sits mostly in ranks 1-5 (+0.6% a month), then 6-10 (+0.2%), then
  almost nothing. Those differences are not statistically certain either.
- **Nine years is too short.** The portfolio strays about 20% a year from the average stock, so a nine-year average has a
  95% margin of about +-13 points a year. At this gap it would take about 55 years to be sure on Swedish data alone.

**Is it a missing quality filter?** Probably not the main cause. The randomness comes from holding few, very volatile
stocks. Quality could still help, but this data has no fundamentals, so that is untested. As a rough substitute, removing
the most volatile stocks removed the big winners and lowered the return.

## Weaknesses

1. **Survivorship bias.** All four markets contain only companies that survived. Absolute returns are probably too high.
   Comparisons between rules are more reliable. Each 1% of holdings a year that went to zero would cost about 1 point.
2. **Long slumps.** From November 2021 to October 2023 the strategy fell 53%, the average stock 40% and the Nordic index
   13%. That was mostly a small-company slump, which the Nordic index did not show, so the filter reacted poorly.
3. **Fast crashes.** In February-March 2020 it fell 38%. A monthly rule cannot react to that.
4. **Dependence on a few stocks.** In one Swedish run, removing the best five cut the return from 13.8% to 2.6%.
5. **The edge is not certain in any single market.** t-stats against the average stock are 1.3, 2.1, 1.8 and 1.3.
6. **Data limits.** No dividends for the Nordic archive, turnover instead of market cap, and 75 splits and spin-offs
   corrected by rule or by hand in the Swedish data.

A public "Fama-French" file was also found but rejected: it held returns for months after its own last update.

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

## Data and the monthly routine

Börsdata Premium (listed at 10 a month, currency not confirmed) covers the Nordics and can export the screener to Excel
or CSV. Their pages disagree on whether the limit is 8 or 30 columns. That is enough for this strategy. The API needs Pro+.

Each month, export every Swedish company, not only the winners, with:

- name, ticker and list
- market cap
- 3, 6 and 12 month price change
- F-score, return on equity or similar quality measures
- price and, if available, daily turnover

**Keep every export.** Saved month by month, they become a history that includes companies that later disappear, which is
what the free data lacks. It also allows an honest quality test later.

| Source used here | Cost | Covers | Catch |
|---|---|---|---|
| [Nasdaq Nordic archive](https://github.com/kapitaali/nordic-eod-stock-data) | Free | Sweden, Denmark, Finland, Norway 2015-25 | Survivors only |
| [Helsinki stocks](https://www.kaggle.com/datasets/veetikoivuniemi/omx-helsinki-pi-omxhpi-stocks) | Free | 2000-23 | Survivors only |
| [European stocks](https://www.kaggle.com/datasets/benjaminpo/finance-dataset-eu) | Free | Large caps, to December 2026 | Survivors, only 8 Swedish |
| [OMXS30](https://www.kaggle.com/datasets/williambrjesson/omxs30-1986-2026) | Free | 1986-2026 | Index only |

## Next steps

1. Send one Börsdata screener export, so a monthly script can be built around its real columns.
2. Paper trade: your rules, no new buys in downtrend, two trade days a month.
3. Test quality once enough exports are saved.

## Run it

```bash
pip install -r requirements.txt
python backtest.py --data <nasdaq archive>      # Swedish base case and robustness
python timing.py                                # effect of trade day, dependence on top stocks
python research.py                              # 15 ideas from the literature, causes of randomness
python validate.py --nordic <nasdaq archive> --helsinki <OMXHPI folder> --europe <stocks_eu/1d folder>
python choose.py                                # simple rule sets, overfitting check
python trend_index.py <OMXS30 xlsx>             # trend filters on the index since 1987
python test_strategy.py
```

## Sources

- Montrose MCP: [Montrose guide](https://www.montrose.io/blogg/montrose-mcp-koppla-portfoljen-till-ai),
  [FF News](https://ffnews.com/newsarticle/fintech/montrose-first-in-europe-to-let-customers-connect-their-portfolio-to-their-own-ai-interface),
  [Agent Broker Index](https://agentbrokerindex.com/p/montrose/)
- Nordnet beta: [Finance Magnates](https://www.financemagnates.com/forex/brokers/nordnet-lets-customers-ai-assistants-trade-stocks-without-approving-each-order/)
- Data: [Börsdata prices](https://borsdata.se/en/pricetable), [Börsdata API](https://borsdata.se/en/info/api/api_page),
  [EODHD delisted data](https://eodhd.com/financial-apis/landing-delisted/)
- Momentum crashes and volatility scaling: [Alpha Architect](https://alphaarchitect.com/volatility-management-momentum-crashes/)

- Timing luck: [Newfound Research](https://blog.thinknewfound.com/tag/rebalance-timing-luck/),
  [Quantpedia on tranching](https://quantpedia.com/the-tranching-dilemma/)
- Stop-losses: [Alpha Architect](https://alphaarchitect.com/2016/08/taming-the-momentum-roller-coaster-fact-or-fiction/),
  [CXO Advisory](https://www.cxoadvisory.com/technical-trading/stop-losses-to-avoid-stock-momentum-crashes/)
- Residual momentum: [Blitz, Huij, Martens](https://repub.eur.nl/pub/22252), [Swedish thesis](https://gupea.ub.gu.se/server/api/core/bitstreams/d5a80c6f-4c44-4009-a0de-8e95370185f8/content)
- Quality: [Quality Minus Junk](https://research-api.cbs.dk/ws/portalfiles/portal/60211462/lasse_heje_pedersen_et_al_quality_minus_junk_publishersversion.pdf)
- Börsdata: [export](https://borsdata.se/en/info/dataexport/financial-reportdata-to-excel)

The Antonacci, Clenow and Faber rules are implemented from general knowledge of their published work, simplified.
These pages were read through web search summaries, not in full. This is research, not financial advice.
