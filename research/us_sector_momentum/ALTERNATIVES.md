# Alternatives: which sector momentum method holds up?

*2 January 2027. Research, not investment advice. Background: [README](README.md), [Börsdata test](BORSDATA_LIST.md).*

## Conclusion

The best-supported method is the plainest one: **hold the three strongest broad sectors on 9–12 month momentum, check monthly, and sell a sector only when it falls out of the top six.**
It trades about once a year per position, which is why it survives costs.

- On hindsight-free industry data it returned 10.8% a year in 2000–2026 against 8.5% for the US market.
- With real ETFs the lead was smaller: 10.5% against 9.6% in 2002–2026. Since 2013 it has lagged slightly: 13.7% against 14.3%.
- A realistic expectation is **0–2% a year above the index, with long stretches behind it**. No version has a statistically reliable edge after 2000.

Suggested use: keep a broad index fund as the core and put at most half of the US equity part in the sector strategy.

## How it was tested

- Industry data: Ken French, daily, 1926 to October 2026, value-weighted, including delisted companies. 12 broad and 49 narrow industries.
- 1927–1999 was used for choosing, 2000–2026 for judging. About 200 settings were run in total.
- Signal at the close, trade at the next day's close, 0.10% cost per trade unless noted, cash earns T-bills.
- Several start days are averaged, because the start day alone matters a lot.

## Published methods compared

49 industries, 0.10% cost. Simple version of each rule.

| Method | 1927–1999 | 2000–2026 | Sharpe 2000– | Worst fall 2000– | 2013–2026 |
|---|---:|---:|---:|---:|---:|
| US market | 10.2% | 8.5% | 0.41 | −55% | 14.8% |
| 12-month industry momentum (Moskowitz & Grinblatt) | 15.6% | 12.5% | 0.56 | −59% | 16.0% |
| Residual industry momentum | 13.9% | 12.1% | 0.55 | −59% | 16.6% |
| 12–7 month momentum (Novy-Marx) | 15.5% | 10.5% | 0.47 | −59% | 15.8% |
| 3/6/9/12-month blend (similar to Faber) | 15.1% | 11.3% | 0.53 | −52% | 14.1% |
| 12-month momentum + market above 10-month average (Faber) | 13.3% | 10.9% | 0.60 | −24%* | 11.3% |
| Each industry above its own 10-month average, else cash | 9.8% | 7.7% | 0.57 | −21% | 8.6% |
| Channel trend following (Zarattini & Antonacci), max 200% | 15.1% | 5.7% | 0.34 | −25% | 4.5% |

\* Lucky start days. Depending on the start day the worst fall was −24% to −42%, and the return 8.8% to 13.1% a year.

