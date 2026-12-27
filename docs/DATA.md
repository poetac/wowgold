# Data formats

All prices are **integers in copper**. Timestamps are UTC ISO-8601. A **market day** runs from 10:00 UTC to 10:00 UTC
(`time.day_boundary_utc_hour`), so a US evening is never split.

**Schemas are header-driven.** Every CSV keeps the header it was written with; readers align columns by name, a file
from an older schema is upgraded in place on its next append (old rows blank in the new columns), and new columns
only ever go at the end. A torn last line (a crashed run) is cut before the next append, and a bad line costs only
itself (reported in `health.json: storage_warnings`), never the whole file.

**Size limits.** GitHub refuses pushes with a file over 100 MiB, so every log rotates by month. The pipeline warns
(Discord health message) when any data file reaches 40 MB and refuses to commit at 90 MB (`health.json:
large_files`, `block_commit`). Retention keeps the working tree bounded (`Store.apply_retention`, every run):
hourly rows leave git after `tracking.hourly_keep_days` (30), a closed UTC day of hourly rows is gzipped
(`<YYYY-MM-DD>.csv.gz`) on every hourly house but the primary, a finished month of daily rows is gzipped
(`<YYYY-MM>.csv.gz`) on the 3rd of the next month, so is a finished month of forecasts (`learn/forecasts/` and
`learn/forecasts_v2/`, `<YYYY-MM>.jsonl.gz`: a month is ~34 MB plain, near the 40 MB warning; since Dec 2, 2026), and
score months older than 3 months are gzipped; loaders read both forms (`Store.monthly_files`, `read_monthly`).

**Retention: raw rows on a rolling 30 days, everything derived kept** (owner, Nov 28). Blizzard's API terms (§2.18)
ask that API data be refreshed or deleted within 30 days. So the raw rows go after 30 days everywhere:
- hourly rows (one per item per snapshot) leave the tree after 30 days (`tracking.hourly_keep_days`);
- the release archive's assets (`archive-YYYY-MM` hourly files for every item, `raw-YYYY-MM` auction lists) are
  deleted after 30 days (`archive.prune_old`, `tracking.archive_keep_days`), and empty releases of closed months go;
- API item and recipe facts in `static/` are refreshed after 25 days and expire after 30 (`metadata.compact_static`);
- git history: once a week the collect job replaces the data branch's history with one commit holding its current
  tree (`.github/scripts/squash-data.sh weekly`, due 7 days after `state/maintenance.json: squashed`), so a raw row
  lives at most ~37 days anywhere in the repository (owner, Nov 28: "yes squash");
- backups (`backup-YYYY-MM`) hold derived data only: the tree without `hourly/`. One a day (the collect job) and one
  at each squash; the last 7 days and the newest of each of the last 6 months are kept. What survives a lost branch
  and the restore: docs/RECOVERY.md.
What we compute from the raw rows is kept for good: daily rows, the daily order-book shape of tracked items
(`learn/book/`), the weekly intraday profile (`learn/intraday/`), every buyout-and-relist and how fast it unwound
(`learn/resets/`), each hour's listing fates (`learn/fates/`), the owner's own listings hour by hour
(`learn/own_listings/`), forecasts and their scores, the paper record and
odds log, the Arena, research findings, the decision log, state. The owner's own data (addon syncs, Auctionator
scans) is his and is kept. Hashing or encoding the raw rows to keep them longer is not an option: it is the same
data in another form.

## data branch

### `gear/` (the gear watch, `gearwatch.py`; house 114 only; from the merge of the Dec 26, 2026 pull request)
The pieces of `config/gear_watch.csv`: every tradeable piece that ranks in the first ten of its slot for some class
setup at some level from 1 to 60 (Forever item stats and a simulator; owner's ask, Dec 26). **Each random suffix has
its own rows.** Blizzard's item auctions name the suffix in `item.bonus_lists` (one id of `config/gear_suffixes.csv`,
e.g. 12735 "of Healing"; read Dec 26: 52,828 of 176,564 listings on house 114). Every other file keys a listing by
its base item, so its price is the cheapest of all suffixes.
- `gear/hourly/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv[.gz]` (raw, 30 days, not in backups; UTC days): `ts, item, sfx`
  (0: none), `n` listings, `min` lowest buyout, `p50` the median listing's, `new` and `gone` listings since the
  snapshot before (`gone` leaves out those whose time left was SHORT; bought or cancelled, the API does not say;
  blank after a gap over 6 hours). A row is written **when something changed**; the first snapshot of a day writes
  all pieces. `item` 0 marks each snapshot, with the watched listings in all as `n`.
- `gear/daily/<house>/<YYYY-MM>.csv` (derived, kept for good): `day, item, sfx, hours` (snapshots that day),
  `snapshots` (those that had it listed), `min_low, min_med, n_avg, new, gone`.
Read with `wowgold gear-watch`. Nothing in it feeds the forecast, the alerts or the bets.

