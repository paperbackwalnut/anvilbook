# TSM pricing integration

## Verified contract

The integration was verified on 2026-12-10 against TSM's live WoW Forever public files. It does
not use an API key and it does not invent fallback endpoints or columns.

For a configured region (`us`, `eu`, `tw`, or `kr`) and the `pvp-horde` auction house:

- Realm: `https://public-data.tradeskillmaster.com/forever/<region>/realm/pvp-horde/items.csv`
- Region: `https://public-data.tradeskillmaster.com/forever/<region>/region/items.csv`

Realm fields are exactly `itemId`, `name`, `marketValue`, `minBuyout`, `recent`, `historical`, and
`updatedAt`. Region fields are exactly `itemId`, `name`, `marketValue`, `historical`,
`avgSalePrice`, `saleRate`, `soldPerDay`, and `updatedAt`. A missing field stops that import and is
reported; unknown future fields are ignored.

Copper is the price unit. `soldPerDay` and `saleRate` are TSM regional estimates, not a promise
that the local auction house will sell that quantity. TSM does not publish listing counts in these
files, so the Min listed filter is not applied to TSM rows. The UI shows source and age.

## Refresh and cache

The app checks both files at startup and every `tsm_check_minutes` (30 by default). ETags are sent
with later requests. Every distinct snapshot is retained in SQLite; duplicate rows are ignored.
Failures leave the last good cache intact and are visible in status. Set `tsm_region` in Settings;
it intentionally has no default because US and EU are different markets.

The primary source defaults to TSM. Auctionator is an optional fallback and can still supply local
listing counts. Both its CBOR-string and deserialized Lua-table SavedVariables forms are supported.
The importer only reads the original file.

## Accounting and data quality

- Craft and disenchant material sales deduct the configured AH cut (5% by default). A successful
  auction's deposit is returned, so it is capital tied up rather than a realized fee and is not
  deducted from successful-sale profit.
- Vendor exits do not deduct an AH fee.
- Crafted and purchase-to-disenchant values are expected values from the Forever-specific yield
  table. Measured personal yields replace estimates only after the configured sample threshold.
- Vendor prices, recipes, item levels, and reagent quantities come from the bundled Forever data or
  the live Forever client export. Generic Classic recipes are not substituted.
- Profit/hour uses configured cast time. It excludes travel, mailbox, posting, and search time and
  is therefore an estimate.

## Architecture decision

TSM snapshots live beside, not inside, Auctionator scan tables. `Store.effective_prices()` is the
only merge boundary. This keeps source provenance and freshness available, prevents a TSM refresh
from masquerading as a local scan, and makes either source removable without rewriting historical
data.
