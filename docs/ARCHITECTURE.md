# Architecture

```
 Blizzard Forever API (dynamic-forever-us)          Your Mac
  ruleset 2 / house 114 (+117, daily: 111,113...)    WoW Forever client ── WowGold addon ── SavedVariables
            │ hourly snapshot (If-Modified-Since)                                             │ launchd sync
            ▼                                                                                 ▼
 ┌────────────────────── GitHub Actions: collect (every 20 min) ─────────────────────────────────────────────┐
 │ ingest_sync ─► collect ─► metadata ─► tracked set ─► recipes (weekly) ─► archive                          │
 │                   │ snapshot.aggregate (order book stats)  snapshot.diff_snapshots (sales lo/hi)          │
 │                   ▼                                                                                        │
 │ analyze: market_view ─► forecast (calendar × priors) ─► crafting ─► portfolio ─► bets (+paper) ─►         │
 │          anomalies ─► plan        learn: log forecasts, score past ones                                    │
 │ outputs: data branch commit · run cache (prev snapshot, today's accumulator) · Discord · Pages deploy      │
 └────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
        │ data branch (history, state, ledger, learn)      │ GitHub Pages: dashboard + addon/WowGold_Data.lua
        ▼                                                   ▼
 research (weekly / on demand) ─► research/updates/*.yaml ─► GitHub issue (tick) ─► research-apply ─► config/
```

## Moving parts

| Piece | Where | Notes |
|---|---|---|
| API client | `blizzard.py` | OAuth client credentials; trailing slash on the auction index; 304 on unchanged snapshots |
| Order book stats | `snapshot.aggregate` | min, market (cheapest 15% of units), p10/p25/p50, depth within 5/10/25%, cost to clear +10%, parked listings excluded (>20x p25) |
| Sales estimate | `snapshot.diff_snapshots` | commodities: units consumed contiguously from the bottom = sold; above the fill line = cancelled; SHORT/MEDIUM vanishings only count toward the upper bound; same qty+price reappearing = relist. Gear: vanished with time left and no cheaper identical survivor = sold |
| Storage | `store.py` | data branch, append-only CSV/JSONL (git deltas stay small); volatile state in the Actions cache |
| Universe | `universe.py`, `config/universe.yaml` | curated names + tags; auto-tags from item class; tracked set = held/bets + curated + top turnover + top listed |
| Forecast | `forecast.py`, `config/priors.yaml`, `config/calendar.yaml` | log price = baseline + drift + event effects; effect = strongest tag profile per event; uncertainty = volatility, prior sd, thin-data penalty; Black Market caps clamp the upside |
| Learning | `forecast.log_forecasts/score_forecasts`, `betting.paper_*`, `research.py` | forecasts logged daily and scored at their date; every suggestion paper-traded; research turns evidence into proposed patches |
| Bets | `betting.py` | swing (liquid + bottom 15% of 7-day band), event (forecast peak ≥15% after fees), craft (margin ≥20%), wild (cap headroom, thin-book resets, high-upside low-confidence events) |
| Anomalies | `anomalies.py` | vendor arbitrage, Black Market cap arbitrage, crash, spike, supply drop/surge, Blackwater gap, market-wide move |
| Plan | `plan.py` | sell / buy / hold / cooldowns / alerts / events; mount-first capital; ~10 minutes |
| Ledger | `ledger.py`, `luaparse.py` | parses SavedVariables, merges latest container snapshots per character, de-duplicates events, FIFO cost, auto-links purchases to suggestions |
| Alerts | `alerts.py` | Discord webhook; de-duplicated (realert after 12h); morning brief at 7:00 Phoenix |
| Site | `site.py`, `site/` | JSON for the dashboard + the addon data file |
| Addon | `addon/WowGold/` | reads bags (incl. reagent bag), bank, mail (invoices), AH listings, posts/buys/cancels (hooks), professions, recipe cooldowns; tooltips; `/wg` plan window |
| Sync | `mac/` | launchd WatchPaths on SavedVariables + every 15 min; uploads WowGold.lua via the GitHub contents API and Auctionator.lua (every 6h at most) as the `sync-auctionator` release asset; downloads the data file |
| Auctionator bridge | `auctionator.py`, addon `UI.lua` | imports Auctionator's CBOR price database (daily min/qty per item, 21-day window) and posting history; `daily_view` builds a market view from daily rows when hourly data is missing; in game, buys go to Auctionator's shopping list and searches/prices use `Auctionator.API.v1` |
| Offline metadata | `metadata.import_classic_items`, `metadata.client_item` | names/classes/vendor prices/recipes from the wow-classic-items dataset; Forever's new items named by the addon (`GetItemInfo` on `WowGoldData.want`) |
| News watcher | `research.find_news` | RSS/Atom feeds in settings `research.news_feeds`; titles mentioning Forever + an economy word become review prompts in each research update |

## Failure isolation
Each pipeline step runs inside `ctx.step()`: an exception is logged to `state/health.json` and the remaining steps
still run, so the plan and dashboard keep working when one module or one house fails. The workflow fails at the end
(so you see red in Actions) only after data was committed and the site deployed.

## Workflows
- `collect.yml`: schedule `4,24,44 * * * *`, manual (`mode`: full/analyze/force), and on pushes to code/config
  (analyze only). Concurrency group `data-writer`.
- The Mac sync sends a `repository_dispatch` (`addon-sync`) after uploading the addon's SavedVariables, which runs
  `collect` in analyze mode. (A push to the data branch can't start a workflow: GitHub reads workflow files from the
  pushed branch, and the data branch has none. An `ingest.yml` triggered that way never ran; removed 2026-11-28.)
- `research.yml`: Sundays 16:17 UTC + manual. Writes `research/updates/<stamp>.yaml`, opens an issue labelled
  `research-update`, pings Discord.
- `research-apply.yml`: on closing such an issue, applies ticked findings, logs all decisions, comments the result.
- `discord.yml`: every ~5 minutes + manual. Nixxle (docs/DISCORD.md): answers commands, reads ✅/❌ on its cards,
  applies the decision inbox (Discord + addon decisions, `src/wowgold/inbox.py`), posts new wager/finding cards;
  commits the data branch and, when a decision changed config, `main`. Concurrency group `discord` (not
  `data-writer`: one pending run per group, so a 5-minute schedule there would cancel the collector's).
  Concurrent appends to `*.jsonl` merge by union (`.gitattributes` on both branches).
- `ci.yml`: tests.
