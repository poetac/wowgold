# Data audit, Dec 15, 2026: every source, how it fails, and what he sees when it does

Asked (owner, Dec 15, through the coordinator): stop adding in-game features until the addon is tested in the real
client, and make the data analytics trustworthy end to end. Method: every source the project reads, measured on the
data branch as of Dec 15 02:10 UTC (hourly files of the last 30 days, daily rows, state files, the synced saves),
and its path to the screens he reads (the Coach tab, the dashboard, the Discord cards, the wager cards, the plans).
Measurements are on the project's own public data. No raw rows here.

## The ranked findings

| # | What was unreliable | How it failed silently | Fixed here |
|---|---|---|---|
| 1 | **His character save's age** (skills, level, gold, bags) | The game writes addon data only at logout and /reload. The Coach tab said "bags and skills synced *today*" from the time the pipeline read the upload (`inventory.json: updated`, rewritten every run), so a save from yesterday's logout read as today's. Dec 14: Enchanting 120 on the page, 150 in game | The page, the coach page and the Discord card now date everything from the game's own write (`writtenAt`, kept per character as `savedAt`), and say "/reload or log out" once the save is over 24 hours old |
| 2 | **The weekly forecast backtest** | Failed on Dec 10 and Dec 14 (`research/forecast/weekly/failed.json`); its last report is Dec 2. The forward worker runs in a temporary folder and got the workflow's relative `--data datastore`, so it found no `state/tracked.json`. Nobody was told: the health check alerts after 3 failures in a row (3 weeks for a weekly job) and reads only the 100 newest runs (about 5 hours) | Path made absolute (`research/forecast/weekly.py`). A weekly or on-demand workflow (forecast backtest, research, backup) is now alerted at its first failure, and the health check fetches their runs directly |
| 3 | **Holes in the auction snapshots** | Nothing is collected while no heartbeat runs. House 114 since Nov 28: 348 snapshots of about 407 hours (86%); 23 holes over 90 minutes; 4 over 6 hours (Dec 1, 8, 9, 13, all overnight Phoenix), whose sales are not counted. Discord says so at the time (health alerts); the coach's prices, sales counts and dates said nothing | The data line names the last closed market day's hours and a hole whose sales were lost, at the top of the Coach tab, the coach page and the morning card |
| 4 | **An older save could take back newer skills and level** | With two uploads of one account (the Mac's and the PC's, each under its own alias once the PC sync runs), level, professions and recipes were taken from whichever file the ingest read last, whatever its age. Gold, XP, reputations and bags already kept the newest reading | Level follows `xpAt` (or the save time), professions and recipes the save time: an older save never replaces them |
| 5 | **The addon in game is older than the repository's** | The synced save says 0.6.0; the repository is at 0.7.0. The coach's Character section says so far down the page | One short item on the data line too, while it lasts |
| 6 | **Real wagers bought without Place** | 13 of 15 real trades were never counted (found by the scoreboard, PR 109) | Already fixed by PR 112 (a buy through the panel places its card); not changed here |
| 7 | **Rates taken from guides or Classic instead of his own** | The level 60 date used a guide's 40k XP an hour (his: 22.5k a played hour); the disenchant odds used Classic's 61-65 row | Already fixed by PRs 115 and 116; the rest are listed below |

## Source by source

