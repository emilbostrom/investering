"""
Trending Value Strategy
-----------------------
1. Read Borsdata export JSON with fields:
      P/B, P/E, P/S, EV/EBITDA, P/FCF, Div. Yield, Shares Growth 1y
2. Compute derived metrics:
      Buyback Yield  = -(Shares Growth 1y)
      Shareholder Yield = Div. Yield + Buyback Yield
3. Normalize each value metric 0-1 via percentile rank, sum into composite.
4. Take top 20% cheapest.
5. Rank those by 3+6+12 month momentum (from Borsdata data).
6. Select top 10, with retention buffer (current holdings stay if in top 20).

Usage:
    python -m strategies.borsdata_value --borsdata-json data/borsdata_value.json
"""

import argparse
import json
import math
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

STRATEGY_JSON = "strategies_json/value.json"
TOP_N = 10
RETENTION_N = 20
VALUE_PERCENTILE = 0.20
PREFER_B_OVER_A = True

BORSDATA_COLS = {
    "P/B - Current":          "P/B",
    "P/E - Current":          "P/E",
    "P/S - Current":          "P/S",
    "EV/EBITDA - Current":    "EV/EBITDA",
    "P/FCF - Current":        "P/FCF",
    "Div. Yield - Current":   "Div_Yield",
    "Shares - Growth 1y":     "Shares_Growth",
}

VALUE_RATIOS = ["P/B", "P/E", "P/S", "EV/EBITDA", "P/FCF"]


def deduplicate_share_classes(df: pd.DataFrame) -> pd.DataFrame:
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


def prepare_value_df(raw: list, ticker_map: dict) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    if PREFER_B_OVER_A:
        df = deduplicate_share_classes(df)
    df["yahoo_ticker"] = df["Company"].map(ticker_map)
    df = df.dropna(subset=["yahoo_ticker"])
    df = df.set_index("yahoo_ticker")
    for borsdata_name, short_name in BORSDATA_COLS.items():
        if borsdata_name in df.columns:
            df[short_name] = pd.to_numeric(df[borsdata_name], errors="coerce")
    df["Buyback_Yield"] = -df["Shares_Growth"]
    df["Shareholder_Yield"] = df["Div_Yield"].fillna(0) + df["Buyback_Yield"].fillna(0)
    return df


def normalize_and_score(df: pd.DataFrame) -> pd.Series:
    scored = pd.DataFrame(index=df.index)
    n = len(df)
    for col in VALUE_RATIOS:
        if col not in df.columns:
            continue
        vals = df[col].copy()
        vals = vals.where(vals > 0, other=float("inf"))
        ranked = vals.rank(ascending=True, na_option="bottom")
        scored[col] = 1 - (ranked / n)
    for col in ["Buyback_Yield", "Shareholder_Yield"]:
        if col not in df.columns:
            continue
        vals = df[col]
        ranked = vals.rank(ascending=False, na_option="bottom")
        scored[col] = 1 - (ranked / n)
    composite = scored.sum(axis=1)
    return composite.sort_values(ascending=False)


def run(
    borsdata_path: str,
    output_path: str = None,
    current_holdings: list = None,
    holdings_sek: dict = None,
    total_sek: float = None,
):
    """
    Run the Trending Value strategy.

    Parameters
    ----------
    borsdata_path     : path to Borsdata screener JSON (stock universe)
    output_path       : where to save strategy JSON (None = default value.json)
    current_holdings  : list of Yahoo tickers currently held (overrides JSON)
    holdings_sek      : dict {ticker: sek_value} of current positions (overrides JSON)
    total_sek         : total portfolio value in SEK (overrides JSON)
    """
    with open(borsdata_path, "r") as f:
        raw = json.load(f)
    print(f"Loaded {len(raw)} stocks from Borsdata")

    ticker_map = load_ticker_map()
    df = prepare_value_df(raw, ticker_map)
    print(f"Mapped to {len(df)} Yahoo tickers")

    value_scores = normalize_and_score(df)

    cutoff = max(math.ceil(len(value_scores) * VALUE_PERCENTILE), RETENTION_N)
    cheap_tickers = value_scores.head(cutoff).index.tolist()
    print(f"Top {VALUE_PERCENTILE*100:.0f}% cheapest (cutoff={cutoff}): {len(cheap_tickers)} stocks")

    cheap_df = df.loc[df.index.isin(cheap_tickers)]
    momentum_ranked = momentum_score_from_borsdata(cheap_df)
    print(f"Momentum-ranked {len(momentum_ranked)} value stocks")

    strat_path = PROJECT_ROOT / STRATEGY_JSON
    if current_holdings is not None:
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
        momentum_ranked, current_holdings, top_n=TOP_N, retention_n=RETENTION_N
    )

    print_selection_summary("TRENDING VALUE", momentum_ranked, selected, current_holdings, ticker_map)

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
    parser = argparse.ArgumentParser(description="Trending Value strategy selector")
    parser.add_argument("--borsdata-json", type=str, required=True)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()
    run(args.borsdata_json, args.output)
