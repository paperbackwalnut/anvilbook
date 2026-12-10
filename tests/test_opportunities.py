import socket

from anvilbook.app import available_port
from anvilbook.craft import Calculator, CraftSettings
from anvilbook.opportunities import direct_disenchants, vendor_arbitrage


def settings():
    return CraftSettings(skills={'Enchanting': 150}, skill_overrides={}, max_use_level=60,
                         min_listed=0, cast_seconds=3, ah_cut=.05, disenchanter=True,
                         disenchant_table=[{'quality': 'Uncommon', 'maxLevel': 25,
                                            'weapon': [[10940, 1.0, 4]], 'armor': []}])


def test_direct_purchase_to_disenchant_and_gold_filter():
    items = {1: {'name': 'Test Dagger', 'quality': 'Uncommon', 'itemLevel': 20, 'class': 'Weapon'},
             10940: {'name': 'Strange Dust'}}
    prices = {1: {'min_price': 400, 'source': 'tsm_realm', 'updated_at': 1000},
              10940: {'min_price': 200}}
    rows = direct_disenchants(Calculator(items, prices, {}, settings()))
    assert rows[0]['profit'] == 360  # 4 * 200 * .95 - 400
    assert direct_disenchants(Calculator(items, prices, {}, settings()), gold=399) == []


def test_purchase_to_vendor_uses_forever_vendor_value_without_ah_cut():
    rows = vendor_arbitrage({1: {'name': 'Vendor Me', 'sellPrice': 125}},
                            {1: {'min_price': 100, 'source': 'tsm_realm'}})
    assert rows[0]['profit'] == 25 and rows[0]['revenue'] == 125


def test_port_conflict_chooses_next_port():
    with socket.socket() as held:
        held.bind(('127.0.0.1', 0))
        port = held.getsockname()[1]
        assert available_port('127.0.0.1', port, attempts=3) != port
