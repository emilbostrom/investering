# Börsdata history

Börsdata Pro has no REST API, but its Google Sheets add-on works. `collect.gs` runs inside the sheet and fetches, for every Swedish share listed today: rolling 12-month accounts
(ten years), annual accounts (up to twenty years), both with report dates, and every share's price on the last trading day of each month since 2006. `node test_collect.js` tests it.

- Daily prices come from Yahoo: Börsdata's ticker plus `.ST` matched 858 of 903 Swedish shares, all but 45 on NGM and Spotlight.
- **Companies that have left the exchange are not included** (checked with the prices of 30 June 2008 and 2 January 2018), so the survivorship bias stays.
- The data is licensed and this repository is public: never commit it.

## Denmark, Finland and Norway

`addNordic` adds the accounts of their 616 companies to the same sheet, after the Swedish ones and without clearing anything. The month-end prices are already there. They are meant for testing the rules on companies
the rules weren't chosen from. Yahoo has daily prices for 608 of them (`.CO`, `.HE`, `.OL`), and 607 agree with Börsdata's latest price.

## The full history (fetched 2 January 2027)

903 Swedish companies, 40,371 reports (annual 2006-2025, rolling twelve months mostly from the end of 2016) and month-end prices from December 2006. The data is private: it is in `data/`, which git ignores.

    python build.py <downloaded xlsx>     tables in data/
    python build.py --daily               daily prices from Yahoo, 850 of the 903 shares
    python facts.py <exports>             compares our figures with Börsdata's own
    python test_share_test.py             tests
    python -W ignore share_test.py momentum | value | limits
    python -W ignore together.py          the whole plan, and the copy of Börslabbet's portfolio

Results are in `results/`. Our P/E, P/S, P/B, P/FCF and market value agree with Börsdata's for 94-100% of the companies, the F-Score for 89% (94% within one point).
8% of the reports lack a usable publication date; they count from four months after the year or three after the quarter.

Since April 2008, after 0.35% costs, average of several trading days:

| | return | volatility | worst fall |
|---|---|---|---|
| Momentum, rules in force | 15.2% | 21% | -47% |
| Momentum without F-Score | 12.9% | 23% | -49% |
| Momentum, old ranking, F-Score at least 4 | 11.9% | 24% | -50% |
| All shares momentum can choose from | 9.8% | 21% | -53% |
| Value, rules in force | 14.9% | 22% | -57% |
| Value without the cheapness rule | 13.0% | 24% | -54% |
| The most expensive 40% instead | 6.4% | 25% | -56% |
| All shares value can choose from | 10.5% | 20% | -52% |

- Limits: 1 MSEK a day together with at least 2,000 MSEK in market value gave momentum 19.8%, but all of the gain came before 2019 (20.0% against 20.3% since). 1 MSEK alone was worse since 2019 (14.2%).
  The same cost was used at every limit, which flatters the smaller shares.
  Checked in `size_check.py`: it keeps its lead with costs of 1% (17.9%) and without its ten best shares (14.6% against 10.4%), so it isn't luck with a few shares.
  Decided before seeing the other countries' accounts: suggest this rule only if it also beats 5 MSEK a day, at 0.35% against 0.7% in costs, on average and in at least two of Denmark, Finland and Norway.
- Weaknesses: companies that have left the exchange are missing, so returns are too high, most for small companies and early years. EV/EBIT replaces EV/EBITDA. The trend filter uses the average of the traded shares
  instead of the Stockholm index. Until 2016 accounts are annual only. Few companies passed the value limits at first (18 cheap ones in 2008).
