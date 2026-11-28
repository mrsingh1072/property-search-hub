"""Read-only, paginated property statistics for the ApnaGhar administrator."""
from collections import Counter
from datetime import datetime, timezone
from city_config import CITY


def _rows(client, table, columns, filters):
    start = 0
    while True:
        query = client.table(table).select(columns, count='exact')
        for column, value in filters.items():
            query = query.eq(column, value)
        result = query.order('id').range(start, start + 499).execute()
        batch = result.data or []
        total = getattr(result, 'count', None)
        if not batch:
            if isinstance(total, int) and start < total:
                raise RuntimeError('Incomplete property statistics')
            return
        yield from batch
        start += len(batch)
        if isinstance(total, int):
            if start >= total:
                return
        elif len(batch) < 500:
            return


def _purpose(transaction):
    if not isinstance(transaction, dict):
        return 'unspecified'
    value = ' '.join(str(transaction.get('transaction_type') or '').replace('_', ' ').replace('-', ' ').casefold().split())
    if value in {'rent', 'rental', 'for rent', 'for rental', 'lease', 'for lease'}:
        return 'rent'
    if value in {'sale', 'resale', 'for sale', 'new sale', 'new booking', 'purchase', 'buy'}:
        return 'sale'
    return 'unspecified'


def property_overview(client):
    counts = Counter({key: 0 for key in ('total', 'available', 'sold', 'rented', 'booked', 'off_market',
                                        'available_for_sale', 'available_for_rent', 'available_unspecified')})
    areas = {}
    for row in _rows(client, 'properties', 'id,status,area_name,transaction:data->transaction', {'city': CITY}):
        status = str(row.get('status') or '').strip().casefold()
        state = status if status in {'available', 'sold', 'rented', 'booked'} else 'off_market'
        counts['total'] += 1
        counts[state] += 1
        if state == 'available':
            purpose = _purpose(row.get('transaction'))
            counts[{'sale': 'available_for_sale', 'rent': 'available_for_rent', 'unspecified': 'available_unspecified'}[purpose]] += 1
        name = ' '.join(str(row.get('area_name') or '').split()) or 'Area not specified'
        key = name.casefold()
        if key not in areas:
            areas[key] = {'area': name, **{field: 0 for field in ('total', 'available', 'sold', 'rented', 'booked', 'off_market')}}
        areas[key]['total'] += 1
        areas[key][state] += 1
    completed = {'purchases': 0, 'rentals': 0}
    for row in _rows(client, 'property_transactions', 'id,transaction_type', {'property_snapshot->>city': CITY}):
        kind = row.get('transaction_type')
        if kind == 'purchase':
            completed['purchases'] += 1
        elif kind == 'rent':
            completed['rentals'] += 1
    return {'city': CITY, 'listings': dict(counts), 'completed': completed,
            'areas': sorted(areas.values(), key=lambda row: (-row['total'], row['area'].casefold())),
            'updated_at': datetime.now(timezone.utc).isoformat()}
