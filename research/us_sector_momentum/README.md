# US sector + residual momentum: research and backtest

*1 January 2027. Research, not investment advice.*

**Follow-ups:** [the rule on the Börsdata list](BORSDATA_LIST.md) · [alternative methods compared, 1926–2026](ALTERNATIVES.md)

## Conclusion

1. **The idea as first stated did not work.** Ranking on 2 weeks + 1 month + 3 months, taking the 3 strongest sectors and the 3 strongest stocks in each, and trading every two weeks lagged the S&P 500 by about 7 points a year in 2013–2026 (7.2% vs 14.3%), at only 0.10% cost per trade. It also lagged at zero cost.
2. **The horizon and turnover are the problem, more than the 3×3 structure.** Ranking on 3 + 6 + 12 months, trading monthly, and only selling when a holding clearly drops in rank raised the result to 14.5% a year and cut turnover from 21× to 4.5×.
3. **Even the better version only matched the S&P 500**, with more volatility (20% vs 17%). No variant has a statistically reliable edge over an equal-weighted portfolio of the same stocks.
4. **Recommendation:** do not fund the two-week version. If you want to pursue the idea, paper trade the version in section 5 alongside an index fund, and treat it as a small satellite position.

## 1. What The Setup Factory does

Read from its public posts. The portfolio rules and most reports are behind a paywall.