### `hourly/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv` (tracked items; one row per item per snapshot; append-only; `.csv.gz` once the UTC day is over, on every house but the primary)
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
| sold_lo, sold_hi | estimated units sold since the previous snapshot (range; -1 = unknown: no diff). A stackable good is counted the way a buyer meets its listings: cheapest first and, at an equal price, the newest listing first, up to the first listing that is still whole; whatever vanished behind that one was cancelled. **A new series from market day Dec 1, 2026.** Until then a price level was walked in listing order, which counted cancelled walls as sold and missed sales beside an older listing at the lowest price: on the raw pair of Nov 29 (house 114, one hour) 36,902 units too many on 56 goods and 18,872 too few on 266, the total 123,193 against 108,947 |
| new_qty | units newly listed since the previous snapshot |
| gap_h | hours since the snapshot the sales were diffed against; -1 = no diff (first snapshot, or a gap over 6 hours). Sales per day = sales / measured hours × 24 (`analytics.market_view`); an item without hourly rows gets the same figure from its daily rows: their sales over their `hours_covered` × 24, a day without a row 0, with three days or more its best day cut to twice its next-best (`auctionator.daily_sales`; the view's `sold_from` says which count an item has) |
| sold_sure | the part of `sold_lo` no cancel can explain: units taken from a commodity listing that is still there. The rest of `sold_lo` is whole listings gone from the bottom of the book with time left (sold, or cancelled by the seller). From Nov 29, 2026; blank in older rows, -1 = no diff. The same under both counts. `wowgold sales-check` also reports `sold_chain`, the whole listings gone ahead of a certain fill (sold unless cancelled inside the hour; about half of `sold_lo` on that pair): computed, not stored yet. It also reports `repost_units` (`snapshot.diff_snapshots` computes it for every pair): the units of `sold_lo` whose whole listing has a twin among the hour's new listings (same good and quantity, at its price or up to 5% under), the mark a cancel-and-repost leaves. Not stored and not subtracted: on the raw pairs of Nov 29 and 30 the mark sat on about 11% of the whole listings counted as sold and on 16-18% of listings partly bought in the same hour (certain sales), so it does not tell a repost from a sale (research/AGENDA.md S2 says what would put it in the rows) |

Houses (from Dec 2, 2026; `game.houses.hourly`): all seven. 114 Horde Normal (primary) keeps the whole tracked list
(`state/tracked.json`, up to `tracking.max_hourly_items`: 1,438 items on Dec 25, 2026, cap 1,500) with every column, as plain CSV. Every other
house keeps the first `tracking.secondary_hourly_items` (1,500: the whole list) of the same list. 117 Blackwater
Normal keeps every column (the Blackwater view, its anomaly checks and the item pages read them; the top 300 only
until Dec 2; the live advice that reads 117, the Blackwater view behind the anomaly checks and item pages, still reads only the first `tracking.secondary_advice_items` (300) of the list, `pipeline.advice_rows`). The compact houses (`game.houses.hourly_compact`: 111, 113, 120, 124, 116, hourly from Dec 2; daily
rows only before) keep `ts, item, n, qty, min, mkt, d25, sold_lo, sold_hi, new_qty, gap_h, sold_sure`
(`store.COMPACT_HOURLY_COLUMNS`): the level, the lowest, real supply and the sales estimate, not the order-book shape
(`p10, p25, p50, d5, d10, cost10` read blank). Every house but the primary gzips each closed UTC day
(`Store.apply_retention`); `Store.load_hourly` reads both forms, and `columns=` reads only what it needs (the
forecast's cross-house offset reads `mkt`). The release archive keeps every item with every column on every house.

Sizes, measured on market day Nov 30 (22 snapshots; a full day has ~24): a house's tracked rows are 18-25k a day.
114 (every column, plain): ~2.2 MB. 117 (every column): ~1.5 MB as CSV, ~0.38 MB gzipped. A compact house:
1.0-1.5 MB as CSV, 0.24-0.39 MB gzipped (all five: ~6.4 MB CSV, ~1.6 MB gzipped). With 30 days kept the hourly tree
settles near 150 MB (114 ~70, 117 ~13, the five ~50, the two open UTC days as CSV ~15), against ~85 MB with 114 and
117's top 300. Appending the five houses' rows costs ~40 ms a snapshot; gzipping a house-day ~0.1 s.

### The Hardcore watch (`game.houses.watch`, `state/hardcore.json`; `src/wowgold/hardcore.py`)
The Hardcore houses (115 Horde, 112 Alliance, 118 Blackwater) have no opening date yet, and Blizzard serves only a
house's current snapshot: an opening day that is not fetched on the day is lost. So the collector looks for itself.
- **The look.** At the end of a collection, after the seven houses are fetched and `last_modified.json` is written,
  each watch house that is not open is asked for its two halves: one attempt each, no retry, once per snapshot hour
  (`watch_every_hours`: 1) and never in the runs in between. 6 requests a look, about 140 a day, a few hundred bytes
  while nothing is listed. A look stops after 30 seconds, or when under a minute of the run's time is left; the next
  one starts with the house it did not reach. A failing answer is noted in the collect report and costs nothing else.
- **The bar.** A house opens when one snapshot lists `watch_min_auctions` (100) auctions or more. Fewer is written to
  `state/hardcore.json` (`seen`: one line per snapshot, the last 48) and starts nothing, however long it stays: a test
  listing or a glitch is not a market. A house that is empty again after a sighting counts a blip and starts over.
  Once one house has opened the ruleset is live, and the others open at their first auction.
- **The opening.** `state/hardcore.json` is written first (`opened`, `first_seen`, `bar`, and each house's), then the
  house is collected in that same run from the answers the look already holds, and in every run after it, as a compact
  house: hourly rows (`store.COMPACT_HOURLY_COLUMNS`, gzipped each closed UTC day), the all-items archive and its
  release asset, daily rows, fates, the 30-day retention and the size limits. Nobody edits settings.yaml.
- **What a new house keeps.** The tracked list (`state/tracked.json`, chosen on 114) plus its own 600 biggest markets
  of each snapshot by gold listed (`collect.OWN_MARKETS`): every item while it lists fewer than 600, so a launch is not
  seen only through an older economy's list. A half under 1,000 auctions is never judged `suspect`
  (`collect.SUSPECT_MIN`): a fresh book can halve in an hour, and every older house lists over 17,000 a half.
- **Cost.** Day zero: a few hundred items, about 0.3-1 MB of CSV a house. A grown house: 1,300-1,500 items a snapshot,
  about 2 MB of CSV or 0.5 MB gzipped a day (at most 2,100 items: 3 MB, 0.8 MB). All three: about 1.5 MB gzipped a day,
  45 MB over the 30 days, and about 12 MB for the two open UTC days as CSV. An open house costs each run two
  conditional requests, like the other seven.
- **No analysis reads them** while they are in `watch`: `Settings.all_houses` and `hourly_houses`, which the
  cross-house prices, the forecast and the Arena pool, never hold a watch house (tests/test_hardcore.py). Moving an
  opened house from `watch` to `hourly` would pool it. A script that reads every `h*_*.csv.gz` of a release (the
  swarm's harness, some studies) pools whatever it is given: copy only the houses it means.
- **What the owner sees.** One Discord message, "Hardcore has opened" (`health.notify`, keyed on the opening: sent
  once, a restart does not send it again, offered for 7 days); a Hardcore line in the health report (still closed, a
  sighting under the bar, or collected since when); and at the next research update one finding that puts the hour
  of the first auctions on the calendar's `hardcore-launch`, confirmed. He decides; nothing edits the calendar.
- **Turning it off.** `watch: []` stops the looks and stops collecting the houses that opened. `watch_every_hours: 6`
  looks four times a day, and can lose up to six hours of the opening day.

### `daily/<house>/<YYYY-MM>.csv` (every item; one row per item per market day; `.csv.gz` once the month is over)
`day, item, obs, min_low, mkt_avg, mkt_last, p50_avg, qty_avg, qty_max, n_avg, sold_lo, sold_hi, new_qty, min_med,
d25_avg, hours_covered, sold_sure` (`sold_sure`: the day's certain sales, -1 where no snapshot of the day measured
them: days before Nov 29, 2026 and scan days). Computed when the market day closes from that day's archive of every snapshot (run cache):
`obs` = snapshots the item was listed in, `min_med` = median of the day's lowest buyouts (the robust "price you could
sell at"), `d25_avg` = average units within 25% of the lowest (real supply: totals include listings parked at 99g),
`hours_covered` = hours whose sales were measured (sales sums are over those hours; under 12 means a partial day,
e.g. the Mac slept), sold-out items' sales included. Rows from before Nov 29, 2026 lack the last three columns.
Auctionator backfill days: `min_med` = midpoint of the day's lowest and highest minimum, `hours_covered` 0.
Houses: 114, 117, 111, 113, 120, 124, 116 (every collected house, hourly or not; unchanged by the Dec 2 move), and
the Hardcore houses from the day they open (the Hardcore watch above).

**Gear and weapons are in these rows.** The tracked list follows about 280 pieces of gear; a market day on 114 lists
about 4,950 (measured Dec 18-24, 2026: two of every three items listed). `wowgold gear-search --type leather
--max-level 38` (`gearsearch.py`) reads them by slot, type, required level, quality and name: the newest market day,
or his newest Auctionator scan when that is newer, beside the median of the 7 days before. A row is keyed by the base
item: a piece with a random suffix ("of the Monkey") is priced at the cheapest of all its suffixes. Auctionator keys
such a piece `gr:<item>:<suffix>` and also under its plain id (all suffixes together); `backfill/` folds those into
the base item: the cheapest price, and the plain key's units (until Dec 26, 2026 the suffix keys' units were added on
top, so `qty` of a suffix piece on a backfill day read about twice the real count). Since Dec 26, 2026 the import
also keeps one row a suffix (`backfill/auctionator/<realm-key>/suffix/`, below): `wowgold gear-search --suffix owl`
(or a number, `--suffix 12`, or `--suffix all`) lists each suffix at its own lowest price on his newest scan day
beside the median of its 7 scan days before. The item table has no stats.

### Release assets
- `archive-YYYY-MM/h<house>_<YYYY-MM-DD>.csv.gz`: hourly rows (hourly schema) for **every** item on every collected
  house (the Hardcore houses too, once open), uploaded when the day closes; kept 30 days. The source for `wowgold rebuild-daily` within that window.
  From a session: `gh api -H "Accept: application/octet-stream" repos/poetac/wowgold/releases/assets/<id> > file`
  (`gh release download` is refused there); so any item, gear included, can be read hour by hour for the last 30 days.
- `raw-YYYY-MM/raw<house>_<YYYY-MM-DD>.csv.gz` and `rawb<house>_<YYYY-MM-DD>.csv.gz`: the first two snapshots of
  each market day on 114, every auction as listed (`id, item, qty, unit, tl, kind, ts`: `ts` is the snapshot's
  time), for repairs and for checking the sales estimate, which is made from two snapshots in a row (only the first
  was kept until Nov 28; the owner said yes to the second); kept 30 days. `research/studies/own_listings.py`
  (AGENDA G1) finds his own posts in them by the auction id the addon logs ("posted": the game's id is the API's)
  and scores the estimate against how each listing really ended. The files before Nov 29 carry no `ts`: the study
  dates them by their newest id. From Dec 2026 it reads `learn/own_listings/` first (every hour, not one a day).
- `backup-YYYY-MM/derived-YYYY-MM-DD.bundle`: the data branch without `hourly/`, one parentless commit on the branch
  `backup-derived` (before each weekly squash, and from the `backup` workflow; the last 6 months kept).
- `sync-auctionator`: the latest `Auctionator-<alias>.lua` per WoW account (replaced by the Mac sync).

### `static/items.jsonl`, `static/recipes.jsonl` (newest line per id wins)
Items: `id, name, quality, level, req_level, class_id, class, subclass_id, subclass, inv_type, buy, sell, binding,
equippable, stackable` (`missing: true` if the API has no such item). `source`: absent = Blizzard API,
`client` = named by the addon from the game client, `wow-classic-items` = the open dataset (also `stack`, `phase`).
Precedence by line order: dataset lines were imported first; client and API lines appended later win.
Recipes: `id, name, profession, profession_id, tier, category, crafted_item, crafted_name, crafted_qty, reagents [[id, qty]]`.
Dataset recipes have negative ids (`-(crafted_item*10 + n)`), `skill`, `recipe_items`, `source: wow-classic-items`.
API lines (items and recipes) carry `fetched` (the UTC day; lines from before Nov 28 count as 2026-11-27): an item
still traded is fetched again after 25 days (`metadata.update_item_metadata`), API recipes are re-crawled after 25,
and `metadata.compact_static` (once a market day) keeps one line per id plus the newest client or dataset line under
an API line, and drops API lines older than 30 days (the client or dataset line takes over). Blizzard's 30-day rule.

### `static/vendor_prices.json`
`{item_id: copper}` for items an NPC sells (from the dataset). Such items are never bets and never inherit tags.

### `backfill/auctionator/<realm-key>/<YYYY-MM-DD>.csv` (from Auctionator, one file per day)
`item, min_low, min_high, qty, last`: the day's lowest and highest observed minimum price, the most units seen
listed, and Auctionator's latest minimum (last day only). Realm key `pve-horde` = Horde Normal. Closed days only
gain items another account saw; today and yesterday are replaced by newer imports. In analysis these become daily
rows with `mkt_avg` = midpoint, sales unknown (-1), rescaled to our level where our own days overlap.
Source files: the owner's `Auctionator.lua`, uploaded by the Mac sync to the `sync-auctionator` release
(`Auctionator-acct-<hash>.lua`, replaced each time) and fetched by `collect` into the run cache.

### `backfill/auctionator/<realm-key>/suffix/<YYYY-MM-DD>.csv` and `static/suffix_items.json` (from Dec 26, 2026)
`item, suffix, min_low, min_high, qty`: one row per random suffix of a gear piece per Auctionator day (owner's yes,
Dec 25, 2026: "start saving auction prices by suffix"). `item` is the base item, `suffix` the third part of
Auctionator's key `gr:<item>:<suffix>` as text: its number of the suffix name (`38`), or the name itself in older
keys (`of the Sorcerer`). `min_low` / `min_high` are that suffix's lowest and highest observed minimum of the day,
`qty` its units. Written by the same import and the same day rule as the day files above (a closed day only gains
the item-and-suffix pairs it lacks; today and yesterday are replaced pair by pair); the day files themselves are
unchanged and `load_backfill` does not read this folder. Read with `auctionator.load_suffixes`. Size, measured on
the upload of Dec 25, 2026: 22,500 to 34,800 rows and 0.49 to 0.75 MB a full scan day; the first import wrote the 30
days Auctionator still held (484,998 rows, 10.5 MB). His own data, so it is kept (not under the 30-day rule).
`static/suffix_items.json` is the sorted list of base item ids ever seen with a suffix (1,621 on Dec 25);
`gear-search` marks them "any suffix".
The numbers' names: seven are measured from his own posts matched to his mail (`auctionator.SUFFIX_NAMES`: 4 = of
the Owl, 6 = of the Whale, 11 = of the Wolf, 16 = of Stamina, 17 = of Strength, 30 = of the Sorcerer, 38 = of the
Defender); the other 45 seen are unknown and print as "suffix 12" (`research/gaps-2026-12-25/gear.md` row 6).

### `state/`
`last_modified.json` (per house; also each half's auction count and a suspect streak: a half that's missing, empty
or under 50% of its last count marks the house `suspect`: no diff, no rows, until it persists for 3 snapshots; a
half whose last count was under 1,000 is not judged), `hardcore.json` (the Hardcore watch: what each watch house
showed and when, and which have opened: those are collected),
`collect_report.json` (the last collection, shown between collections), `tracked.json` (ordered tracked ids + market
day), `health.json` (last run; `coverage` line, `degraded` steps, `large_files`, `retention`, `storage_warnings`),
`alerts_sent.json` (de-dupe, 14 days), `alert_gate.json` (each alert type he has tapped: `open` or `demoted`, and
since when; alert_feedback), `ingest.json` (sha per synced file), `unresolved_names.json`,
`recipes.json`, `forecast_log_day.json`, `scored_until.json` (and the shadow's `forecast_log_day_v2.json`,
`scored_until_v2.json`), `paper_logged.json`, `auctionator.json` (last
Auctionator scan time and day), `auctionator_files.json` (sha per imported file), `news_seen.json` (news watcher).

### `contrib/obs/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv` (Goblin Scout sightings; one file per market day; append-only)
`ts, item, min, qty, n, kind, who`: a price somebody saw at the auction house between the hourly snapshots
(docs/FRIENDS.md). `ts` to the second (the player's clock), `min` the lowest unit buyout seen, `qty` the units
listed, `n` the listings (0 when the game didn't say: browsing), `kind` `full` (Auctionator's Full Scan: the whole
house), `browse`, `commodity` or `item` (a search), `who` the contributor's alias (`owner`, or one listed in
`config/contributors.yaml`; never a name). The house comes from the ruleset the game names, the faction and, at a
neutral auctioneer, the zone. A row is the same when `ts, item, kind, who` match, so a file sent twice adds nothing;
rows of different contributors are all kept, and `contrib.view()` merges them per time bucket (lowest price,
largest quantity, how many saw it). Raw sightings: rolling 30 days, like the hourly rows (`contrib.prune`). Nothing
reads them into prices or forecasts yet: that waits for a study and the owner (rule 5).
`state/contrib.json`: the shas of files already read (10 days) and per contributor uploads, rows, the last upload,
what was refused and why.

### `inbox/bugs.jsonl` and `state/bugs.json` (bug reports)
One line per report (`uid, at, who, source, text, context, reply_to`): from the game (`WowGoldDB.bugs`,
`WowGoldScoutDB.bugs`) and from Discord's `bug` command. Nixxle files each as a GitHub issue labelled `bug-report`
(`bugs.file_issues`); `state/bugs.json` keeps `filed {uid: issue number}` and the day's counts (5 a reporter, 25 in
all). The issue carries the uid in a hidden marker, so a report is never filed twice.

### `sync/acct-<alias>/WowGoldScout.lua`
The owner's own Goblin Scout file, uploaded by the Mac sync beside `WowGold.lua` (at most every 10 minutes) and read
as contributor `owner` (pipeline step `contrib_ingest`).

### `sync/acct-<alias>/WowGold.lua`
Raw addon SavedVariables (see "Addon database" below). The alias is random, chosen by the Mac sync and kept only on
the Mac (`WowGoldSync/state/aliases.tsv`): the WoW account folder's name never leaves the Mac. (The first scheme
hashed that name, which could be reversed; an account still on it moves to a random alias at its next upload and its
old file is deleted. The pipeline never stores the alias in the ledger and scrubbed the old one.) Sync commits are
authored "Goblin Ledger sync", not by the GitHub account.

