"""
Master runner - execute all Borsdata stock strategies,
compute portfolio allocations, and email results.

Holdings and portfolio values are fetched live from Avanza.
Borsdata JSON files provide the stock screening universe.

Target allocations (% of total portfolio):
  Trending Quality : 20%
  Trending Value   : 20%
  Momentum         : 10%

Usage:
    python run_strategies.py \
        --value-json     data/borsdata_value.json \
        --quality-json   data/borsdata_quality.json \
        --momentum-json  data/borsdata_momentum.json \
        [--email         emilbostrom@gmail.com]
"""

import argparse
import os
import smtplib
import sys
from datetime import date
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

import pandas as pd
import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from strategies.borsdata_momentum import run as run_momentum
from strategies.borsdata_value import run as run_value
from strategies.borsdata_quality import run as run_quality
from avanza_holdings import fetch_strategy_holdings
from credentials import AVANZA_CREDENTIALS
from strategies.watchlist_momentum import run_watchlist_momentum
from avanza import Avanza

# ---------------------------------------------------------------------------
# Portfolio target weights (fraction of TOTAL portfolio)
# ---------------------------------------------------------------------------
STRATEGY_TARGET_PCT = {
    "Momentum":        0.10,
    "Trending Value":  0.20,
    "Trending Quality": 0.20,
}


# ---------------------------------------------------------------------------
# Portfolio weighting (inverse volatility within a strategy)
# ---------------------------------------------------------------------------

def get_volatility(ticker: str, period: str = "1y") -> float:
    try:
        data = yf.download(ticker, period=period, interval="1d", progress=False)["Close"]
        returns = data.pct_change().dropna()
        if len(returns) < 20:
            return None
        std = returns.std()
        if hasattr(std, "item"):
            std = std.item()
        return float(std)
    except Exception:
        return None


def calculate_allocations(tickers: list, total_cash: float) -> pd.DataFrame:
    """Inverse-volatility-weighted allocation of total_cash across tickers."""
    print(f"  Calculating volatility for {len(tickers)} tickers ...")
    volatilities = {}
    for t in tickers:
        vol = get_volatility(t)
        if vol and vol > 0:
            volatilities[t] = vol

    if not volatilities:
        n = len(tickers)
        df = pd.DataFrame({
            "Weight":        [1 / n] * n,
            "Weight_pct":    [100 / n] * n,
            "Allocation_SEK": [total_cash / n] * n,
        }, index=tickers)
        return df

    inv_vol   = {t: 1 / v for t, v in volatilities.items()}
    total_inv = sum(inv_vol.values())
    weights   = {t: iv / total_inv for t, iv in inv_vol.items()}

    df = pd.DataFrame.from_dict(weights, orient="index", columns=["Weight"])
    df["Allocation_SEK"] = (df["Weight"] * total_cash).round(0)
    df["Weight_pct"]     = (df["Weight"] * 100).round(1)
    return df


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

def send_email(recipient: str, subject: str, body_html: str):
    gmail_user    = os.environ.get("GMAIL_USER", "").strip()
    app_password  = os.environ.get("GMAIL_APP_PASSWORD", "").strip()

    if not gmail_user or not app_password:
        print("\n⚠️  Email not sent: GMAIL_USER or GMAIL_APP_PASSWORD missing in .env")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = gmail_user
    msg["To"]      = recipient
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(gmail_user, app_password)
            server.sendmail(gmail_user, recipient, msg.as_string())
        print(f"\n✅  Email sent to {recipient}")
    except smtplib.SMTPAuthenticationError:
        print("\n❌  Email failed: Gmail authentication error.")
    except Exception as e:
        print(f"\n❌  Email failed: {e}")


# ---------------------------------------------------------------------------
# Report formatting
# ---------------------------------------------------------------------------

