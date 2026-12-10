import json
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from .disenchant import DEFAULT_TABLE, FOREVER_SAMPLE_BUCKETS
from .importer import Snapshot
from .tsm import urls

DEFAULT_SETTINGS = {
    'savedvariables_path': '',
    'export_path': '',
    'character': None,
    'realm': None,
    'skills': {'Blacksmithing': 120, 'Mining': 99},
    'skill_overrides': {'3490': 100},
    'max_use_level': 20,
    'min_listed': 3,
    'min_scan_items': 100,
    'cast_seconds': 3,
    'ah_cut': 0.05,
    'assume_enchanter': False,
    'disenchant_table': FOREVER_SAMPLE_BUCKETS,
    'min_disenchant_samples': 20,
    'server_url': 'https://anvilbook.traagel.dev',
    'server_username': '',
    'server_token': '',
    'push_prices': False,
    'published_characters': {},
    # Unix time of each key's last change: the game edits settings too, and the newer change wins.
    'changed_at': {},
    'game_push_handled': 0,
    # TSM is the primary source once a region is selected.  Region is deliberately
    # empty by default: US and EU both publish pvp-horde and guessing would mix markets.
    'tsm_region': '',
    'tsm_realm': 'pvp-horde',
    'tsm_check_minutes': 30,
    'tsm_timeout_seconds': 60,
    'pricing_primary': 'tsm',
    'auctionator_fallback': True,
    'available_gold': 0,
}

SCHEMA = '''
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY,
    file_mtime TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    realm TEXT NOT NULL,
    file_hash TEXT NOT NULL UNIQUE,
    scan_day INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS prices (
    scan_id INTEGER NOT NULL REFERENCES scans(id),
    item_id INTEGER NOT NULL,
    min_price INTEGER NOT NULL,
    available INTEGER NOT NULL,
    day_high INTEGER NOT NULL,
    day INTEGER NOT NULL,
    PRIMARY KEY (scan_id, item_id)
);
CREATE TABLE IF NOT EXISTS vendor_prices (item_id INTEGER PRIMARY KEY, price INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tsm_realm_snapshots (
    url TEXT NOT NULL,
    snapshot_at INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    name TEXT NOT NULL,
    market_value INTEGER,
    min_buyout INTEGER,
    recent INTEGER,
    historical INTEGER,
    PRIMARY KEY (url, snapshot_at, item_id)
);
CREATE TABLE IF NOT EXISTS tsm_region_snapshots (
    url TEXT NOT NULL,
    snapshot_at INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    name TEXT NOT NULL,
    market_value INTEGER,
    historical INTEGER,
    avg_sale_price INTEGER,
    sale_rate REAL,
    sold_per_day REAL,
    PRIMARY KEY (url, snapshot_at, item_id)
);
CREATE TABLE IF NOT EXISTS tsm_source_state (
    url TEXT PRIMARY KEY,
    updated_at INTEGER,
    etag TEXT,
    checked_at INTEGER NOT NULL,
    error TEXT
);
CREATE TABLE IF NOT EXISTS tsm_fetches (
    id INTEGER PRIMARY KEY,
    checked_at INTEGER NOT NULL,
    kind TEXT NOT NULL,
    ok INTEGER NOT NULL,
    report TEXT NOT NULL
);
'''

# Auctionator keeps the last price of items that are no longer listed, so only rows
# seen on the scan's latest day count as listed.
LISTED = 'p.day = s.scan_day'


