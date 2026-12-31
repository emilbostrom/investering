# Swedish momentum, run monthly with Claude and Montrose

**Status: tested on four markets. Suitable for paper trading, not yet for a large share of real money.**

Rules tested: once a month, rank Swedish stocks by the average of their 3, 6 and 12 month returns. Buy the
top 10, sell anything that drops out of the top 20, and skip stocks that trade less than 5 MSEK a day.

## Conclusions so far

1. **The momentum rule looks real but modest.** It beat the average stock in all four markets tested.
2. **No tested rule keeps worst falls small.** Sweden still fell about 50% whatever the rules.
3. **Best simple version:** check monthly, hold 10, sell below rank 30, no new buys while the market is below its 10-month average, and
   split the portfolio over two trade days a month. Keep the drawdown you can stand by limiting how much of your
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

## Trading more often, and selling gradually

Average of the four markets, five start days each, 0.35% cost per trade side (`frequency.py`).

| Rule | Return before costs | After costs | Orders a year |
|---|---|---|---|
| **Monthly, sell below 20 (your rule)** | 13.8% | 12.5% | 41 |
| Quarterly, sell below 20 | 13.4% | 12.5% | 29 |
| Every 2 weeks, sell below 20 | 14.2% | 12.7% | 48 |
| Weekly, sell below 20 | 13.8% | 12.0% | 54 |
| Daily, sell below 20 | 12.3% | 10.2% | 65 |
| Monthly, sell below 10 | 12.6% | 9.9% | 79 |
| **Monthly, sell below 30** | 14.1% | 13.1% | 30 |
| Monthly, sell below 40 | 13.8% | 13.0% | 24 |
| **Monthly, sell in quarters from rank 15 to 30** | 14.8% | 13.7% | 41 |
| Weekly, sell in quarters from rank 15 to 30 | 13.1% | 11.6% | 72 |
| Monthly, weight follows rank | 12.2% | 9.4% | 301 |
| Weekly, weight follows rank, move 25% each time | 11.9% | 9.6% | 1,211 |

- **More frequent trading adds nothing, even before costs.** The signal covers 3 to 12 months and ages slowly: ranks
  that were two weeks or a month old did as well as fresh ones.
- **A wide gap between the buy and sell ranks matters most.** Selling below 10 was clearly worse (t = -3.1). Selling
  below 30 or 40 was as good as below 20, with fewer orders.
- **A gradual exit is about as good as a cliff.** Selling in quarters came out about 1 point better and was ahead in all
  four markets, but the difference is not statistically reliable (t = 1.6). Nearby settings gave 12.2% to 13.8%.
- **Fully continuous weights were clearly worse.** They keep trimming winners, and the winners make the profit.
- Weekly checks reduced the worst fall by about 2 points on average. That does not pay for the extra trades.

**Recommendation:** stay monthly and widen the exit to rank 30, all at once or in steps.

Research agrees on the main points. Novy-Marx and Velikov found that a gap between buying and selling ranks is the most
effective way to cut costs. Garleanu and Pedersen showed that with costs you should move only part of the way to the
target, and more slowly when costs are high; that theory assumes costs that grow with trade size, which hardly applies to
a small account. Gutierrez and Kelley found that extreme weekly moves tend to reverse briefly before momentum resumes,
which is a reason not to react weekly.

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
2. Paper trade: hold 10, sell below rank 30, no new buys in downtrend, two trade days a month.
3. Test quality once enough exports are saved.

## Run it