**Hourly auction snapshots (Blizzard API, 7 houses).** Fresh while the Mac or the PC ticks (the night watch, PR
110, covers the Mac's sleep from tonight). Validated: no duplicate (time, item) rows on any house; rows per snapshot
steady (114: about 1,130 tracked items) except the first hours of Nov 28 (the tracked list was being built). Every
hole is the same on all seven houses: a missing tick, never one house. The health check alerts a stale snapshot at
4 hours and a market day with a hole over 6 hours. Downstream: every price on every screen, sales a day, the
forecast, wager cards, the Arena.

**Daily rows.** One row per item per market day, no duplicates. `hours_covered` can read over 24 (market day Dec 3:
26): the day's first snapshot diffs against the previous evening's last one, and those hours are counted on the day
the snapshot falls in. Sales a day divide by the same hours, so the rate is right; only "hours covered" reads high.
Partial days (Dec 1: 18.6, Dec 8: 15.3, Dec 13: 17) are kept out of the coach's prices by the 12-hour rule.

**Forecasts and their scores.** Live scores against "no change" (`learn/scores`, Nov 28 to Dec 14): +1 day skill
+0.11 to +0.13, +3 days +0.06 to +0.12, +7 days +0.00 to +0.05, +14 days +0.06 (median absolute log error; skill = 1 -
model / no change). A thin edge overall, none at a week on some goods: the cloth red team found the forecast worse
than "no change" on Runecloth (research/tailoring-2026-12-14/BUYING.md). The weekly backtest that would confirm this
by house and horizon has been broken since Dec 3 (finding 2).

**Goblin Ledger character sync (WowGold.lua).** Uploaded by the Mac sync when the file changes. Its age is the age
of his last logout or /reload, not of the upload (finding 1). Validation: every number checked on the way in, a torn
file retried, a realm-less twin folded. Downstream: the gold scoreboard, the level meter, the Enchanting stage, held
goods to sell, trade faction costs, the character sheet. The XP log (`progress`, 23 samples) and the money log (55
rows, from Dec 14) are new and short.

**Goblin Scout (WowGoldScout.lua).** 33 sightings; used to confirm a flip's price on his client. Low volume, low risk.

**Auctionator (release asset, every 6 hours).** The price source for Nov 6-27 only (backfill); its posting history
and vendor prices still feed names and vendor floors. Its last scan in the synced copy: Dec 14.

**Item facts.** Of 1,244 tracked items, 1,176 have Blizzard API facts, 22 have only the Classic dataset's (name,
vendor price, recipe), 46 none. A Classic-only vendor price is already flagged as unconfirmed wherever it is used.

**DungeonJournal, RestedXP, Fishbringer.** Read by hand on his Mac (Dec 14-15), not synced: the numbers taken from
them (22.5k XP a played hour; dungeon minutes and blues a run) are one-off snapshots in `docs/notes/` and
`config/`, and do not refresh. Syncing them needs the strip list in the addon survey (other players' names, an export
key) and is left for the owner to decide.

**Accountant Classic and Per Hour.** Installed Dec 14, no data yet. They would settle questing gold an hour, repairs
and taxis, and his AFK share.

## Assumptions still taken from Classic, not verified on Forever

| Assumption | Where | What would verify it |
|---|---|---|
| The XP table (4,084,700 to 60) | `src/wowgold/xp.py` | Published Forever total matches Classic's sum; per-level rows not checked. The addon's xpMax at each level does it for free |
| Disenchanting yields of blues and epics, and of greens below 56 | `config/income60.yaml` baskets | His own disenchants, once logged (Enchanting 150 now) |
| Herbs per node (1.8), skins and nodes per 10 minutes, heavy and thick leather farm rates | `config/gathering.yaml` | The addon's loot log per session |
| Fishing: when fish stop getting away (skill bands), Deviate Fish at 30% of Barrens catches | `config/gathering.yaml`, `farming.py` | His own fishing log (catches and escapes by water, already recorded) |
| Herb skill needed per herb ("Classic 1.12 numbers"; he dropped Herbalism Dec 14) | `src/wowgold/farming.py` | Moot unless he picks it up again |
| Recipe colour formula (grey at 0 points) and apprentice recipes learned at 1 | `src/wowgold/profpath.py` | The recipe colours his trade skill window reports |
| Runecloth turn-ins: 20 for 75 reputation, repeatable | `config/trade_factions.yaml` | One turn-in's reputation change in his rep log |
| Event responses from past launches (BWL announcement +35-120%, phase run-ups) | `config/priors.yaml` | The research loop, as each Forever event lands |
| Holiday versions and their goods (Love is in the Air, Midsummer, Harvest, Hallow's End, Smokywood loot) | `config/calendar.yaml`, `config/universe.yaml` | The holidays themselves |
| E'ko hand-ins, Dire Maul class books and their costs, reputation hand-ins (Morrowgrain, Twilight Texts, Dark Iron Residue) | `config/universe.yaml` | Tags only, no number rests on them |
| Vendor prices of 22 tracked items | Classic dataset | His client's sell prices (the addon reads them when an item is seen) |

## What is still not watched

- A save that is old because he has not played versus because the sync stopped: the line shows the age; it cannot
  tell which. A second signal would need the sync to report a heartbeat of its own.
- The Hardcore watch and the cross-house prices rely on the same snapshots and fail with them (finding 3).
- The forecast's thin edge at a week (above) is reported by the backtest and the live scores, not on the wager
  cards themselves.
