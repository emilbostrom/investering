"""
Trending Quality Strategy
-------------------------
1. Read Borsdata export JSON with fields:
      ROE, ROA, ROIC, FCF, Eget Kapital (Total Equity)
2. Compute derived metric:
      FCF/EK = FCF / Total Equity
3. Normalize each quality metric 0-1 (higher = better), sum.
4. Take top 20% highest quality.
5. Rank those by 3+6+12 month momentum (from Borsdata data).
6. Select top 10, with retention buffer (current holdings stay if in top 20).

Usage:
    python -m strategies.borsdata_quality --borsdata-json data/borsdata_quality.json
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

STRATEGY_JSON = "strategies_json/quality.json"
TOP_N = 10
RETENTION_N = 20
QUALITY_PERCENTILE = 0.20
PREFER_B_OVER_A = True

QUALITY_COL_MAP = {
    "ROE - Current":              "ROE",
    "ROA - Current":              "ROA",
    "ROIC - Current":             "ROIC",
    "FCF - Millions":             "FCF",
    "Total Equity  - Millions":   "EK",
}

QUALITY_METRICS = ["ROE", "ROA", "ROIC", "FCF_EK"]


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


def prepare_quality_df(raw: list, ticker_map: dict) -> pd.DataFrame:
    df = pd.DataFrame(raw)
    if PREFER_B_OVER_A:
        df = deduplicate_share_classes(df)
    df["yahoo_ticker"] = df["Company"].map(ticker_map)
    df = df.dropna(subset=["yahoo_ticker"])
    df = df.set_index("yahoo_ticker")

    for borsdata_name, short_name in QUALITY_COL_MAP.items():
        if borsdata_name in df.columns:
            df[short_name] = pd.to_numeric(df[borsdata_name], errors="coerce")

    if "FCF" in df.columns and "EK" in df.columns:
        ek = df["EK"].replace(0, float("nan"))
        df["FCF_EK"] = df["FCF"] / ek

    return df


def normalize_and_score(df: pd.DataFrame) -> pd.Series:
    scored = pd.DataFrame(index=df.index)
    n = len(df)
    for col in QUALITY_METRICS:
        if col not in df.columns:
            print(f"  Warning: metric '{col}' not found, skipping")
            continue
        vals = pd.to_numeric(df[col], errors="coerce")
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
    Run the Trending Quality strategy.

    Parameters
    ----------
    borsdata_path     : path to Borsdata screener JSON (stock universe)
    output_path       : where to save strategy JSON (None = default quality.json)
    current_holdings  : list of Yahoo tickers currently held (overrides JSON)
    holdings_sek      : dict {ticker: sek_value} of current positions (overrides JSON)
    total_sek         : total portfolio value in SEK (overrides JSON)
    """
    with open(borsdata_path, "r") as f:
        raw = json.load(f)
    print(f"Loaded {len(raw)} stocks from Borsdata")

    ticker_map = load_ticker_map()
    df = prepare_quality_df(raw, ticker_map)
    print(f"Mapped to {len(df)} Yahoo tickers")

    quality_scores = normalize_and_score(df)

    cutoff = max(math.ceil(len(quality_scores) * QUALITY_PERCENTILE), RETENTION_N)
    quality_tickers = quality_scores.head(cutoff).index.tolist()
    print(f"Top {QUALITY_PERCENTILE*100:.0f}% quality (cutoff={cutoff}): {len(quality_tickers)} stocks")

    quality_df = df.loc[df.index.isin(quality_tickers)]
    momentum_ranked = momentum_score_from_borsdata(quality_df)
    print(f"Momentum-ranked {len(momentum_ranked)} quality stocks")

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

    print_selection_summary("TRENDING QUALITY", momentum_ranked, selected, current_holdings, ticker_map)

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
    parser = argparse.ArgumentParser(description="Trending Quality strategy selector")
    parser.add_argument("--borsdata-json", type=str, required=True)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()
    run(args.borsdata_json, args.output)
