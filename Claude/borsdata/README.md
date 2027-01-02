# Börsdata history

Börsdata Pro has no REST API, but its Google Sheets add-on works. `collect.gs` runs inside the sheet and fetches, for every Swedish share listed today: rolling 12-month accounts
(ten years), annual accounts (up to twenty years), both with report dates, and every share's price on the last trading day of each month since 2006. `node test_collect.js` tests it.

- Daily prices come from Yahoo: Börsdata's ticker plus `.ST` matched 858 of 903 Swedish shares, all but 45 on NGM and Spotlight.
- **Companies that have left the exchange are not included** (checked with the prices of 30 June 2008 and 2 January 2018), so the survivorship bias stays.
- The data is licensed and this repository is public: never commit it.