- It ranks 50+ *themes* (semis, quantum, cybersecurity, gold miners, space), not the 11 broad sectors. It looks at relative strength and whether that strength is accelerating. The lookback periods are not public.
- Each stock is ranked against its own theme, which is close in spirit to residual momentum.
- It says [finding the right theme matters more than finding the theme's top stock](https://thesetupfactory.substack.com/p/trend-fatigue-d1a), and prefers stocks with large daily ranges.
- It is **discretionary**: chart entries, staged selling on the 5/10/21-day averages, and cash up to about 50%.
- The longer-term portfolio uses *weekly* charts, holds roughly 10 stocks and aims to hold for longer. That is not a mechanical two-week rotation.
- [Self-reported return](https://thesetupfactory.substack.com/p/the-momentum-leaders-portfolio-june): +80% from 12 June 2025 to the June 2026 report, beating the Nasdaq by 50 points. The same post describes a large giveback when semiconductors reversed. This is one unaudited year, concentrated in the AI trade, so it cannot show that the method works across markets.

## 2. What the literature says

| Topic | Finding | What it means here |
|---|---|---|
| Industry momentum | [Strongest at one month](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:4:p:1249-1290) in Moskowitz & Grinblatt (1999) | Supports your short *sector* horizon, in old data |
| After costs | One-month industry momentum earned 0.93%/month before costs and **−0.29% after**. Ordinary momentum kept 0.68%, or 0.85% with a hold buffer ([Novy-Marx & Velikov](https://www.nber.org/papers/w20721.pdf), working paper) | Turnover decides the outcome |
| Short-term *stock* momentum | One-month winners tend to **reverse**. The exception is [heavily traded stocks](https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:3:p:1480-1526.) (Medhat & Schmeling 2022) | Do not rank stocks on 2–4 weeks |
| Residual momentum | [About double the Sharpe ratio](https://repub.eur.nl/pub/22252) of ordinary momentum, from lower risk rather than higher return (Blitz, Huij & Martens 2011) | Good choice, but it was built on 12 months skipping the latest one |
| Short-term residual returns | Residual returns over one month [reverse](https://econpapers.repec.org/RePEc:eee:finmar:v:16:y:2013:i:3:p:477-504), more cleanly than raw returns (Blitz et al. 2013) | **Residual + a 2–4 week lookback bets against the evidence** |
| Crashes | Momentum crashes come [after market falls, when volatility is high](https://www.nber.org/system/files/working_papers/w20439/w20439.pdf) and the market rebounds | Reduce exposure in those conditions |
| Smooth vs jumpy | Momentum is stronger when gains came [in many small steps](https://www3.nd.edu/%7Ezda/Frog.pdf) | Avoid one-day wonders |
| Lottery stocks | The stocks with the largest single-day gains later [lag by over 1%/month](https://www.nber.org/papers/w14804.pdf) | Avoid recent spikes |

Read in full text: Novy-Marx & Velikov only. The others rest on abstracts and search summaries. The 12-month/36-month details of the residual method are from general knowledge, because the paper's PDF was not accessible.

## 3. Backtest results

Signal at the close, trade at the next day's close. "vs equal weight" compares with an equal-weighted portfolio of the same stocks. Turnover is how many times the portfolio is replaced per year. A t-value below about 2 is not distinguishable from luck.

**S&P 500 stocks, 2013–2026, 0.10% cost per trade**

| Strategy | Return/yr | Volatility | Sharpe | Worst fall | vs equal weight (t) | Turnover |
|---|---:|---:|---:|---:|---:|---:|
| S&P 500 (SPY) | 14.3% | 17% | 0.77 | −34% | +0.5 (0.3) | – |
| Equal weight, same stocks | 13.6% | 18% | 0.71 | −40% | – | – |
| **Your rule: 3×3, 2w+1m+3m, two-weekly, residual** | **7.2%** | 17% | 0.39 | −36% | −5.8 (−1.8) | 21× |
| Same with ordinary momentum | 6.3% | 19% | 0.32 | −36% | −6.4 (−1.7) | 21× |
| Same, traded weekly | 4.7% | 17% | 0.24 | −38% | −8.2 (−2.4) | 34× |
| Same, zero cost | 12.0% | 17% | 0.64 | −29% | −1.5 (−0.5) | 21× |
| 3×3, 3+6+12m, two-weekly, residual | 12.7% | 20% | 0.62 | −31% | −0.4 (−0.1) | 12× |
| **3×3, 3+6+12m, monthly + buffer, residual** | **14.5%** | 20% | 0.68 | −33% | +1.3 (0.3) | 4.5× |
| Same + cash when SPY is below its 200-day average | 12.5% | 17% | 0.66 | −23% | −1.0 (−0.2) | 3.8× |
| Top 20 stocks, no sector step, monthly + buffer, residual | 15.2% | 18% | 0.77 | −34% | +1.5 (0.5) | 3.7× |
| Same with ordinary momentum | 14.6% | 25% | 0.61 | −39% | +2.4 (0.5) | 3.7× |

What this shows:

- **Residual momentum reduces risk**: in the top-20 test, volatility was 18% instead of 25% for a similar return.
- **The sector step added nothing** with 11 broad sectors. The top 20 stocks without it had the better Sharpe ratio.
- **Longer and slower beat shorter and faster** by about 8 points a year over 2000–2026 (t = 2.8), in both halves of the sample. This is the strongest finding here.
- **The 200-day rule** reduced the worst fall (−46% to −20% in 2000–2012, −33% to −23% in 2013–2026) but cost 2 points a year after 2013.
- Limiting the universe to the 100 most-traded stocks did not rescue the short-horizon rule.

**Checks without survivorship bias**

- *Real sector ETFs, top 3, two-weekly, 2013–2026:* 2w+1m+3m returned 9.5% a year. Twelve months skipping the latest one returned 14.1%. SPY returned 14.3%.
- *49 narrow industries, top 8, two-weekly, before costs:* the short blend beat equal weight by 6.7%/yr in 1964–1999 (t = 7.2), but only 1.0%/yr since 2000 (t = 0.6). A cost of 0.03% per trade would erase that.
- *49 industries, top 3, since 2013:* short blend +3.2%/yr (t = 0.8), 12-month +5.6%/yr (t = 1.2). Narrow groups look better than broad sectors, but not provably.
- *Company size:* last year's winners beat their size group by 5–8%/yr in 1964–1999 and by under 1%/yr since 2000, in every size group. Smaller companies have not been a fix.
- *Live fund:* MTUM has returned 14.2% a year since April 2013 vs 13.9% for SPY, with more volatility.

**Costs for a Swedish account.** Currency exchange is reported at about [0.25% each way at Avanza and 0.12% at Montrose](https://aktieskolan.se/avanza-eller-montrose/), plus commission. Check the current price lists. At an assumed 0.40% per trade:

| 2013–2026 | Return/yr |
|---|---:|
| Your two-weekly rule | **−5.8%** |
| 3×3, 3+6+12m, monthly + buffer | 11.3% |
| Top 20, monthly + buffer | 12.4% |

Holding dollars in a currency account, if your broker and account type allow it, matters more than any fine-tuning of the signal.

## 4. Limits of the test

- **Missing companies.** Free data lacks many delisted stocks: 41% of members are covered in 2000, 67% in 2013 and 99% in 2026. Results before 2013 are weak evidence. This normally flatters a backtest, so the poor result for the short rule is not explained by it.
- Sector labels for 265 removed companies were estimated from price behaviour. The method was right 84% of the time on known companies.
- Only S&P 500 stocks were tested at stock level. True small and mid caps, 50+ themes, and discretionary chart entries and exits were **not** tested.
- About 50 variants were tried, so the best ones look better than they should.
- Residuals use one year of daily returns against the market and the stock's sector, not the original three-factor monthly model.

## 5. The version worth paper trading

Tested parts are marked **T**. The rest is judgement or from the literature.

| Choice | Rule |
|---|---|
| Universe | S&P 500 (**T**). If widened: market value above $2bn, price above $10, more than $20m traded per day |
| Groups | Start with the 11 sectors (**T**). Narrower industry groups are the most promising extension |
| Sector score | Average rank of 3, 6 and 12-month return (**T**) |
| Stock score | Residual return vs market *and* sector over 3, 6 and 12 months, divided by its volatility (**T**) |
| Portfolio | Top 3 sectors × top 3 stocks, equal weight (**T**). 15–20 stocks is safer: nine stocks means one bad report can cost 2–3% of the portfolio |
| Trading | Check monthly, trade the day after the signal (**T**) |
| Buffer | Keep a stock while it is in its sector's top 6, and a sector while it is in the top 5 (**T**) |
| Market filter | Hold cash when SPY is below its 200-day average on the check date (**T**). It lowers risk but probably also return |
| Use of 2w/1m | As a warning only: avoid *buying* a stock that just spiked. Not a ranking input |

**Skip:** takeover targets (price pinned to the bid), companies listed under 12 months, clinical-stage biotech, stocks whose gain came mostly from one day, leveraged products, and a second share class of something you own. Avoid opening a position within a few days of its earnings report. None of these were tested. Removing the 20% most volatile stocks *was* tested and gave mixed results.

**Do not skip whole sectors** in advance. Utilities or energy lead at times, and that is the point of the rotation. Merge or cap closely related groups instead.

**Stop criteria, decided in advance:** paper trade for 6 months to check execution and costs. That is far too short to prove an edge. Compare with SPY *and* RSP. Stop if real costs exceed 2% a year, or if it trails SPY by 15 points.

## 6. Next steps that could change the conclusion

1. Point-in-time data *including delisted US stocks* (Norgate or Sharadar, for example), covering small and mid caps.
2. Retest with narrow industry groups, the closest match to The Setup Factory's themes.
3. Only then build a live stock screener.

## Reproducing

Needs `pandas`, `numpy`, `requests`.

```bash
cd research/us_sector_momentum
sh download.sh && python download_prices.py && python prepare.py
python stock_tests.py horizons 0    # also 1, 2, 3
python stock_tests.py design 0      # also 1, 2, 3
python stock_tests.py costs
python test_industries.py
python test_narrow_industries.py
python test_etfs_and_size.py
```
