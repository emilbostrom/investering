"""
Shared utilities for Borsdata-based stock strategies.

All strategies share:
- Momentum scoring (from Borsdata data or via yfinance)
- Top-N selection with retention buffer for current holdings
- Company name to Yahoo ticker mapping
- Output formatting to strategy JSON
"""

import json
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Ticker mapping
# ---------------------------------------------------------------------------

def load_ticker_map() -> dict:
    """Load company name -> yahoo ticker mapping from stockholm_tickers.json."""
    path = PROJECT_ROOT / "strategies_json" / "stockholm_tickers.json"
    with open(path, "r") as f:
        data = json.load(f)
    return {entry["company"]: entry["yahoo_ticker"] for entry in data}


# ---------------------------------------------------------------------------
# Momentum scoring (from Borsdata embedded performance data)
# ---------------------------------------------------------------------------

def momentum_score_from_borsdata(df: pd.DataFrame) -> pd.Series:
    """
    Compute composite momentum score from Borsdata performance columns.
    Score = 3m + 6m + 12m performance (already in the export data).
    
    Returns a Series indexed by Company name, sorted descending.
    """
    perf_3m = pd.to_numeric(df.get("Performance - Perform. 3m", 0), errors="coerce").fillna(0)
    perf_6m = pd.to_numeric(df.get("Performance - Perform. 6m", 0), errors="coerce").fillna(0)
    perf_1y = pd.to_numeric(df.get("Performance - Perform. 1y", 0), errors="coerce").fillna(0)

    composite = perf_3m + perf_6m + perf_1y
    composite.index = df.index
    return composite.sort_values(ascending=False)


# ---------------------------------------------------------------------------
# Selection with retention buffer
# ---------------------------------------------------------------------------

def select_with_retention(
    ranked: pd.Series,
    current_holdings: list,
    top_n: int = 10,
    retention_n: int = 20,
) -> list:
    """
    Select top_n stocks, but allow current holdings to stay as long as
    they remain within the top retention_n.

    Algorithm:
    1. Start with current holdings that are still in the top retention_n.
    2. Fill remaining slots from the top of the ranked list (excluding
       those already selected).
    3. Return exactly top_n tickers.
    """
    ranked_tickers = ranked.index.tolist()

    # Current holdings that survive the retention threshold
    retained = [t for t in current_holdings if t in ranked_tickers[:retention_n]]

    # Fill remaining slots from the top
    selected = list(retained)
    for t in ranked_tickers:
        if len(selected) >= top_n:
            break
        if t not in selected:
            selected.append(t)

    return selected[:top_n]


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def load_strategy_json(path: str) -> dict:
    """Load an existing strategy JSON file."""
    with open(path, "r") as f:
        return json.load(f)


def save_strategy_json(path: str, data: dict, indent: int = 2):
    """Write strategy JSON to disk."""
    with open(path, "w") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def build_strategy_output(
    selected_tickers: list,
    previous_json: dict,
    total_portfolio_value_sek: float = None,
    holdings_sek_override: dict = None,
) -> dict:
    """
    Build an updated strategy JSON structure from the newly selected tickers
    and the previous strategy config (uses Yahoo tickers throughout).

    holdings_sek_override: live SEK values from Avanza, overrides previous_holdings_sek.
    """
    prev_holdings = holdings_sek_override if holdings_sek_override is not None else previous_json.get("previous_holdings_sek", {})

    new_holdings = {}
    for t in selected_tickers:
        new_holdings[t] = prev_holdings.get(t, 0)

    bounds = {}
    for t in selected_tickers:
        bounds[t] = {"min": 0.05, "max": 0.2}

    asset_groups = {}
    old_groups = previous_json.get("asset_groups", {})
    for t in selected_tickers:
        asset_groups[t] = old_groups.get(t, "equity")

    result = {
        "tickers": selected_tickers,
        "start_date": previous_json.get("start_date", "2022-01-01"),
        "rebalance_frequency": previous_json.get("rebalance_frequency", "D"),
        "previous_holdings_sek": new_holdings,
        "bounds": bounds,
        "asset_groups": asset_groups,
        "group_expected_performance": previous_json.get(
            "group_expected_performance", {"equity": 0.07}
        ),
        "total_portfolio_value_sek": total_portfolio_value_sek
        or previous_json.get("total_portfolio_value_sek", 0),
    }
    return result


def print_selection_summary(
    strategy_name: str,
    ranked: pd.Series,
    selected: list,
    current_holdings: list,
    ticker_map: dict = None,
):
    """Pretty-print a summary of the selection. Shows company names with tickers."""
    # Reverse map: yahoo_ticker -> company
    reverse_map = {}
    if ticker_map:
        reverse_map = {v: k for k, v in ticker_map.items()}

    print(f"\n{'='*60}")
    print(f"  {strategy_name}")
    print(f"{'='*60}")
    print(f"\nTop 20 ranked:")
    for i, (ticker, score) in enumerate(ranked.head(20).items(), 1):
        name = reverse_map.get(ticker, ticker)
        held = "  [HELD]" if ticker in current_holdings else ""
        sel = " *" if ticker in selected else "  "
        print(f"  {i:>3}. {sel} {name:<25} ({ticker:<15}) {score:>8.4f}{held}")

    new_entries = [t for t in selected if t not in current_holdings]
    removed = [t for t in current_holdings if t not in selected]
    print(f"\nSelected ({len(selected)}):")
    for t in selected:
        name = reverse_map.get(t, t)
        tag = " [NEW]" if t not in current_holdings else ""
        print(f"    {name} ({t}){tag}")
    if new_entries:
        names = [reverse_map.get(t, t) for t in new_entries]
        print(f"\n  New entries:  {', '.join(names)}")
    if removed:
        names = [reverse_map.get(t, t) for t in removed]
        print(f"  Removed:      {', '.join(names)}")
    print()
