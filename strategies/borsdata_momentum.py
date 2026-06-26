"""
Momentum Strategy
-----------------
Ranks ALL stocks on composite 3+6+12 month price momentum.
Selects top 10, with a retention buffer of top 20 for current holdings.

Usage:
    python -m strategies.borsdata_momentum --borsdata-json data/borsdata_momentum.json
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from strategies.common import (
    load_ticker_map,
    momentum_score_from_borsdata,
    select_with_retention,
    load_strategy_json,
    save_strategy_json,
    build_strategy_output,
    print_selection_summary,
    PROJECT_ROOT,
)

STRATEGY_JSON = "momentum.json"
TOP_N = 10
RETENTION_N = 20
PREFER_B_OVER_A = True


def deduplicate_share_classes(df: pd.DataFrame) -> pd.DataFrame:
    """If both 'Company A' and 'Company B' exist, keep only the B-share."""
    companies = df["Company"].tolist()
    a_shares_to_drop = []
    for company in companies:
        if company.endswith(" A"):
            base = company[:-2]
            b_name = base + " B"
            if b_name in companies:
                a_shares_to_drop.append(company)
    if a_shares_to_drop:
        print(f"  Dropping A-shares (B-share exists): {a_shares_to_drop}")
        df = df[~df["Company"].isin(a_shares_to_drop)]
    return df


def run(
    borsdata_path: str,
    output_path: str = None,
    current_holdings: list = None,
    holdings_sek: dict = None,
    total_sek: float = None,
):
    """
    Run the Momentum strategy.

    Parameters
    ----------
    borsdata_path     : path to Borsdata screener JSON (stock universe)
    output_path       : where to save strategy JSON (None = default momentum.json)
    current_holdings  : list of Yahoo tickers currently held (overrides JSON)
    holdings_sek      : dict {ticker: sek_value} of current positions (overrides JSON)
    total_sek         : total portfolio value in SEK (overrides JSON)
    """
    with open(borsdata_path, "r") as f:
        raw = json.load(f)
    print(f"Loaded {len(raw)} stocks from Borsdata")

    ticker_map = load_ticker_map()

    df = pd.DataFrame(raw)
    if PREFER_B_OVER_A:
        df = deduplicate_share_classes(df)
    df["yahoo_ticker"] = df["Company"].map(ticker_map)
    df = df.dropna(subset=["yahoo_ticker"])
    df = df.set_index("yahoo_ticker")
    print(f"Mapped to {len(df)} Yahoo tickers")

    ranked = momentum_score_from_borsdata(df)

    strat_path = PROJECT_ROOT / STRATEGY_JSON
    if current_holdings is not None:
        # Live data from Avanza overrides JSON
        prev_config = load_strategy_json(str(strat_path)) if strat_path.exists() else {}
    else:
        if strat_path.exists():
            prev_config = load_strategy_json(str(strat_path))
            current_holdings = prev_config.get("tickers", [])
        else:
            prev_config = {}
            current_holdings = []

    print(f"Current holdings: {current_holdings}")

    selected = select_with_retention(
        ranked, current_holdings, top_n=TOP_N, retention_n=RETENTION_N
    )

    print_selection_summary("MOMENTUM", ranked, selected, current_holdings, ticker_map)

    output = build_strategy_output(
        selected,
        prev_config,
        total_portfolio_value_sek=total_sek,
        holdings_sek_override=holdings_sek,
    )
    out_path = output_path or str(strat_path)
    save_strategy_json(out_path, output)
    print(f"Written to {out_path}")

    return selected, ticker_map


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Momentum strategy selector")
    parser.add_argument("--borsdata-json", type=str, required=True)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()
    run(args.borsdata_json, args.output)