def format_strategy_report_text(
    name: str,
    selected: list,
    allocations: pd.DataFrame,
    ticker_map: dict,
    holdings_sek: dict,
    target_sek: float,
    account_sek: float,
) -> str:
    reverse_map = {v: k for k, v in ticker_map.items()}
    transfer    = max(0.0, target_sek - account_sek)

    lines = []
    lines.append(f"\n{'='*80}")
    lines.append(f"  {name}  —  target: {target_sek:,.0f} SEK  |  "
                 f"account: {account_sek:,.0f} SEK  |  "
                 f"transfer needed: {transfer:+,.0f} SEK")
    lines.append(f"{'='*80}")
    lines.append(
        f"{'#':>3}  {'Company':<25} {'Ticker':<15} {'Wt%':>5}  "
        f"{'Target SEK':>11}  {'Current SEK':>11}  {'Change':>10}"
    )
    lines.append("-" * 80)

    for i, ticker in enumerate(selected, 1):
        company = reverse_map.get(ticker, ticker)
        weight  = allocations.loc[ticker, "Weight_pct"]     if ticker in allocations.index else 0
        alloc   = allocations.loc[ticker, "Allocation_SEK"] if ticker in allocations.index else 0
        current = holdings_sek.get(ticker, 0)
        change  = alloc - current
        lines.append(
            f"{i:>3}  {company:<25} {ticker:<15} {weight:>5.1f}  "
            f"{alloc:>11,.0f}  {current:>11,.0f}  {change:>+10,.0f}"
        )

    total = allocations["Allocation_SEK"].sum() if "Allocation_SEK" in allocations.columns else 0
    lines.append(f"\n  Stock total: {total:,.0f} SEK  (cash buffer: {account_sek - total:+,.0f} SEK)")
    return "\n".join(lines)


def format_strategy_report_html(
    name: str,
    selected: list,
    allocations: pd.DataFrame,
    ticker_map: dict,
    holdings_sek: dict,
    target_sek: float,
    account_sek: float,
) -> str:
    reverse_map = {v: k for k, v in ticker_map.items()}
    transfer    = max(0.0, target_sek - account_sek)

    lines = []
    lines.append(f"<h2>{name}</h2>")
    lines.append(
        f"<p>Target: <strong>{target_sek:,.0f} SEK</strong> &nbsp;|&nbsp; "
        f"Account: <strong>{account_sek:,.0f} SEK</strong> &nbsp;|&nbsp; "
        f"Transfer needed: <strong style='color:{'red' if transfer>0 else 'green'}'>"
        f"{transfer:+,.0f} SEK</strong></p>"
    )
    lines.append("<table border='1' cellpadding='5' cellspacing='0'>")
    lines.append(
        "<tr><th>#</th><th>Company</th><th>Ticker</th>"
        "<th>Weight %</th><th>Target SEK</th><th>Current SEK</th><th>Change SEK</th></tr>"
    )

    for i, ticker in enumerate(selected, 1):
        company = reverse_map.get(ticker, ticker)
        weight  = allocations.loc[ticker, "Weight_pct"]     if ticker in allocations.index else 0
        alloc   = allocations.loc[ticker, "Allocation_SEK"] if ticker in allocations.index else 0
        current = holdings_sek.get(ticker, 0)
        change  = alloc - current
        color   = "green" if change > 0 else ("red" if change < 0 else "black")
        lines.append(
            f"<tr><td>{i}</td><td>{company}</td><td>{ticker}</td>"
            f"<td>{weight:.1f}%</td><td>{alloc:,.0f}</td><td>{current:,.0f}</td>"
            f"<td style='color:{color}'>{change:+,.0f}</td></tr>"
        )

    total = allocations["Allocation_SEK"].sum() if "Allocation_SEK" in allocations.columns else 0
    lines.append("</table>")
    lines.append(f"<p>Stock total: <strong>{total:,.0f} SEK</strong></p>")
    return "\n".join(lines)



def format_watchlist_report_text(watchlist_name: str, items: list) -> str:
    sep = "=" * 65
    dash = "-" * 62
    lines = [
        "",
        sep,
        f"  {watchlist_name} — Top {len(items)}",
        sep,
        f"  {'#':>2}  {'Name':<38} {'3m':>7}  {'6m':>7}  {'1y':>7}  {'Score':>8}",
        f"  {dash}",
    ]
    for i, item in enumerate(items, 1):
        lines.append(
            f"  {i:>3}  {item['name']:<38} "
            f"{item['ret_3m']:>6.1f}%  {item['ret_6m']:>6.1f}%  "
            f"{item['ret_1y']:>6.1f}%  {item['score']:>8.1f}"
        )
    return "\n".join(lines)


