# Roadmap

Ordered by expected value. Move items to STATUS.md when started.

## Next (high value, ready to build)
0. **Level distribution from Blizzard guild rosters** (needs API secrets): AH Ledger builds its Forever population
   data from guild rosters, so the API exposes them. Daily counts of characters by level band would measure the
   leveling wave directly (research/history/patterns.md 1-2) instead of inferring it from prices.
1. ~~Import Auctionator's price history~~ Done 2026-11-28 (`wowgold auctionator import`, Mac sync every 6h).
2. **First real run checks** (once secrets exist): confirm item-auction field names (`buyout` vs `unit_price`), recipe
   crawl coverage, curated names that don't resolve (fix names in universe.yaml), sales estimates vs Auctionator.
   Calibrate the backfill sales estimate (now 30% of listings everywhere) by price band against API sales: it
   likely overstates expensive items, which inflates craft profit per day.
3. **Dec 9 event study** (automatic via research update ~Dec 16+): measure run-up/peak/persistence per tag, accept
   into priors. Check fire-resistance and Natural-flask assumptions specifically.
4. **Weekly cycle learning:** fit hour-of-week profiles per tag once 14+ days exist; use them to time buys/sells
   within the 10-minute window (e.g., buy Monday morning, sell Tuesday evening).
5. **Craft plans for the owner's professions:** ~~use synced known recipes + cooldowns~~ (done 2026-11-28: reach,
   learned recipes, Forever cooldowns). Still to do: recommend professions at 60 from realized margins (Alchemy vs
   Engineering vs keeping Skinning) once sales are measured rather than estimated.

## Later
- Market index decomposition (inflation vs item-specific moves); real (inflation-adjusted) price charts.
- Ban-wave detector (simultaneous supply drops across bot-heavy items) → `ban_wave` events automatically.
- Hardcore launch study (houses 112/115/118): a fresh economy from day 0 is the best analog for future launches.
- Cross-ruleset leads/lags (PvP vs Normal) as a forecasting feature.
- Challenger model (gradient boosting on calendar/tag/history features) scored against the prior model.
- Addon: shopping queue at the AH (one click per plan item), post-price suggestions in the sell frame.
- Generalize for other players (any house/faction), only if the owner wants it public-facing.
- Black Market auction tracking (no API; would need addon scans of Madam Swyndle).