class Store:
    def __init__(self, path: Path | str):
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._db.executescript(SCHEMA)

    def _query(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def has_hash(self, file_hash: str) -> bool:
        return bool(self._query('SELECT 1 FROM scans WHERE file_hash = ?', (file_hash,)))

    def add_scan(self, snap: Snapshot, file_mtime: datetime, file_hash: str) -> int | None:
        scan_day = max(p.day for p in snap.prices)
        now = datetime.now(timezone.utc).isoformat(timespec='seconds')
        with self._lock, self._db:
            try:
                cur = self._db.execute(
                    'INSERT INTO scans (file_mtime, imported_at, realm, file_hash, scan_day) VALUES (?, ?, ?, ?, ?)',
                    (file_mtime.isoformat(), now, snap.realm, file_hash, scan_day))
            except sqlite3.IntegrityError:
                return None
            scan_id = cur.lastrowid
            self._db.executemany(
                'INSERT INTO prices VALUES (?, ?, ?, ?, ?, ?)',
                [(scan_id, p.item_id, p.min_price, p.available, p.day_high, p.day) for p in snap.prices])
            self._db.executemany(
                'INSERT INTO vendor_prices VALUES (?, ?) ON CONFLICT(item_id) DO UPDATE SET price = excluded.price',
                list(snap.vendor_prices.items()))
            return scan_id

    def scans(self) -> list[dict]:
        rows = self._query(f'''
            SELECT s.id, s.file_mtime, s.realm, COUNT(p.item_id) AS items
            FROM scans s LEFT JOIN prices p ON p.scan_id = s.id AND {LISTED}
            GROUP BY s.id ORDER BY s.id''')
        return [dict(r) for r in rows]

    def latest_scan_id(self) -> int | None:
        row = self._query('SELECT MAX(id) AS id FROM scans')[0]
        return row['id']

    def prices(self, scan_id: int) -> dict[int, dict]:
        rows = self._query(f'''
            SELECT p.item_id, p.min_price, p.available, p.day_high
            FROM prices p JOIN scans s ON s.id = p.scan_id
            WHERE p.scan_id = ? AND {LISTED}''', (scan_id,))
        return {r['item_id']: dict(r) for r in rows}

    def item_ids(self) -> set[int]:
        return {r['item_id'] for r in self._query('SELECT DISTINCT item_id FROM prices')} | self.tsm_prices().keys()

    def tsm_state(self, url: str) -> dict:
        rows = self._query('SELECT * FROM tsm_source_state WHERE url = ?', (url,))
        return dict(rows[0]) if rows else {}

    def add_tsm_snapshot(self, kind: str, rows: list[tuple], updated_at: int,
                         etag: str | None, url: str) -> int:
        if kind not in ('realm', 'region'):
            raise ValueError(f'unknown TSM kind: {kind}')
        table = f'tsm_{kind}_snapshots'
        placeholders = ','.join('?' * (len(rows[0]) + 2))
        with self._lock, self._db:
            before = self._db.total_changes
            self._db.executemany(f'INSERT OR IGNORE INTO {table} VALUES ({placeholders})',
                                 ((url, updated_at, *row) for row in rows))
            inserted = self._db.total_changes - before
            self._db.execute('''INSERT INTO tsm_source_state(url, updated_at, etag, checked_at, error)
                                VALUES (?, ?, ?, ?, NULL)
                                ON CONFLICT(url) DO UPDATE SET updated_at=excluded.updated_at,
                                etag=excluded.etag, checked_at=excluded.checked_at, error=NULL
                                WHERE excluded.updated_at >= tsm_source_state.updated_at
                                   OR tsm_source_state.updated_at IS NULL''',
                             (url, updated_at, etag, int(time.time())))
        return inserted

    def log_tsm_fetch(self, report: dict) -> None:
        now = int(time.time())
        kind = str(report.get('kind') or 'unknown')
        error = report.get('error')
        with self._lock, self._db:
            self._db.execute('INSERT INTO tsm_fetches(checked_at, kind, ok, report) VALUES (?, ?, ?, ?)',
                             (now, kind, bool(report.get('ok')), json.dumps(report)))
            if report.get('url'):
                self._db.execute('''INSERT INTO tsm_source_state(url, checked_at, error)
                                    VALUES (?, ?, ?) ON CONFLICT(url) DO UPDATE SET
                                    checked_at=excluded.checked_at, error=excluded.error''',
                                 (report['url'], now, error))

    def tsm_status(self) -> dict[str, dict]:
        return {kind: self.tsm_state(url) for kind, url in self.tsm_urls().items()}

    def tsm_urls(self) -> dict[str, str]:
        settings = self.settings()
        return urls(settings['tsm_region'], settings['tsm_realm']) if settings['tsm_region'] else {}

    def tsm_prices(self) -> dict[int, dict]:
        """Latest realm price joined with latest regional demand metrics."""
        sources = self.tsm_urls()
        if not sources:
            return {}
        rows = self._query('''
            SELECT rr.item_id, rr.name, rr.updated_at, rr.market_value, rr.min_buyout,
                   rr.recent, rr.historical, rg.avg_sale_price, rg.sale_rate, rg.sold_per_day,
                   rg.updated_at AS region_updated_at
            FROM tsm_realm_snapshots rr
            JOIN tsm_source_state rs ON rs.url = rr.url AND rs.updated_at = rr.snapshot_at
            LEFT JOIN tsm_source_state gs ON gs.url = ?
            LEFT JOIN tsm_region_snapshots rg ON rg.item_id = rr.item_id AND rg.url = gs.url
                 AND rg.snapshot_at = gs.updated_at
            WHERE rr.url = ?
        ''', (sources['region'], sources['realm']))
        out = {}
        for r in rows:
            price = r['min_buyout']
            if price is None or price <= 0:
                continue
            out[r['item_id']] = {
                'item_id': r['item_id'], 'min_price': price, 'available': None,
                'day_high': r['market_value'] or price, 'source': 'tsm_realm',
                'updated_at': r['updated_at'], 'market_value': r['market_value'],
                'min_buyout': r['min_buyout'], 'recent': r['recent'],
                'historical': r['historical'], 'avg_sale_price': r['avg_sale_price'],
                'sale_rate': r['sale_rate'], 'sold_per_day': r['sold_per_day'],
                'region_updated_at': r['region_updated_at'], 'name': r['name'],
            }
        return out

    def effective_prices(self) -> dict[int, dict]:
        settings = self.settings()
        scan_id = self.latest_scan_id()
        auctionator = self.prices(scan_id) if scan_id else {}
        for row in auctionator.values():
            row.update(source='auctionator')
        tsm = self.tsm_prices()
        if settings['pricing_primary'] == 'auctionator':
            return {**tsm, **auctionator} if settings['auctionator_fallback'] else auctionator
        return {**auctionator, **tsm} if settings['auctionator_fallback'] else tsm

    def vendor_prices(self) -> dict[int, int]:
        return {r['item_id']: r['price'] for r in self._query('SELECT item_id, price FROM vendor_prices')}

    def history(self, item_id: int) -> list[dict]:
        rows = self._query(f'''
            SELECT s.id AS scan_id, s.file_mtime, p.min_price, COALESCE(p.available, 0) AS available
            FROM scans s LEFT JOIN prices p ON p.scan_id = s.id AND p.item_id = ? AND {LISTED}
            ORDER BY s.id''', (item_id,))
        return [dict(r) for r in rows]

    def sellthrough(self, from_id: int, to_id: int) -> list[dict]:
        a, b = self.prices(from_id), self.prices(to_id)
        rows = []
        for item_id in a.keys() | b.keys():
            before, after = a.get(item_id, {}), b.get(item_id, {})
            rows.append({
                'item_id': item_id,
                'from_available': before.get('available', 0),
                'to_available': after.get('available', 0),
                'change': after.get('available', 0) - before.get('available', 0),
                'from_price': before.get('min_price'),
                'to_price': after.get('min_price'),
            })
        rows.sort(key=lambda r: (r['change'], r['item_id']))
        return rows

    def settings(self) -> dict:
        stored = {r['key']: json.loads(r['value']) for r in self._query('SELECT key, value FROM settings')}
        if stored.get('disenchant_table') == DEFAULT_TABLE:
            stored['disenchant_table'] = FOREVER_SAMPLE_BUCKETS
        return {**DEFAULT_SETTINGS, **stored}

    def save_settings(self, values: dict) -> dict:
        unknown = values.keys() - DEFAULT_SETTINGS.keys()
        if unknown:
            raise KeyError(f'unknown settings: {sorted(unknown)}')
        current = self.settings()
        # The web form saves every field; stamping unchanged ones would beat newer game edits.
        now = int(time.time())
        stamped = {k: now for k, v in values.items() if k != 'changed_at' and current.get(k) != v}
        if stamped:
            values = {**values, 'changed_at': {**current['changed_at'], **stamped}}
        with self._lock, self._db:
            self._db.executemany(
                'INSERT INTO settings VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value',
                [(k, json.dumps(v)) for k, v in values.items()])
        return self.settings()
