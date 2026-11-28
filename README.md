# wowgold

Auction house intelligence for **World of Warcraft: Forever**, built for one player on Horde / Normal / US and
meant to compound an edge over years: every price, forecast, bet and decision is kept, scored and learned from.

## What you get
- **A 10-minute daily plan**: what to sell, what to buy with a small play-money budget (never the mount fund),
  what to farm with your gathering professions, what's worth more crafted, and alerts with a suggested action.
  On a phone-friendly dashboard, in Discord, and in game (`/wg`).
- **Farming that fits your character**: per gathering profession, the most valuable things you can actually reach
  at your skill and level (synced by the addon), whether to sell now or hold for an event, what's worth more
  cooked or crafted, and what another 50 skill points would open up.
- **Best bets and wild bets**, ranked by expected return and confidence, each paper-traded so the track record
  keeps itself honest.
- **Forecasts** from an event calendar (raid unlocks, holidays, Hardcore, 2027 updates) and priors measured from
  every past WoW launch (`research/history/`), checked against Forever's own data after each event.
- **Research updates**: each week the toolkit (and a scheduled Claude session) proposes changes to its own
  assumptions with evidence; you tick the ones you accept in a GitHub issue.
- **An in-game addon that works with Auctionator** instead of copying it: your buy list becomes an Auctionator
  shopping list with max prices, clicks search through Auctionator, tooltips add forecasts and your targets. The
  addon only reads and logs: it never posts, buys, cancels or clicks anything.

## Where the data comes from
| Source | Used for |
|---|---|
| Blizzard's Forever API (hourly snapshots of every auction house) | prices, order book, sales estimates, item and recipe data |
| Your own Auctionator scans (imported from its saved file) | price history before the API runs, and your posting history |
| The WowGold addon on your characters | holdings, gold, sales, purchases, cooldowns; names of Forever's new items |
| [wow-classic-items](https://github.com/Nakroma/wow-classic-items) (MIT) | names, classes, vendor prices and Classic recipes |
| Blizzard posts and game news | the research loop's news watcher and the history files |

AH Ledger and other shared price sites are not used: their terms don't allow keeping their data in a public
archive or building models from it.

## Use it for your own auction house
1. Fork the repo. Your fork is public, and so is what the sync uploads (gold, inventory, auction activity): make the
   fork private if you'd rather keep that to yourself.
2. In `config/settings.yaml`, set `game.houses.primary` to your house (ids in `docs/API_NOTES.md`; Horde Normal is
   114, Alliance Normal 111) and `owner.professions` to yours (optionally `owner.reach` until the addon syncs).
3. Follow `docs/SETUP.md`: a Blizzard API client (two repository secrets), GitHub Pages, optionally a Discord
   webhook and the Mac sync. Everything runs in GitHub Actions; nothing needs a server.
4. Copy `addon/WowGold` into `_forever_/Interface/AddOns/`. Auctionator is optional but recommended.

## For whoever works on it next
Start with [CLAUDE.md](CLAUDE.md), then [docs/STATUS.md](docs/STATUS.md) (where things stand) and
[docs/DECISIONS.md](docs/DECISIONS.md) (why). `pip install -e ".[dev]"` and `pytest -q` must stay green; the test
suite runs the addon inside a mocked WoW client and the whole pipeline on simulated and backfill-only data.

Everything here is public on purpose, including the bets. No gold buying, no botting, nothing against Blizzard's
terms.
