# Investering — Stock Strategy Runner

Automated stock screening and portfolio allocation tool for the Stockholm stock market. Uses [Borsdata](https://borsdata.se) data for screening and [Avanza](https://www.avanza.se) for live holdings.

## Strategies

| Strategy           | Target Weight | Description                                                                 |
| ------------------ | ------------- | --------------------------------------------------------------------------- |
| **Momentum**       | 10%           | Top 10 stocks ranked by composite 3 + 6 + 12 month price momentum.          |
| **Trending Value** | 20%           | Top 20% cheapest stocks (P/B, P/E, P/S, EV/EBITDA, P/FCF, shareholder yield) then ranked by momentum. |
| **Trending Quality** | 20%         | Top 20% highest quality (ROE, ROA, ROIC, FCF/Equity) then ranked by momentum. |

Watchlist momentum strategies (Råvaror, Fond momentum, Pension Momentum) are also run via Avanza watchlists.

## Prerequisites

- **Python 3.10+**
- **Node.js** (for the Borsdata Crawler)

### Python dependencies

```bash
pip install pandas yfinance python-dotenv avanza-api
```

### Environment variables

Create a `.env` file in the project root:

```env
GMAIL_USER=your_email@gmail.com
GMAIL_APP_PASSWORD=your_app_password
```

### Credentials

Edit `credentials.py` with your Avanza login details and account IDs:

```python
AVANZA_CREDENTIALS = {
    'username': '...',
    'password': '...',
    'totpSecret': '...',
}

AVANZA_STRATEGY_ACCOUNTS = {
    'quality':  '<account_id>',
    'value':    '<account_id>',
    'momentum': '<account_id>',
}
```

> **Note:** Keep `credentials.py` and `.env` out of version control.

## Data

### Borsdata JSON files

Place the Borsdata screener exports in the `data/` folder:

- `data/borsdata_momentum.json`
- `data/borsdata_value.json`
- `data/borsdata_quality.json`

You can fetch fresh data with the Borsdata Crawler:

```bash
cd Borsdata-Crawler
npm install
npm start
```

### Ticker mapping

`strategies_json/stockholm_tickers.json` maps company names to Yahoo Finance tickers and must be kept up to date.

## Usage

### Run all strategies (with Avanza)

```bash
python run_strategies.py \
    --value-json     data/borsdata_value.json \
    --quality-json   data/borsdata_quality.json \
    --momentum-json  data/borsdata_momentum.json
```

### Run all strategies and email the report

```bash
python run_strategies.py \
    --value-json     data/borsdata_value.json \
    --quality-json   data/borsdata_quality.json \
    --momentum-json  data/borsdata_momentum.json \
    --email          your_email@gmail.com
```

### Run without Avanza (offline / dry-run)

```bash
python run_strategies.py \
    --value-json     data/borsdata_value.json \
    --quality-json   data/borsdata_quality.json \
    --momentum-json  data/borsdata_momentum.json \
    --skip-avanza
```

### Run a single strategy

```bash
# Only momentum
python run_strategies.py --momentum-json data/borsdata_momentum.json --skip-avanza

# Only trending value
python run_strategies.py --value-json data/borsdata_value.json --skip-avanza
```

### Skip watchlist strategies

```bash
python run_strategies.py \
    --value-json data/borsdata_value.json \
    --no-watchlists
```

### Run an individual strategy module directly

```bash
python -m strategies.borsdata_momentum --borsdata-json data/borsdata_momentum.json
python -m strategies.borsdata_value    --borsdata-json data/borsdata_value.json
python -m strategies.borsdata_quality  --borsdata-json data/borsdata_quality.json
```

## CLI flags

| Flag               | Description                                        |
| ------------------ | -------------------------------------------------- |
| `--momentum-json`  | Path to Borsdata momentum screener JSON            |
| `--value-json`     | Path to Borsdata value screener JSON               |
| `--quality-json`   | Path to Borsdata quality screener JSON             |
| `--email`          | Email address to send the HTML report to           |
| `--skip-avanza`    | Skip live Avanza fetch; use existing JSON holdings |
| `--no-watchlists`  | Skip watchlist momentum strategies                 |

## Project structure

```
run_strategies.py            # Main entry point
credentials.py               # Avanza credentials (do not commit)
avanza_holdings.py           # Fetch live holdings from Avanza
strategies/
  common.py                  # Shared utilities (ticker map, scoring, selection)
  borsdata_momentum.py       # Momentum strategy
  borsdata_value.py          # Trending Value strategy
  borsdata_quality.py        # Trending Quality strategy
  watchlist_momentum.py      # Avanza watchlist momentum
strategies_json/             # Strategy output JSON and ticker mapping
data/                        # Borsdata screener export JSON files
Borsdata-Crawler/            # Node.js scraper for Borsdata data
```
