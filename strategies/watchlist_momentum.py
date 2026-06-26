"""
Watchlist Momentum Strategy
---------------------------
Fetches all items from an Avanza watchlist, computes composite
3 + 6 + 12 month momentum score, and returns the top N.

Works for both funds (developmentThreeMonths etc.) and
stocks/certificates/ETCs (historicalClosingPrices).
"""

from avanza import Avanza
from credentials import AVANZA_CREDENTIALS


def _current_price(info: dict) -> float | None:
    q = info.get('quote', {})
    # Stocks/certificates
    last = q.get('last') or q.get('latest', {}).get('value')
    if last:
        return float(last)
    # Funds use 'nav'
    nav = info.get('nav')
    if nav:
        return float(nav)
    return None


def _momentum_from_fund(info: dict) -> tuple[float, float, float]:
    """Fund API returns development values directly in percentage points."""
    d3m = info.get('developmentThreeMonths') or 0.0
    d6m = info.get('developmentSixMonths')   or 0.0
    d1y = info.get('developmentOneYear')     or 0.0
    return float(d3m), float(d6m), float(d1y)


def _momentum_from_stock(info: dict) -> tuple[float, float, float]:
    """Stocks/certs: compute return from historicalClosingPrices vs current price."""
    hcp  = info.get('historicalClosingPrices', {})
    now  = _current_price(info)
    if not now:
        return 0.0, 0.0, 0.0

    def ret(key):
        past = hcp.get(key)
        if past and past > 0:
            return (now / past - 1) * 100  # convert to percentage points
        return 0.0

    return ret('threeMonths'), ret('sixMonths'), ret('oneYear')


def run_watchlist_momentum(
    watchlist_name: str,
    top_n: int = 3,
    client: Avanza = None,
) -> list[dict]:
    """
    Fetch watchlist, score each item by 3+6+12m momentum, return top_n.

    Returns list of dicts:
        {
            'name':       str,
            'type':       str,    # FUND / STOCK / CERTIFICATE / ...
            'orderbook_id': str,
            'score':      float,  # sum of 3m+6m+12m in pct-points
            'ret_3m':     float,
            'ret_6m':     float,
            'ret_1y':     float,
        }
    """
    if client is None:
        client = Avanza(AVANZA_CREDENTIALS)

    watchlists = client.get_watchlists()
    wl = next((w for w in watchlists if w['name'] == watchlist_name), None)
    if wl is None:
        raise ValueError(f"Watchlist '{watchlist_name}' not found. "
                         f"Available: {[w['name'] for w in watchlists]}")

    items = []
    for entry in wl['watchListItems']:
        oid = entry['orderbookId']
        instrument_type = 'UNKNOWN'
        name = oid
        r3m = r6m = r1y = 0.0

        # Try fund first, fall back to stock/certificate
        try:
            info = client.get_fund_info(oid)
            instrument_type = 'FUND'
            name = info.get('name', oid)
            r3m, r6m, r1y = _momentum_from_fund(info)
        except Exception:
            try:
                info = client.get_stock_info(oid)
                instrument_type = info.get('type', 'STOCK')
                name = info.get('name', oid)
                r3m, r6m, r1y = _momentum_from_stock(info)
            except Exception as e:
                print(f"  ⚠️  Could not fetch {oid}: {e}")
                continue

        score = r3m + r6m + r1y
        items.append({
            'name':         name,
            'type':         instrument_type,
            'orderbook_id': oid,
            'score':        score,
            'ret_3m':       r3m,
            'ret_6m':       r6m,
            'ret_1y':       r1y,
        })

    items.sort(key=lambda x: x['score'], reverse=True)

    print(f"\n{'='*65}")
    print(f"  {watchlist_name}  (top {top_n} of {len(items)})")
    print(f"{'='*65}")
    print(f"  {'#':>2}  {'Name':<38} {'3m':>7}  {'6m':>7}  {'1y':>7}  {'Score':>8}")
    print(f"  {'-'*62}")
    for i, item in enumerate(items, 1):
        sel = '*' if i <= top_n else ' '
        print(
            f"  {sel}{i:>2}  {item['name']:<38} "
            f"{item['ret_3m']:>6.1f}%  {item['ret_6m']:>6.1f}%  "
            f"{item['ret_1y']:>6.1f}%  {item['score']:>8.1f}"
        )

    return items[:top_n]


if __name__ == '__main__':
    for wl in ['Råvaror', 'Fond momentum', 'Pension Momentum']:
        top = run_watchlist_momentum(wl, top_n=3)
        print(f"\n  Selected: {[t['name'] for t in top]}\n")