**The best-known recent paper does not hold up.** [A Century of Profitable Industry Trends](https://cmtassociation.org/wp-content/uploads/2026/02/Dow-Winner-A-Century-of-Profitable-Trends.pdf) reports 18.2% a year since 1926.
That excludes trading costs. My version reproduces it without costs for the early decades.
The effect fits an old market feature: daily industry returns used to be positively autocorrelated (0.16 in 1964–1999) and no longer are (−0.03 since 2000).
The paper's own ETF test for 2005–2024 returned 7.7% a year against 10.0% for SPY. [A Columbia replication](https://arxiv.org/pdf/2412.14361v2) also found it failed out of sample.

## The recommended rule

Fixed before the ETF tests, and built to avoid depending on one lucky setting:

1. Score each sector as the average rank of three signals: 12-month momentum, 9-month momentum (both skip the latest month) and residual momentum.
2. Hold the top 3, equal weight. Keep a sector while it ranks in the top 6.
3. Split the money into four parts, each checked monthly in a different week. With small amounts, one monthly check is fine but adds luck.

| Always invested, top 3 | Strategy | Market | Worst fall, strategy / market |
|---|---:|---:|---:|
| 12 industries 1930–1999 | 12.6% | 10.1% | −74% / −80% |
| 12 industries 2000–2026 | 10.8% | 8.5% | −47% / −55% |
| 12 industries 2013–2026 | 15.9% | 14.8% | −35% / −34% |
| US sector ETFs (SPDR) 2002–2012, 0.05% cost | 6.6% | 4.0% | −53% / −55% |
| US sector ETFs (SPDR) 2013–2026, 0.05% cost | 13.7% | 14.3% | −35% / −34% |
| EU-listed iShares sector ETFs 2019–2026, 0.05% cost | 15.7% | 15.7% | −31% / −34% |
| EU-listed iShares sector ETFs 2019–2026, 0.40% cost | 15.0% | 15.7% | −31% / −34% |

- The 49-industry version beat the market in **every decade from the 1930s to the 2020s**.
- Patience needed (12 industries, since 2000): ahead in 63% of 1-year, 72% of 3-year and 82% of 10-year periods. Worst 3-year stretch: −7.6% a year against the market. Longest time below its relative peak: 11 years.
- Bootstrap, 12 industries since 2000: 94% chance that the return beats the market, 90% for the Sharpe ratio. Since 2013: 72% and 43%.
- 31 narrower State Street ETFs gave no improvement (14.3% vs 14.3% since 2013).

## Is the market filter worth it?

Hold cash, in thirds, when the market is below its 150, 200 and 250-day averages.

| 12 industries | Return | Volatility | Sharpe | Worst fall |
|---|---:|---:|---:|---:|
| 2000–2026, always invested | 10.8% | 20% | 0.52 | −47% |
| 2000–2026, with filter | 9.3% | 14% | 0.57 | −32% |
| 2013–2026, always invested | 15.9% | 19% | 0.78 | −35% |
| 2013–2026, with filter | 11.4% | 15% | 0.67 | −32% |

It lowers risk, and saved 2008 (−1% against −48% with 49 industries), but it has cost about 4.5% a year since 2013. Use it only if a −50% fall would make you sell. Holding fewer equities does a similar job more simply.

## With individual stocks

Three strongest sectors, stocks from historical S&P 500 members. SPY returned 14.3% in 2013–2026.

| 2013–2026, 0.10% cost | Return | Sharpe | Turnover |
|---|---:|---:|---:|
| SPY | 14.3% | 0.77 | – |
| 3 most traded stocks per sector | 15.2% | 0.73 | 1.1× |
| 5 most traded | 13.4% | 0.67 | 1.1× |
| 10 most traded | 13.9% | 0.71 | 1.1× |
| 3 with best residual momentum | 15.3% | 0.68 | 3.1× |
| 5 with best residual momentum | 15.1% | 0.69 | 2.6× |

Stocks added risk and no clear return, and these figures are flattered by missing delisted companies (see README). Sector ETFs are simpler.

## Ranking on 31 December 2026

| Rank | Sector | US ETF | EU-listed (iShares, London) | 12-month momentum, skipping December |
|---|---|---|---|---:|
| 1 | Health care | XLV | IUHC | 17.6% |
| 2 | Consumer staples | XLP | IUCS | 18.1% |
| 3 | Energy | XLE | IUES | 43.1% |
| 4 | Technology | XLK | IUIT | 14.3% |

SPY was 3.2% below its 150-day and 1.5% below its 200-day average, and level with its 250-day average.

## Limits

- All of this was designed by someone who knows how 2000–2026 turned out. The split by period reduces that problem but does not remove it.
- French industries cannot be bought directly. The ETF results are the better guide to what you would get.
- Returns are in dollars, before Swedish tax and the SEK/USD effect.
- US-listed ETFs are generally not sold to EU retail investors, so the EU-listed ones are the relevant choice. I did not verify each fund's availability at Avanza or Montrose.

## Run it

```bash
sh download.sh && python alt_download.py
python alt_tests.py 49 A          # published methods: 49|12, A-D
python alt_robust.py 49           # settings grid and walk-forward
python alt_final.py main 12       # main|luck|boot|decades, 49|12
python alt_etf.py spdr            # spdr|ssga|ucits|now (now = current ranking)
python alt_stocks.py 0            # 0|1, needs the README data
python alt_pain.py
```

## Follow-up: top 2 and top 3, two signals, 0.40% per trade

`python alt_sector_variants.py spdr|ucits|faber|now`. Equal parts, checked monthly, average of 7 start days. Cost is charged on every buy and every sell.

| US sector ETFs, 2013–2026 | Return | Sharpe | Worst fall | Turnover/yr | Range by start day |
|---|---:|---:|---:|---:|---:|
| SPY (no cost) | 14.3% | 0.77 | −34% | – | – |
| Top 2, 9+12m skipping last month, keep in top 4 | 13.6% | 0.69 | −35% | 1.6× | 11.0–15.7% |
| Top 3, 9+12m skipping last month, keep in top 6 | 12.8% | 0.68 | −35% | 1.0× | 11.3–13.7% |
| Top 2, 3+6+12m, keep in top 4 | 12.1% | 0.63 | −33% | 2.1× | 9.7–14.3% |
| Top 3, 3+6+12m, keep in top 6 | 12.2% | 0.66 | −35% | 1.3× | 10.9–13.7% |
| Top 2, 9+12m, strict | 9.7% | 0.49 | −34% | 3.4× | 8.8–11.0% |
| Top 3, 9+12m, strict | 10.7% | 0.57 | −32% | 2.8× | 9.4–11.8% |
| Top 2, 3+6+12m, strict | 7.1% | 0.37 | −34% | 4.7× | 5.2–8.0% |
| Top 3, 3+6+12m, strict | 9.5% | 0.52 | −33% | 3.5× | 8.2–10.8% |

Faber (2010) reproduced on his data (10 French sectors, 1/3/6/9/12-month blend, top 3, strict monthly):

| | US market | No cost | 0.40% per trade |
|---|---:|---:|---:|
| 1928–2009 (his sample) | 8.7% | 13.1% | 9.7% |
| 2010–2026 (after publication) | 14.1% | 15.0% | 11.2% |

The iShares sector ETFs trade on Xetra and were all buyable at Avanza on 2 January 2027: QDVE, QDVG, QDVH, QDVF, QDVK, 2B7D, 2B7C, 2B7B, 2B7A, IU5C. No S&P 500 real estate fund was found.

## Why it trails the index since 2013

`python alt_why.py`. Top 3, 9+12 months skipping the last, hold rule, US sector ETFs 2013–2026:

| Step | Return/yr |
|---|---:|
| S&P 500 | 14.3% |
| All sectors in equal parts (no selection) | 12.6% |
| Top 3 by momentum, no costs | 13.7% |
| Same, 0.40% per trade | 12.8% |

The largest drag is giving up the index's market-value weights (technology returned 20.4% a year), then costs. In 2002–2012 equal parts returned 5.9% against 4.0% for SPY, so the same feature helped.

## What if another 2008 comes?

`python alt_crash.py`. Top 3, 9+12 months skipping the last, hold rule, 0.40% per trade. Filter = cash in thirds when the market is below its 150/200/250-day averages.

| 12 industries, 10-year periods starting 1928 or later | Market | Momentum | Momentum + filter |
|---|---:|---:|---:|
| With a 40%+ fall: median return/yr | 7.1% | 7.3% | 7.7% |
| With a 40%+ fall: share beating the market | – | 73% | 76% |
| Largest fall under 30%: median return/yr | 14.5% | 16.7% | 12.6% |
| Largest fall under 30%: share beating the market | – | 94% | 14% |

The periods overlap heavily and contain only a handful of separate crashes, so the percentages overstate the certainty.

ETFs, October 2007 to August 2012: the market fell 55% and then returned to 0%. Momentum fell 49% and ended at +2%. With the filter it fell 4% and ended at +26%.
In 2020 the filter lost: −15% over the crash and recovery, against +1% for the market.

## Against the asset rotation (`Claude/gtaa`, branch `claude/magical-planck-oboy32`)

`python alt_vs_rotation.py DIR`, where DIR is a copy of `Claude/gtaa` with its price cache built. In SEK, 0.40% per trade, average of ten start days.
Rotation = both halves as in `RULES.md`, with the older US funds that stand in for the ETFs. Sector momentum = top 3, 9+12 months skipping the last, hold rule.

| | S&P 500 | Rotation | Sector momentum | Sectors + filter | Half S&P 500, half rotation |
|---|---:|---:|---:|---:|---:|
| Feb 2000 – 2026, return/yr | 8.9% | 10.6% | 9.3% | 8.4% | 10.0% |
| Feb 2000 – 2012 | −0.4% | 8.7% | 1.6% | 3.9% | 4.5% |
| 2013 – 2026 | 18.3% | 12.3% | 16.9% | 12.7% | 15.4% |
| Return/volatility, 2000 – 2026 | 0.69 | 0.91 | 0.69 | 0.67 | 0.89 |
| Worst fall | −52% | −26% | −46% | −32% | −36% |
| Oct 2007 – Mar 2009 | −37% | +18% | −28% | +35% | −11% |
| 2007 – 2012 replay, then the 2013 – 2026 pace, per year | 9.4% | 10.9% | 9.2% | 9.5% | 10.6% |

The rotation's second half includes Nasdaq 100, chosen with hindsight. Without it: 10.4% for 2000–2026 and 11.8% since 2013.
Every 10-year period starting after March 2009 favoured the S&P 500 over the rotation.

## US index and rotation at different weights

`python alt_index_weights.py DIR long|etf`. SEK, 0.40% per trade, back to the chosen weights each March, average of ten start days. Each cell: return per year / volatility / worst fall.

| S&P 500 | Rotation | Apr 1997 – 2026 | Apr 1997 – 2012 | 2013 – 2026 |
|---:|---:|---:|---:|---:|
| 0% | 100% | 11.9% / 12.2% / −26% | 11.6% / 13.0% / −24% | 12.3% / 11.2% / −24% |
| 10% | 90% | 11.9% / 11.9% / −26% | 11.1% / 12.6% / −25% | 12.9% / 11.1% / −25% |
| 20% | 80% | 11.9% / 11.8% / −28% | 10.5% / 12.4% / −27% | 13.5% / 11.1% / −25% |
| 30% | 70% | 11.9% / 11.8% / −30% | 9.9% / 12.4% / −30% | 14.1% / 11.2% / −26% |
| 40% | 60% | 11.8% / 11.9% / −33% | 9.2% / 12.4% / −33% | 14.7% / 11.4% / −26% |
| 50% | 50% | 11.7% / 12.2% / −36% | 8.6% / 12.6% / −36% | 15.3% / 11.6% / −27% |
| 60% | 40% | 11.6% / 12.5% / −39% | 7.9% / 12.9% / −39% | 15.9% / 11.9% / −27% |
| 70% | 30% | 11.5% / 12.9% / −42% | 7.2% / 13.3% / −42% | 16.5% / 12.2% / −28% |
| 80% | 20% | 11.3% / 13.4% / −45% | 6.4% / 13.9% / −45% | 17.1% / 12.7% / −29% |
| 90% | 10% | 11.1% / 14.0% / −49% | 5.7% / 14.6% / −49% | 17.6% / 13.1% / −29% |
| 100% | 0% | 11.0% / 14.6% / −52% | 4.9% / 15.3% / −52% | 18.2% / 13.6% / −30% |

With the ETFs that can be bought (2013–2026): 0% index 12.0% / 11.2% / −21%, 50% index 15.2% / 11.7% / −25%, 100% index 18.2% / 13.6% / −30%. Older US funds fill in before some of the ETFs started.
At 0.25% per trade the rotation alone returned 12.4% for 1997–2026 and 12.7% for 2013–2026.

## The full plan with 20% in the S&P 500

`python alt_plan_index.py DIR FRENCH`. SEK, 0.40% per trade, back to target each March, average of ten start days, April 1997 to October 2026.
European momentum and value portfolios less 2 points a year stand in for the Swedish share lists, so the two share parts are an approximation.

| S&P 500 / rotation / momentum / value | Return | Volatility | Worst fall | 1997–2012 | 2013–2026 | Oct 2007 – Mar 2009 |
|---|---:|---:|---:|---:|---:|---:|
| 0 / 70 / 15 / 15 (today) | 12.3% | 11.4% | −29% | 11.6% | 13.1% | −3% |
| 10 / 60 / 15 / 15 | 12.2% | 11.3% | −29% | 11.0% | 13.6% | −8% |
| 20 / 50 / 15 / 15 | 12.2% | 11.4% | −30% | 10.4% | 14.2% | −14% |
| 30 / 40 / 15 / 15 | 12.1% | 11.6% | −31% | 9.7% | 14.8% | −19% |
| 20 / 56 / 12 / 12 | 12.2% | 11.4% | −29% | 10.4% | 14.1% | −10% |
| 20 / 70 / 5 / 5 | 12.1% | 11.6% | −28% | 10.5% | 13.9% | −1% |
| S&P 500 only | 10.9% | 14.7% | −52% | 4.9% | 18.2% | −37% |

If the rotation earns 2 points a year less than tested, 20 / 50 / 15 / 15 returns 11.1% and today's plan 10.8%.