### `sync/acct-<alias>/Accountant_Classic.lua`
Accountant Classic's SavedVariables (from Dec 15, 2026), uploaded by the Mac and PC syncs beside `WowGold.lua` at
most every 10 minutes, with its character GUID lines left out before the upload. Read by `ledger.ingest_accountant`
into `ledger/accountant/` and `ledger/accountant_days.json` (below); `rates.py` measures gold an hour by activity from it.

### `ledger/`
- `accountant/<YYYY-MM>.jsonl`: Accountant Classic's transactions, each once (`t, c` the character's name only, `k`
  kind: QUEST, LOOT, MERCH, REPAIRS, TAXI, TRAIN, AH, MAIL, TRADE, ...; `a` signed copper, `z` map id, `s` subzone,
  `n` items sold at once, `key`). `accountant_days.json`: `{name: {YYYY-MM-DD: {min, hours {hour: minutes online},
  kinds {kind: [in, out]}}}}`, his local day as the game client counts it, the newest upload of a day winning. Never
  kept: the GUID, the server or realm, the warband.
- `inventory.json`: `{chars: {<key>: {name, realm, faction, class, race, level, money, moneyAt, professions[], recipes{},
  cooldowns{recipe: readyEpoch}, bags{at, items{id: qty}}, bank{...}, mail{at, items, money, expires{id: epoch}},
  auctions{at, list[]}}}}` (`mail.expires`: when the earliest mail holding that item runs out; an auction's mail is
  deleted then, with what is still attached)
