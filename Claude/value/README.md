# Trending value, Swedish shares

    python trending_value.py export.csv --held "Karnov,Ambea" --amount 100000

First the cheapest companies, then the strongest of those. Uses only a Börsdata export and places no orders.
Only a short Swedish backtest was possible, see below.

## Rules
1. **Universe**: market value at least 2 000 MSEK, at least 5 MSEK traded per day, one share class per company.
   Remove financial companies in Börsdata before exporting, or name them with `--exclude`.
2. **Value**: percentile rank on P/E, P/B, P/S, EV/EBITDA, P/FCF and shareholder yield (dividend minus the change in the number
   of shares). The six ranks count equally, are averaged and ranked again, 100 = cheapest.
3. Keep the cheapest 40% (`--cheapest 20` for a stricter limit).
4. **Momentum**: sort those by the average 3, 6 and 12-month return and own the top 10, equally much in each.
5. **Every quarter** (the 15th of March, June, September and December, after the reports): sell what is no longer among the 20 strongest
   of the cheap ones, and buy the best new ones. Leave the rest alone.

## Export
Börsdata ID, name, volume (50-day average, MSEK), market value, P/B, P/E, P/S, EV/EBITDA, P/FCF, dividend yield, number of shares
(1-year growth), and the 3, 6 and 12-month returns. Do not filter on the value figures: the ranks need the expensive companies too.
Do not commit the export, it is Börsdata's data.

## Compared with the sources
| | O'Shaughnessy | Börslabbet | Here |
|---|---|---|---|
| Ratios | P/E, P/B, P/S, EV/EBITDA, P/CF | P/E, P/B, P/S, EV/EBITDA, EV/FCF | P/E, P/B, P/S, EV/EBITDA, P/FCF |
| Sixth figure | dividend + buybacks | dividend | dividend + buybacks (`--dividend-only` for Börslabbet's) |
| Counts as cheap | cheapest 10% | cheapest 40% | cheapest 40% |
| Momentum | 6 months | 3, 6 and 12 months | 3, 6 and 12 months |
| Shares | 25 or 50 | 10 | 10 |
| Rebalancing | yearly, average of 12 start months | yearly | quarterly, with a sell limit |
| Universe | over 200 MUSD | over 2 000 MSEK, no financials | the same as Börslabbet |

- Börslabbet keeps the cheapest 40% and buys the strongest quarter of those, 10% of all companies
  ([study](https://borslabbet.se/borslabbets-strategier/)). O'Shaughnessy's 10% would be only 17 Swedish companies.
- Losses rank last, a big loss below a small one. Quant Investing instead gives a missing P/E a neutral 50, which we do for figures
  that are really missing. How the book treats losses is not verified.
- Sources: [Börslabbet, trendande värde](https://borslabbet.se/trendande-varde/),
  [universe](https://borslabbet.se/vanliga-fragor/), [rebalancing](https://borslabbet.se/studie-ombalansera-oftare-med-banding/),
  Quant Investing on [trending value](https://www.quant-investing.com/strategies/oshaughnessy-trending-value-investment-strategy) and
  [the composite](https://www.quant-investing.com/blog/how-and-why-to-implement-a-value-composite-two-investment-strategy-world-wide).
  The book itself has not been read.

## Short Swedish backtest

    python swedish_test.py --download
    python swedish_test.py

Free accounts from Yahoo, May 2023 to December 2026, 106-147 companies, 0.35% per trade (`results/swedish_test.txt`).

- Trending value 17.7% a year (13.8-25.7% depending on start month), all companies 11.5%, Swedish index 14.3%, momentum 2.5%.
- The cheapest 40% together 17.7%, the most expensive 40% 6.9%.
- 70/15/15 rotation/momentum/value 13.0%, volatility 10.0%; 70/30/0 10.4% and 11.0%.
- Far too short to prove anything, and companies that left the exchange are missing. The volatility of trending value is too low, because it is
  the average of 12 start months. The 20% limit did better here, but a limit should not be chosen from under four years.
- Yahoo's ratios rank companies like Börsdata's for P/B, P/S and market value (0.95 or more), less so for P/E (0.69) and P/FCF (0.37), partly because
  Börsdata uses the last twelve months.

## How often (`how_often.py`)
Average of 12 start months, May 2023 to December 2026: renewing all ten yearly 21.3% a year (67% of the money replaced per year), quarterly with
the sell limit 29.8% (111%), four sets of three shares held a year each 18.7% (88%). The gaps in return are mostly luck. Börslabbet's 2001-2021
[study](https://borslabbet.se/studie-ombalansera-oftare-med-banding/), before costs, found 20.9% yearly and 22.0% quarterly with a sell limit.

## Published results
Sweden 2001-2021, Börslabbet: 19.2% a year with yearly rebalancing, worst fall 58%, index 10.1% and 54%.
USA 1964-2009, 25 shares: 21.2% a year, worst fall 51%, all shares 11.2%.

## Differences from `strategies/borsdata_value.py`
That script counts buybacks twice (alone and inside shareholder yield), puts missing figures last, does not filter on size or
trading, and always keeps at least 20 cheap companies. It is left unchanged.

## Residual momentum (`residual_value.py`)

Since 31 December 2026 the cheap companies are ranked by residual momentum (`../momentum/residual.py`), `--rank gain` gives the old way. May 2023 to
December 2026, quarterly reviews: 30.5% a year with 11.8% volatility against 29.9% and 13.7%, better in 6 of 12 start months. The return is no evidence, the
lower volatility fits the longer tests in `../momentum/README.md`. The value and momentum strategies now share 3.2 companies on average, 1.8 before, but
together had lower volatility (11.2% against 15.4%).
