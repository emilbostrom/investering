# Asset rotation in the style of Meb Faber's GTAA

Once a month, rank a few very different assets by their average 3, 6 and 12-month return in SEK. Own the best three, a third each.

## Suggested rules

1. Rank the seven assets below on the last trading day of the month. Trade the next day.
2. Hold three, a third each. No limit on how many are share markets.
3. Keep a holding until it falls below rank 4.
4. No extra trend filter.

| Asset | ETF | Yahoo / exchange ticker | ISIN | Yearly fee |
|---|---|---|---|---|
| Swedish shares | XACT Sverige | XACT-SVERIGE.ST | SE0001056045 | 0.15% |
| US shares | iShares Core S&P 500 | SXR8, Xetra | IE00B5BMR087 | 0.07% |
| Emerging markets | iShares MSCI EM (Acc) | EUNM, Xetra | IE00B4L5YC18 (*) | about 0.18% (*) |
| Property | SPDR Dow Jones Global Real Estate | SPYJ, Xetra | IE00B8GF1M35 | 0.40% |
| Commodities | iShares Diversified Commodity Swap | SXRS, Xetra | IE00BDFL4P12 | 0.19% |
| Gold | Xetra-Gold | 4GLD, Xetra | DE000A0S9GB0 | 0%, custody may be charged |
| Long US government bonds | iShares $ Treasury 20+yr | IS04, Xetra | IE00BSKRJZ44 | 0.07% |

(*) From memory, not confirmed by a source. Fees are mostly from third-party sites. All seven were found in Montrose's instrument search on 30 December 2026. Minimum commission per ETF was not shown there.
IQQ6 and EXXY, the first choices for property and commodities, were not listed. SPYJ and SXRS move almost identically (monthly correlation 0.99 and 1.00), and the ETF test uses the older funds for the years before they started.

    python today.py --held "Gold,Sweden,USA"

prints the ranking and what to sell and buy. It stops if prices are old or jump oddly.

## Results, April 1997 to December 2026

In SEK, 0.25% cost on every purchase and sale, cash earns nothing. Each figure is the average of ten different trade days in the month.

| | Yearly return | Range over trade days | Worst fall | 1997-2011 | 2012-2026 | Turnover |
|---|---|---|---|---|---|---|
| **Suggested rules** | 11.6% | 9.5 to 12.8% | -27% | 11.4% | 11.8% | 116% |
| At most two share markets, sell below 4 | 11.7% | 10.6 to 12.4% | -26% | 10.9% | 12.4% | 119% |
| Same assets, plain top 3 | 11.7% | 10.4 to 12.8% | -27% | 12.0% | 11.4% | 206% |
| At most one share market, sell below 4 | 10.7% | 9.9 to 11.9% | -25% | 10.2% | 11.2% | 135% |
| Suggested rules + 10-month average | 10.2% | 8.1 to 12.0% | -26% | 11.4% | 9.0% | 141% |
| Wider set of 11 assets, top 3 | 10.1% | 9.0 to 11.4% | -29% | 11.6% | 8.7% | 295% |
| Hold the same 7, equal weights | 8.9% | | -25% | 7.9% | 9.8% | |
| Swedish shares | 9.0% | | -73% | 6.5% | 11.6% | |
| US shares | 11.0% | | -52% | 4.5% | 17.7% | |

All variants: `results/variants.csv` and `results/seven_assets.csv`.

## How far to trust it

- **Expect less than 11.6%.** The seven assets were fixed before any result was seen, one or two per class, but they beat 98% of 80 random 7-asset sets drawn from the 11. The middle random set made 10.3%. Sets that did well in one half did not do well in the other (rank correlation -0.43).
- **The basic idea holds up better than the details.** Rotation beat holding the same assets in all 80 sets over the whole period, but only in 64% of them since 2012.
- **Most differences between variants are within chance** (`results/chance.txt`). Top 1 is clearly worse.
- Selling below rank 4 was tried after seeing the first round of results. It is chosen because it nearly halves trading, not for return.
- **With the real ETFs** (December 2011 to December 2026): 10.9%, against 8.7% for holding the seven, 11.8% for Swedish shares and 17.7% for US shares. Worst fall -23%, against -32% and -30%.
- The rules lagged shares for most of the last ten years. Their advantage came mostly from 2000-2002 and 2008.

## Compared with Börslabbet

