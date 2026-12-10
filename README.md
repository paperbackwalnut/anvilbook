<img src="docs/logo.svg" alt="anvilbook" width="260">

[![tests](https://github.com/traagel/anvilbook/actions/workflows/test.yml/badge.svg)](https://github.com/traagel/anvilbook/actions/workflows/test.yml)
[![pypi](https://img.shields.io/pypi/v/anvilbook)](https://pypi.org/project/anvilbook/)
[![release](https://img.shields.io/github/v/release/traagel/anvilbook)](https://github.com/traagel/anvilbook/releases)
[![downloads](https://img.shields.io/github/downloads/traagel/anvilbook/total)](https://github.com/traagel/anvilbook/releases)
[![curseforge](https://img.shields.io/badge/curseforge-anvilbook--export-f16436)](https://www.curseforge.com/wow/addons/anvilbook-export)
[![licence](https://img.shields.io/github/license/traagel/anvilbook)](LICENSE)
![python](https://img.shields.io/badge/python-3.12%2B-blue)

A local auction house and crafting ledger for **WoW Forever (Classic beta)**.

It automatically downloads [TSM's public WoW Forever prices](https://tradeskillmaster.com/public-data),
caches every snapshot, and tells you what is worth crafting with the recipes your characters
actually know. Auctionator scans remain an optional secondary source for local listing counts.

Everything runs on your own computer. Nothing is uploaded unless you turn on sharing.

<img src="docs/screenshots/crafts.png" alt="The Crafts tab in game: each recipe with its cost, profit and profit per cast" width="720">

## What it does

- **Crafts**: for each recipe, the cheapest way to get every reagent (buy it, or craft it
  from its own reagents), the profit, and the profit for each cast. Skill-up colors come
  from the game. Tick **All** to also see the recipes that lose money at today's prices,
  because one cheap listing can make a good recipe look like a loss. **Unlearned** shows the
  recipes that your skill lets you learn now, and **Any** shows every recipe of every
  profession, to see what is worth investing in.
- **Plan**: "I have 3g 43s, what do I buy?" It answers with a batch size, a shopping list
  with quantities, the crafting steps, what comes from your bags, and the leftovers.
- **History**: the lowest price and the listed count of any item over all your scans.
- **Sell-through**: what sold between 2 scans, which shows real demand.
- **Disenchanting**: values a crafted item by its disenchant materials as well as its sale
  price, and learns the real yields from the disenchants you do.
- **Arbitrage**: purchase-to-disenchant and purchase-to-vendor opportunities, with required
  capital, expected return, source, freshness, and regional estimated sales volume where available.
- **In game**: the same views in a game window, a shopping list beside the auction house, and
  lines on item tooltips. See [In game](#in-game).

## Install

Auctionator is optional. anvilbook's own addon, `AnvilbookExport`, ships inside the app and records
Forever recipes, skills, bags, gold, and measured disenchant yields. It is
also on CurseForge as [Anvilbook Export](https://www.curseforge.com/wow/addons/anvilbook-export).

**Windows:** download `anvilbook.exe` from the
[releases page](https://github.com/traagel/anvilbook/releases) and run it. Your browser
opens on the app.

**Anything else, with [uv](https://docs.astral.sh/uv/):**

```bash
uvx anvilbook
```

**From source:**

```bash
git clone https://github.com/traagel/anvilbook
cd anvilbook
uv run anvilbook
```

## First run

1. Point anvilbook at your game. Paste the path to the account's `SavedVariables` folder or
   `Auctionator.lua`, or press **Look for my game
   folder** and pick one of the results. It only searches your disk when you press that button,
   and it never sends anything anywhere.

   The file you want is the **saved data**, here:

   ```
   World of Warcraft\_classic_beta_\WTF\Account\<your id>\SavedVariables\Auctionator.lua
   ```

   Not the one inside `Interface\AddOns\Auctionator\`, which is Auctionator's own code. The file
   may be missing; the `SavedVariables` folder itself is enough.
2. Press **Install addon**. That copies the small `AnvilbookExport` addon into the game, so you
   do not have to download or move anything. See below if you would rather install it yourself.
3. Start WoW, or log out to the character screen if it was already running, so the game picks up
   the new addon. Open each profession window for a few seconds, then type `/reload`.
4. In Settings choose your TSM region (`us`, `eu`, `tw`, or `kr`). Realm is already `pvp-horde`.

Step 3 gives anvilbook your recipes, skill levels, bags, and available gold. TSM prices refresh in
the background. If you also use Auctionator, its scans are imported within 5 seconds of each
`/reload` and used according to your source settings.

### Installing the addon by hand

The **Install addon** button does this for you. Do it yourself only if you prefer to:

1. Download `AnvilbookExport.zip` from the
   [releases page](https://github.com/traagel/anvilbook/releases).
2. Unzip it into the game's `Interface/AddOns` folder, next to your other addons. You should end
   up with `…/Interface/AddOns/AnvilbookExport/AnvilbookExport.toc`.
3. Log out to the character screen, and make sure **Anvilbook Export** is ticked in the AddOns
   list.

## Why `/reload`

WoW writes addon data to disk only when you log out, disconnect, or type `/reload`. No addon
can write files at another time, so `/reload` is how the data reaches anvilbook.

## In game

The `AnvilbookExport` addon also shows anvilbook in the game. Type `/anvilbook`, or click the
minimap button.

- The window has the web page's tabs: Crafts, Plan, History, Sell-through, Share and Settings.
  Right-click a craft to plan it.
- When you open the auction house, the plan's shopping list docks beside it. A row gets a tick
  when you have bought it, and one button searches for the whole list in Auctionator.
- Item tooltips show the listed count, the price change since the scan before, the craft profit,
  and the disenchant value.
- Esc > Options > AddOns > Anvilbook turns each part on or off. `/anvilbook options` opens it.

| | |
|---|---|
| <img src="docs/screenshots/plan.png" alt="The Plan tab: a batch of Barbaric Shoulders for a budget, with what to buy and craft"> | <img src="docs/screenshots/history.png" alt="The History tab: price and listed count over the scans"> |
| Plan: what to buy and craft for a budget | History: price and listed count over the scans |
| <img src="docs/screenshots/sell-through.png" alt="The Sell-through tab: the drop in the listed count between 2 scans"> | <img src="docs/screenshots/settings.png" alt="The Settings tab"> |
| Sell-through: what sold between 2 scans | Settings, which reach the app at the next `/reload` |

The crafting math runs in the game, so a change applies at once. The prices come from the app's
last scan. After you scan in the current session, Auctionator's own prices replace them.

The app writes its data to `Interface/AddOns/AnvilbookExport/AnvilbookData.lua` after each
import, and the game reads it at the next `/reload`. Thus the app's numbers in the game are one
`/reload` behind: scan, `/reload` (the app imports), then `/reload` again to see them. Settings
and sharing switches that you change in game reach the app at your next `/reload` or logout.
Sign-in and account deletion stay in the browser.

After you install or update the addon, restart the game. A `/reload` does not load the files
that a new addon version adds.

## Settings

The Settings tab holds the auction cut, the cast time, filters, the disenchant table, and the
file paths. A small config file also exists for values needed before the app starts:

`~/.config/anvilbook/config.toml` (Windows: `%APPDATA%\anvilbook\config.toml`)

```toml
savedvariables_path = "/path/to/WTF/Account/12345#1/SavedVariables/Auctionator.lua"
port = 8765
open_browser = true
```

Data lives in `~/.local/share/anvilbook/` (Windows: `%APPDATA%\anvilbook\`): the price
history database and a cached copy of the item database.

If the configured port is occupied, anvilbook automatically opens the next free local port. TSM
region, realm, refresh interval, source priority, AH cut, and fallback gold are on the web Settings
page. See [TSM integration](docs/TSM_INTEGRATION.md) and
[maintaining this fork](docs/MAINTAINING_FORK.md).

## Sharing (optional)

Sharing is off. The app uploads nothing until you turn on a switch in the **Share** tab, and
each switch is separate:

- **Send my price scans** uploads, after each import, the realm, the time of the scan, and one
  row per item: its id, the lowest price, and how many are listed.
- **Publish what this character can craft**, per character, uploads that character's name, its
  professions with skill levels, and the recipes it knows.

Your gold, your bags and your disenchant results are never uploaded. An account needs only a
username and a password; there is no email and no password reset. "Delete my account and
everything I sent" removes all of it.

Sharing goes to <https://anvilbook.traagel.dev>, which also shows the shared prices and crafting
profits on the web. To use a different server, set **Sharing server** in the Settings tab. To run
your own, see [docs/server.md](docs/server.md).

## Known limits

- Built for **WoW Forever beta, client 1.60.1**, with an **English** client.
- TSM pricing requires a minimum buyout. Large purchases may cost more than the lowest snapshot
  price because TSM does not publish the price ladder.
- TSM regional `soldPerDay` and `saleRate` are estimates, clearly labeled in the UI. TSM does not
  publish local listing counts in this feed.
- Disenchant values use your Forever observations after the sample threshold or a yield table
  you supply. The default table defines sampling buckets without supplying yield amounts.
- On Forever, Auctionator loses its own price database on each game load. anvilbook imports
  each save before that happens, which is a good reason to keep it running.

## Development

```bash
uv run pytest                 # the app; the server tests skip without a database
luajit tests/addon_harness.lua src/anvilbook/addon/AnvilbookExport/AnvilbookExport.lua
luajit tests/addon_harness_modern.lua src/anvilbook/addon/AnvilbookExport/AnvilbookExport.lua
```

The addon harnesses stub the WoW API, so they need [LuaJIT](https://luajit.org/) but not the
game. `pytest` also runs LuaJIT, when it is installed: `test_calc_parity.py` checks that the
addon's Lua calculator gives the same answers as the Python one, and `test_addon_ui.py` drives
the in-game UI on a data file that the app wrote. The server tests need Postgres; see
[docs/server.md](docs/server.md).

The recipes come from `src/anvilbook/data/forever-recipes.json`, which is built from the game
client's data tables, and the addon's copy, `AnvilbookRecipes.lua`. When Forever patches, read
the new build number from the `Version` column of the game's `.build.info`, then rebuild both
files and release:

```bash
uv run python -m anvilbook.forever 1.60.1.70888
```

It downloads nine tables from wago.tools. To use CSV files that you exported yourself, give
their folder as a second argument.

If the game's addon folder is a symlink to this repository, the app writes its data file into
your working copy. Tell git to leave it alone:

```bash
git update-index --skip-worktree src/anvilbook/addon/AnvilbookExport/AnvilbookData.lua
```

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## Credits

- Recipes: the WoW Forever client's own data tables, through [wago.tools](https://wago.tools)
- Item data: [nexus-devs/wow-classic-items](https://github.com/nexus-devs/wow-classic-items) (MIT)
- Charts: [uPlot](https://github.com/leeoniya/uPlot) (MIT)
- Automatic prices and regional sales estimates: [TradeSkillMaster public data](https://tradeskillmaster.com/public-data)
- Optional local prices: the [Auctionator](https://www.curseforge.com/wow/addons/auctionator) addon
- Integration reference: [Simsar Forever](https://github.com/berkecuhadar/simsar-forever) (MIT)

anvilbook is not affiliated with Blizzard Entertainment.

## Licence

MIT. The original copyright and license remain in [LICENSE](LICENSE); dependencies and reference
implementations are recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