- `events/<YYYY-MM>.jsonl`: de-duplicated addon events (`t, c, e, item, qty, unit, total, net, ...`, `key`).
  `e`: post, posted, buy, cancel, cancelled_now, sold, sold_notice, ah_notice, won, expired, cancelled, and from fishing
  `catch` (`item, qty, zone, sub`: one row per fish in a catch's loot window) and `fish_away` (`zone, sub`: a fish
  that got away). `farming.catch_stats` turns those into his own waters: casts, catches per 10 minutes, what a
  catch holds. The log is append-only;
  `ledger.normalize_events` repairs older addon versions' sale rows when they're read (the net-0 duplicate of each
  sale dropped, quantity from the mail subject, gross = net + cut - deposit), and the unit of a post of several
  pieces of gear (each is its own auction at the buyout: the old rows' "unit" was the buyout over the pieces; rows
  from Dec 2, 2026 carry `auctions`). `cancelled_now` is the game's AUCTION_CANCELED: an auction of his left his list,
  sold, expired or cancelled; `asked` (from Dec 2, 2026) is true only for one he clicked cancel on, and the readers
  (`ledger.gone_events`, `gone_end`) call an older row's early end "sold or cancelled" until a mail says which.
- `runs/<YYYY-MM>.jsonl` (0.9.0): his dungeon runs, numbers only, copied from Dungeon Journal (docs/ADDON.md "Dungeons and
  questing"); a run still open is uploaded again as it grows and `sessions.load_runs` keeps its latest copy.
- `loot/`, `money/`, `quests/`, `progress/<YYYY-MM>.jsonl`: his income logs (docs/ADDON.md "Income"), each row once
  (`key`: a hash of the whole row), read with `ledger.load_income(store, kind)`. `farming.yield_stats` measures his
  own gathering from `loot/` (shown in `plan.json: farm.yields` beside the assumed yields; a finding once there are
  enough sessions). `inventory.json` also carries each character's `xp, xpMax, xpRested, xpAt` and
  `reps {faction id: {name, standing, value, min, max}}, repsAt` (the newest reading wins).
- `autobets.jsonl`: purchases matched to a suggestion within 72h (play-money bets): `event_key, item, name, qty,
  entry, cost` (the purchase's total: the Amount Paid on its auction mail), `target, target_date, suggestion, kind`.
  Read through `ledger.load_autobets`, which adds the cost to older rows from the event log and replaces the linked
  suggestion by **the card the owner placed** for that purchase, with the terms that card showed at the click.
- `wager_decisions.jsonl`: every Place / Skip (`wager, action, at, source, by, uid`); a Place carries `terms`
  `{entry, target, by, p_hit, qty}` as the card showed them (`terms_from`: `click` when the addon sent them, `card`
  when Nixxle stamped them from the card on file). Cards are re-issued with new numbers every run, so a bet is scored
  against these, never against today's card.
- On main, `ledger/placed_terms.yaml` holds the terms of the two cards placed on Nov 28 before clicks carried them.
- On main, `ledger/exits.yaml` holds the wagers he decided to close early, by wager id with the day and his words
  (`exits: {"event:15997:2026-11-28": {decided, note}}`). Such a bet stays in the books until its units sell, but
  the plan stops holding it for a target and lists it as a `wager exit` sell.
- `ledger.bet_book` turns all of it into the rows every screen shows under *Your wagers* (`plan.json: my_wagers`):
  held, paid, the lowest listing now, the gain if sold now after the cut, break-even, the placed card, units sold and
  what they brought, and the last day of the mail the units sit in.

### `learn/`
- `forecasts/<YYYY-MM>.jsonl`: one set per market day for curated + suggested items: `item, label (+1d...), target,
  h_days, median, p10, p90, effect, drivers, made`.
- `scores/<YYYY-MM>.jsonl` (by target month): scored forecasts, compact: `item, label, h_days, made, target, median,
  p10, p90, effect, actual, actual_from, log_err, naive_err, covered` (`Store.read_scores(months)`). The old single
  `scores.jsonl` is migrated on the first run.
- `forecasts_v2/<YYYY-MM>.jsonl` and `scores_v2/<YYYY-MM>.jsonl` (from Dec 2, 2026; `forecast.shadow: v2`, the
  default, while `forecast.model` is legacy): forecast v2 run beside the live model on the same inputs, logged once per
  market day for the same items and horizons and scored the same way, with the same columns. Nothing reads them but
  the shadow scorecard (`research.json` `forecasts.shadow`, docs/MODEL.md "Forecast v2 in the shadow"). A finished
  month of either forecast log is gzipped on the 3rd of the next month (`<YYYY-MM>.jsonl.gz`); read them with
  `Store.read_monthly` / `monthly_files`, not by the `.jsonl` name.
- `forecasts_<model>/` and `scores_<model>/` in general (Dec 14, 2026): `forecast.shadow` may name any engine other
  than the live one (`legacy`, `v2`, `v3`; naming the live one runs nothing). `scores_v3/` also keeps v3's columns
  `median_v2, move, scale, scale_n, event, slow`, which its calibration reads back. From Dec 14 every logged and
  scored row, live or shadow, carries `model` (the engine); earlier rows have none.
- `paper/<YYYY-MM>.jsonl`: every suggestion: `id, kind, item, name, opened, entry, qty, target, target_date,
  expected_return, confidence`. Status (hit/expired/open) is computed from hourly history, never stored.
- `shopping/<YYYY-MM>.jsonl` (from Dec 2026; `shopping.log_rows`, the lists of config/shopping.yaml): one row per open
  list per market day, the first written wins (a second run adds nothing), so the page can say whether waiting paid
  (`shopping.score`, plan.json `shopping.lists[].score`). `day, made, list, need_by, last_day`, `call` (`wait` or
  `buy`, the forecast's own call, and a buy that riding holds back is logged as `buy` with `blocked`, the goal's id;
  `have`, `own` or `none` when nothing due on the list's date is left to buy on the house),
  `now` (the kit at today's prices: every line due on the list's date, full quantities, whatever he holds), and on a
  day with a forecast `best_day, window` (first and last cheap day), `best, lo, hi` (the kit on its cheapest day, with
  the range the forecast gives four chances in five) and `last` (on the last day to buy). `lines`: `item, name, qty,
  group, kit` (due on the list's date), `low, typ, each` (lowest listing, typical price, what a unit costs him now),
  `call`, with a forecast `best_day, best, lo, hi`, and `spike` (today's lowest over its usual level) when there is
  one. About 2 KB a row (the raid list's nine priced lines), so well under 100 KB a month; not gzipped or trimmed.
- `book/<house>/<YYYY-MM-DD>.csv.gz` (derived, kept for good; primary house, tracked items): one market day's
  order-book shape, written when the day closes (`store.book_from_archive`): `day, item, obs, min_high` (the day's
  highest lowest buyout) and the averages `n_avg, p10_avg, p25_avg, p50_avg` (quantity-weighted percentile prices),
  `d5_avg, d10_avg, d25_avg` (units within 5/10/25% of the lowest), `cost10_avg` (cost of the units within 10%).
- `intraday/<house>/<YYYY>-W<ww>.csv.gz` (derived, kept for good): one ISO week's intraday profile, written the
  Monday after (`analytics.intraday_week`), so hour-of-day patterns outlive the 30-day hourly rows. Columns
  `scope, key, dev, sold, new, n`: per liquid item (`scope` = item id, `key` = UTC hour `h00`..`h23`) the median log
  distance of the lowest buyout from that item's market-day median (below 0: a cheaper hour to buy), units sold and
  newly listed per hour, snapshots; the market (`scope` = `market`, `key` = hour of week `w000`..`w167`, Monday 0)
  with the pooled deviation and units sold and listed per hour summed over the liquid items.
- `clock/<house>.json` (derived; rebuilt once a day by the learn step, `clock.refresh`): the market clock. Per kind
  of good (consumables, gear, cloth, fish, enchanting): its side (buy or sell), the goods read, `s` 168 scores in
  tenths of a percent by UTC hour of the week (Monday 00:00 UTC first; hour-of-day plus day-of-week profile in Phoenix
  time, each good's price against its own 7-day centred median, weighted by gold traded a day), `hours`/`days` the
  two profiles, `weeks` the left-out weeks' results, `ok` whether it passed them (only those go to the addon as
  `clock`). `wowgold clock` prints it; research/studies/2026-12-27-buy-sell-clock.md.
- `flips/<house>/<YYYY-MM>.csv` (derived, kept for good; primary house, every item): each hourly snapshot's merchant
  flips (`snapshot.merchant_flips`, trusted merchant prices, not the suspect ones): `ts, item, name, vendor, cheapest,
  units, listings, profit`; a snapshot with none leaves one row with item 0, so the history also counts the looks.
  Nothing reads it for advice since Dec 27 (owner: "Remove flips entirely"); it is kept so how long a flip lasts
  can be measured again.
- `resets/<house>/<YYYY-MM>.csv` (derived, kept for good; primary house, tracked items): every buyout-and-relist
  (`analytics.reset_events`: the bottom of the book bought, then a book of mostly new listings at one price, at 2x
  or more): `ts, item, before` (lowest before), `relist` (lowest right after), `bought, listed_before, listed`, and how
  it unwound: `min_1h, min_6h, min_24h` (the lowest about that long after) and `hours_to_half, hours_to_normal` (until
  the lowest was back halfway, and back under 1.5x before); empty until seen. Rewritten while the event is in the
  loaded hourly window (21 days), so outcomes fill in.
- `fates/<house>/<YYYY-MM>.csv` (derived, kept for good; every collected house, every hour whose
  sales were counted; `.csv.gz` once the month is over): what happened to the listings between two snapshots, as
  counts (`fates.listing_fates`), never a listing, price or item id. One row per hour per cell: `ts` (the later
  snapshot), `gap_h`, the cell `kind` (`c` commodity, `i` item auction), `band` (price against the good's lowest
  listing in the earlier snapshot: `lt1` under it (new posts only), `eq1`, `le1.05`, `le1.2`, `le2`, `gt2`; `none`:
  a new post of a good that had no listing), `pos` (place in the buyers' order, cheapest first and newest first at
  an equal price: `1`, `2-5`, `6+`), `age` (`fresh`: posted in the hour before the earlier snapshot, by listing id;
  `old`; `?` when that snapshot was not seen); bands `le2` and `gt2` are pooled (`pos`, `age` = `*`). Counts: `n,
  units` (the earlier snapshot's listings in the cell) and listings and units per fate, `taken_n, taken_u` (gone from
  the front of the walk the sales count makes), `partial_n, partial_u` (still there with fewer units; the units
  taken), `pulled_n, pulled_u` (gone from behind the walk, long-dated: cancelled), `lapsed_n, lapsed_u` (gone from
  behind it with under 2 hours left: expired or cancelled), `passed_n, passed_u` (untouched, with a new post now
  ahead of it in the buyers' order: matched or undercut), `stood_n, stood_u` (untouched, nothing new ahead), and
  `born_n, born_u` (posted in the hour, in the cell their own price and place put them). Each listing has exactly
  one fate. Size: about 48 cells, 4.5 KB an hour on house 114 (Nov 29 and 30 raw pairs), so at most ~110 KB a day
  and ~3.3 MB a month per house before the month is gzipped; the cache keeps `fates_<house>.json` (the highest
  listing id of the last baseline, to date the next hour's listings). An hour is written once (a forced re-collect
  adds nothing).
- `alerts/` (from Dec 5, 2026; alert_feedback, docs/DISCORD.md "Thumbs on market alerts"): `sent/<YYYY-MM>.jsonl`, one
  row per market alert that reached Discord (`uid` = `<type>:<item>:<day>`, the name its footer carries, `at, type,
  item, name, headline, worth, severity, numbers, probe, mode, floor, floor_held`); `feedback.jsonl`, written by
  Nixxle: a row each time the owner's set of reactions on an alert changes (`uid, mid, seen_at, up, down, clock`),
  and a row per reply to an alert (`uid, mid, at, reason, text`: `reason` one of `too_small, not_held, too_far,
  stale, wrong_item, other`; the text clipped to 140 characters and redacted, public like the rest);
  `gate.jsonl`, each time a type is quieted or restored (`at, type, from, to, up, down, p_low`). An untapped alert
  has no row: ignoring is not a 👎.
- `own_listings/<YYYY-MM>.csv` (derived, kept for good; house 114 only, `game.houses.primary`; `.csv.gz` once the
  month is over): the owner's own listings hour by hour, for research/AGENDA.md G1 (`own_hours.py`). Only auction
  ids his addon logged ("posted" events in `ledger/events/`, the last 50 hours), never another seller's listing;
  written from the same pair the sales count trusted (never a stale or missing baseline). One row per listing of
  his in the earlier snapshot per counted hour: `ts` (the later snapshot), `gap_h`, `id`, `item`, `kind` (`c`, `i`),
  `qty_before`, `qty_after` (0: gone), `unit` (copper each), `tl_before`, `tl_after` (empty when gone), and `lo, hi,
  sure`: the units `snapshot.diff_snapshots` put on that listing in sold_lo, sold_hi and sold_sure (its
  `per_listing` count). A few rows an hour (one per listing he has up). An hour is written once.

## main branch
- `research/updates/<stamp>.yaml`: findings `{id, type, title, summary, evidence, patch[], confidence, impact, status}`.
  Patch ops: `set {file, path, value, old}`, `universe_add {group, line}`, `universe_remove {name}`,
  `universe_tag {name, add[]}`, `calendar_set {id, field, value}`, `calendar_set_recurring {id, field, value}`,
  `calendar_add {event}`, `gathering_set {name, field, value}`, `fishing_water {water}` (adds or replaces one water
  of `config/gathering.yaml: fishing.waters` by id: zone, where, skills, and `catch`, the share of landed casts each
  fish makes up), `fishing_set {field: lures|seasonal, value[]}`, `lab_promote`, `lab_release`, `scout_add {wager}`,
  `scout_set {id, field, value}`, `note`. Every op is validated before it's applied
  (`research.validate_op`): only config files, paths inside `config/`, values of the existing type, and never
  `capital.reserve_goals` or `capital.play_money` (the owner's rules: only `warchest`, `maxwager` and `goal` commands
  change them). `research.patch_summary(op)` is the one-line text every approval surface shows.
- `research/decisions.jsonl`: `{id, status, type, title, decided_at, decided_by, reason, patch, update}`.
- `ledger/bets.yaml`: see the file header.

## Dashboard JSON (`_site/data/`, deployed, not committed)
`plan.json, market.json, portfolio.json, crafting.json, calendar.json, summary.json, research.json, items/<id>.json`.

## Addon database (`WowGoldDB`, account-wide SavedVariables)
`schema, addonVersion, sessionStart, writtenAt, chars{<Name-Realm>: ...as inventory above}, log[] (capped 6,000),
mailSeen{key: t}`. The addon reads `WowGoldData` from `WowGold_Data.lua` (generated): `prices{id: {m, n, q, s, lo, md,
hi, c}}, forecasts{id: {b, d}}, targets{id: {t, d, k, id}}, inventory{id: {total, where}}, plan{headline, minutes, sell[],
buy[], hold[], wild[], alerts[]}`.

## Sources
What each outside source gives, how we fetch it, and the terms we keep (checked Nov 28, 2026; details and links in
`research/history/sources.md`). Credit on the dashboard and in docs: "Data: Blizzard Entertainment (Battle.net API);
game data (c) Blizzard Entertainment, client tables extracted by wago.tools; Auctionator scans by the owner".

### Forever's client tables (wago.tools exports, product `wowf`) — `wowgold.wago`
- **Fetch:** `python -m wowgold.wago sync`, once per collect run (throttled to one check per 30 minutes,
  `sources.wago` in settings). One small `GET /api/builds/wowf/latest`; on a new build, `ItemSparse` and `Item`
  (about 7 MB together) and `SpellCooldowns`, each once, pinned to `?version=1.60.1.N`, kept in the run cache (not
  git), 2 s apart, with an identifying User-Agent. The first run reads every live build since launch (about 9 x 5 MB,
  once) so price changes carry their real dates. wago.tools' robots.txt and llms.txt allow `/api/` and
  `/db2/{table}/csv` only; never its HTML pages. We store derived facts, never raw tables. A wago failure never
  breaks collection (the command exits 0 and prints the error class).
- **Writes (data branch):**
  - `static/client/items.jsonl`: per item and build where a tracked field changed (the first build is a full
    baseline, about 2.6 MB once; then a few KB per build). Keys: `id`, `b` build number, `n` name, `s` vendor sell
    price, `p` vendor buy price per vendor stack, `vs` vendor stack (if > 1), `q` quality id, `c`/`sc` class and
    subclass, `it` inventory type, `st` max stack, `il` item level, `rl` required level, `bd` binding, `set` item set,
    `rs`/`rr` required skill line and rank (fields at their defaults are left out). Newest row per id wins.
  - `static/client/new_items.jsonl`: items that first appeared in a build (datamined, unconfirmed).
  - `static/client/cooldowns.json`: the cooldowns `crafting.COOLDOWN_HOURS` relies on, as the client states them.
  - `static/vendor_changes.jsonl`: price changes between builds, `source: "client-db"`, with `field` sell or buy;
    sell changes carry `old`/`new` (they feed the merchant-floor alerts), buy changes `old_buy`/`new_buy` per vendor
    stack. Changes found while backfilling are dated by their build (`seen`), so they never fire the 36-hour alerts.
  - `static/vendor_prices.json` (items an NPC sells): values corrected to the client's base price per unit.
  - `state/wago.json`: last build read, when we checked.
- **Use:** the merchant floor, by trust (`metadata.VENDOR_TRUST`, `metadata.vendor_trust(row)`): the owner's game
  client via the addon, then these tables, then Blizzard's item API (about half of Forever's items return 404
  there), then the Classic dataset as a soft floor only (`metadata.soft_vendor`); `metadata.trusted_vendor` returns
  the first three. A price of 0 (the rogue poisons since Nov 25) means no floor. Names, quality and classes for
  Forever's new items before anyone hovers them in game. Cooldown checks (`wago.check_cooldowns`).

### News and hotfixes (RSS) — `research.find_news`
- Feeds in `research.news_feeds`: Wowhead's Forever feed, the Forever tag feeds of Warcraft Tavern, Blizzard Watch
  and Massively OP, the Forever hotfix thread (`us.forums.blizzard.com/en/wow/t/x/2403040.rss`: a post per hotfix
  update; Blizzard's news article is one living page and Blizzard has no news RSS), the blue tracker, and API
  discussion. Each research update lists new economy posts as prompts, with the economy lines of hotfix posts as
  evidence; a feed that can't be read or answers with no posts is reported (`state/news_feeds.json`).
- Terms: store title, link, date and the matched lines only; RSS at a modest rate, never Blizzard or Wowhead HTML.

### Blizzard's API: what we don't collect yet, and why
- The **Profile API** works for Forever with our app token (guild rosters, character professions,
  achievements/statistics, raid encounters) and would give the leveling wave, crafter supply and raid participation.
  Not built: Blizzard's API terms §2.18 ask that data be refreshed at least every 30 days and retained data deleted
  after 30, and the question of keeping aggregates longer is unanswered for Forever (forum thread 60440). If the owner
  wants it: aggregates only (`learn/census/<week>.json`), raw responses only in the run cache for at most 30 days,
  characters that 404 deleted, no names in git, Blizzard credited.
- The same §2.18 reading applies to the archive of API-derived per-item statistics. The owner chose (Nov 28): raw
  rows on a rolling 30 days, derived statistics kept (see Retention above). Client-table facts are not API Data, and
  the item overlay (`metadata.apply_client_db`) already prefers them to the API's names and prices.
- **Probe:** the `probe` workflow (Actions -> probe -> Run workflow, manual only) checks endpoint statuses, which
  sell-price field matches the client tables and the addon, the item endpoint's gaps by class, item sets (the
  Tier-0.5-style sets), the Hardcore houses going live, item search sanity, recipe fields, the statistics categories
  of the owner's own characters (names only if he types them), and Warcraft Logs zones (with `WCL_CLIENT_ID` /
  `WCL_CLIENT_SECRET` secrets, optional). It commits nothing; the report is the job summary and a `probe.json`
  artifact with counts, status codes and field names only.

### Third-party price sites
Most Forever price sites re-serve the Blizzard API with no data licence (and §2.9 binds them, not us): reference and
cross-checks only, never imported into the public archive. Forever AH (history back to Nov 13) only with its
operator's written OK; wowcensus.io (completed sales from players' logs) only with permission. AH Ledger: not
imported (its terms need a paid licence for archives and models).


## Privacy (owner's decision, Nov 28 2026: "open is ok besides the laptop info")
Public by design: the code, the dashboard, the wagers, the synced game data (characters, bags, gold, sales, play
times) and the Auctionator upload. Kept off GitHub: anything about the Mac (paths, device and user names), the WoW
account folder's name (random alias, mapping on the Mac only), the GitHub account's real name on sync commits
(neutral author), tokens (Keychain on the Mac, a 600 header file for curl, never argv), Discord ids, webhook paths and
tokens in logs or persisted errors (`alerts.redact`). If that choice changes later, two designs are ready:
- **A private data repo**: point `collect`/`discord` at a second, private repository for `data` (a deploy key or a
  fine-grained token as a secret), keep only aggregates (`_site/`) public. Costs a second token and repo.
- **Encrypt the personal files** (`sync/`, `ledger/`, `inbox/`, `state/discord.json`) with `age` before commit, key in a
  GitHub secret and the Mac Keychain; the pipeline decrypts in the job. Keeps one repo; history stays opaque.
