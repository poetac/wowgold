**Good morning! Here's what happened on Goblin Ledger overnight (Nov 28)**

**Your two wagers**
- **Small Eggs ×80** (you paid 1s 85c each): hold them for Winter Veil. Forever's own client calendar has it running Dec 15 to Jan 2, and eggs peak on days 2-3. The scout card gives 83% for 4s 50c by Dec 23. Eggs dipped to 1s 50c tonight, which is noise for a three-week bet.
- **Thorium Shells ×500** (you paid 46c each): bad news, and partly our fault. The event card your purchase linked to had a bug: it read a 12-hour-old forecast level as today's price and promised far too much. That's fixed. Listings more than doubled since mid-November and shells are at 30c now. Today's forecast only reaches about 35c by Dec 8, and new raid ammo arrives Dec 9. My suggestion: post them at the lowest listing on Mon Dec 7 in the evening rather than hold for the old 1s 23c target. Expect to lose about 60-90s.

**Decide when you have a minute** (Discord `report`, in game `/gl` → Scout, or GitHub issue #9): 18 findings. A second agent re-checked every web finding, and claims it couldn't verify carry lower confidence.
- The big ones:
  - **#04** raid demand: a smaller, later bump (+22% peaking Dec 10, not +35% on Dec 8). Raid consumables are still falling 11 days out.
  - **#11** Winter Veil dates.
  - **#13** sell to a merchant below 1.3× his price.
  - **#14** Frilled Lichen drops only up to character level 25. Your farm plan still counts it.
  - **#15** the Faire rule fix (only May's date moves).
- I'd ignore **#03** (a raid tag on Mithril Ore). It's the same trade-off you declined for leveling materials.
- Two changes need a clear yes from you, because they rewrite git history:
  1. **Weekly history squash** (branch `weekly-squash`). It keeps raw rows to about 30 days in git history too, with derived-only backups. Say "yes squash" and I'll merge it.
  2. **Scrub your WoW account folder names** from old commits on main and the data branch. Those names also reverse the old account alias. This needs a history rewrite and a force-push. Say "yes scrub".

**Quick wins**
- Train Expert Herbalism (50s): you're capped at 150.
- Auctionator: your settings say 24 h, but your auctions ran 8 h. Check which duration button is selected; a 24 h deposit is 3× an 8 h one. Sell lines now say how long to list and what the deposit is.
- Vendor the soulbound gear you don't wear, about 2g 80s (check each tooltip first).
- Walk-fishing: Steamwheedle Port in Tanaris with a Bright Bauble earns about 2-3× Booty Bay per hour. It's your biggest lever. Riding is about 60-80 days away at 10 minutes a day, and late December at 30.
- Bank alt today: keep it at level 25 or lower if you might farm Frilled Lichen with it (35s each).
- Type `/reload` once in game to load the new addon code: bag space, the exact change on each scout finding, sell durations.

**What changed overnight**
- **Fixed:**
  - The plan told you to sell your egg wager at a loss.
  - Each purchase was counted twice. War Chest exposure is 3g 78s, not 7g 56s.
  - Forecasts were read as prices.
  - Wager cards suggested buying herbs you pick yourself.
  - Paper trades were booked at the limit price instead of the listing they'd take.
- Each item now shows one wager card. Odds are calibrated on 32,000 replayed cases, and odds past 5 days say "untested".
- Arena v2 runs on API prices across 7 houses, and every strategy is judged against random twins. It opens around Dec 5.
- **Security:**
  - The Mac sync's check on the downloaded addon file could be fooled by code hidden in a comment line. It's fixed and installed on your Mac.
  - Research findings can no longer touch your mount and play-money rules.
  - Discord decisions no longer record your Discord user id.
- Raw API data is kept on a rolling 30 days, as you chose. Everything derived from it is kept, plus a new weekly hour-by-hour profile.
- GitHub's scheduler still hasn't fired once. Your Mac drives the runs while it's awake. For collection while it sleeps, docs/RUNBOOK.md (Scheduling) has a 5-minute cron-job.org setup that uses a token limited to running workflows.
