# Status (handoff)

_Last updated: 2026-11-28 05:45 UTC by the betters-lab session (Arena, wager cards, merchant floor, Discord, addon)._

## Live (Goblin Ledger)
- **Data:** Blizzard API live for Horde Normal (114) and the other houses; hourly rows for tracked items, daily
  rollups for all. Auctionator backfill Nov 6-27 fills the history. Thin API items take current prices from the
  newest snapshot and history from the scans (the mismatch had produced absurd event bets).
- **Heartbeat:** GitHub has never fired a scheduled run on this repo (new repos get the lowest cron priority). The
  Mac sync (`WowGoldSync/wowgold-sync.sh`, installed) now sends `collect-tick` (full collection, ~15 min) and
  `nixxle-tick` while the Mac is awake; collect wakes Nixxle after every run. The installed launchd plist still
  runs every 900 s (the repo's plist says 300; re-running `install-agent.sh` applies it). Still 0 scheduled runs at
  05:21 UTC Nov 28; the collect and discord schedules were re-registered again (disable/enable) as a long shot.
- **Gurubashi Arena** (`src/wowgold/lab/`, docs/LAB.md, `config/lab.yaml`): 720 challengers in 13 families, 96
  murlocs, 8 hoards, 3 Trade Princes; steps once per completed market day inside `collect`; storage under
  `arena/` on the data branch; Arena page on the dashboard. Opened Nov 16 on the scans as a warm-up; when the first
  API day arrives (market day Nov 27, after 10:00 UTC Nov 28) the warm-up is archived to `arena/warmup/` and a fresh
  arena opens on API prices (scans and the API measure prices differently; mixing them faked a -23% day).
  Early read: hoards of herbs (+40%) and raid consumables (+38%) beat nearly every challenger; Windrider (trend) and
  Gatecrasher (breakout) families had the most challengers above the murloc line. First real verdict ("can it see
  the future?") at the end of season 2 (Nov 30); first Gladiators possible two weeks after a crowning.
- **Wager cards** (`wowgold.wagers`, `state/wagers.json`, Wagers page, Discord, addon): 2,000 simulated weeks per
  wager following the forecast with the merchant floor under it; chance it hits, any profit / doubles / halves,
  upside, bad week (1 in 10), expected gold, trust /100 with reasons. Event priors are believed only as much as
  their confidence (mixture with "the event does nothing"). Stakes split the 5g War Chest by edge x the source's
  training-dummy record (tryouts for new sources, 1g per wager, long shots <= 25%). Long shots aim at doubling.
- **Merchant floor:** `state/flips.json` from every snapshot (listings under a trusted vendor price; items whose
  vendor price the market contradicts go to `suspect`). Trust order: game client (addon) > Blizzard API > Classic
  dataset. Vendor prices re-read after each weekly reset; changes logged (`static/vendor_changes.jsonl`) and alerted.
  Forever changed many crafted items' vendor prices (Iron Grenade), so dataset floors are suspect.
- **Nixxle (Discord, `wowgold.discord_bot`, docs/DISCORD.md):** commands + ✅/❌ cards, decisions through the shared
  inbox (`inbox/decisions.jsonl`, `wowgold.inbox`). Working since 05:15 UTC Nov 28 (the owner finished the invite
  after the bot's own diagnosis said it was in no server). Posts cards only for staked, undecided wagers.
- **Addon 0.2.0 (installed):** Quest Log frame (`/gl`): quests, wager cards with Place/Skip, scout reports
  Accept/Ignore, Arena, Gladiator Hire/Pass; merchant flips at the AH from Auctionator's scan; tooltip merchant
  floor; records the client's vendor prices (`WowGoldDB.vendor` -> `static/vendor_sell_client.json`).
- Tests: 109 (`pytest -q`), ruff clean. Arena tests prove no look-ahead (day-by-day == whole history).

## Waiting on the owner
- [x] Invite Nixxle (done Nov 28 05:15 UTC). Try `!status`.
- [ ] Next login: `/gl`, hover items / visit a vendor (records true vendor prices), an Auctionator scan at the AH,
      then `/reload` or log out.
- [ ] Optional: run `install-agent.sh` once in Terminal so the heartbeat runs every 5 minutes instead of 15 (the
      plist copy in WowGoldSync already says 300 s).

## Next
- Scout wagers from the launch-history research (`config/scout_wagers.yaml`, mixture with the forecast).
- Bank alt / storage / third-character profession advice (research report).
- Watch the first API-day arena step after 10:00 UTC Nov 28 (warm-up archived, fresh arena on API prices).
- Swing bets compare API prices with scan-based ranges until items have 24 h of hourly history (Peacebloom looks
  "cheap" today for that reason; the card's 8% chance is honest about it).
- After 2 seasons: check selection skill; if elites don't beat the murlocs, widen families or features (hourly
  intraday features, cross-house prices), not the selection rules.

## Earlier (Nov 27-28)
- Repo `poetac/wowgold`: pipeline, research loop, addon, Mac sync, dashboard; CI green; `pytest -q` (53 pass:
  the addon in a mocked WoW API on Lua 5.1 like the game, with a mocked Auctionator; the pipeline's own generated
  addon file loaded in that mock; the Mac sync script with stand-ins for curl/Keychain; end-to-end runs on
  simulated and backfill data). CI also runs ruff (`ruff check src tests`), parses `site/app.js` and the Mac scripts.
- The 20-minute `collect` cron had not fired once by 01:55 UTC Nov 28 (only push-triggered runs, all green). A
  session follow-up at 04:54 UTC checks again and re-registers the schedule (disable/enable) if it still hasn't.
- `collect` no longer fails while GitHub Pages is off: it skips the deploy with a notice (it used to fail every
  20 minutes on the deploy step alone).
- `collect` runs every 20 minutes; without Blizzard secrets it analyzes only. It now has **real data**: the owner's
  Auctionator history for Horde Normal (Nov 6-27, ~7,000 items) is on the data branch under
  `backfill/auctionator/pve-horde/`, item names for ~12k Classic items under `static/` (open wow-classic-items
  dataset), vendor prices in `static/vendor_prices.json`. Bets, alerts and the addon plan run on that backfill
  until hourly API data exists (data_quality `backfill`, sales estimated as 30% of listings, lower confidence).
- Auctionator is the in-game workhorse: WowGold pushes today's buys into Auctionator's "WowGold buys" shopping list
  (max price and quantity) on every AH visit, plan rows search through Auctionator, tooltips compare Auctionator's
  scan with our market instead of repeating a price. `/wg list` rebuilds the list by hand.
- The addon asks the game client for names of Forever's new items (ids 200000+, the ones no dataset knows) listed in
  `WowGoldData.want`; the sync brings them back into `static/items.jsonl`.
- Installed on the owner's Mac (updated this session): addon files incl. a real `WowGold_Data.lua` built from the
  backfill, and the new `wowgold-sync.sh` (uploads Auctionator.lua to the `sync-auctionator` release every 6h).
- Farming advisor knows what the owner can reach: synced skill rank + character level per profession (settings
  `owner.reach` until the addon syncs). Farm, cook-or-sell and craft lists and craft bets leave out what he can't
  gather or make yet; until the sync, every row says what it needs ("Herbalism 300, level 60 zones"). The
  dashboard adds "Worth leveling toward" (best items/recipes within +50 skill). Junk fish (class Miscellaneous)
  are valued at the vendor price while sales are only estimated.
- One call per item: when a spike alert meets a "hold for the raid" farm row (Firebloom, Red Dragonscale on Nov 27),
  both say "sell about half now, hold the rest"; event bets skip items already 50%+ over their 7-day median.
- Cooldown crafts use Forever's cooldowns (Mooncloth 95 h, Arcanite 47 h, Salt Shaker 71 h, essence transmutes
  23 h): profit per day counts one craft per cooldown.
- Backfill view drops one-off partial scans (a day priced far above its neighbours: the scan missed the cheap
  listings) from the 7-day range, volatility and changes. It removed false "bottom of its range" swing bets and
  brought Icecap's daily volatility from 1.09 to 0.08 (its forecast band from 5s-41s to 10s-20s a week out).
- Market index now built from the Auctionator scans too (it was empty on backfill), from trade goods and
  consumables only (gear and recipes, troll listings included, are out) and moved by each scan's lowest price:
  Horde Normal commodities fell about 21% from Nov 11 to Nov 27; charted on the Market page. Forecasts still take
  market drift only from hourly API days; the next research update will offer `forecast.drift_from_backfill: true`
  (half the trend: about -2.9% a week now).
- Road to Mooncloth (owner's pick for the next build, Nov 28): `config/routes/tailoring.yaml` (Wowhead's Forever
  route to 250) priced every run by `wowgold.leveling` from the Mage's synced Tailoring skill; shown on the Crafting
  page with the payoff (Mooncloth 57g: about 143g of materials from skill 1 repaid in 3 crafts; 9 at 20g, 19 at
  10g). Written plan: `docs/plans/mooncloth.md`.
- History knowledge base: `research/history/` (every launch since 2004, patterns, Forever facts, sources, analogs).
- Research update 20261128-0042 (issue #1) decided Nov 28 in a session: 7 accepted (#01 endgame part, #03-#08),
  4 ignored (#01b leveling part, #02 Winter Veil confirm, #09/#10 2027 dates). Effects today: fire-resistance targets
  lower (Heart of Fire 1g 62s -> 1g 29s), Small Egg is a Winter Veil buy (flagged as unconfirmed for Forever),
  leveling herbs no longer forecast to fall. Declined tags are never re-proposed; ignored findings rest 14 days.

## Waiting on the owner
- [x] Decided research update 20261128-0042 (issue #1, Nov 28). Market drift from scans: "not yet" (owner).
- [ ] Secrets `BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET`; secret `DISCORD_WEBHOOK_URL`.
- [ ] Settings → Pages → Source: GitHub Actions (deploy fails until then; everything else runs).
- [ ] Fine-grained token in Keychain + `bash "/Applications/World of Warcraft/_forever_/WowGoldSync/install-agent.sh"`.
- [ ] In game: `/reload`; visit the AH once (creates the Auctionator list); stay logged in ~1 minute so the item
      name lookup finishes; log out to save.
- [x] ahledger.com checked: terms don't allow archiving or modelling its data, so nothing is imported (DECISIONS).

## Unverified assumptions
- Auctionator API calls used: GetAuctionPriceByItemID, GetAuctionAgeByItemID, ConvertToSearchString,
  CreateShoppingList, MultiSearchExact (read from the installed Auctionator 354 source; only the first and
  MultiSearch are in its "stable" README list).
- Auctionator day boundary: `SCAN_DAY_0` from its Constants (we assume 2020-01-01; 2522 = Nov 27 matched).
- `GetItemInfo` returns classID/subclassID/bindType as positions 12-14 on the Forever client (modern API).
- Release asset upload from the Mac (uploads.github.com) works with the fine-grained token's Contents: write.
- API payload details from the previous session (buyout vs unit_price, time_left enums, recipe crawl).
- Gathering requirements: Classic 1.12 herb skills (table); skinning skill from mob level (item level x 5);
  fishing skill = 5 x item level - 75 (lures); zones farmable up to 3-8 levels above the character.
- Sales from backfill = 30% of listings for every price band; probably too high for expensive items (flasks,
  Mooncloth): calibrate against API sales once hourly data exists (ROADMAP item 2).

## Next steps (in order)
1. Next research update (Sunday): it will propose the scan-based market drift again; the owner said "not yet" on Nov 28.
2. After the first Mac sync: check `static/items.jsonl` gained `source: client` rows; rerun the research update
   (curated Forever names resolve, `find_unresolved` turns back on once fewer than 25 market items are unnamed).
   Check `plan.json` farm `reach` shows the real skill ranks and the farm lists only reachable things.
3. After secrets: watch the first `collect` runs; compare API "mkt" with Auctionator mins on overlapping days
   (the backfill rescales itself per item once days overlap).
4. Dec 9-16: event study of the unlock; compare with `research/history/analogs.yaml`.
5. Leads in `research/history/sources.md` (Warcraft Logs consumable usage after Dec 9; guild-roster level counts
   once the API secrets exist).

## Session follow-ups (this conversation)
- 04:54 UTC Nov 28: has the collect cron fired? If not, disable/enable the workflow to re-register it.
- 06:30 UTC Nov 28: did tonight's four setup steps land (secrets, Pages, Discord, Mac sync)? Then the first-real-data
  checks (ROADMAP item 2) and a short report to the owner.

## Scheduled Claude sessions (created 2026-11-28)
- **wowgold weekly research**: Sundays 12:38 Phoenix. Web research + data findings + event studies for events 5+
  days old, validated in a scratch copy, one research-update issue, short summary to the owner. The Actions
  `research` workflow moved to Monday as a fallback and skips itself when a session update from the last 3 days exists.
- **wowgold raid unlock study**: once, Dec 16, 2026 13:10 Phoenix: the Dec 9 unlock event study.

## Open questions for the owner
- None open. The owner has made no bets yet (tabula rasa, Nov 28): `ledger/bets.yaml` is empty; suggestions are
  paper-traded automatically. The Nov 27 cut-off message is to be ignored (owner's request).
