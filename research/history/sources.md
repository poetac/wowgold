# Sources: mined, trusted how much, and what's left

## Mined and wired into the toolkit
| Source | What we take | How | Trust |
|---|---|---|---|
| Blizzard API (Forever namespaces) | hourly auction snapshots for every house, item and recipe data | `collect` workflow (needs the owner's client id/secret) | high |
| Auctionator (owner's addon) | daily min price and quantity for ~7,000 items since Nov 6; owner's posts | `wowgold auctionator import`; Mac sync uploads it every 6h | high for Horde Normal; coverage follows the owner's scans |
| wow-classic-items (npm, MIT, 2022) | names, classes, vendor prices, Classic recipes for 12k items | `wowgold metadata import-classic` | high for Classic items; Forever changed some recipes |
| Game client via the WowGold addon | names and classes of Forever's new items (ids 200000+) | `GetItemInfo` on the ids in `WowGoldData.want`, synced back | high |
| News feeds (Wowhead, Warcraft Tavern, Blizzard Watch, Massively OP) | new posts mentioning Forever and an economy word | `find_news` in every research update | prompts only |

## Read once this session (2026-11-27), facts in launches.md / forever.md
- Blizzard: Forever hotfix posts (Nov 10-16), AQ war effort posts (2020), Classic phase posts, Hardcore 1.14.4 notes.
- News sites quoting Blizzard: Wowhead, Icy Veins, Warcraft Tavern, Blizzard Watch, PC Gamer, Massively OP,
  Dot Esports, Ten Ton Hammer, games.gg, esports.gg.
- timesaver.gg week-1 commodity medians (AH Ledger data, 16 US/EU markets, Nov 7).
- almarsguides.com Classic phase-by-phase AH guides; bittsguides.com Naxxramas frost resistance and Frozen Runes.
- Blizzard forum threads (single-realm price reports, 2019-2025).
- MmoGah's gold price history (order data for the price of gold by version; scarcity signal only).

## Leads not yet followed
- ahledger.com (owner approved checking it, 2026-11-28): shared database of player scans for the Forever markets.
  The home page lists Normal Horde US (~6,900 items, scanned within the hour), a public API page
  (`/developers`), an open data page (`/data`), XML feeds (`/feed.xml`, `/feed/builds.xml`) and terms (`/terms`).
  History start date and reuse terms not seen yet: those subpages needed one more approval tap. Next: read
  /developers, /data and /terms; if the terms allow it, import Horde Normal history (especially Nov 4-6, before our
  Auctionator backfill starts) as a second backfill source and cross-check our prices.
- thewowdb.com (TheWoWDB Companion shares realm prices), Grimlight Auctions (publishes shared scans): same question.
- Warcraft Logs for Forever (after Dec 9): consumable usage per boss and per spec, the best demand signal for raid
  consumables. Needs an API client (free key) and a script.
- Wowhead Forever database pages for new materials (names, sources, drop rates) when the client resolver hasn't
  run yet.
- Wowhead "Economy Weekly Wrap-up" archive (2019-2021) for Classic and Season of Mastery price reports by phase.
- Season of Mastery economy (2021-22): no data found yet.
- Past Winter Veil and Darkmoon Faire price paths from any surviving NexusHub/wowauctions charts.
- Realm population: Forever has no realm API; ruleset queue/population posts from Blizzard are the only signal.