```bash
pip install -r requirements.txt
python backtest.py --data <nasdaq archive>      # Swedish base case and robustness
python timing.py                                # effect of trade day, dependence on top stocks
python research.py                              # 15 ideas from the literature, causes of randomness
python validate.py --nordic <nasdaq archive> --helsinki <OMXHPI folder> --europe <stocks_eu/1d folder>
python choose.py                                # simple rule sets, overfitting check
python frequency.py                             # how often to trade, how to exit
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
- Trading costs and frequency: [Novy-Marx and Velikov](https://rpc.cfainstitute.org/research/financial-analysts-journal/2019/ip-v4-n1-4-comparing-cost-mitigation-techniques),
  [Garleanu and Pedersen](https://www.nber.org/papers/w15205),
  [Gutierrez and Kelley](https://ideas.repec.org/a/bla/jfinan/v63y2008i1p415-447.html),
  [FTSE Russell](https://www.lseg.com/en/insights/ftse-russell/momentum-factor-does-it-pay-to-rebalance-more-frequently)
- Montrose fees: [ISK-guiden](https://isk-guiden.se/maklare/montrose/)
- Quality: [Quality Minus Junk](https://research-api.cbs.dk/ws/portalfiles/portal/60211462/lasse_heje_pedersen_et_al_quality_minus_junk_publishersversion.pdf)
- Börsdata: [export](https://borsdata.se/en/info/dataexport/financial-reportdata-to-excel)

The Antonacci, Clenow and Faber rules are implemented from general knowledge of their published work, simplified.
These pages were read through web search summaries, not in full. This is research, not financial advice.

## Monthly list from a Börsdata export

    python monthly.py export.csv --held "Yubico,Sectra" --amount 100000

The export needs Börsdata ID, name and the 3, 6 and 12-month returns. Trading volume, market value and F-Score are read from
Börsdata when those columns hold real values. If they say "-Premium-", they come from Yahoo Finance, and the F-Score is
calculated from the last two annual accounts.

Rules used by default: residual momentum over 12 months without the latest, at least 5 MSEK traded per day, one share class per company, own 10, sell
below rank 30, no new buys while OMXSPI is below its 10-month average, and no new buys with an F-Score of 0-3. A low F-Score
does not force a sale. A share with missing accounts is flagged, not removed.

- **Prefer Börsdata's F-Score.** On 71 companies the score calculated from Yahoo was the same as Börsdata's for 23% and within one point
  for 55%, so it is a poor substitute. (The comparison only held companies with at least 4 from Börsdata.)
- Do not filter the export on F-Score: a share you own that drops below the limit would go missing instead of being kept.
- The F-Score rule has **not been backtested**: Yahoo's account history is too short.
- The script places no orders. `tickers.csv` stores the Yahoo ticker for each company. Tickers are matched by comparing Yahoo's
  returns with Börsdata's, and can be corrected by hand.
- Do not commit the export, it is Börsdata's data.

## Different weights? (`sizing.py`, `../gtaa/sizing_whole.py`, `../value/sizing_value.py`)

Eleven ways to size the shares, four markets, five start days, after costs. Averages of the four markets:

| | Return | Volatility | Return/volatility | Worst fall | Replaced per year |
|---|---|---|---|---|---|
| Equal at purchase (chosen) | 12.2% | 22.0% | 0.64 | -47% | 107% |
| Trim above 15% | 12.2% | 21.2% | 0.65 | -45% | 112% |
| Inverse volatility, at purchase | 11.7% | 20.5% | 0.64 | -44% | 104% |
| Inverse volatility, every month | 12.0% | 20.0% | 0.67 | -43% | 181% |
| Least volatile mix, every month | 12.5% | 19.5% | 0.70 | -42% | 183% |

- With 70% in the rotation, the best of them lowers the volatility of the whole portfolio from 10.8% to 10.4%. In a bootstrap it beat equal weights in
  63-88% of the draws, before allowing for it being the best of ten alternatives. Not worth the extra work for now.
- Resetting to equal weights every month and giving the strongest shares more were no better than equal weights at purchase.
- Trending value, May 2023-December 2026: inverse volatility at purchase lowered volatility from 17.5% to 16.8%. Far too short to rely on.

Minervini's trend template and an 8% trailing stop (`minervini.py`) cut the return from 12.2% to 6.9% and 5.5% a year, average of four markets. After a
stop the money waits for the next monthly check, unlike in his own trading. A 25% stop gave 11.1% with a smaller worst fall (-38% against -47%).

## Other ways to measure momentum (`slope.py`, `../gtaa/slope_rotation.py`)

Same rules, only the ranking differs. Average of four markets, after costs:

| | Return | Volatility | Return/volatility | Worst fall |
|---|---|---|---|---|
| Gain over 3, 6 and 12 months (chosen) | 12.2% | 22.0% | 0.64 | -47% |
| Slope of the curve | 12.3% | 22.3% | 0.64 | -49% |
| Slope x smoothness (Clenow) | 12.5% | 22.2% | 0.65 | -48% |
| Gain without the biggest day | 12.4% | 21.4% | 0.66 | -45% |
| Residual momentum | 12.7% | 20.2% | 0.70 | -44% |

- Residual momentum is the best candidate, but its lead (0.08, 5-95% range -0.02 to 0.18) could be luck, it lowered the return in Europe and Helsinki,
  and it needs daily prices for every share.
- Among the 30 strongest shares, those whose gain came mostly from one day did not reliably do worse over the next three months (-1.0, +0.9, 0.0 and -0.6
  points in the four markets, none beyond chance).
- Rotation: slope is within 0.5 points of the gain over 1997-2026, better before 2010 and worse after. With the real ETFs it was better.

## Residual momentum is now the ranking (chosen 31 December 2026)

`residual_check.py`, all markets, five start days, after costs:

| | Return | Volatility | Return/volatility | Worst fall |
|---|---|---|---|---|
| Gain over 3, 6 and 12 months (before) | 12.2% | 22.0% | 0.64 | -47% |
| **Residual, 12 months without the latest (now)** | 13.1% | 20.0% | 0.72 | -44% |
| Residual, 9 months without the latest | 12.5% | 19.4% | 0.71 | -42% |
| Residual, beta from two years | 12.7% | 20.1% | 0.70 | -44% |
| Same, market not removed | 12.9% | 20.4% | 0.69 | -46% |
| Residual, latest month included | 11.8% | 20.2% | 0.66 | -45% |
| Residual, 3, 6 and 12 months | 9.8% | 19.2% | 0.60 | -44% |
| Residual, 6 months | 7.9% | 18.8% | 0.52 | -46% |

- Better return per volatility in all four markets and in 95% of bootstrap draws, a higher return in 75%. The return was lower in Europe and Helsinki.
- It depends on the long window: with 3, 6 and 12 months or 6 months it is worse than before. Most of the gain comes from dividing by volatility and skipping
  the latest month, less from removing the market.
- New data, November 2025 to December 2026, Sweden: +2.6% against -8.0%.
- Among cheap shares (`--cheap`, weak five-year return as a stand-in) it was better in all four markets.
- Live scores rank shares like the backtest does (rank correlation 0.99, 9.4 of the ten strongest the same in Sweden).
- `monthly.py --rank gain` gives the old ranking. The export must hold every share that trades over 5 MSEK a day, the weak ones too: they make up the market.

### Sweden since 2001 (`sweden_long.py`, `residual_check.py --sweden 5`)

Yahoo prices with dividends for 500 of today's Swedish shares, July 2001 to December 2026, over 5 MSEK a day (40 shares in 2001, 208 in 2026), after costs:

| | 2001-2026 | 2001-2008 | 2009-2015 | 2016-2026 | Volatility | Worst fall |
|---|---|---|---|---|---|---|
| Gain over 3, 6 and 12 months | 13.6% | 14.5% | 22.4% | 7.7% | 23.4% | -48% |
| Residual, 12 months without the latest | 16.0% | 15.2% | 21.7% | 13.0% | 21.4% | -47% |
| All these shares, no costs | 11.1% | 4.2% | 21.8% | 9.5% | 20.5% | -61% |

Residual momentum was better in 16 of 26 years, with a better return per volatility in all three periods. Its higher return came mainly from 2016 on. Companies that
left the exchange are missing, so all the returns are too high, the more so the further back. The F-Score rule is in no backtest: there is no free history of it.

### Why Börslabbet's backtests are higher (`why_borslabbet.py`)

[Their study](https://borslabbet.se/borslabbets-strategier/) reports 31.3% a year for momentum, 2001-2021, quarterly. Swedish shares from Yahoo, average of five trade days:

| | July 2001-2021 | 2022-2026 |
|---|---|---|
| Our old ranking, after costs, over 5 MSEK a day | 19.2% | -7.2% |
| No costs | 20.2% | -6.2% |
| Also always buy and swap to the top 10 each quarter | 18.1% | -3.9% |
| Also shares trading over 1 MSEK a day | 27.2% | -10.7% |
| Also over 0.5 MSEK a day | 29.8% | -11.4% |

The gap is mostly smaller companies in a period that ended at the top. Their F-Score filter and market value limit are not copied. Missing companies flatter both.

### Börslabbet's real momentum portfolio (`borslabbet_live.py`, `borslabbet_portfolio.py`)

[Their page](https://borslabbet.se/backtest-av-borslabbets-momentumportfolj/) shows +61.9% from January 2025 to December 2026, the exchange +31.5%. From 2022 to 2024 their long chart falls
about 20%. Our copy (own 10, sell below 20, 0.5% per swap, over 2,000 MSEK, no financials, F-Score from yearly accounts) over the same two years:

| F-Score limit | None | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|
| Month end | -16% | -8% | 7% | 20% | 19% |
| Six trading days, lowest to highest | -28 to -3% | -18 to 2% | 3 to 27% | 20 to 55% | -37 to 25% |

The monthly correlation with their portfolio is 0.8 with a limit, 0.6 without. So a stricter limit explains part of the gap, but they don't publish theirs. From May 2023
to 2024 no limit did best (39% against 10-12%). Our yearly scores are cruder than Börsdata's. No rule is changed.

### A lower trading limit for a small portfolio (`liquidity_check.py`, `liquidity_stress.py`)

Rules in force, only the limit changed, 0.35% per trade, return a year:

| MSEK a day | Sweden 2001-26 | 2001-08 | 2009-15 | 2016-21 | 2022-26 | Nordic 2016-25 | Helsinki 2001-23 |
|---|---|---|---|---|---|---|---|
| 5 | 16.0% | 15.2% | 21.7% | 22.7% | 2.3% | 10.4% | 6.4% |
| 2 | 18.0% | 18.2% | 27.6% | 23.5% | -0.1% | 12.4% | 7.7% |
| 1 | 18.9% | 19.0% | 30.5% | 22.0% | 0.8% | 13.4% | 10.8% |
| 0.5 | 20.2% | 22.0% | 30.5% | 24.6% | 0.3% | 15.3% | 13.2% |

- Costs do not stop it: with each share's own gap between bid and ask, a trade costs 0.27% at 5 MSEK and 0.36% at 1 MSEK. Volatility and worst falls are no higher.
- The gain is before 2016, where the missing companies matter most. With the F-Score rule since May 2023 a lower limit was worse (5.9% at 5, 2.5% at 1).
- Among cheap shares it helped in Sweden but hurt in Helsinki and the other Nordic markets.
- No rule is changed.