[Their study](https://borslabbet.se/global-trendfoljning/) uses the same momentum and top 3, on Sweden, Europe, USA, Japan, emerging markets, Swedish small caps, Swedish bonds, Swedish short rates and gold. They report 18.5% a year for 1972-2025 without costs, but 10.6% for 2010-2025, when a world index made 12.9%.

My copy without small caps and short rates made 8.9% for 2010-2025 before costs, and 8.3% for 2000-2009 against their 13.2%. In 2000-2003 the copy had only two safe assets, so its third slot kept going to falling share markets. That is the likely reason for the gap, not a proven one. Like them, I found that a trend filter adds no return, and that top 3 beats top 1.

## Funds instead of ETFs

`python funds.py`, then `python fund_backtest.py`. Fees and daily prices come from Avanza's public fund pages. Full output: `results/funds.txt`.

- Gold and broad commodities have no simple Swedish index fund that I found, so those stay as ETFs.
- LF Sverige Index and LF USA Index did about as well as their ETFs. LF Tillväxtmarknad Index trailed EUNM by 1.8 points a year
  since 2014, and DNB's emerging markets fund trailed it by 0.8 since 2018.
- With three waiting days when switching, using funds for Sweden and USA gave the same result as only ETFs since December 2011: 10.9%.
- Only funds gave 9.3 to 10.6% with worst falls of 29 to 35%, because gold and commodities are missing.
- Assumed: no commission on funds, 0.25% per ETF trade in Germany, 0.10% for XACT. Minimum commissions are not included.

## Together with the stock strategy

`python ../momentum/curves.py`, then `python combine.py`. Full output: `results/combine.txt`.

| Return / worst fall | Only stocks | 50/50 | Only rotation |
|---|---|---|---|
| Swedish momentum, real ETFs, Dec 2016 - Nov 2025 | 13.8% / -48% | 12.9% / -33% | 10.1% / -22% |
| European large companies instead, 2001-2026 | 14.5% / -39% | 13.3% / -32% | 11.0% / -27% |
| Helsinki instead, 2001-2023 | 11.1% / -58% | 11.7% / -31% | 10.6% / -27% |

Money is moved back to the chosen split once a year. The monthly correlation is 0.26 to 0.33. The F-Score rule is not included.
The stock figures are probably too high, as the data only holds companies that survived. European and Helsinki returns are in local currency.
In the short Swedish period, simply holding the seven ETFs was almost as good a partner (12.2% / -33%) as rotation.

## Data

- Yahoo Finance, dividends included. US funds with long histories stand in for the ETFs: EWD, VFINX, VEIEX, VGSIX, PCRIX then DBC, VUSTX. `results/etf.txt` compares them with the real ETFs. They match well for shares and bonds, less well for property and commodities.
- Commodities enter in 2003, when their history is long enough.
- Swedish bonds before 2016 are US Treasury returns without the currency move, only a rough stand-in. The suggested rules do not use them.
- USD/SEK before 2001 is from the Federal Reserve and gold before 2000 from a Kaggle file.
- Taxes are not included.

## Run it

    pip install -r requirements.txt
    python data.py --fx exchange_rates.csv --gold Daily_Gold_Price_on_World.csv   # the two Kaggle files named in data.py
    python test_strategy.py
    python backtest.py
    python robust.py assets|chance|published|etf|combine

## Value, quality and trend funds beside the rotation (`sleeves.py`)

    python sleeves.py --french DIR

European portfolios from Kenneth French's library stand in for Swedish shares, April 1997 to October 2026, in SEK. Two points a year are
taken off for costs, and the luck of owning only ten shares is added to the volatility (not to the worst fall). Pure value, not trending value.

- 70/30 momentum: 12.5% a year, volatility 11.8%. 70/15/15 momentum/value: 11.9% and 11.4%. Return per volatility is the same.
- Splitting the 30% wins slightly when single-share luck is larger or momentum's lead halves. Quality adds nothing beyond that.
- Trend funds after their own fees: 10% lowered both return and volatility with Lynx Dynamic and SEB Asset Selection. DBMF kept the
  return, but has only existed since 2019.

## How large a stock part? (`stock_share.py`)

Real monthly history 1997-2026 with the stock part moved to an assumed return and Börslabbet's 21% volatility. Return per volatility is best at
0% in stocks if they earn 12% a year, 30% if they earn 15-18%, and 50% if they earn Börslabbet's 26%. The worst fall grows from about
24% with 30% in stocks to 27% with 40% and 34% with 50% (stocks earning 15%).

## One trade day or two halves? (`two_days.py`)

Run each strategy as two halves with separate holdings, ten trading days apart (eight for momentum). Return, volatility and worst fall barely
change, but the choice of day matters far less: over three years the best and worst day differed by 8.0 points a year with one day and 3.3-4.2
with two halves for the rotation, and 5.3-12.1 against 2.4-4.4 for momentum. Each half follows the monthly rules, so the trading costs per krona
are the same apart from minimum fees.

Chosen: two halves for the rotation (the 1st, and the 15th with `today.py --now`), one trade day for momentum.

## Outside review (`review.py`)

The plan (70/15/15) against simple portfolios, monthly, SEK. The world index is ACWI from 2008.

| | 1997-2026 | Since Faber's paper (May 2007) | Since 2010 | Last ten years |
|---|---|---|---|---|
| World index | 8.9%, fall -48% | 9.6%, -39% | 12.4%, -17% | 13.3%, -17% |
| World 60, bonds 20, gold 20 | 9.0%, -30% | 9.8%, -12% | 10.6%, -11% | 11.6%, -11% |
| Rotation only | 11.6%, -22% | 11.4%, -14% | 11.4%, -14% | 10.9%, -14% |
| Plan 70/15/15 | 12.0%, -21% | 10.6%, -17% | 11.5%, -17% | 11.3%, -17% |

- The lead over the world index was earned before March 2009. Since then: world 13.4%, plan 11.7%.
- If the active parts earn 3 points less than tested, the plan beats the world index in 44% of simulated ten-year periods, against 83% without a cut.
- Funds that run these ideas have mostly trailed the world index (end of `results/review.txt`).

## Why has the index won since 2010? (`why_index.py`)

US shares 16.2% a year, the rest of the world 8.7%, rotation 11.4%, world index 12.4%. In 2000-2009 the US lost 2.9% a year and the rotation made 9.4%.
The rotation had 52% of its money in shares on average. An equal-risk mix in Dalio's style made 8.3% a year 1997-2026 with 9.6% volatility.

## More share markets in the rotation (`wider.py`, `wider_check.py`, `wider_etf.py`)

Fifteen designs, whole groups added at a time. 1997-2026, ten start days, 0.25% per trade:

| | Return | Volatility | Return/volatility | Worst fall |
|---|---|---|---|---|
| Today: 7 assets, own 3 | 11.4% | 12.2% | 0.96 | -27% |
| 16 countries added, own 3 | 9.0% | 15.9% | 0.63 | -32% |
| 10 US sectors added, own 3 | 10.6% | 14.6% | 0.78 | -35% |
| Two steps, sectors, 2 per third | 12.1% | 12.6% | 0.99 | -27% |
| Two steps, styles | 12.8% | 13.1% | 1.00 | -26% |

**Two steps:** the usual rule (7 assets, own 3, sell below 4) decides how many thirds go to shares. Those thirds go to the strongest of a wider share list,
sold when they fall below twice the number owned. A long list in one step fills all places with similar shares and loses the protection.

- With real ETFs 2012-2026 (Sweden, USA, emerging, Nasdaq 100, US small, US value): 12.4% against 10.8%, volatility 11.9% against 11.1%, worst fall -21% against -23%.
- **Without Nasdaq the gain is gone** in the real ETFs (10.7%) and halved in the long history. Nasdaq is on the list because it is known to have done well.
- Better in 16 of 30 years. In a bootstrap 94% of draws had a higher return and 69% a higher return per volatility, before allowing for 14 tries.
- `today.py --wide` runs it. Montrose: SXRV 4078, ZPRR 4675, QDVI 8153.

**Chosen on 31 December 2026:** the half reviewed on the 1st keeps the ordinary rule, the half reviewed on the 15th uses two steps with at most two US share
ETFs. The limit cost under 0.1 points a year in both tests. Monthly: `today.py --wide --now --held "..." --since <date of the first purchase's prices>`.

## What each asset adds (`commodities.py`)

Left out one at a time, first half's rule. Without commodities the return was 12.4% instead of 11.9% from 2004 and 12.0% instead of 10.7% with the real ETFs from 2012, with the same
worst fall, but 2022 would have been -6% instead of +5% (-9% instead of 0% with the real ETFs). They are insurance against inflation, not a source of return. No rule is changed.

## Weights on 3, 6 and 12 months (`month_weights.py`)

Equal weights gave 11.6% a year from 1997 and 10.7% with the real ETFs from 2012. Six other weightings of all three or of 12 with one more gave 11.3 to 11.7% and 9.7 to 12.1%. The best weighting was a
different one in each of the four periods from 1997, so equal weights stay. A single window of 3 months was clearly worse.

`today.py` now reads the signal on the last day the exchanges were open. Before, a weekday holiday at the month end, such as New Year's Eve, was counted as a trading day.
