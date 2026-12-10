# Maintaining this fork

## Remotes and updates

The original project is the `upstream` remote. The GitHub fork should be `origin`.

```powershell
git fetch upstream
git switch main
git merge --ff-only upstream/main
git push origin main
git switch feature/tsm-pricing-and-opportunities
git rebase main
```

If upstream changes `Store`, `Calculator`, the SavedVariables importer, `bridge.build`, or the
single-file web UI, rerun the full suite and manually inspect the source/freshness labels. Never
resolve a conflict by discarding `LICENSE`; the original copyright remains required.

## Development and verification

```powershell
uv run --extra server pytest --basetemp .pytest-tmp
uv run pyinstaller --clean anvilbook.spec
```

PostgreSQL server tests skip unless `TEST_DATABASE_URL` is set. Lua parity/UI tests skip unless
LuaJIT is installed. The Python tests cover TSM's exact field contract, cache joins, both Auctionator
encodings, AH-cut calculations, direct disenchant/vendor opportunities, affordability, and port
conflict handling.

Before a release, verify both public CSV URLs with the desired region, run the app against a copy or
fixture of SavedVariables, and check the timestamp displayed in the UI. Do not edit, migrate, or
rewrite the game's original SavedVariables file.

## Windows release

PyInstaller produces `dist/anvilbook.exe`. Keep the bundled Forever recipe JSON, addon files, and
static UI in the spec. Release the executable together with `LICENSE`, `THIRD_PARTY_NOTICES.md`, and
this documentation. The configured port defaults to 8765; when occupied, the app selects the next
free local port and prints/opens the actual address.
