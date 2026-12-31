# Rules in force

Confirmed by the owner on 31 December 2026. **No rule here may be changed without the owner's clear yes.** Tests and suggestions are fine, changes are not.

| Part | Share | Reviewed | Script |
|---|---|---|---|
| Rotation, first half | 35% | the 1st of every month | `gtaa/today.py` |
| Rotation, second half | 35% | the 15th of every month | `gtaa/today.py --wide --now` |
| Momentum | 15% | the 1st of every month | `momentum/monthly.py` |
| Trending value | 15% | the 15th of March, June, September and December | `value/trending_value.py` |

Back to these shares once a year, in March. Trades on the next day the exchange is open.

**Rotation, first half.** Sweden, USA, emerging markets, property, commodities, gold, long US government bonds. Ranked by the average 3, 6 and 12-month return in SEK.
Own the 3 strongest, sell below rank 4.

**Rotation, second half.** The same rule decides how many of the three places go to shares. Those go to the strongest of Sweden, USA, emerging markets,
Nasdaq 100, US small companies and US value, at most two of them US. A share ETF is kept while it ranks within twice the number owned.

**Momentum.** Swedish shares trading at least 5 MSEK a day, one share class per company. Ranked by residual momentum over 12 months without the latest.
Own 10 of equal size when bought, sell below rank 30. No new buys with an F-Score of 0-3, and none while the Stockholm index is below its 10-month average.

**Trending value.** Swedish companies without financials, market value at least 2,000 MSEK, trading at least 5 MSEK a day. The cheapest 40% by six
measures (P/E, P/B, P/S, EV/EBITDA, P/FCF, dividend plus buybacks), ranked by residual momentum. Own 10 of equal size when bought, sell below rank 20. An F-Score
below 4 gives a warning only, when the export has one.
