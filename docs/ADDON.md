# Goblin Ledger in game (the addon)

The addon folder is still `WowGold` (the Mac sync and SavedVariables depend on the name); in the AddOns list it
shows as **Goblin Ledger**. It only reads and logs: it never posts, buys, cancels or clicks anything on the auction
house. Auctionator does the auction house work; Goblin Ledger adds what Auctionator doesn't know.

## Slash commands
| Command | What it does |
|---|---|
| `/gl` (also `/wg`, `/wowgold`, `/goblinledger`) | open or close the Quest Log on today's quests |
| `/gl wagers`, `/gl flips`, `/gl scout`, `/gl arena` | open the Quest Log on that page |
| `/gl list` | rebuild Auctionator's "Goblin Ledger buys" shopping list from today's quests |
| `/gl ah` | toggle opening the Quest Log when the auction house opens (on by default) |
| `/gl scan` | rescan bags and professions now |
| `/gl help` | the list above, in chat |

## The Quest Log
A parchment window with five pages. Hover a line for the details; click a line with the auction house open to
search the item in Auctionator.

- **Quests**: today's plan from the toolkit. The Alarm-o-Bot's alerts, what to sell, what to buy from the War Chest
  (also in the Auctionator list), what to hold, small wild wagers, gathering advice for your professions, and what's
  worth more crafted (the Workshop). The header shows how much of the War Chest is free and how far the mount fund is.
- **Wagers**: one card per wager the bookkeeper offers: buy at or under a price, sell at a target by a date, then the
  chance it hits, the gold you make if it does, the gold you lose in a bad case, the expected gold, and the risk.
  The tooltip has the reason, the merchant floor (the most you can lose per unit is down to it) and where the wager
  came from. **Place** means you'll make it with real gold, **Skip** means you won't. Every wager is tracked on the
  training dummy either way.
- **Merchant**: the merchant floor (below).
- **Scout report**: research findings waiting for your decision. **Accept** or **Ignore**, exactly like ticking
  the GitHub issue.
- **Arena**: the Gurubashi Arena's season, the murloc line (what the best 5% of the coin-flipping murlocs scored:
  anything below it is luck), the top challengers, and any **Gladiator** waiting to be hired. **Hire** accepts its
  scout report finding, so it gets a stake of your War Chest; **Pass** ignores it. A Gladiator with no buttons is
  waiting for the next scout report to ask you.

## The merchant floor
A merchant always pays an item's vendor price, so that is the lowest an item can really sell for.

- **The game client is the ground truth.** Forever changes some vendor prices (a weekly reset made selling Iron
  Grenades cost gold), so offline datasets go stale. Every item the addon sees (bags, bank, mail, your auctions,
  tooltips you hover, the toolkit's flip candidates, wagers and quests) has the price the client reports written to
  `WowGoldDB.vendor[itemID] = {p = copper, t = time, c = character}`; 0 means a merchant won't buy it. The table
  keeps the 5,000 most recently seen items. The toolkit merges it into `static/vendor_sell_client.json` on the data
  branch (`{"<id>": {"sell", "seen", "by"}}`, plus `"was"` when the price changed).
- **Flips.** When Auctionator's last scan saw an item listed at least 10% (and 2c) under what a merchant pays, buying it
  and selling it to a merchant is free gold. The Merchant page lists the toolkit's candidates (items the Blizzard API
  saw listed under the floor) and everything in your bags; bag items read "vendor your N, don't post them". A price
  only the toolkit knows (the client has never shown that item) is marked *not confirmed in game*: hover the item to
  confirm it. Old scans are greyed out. When the auction house opens, chat says how many confirmed flips there are.
- **Tooltips** get a "Merchant floor" line for items with a vendor price and an Auctionator price, in orange with
  "AH under the floor!" when it is.

You do every purchase and every sale yourself.

## How a decision reaches the toolkit
1. You click Place / Skip / Accept / Ignore / Hire / Pass. The addon writes
   `{uid, kind, target, action, at, by}` into `WowGoldDB.decisions` and says
   "Saved. /reload sends it now (or it goes when you log out)." **Undo** works for this session's clicks only
   (older ones were already sent).
2. A `/reload` or logout makes the client write SavedVariables; the Mac sync uploads `WowGold.lua` to the data
   branch within a minute or two and starts the pipeline.
3. `ledger.ingest_sync` turns each new decision into a line of `inbox/decisions.jsonl` (deduplicated by uid; the
   same inbox takes Discord decisions), and merges the vendor prices.
4. The inbox processor applies it (scout report findings through the usual research apply, wagers into the wager
   log). The next data file lists it under `done`, and the Quest Log shows it as decided.

## Data file contract (`WowGold_Data.lua`, written by `site.addon_data`)
Existing keys stay (`prices`, `forecasts`, `targets`, `inventory`, `plan`, `want`, `src`, `dataAsOf`). New:

| Key | Shape |
|---|---|
| `plan.wc` | War Chest `{b = budget, x = exposure, a = available}` (copper) |
| `plan.goal` | reserve goal `{n = name, g = gold (copper), pr = progress 0..1}` |
| `wagers` | `{id, k = kind, i = item, n = name, q = qty, e = entry max, c = cost, t = target, by = unix time, f = merchant floor, st = stop, ph = chance 0..1, up = upside, dn = bad case (<= 0), ev = expected, r = "low"/"medium"/"high", w = why, src = source}` |
| `scout` | pending findings `{id, t = title, s = summary}` |
| `arena` | `{season, murloc, top = {{n, d, f = fitness, r = return}}, glad = {{id = finding id or nil, n, d}}}` |
| `flips` | `{i = item, n = name, v = merchant price, b = buy under, u = units seen, p = profit}` (the client's price wins in game) |
| `done` | `{[target] = action or true}`: decisions the toolkit processed |
| `doneUids` | `{[uid] = true}`: lets the client forget its own processed decisions after a day |
