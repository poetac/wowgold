# Sources: mined, trusted how much, and what's left

## Mined and wired into the toolkit
| Source | What we take | How | Trust |
|---|---|---|---|
| Blizzard API (Forever namespaces) | hourly auction snapshots for every house, item and recipe data | `collect` workflow (needs the owner's client id/secret) | high |
| Auctionator (owner's addon) | daily min price and quantity for ~7,000 items since Nov 6; owner's posts | `wowgold auctionator import`; Mac sync uploads it every 6h | high for Horde Normal; coverage follows the owner's scans |
| wow-classic-items (npm, MIT, 2022) | names, classes, vendor prices, Classic recipes for 12k items | `wowgold metadata import-classic` | high for Classic items; Forever changed some recipes |
| Game client via the WowGold addon | names and classes of Forever's new items (ids 200000+); merchant prices on hover | `GetItemInfo` on the ids in `WowGoldData.want`, synced back | high (the merchant floor's first source) |
| Forever's client tables (wago.tools exports, product `wowf`) | per build: vendor sell/buy price, name, quality, class, levels, item set for 99.75% of AH commodities; profession cooldowns; items added before release | `python -m wowgold.wago sync` (one small call per check, tables once per new build; robots.txt allows `/api/` and `/db2/*/csv` only) | high (the merchant floor's second source; hotfixed prices arrive 2-3 days late) |
| News feeds: Wowhead Forever, Warcraft Tavern Forever, Blizzard Watch and Massively OP Forever tags, the Forever hotfix thread and blue tracker RSS, API discussion | new posts that touch the economy, with the economy lines of hotfix posts as evidence | `find_news` in every research update (`state/news_feeds.json` keeps each feed's status; empty feeds are reported) | prompts only |

## Read once this session (2026-11-27), facts in launches.md / forever.md
- Blizzard: Forever hotfix posts (Nov 10-16), AQ war effort posts (2020), Classic phase posts, Hardcore 1.14.4 notes.
- News sites quoting Blizzard: Wowhead, Icy Veins, Warcraft Tavern, Blizzard Watch, PC Gamer, Massively OP,
  Dot Esports, Ten Ton Hammer, games.gg, esports.gg.
- timesaver.gg week-1 commodity medians (AH Ledger data, 16 US/EU markets, Nov 7).
- timesaver.gg Forever profession cooldowns and gold per day (Nov 12; Wowhead Forever data + AH Ledger scans):
  https://timesaver.gg/blog/wow-forever-profession-cooldowns-gold. The cooldowns are now confirmed from the primary
  source (Forever's SpellCooldowns table, build 71139); cite that. timesaver.gg also sells gold and boosting, so it
  is no data source for us.
- almarsguides.com Classic phase-by-phase AH guides; bittsguides.com Naxxramas frost resistance and Frozen Runes.
- Blizzard forum threads (single-realm price reports, 2019-2025).
- MmoGah's gold price history (order data for the price of gold by version; scarcity signal only).

## Read 2026-11-29 (weekly research session), facts in forever.md
- Blizzard: the Oct 1 post on botting and gold buying (forum thread 2368705); the living hotfix article
  (news.blizzard.com 24315281) returned only its title to the fetcher, so its Nov 25 text was read in Wowhead's blue
  tracker copy. The forum thread's /t/2403040/5 URL shows a single post (Nov 9), not the newest ones.
- News sites: Wowhead (blue tracker), Warcraft Tavern (raid guide, Hardcore and gold-buying articles), Icy Veins,
  Gfinity, Method, Playnews (a machine translation of a French article on the podcast), PC Games (German),
  space4games (a weekly roundup), Blizzard Watch, warcraft.wiki.gg (only its first part was read). Massively OP's
  Nov 24 article failed to load.
- Outside market studies, read for comparison only (never imported; their data come from Blizzard's API or their own
  scans, licences not checked): wowauctions.net's Nov 22 Blackmaw Hold study (hourly scans of four US and EU PvP
  houses, price = mean of the cheapest 30%, methods stated: medium trust for direction); wowfah.com's live report
  (36 houses, a snapshot; credit and date wanted when quoted); forever-economy.com (four houses, region not named:
  low).
- Gold sellers: ConquestCapped's auction house guide (Nov 16) was read for its rules summary only; it sells gold, so
  nothing from it is a source on its own. MmoGah's price history page failed to load: the seller index was not
  updated this week.

## Leads not yet followed
- ahledger.com (checked 2026-11-28 with the owner's OK): player-scan prices for 22 of 40 Forever markets incl.
  Normal Horde US; public API at api.ahledger.com (no key: 30 req/min, 24h/7d history; free key: 300/min, 30d;
  90d and bulk exports only with a paid licence); open CSVs for population by class/race/level and faction balance
  (summed from Blizzard guild rosters); weekly market reports (RSS, Tuesdays).
  **Terms (apply from 2026-12-10): free for personal use and community tools with a "Prices from AHledger" credit,
  but no keeping responses past their cache time, and archives, datasets or models built from the data need a paid
  Data licence.** Our data branch is a public archive and our forecasts are models, so we do not import or store
  AH Ledger data. Allowed: the owner reading the site/addon himself, linking to it, and quoting a few credited
  figures in docs. Lead it gave us: Blizzard's API exposes guild rosters for Forever, so we can compute our own
  level distribution (the leveling wave) once the API secrets exist.
- thewowdb.com (TheWoWDB Companion shares realm prices), Grimlight Auctions (publishes shared scans): same question.
- Warcraft Logs for Forever (after Dec 9): consumable usage per boss and per spec, the best demand signal for raid
  consumables. Needs an API client (free key) and a script.
- Black Market prices on live servers: a Nov 22 outside study gives 45g for Black Lotus and Arcane Crystal, the
  beta reports 50g. A Blizzard post or an in-game look (the owner, once he flies to Powderfuse Port) would settle
  the cap in config/universe.yaml.
- Wowhead Forever database pages for new materials (names, sources, drop rates) when the client resolver hasn't
  run yet.
- Wowhead "Economy Weekly Wrap-up" archive (2019-2021) for Classic and Season of Mastery price reports by phase.
- Season of Mastery economy (2021-22): no data found yet.
- Past Winter Veil and Darkmoon Faire price paths from any surviving NexusHub/wowauctions charts.
- Population and demand (checked Nov 28): Forever has no realm API, but Raider.IO's Forever population page (median
  character level 22, 2.7% at 60 on Nov 24; behind a bot check: read by hand), ironforge.pro's Forever population
  (raiders seen in logs, after Dec 9), wowcensus.io's /who census, and Blizzard's own guild rosters through the
  Profile API now exist. A roster census would be ours to build (aggregates only; Blizzard's API terms §2.18 want
  data refreshed or deleted within 30 days): the owner decides first (docs/DATA.md "Sources").
- Forever AH (forever-ah.com, free API): Horde Normal daily history back to Nov 13, before our API collection began.
  Blizzard-derived with no licence: a one-time backfill only with the operator's written OK.
- wowcensus.io: completed sales from players' Journalator/TSM logs (true sale prices and time to sell, which could
  calibrate our sales estimates). No terms published: ask first.
