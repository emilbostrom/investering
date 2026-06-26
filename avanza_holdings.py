"""
avanza_holdings.py
------------------
Fetch live holdings from Avanza and map them to Yahoo Finance tickers.

Returns per-strategy holdings plus the total portfolio value across all accounts.
"""

from avanza import Avanza
from strategies.common import load_ticker_map
from credentials import AVANZA_CREDENTIALS, AVANZA_STRATEGY_ACCOUNTS


def _connect() -> Avanza:
    return Avanza(AVANZA_CREDENTIALS)


def fetch_strategy_holdings() -> tuple[dict, float]:
    """
    Returns:
        strategies : dict keyed by strategy name ('quality', 'value', 'momentum')
            {
                'quality': {
                    'current_holdings': ['NREST.ST', ...],
                    'holdings_sek':     {'NREST.ST': 14300.0, ...},
                    'account_sek':      60538.39,   # current account total value
                },
                ...
            }
        total_portfolio_sek : float  — total value across ALL Avanza accounts
    """
    client = _connect()
    ticker_map = load_ticker_map()

    all_positions = client.get_accounts_positions()

    positions_by_account: dict[str, list] = {}
    for pos in all_positions.get('withOrderbook', []):
        acc_id = pos['account']['id']
        positions_by_account.setdefault(acc_id, []).append(pos)

    overview = client.get_overview()
    total_by_account = {
        acc['id']: acc['totalValue']['value']
        for acc in overview['accounts']
    }
    total_portfolio_sek = sum(total_by_account.values())

    result = {}
    unmapped: dict[str, list] = {}

    for strategy, account_id in AVANZA_STRATEGY_ACCOUNTS.items():
        positions = positions_by_account.get(account_id, [])
        account_sek = total_by_account.get(account_id, 0.0)

        holdings_sek = {}
        not_found = []

        for pos in positions:
            name = pos['instrument']['name']
            value = pos['value']['value']
            ticker = ticker_map.get(name)
            if ticker:
                holdings_sek[ticker] = holdings_sek.get(ticker, 0.0) + value
            else:
                not_found.append(name)

        if not_found:
            unmapped[strategy] = not_found

        result[strategy] = {
            'current_holdings': list(holdings_sek.keys()),
            'holdings_sek':     holdings_sek,
            'account_sek':      account_sek,
        }

    if unmapped:
        print("\n⚠️  Some Avanza positions could not be mapped to Yahoo tickers:")
        for strategy, names in unmapped.items():
            for name in names:
                print(f"   [{strategy}] '{name}' - add to stockholm_tickers.json")

    return result, total_portfolio_sek


if __name__ == '__main__':
    import json
    strategies, total = fetch_strategy_holdings()
    print(f"\nTotal portfolio: {total:,.0f} SEK\n")
    print(json.dumps(strategies, indent=2, ensure_ascii=False))
