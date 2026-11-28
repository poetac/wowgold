# Data formats

All prices are **integers in copper**. Timestamps are UTC ISO-8601. A **market day** runs from 10:00 UTC to 10:00 UTC
(`time.day_boundary_utc_hour`), so a US evening is never split.

## data branch

### `hourly/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv` (tracked items; one row per item per snapshot; append-only)
| column | meaning |
|---|---|
| ts | snapshot time (from Last-Modified), `YYYY-MM-DDTHH:MMZ` |
| item | item id |
| n | number of listings |
| qty | units listed (parked listings excluded) |
| min | lowest unit buyout |
| mkt | market value: quantity-weighted mean of the cheapest 15% of units |
| p10, p25, p50 | unit price at 10/25/50% of listed quantity |
| d5, d10, d25 | units priced within 5/10/25% of `min` |
| cost10 | copper to buy every unit within 10% of `min` |
| sold_lo, sold_hi | estimated units sold since the previous snapshot (range; -1 = no previous snapshot) |
| new_qty | units newly listed since the previous snapshot |

Houses: 114 Horde Normal (primary, up to 1,500 items), 117 Blackwater Normal (top 300).

### `daily/<house>/<YYYY-MM>.csv` (every item; one row per item per market day)
`day, item, obs, min_low, mkt_avg, mkt_last, p50_avg, qty_avg, qty_max, n_avg, sold_lo, sold_hi, new_qty`
(`obs` = snapshots seen that day; sums are over the day). Houses: 114, 117, 111, 113, 120, 124, 116.

### Release assets `archive-YYYY-MM/h<house>_<YYYY-MM-DD>.csv.gz`
Hourly rows (hourly schema) for **every** item on every collected house. The long-term research archive.

### `static/items.jsonl`, `static/recipes.jsonl` (newest line per id wins)
Items: `id, name, quality, level, req_level, class_id, class, subclass_id, subclass, inv_type, buy, sell, binding,
equippable, stackable` (`missing: true` if the API has no such item). `source`: absent = Blizzard API,
`client` = named by the addon from the game client, `wow-classic-items` = the open dataset (also `stack`, `phase`).
Precedence by line order: dataset lines were imported first; client and API lines appended later win.
Recipes: `id, name, profession, profession_id, tier, category, crafted_item, crafted_name, crafted_qty, reagents [[id, qty]]`.
Dataset recipes have negative ids (`-(crafted_item*10 + n)`), `skill`, `recipe_items`, `source: wow-classic-items`.

### `static/vendor_prices.json`
`{item_id: copper}` for items an NPC sells (from the dataset). Such items are never bets and never inherit tags.

### `backfill/auctionator/<realm-key>/<YYYY-MM-DD>.csv` (from Auctionator, one file per day)
`item, min_low, min_high, qty, last`: the day's lowest and highest observed minimum price, the most units seen
listed, and Auctionator's latest minimum (last day only). Realm key `pve-horde` = Horde Normal. Closed days only
gain items another account saw; today and yesterday are replaced by newer imports. In analysis these become daily
rows with `mkt_avg` = midpoint, sales unknown (-1), rescaled to our level where our own days overlap.
Source files: the owner's `Auctionator.lua`, uploaded by the Mac sync to the `sync-auctionator` release
(`Auctionator-acct-<hash>.lua`, replaced each time) and fetched by `collect` into the run cache.

### `state/`
`last_modified.json` (per house), `tracked.json` (ordered tracked ids + market day), `health.json` (last run),
`alerts_sent.json` (de-dupe, 14 days), `ingest.json` (sha per synced file), `unresolved_names.json`,
`recipes.json`, `forecast_log_day.json`, `scored_until.json`, `paper_logged.json`, `auctionator.json` (last
Auctionator scan time and day), `auctionator_files.json` (sha per imported file), `news_seen.json` (news watcher).

### `sync/acct-<hash>/WowGold.lua`
Raw addon SavedVariables (see "Addon database" below). The account folder name is hashed by the Mac sync.

### `ledger/`
- `inventory.json`: `{chars: {<key>: {name, realm, faction, class, race, level, money, moneyAt, professions[], recipes{},
  cooldowns{recipe: readyEpoch}, bags{at, items{id: qty}}, bank{...}, mail{at, items, money}, auctions{at, list[]}}}}`
- `events/<YYYY-MM>.jsonl`: de-duplicated addon events (`t, c, e, item, qty, unit, total, net, ...`, `key`).
  `e`: post, posted, buy, cancel, cancelled_now, sold, sold_notice, won, expired, cancelled.
- `autobets.jsonl`: purchases matched to a suggestion within 72h (play-money bets).

### `learn/`
- `forecasts/<YYYY-MM>.jsonl`: one set per market day for curated + suggested items: `item, label (+1d...), target,
  h_days, median, p10, p90, effect, drivers, made`.
- `scores.jsonl`: scored forecasts: `... actual, log_err, covered`.
- `paper/<YYYY-MM>.jsonl`: every suggestion: `id, kind, item, name, opened, entry, qty, target, target_date,
  expected_return, confidence`. Status (hit/expired/open) is computed from hourly history, never stored.

## main branch
- `research/updates/<stamp>.yaml`: findings `{id, type, title, summary, evidence, patch[], confidence, impact, status}`.
  Patch ops: `set {file, path, value, old}`, `universe_add {group, line}`, `universe_remove {name}`,
  `universe_tag {name, add[]}`, `calendar_set {id, field, value}`, `calendar_add {event}`, `note`.
- `research/decisions.jsonl`: `{id, status, type, title, decided_at, decided_by, reason, patch, update}`.
- `ledger/bets.yaml`: see the file header.

## Dashboard JSON (`_site/data/`, deployed, not committed)
`plan.json, market.json, portfolio.json, crafting.json, calendar.json, summary.json, research.json, items/<id>.json`.

## Addon database (`WowGoldDB`, account-wide SavedVariables)
`schema, addonVersion, sessionStart, writtenAt, chars{<Name-Realm>: ...as inventory above}, log[] (capped 6,000),
mailSeen{key: t}`. The addon reads `WowGoldData` from `WowGold_Data.lua` (generated): `prices{id: {m, n, q, s, lo, md,
hi, c}}, forecasts{id: {b, d}}, targets{id: {t, d, k, id}}, inventory{id: {total, where}}, plan{headline, minutes, sell[],
buy[], hold[], wild[], alerts[]}`.
