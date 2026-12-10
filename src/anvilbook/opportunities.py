"""Non-crafting market exits which use the same verified item and price data."""


def direct_disenchants(calc, gold: int = 0) -> list[dict]:
    rows = []
    for item_id, price in calc.prices.items():
        item = calc.items.get(item_id)
        if not item:
            continue
        buy = price.get('min_price')
        value = calc.disenchant_value(item)
        if not buy or value <= buy:
            continue
        profit = value - buy
        if gold and buy > gold:
            continue
        rows.append({
            'kind': 'buy_disenchant', 'item_id': item_id, 'name': item.get('name') or str(item_id),
            'cost': buy, 'revenue': value, 'profit': profit, 'capital_required': buy,
            'per_hour': profit * 3600 / calc.s.cast_seconds,
            'price_source': price.get('source'), 'price_updated_at': price.get('updated_at'),
            'sold_per_day': price.get('sold_per_day'), 'sale_rate': price.get('sale_rate'),
            'data_quality': 'estimated_yield',
            'explanation': 'Disenchant yield is expected value; material prices include the configured AH cut.',
        })
    return sorted(rows, key=lambda r: (-r['profit'], r['item_id']))


def vendor_arbitrage(items: dict[int, dict], prices: dict[int, dict], gold: int = 0) -> list[dict]:
    rows = []
    for item_id, price in prices.items():
        item = items.get(item_id) or {}
        buy, sell = price.get('min_price'), item.get('sellPrice')
        if not buy or not sell or sell <= buy or (gold and buy > gold):
            continue
        rows.append({
            'kind': 'buy_vendor', 'item_id': item_id, 'name': item.get('name') or str(item_id),
            'cost': buy, 'revenue': sell, 'profit': sell - buy, 'capital_required': buy,
            'per_hour': None, 'price_source': price.get('source'),
            'price_updated_at': price.get('updated_at'), 'sold_per_day': None, 'sale_rate': None,
            'data_quality': 'verified_vendor_price',
            'explanation': 'Vendor value comes from Forever item data; vendor sales have no auction-house cut.',
        })
    return sorted(rows, key=lambda r: (-r['profit'], r['item_id']))