def format_watchlist_report_html(watchlist_name: str, items: list) -> str:
    rows = [
        f"<h2>{watchlist_name}</h2>",
        "<table border='1' cellpadding='5' cellspacing='0'>",
        "<tr><th>#</th><th>Name</th><th>Type</th>"
        "<th>3m %</th><th>6m %</th><th>1y %</th><th>Score</th></tr>",
    ]
    for i, item in enumerate(items, 1):
        rows.append(
            f"<tr><td>{i}</td><td>{item['name']}</td><td>{item['type']}</td>"
            f"<td>{item['ret_3m']:.1f}%</td><td>{item['ret_6m']:.1f}%</td>"
            f"<td>{item['ret_1y']:.1f}%</td><td>{item['score']:.1f}</td></tr>"
        )
    rows.append("</table>")
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run all Borsdata stock strategies")
    parser.add_argument("--momentum-json", type=str, default=None)
    parser.add_argument("--value-json",    type=str, default=None)
    parser.add_argument("--quality-json",  type=str, default=None)
    parser.add_argument("--email",         type=str, default=None)
    parser.add_argument("--skip-avanza", action="store_true",
                        help="Skip Avanza API (use existing JSON holdings instead)")
    parser.add_argument("--no-watchlists", action="store_true",
                        help="Skip watchlist momentum strategies")
    args = parser.parse_args()

    # ── Fetch live holdings & total portfolio value from Avanza ──────────────
    avanza_data        = {}
    total_portfolio_sek = 0.0

    if not args.skip_avanza:
        print("\n" + "=" * 60)
        print("  FETCHING LIVE HOLDINGS FROM AVANZA")
        print("=" * 60)
        try:
            avanza_data, total_portfolio_sek = fetch_strategy_holdings()
            print(f"\n  Total portfolio value: {total_portfolio_sek:,.0f} SEK\n")
            for strat, data in avanza_data.items():
                target_pct = STRATEGY_TARGET_PCT.get(
                    {"quality": "Trending Quality", "value": "Trending Value",
                     "momentum": "Momentum"}[strat], 0
                )
                target_sek = total_portfolio_sek * target_pct
                transfer   = max(0.0, target_sek - data['account_sek'])
                print(
                    f"  {strat:<10}  account: {data['account_sek']:>10,.0f} SEK  "
                    f"target ({target_pct*100:.0f}%): {target_sek:>10,.0f} SEK  "
                    f"transfer: {transfer:>+10,.0f} SEK"
                )
        except Exception as e:
            print(f"⚠️  Avanza fetch failed: {e}")
            print("   Falling back to JSON holdings.")

    results = {}  # name -> (selected, ticker_map, target_sek, account_sek, holdings_sek)

    def _target(strategy_name: str) -> float:
        return total_portfolio_sek * STRATEGY_TARGET_PCT.get(strategy_name, 0)

    if args.momentum_json:
        print("\n" + "=" * 60)
        print("  RUNNING: Momentum Strategy")
        print("=" * 60)
        h = avanza_data.get('momentum', {})
        selected, ticker_map = run_momentum(
            args.momentum_json,
            current_holdings=h.get('current_holdings'),
            holdings_sek=h.get('holdings_sek'),
            total_sek=_target("Momentum"),
        )
        results["Momentum"] = (
            selected, ticker_map,
            _target("Momentum"),
            h.get('account_sek', 0),
            h.get('holdings_sek', {}),
        )

    if args.value_json:
        print("\n" + "=" * 60)
        print("  RUNNING: Trending Value Strategy")
        print("=" * 60)
        h = avanza_data.get('value', {})
        selected, ticker_map = run_value(
            args.value_json,
            current_holdings=h.get('current_holdings'),
            holdings_sek=h.get('holdings_sek'),
            total_sek=_target("Trending Value"),
        )
        results["Trending Value"] = (
            selected, ticker_map,
            _target("Trending Value"),
            h.get('account_sek', 0),
            h.get('holdings_sek', {}),
        )

    if args.quality_json:
        print("\n" + "=" * 60)
        print("  RUNNING: Trending Quality Strategy")
        print("=" * 60)
        h = avanza_data.get('quality', {})
        selected, ticker_map = run_quality(
            args.quality_json,
            current_holdings=h.get('current_holdings'),
            holdings_sek=h.get('holdings_sek'),
            total_sek=_target("Trending Quality"),
        )
        results["Trending Quality"] = (
            selected, ticker_map,
            _target("Trending Quality"),
            h.get('account_sek', 0),
            h.get('holdings_sek', {}),
        )

    # ── Watchlist momentum strategies ────────────────────────────────────────
    watchlist_results = {}  # name -> list of top items
    WATCHLISTS = {
        'Råvaror':         4,
        'Fond momentum':   3,
        'Pension Momentum': 3,
    }

    if not args.no_watchlists and not args.skip_avanza:
        print("\n" + "=" * 60)
        print("  WATCHLIST MOMENTUM STRATEGIES")
        print("=" * 60)
        try:
            wl_client = Avanza(AVANZA_CREDENTIALS)
            for wl_name, top_n in WATCHLISTS.items():
                top = run_watchlist_momentum(wl_name, top_n=top_n, client=wl_client)
                watchlist_results[wl_name] = top
        except Exception as e:
            print(f"⚠️  Watchlist fetch failed: {e}")

    if not results and not watchlist_results:
        print("No strategies run. Provide at least one --*-json argument.")
        return

    # ── Calculate allocations ─────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  CALCULATING PORTFOLIO ALLOCATIONS")
    print("=" * 60)

    report_parts_text = []
    report_parts_html = []

    for name, (selected, ticker_map, target_sek, account_sek, holdings_sek) in results.items():
        transfer = max(0.0, target_sek - account_sek)
        print(f"\n{name}:  target {target_sek:,.0f} SEK  |  "
              f"account {account_sek:,.0f} SEK  |  transfer needed: {transfer:+,.0f} SEK")
        allocations = calculate_allocations(selected, target_sek)
        print(allocations[["Weight_pct", "Allocation_SEK"]].to_string())

        report_parts_text.append(format_strategy_report_text(
            name, selected, allocations, ticker_map, holdings_sek, target_sek, account_sek
        ))
        report_parts_html.append(format_strategy_report_html(
            name, selected, allocations, ticker_map, holdings_sek, target_sek, account_sek
        ))

    # ── Watchlist reports ────────────────────────────────────────────────────
    for wl_name, items in watchlist_results.items():
        report_parts_text.append(format_watchlist_report_text(wl_name, items))
        report_parts_html.append(format_watchlist_report_html(wl_name, items))

        # ── Transfer summary ──────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  TRANSFER SUMMARY")
    print("=" * 60)
    total_transfer = 0.0
    for name, (_, _, target_sek, account_sek, _) in results.items():
        transfer = target_sek - account_sek
        flag = "  ← transfer needed" if transfer > 0 else ""
        print(f"  {name:<22}  target: {target_sek:>10,.0f}  "
              f"account: {account_sek:>10,.0f}  diff: {transfer:>+10,.0f}{flag}")
        if transfer > 0:
            total_transfer += transfer
    if total_transfer > 0:
        print(f"\n  Total to transfer in: {total_transfer:,.0f} SEK")

    # Print text report
    print("\n".join(report_parts_text))

    if args.email:
        subject   = f"Strategi-rapport {date.today()}"
        body_html = (
            f"<html><body><h1>Strategi-rapport {date.today()}</h1>"
            f"<p>Total portfolio: <strong>{total_portfolio_sek:,.0f} SEK</strong></p>"
            + "\n".join(report_parts_html)
            + "</body></html>"
        )
        send_email(args.email, subject, body_html)

    print("\nDone.")


if __name__ == "__main__":
    main()