- Warcraft Logs for Forever: unverified (the `probe` workflow checks for Forever zones with a free WCL key).
- Avoid: Reddit (RSS ended Nov 13, API closing), gold and boost sellers and their "trackers" (EULA 1.C.3),
  automated Wowhead or Blizzard HTML scraping (Wowhead blocks AI crawlers; Blizzard API terms §2.16), wago.tools'
  HTML pages (robots.txt), and any datamining tool on the owner's Mac (EULA 1.C.6).
- Added Dec 6, 2026: Blizzard forum "Class Tuning Incoming - December 4, 7" (https://us.forums.blizzard.com/en/wow/t/2438971;
  read through timesaver.gg's summary, https://timesaver.gg/blog/wow-forever-class-tuning): class changes only.
  Hardcore date: kami-labs.fr's tracker (https://kami-labs.fr/en/wow-forever/mode-hardcore-wow-forever-date/) found
  no announcement as of Dec 1. Both are references for dates, not data.
- Added Dec 13, 2026: Blizzard forum "Adjustments to Consumables are Now Live - December 11"
  (https://us.forums.blizzard.com/en/wow/t/2447585) gives each recipe's old and new reagents, which the hotfix list
  (https://news.blizzard.com/en-us/article/24315281/wow-forever-hotfixes-december-11-2026) only summarises; read both.
  Raid tuning: Warcraft Tavern's hotfix write-ups and its Aggrend interview (Dec 10), Icy Veins on Onyxia (Dec 9),
  PC Gamer and Massively OP (Dec 11). Item durations for Forever-only consumables: warcraft.wiki.gg. References, not data.
- Added Dec 14, 2026 (phase-unlock review, research/history/phase-unlocks.md): Icy Veins on the 17-week / "at least
  four months" cadence (Oct 29); Warcraft Tavern on the pirate raid teaser and "no other content between updates"
  (Dec 3) and the raid gear buff (Dec 12); Method on no test realm and hidden item stats (Sep 17); the hotfix thread
  (last entry Dec 11); Warcraft Tavern's Classic and Anniversary phase dates; PC Gamer (Dire Maul notice, Oct 2019);
  Blizzard Watch (BWL date, Jan 10, 2020); almarsguides phase 4; bittsguides on Frozen Runes; a Classic Naxx forum
  thread (Dec 16, 2020, flask and herb prices); Dot Esports on SoD phase 3 costs (Apr 14, 2024); MmoGah's phase 6 flip
  guide (seller: crowd expectation only). References, not data. Opened with nothing usable for phase prices: Wowhead's
  economy wrap-ups of Dec 29, 2019 and Mar 24, 2024, Icy Veins on Anniversary raid costs (Aug 17, 2025; its chart is
  an image).
- Added Dec 15, 2026 (weekly research): the data branch's own client-table history (`static/vendor_changes.jsonl`)
  and his client's merchant prices (`static/vendor_sell_client.json`) explained an unannounced shock that no post
  named: check them first when a group of goods falls with steady listings. Warcraft Tavern's Dec 7 and Dec 8 hotfix
  summaries; Wowhead's and ForeverDB's Winter Veil pages (dates from the client calendar, build 71346 extract of
  Dec 13 still Dec 15 06:00 realm time; not yet live on Wowhead's page of Dec 13); MMO-Champion and fan sites on the
  Dec 15 class tuning (announced Dec 12, already filed). The forum hotfix thread's newest readable entry from this
  session was Dec 10's (the Dec 14 entry was read by the patch watch). References, not data.
- Added Dec 20, 2026 (weekly research): Blizzard's Hardcore date post (news.blizzard.com/en-us/article/24319210) and
  the WoW Weekly of Dec 18 (worldofwarcraft.blizzard.com/en-us/news/24319213); Warcraft Tavern, Blizzard Watch and
  Massively OP on the same date (Dec 16-17); PC Gamer on the Dec 16 raid post (consumables on the January podcast).
  Warcraft Tavern's Forever news page had nothing newer than Dec 12 on Dec 20. References, not data.
- Added Dec 27, 2026 (weekly research): Wowhead Forever news "Arcanum of Rapidity Enchant Buffed for Casters"
  (wowhead.com/forever/news/...-384328, about Dec 23); the Forever tooltip of spell 22840 (nether.wowhead.com, read Dec
  27); wowhandbook.com's Dec 22-23 hotfix list and gaminghq.eu (Dec 26), fan sites with no primary source; Half-Baked
  Warcraft on crowded high-level layers (Dec 26). Blizzard's hotfix article still ended Dec 18 on Dec 27. References,
  not data.
