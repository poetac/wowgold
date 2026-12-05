# Roadmap

Ordered by expected value for where he is: leveling 39 to 60 (first raid week Tue Jan 12), riding at 40, and gold
work only where it beats what normal play pays an hour (owner, Dec 4). Move an item to STATUS.md's log when started.
Refreshed Dec 5, 2026: the items done since Nov 28 are struck below or gone (the Auctionator import, the first real
run checks, craft plans from synced recipes).

## Now (the next sprint picks from these)
1. ~~**The scheduled studies run again, and say when they don't.**~~ Picked Dec 5 and done (STATUS). Nothing from the daily study has landed since
   Nov 30 (STATUS "Where things stand"); the raid unlock study (Dec 16) and the lifecycle scorings (Jan-Mar) carry
   the same "push to main" instruction. Fire one run by hand and read why it fails; move every prompt to a branch
   and a pull request (merged when CI is green); add a health line that tells him when a scheduled study has not
   landed for 36 hours. The private lab's board (last day scored: Nov 29) and the frozen posting rule's clean test
   (Nov 30) come back with it.
2. **Leveling pace and raid readiness from his own log.** XP an hour and gold an hour from the addon's log (needs
   the addon update), the date he reaches 60 from his real pace, and a raid-readiness list (the Drakefire Amulet
   chain's steps done while leveling, The Watchers' standing for the Barrow Deeps, Holy gear for the first raid
   week). On the dashboard and in one Nixxle line a day, nothing more while he levels.
3. **Riding at 40: the shortest honest way to 90g.** What in his bags and bank sells, what to vendor, which
   gathered herbs and skins are worth carrying to the auction house on a trip he already makes, each against his
   questing gold an hour. One list, one trip. (Dec 5: the plan's town trip carries every line from 3s up and is
   suggested once it clears the 50s floor.)
4. **The first raid week's shopping list, bought when it is cheap.** Raid consumables and the few pre-raid pieces a
   Holy priest needs, priced by forecast v2 from the raids' opening (Dec 9) to Jan 12, with the best week to buy
   each (the raid study of Dec 16 measures the spike and its decay first).

## Next (ready to build, after the above)
- **Level distribution from Blizzard guild rosters**: daily counts of characters by level band would measure the
  leveling wave directly (research/history/patterns.md 1-2) instead of inferring it from prices.
- **Calibrate the sales count by price band** against API sales: the backfill's 30% of listings likely overstates
  expensive items, which inflates craft profit per day.
- **Weekly cycle learning:** hour-of-week profiles per tag once 14+ days exist, to time buys and sells within his
  ten minutes at the house.
- **Professions at 60** from realized margins (Alchemy vs Engineering vs keeping Skinning) once sales are measured.
- **Windows-only test failures** (about 19: `fork`, `\` paths, cp1252 reads) so the suite is green on the PC too.
  Dec 5: every text file, gzip text stream and subprocess pipe names UTF-8 (426 places), CI fails any that doesn't
  (`PYTHONWARNDEFAULTENCODING`), and the lab's trials run one house after another where there is no fork. Left:
  `\` paths, counted again on the PC.

## Later
- Market index decomposition (inflation vs item-specific moves); real (inflation-adjusted) price charts.
- Ban-wave detector (simultaneous supply drops across bot-heavy items) → `ban_wave` events automatically.
- Hardcore launch study (houses 112/115/118): a fresh economy from day 0 is the best analog for future launches.
- Cross-ruleset leads/lags (PvP vs Normal) as a forecasting feature.
- Challenger model (gradient boosting on calendar/tag/history features) scored against the prior model.
- Addon: shopping queue at the AH (one click per plan item), post-price suggestions in the sell frame.
- Generalize for other players (any house/faction), only if the owner wants it public-facing.
- Black Market auction tracking (no API; would need addon scans of Madam Swyndle).

## Done
- Auctionator price history import (Nov 28), the first real-data checks (Nov 27-29), craft plans from synced
  recipes and cooldowns (Nov 28), forecast v2 (Dec 2), the Dec 9 event study is scheduled (Dec 16).
