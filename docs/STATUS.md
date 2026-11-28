# Status (handoff)

_Last updated: 2026-11-27 by the build session._

## Live
- Repo `poetac/wowgold`: pipeline, research loop, addon, Mac sync, dashboard; CI green; tests: `pytest -q` (15 pass,
  including the addon in a mocked WoW API and an end-to-end run on a simulated market).
- `collect` workflow runs every 20 minutes. The `data` branch exists. Until the Blizzard secrets exist it runs in
  analyze-only mode (nothing to analyze yet).
- Addon installed on the owner's Mac: `/Applications/World of Warcraft/_forever_/Interface/AddOns/WowGold/`.
  Sync package: `_forever_/WowGoldSync/` (script, config, plist with WatchPaths for accounts `ACCOUNT_ONE` and `ACCOUNT_TWO`,
  `install-agent.sh`).

## Waiting on the owner (one-time setup, docs/SETUP.md)
- [ ] Secrets `BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET` (collection starts the moment they exist)
- [ ] Secret `DISCORD_WEBHOOK_URL`
- [ ] Settings → Pages → Source: GitHub Actions (the API path to enable it is blocked from Claude sessions)
- [ ] Fine-grained token in Keychain + run `bash "/Applications/World of Warcraft/_forever_/WowGoldSync/install-agent.sh"`
- [ ] In game: make sure WowGold is enabled, `/reload` once

Check from a session: `curl -s -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/repos/poetac/wowgold/actions/secrets`
(lists names only).

## Unverified assumptions (check on the first real data)
- Item-auction payload uses `buyout` (+`quantity`); commodities use `unit_price`. `parse_auctions` handles both.
- `time_left` enum strings are retail's (SHORT/MEDIUM/LONG/VERY_LONG).
- Recipe crawl (`profession → skill-tier → recipe`) returns Forever recipes with reagents.
- Curated names: Forever-new names (Natural flasks, some elixirs) may differ; the research update lists misses.
- Addon in the real client: event names (`COMMODITY_PURCHASE_SUCCEEDED`, `OWNED_AUCTIONS_UPDATED`,
  `AUCTION_HOUSE_AUCTION_CREATED`), `C_TradeSkillUI` recipe cooldowns, bank container ids (we scan -4..20),
  `GetRealmName()` (Auctionator's realm key is "PvE Horde", so it probably returns "PvE").
- US weekly reset Tuesday 15:00 UTC; raid unlock hour on Dec 9.

## Next steps (in order)
1. After secrets: watch the first `collect` runs (Actions; `state/health.json`); fix anything the real payload breaks.
2. Import Auctionator history (docs/ROADMAP.md #1) for a pre-Dec 9 baseline.
3. Review the first research update with the owner (curated-name fixes, new movers).
4. Dec 16+: event study of the Dec 9 unlock → priors.

## Open questions for the owner
- His message on Nov 27 was cut off at "I do t…": ask what the rest was.
- Earlier chats mention "eels" banked for raid week: which fish (e.g. Lightning Eel, Stonescale Eel)? Add as a bet.
- Quantities of the Small Flame Sac / Firefin Snapper holds (the addon sync will show them).
