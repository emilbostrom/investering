# Cheap countries: tested, not recommended

    python countries.py --download
    python countries.py

Idea (Faber, "Global Value"): once a year buy the countries with the lowest Shiller P/E, perhaps only those in an uptrend.
Results are in `results/countries.txt`, in SEK, dividends included, 0.30% cost per trade, averaged over 12 start months.

- **Country CAPE itself is not tested.** Barclays' file could not be downloaded by script. Cheapness here is a poor return over about
  five years. It behaves like the real thing: correlation 0.83 with Faber's own fund, GVAL (2017-2025).
- Three cheapest, 2001-2026: 7.7% a year, worst fall 41%. All countries 7.2%, the three most expensive 7.3%, USA 9.2%.
  The best trend rule cut the fall to 21%, but the return to 4.5%. Cash earns nothing in the test.
- GVAL since March 2014: 9.4% a year against 10.5% for the world outside the USA and 14.5% for the world.
- Low correlation with the rotation (0.35-0.38) and the stocks (0.25-0.41), but a 15% share did not improve return per volatility in a way that matters.
- Too kind to the strategy: only country funds that still exist are included. Russia, which was among the cheapest, is missing.
