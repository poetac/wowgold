# Goblin Ledger (wowgold)

Auction house intelligence for **World of Warcraft: Forever**, built for one player on Horde / Normal / US and
meant to compound an edge over years: every price, forecast, bet and decision is kept, scored and learned from.
Dashboard: https://poetac.github.io/wowgold/

## What you get
- **A 10-minute daily plan** that leads with your leveling pace (level against 60, levels a day, the date at that
  pace) and a weekly gold scoreboard, then what to sell, what to buy with a small play-money budget (never gold
  reserved for a goal), what to farm with your gathering professions, what's worth more crafted, and alerts with a
  suggested action.
  On a phone-friendly dashboard, in Discord (Nixxle, the bot), and in game (`/gl`).
- **Farming that fits your character**: per gathering profession, the most valuable things you can actually reach
  at your skill and level (synced by the addon), whether to sell now or hold for an event, what's worth more
  cooked or crafted, and what another 50 skill points would open up.
- **Wager cards** with calibrated odds (chance it fills, chance it hits, what you could lose), sized from a small
  War Chest (paused since Dec 15, 2026 until the owner reopens it); every card is paper-traded, so the track record keeps itself honest.
- **The Gurubashi Arena**: hundreds of strategies trade imaginary gold on the real auction houses, each against
  twins that pick look-alike items at random; only those that beat luck in a forward test are offered for hire.
- **Forecasts** from an event calendar (raid unlocks, holidays, Hardcore, 2027 updates) and priors measured from
  every past WoW launch (`research/history/`), checked against Forever's own data after each event.
- **Research updates**: each week the toolkit (and a scheduled Claude session) proposes changes to its own
  assumptions with evidence; you accept or ignore each one from Discord, the game, or a GitHub issue.
- **An in-game addon that works with Auctionator** instead of copying it: your buy list becomes an Auctionator
  shopping list with max prices, clicks search through Auctionator, tooltips add forecasts and your targets. The
  addon never acts on its own: every game action is one click of yours. Searches and purchases happen in
  Auctionator's windows; its one action is a "Sell flips" button at a merchant that sells only what you bought
  as merchant flips.

## Where the data comes from
| Source | Used for |
|---|---|
| Blizzard's Forever API (hourly snapshots of every auction house) | prices, order book, sales estimates, item and recipe data |
| Your own Auctionator scans (imported from its saved file) | price history before the API runs, and your posting history |
| The Goblin Ledger addon (folder `WowGold`) on your characters | holdings, gold, bag space, sales, purchases, cooldowns, professions; Forever's vendor prices and new item names |
| Forever's client tables, via [wago.tools](https://wago.tools) | vendor prices by build, item names, the in-game holiday calendar |
| [wow-classic-items](https://github.com/Nakroma/wow-classic-items) (MIT) | names, classes, vendor prices and Classic recipes (a fallback) |
| Blizzard posts and game news | the research loop's news watcher and the history files |

AH Ledger and other shared price sites are not used: their terms don't allow keeping their data in a public
archive or building models from it. Blizzard's API data is kept as raw rows for 30 days; what's computed from it
(daily summaries, forecasts and their scores, the paper record) is kept for good (docs/DATA.md).

## Use it for your own auction house
1. Fork the repo. Your fork is public, and so is what the sync uploads (gold, inventory, auction activity): make the
   fork private if you'd rather keep that to yourself.
2. In `config/settings.yaml`, set `game.houses.primary` to your house (ids in `docs/API_NOTES.md`; Horde Normal is
   114, Alliance Normal 111) and `owner.professions` to yours (optionally `owner.reach` until the addon syncs).
3. Follow `docs/SETUP.md`: a Blizzard API client (two repository secrets), GitHub Pages, optionally a Discord
   webhook and the sync (`mac/` on a Mac, `windows/` on a PC). Everything runs in GitHub Actions; nothing needs a server.
4. Copy `addon/WowGold` into `_forever_/Interface/AddOns/`. Auctionator is optional but recommended.

## For whoever works on it next
Start with [CLAUDE.md](CLAUDE.md), then [docs/STATUS.md](docs/STATUS.md) (where things stand) and
[docs/DECISIONS.md](docs/DECISIONS.md) (why). [docs/DEVELOPING.md](docs/DEVELOPING.md) sets up a working copy on a
Mac, Windows or WSL and describes the workflow: a branch and a pull request for every change, squash-merged when CI
is green. `pytest -q` must stay green; the test suite runs the addon inside a mocked WoW client and the whole
pipeline on simulated and backfill-only data.

Everything here is public on purpose, including the bets. No gold buying, no botting, nothing against Blizzard's
terms.
