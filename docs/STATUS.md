# Status (handoff)

_Last updated: 2026-11-28 (UTC) by the Auctionator + history session._

## Live
- Repo `poetac/wowgold`: pipeline, research loop, addon, Mac sync, dashboard; CI green; `pytest -q` (22 pass,
  including the addon in a mocked WoW API with a mocked Auctionator, and an end-to-end run on a simulated market).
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
- History knowledge base: `research/history/` (every launch since 2004, patterns, Forever facts, sources, analogs).
- Research update `research/updates/20261128-0042.yaml` waits for the owner (10 findings; see below).

## Waiting on the owner
- [ ] Decide research update 20261128-0042 (GitHub issue labelled research-update, or in a session).
- [ ] Secrets `BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET`; secret `DISCORD_WEBHOOK_URL`.
- [ ] Settings → Pages → Source: GitHub Actions (deploy fails until then; everything else runs).
- [ ] Fine-grained token in Keychain + `bash "/Applications/World of Warcraft/_forever_/WowGoldSync/install-agent.sh"`.
- [ ] In game: `/reload`; visit the AH once (creates the Auctionator list); stay logged in ~1 minute so the item
      name lookup finishes; log out to save.
- [ ] ahledger.com: approved; its home page was read. Tap Allow (or paste the links) for `/developers`, `/data`
      and `/terms` so a session can check the API and reuse terms before importing anything.

## Unverified assumptions
- Auctionator API calls used: GetAuctionPriceByItemID, GetAuctionAgeByItemID, ConvertToSearchString,
  CreateShoppingList, MultiSearchExact (read from the installed Auctionator 354 source; only the first and
  MultiSearch are in its "stable" README list).
- Auctionator day boundary: `SCAN_DAY_0` from its Constants (we assume 2020-01-01; 2522 = Nov 27 matched).
- `GetItemInfo` returns classID/subclassID/bindType as positions 12-14 on the Forever client (modern API).
- Release asset upload from the Mac (uploads.github.com) works with the fine-grained token's Contents: write.
- API payload details from the previous session (buyout vs unit_price, time_left enums, recipe crawl).

## Next steps (in order)
1. When the owner decides the research update: `wowgold research apply ...` (or the issue close does it).
2. After the first Mac sync: check `static/items.jsonl` gained `source: client` rows; rerun the research update
   (curated Forever names resolve, `find_unresolved` turns back on once fewer than 25 market items are unnamed).
3. After secrets: watch the first `collect` runs; compare API "mkt" with Auctionator mins on overlapping days
   (the backfill rescales itself per item once days overlap).
4. Dec 9-16: event study of the unlock; compare with `research/history/analogs.yaml`.
5. Leads in `research/history/sources.md` (AH Ledger export, Warcraft Logs consumable usage after Dec 9).

## Scheduled Claude sessions (created 2026-11-28)
- **wowgold weekly research**: Sundays 12:38 Phoenix. Web research + data findings + event studies for events 5+
  days old, validated in a scratch copy, one research-update issue, short summary to the owner. The Actions
  `research` workflow moved to Monday as a fallback and skips itself when a session update from the last 3 days exists.
- **wowgold raid unlock study**: once, Dec 16, 2026 13:10 Phoenix: the Dec 9 unlock event study.

## Open questions for the owner
- None open. The owner has made no bets yet (tabula rasa, Nov 28): `ledger/bets.yaml` is empty; suggestions are
  paper-traded automatically. The Nov 27 cut-off message is to be ignored (owner's request).
