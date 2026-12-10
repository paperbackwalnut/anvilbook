import pytest

from anvilbook import tsm

REALM = (
    'itemId,name,marketValue,minBuyout,recent,historical,updatedAt\n'
    '2318,Light Leather,120,100,110,130,2026-12-10T12:00:00Z\n'
    '4234,"Heavy Leather, Cured",900,,850,1000,2026-12-10T12:00:00Z\n'
)
REGION = (
    '\ufeffitemId,name,marketValue,historical,avgSalePrice,saleRate,soldPerDay,updatedAt\n'
    '2318,Light Leather,125,128,118,0.42,150.5,2026-12-10T08:00:00Z\n'
)


def test_verified_forever_urls():
    assert tsm.urls('us', 'pvp-horde') == {
        'region': 'https://public-data.tradeskillmaster.com/forever/us/region/items.csv',
        'realm': 'https://public-data.tradeskillmaster.com/forever/us/realm/pvp-horde/items.csv',
    }


def test_parse_realm_and_region_contracts():
    rows, stamp = tsm.parse('realm', REALM)
    assert rows[0][2:] == ('Light Leather', 120, 100, 110, 130)
    assert rows[1][2] == 'Heavy Leather, Cured' and rows[1][4] is None
    assert stamp == 1796904000
    region, _ = tsm.parse('region', REGION)
    assert region[0][2:] == ('Light Leather', 125, 128, 118, 0.42, 150.5)


def test_parser_rejects_invented_or_missing_fields():
    with pytest.raises(tsm.TsmError, match='missing'):
        tsm.parse('realm', 'itemId,name,marketValue\n1,x,2\n')
    with pytest.raises(tsm.TsmError, match='region'):
        tsm.urls('moon', 'pvp-horde')
