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
| Listing fates | `fates.py` | from the same pair the sales count trusted (never a stale or missing baseline): every listing of the earlier snapshot taken, partly taken, pulled, lapsed, passed by a new post, or standing, plus the new posts, counted per cell of price against the lowest, place in the buyers' order and age (`learn/fates/`; measurement only) |
| Hardcore watch | `hardcore.py` | at the end of a collection, one plain look an hour at the Hardcore houses that are not open; at 100 auctions in a snapshot the house is written to `state/hardcore.json` and collected from that run on, as a compact house no analysis reads; one Discord message and one calendar finding (docs/DATA.md "The Hardcore watch") |
| The gear watch | `gearwatch.py` | house 114, from the snapshot's own payload: the pieces of `config/gear_watch.csv`, each random suffix apart, written when they change (`gear/`; feeds nothing else) |
| His own listings | `own_hours.py` | the same trusted pair, house 114 only: each listing whose auction id his addon logged, what the hour did to it and what the sales count put on it (`learn/own_listings/`; research/AGENDA.md G1; measurement only) |
| Storage | `store.py` | data branch, append-only CSV/JSONL (git deltas stay small); volatile state in the Actions cache |
| Universe | `universe.py`, `config/universe.yaml` | curated names + tags; auto-tags from item class; tracked set = held/bets + curated + top turnover + top listed |
| Forecast | `forecast.py`, `config/priors.yaml`, `config/calendar.yaml` | log price = baseline + drift + event effects; effect = strongest tag profile per event; uncertainty = volatility, prior sd, thin-data penalty; Black Market caps clamp the upside |
| Learning | `forecast.log_forecasts/score_forecasts`, `betting.paper_*`, `research.py` | forecasts logged daily and scored at their date; every suggestion paper-traded; research turns evidence into proposed patches |
| Bets | `betting.py` | swing (liquid + bottom 15% of 7-day band), event (forecast peak ≥15% after fees), craft (margin ≥20%), wild (cap headroom, thin-book resets, high-upside low-confidence events) |
| Anomalies | `anomalies.py` | vendor arbitrage, Black Market cap arbitrage, crash, spike, supply drop/surge, Blackwater gap, market-wide move |
| Plan | `plan.py` | sell / buy / hold / cooldowns / alerts / events; mount-first capital; ~10 minutes |
| Shopping lists | `shopping.py`, `config/shopping.yaml` | goods he needs by a date: each line priced today, the forecast's day-by-day median to the day before (the run's own forecast, asked again for these items with the level model's fit kept), the cheapest day of the whole kit as one trip, wait or buy, spikes skipped; nothing says buy before riding; every call logged and scored (`learn/shopping/`); never a wager |
| Ledger | `ledger.py`, `luaparse.py` | parses SavedVariables, merges latest container snapshots per character, de-duplicates events, FIFO cost, auto-links purchases to suggestions |
| Alerts | `alerts.py` | Discord webhook; de-duplicated (realert after 12h); morning brief at 7:00 Phoenix |
| Site | `site.py`, `site/` | JSON for the dashboard + the addon data file |
| Addon | `addon/WowGold/` | reads bags (incl. reagent bag), bank, mail (invoices), AH listings, posts/buys/cancels (hooks), professions, recipe cooldowns; tooltips; `/wg` plan window |
| Sync | `mac/` | launchd WatchPaths on SavedVariables + every 15 min; uploads WowGold.lua via the GitHub contents API and Auctionator.lua (every 6h at most) as the `sync-auctionator` release asset; downloads the data file |
| Auctionator bridge | `auctionator.py`, addon `UI.lua` | imports Auctionator's CBOR price database (daily min/qty per item, 21-day window) and posting history; `daily_view` builds a market view from daily rows for every item without hourly history, with its sales a day measured from the house's own daily rows (`daily_sales`: the hourly view's figure, sales over measured hours × 24, with one big day cut to twice the next-best; `sold_from` says "daily" or "hourly", and an item with scan days only keeps no count); in game, buys go to Auctionator's shopping list and searches/prices use `Auctionator.API.v1` |
| Offline metadata | `metadata.import_classic_items`, `metadata.client_item` | names/classes/vendor prices/recipes from the wow-classic-items dataset; Forever's new items named by the addon (`GetItemInfo` on `WowGoldData.want`) |
| News watcher | `research.find_news` | RSS/Atom feeds in settings `research.news_feeds`; titles mentioning Forever + an economy word become review prompts in each research update |

## Failure isolation
Each pipeline step runs inside `ctx.step()`: an exception is logged to `state/health.json` and the remaining steps
still run, so the plan and dashboard keep working when one module or one house fails. Failed steps are listed as
`degraded` in `plan.json`, `summary.json` and the addon's data, so no surface mistakes a broken plan for an empty one.
A config file that can't even load writes a minimal `health.json` with the reason, posts one Discord health message
and exits 2 (`pipeline.FatalError`): nothing is deployed. Collection is its own phase (`wowgold run --collect-only`)
and its own commit, with per-stage time budgets for Blizzard calls (collect 6 min, metadata 3, recipes 3) and
(connect, read) timeouts, so a slow API or a broken analysis never costs a snapshot. A suspect snapshot (a half
missing, empty or under half its usual size) is not recorded (`collect.suspect_reason`).

## Workflows
All writers of the data branch (`collect`, `discord`, `research`, `research-apply`) share the concurrency group
`data-writer` with `queue: max`: they never push at the same time, and a waiting run is never cancelled by a newer one
(the default keeps one pending run and cancels the rest). Every commit goes through `.github/scripts/commit-push.sh`:
push; if the branch moved, rebase; on a conflict abort, reset to the remote and regenerate the change (`-r`), then
retry; after a push, check the remote really has the commit; otherwise fail loudly. Timestamp-only changes
(`state/health.json`) aren't committed. Actions are pinned to commit SHAs, Python dependencies are installed from
hash-checked locks (`requirements/base.txt`, `dev.txt`), and Dependabot proposes updates to both. Each job holds only
the permissions it uses; secrets are set on the steps that need them. Any red run posts one Discord message (at most
once every 3 hours per workflow).
- `collect.yml`: the Mac heartbeat (`collect-tick`), the addon upload (`addon-sync`), pushes to code/config, manual
  (`mode`: full/analyze/force), and the schedule `4,24,44 * * * *` when GitHub fires it (it hasn't for this repo:
  docs/RUNBOOK.md#scheduling). Steps: wago.tools client tables (own per-build cache) → collect (10-minute cap) →
  commit the snapshot → analyze → commit → site check → upload; a separate `deploy` job (the only one with `pages`
  and `id-token`, and the only one in the `github-pages` environment) publishes the dashboard and the addon file.
- `discord.yml`: Nixxle every ~5 minutes (the Mac's `nixxle-tick`, after each collect run, manual). It decides
  first and speaks last: `discord poll --defer` reads commands and ✅/❌ and applies the decision inbox without
  replying; the config change is pushed to `main` (regenerated with `inbox reapply` if `main` moved), then the
  inbox state to `data`; only then `discord deliver` replies, edits cards, posts new ones and ticks the GitHub issue.
  A run that fails before the pushes is redone by the next one (every handler is idempotent). The data branch is
  checked out sparse (`state`, `inbox`, `ledger`) and without the history's blobs. The poll step alone gets
  `ANTHROPIC_API_KEY` for the owner's `ask` (ask.py, off by default; docs/DISCORD.md "Ask Nixxle").
- `research.yml`: weekly + manual. Analyzes a throwaway copy of the data (`research run` changes nothing but
  `research/` and the news memory), opens a `research-update` issue, pings Discord.
- `research-apply.yml`: on closing such an issue, applies ticked findings (validated: `research.validate_op`), runs
  `config check`, commits (regenerating on conflict), comments the result. Issue text only travels via env and files.
- `backup.yml`: monthly + manual: the data branch's history as a git bundle on a `backup-YYYY-MM` release.
- `probe.yml`: manual: what Blizzard's API offers for Forever (docs/DATA.md "Sources").
- `ci.yml`: lint, `config check`, tests, script and workflow syntax (read-only token).
