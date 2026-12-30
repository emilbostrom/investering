# Trending value, Swedish shares

    python trending_value.py export.csv --held "Karnov,Ambea" --amount 100000

First the cheapest companies, then the strongest of those. Uses only a Börsdata export and places no orders.
**Not backtested here**: an export only holds today's figures. The results below are other people's.

## Rules
1. **Universe**: market value at least 2 000 MSEK, at least 5 MSEK traded per day, one share class per company.
   Remove financial companies in Börsdata before exporting, or name them with `--exclude`.
2. **Value**: percentile rank on P/E, P/B, P/S, EV/EBITDA, P/FCF and shareholder yield (dividend minus the change in the number
   of shares). The six ranks count equally, are averaged and ranked again, 100 = cheapest.
3. Keep the cheapest 20%.
4. **Momentum**: sort those by the average 3, 6 and 12-month return and own the top 10, equally much in each.
5. **Once a year**: sell what is no longer among the 20 strongest of the cheap ones, and buy the best new ones.

## Export
Börsdata ID, name, volume (50-day average, MSEK), market value, P/B, P/E, P/S, EV/EBITDA, P/FCF, dividend yield, number of shares
(1-year growth), and the 3, 6 and 12-month returns. Do not filter on the value figures: the ranks need the expensive companies too.
Do not commit the export, it is Börsdata's data.

## Compared with the sources
| | O'Shaughnessy | Börslabbet | Here |
|---|---|---|---|
| Ratios | P/E, P/B, P/S, EV/EBITDA, P/CF | P/E, P/B, P/S, EV/EBITDA, EV/FCF | P/E, P/B, P/S, EV/EBITDA, P/FCF |
| Sixth figure | dividend + buybacks | dividend | dividend + buybacks (`--dividend-only` for Börslabbet's) |
| Counts as cheap | cheapest 10% | not found on the open pages | cheapest 20% |
| Momentum | 6 months | 3, 6 and 12 months | 3, 6 and 12 months |
| Shares | 25 or 50 | 10 | 10 |
| Rebalancing | yearly, average of 12 start months | yearly | yearly, with a sell limit |
| Universe | over 200 MUSD | over 2 000 MSEK, no financials | the same as Börslabbet |

- The cheapest 10% is 17 Swedish companies, so buying 10 of them would leave momentum almost nothing to choose between.
- Losses rank last, a big loss below a small one. Quant Investing instead gives a missing P/E a neutral 50, which we do for figures
  that are really missing. How the book treats losses is not verified.
- Sources: [Börslabbet, trendande värde](https://borslabbet.se/trendande-varde/),
  [universe](https://borslabbet.se/vanliga-fragor/), [rebalancing](https://borslabbet.se/studie-ombalansera-oftare-med-banding/),
  Quant Investing on [trending value](https://www.quant-investing.com/strategies/oshaughnessy-trending-value-investment-strategy) and
  [the composite](https://www.quant-investing.com/blog/how-and-why-to-implement-a-value-composite-two-investment-strategy-world-wide).
  The book itself has not been read.

## Published results
Sweden 2001-2021, Börslabbet: 19.2% a year with yearly rebalancing, worst fall 58%, index 10.1% and 54%.
USA 1964-2009, 25 shares: 21.2% a year, worst fall 51%, all shares 11.2%.

## Differences from `strategies/borsdata_value.py`
That script counts buybacks twice (alone and inside shareholder yield), puts missing figures last, does not filter on size or
trading, and always keeps at least 20 cheap companies. It is left unchanged.
