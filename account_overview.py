from avanza import Avanza

avanza = Avanza({
    'username': 'emilbostrom',
    'password': 'gTRXst3fUzdqj8#!',
    'totpSecret': 'LLDVIMPUSZFD5MXLU6UAL3EE7AOSBCWI'
})

# ── Total overview ──────────────────────────────────────────────────────────
overview = avanza.get_overview()

total_value = sum(a['totalValue']['value'] for a in overview['accounts'])
total_profit = sum(a['profit']['absolute']['value'] for a in overview['accounts'])
print("=== TOTAL ACCOUNT OVERVIEW ===")
print(f"Total value:      {total_value:>12,.2f} SEK")
print(f"Total profit:     {total_profit:>+12,.2f} SEK")

# ── ISK accounts ────────────────────────────────────────────────────────────
isk_accounts = [a for a in overview['accounts'] if a['type'] == 'INVESTERINGSSPARKONTO']
print(f"\n=== ISK ACCOUNTS ({len(isk_accounts)}) ===")
for acc in isk_accounts:
    name = acc['name'].get('userDefinedName') or acc['name']['defaultName']
    value = acc['totalValue']['value']
    profit_abs = acc['profit']['absolute']['value']
    profit_rel = acc['profit']['relative']['value']
    ytd_abs = acc['performance']['THIS_YEAR']['absolute']['value']
    ytd_rel = acc['performance']['THIS_YEAR']['relative']['value']
    print(f"\n  {name} (ID: {acc['id']})")
    print(f"    Total value:  {value:>12,.2f} SEK")
    print(f"    All-time P&L: {profit_abs:>+12,.2f} SEK  ({profit_rel:+.2f}%)")
    print(f"    YTD:          {ytd_abs:>+12,.2f} SEK  ({ytd_rel:+.2f}%)")

# ── Individual holdings per ISK ─────────────────────────────────────────────
isk_ids = {a['id'] for a in isk_accounts}
positions = avanza.get_accounts_positions()

holdings = {}  # account_id -> list of positions
for pos in positions.get('withOrderbook', []):
    acc_id = pos['account']['id']
    if acc_id in isk_ids:
        holdings.setdefault(acc_id, []).append(pos)

for acc in isk_accounts:
    acc_id = acc['id']
    name = acc['name'].get('userDefinedName') or acc['name']['defaultName']
    print(f"\n=== Holdings: {name} ===")
    acc_holdings = holdings.get(acc_id, [])
    if not acc_holdings:
        print("  (no positions)")
        continue
    # Sort by value descending
    acc_holdings.sort(key=lambda p: p['value']['value'], reverse=True)
    print(f"  {'Name':<35} {'Qty':>6}  {'Value (SEK)':>14}  {'Avg price':>12}  {'Last price':>12}  {'P&L':>10}")
    print(f"  {'-'*35} {'-'*6}  {'-'*14}  {'-'*12}  {'-'*12}  {'-'*10}")
    for pos in acc_holdings:
        inst_name = pos['instrument']['name']
        qty = int(pos['volume']['value'])
        value = pos['value']['value']
        avg = pos['averageAcquiredPrice']['value']
        currency = pos['instrument']['currency']
        last = pos['instrument']['orderbook']['quote']['latest']['value']
        pnl_rel = pos.get('profitPercent', {})
        # profit % lives on the position itself
        profit_pct = ((last - avg) / avg * 100) if avg else 0
        last_ccy = pos['instrument']['orderbook']['quote']['latest']['unit']
        print(f"  {inst_name:<35} {qty:>6}  {value:>14,.2f}  {avg:>11.2f}{currency[0]}  {last:>11.2f}{last_ccy[0]}  {profit_pct:>+9.1f}%")
