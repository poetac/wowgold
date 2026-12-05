# Status (handoff)

_Last updated: 2026-12-05 ~05:30 UTC (market alerts worth his time: #26, #27); 2026-12-04 ~02:30 UTC (open work merged, the workflow written down); 2026-12-02 ~01:30 UTC (friends' sightings and bug reports, a pull request); 2026-11-30 ~22:30 UTC (the first daily study session: two days of readings, the reset study's first reading; the lab's daily block could not run); ~19:40 UTC (the eggs sold an hour after he listed them; three decisions of his at midday; the plan's sell total, a false merchant alert and his own listings put right; two tests stated for Dec); ~15:20 UTC (the first day closed by the clock: a failure that stopped every run for 50 minutes, fixed; the first sales check; the jump study on two days; the heartbeat slowed while the laptop slept); ~00:30 UTC (the swarm: design, scorer, board, wave 1 launched); 2026-11-29 ~23:10 UTC (the reagent study, the research agenda and the daily study session; the
last six findings decided); ~22:00 UTC (the curated list sweep: 397 lines to 947, decided by the owner; the scouting
report rebuilt); ~20:20 UTC (the weekly research update, a scheduled session); ~11:30 UTC (a lost day
close repaired, the first cross-house study; ~08:30 UTC, the
chance a holder is shown; before that, 2026-11-28 ~23:40 UTC, the
owner's decisions on the reevaluation: docs/REVIEW-2026-11-28.md, read it first; it says where the project stands
and ends with what he decided). Before that: the overnight revamp session
(research, red team, Arena v2, calibration, the history scrub, the first data squash, resets); its morning
summary is `docs/notes/2026-11-28-overnight.md`._

## Dec 4-5 Phoenix: market alerts worth his time (#26, #27, merged)
- **The ask** (Dec 4): alerts like a Skinning Knife spike are noise; a project-wide standard that anything under X
  profit isn't alerted, X set against what questing pays; thumbs up/down on each alert. An analysis by five parallel
  agents (audit of every alert sent, gold-per-hour benchmark, feedback loop, level-first strategy, where a floor
  plugs in) is the owner's Claude Doc "Making market alerts worth acting on". Of 58 alerts Nov 20 - Dec 4, one was
  worth more than 1g (a 2.5g Runecloth flip): the worth was miscounted (tools and supplies as stock, spikes priced at
  listings nobody bought, supply moves with no gold, three bypasses).
- **Decided by the owner**: alert floor 1g, 10g at 60 (`alerts.floor_gold`); selling stock he holds into a spike 50s
  (`alerts.floor_held_gold`; 5g at 60 is the session's reading, half the floor). docs/DECISIONS.md, Dec 4 and 5.
- **#26**: honest worth (spike units capped by sales at the spike price; supply moves worth 0; supplies/tools and
  posted items not "held"; no bypasses) and the floor. **#27**: soulbound goods are not his to sell (Sage's Stave,
  worn, made a spike alert): the addon now counts soulbound units (`bags.bound`, `bank.bound`, client `isBound`);
  `ledger.holdings(sellable=True)` drops those, bind-on-pickup and quest items; bind-on-equip gear the addon hasn't
  read binding for is kept off alerts. Goods bought to resell (Craftsman's Writs) are not supplies: the owner called
  the Writ alert "a great alert".
- **For the owner**: update the addon in game (binding, and the income log of #16, which his installed copy lacks).
- **Next (proposed, not started)**: leveling mode (Discord nearly silent until 60), thumbs up/down per alert
  (suppress-only score; floors move only by research finding), the floor applied to a town trip, not each item.
- The merged branches here can't be deleted from a Claude session (refused): `claude/project-thread-1uqjh9`, `-wmybgd`
  join the list below.

## Dec 3, ~7 pm Phoenix: open work merged, the repositories tidied
- Merged: #23 (ruff B023 in the GPU bootstrap: main's CI was red after a direct commit to main), then #22 (the sync
  on Windows) and #24 (wager-odds replays on Windows; the hourly clock re-checked to Dec 2), each green on the main
  it merged into. No other pull request was open in either repository. Main's CI is green.
- `sim_clock: hourly` / `hourly_noise: fitted` were already on in `config/settings.yaml` (switched Dec 2 under the
  owner's "use your best judgement", #19); #24's text calls it still his decision. Nothing changed here: the undo
  is beside each line.
- **The workflow is written down** (docs/DEVELOPING.md, CLAUDE.md "How to work"): a branch and a draft pull request
  for every change, squash-merged when CI is green, the branch deleted after. A session on the PC once committed
  straight to main and turned CI red; `.githooks/pre-push` (on with `git config core.hooksPath .githooks`) now
  refuses pushes to main/data and runs ruff first. Mac, Windows and WSL working copies are in the same page.
- CI on pushes to main now also runs for `windows/`, `friends/`, `research/**/*.py` and `.githooks/` changes (their
  tests already ran on pull requests).
- **For the owner** (a Claude session cannot change these: GitHub settings and ref deletions are refused to it):
  Settings > General > "Automatically delete head branches" on; the rulesets in docs/DEVELOPING.md (main: no
  deletion, no force push; data: no deletion); delete the merged branches `claude/project-thread-edixrh`, `-n1n66u`,
  `-tiz6xe`, `-ttmajs`, `-upp4ud`, `-yxzumx`, `compute/lint-fix`, `compute/spawn-wager-odds`, `windows-sync`,
  `research/lifecycle-tests` and `weekly-squash` (each merged through its pull request; `weekly-squash` was
  approved and applied Nov 28), and in wowgold-lab `claude/project-thread-n1n66u`, `-tiz6xe`, `-upp4ud`, `-yxzumx`.
  The tags `archive-2026-11` / `raw-2026-11` are still the old history (above).

## Dec 3, ~noon Phoenix: the sync on Windows (pull request, not merged)
- He now also plays on a Windows desktop (WoW Forever in `C:\Program Files (x86)\World of Warcraft\_forever_`).
  `windows/wowgold-sync.ps1` + `windows/install-sync.ps1` port the Mac sync to a scheduled task: uploads, the
  analysis dispatch, Auctionator, the data file (same inert check), the weekly backup copy. The ticks stay with
  `windows/wowgold-heartbeat.ps1`. Tested by `tests/test_windows_sync.py` under pwsh, and on his PC under Windows
  PowerShell 5.1 (`WOWGOLD_PWSH=powershell.exe`).
- Installed on his PC from the branch. Uploads wait for his token (`-SetToken`, Contents: Read and write).
- **Installing from a Claude desktop session on Windows**: the app is a packaged (MSIX) app, so what its shell
  writes under `%LOCALAPPDATA%` lands in `Packages\Claude_*\LocalCache\Local\` and the scheduled task (outside the
  package) can't see it: the task "runs" with result 0 and does nothing. Run the installer through a one-off
  scheduled task instead (or have him run it). Run by the owner from his own PowerShell, nothing of this applies.
- The `conhost --headless` launcher runs the script under Task Scheduler on a real PC (Windows 11 build 26300).
  Whether a window flashes is still to be watched by him.
- Open: the full suite on Windows has about 19 failures that are Windows-only (`fork`, `\` paths, cp1252 reads);
  CI on Linux is the reference.

## Dec 2, ~12:30 to 3 am Phoenix: forecasting, overnight (pull request #19, not merged)
- **v2 is live** (#17 merged; his card). Every house's tracked goods are hourly from the next collection run.
- **Wager cards on an hourly clock** (`wagers.sim_clock: hourly`, `wagers.hourly_noise: fitted`; both off): 24 steps a
  day with sell-out spikes and dips (`config/spike_model.yaml`, fitted on the dev houses), graded with the live odds
  check's own hit rule. Out of time on 1-2 day cards: hit Brier .153 against the base rate's .161 and the live daily
  clock's .176 (said 24% / happened 20%, against 9% for the daily clock); doubles said 15%, happened 15%. Recommended
  to switch on; his decision.
- **Weekly forecast backtest** (`forecast-backtest.yml`, `research/forecast/weekly.py`): dev houses at +6h to +7d, and a
  forward test of frozen v2 on 114 and 124 on days after Dec 2 only, each day once. The Mac heartbeat dispatches it
  daily after `mac/install.sh` is run again; it skips itself within 7 days of a report. +5d testable from Dec 4, +7d
  from Dec 6; forward v2 at 1d from about Dec 5.
- **v2.1 switches** (`forecast.v2`, defaults = v2 as switched on): `band_growth: tail` takes the 2-day band from 89% to
  82% coverage and narrows +3d to +30d bands (recommended; his decision); `short_shrink` and `liquidity` not
  recommended. Red-teamed; findings fixed.

## Dec 1, ~7:30 pm to 10:30 pm Phoenix: the forecast measured and rebuilt (pull request #17, merged Dec 2)
- **A walk-forward backtest** (`wowgold.backtest`, `research/forecast/`): the forecast replayed causally on the hourly
  archives, dev houses 111 113 116 117 120, houses 114 and 124 held out and scored once. The legacy forecast is the
  12-hour median with a band; it loses to the last price at 6 and 12 hours, ties at a day, and its 10-90% band held
  53-67% (every item's volatility falls back to 0.08 with under three days of history).
- **Forecast v2** (`forecast.model`, default legacy; `levelmodel.py`): a fitted pull from the 48-hour median toward the
  last price by liquidity and sign, bands from its own past misses, event effects taken out before the fit. Held out
  (114 and 124, once): one-day miss 20.0% -> 16.1%, coverage 58% -> 83%; 114 alone 16.9% -> 13.7%. Red-teamed first
  (keep with fixes; all six fixed). Three origin days only; nothing past 2 days tested.
- **v2 runs as a shadow** (`forecast.shadow: v2`): logged and scored beside legacy (`learn/forecasts_v2`,
  `learn/scores_v2`), a "v2 (shadow)" table on the dashboard. Nothing he sees changes.
- **Audit fixes**: volatility on closed market days (legacy keeps the old one: the new one narrowed its band further),
  scan-only trust, forecasts in a data gap no longer dropped from scoring, a cap no longer collapses a band, log day
  = market day, `miss_paired`; switches `drift_mode`, `best_target` (default legacy). calibrate_fit resolves curated tags.
- **Studies**: drift at 3-14 days adds nothing measurable; the wager cards' chances run far too low on API data (hit
  said 5.6%, happened 22.7%); a pooled seven-house panel model gives better bands up to 12h but a worse point
  forecast beyond (a research variant only).
- **He switched the live forecast to v2** (decision card, Dec 2, 12:14 am Phoenix): `forecast.model: v2` takes effect
  when the pull request merges; the shadow stops by itself then, and the live scorecard scores v2 from that day.
- **Research update 20261202-0503 applied** (he left it to the session's judgement, 12:32 am Phoenix): early_premium's
  early drift -4% -> 0, pre_raid_bis -1% -> -5%/wk, two goods tracked, the two notes accepted; the +9.6%/wk drift
  on every item (02) ignored; the elemental farm lift (01) stays pending until E1's verdict on Dec 16.

## Dec 1, ~7:15 to 9 pm Phoenix: the robustness pass (pull request #15, not merged yet)
- **Collection**: retries on cut-off bodies and Retry-After; odd listings cost the entry; future Last-Modified and
  damaged state no longer freeze a house; a stale cached baseline or a forced re-collect never counts sales twice
  or erases them; atomic archive appends with torn-file salvage; the cache is saved even on a red run.
- **Addon uploads**: `inf`/`nan` parse; one bad row or number is dropped, not the upload; partial merges are
  undone; an empty realm never overwrites a known one.
- **Analysis**: a fuzz harness (`tests/test_fuzz_pipeline.py`, `WOWGOLD_FUZZ=200` for the long run) found 7
  crashes, among them the Nov 30 NaN one step earlier and a scoring window that would have failed forever.
- **Uploaders**: the friends' Windows uploader did not parse (fixed); every uploader waits for a complete file,
  times out its requests, locks against overlap; the Windows tasks run hidden (`conhost --headless`).
- **Monitoring**: `wowgold health` and its Discord alerts (stale at 4h, back, failure streaks); CI on 3.12 and
  3.13 with workflow-shape tests.
- **Always-on**: `tick.yml` + docs/ALWAYS-ON.md. **For the owner after merge**: a fine-grained token with only
  Actions: read and write, one cron-job.org job (the doc has every field), `bash mac/install.sh` again; friends
  re-download the Windows uploader; one look on a real Windows PC that nothing flashes.
- 368 tests to 489.

## Dec 1, ~7:30 pm Phoenix: a security pass (a pull request, not merged yet)
- Bug reports scrubbed (paths, account folders, tokens, webhook links, Discord ids, his character names) and fenced
  as untrusted text; forged markers ignored; per-stranger caps. Friends' files can no longer stall Nixxle or grow a
  day file past GitHub's limit. The PC heartbeat works with an Actions-only token. Dashboard CSP. 381 tests.
  The reasons are in DECISIONS.md (Dec 2, the security pass).
- **Optional, his choice**: the private sync repository (docs/SYNC_REPO.md, about 15 minutes): his uploads leave the
  public data branch, and no token on the Mac can push code any more. Nothing changes until he sets it up.
- **For the owner** (GitHub settings): a ruleset on `main` (no force push, no deletion) and `data` (no deletion);
  Actions > General: read-only default token, no PR approval by Actions; secret scanning + push protection on;
  Settings > Emails: keep the address private; a new Actions-only token for the PC after merging; delete the
  branch `weekly-squash` and the old tags `archive-2026-11`/`raw-2026-11` (or move them to today's history), and ask
  GitHub Support to drop pull refs #3-#8: they still hold the account folder names the scrub removed.

## Dec 1, ~6:30 pm Phoenix: friends' sightings and bug reports (a pull request, not merged yet)
- **Goblin Scout** (`addon/WowGoldScout`): a small separate addon that remembers what a player sees at the auction
  house between the hourly API snapshots (browsing, searches, Auctionator's Full Scan), each with its second, in its
  own SavedVariables. Listens only; never reads a seller. The Mac sync uploads the owner's; friends' uploaders
  (`friends/mac`, `friends/windows`) post theirs to a Discord webhook made per friend, which Nixxle reads from a
  scans channel. No GitHub token leaves the owner's hands. Stored in `contrib/obs/` under an alias, merged across
  friends by `contrib.view()`, checked against the API by `contrib.agreement()`. Nothing uses them in prices or
  forecasts yet: that is a study and the owner's decision.
- **Bug reports**: Goblin Ledger's settings button and `/gl bug`, Goblin Scout's `/scout bug`, Discord's `bug ...`.
  Queued in `inbox/bugs.jsonl`, filed as GitHub issues labelled `bug-report` by Nixxle's run (once each: a marker
  in the issue).
- **For the owner to do once merged**: make the scans channel and the secret `DISCORD_SCANS_CHANNEL_ID`, a webhook
  per friend, their aliases and webhook ids in `config/contributors.yaml`, and run `mac/install.sh` again
  (docs/FRIENDS.md). Not tested against the live game: the addon events and the replicate list are from the API
  as documented, checked in the mock client only.

## Nov 30, 2:47 to 3:30 pm Phoenix: the first daily study session (scheduled; nobody watching)
- **Rerun on two days, and one day later for the first time** (`research/AGENDA.md`, the Log has every number).
  Market days Nov 28 and 29, seven houses; Nov 28 alone gives the first reading back to the digit.
  - The house gap (H7) holds: 31% of it closed in 15 hours (28% to 34%), 37% a day later, and held out it ranked
    the moves on 7 of 7 houses at both horizons. Buying what stands 20%+ under the other houses and selling a day
    later won in 52% (49% to 55%) with a median of +1.6% (-0.2% to +3.8%), against 34% for any liquid item: the
    line of the tradeable bar, both ranges across it, one pair of days.
  - The item's own listed quantity (H5) is real on its own and adds nothing to the gap held out. Cost push (H3)
    shows in the fit (+1.5% a day later) and not held out. The faction lead (B1) is 5% over 51 hours and did not
    show on the second day alone. Nothing clears a bar: Supported needs five full days, the archives hold two.
  - The study script now puts 90% ranges on the purchase test and prints each held-out score house by house.
- **The owner's reset idea, first reading (agenda F2)**: `research/studies/2026-11-30-what-resetters-made.md`,
  script `what_resetters_made.py` beside it, the accounting written into the agenda before any number.
  867 buyouts-and-relists of market day Nov 28 followed for 24 hours. Somebody stood under the relist price
  within 24 hours after 98% of them. Of 127 resets of goods selling under 20 a day, **12% ended ahead (7% to
  17%)** and after 84% nothing sold at the new price; with no deposit counted at all, 13%. A quarter of those
  "resets" took units listed at the merchant's floor and are not resets. Where a reset came out about even was
  a nearly empty book (3 to 5 listings: 51% ahead under the kind reading, 31% under the harsh). One market day is
  a first reading; the rule needs a second (Nov 29's resets get their 24 hours with the archive of Nov 30).
  What a resetter paid is not in the hourly rows: `cost_bounds` brackets it from the book's own columns (a median
  0.3% wide on thin goods), tested against the true cost on 400 made-up books and checked on the one raw pair
  that is an hour apart (7 resets: inside the bracket for 4, up to 18% over for 3, because the count leaves out
  listings with under two hours left).
- **F2b, stated after F2's first reading and before its own numbers**: the resetter who posts again under whoever
  undercut him while a sale still pays, merchant-floor sweeps left out. On the day that shaped it (so: in the
  fit) thin goods ended ahead in 30% to 25%; goods that sell came out anywhere between even and +29%, depending
  on how many of the sales were his. Its verdict is read on market days after Nov 28 only.
- **Not run.** S1: the raw pair of market day Nov 30 is in the release after 10:00 UTC on Dec 1. **The lab's daily
  block: this session had no tool to attach the private repository, and no other way in was looked for.**
- **Next daily session**: both scripts on the archive of Nov 30 (the commands are under "How to run" in the
  agenda). That gives F2 its second day and with it a verdict, F2b its first held-out day, H7 a second one-day
  pair and the first two-day horizon; then S1 on the Nov 30 pair. 353 tests, ruff clean. No finding is pending.

## Nov 30, 10:30 am to 12:40 pm Phoenix: the eggs sold, his three decisions, and what the plan had wrong
- **State at 12:40 pm**: 7g 91s 82c in his bags and about 3g 41s in the mailbox (the eggs, by the look of the
  house). 500 Thorium Shells listed at 30c until 6:26 pm. Nothing is pending for him. 352 tests; CI and collect
  green. The next daily study session (2:47 pm) runs with the lab's daily block for the first time.
- **A listing the house no longer shows was bought** (`ledger.gone_from_the_house`). A snapshot holds every auction
  of the house, his included. He posted 80 Small Eggs at 4s 49c at 10:27 am; the 11:26 am snapshot showed the
  lowest egg at 4s 80c, so his listing was gone an hour in, six hours before its time. Without this the plan
  would have called the eggs listed until 6:27 pm and "on the way back" after that, until he opened the mailbox.
  Now the wager reads: "settled ... sold 80 for 3g 41s 24c after the cut: +1g 92s. Sold by the look of the
  auction house: at 11:26 am the lowest listing stood at 4s 80c, above your 4s 49c, so yours was gone. The mail
  will say for certain." Counted only for listings his post log added, from snapshots at least 15 minutes after
  the post and no later than the listing's end, and only when the lowest listing stands above his price (the
  shells at the lowest price say nothing and stay listed). The mail's own sale replaces it when it is read.
- **What he posts is on the auction house, not lost** (`ledger.with_posted_auctions`). At 10:26 am he posted 80
  Small Eggs at 4s 49c and 500 Thorium Shells at 30c (8 hours each). The next plan showed both wagers as settled,
  their units "left your bags with no sale logged": the addon reads its list of his auctions when the auction
  house opens and writes it again when it closes, without asking the game in between, so a visit's own posts are
  missing from it. The pipeline now reads his post log beside that list: a post is listed until its time runs out,
  less what was sold, expired or cancelled; after that it is on its way back until the mailbox has been read.
  "Your wagers" says "All on the auction house at 4s 49c until Nov 30, 6:27 pm" (dashboard and Discord; the
  in-game page shows the wager as held), and the plan makes no sell or hold line for what is already listed.
  Still to do in the addon: ask the game for his auctions again after a post (needs an install and a `/reload`).
- **The sell total does not count a far-off price at face value** (`plan._count_on`). At 10:26 am the plan said
  "Post 6 items: about 6g 97s". 4g 71s of that was one pair of Silk-threaded Trousers at 4g 95s 99c, an hour after
  five pairs were bought near 1g and relisted (lowest listing near 60s for two days); 63s was a Greater Adept's
  Robe at 66s 10c (34s for two days). The line keeps the price to match. The total, the order of the lines and
  "your next 10 minutes" count a unit at 1.3x the usual lowest listing of the last day when the price to match is
  above that (1.3x is where the lowest listing stood six hours after a jump in the study), and the line says so:
  "The price to match is 8.3x where the lowest listing stood most of the last day (60s): the total counts 78s. At
  3x the usual low or more almost nothing sold where that was measured." The same plan now reads 2g 77s. Whether
  to post at such a price at all is the posting rule's question; its clean test is market day Nov 30.
- **"Listed under its vendor price" counts only the units that are** (`anomalies.cheap_units`). At 17:26 UTC the
  plan's second headline was "Vibrant Plume listed under its vendor price ... about 1g 1s profit, no risk": the
  lowest listing was 8s 5c, a merchant pays 8s 25c, and the alert took all 509 units within 5% of the lowest at
  8s 5c. The cheapest 15% of the units averaged 8s 28c: about four plumes were under the merchant's price (80c of
  profit) and the wall behind them stood above it. Heavy Armor Kit the same hour: "45s 15c" for about four kits.
  The alert now counts the units the hourly book columns prove are under the line, at the most they can cost, and
  says "at least" and "or more". Both alerts are gone from the same plan. The exact merchant flips (every listing
  in the latest snapshot, 5% or more under the merchant) were right all along and are unchanged.
- **Research update 20261130-1753: accepted by the owner** (question card, asked 11:46 am, answered by 12:23 pm).
  R20261130-1753-01 sets the Winter Veil egg profile's lift from 1.2 (3.3x) to zero: the forecast had multiplied
  today's price by 3.3 whatever it was (its level was 1s 79c, 3s 72c and 6s 34c on Nov 28, 29 and 30, so its
  Dec 17 target went 5s 94c, 12s 55c, 20s 05c). After it: no egg card, and the forecast for Dec 17 reads 6s 09c.
  **What it does not do:** eggs sit in the `winter_veil` group, whose general tag still gives them the bump every
  holiday good gets (35% on day three: 7s 44c for Dec 18). The finding's summary said "about today's level"; that
  is true to within that bump. Taking the egg out of the general bump is a second change and his to decide (a
  finding for the next update: remove the line from `winter_veil`, add it to `cooking_mats` with its own tag).
- **His other two answers at the same card:** the daily study session also runs the lab's daily scoring (the
  scheduled task's instructions were changed on his yes); the two small real-gold tests (merchant goods,
  campfires) are left alone until riding.
- **The buyer's order gets its second pair tomorrow** (`research/AGENDA.md`, S1; `research/studies/buyers_order.py`).
  The check behind the new sales count is now a script that reproduces the first pair's counts (391 goods with a
  certain fill; 0 of 3,727 cheaper listings unchanged; 1,218 of 1,218 newer listings at the fill's price gone; 155
  of 2,946 older long-dated ones gone) and carries its bar for any other pair. The pair of market day Nov 30 is
  in the release `raw-2026-11` after 10:00 UTC on Dec 1; the daily study session runs it.
- **The forecast adds an event's lift to a price that may already have run: a test is stated, not a fix**
  (`research/AGENDA.md`, E1; `research/studies/run_up_before_the_raids.py`). The eggs showed the flaw. Whether it
  holds for the Dec 9 raids is not known: since the scans of Nov 22 to 25 the raid goods whose ramp ends on Dec 8
  stand 5% above the goods with no raid tag, where the prior says 7% by now, but 23% of them are already above
  their whole lift and 43% are below where they started. Each good's rise is frozen today (409 goods); after Dec 8
  the slope of what it did next on what it had already done says whether the lift is anchored to the level before
  the ramp (a finding then) or comes on top (the forecast as it is). The rule for the verdict is in the agenda and
  in a test. **The Dec 16 session scores it.**
- **Reagent tags stop after one step** (`research.inherited_tags`): hours after Dark Iron Bar was accepted as a
  raid consumable's reagent, the next update proposed Dark Iron Ore as "a reagent of a consumable with that demand
  driver", and Thick Leather the same way. A tag an item itself inherited through an accepted finding is not
  handed on to its own reagents.

## Nov 30, 8:30 to 10:30 am Phoenix: his decisions on nine findings, the lab repository, the third round
- **Gathered goods are priced at what they are likely to fetch** (`farming._price`, new column `min_med_24h` in the
  market view): the lower of the lowest listing now and the median of the last day's hourly lows, in place of the
  latest market value. He sells by matching the lowest listing at some later hour; measured against those hours
  on Nov 28 (the second red team's check, five houses), the latest market value stood 25% or more too high for
  40% of his goods on house 114, this price for 16%. On this morning's plan: the Grave Moss route reads 33s 34c
  in 8 minutes, not 52s 80c (the moss was lifted to 7s 65c against a usual 4s 88c); the walk 1g 27s, not 1g 38s;
  Thick Hide goes to a merchant. Sell lines, wagers and the portfolio are untouched (they already use the lowest
  listing or are scored on the market value); goods without a day of hourly lows keep the old price and its caps.
- **Research update 20261130-1530 (this session): nine findings, all accepted by the owner at 9:35 am Phoenix**
  (he ticked all four groups; applied with `wowgold research apply`, logged in `research/decisions.jsonl`). The one that matters: **the
  forecast has never applied the Darkmoon Faire's profile**. It leaves out every recurring calendar entry and the
  Faire is one, so the profile accepted on Nov 27 and measured on November's Faire moved no forecast (the audit
  digger's claim, confirmed in `forecast.forecast_items`). The code that lets a recurring event with a prior reach
  the forecast went in tested and switched off (`forecast.recurring_events`); with it on the forecast looks one
  Faire ahead and the weekly reset stays out. Finding R20261130-1530-09, now accepted, switched it on and moved the profile to a
  new tag `dmf_drop` on the six drops, because the crafted hand-ins did not move in November (his scans: the drops
  a median 1.7x on day 3, the crafted ones 1.06x) and the switch alone would put cards on Thorium Widget and
  Rugged Armor Kit. Validated in a scratch copy of the repository (apply, then the whole pipeline): off, the cards
  are the same as before; accepted, Soft Bushy Tail gets a Dec 9 card and no crafted hand-in does. The other
  eight are the data pass's own: two goods to track (Minor Mageblood Elixir, Disgusting Oozeling) and six reagent
  tags (raid_consumable on Dark Iron Bar, Heavy Thorium Ore, Rugged Leather; hyjal_raid on Dreamfoil, Golden
  Sansam, Mountain Silversage). Not filed yet, evidence too thin or no mechanism: dropping scan day Nov 24 (no
  way to exclude a scan day exists), `early_premium` (one held-out week), Tiger Meat (no kill rate).
- **A sell line at someone's relisted price says so** (`plan._relist_words`): this morning the plan read "Silk-threaded
  Trousers x1 at 4g 95s 99c, about 19 sell a day", an hour after five pairs were bought from 99s up and relisted.
  The jump sentence covers only goods that sell steadily; a relist on any other good now gets its own, from the
  same study on both days (1,597 relists: nothing sold at the new price in the first hour after 82%, a third back
  near the old price within six hours). The price to post is unchanged.
- **The sales count follows the buyer, from market day Dec 1** (`snapshot.diff_snapshots`; found by the third
  round's digger on the raw pair, confirmed by the session's own code and by the red team). A buyer of a stackable
  good takes the cheapest listing first and, at an equal price, the newest first. On the Nov 29 pair that order held
  without one exception: none of 3,727 listings cheaper than a certain fill survived, all 1,218 newer listings at a
  fill's price were gone, and 5% of the older ones. The count walked a price level in listing order and stepped
  over untouched listings at the fill's price, so it was wrong both ways: 28,541 one-copper Sharp Arrows "sold" in
  that hour were old listings cancelled behind newer untouched ones, and sales were missed wherever an older
  listing stayed at the lowest price (Strange Dust 0 instead of 2,359). Recounted: 108,947 stackable units, not
  123,193 (56 goods down 36,902, 266 up 18,872); the upper bound 133,220, not 199,809; the certain part the same
  on every good. `wowgold sales-check` now also shows the whole listings gone ahead of a certain fill (55,125:
  sold unless cancelled inside the hour, which the red team puts at 5% to 9%). **`sold_lo` is a new series from
  the first snapshot of Dec 1** (`collect.NEWEST_FIRST_FROM`), so every market day is counted one way; the old
  count stays callable (`newest_first=False`) to recount an old pair as its rows were. Not done yet: storing the
  ahead-of-a-fill part as its own column, and the check on the second raw pair (Nov 30's, in the release after
  10:00 UTC on Dec 1).
- **The private lab repository** `poetac/wowgold-lab` was created by the owner at 9:36 am and holds the lab from
  its first commit: both waves' write-ups, the twelve frozen models and their hashes, the board with its first
  later day, both red teams' files and the frozen posting rule. Checked private through the API before anything
  else was done with it. It has its own CLAUDE.md: nothing in it is published, frozen files stay frozen, the exam
  is not run twice.
- **A third round, at his word** (asked at 8:37 am with a recommendation against repeating the first two; his
  answer at 9:35: "Three diggers now"): one agent each on Winter Veil and his 80 eggs, on the best use of his
  three kinds of time (the walk, ten keyboard minutes, a free hour), and on which goods really sell (an estimate
  of sales between `sold_sure` and `sold_lo`, from the raw pair and the rule that stackable goods are bought
  cheapest first). A red team follows. Brief: the lab repository, `wave3/BRIEF3.md`. Results stay private; what
  changes the public code arrives as code with tests, what changes an assumption as a finding.
- **The swarm**: wave 2's eleven diggers and both red teams finished in the night; the twelve frozen wave 1
  models were scored on their first later day (Nov 29, all seven houses) with `board.py forward`. Verdicts,
  numbers and the board are private (the lab folder and the project doc). Public and method-level: the red
  teams' main finding about our own instruments is the one measured above, that units leaving the book are not
  sales.

## Nov 30, early morning Phoenix: the first market day closed by the clock (a scheduled check)
- **Every run failed from 10:02 to 10:52 UTC, fixed.** The clock-based close of Nov 29 wrote, as designed, a row for
  an item whose last listing sold at the day's first snapshot: a sale, no observation, no price. Three such rows
  on house 114 (items 252827, 2144, 2241) became "today's price" in `auctionator.daily_view`; the forecast rounded
  a NaN and the addon data cast one, and three collect runs failed. Snapshots were collected and committed
  throughout (the workflow commits them before it analyzes); the dashboard, the plan and the addon data stood
  still for 50 minutes. Fix (55ff7cd): the daily view takes each item's newest priced day, and the market view
  drops and counts any row without a price (`view_unpriced_dropped` in health). Test added.
- **The day was closed three times, harmlessly; fixed too (7c7e07b).** The 10:02 run closed all seven houses and
  uploaded the nine archives, but no snapshot was new (all seven arrive at :26) and the workflow saved its cache
  only after a new snapshot. The 10:17 run started from the old cache and closed the day again, and the first
  snapshot of Nov 30 closed it a third time. Same numbers each time: the second close rewrote the day's 7,373 lines a
  house only because zeros in `sold_sure` were written as 0.0 (the month's older rows are blank there; from
  December both paths write whole numbers), and the day's order-book file went into git three times because gzip
  stamps the time. Now a run that closes a day saves its cache, and that file has no timestamp.
- **The checks asked for**: the closing commit added 7,373 lines to house 114's file and removed none (earlier
  days untouched); health listed `days_closed` for all seven houses, `archived` with the seven `h<house>` files and
  the raw pair, and no `archive_restored`; both releases hold them (sizes checked on download).
- **The heartbeat slowed while the laptop slept** (10:33 to 14:06 UTC, 3:33 to 7:06 am Phoenix): its ticks came 45
  to 60 minutes apart instead of 15. Every hourly snapshot was still caught, the 13:26 one with twenty minutes to
  spare. GitHub's own schedule has started collect seven times in two days, so at night the hourly snapshots rest
  on the laptop waking now and then. The session started one run by hand at 11:13 UTC and tried to leave four
  one-time stand-in tasks for the morning; creating them was refused by the session's permission check, no other
  way was looked for, and the session sat on that request until 15:05 UTC. The cure is a machine that stays on:
  the Windows heartbeat in `windows/`.
- **The first sales check** (`wowgold sales-check`, house 114, Nov 29 10:26 to 11:26 UTC; the command failed on
  its first real pair, a lookup that only repeated sizes among the new listings trigger; fixed, test added). Of
  125,816 units counted as sold in the hour (upper bound 215,526), **26,593 were certain: 21% by units, 9% by
  value** (1,118g of 12,899g; gear is never certain and was 5,405g of it). The rest, 99,223 units, were 9,598
  whole listings gone with time left:

  | units in the listing | listings | units | gold | reprice suspects |
  |---|---|---|---|---|
  | 1 to 19 | 8,907 | 25,532 | 9,815g | 972 units in 117 listings |
  | 20 to 199 | 634 | 24,920 | 1,717g | 524 in 14 |
  | 200 to 1,999 | 52 | 16,762 | 245g | none |
  | 2,000 and more | 5 | 32,009 | 3g | none |

  The five largest were arrows at one copper (four of Sharp Arrow, one of Rough Arrow) in an hour when 75,094
  Sharp Arrows were listed anew: a quarter of the hour's units and three gold. Reprice suspects by the narrow
  rule (the same quantity back once, at another price) are 1.5% of the whole-listing units; half of those units
  sat in goods where at least 80% as many units were listed anew in the same hour, which the narrow rule cannot
  tell from a cancel and a repost in other sizes. Read: unit totals are dominated by junk and by walls leaving;
  a good's `sold_lo` is an upper reading of its sales, and `sold_sure` a floor about a fifth as high. Hit scoring
  is unchanged, as asked. One pair is one hour: the same check on each day's pair from here on.
- **The jump study on two days** (`research/studies/2026-11-29-relists-and-dumps.md`, new section): Nov 29 repeats
  Nov 28 nearly number for number. Nothing sold at the jumped price in six hours in 55% to 90% of 369 jumps (Nov
  28: 51% to 87% of 389); a post at 1.3x the old level earned less on average on all seven houses on both days
  (+0.27 ± 0.05 against +0.45 ± 0.11). The one figure that moved: the lowest listing six hours on was a median
  1.21x the old level, not 1.32x (1.26x pooled). The plan's sentence stands and its constant is refreshed with
  the full week. New: the mean and the median disagree (on house 114 the post at 1.3x had the better median on
  both days); the posting rule frozen in the lab gets its clean test on market day Nov 30.

## Nov 29, 4:15 to 5:30 pm Phoenix: the swarm (owner: "a swarm of different models, each testing their theories")
- **His idea, refined with him in two rounds of questions** (design: `research/swarm/README.md`): small statistical
  models built and attacked by AI agents, run by the pipeline for nothing; three schools scored on the same days
  (Forever only, trained with earlier WoW markets, history that fades); a shadow board from day one, real gold only
  after riding and the Arena's 24-week test; houses 114 and 124 locked as the exam; agents in two waves (now on
  hour-scale ideas, the main wave from about Dec 5 with seven clean days, again after Dec 16).
- **Built**: `research/swarm/harness.py` (the one scorer: a model sees every row up to a decision hour and nothing
  later; ic, what it adds beyond the two known effects, and whether its top tenth beats the cut) and `board.py`
  (freeze by hash, the exam once, every later day). The known gap to other houses ranks six-hour moves at 0.31 on
  the open houses and 0.27 on house 114, and its top tenth still beats the cut in only 29% to 32% of cases.
- **Wave 1 launched** (his choice: six builders, a red team, a scout): builders for the house gap, the order-book
  shape, supply flow and the tide, jumps and dumps, recipe links at 1 to 12 hours, and specialists against one
  pooled model (his question, tested directly). Scratch folders in /tmp/swarm/work; nothing is on the board until
  the red team has been at it and the exam is run. The scout works licences, open datasets and other live WoW
  versions, and drafts the requests he would send.
- **Old data on his Mac**: the Classic-era client holds one Auctionator file: a Hardcore realm (Doomhowl,
  Alliance), 13 full scans from Aug 22 to Sep 2026. Enough to check price levels in another market (the recipe
  builder does), not to train over time. His account folder name stays out of the repository.
- **Outside data: none, his decision** (8:46 pm: "im not sending any of those emails. we aren't getting any of that
  data. lets just stick with what is actually available. dig deep"). The seven drafted requests are dropped and
  the historian school is closed.
- **Wave 2, the deep dig, launched 9:03 pm** (his words: "full wave tonight. bigger than you initially planned -
  push hard for insight. we need an edge on the market or this project wont survive"): eleven digger agents on our
  own data, aimed at what a player with 8g, ten minutes and an hour's walk can earn: gathering income, crafts that
  pay, when to sell, how to post, merchant-floor flips, what resetters made (agenda F2, F3), the neutral house,
  the event calendar, merchant goods and empty shelves, an audit of our own forecasts, and a free anomaly hunt.
  Two red-team agents follow. Results are private (lab folder and the project doc).
- **Wave 1 is done** (6:40 pm): twelve models frozen by hash, the red team rejected six before the exam, and all
  twelve sat the locked exam once (verdicts written down first). The results, the models and the board are
  private: a summary is in the claude.ai project (doc `claude/wowgold-swarm.md`) and the lab folder is a scratch
  directory in this session (/tmp/swarm/lab, also handed to the owner as an archive) until he creates
  `poetac/wowgold-lab`. Public and method-level: the red team found three flaws in the scorer, now fixed (known
  effects are removed in bins and a third was added; the neutral houses' 15% cut; a buy test a player could
  actually make, and a sell test), and no look-ahead in any model. The scout: Blizzard's API serves no auctions
  for Classic Era, Hardcore, SoD or Anniversary, so "other live versions" is closed; seven data requests are
  drafted for the owner to send (TradeSkillMaster first).
- **The lab repository exists since Nov 30** (the owner created `poetac/wowgold-lab`, private; the lab folder was
  pushed the same morning). Still to do, and it needs his word because it changes a scheduled task: the "wowgold
  daily study" task attaches the lab each day, rebuilds /tmp/swarm/dev/arch (the Nov 27 and 28 archives of houses
  111, 113, 116, 117, 120), runs `board.py forward` and `render` with `SWARM_HOME` at the lab clone, and pushes
  the lab.
- **Flips** (his idea, 5:25 pm: buy out a good's whole stock, relist much higher, in a fast dedicated session): the
  Nov 29 jump study says that flip mostly loses on goods that sell, and its mirror image (buying fresh dumps,
  selling into others' resets) is where the gain is. He decided: a flip board in game, in the addon; on paper
  until riding, real after; every action his click. No preference on which flips first, so by evidence: dumps,
  then selling into resets, then thin-good resets only if the resetters on our houses made money (agenda F2, F3,
  stated before any number was looked at). Nothing built yet.
- **Public machine, private lab** (his choice, 5:15 pm): this repository stays public for collection and the
  dashboard (free runs, free site); the edge moves to a private repository `wowgold-lab` (the swarm's models,
  reports, board and picks, his old files, any licensed data). He creates it (the session's GitHub access cannot
  create repositories) and lets Claude's GitHub app see it; until then the lab is a scratch folder in the session.
  `board.py` writes wherever `SWARM_HOME` points. The public dashboard still shows his wagers and plan.
- **The Windows PC becomes the heartbeat** (it can stay on day and night): `windows/` holds a PowerShell loop and a
  one-line installer (a scheduled task for his user, the token encrypted for his Windows account). It checks when
  each workflow last ran before poking, so the Mac and the PC never double up. Not run anywhere yet: written
  without a Windows machine to test on. The compute box (WSL with the project cloned and a nightly job) comes after.
  Measured for the decision: the project uses about 51 billed minutes an hour of GitHub's machines, free while the
  repository is public, about $200 a month if it were private.

## Nov 29 evening: reagents and products, the agenda, daily sessions (owner: "Finding an edge is the game")
- **His idea**: the price and listed quantity of reagents should say where the crafted goods go, and the other way
  round, in every profession. **First reading, one day of hourly data on seven houses** (write-up:
  `research/studies/2026-11-29-reagents-and-products.md`, script beside it):
  - The level is tied, loosely: a recipe 10% dearer shows as 3.4% in the product (6.5% once cost noise is
    corrected). 53% of crafted goods sell under their reagents.
  - Within 15 hours the other side of the recipe did not say where a price goes: reagents 10% dearer added 0.5%
    to the product (0.0% to 0.9%), a dearer product 0.2% to its reagents (-0.1% to +0.4%), and held out on a
    seventh house the reagents' cost improved nothing (0.332 against 0.331).
  - What did: the item's own gap to the same item on the other houses (28% closed in 15 hours, 25% to 32%; ranked
    the moves on all seven houses held out, 0.30 on house 114) and its own listed quantity (up 10% in the morning:
    0.8% lower by night). Buying what is 20%+ below the other houses beat the cut in 44% against 25% for any liquid
    item: nearly double, still under half, so no rule to buy on yet.
  - House 114's daily scans (the existing costpush study, rerun): still no verdict at 1, 3 or 7 days.
  - On the way: goods named by a Craftsman's Writ sell twice as much as the other goods of their professions;
    listed quantity has a daily tide (lowest near 7 am Phoenix, highest near 10 pm, 43% apart, houses agree 0.93).
- **`research/AGENDA.md`** is new: every idea about connected prices with its test, its reading, the bar it has to
  clear (5 full days pooled, range off zero, held out on 6 of 7 houses and on 114) and what gets built when it
  does. The other houses' daily data (111, 113, 116, 120, 124) was collected and used nowhere outside the Arena:
  the house gap is the first use, and the first thing to build if it holds at 1 to 7 days.
- **Daily study sessions to Dec 16** (owner: "Daily"): scheduled task "wowgold daily study", 2:47 pm Phoenix, a
  fresh cloud session each day: rerun the study on the new archives, append the readings, work the agenda's next
  test, build what clears its bar, raise findings for anything that is his to decide, report in six lines.
- **The last six findings were decided by him** (Nov 29 15:20 Phoenix, commit 59a614d): the four fishing findings
  (eight waters, Winter Squid's season, his Gadgetzan flight path, hour-long walks), #13 (vendor under 1.3x the
  merchant) and #16 (a spring 2027 update on Mar 3: "Apply it"). Nothing is pending.
- **The first of the agenda's next tests was run the same evening** (B1): house 111 (Alliance, his realm) led
  house 114 a little (5% of its last 6-hour move, 2% to 10%); the reverse and a foreign realm's house did not.
- **Seen in the live alerts, not fixed:** one absurd listing on a thin piece of gear makes two headlines (Magefist
  Gloves "relisted at 98.3x" at 69g and "6396% cheaper on Blackwater"); and "Small Egg supply fell ... the price
  usually follows supply up" says more than the first measurement supports (after a 30%+ fall in listed quantity
  the price rose in 51% of cases against 41%). Both are on the agenda (B3) before any wording changes.
- **Spike alerts skip goods a merchant sells for less** (not recipes): "Skinning Knife spiked to 400.0x ... You
  hold 1: list some now" led his plan while a merchant sells the knife for 10c (`anomalies.detect(merchant=)`).

## Nov 29 afternoon: the curated list sweep (owner: "finding all current examples ... get them added now")
- **The list went from 397 lines to 947, in one research update he decided group by group** (`20261129-2144.yaml`,
  external findings in `research/history/findings-2026-11-29-curated.yaml`). The sweep: every item on the seven
  houses on market day Nov 28 with its gold traded per house, the recipe graph, and Forever's guides for what the
  game added. Before it the list covered 53% of the gold traded (90% of trade goods, half the consumables, no bag,
  none of the camp system). Rule for goods: not gear, not a recipe, not sold by a merchant, 20g a day at the median
  house or 30g on house 114 with 8g at the median; sets came in whole. Raid tags only where a Forever source
  supports them; a line says where an effect was not checked or is known from Classic only.
- **What he accepted (all fifteen findings; camp objects and new materials confirmed in a second question):** raid
  night extras (15: the five Blasted Lands buff parts and the Dark Iron Bomb with raid tags, seven e'ko and two
  scrolls without), camp objects and parts (41), Forever's new materials (12), bags (22), everyday crafting
  materials (67), leveling consumables and undeciphered scrolls (93), hand-ins and quest items (49), Darkmoon
  cards and pets (46), gear (94) and recipes (65) against the session's advice, eight dead names fixed (every
  name matches an item now), nine reagents with raid tags, and `research.scout_skip_prefixes: ["Craftsman's
  Writ:"]`. Also yesterday's #05 (Demonsage, three Hyjal flasks, the Hyjal bump after the unlock). Closed as
  replaced: the 15 "Track X" findings (issue #10), R20261128-2309-01, and the scout's two named writs.
- **His two ideas, sent mid-sweep, are in it** (`research/studies/2026-11-29-leveling-goods-and-quest-sets.md`):
  1. *Goods professions are leveled on.* Wowhead's Forever guides (eight professions) and metabot's routes (four)
     became shopping lists (`research/studies/data/power_leveling_routes.csv`). 23 goods are on two or more
     professions' routes: Rugged Leather and Mageweave Cloth on four; Runecloth, Wool, Linen, Medium Leather on
     three; bars, stones, Thick Leather on two. Nov 8-28 on house 114 they were about flat (+2%) while the rest
     fell 5% and raid consumables 32%, and swung half as much day to day (0.28 against 0.41-0.58; goods just as
     deep: 0.59). Resilience has support; a rise is not in the data yet. No prior changed: the route goods carry
     `profession_leveling`, the 23 a new study tag `multi_profession`, nine route goods joined the list (the
     cooking route's six fish among them). Rerun `research/studies/power_leveling_goods.py` with later windows.
  2. *Quest sets.* 36 pieces on the list (Green Hills pages, Shredder Manual pages, Armorsmithing halves,
     Cuergo's map). No page is scarce today: each Green Hills page has 108-311 copies at about 4s and sells
     65-194 a day, so clearing the thinnest page costs about 4g and lasts under a day. The Armorsmithing top
     halves are the one naturally scarce piece (Volume I: 5 listings at 8g against 40 bottom halves at 12s).
- **The scouting report was rebuilt** (`research.find_new_movers`): goods only (no gear, no recipes, nothing a
  merchant sells), 20g a day with a day of hourly snapshots behind it, one finding per kind of item instead of
  one per item, a name asked once (pending, or turned down in `research/decisions.jsonl`), and families in
  `research.scout_skip_prefixes` never. `analytics.market_view` prices "gold traded a day" at the window's median,
  or the latest price when lower (item 1 of the weekly session's list below: done). On today's data, after the
  sweep, the report has nothing left to raise.
- **Quiet alerts put what he holds first** (`plan.split_alerts`): with more thin goods on the list, spikes on
  Darkmoon cards and gloves pushed "Thorium Shells supply fell to 33%" (500 held) off the eight shown.
- Checked on copies of the data before and after: no failing step, the sell, hold, alert and wager lists unchanged;
  the hourly tracked set grows from 1,074 to about 1,330 items (cap 1,500), item pages from 753 to about 1,050.
  338 tests.

## Nov 29, weekly research update (scheduled session, 19:40-20:20 UTC)
- **Research update `20261129-2001.yaml` (issue #10): 15 findings, all automatic "Track ..." ones**, the first
  the new-mover check has made from hourly sales estimates. Validated in a scratch copy: all 15 apply, `config
  check` passes and `wowgold run --no-collect --no-alerts` on a copy of the data has no errors (the plan the
  same, "6 to sell"). Two rest on a just-relisted price, because `analytics.market_view` multiplies the estimated
  sales by the latest snapshot's price: Fused Wiring reads 3,792g a day at a 9g 99s relist (median 13s: about 49g
  a day), Golem Heart 2,658g at 7g 70c (median 2g 65c, its merchant price: about 915g a day). For gear and
  recipes a sale and a cancel look alike. The issue says so; the update file is as generated.
- **No external findings, on purpose** (`research/history/findings-2026-11-29.yaml` says why). Web, Nov 25-29: no
  Blizzard hotfix after Nov 25; no date for Hardcore, the raid hour or Winter Veil; no ban wave, AH or Black Market
  change. Older facts read for the first time (RMT economy holds since Oct 14, the cross-ruleset AH fallback from
  the podcast, Journeyman Riding free for Paladins and Warlocks) are in `research/history/forever.md`; none moves a
  number. A Nov 22 outside study gives 45g, not 50g, for Black Lotus at the Black Market (unconfirmed; a lead).
- **Event studies of November** (`research/history/scripts/november_events.py`; analogs.yaml
  `event_studies_2026_11`; patterns #4, #7, #8 and a new #13): the Blackmaw Hold faucet brought no inflation
  (level-50+ trade goods -19% on the farm weekend against Nov 11-13, -31% a week on, supply x3); the 1c deposit
  brought about 60% more kinds of items listed under 1s within 3-5 days and no cheaper prices; the dungeon cap
  moved nothing measurable in a week; the first Faire's drop turn-ins rose a median 71% by day 3 and were back at
  the merchant price by its last day (the accepted profile fits), crafted turn-ins did not move.
- **The Dec 9 run-up so far, like for like:** raid consumables +2% against commodities with no raid tag by the
  lowest listing since Nov 22-25 (the prior expects +6% by now, +35% at the Dec 8 peak); +11% from the Nov 28 to
  the Nov 29 night hours; fire resistance flat. On plan within the noise. The daily rows' market price read +11%
  and +27% over the same window: on deep books the rescaled Auctionator days overstate a move (DECISIONS).
- Tests: 335 passed before the session's changes (no code changed). Older research-update issues #9 and #2 are
  still open and were left open (named in #10).

## Nov 29, after midnight Phoenix
- **Saturday's market day (Nov 28) had no daily rows on houses 111, 113 and 114 (his); found at 10:41 UTC, fixed
  and set to repair itself.** A house's day was closed into daily rows only when its first snapshot of the next day
  arrived, while the archive step goes by the clock: the first run after 10:00 UTC uploaded and deleted all seven
  Nov 28 archives before those three houses (snapshots at :26) had one. Not caused by the night's schema change;
  the same order was there on Nov 28 (how Nov 27 closed then is not established). Now a finished day is closed by
  the clock, after the run's snapshots and before the upload (`pipeline.close_finished_days`); an archive not yet
  closed is never deleted; and one uploaded too early is fetched back from its release and closed
  (`archive.restore_unclosed`, two days back). The archives themselves were complete (24 snapshots a house), so
  nothing was lost. **Repaired by the 10:45 UTC collector run**, checked on the data branch: all seven houses have
  2026-11-28 daily rows with 24 snapshots and no doubled rows (114: 7,342 items; Small Egg 4,880 sold, the
  archive's own sum), `learn/book/114/2026-11-28.csv.gz` exists (1,009 items), and `state/health.json` listed the
  three restores and closes. A close now appends and replaces only when the day is already in the file
  (`Store.put_daily`), at both places a day is closed.
- **The first cross-house study: what follows a jump of the lowest listing, and a dump**
  (`research/studies/2026-11-29-relists-and-dumps.md`, with its script; seven houses, market day Nov 28). On items
  that sell steadily a post at a just-jumped price sold nothing in the next six hours in 51% to 87% of 389 jumps,
  the lowest listing six hours on was a median 1.32x the level before, and pricing under the jump earned less on
  every house. So the plan's posting price is unchanged, and a sell line at a fresh jump now says so
  (`analytics.jumps`, `plan._jump_words`): today's "Small Egg x80 at 9s 45c" adds "The lowest listing jumped from about
  4s 15c 3 hours ago. After such a jump (seven houses, Nov 28) nothing sold at the new price in six hours half the
  time or more, and the price typically ended near 5s 40c. This may sit; a lower price did no better."
  Dumps: 20% to 35% under made about nothing, 35% and deeper paid, and the ones with the most on the table made
  nothing more than half the time. One day, estimates: read its "What this cannot say" before leaning on it.
- **Names were missing for 2,932 items, 1,266 of the Market page's 3,000 rows; fixed.** His sell list read
  "item 12977" for Magefist Gloves and "item 1929" for Silk-threaded Trousers. Cause: an item listed on the house
  and known only from the open dataset or the game client is looked up in Blizzard's item API; for most gear the
  API has no such item, and the line recording that ("missing") was the newest line for the id and replaced
  everything known about it (since Nov 27). `Store.load_items_meta` now keeps the older row and marks it
  `api_missing` with the day asked; the lookup is not repeated until the 25-day refresh. Checked on a scratch copy
  of the data, before and after: unnamed Market rows 1,350 to 84, unresolved curated names 16 to 8, and the same
  tracked items, cards, plan lines, paper record and farm plan. The 84 left are items no source describes.
- **Withdrawn: AH Ledger as "more markets"** (said to the owner at 00:44 Phoenix). Its terms need a paid licence
  for datasets and models built from its data, and DECISIONS (Nov 28) already says it is never imported. No key is
  wanted. The other six houses we collect are the extra markets.
- **First hour of certain sales in production** (07:26 to 08:26 UTC, checked on the data branch: both hourly files
  upgraded in place, no warnings): on 114, 6,261 of the 73,540 units in `sold_lo` were certain (9%; of 379 items with
  sales, all of it certain for 80 and none of it for 184); on 117, 1,713 of 9,881 (17%). One hour, but it says the
  "conservative" estimate rests mostly on whole listings leaving the book. The Nov 28 archives, started under the
  old header, kept all 24 snapshots through the schema change (the day's close failed for another reason, above).
- **A just-jumped price mostly does not sell.** Small Eggs' lowest listing jumped three times in the Nov 28 market
  day (4s 12c at 16:26 UTC, 11s 50c at 02:26, 8s at 07:26). In the hour after each, nothing sold (corrected: this
  said "54 and 0 units"; the 54 were the buyout's own hour); buyers came back near 4s 25c (300 to 450 an hour), and
  51 sold in the second hour after the third. The study above followed up: the price rule stays, the line says so.
- **What a crafted item costs to make** is on its card and on his wager (dashboard, Discord): the cheapest recipe at
  today's reagent prices, Forever's own recipes before Classic's (`crafting.make_cost`). His shells read "Costs
  about 24c to make (Engineering, 2 Thorium Bar, 1 Dense Blasting Powder make 200)"; a card adds "the target is
  N x that" from 1.5x up. It informs and blocks nothing (the craft-cost guard tested on Nov 28 stays unshipped). The
  game's wager rows don't show it yet: that needs an addon update.
- **Certain sales.** The hourly estimate now keeps `sold_sure` (units taken from a listing still there) inside
  `sold_lo`; hourly and daily rows carry it from Nov 29 (older rows: unknown). A paper trade's row says how much of
  what sold at its target was certain. `wowgold sales-check` reports what the estimate between a day's two raw
  snapshots rests on (RUNBOOK "Maintenance"); the first pair is the market day that starts Nov 29, 10:00 UTC, in the
  `raw-2026-11` release a day later. A day's archive file now takes rows under the header it was started with (a
  new column mid-day would have made the reader skip every later row).
- **The hourly record for all seven houses already exists:** the `archive-YYYY-MM` releases hold every item's
  hourly rows for every collected house for 30 days (about 0.2 to 0.4 MB a house for Nov 27's seven snapshots). The
  data branch's `hourly/` is only the working set (tracked items on 114 and 117). No settings change is needed to
  study short horizons across houses; what a study learns has to be kept as derived data before the 30 days run out.
- **The paper record's second rules** (docs/MODEL.md, last section). A paper trade now buys only what was listed
  within 10% of the lowest listing under its limit, and is a hit only when the units that sold at the target cover
  what it bought; a partial sale counts at the target and the rest at the going price. `touched` (the price got
  there) is kept beside it and is what the odds check grades. The ten results settled before Nov 29 stay on file as
  scored and are set aside from the hit rates, averages and votes: the record restarts at zero under honest rules.
  Rescored for information, eight of those ten would still be hits.
- **Why a card's chance swung, found and fixed.** The plan's hold line showed a holder the card's own chance: "a
  new buy at the card's entry fills and then hits". When the lowest listing sits above the entry that needs the
  price to fall back first, so the number FELL as the price rose toward the target (his eggs, target 4s 50c, entry
  2s 40c: 96% at 2s, 55% at 2s 54c, 37% at 3s 14c, 12% at 3s 94c). Cards now also carry `p_reach`, the holder's
  chance: the lowest listing reaches the target by the date from today's price (same simulated weeks, counted from
  today; 100% when it is already there). The hold line, "today's estimate" on a held card (dashboard, Discord, the
  game's data file) and the folded "also" cards use it. The odds check still grades `p_hit`. docs/MODEL.md.
- **The eggs reached their target and more:** the 07:26 UTC snapshot had the lowest listing at 8s (3s 94c an hour
  before; 11s 50c at 02:26 UTC, back to 4s 15c two hours later: buyouts and relists), 9s 45c at 10:26 UTC (224
  gone that hour, 30 of them certain). The plan lists all 80 to sell at the lowest listing: 7g 18s after the cut at
  9s 45c against 1g 48s paid, if they sell there. Told the owner in chat at once; his last sync (21:32 UTC Nov 28)
  has the eggs and the shells in the mail.
- **What that jump did next (the sentence's first live case):** 9s 30c at 11:26 UTC with 2 sold, both certain;
  9s 24c at 12:26, none; 5s 19c at 13:26, six hours after the jump (the sentence had said "typically ended near
  5s 40c"); 4s at 15:26 and 16:26, under the 4s 50c target, so the plan holds the eggs again and says to list them
  at 4s 50c. One case, recorded as it happened; the two-day rerun on Nov 30 is the test.
- **He asked what stops a day of simulated trading on history, and whether better methods exist.** Answered in
  chat; the research program that came out of it is under Next.

## The owner's decisions (Nov 28, 15:48 Phoenix) and what was done
- **"Long term edge is THE POINT."** He rejected the review's suggestion to leave the wager and Arena work alone
  until riding. Build time goes to the long-term edge; first the learning loop's two soft spots (see Next).
- **"From now on mount is top priority."** His gold goes to riding and the plan keeps its pressure. The War Chest
  reopens when riding is bought and on nothing else (his answer: "Riding").
- **The shells: "Ok I'll sell asap."** `ledger/exits.yaml` records a wager he decided to close. The plan stops
  holding it and lists it as a `wager exit` sell at today's posting price, with what that nets against what he
  paid (35c at 21:26 UTC: 13c less each, -63s 75c in all) and, when the lowest listing sits more than a tenth under
  its median of the week, what waiting out the dip is worth. "Your wagers" says so on every screen. Sell lines now
  reach the game whole (they were cut at 160 characters).
- **"Apply your picks."** Research update 20261128-0757: 12 accepted (#01, #02, #07 to #12, #14, #15, #17, #18), 3
  ignored (#03, #04, #06). #05, #13 and #16 had no pick in the review and wait for him.
- **Fishing: "I have gadgetzan. I typically walk for an hour."** Facts about him, filed as findings
  R20261128-2309-02 (`owner.flight_paths`: a far water he can fly to loses the far-water handicap and its way
  there reads as a flight) and -03 (`owner.walk_minutes`: the walk line and the dashboard say what his hour pays).
  The code for both is in (`farming.fishing_plan`, `plan.walk_step`); they and the waters finding
  (R20261128-2146-01, -02) wait for his accept. Until the waters are accepted "On your walk" does not show.
- **A second raw snapshot a day: yes.** The first two snapshots of each market day are kept raw (`raw114_<day>` and
  `rawb114_<day>` in the `raw-YYYY-MM` release, each row with its snapshot time), so the sales estimate between
  them can be checked. First pair: the market day that starts Nov 29, 10:00 UTC.
- **The heartbeat:** he asked for a reminder (RUNBOOK "Scheduling"). Sent in chat on Sun Nov 29, 10:00 Phoenix,
  with the steps. Not done as of then: both cron lines unchanged; GitHub's own schedule had run 8 times since the
  morning of Nov 28 (4 collect, 4 Nixxle). Nov 29 had no gap over 40 minutes from 08:00 to 17:00 UTC only because
  the Mac stayed awake (36 of 45 collect runs were the Mac's).
- The applied picks produced one more finding, R20261128-2309-01: 14 reagents to inherit raid tags. Four of them
  (Big Bear Meat, Red Wolf Meat, Stag Meat, Buzzard Wing) are the meats pick #07 left untagged on purpose.
- Tests: 326, ruff clean.

## Reevaluation (Nov 28 evening): where things stand
- **The money:** gold 8g 2s (was 10g 18s in the morning; he bought 2g 71s of gear), riding needs 90g. Two real
  wagers, 3g 78s 46c in: 80 Small Eggs (paid 1s 86c each, lowest listing 2s at 21:26 UTC) and 500 Thorium Shells
  (paid 46c, lowest 35c, about 27c to make). Both in auction mail until Dec 27. Riding at 40 is not on track at
  today's income; income is measured from today (gold history, sales log, the new catch log).
- **Bet records fixed:** a bet is the purchase with its real cost (the mail's Amount Paid) plus the card he placed
  with that card's terms at the click (`ledger.load_autobets`, `ledger/placed_terms.yaml` for the first two, terms
  sent with Place from now on). `ledger.bet_book` feeds "Your wagers" on every screen (`plan.json: my_wagers`):
  held, paid, lowest, gain if sold now, break-even, the placed card, units sold and their result, the mail's last
  day. A card on an item he holds reads "yours x80, today's estimate" and is never offered again.
- **Exit advice:** the plan holds for the nearest of the placed card and today's event/scout estimates that pays
  back what he paid, says its chance, and says to keep a listing at the target when a day's deposit is under 1% of
  the sale (`plan.standing_listing`: the eggs yes, the shells no).
- **Fresh purchases are his business:** what he bought in the last three weeks that is neither a wager nor a flip
  is kept with what he paid and what posting would net (`ledger.recent_purchases`); it was being put on the sell
  list an hour after he bought it.
- **Fishing:** waters valued by catch shares (`farming._water_spots`, `config/gathering.yaml: fishing.waters`,
  empty until he accepts finding R20261128-2146-01), his own catch log (`catch` / `fish_away` events from the
  addon, `farming.catch_stats`), a walk line in "Your next 10 minutes" once the waters are accepted. New patch ops
  `fishing_water` and `fishing_set`.
- **The addon on the Mac matches main (7b26187) since 23:15 UTC**, every file read back and compared; it needs
  `/reload`. That brings the catch log, the false-cancel fix and the fishing icon. **The 21:21 UTC install had gone
  wrong:** WowGold.lua and Widgets.lua were written as intended, but QuestLog.lua and UI.lua landed as versions
  from Nov 27 and 28 (commits e9a3368 and b35fc2c): the files were committed within a second of being copied
  to the output folder, and the file-commit tool reads the session's stored copy of that path, which lags a few
  seconds and still held earlier installs. For two hours the game ran the new core with an old window ("Your wagers" rows and the newer plan
  pages were missing in game; no addon error was logged). **Installing from a session, from now on:** copy the
  files from `git show HEAD:` into a fresh output folder (a new name each time), wait about ten seconds, commit
  with `expectedMtimeMs`, then stage every addon file back and compare its sha1 with main. `mac/install.sh` does
  the same job from his Terminal.
- **Found, not fixed** (details and proposals in the review): the sales estimate can't tell a cancelled wall from
  a sale (two raw snapshots a day are kept from Nov 29 to check it); paper trades fill their whole size at the single
  lowest listing and a hit needs one unit sold; cards don't know what a crafted item costs to make (two guards
  tested on Nov 28's 81 cards, neither shipped); the addon doesn't say when a purchase is bigger than its card.

## Live (Goblin Ledger)
- **Data:** Blizzard API collecting all 7 houses (coverage line "5/24 snapshots · 7/7 houses · 0 errors"); the first
  API market day (Nov 27) closes at 10:00 UTC Nov 28 and writes the first `daily/` rows for every item on every house.
  Auctionator backfill Nov 6-27. Raw rows on a rolling 30 days (hourly in git, archive and raw release assets
  pruned by `archive.prune_old`); derived data kept; weekly `learn/intraday/` profile (docs/DATA.md "Retention").
- **Heartbeat:** GitHub's own schedule has fired three times in all (collect once, Nixxle twice, all on Nov 28):
  far too rarely to rely on. The Mac sync dispatches collect (~15 min) and Nixxle (~5 min) while awake. Owner
  option: cron-job.org (RUNBOOK "Scheduling").
- **Mac sync** (installed 07:54 UTC, `WowGoldSync/wowgold-sync.sh`, sha1 b6083cb9): random account aliases
  (`state/aliases.tsv`; old alias retired), token via a 0600 header file, and the hardened inert() check on the
  downloaded addon data file (no CR/NUL, no `--[` comment lines). Backups in `WowGoldSync/state/`.
- **Addon** (installed 08:43 UTC, every file matches main; needs `/reload`): 0.3.0 window + tonight's changes (bag
  slots/free per character, sell-line listing hours, scout rows show the exact config change, Arena v2 words,
  "no loss", untested odds note, whole hold lines, Bags at the lowest listing).
- **Wagers:** calibrated (docs/MODEL.md, `config/model.yaml`: shipped shape, fill and doubles maps to 5 days, cards
  past 5 days flagged untested); one card per item (others under `also`); forecasts are moves from their own level
  (a stale 12-hour level was read as today's price: the Thorium Shells event card promised +282%); paper trades cost
  the listing taken; War Chest exposure is what's still held (auto-bets close when sold; purchase twins dropped).
  War Chest paused until riding (`paused_until: riding40`).
- **Plan:** open wagers are held for their target until their date (with a warning when today's forecast can't
  reach it; two wagers on one item hold for the nearer target and name the other); sell lines give listing hours
  and deposit; farm values capped at 1.5x the 7-day median; Bags values at the lowest listing; bag-space step for
  the last-played character. `capital.play_money.max_open_bets` caps staked wagers (minus those running).
- **Arena v2** (docs/LAB.md): API prices only, 7 houses, 720 challengers in 23 families against matched twins,
  e-value Gladiators; waiting for 7 full API days (about Dec 5); v1 archived in `arena/v1/`.
- **Research:** update `20261128-0757.yaml` (18 pending: 15 red-teamed web findings + 3 data), GitHub issue #9.
  New ops `calendar_set_recurring` (validated), `gathering_set`; findings apply all-or-nothing; `set capital...`
  refused. The Faire rule `monday_after_first_saturday` exists (finding #15 proposes it).
- **Nixxle:** posts session notes from `docs/notes/` once; finding cards show exact changes; ambiguous `accept 04`
  asks which; decisions record "owner", never the Discord id.
- A final integration review (after ~40 commits landed in a few hours) found and fixed: a re-issued card could make
  the plan sell his shells under cost; the addon cut hold lines at 120 characters; the addon's Bags used the typical
  price. Hidden cards take no stake; stale YAML comments go with the value a finding replaces.
- **Resets** (12:00-12:45 UTC): the 10:26 spike alerts (Stonescale Eel 1s 74c to 14s 80c, Grave Moss 3s 42c to
  14s 50c) were real: one seller bought the cheap supply and relisted at one price (`analytics.resets`; ten such
  overnight, liquid ones undone within 1-3 hours, patterns.md #12). Spike alerts now say so and never send him
  farming for one; farm values count a reset item at its usual price; every reset and how fast it unwound is kept
  in `learn/resets/` (derived, for good). Not a ban wave: a ban wave leaves old listings, a reset new ones.
- Archive releases whose tag is deleted (GitHub turns them into drafts) are published again by the collect job,
  with the tag on current main: safe for the owner's tag cleanup after the scrub.
- **Arena v2 independent review** (landed 13:00 UTC, docs/LAB.md "Review"): fixed look-ahead through the item set,
  draws keyed by house and calendar day, daily scores written once (one e-value path), deposits at the game rule
  (60% a day, 5x on Blackwater), the hire finding's real e-BH bar, arbitrage capped by near-lowest supply. **Open
  and fixed in round 2 (13:20 UTC):** twins matched on distance to the vendor floor and on volatility, and copying
  a median exit as a share of their own price (the median-exit false passes are gone on two null worlds); a yearly
  budget for false hires (`promote.year_alpha` 0.10 in code DEFAULTS, LOND-style; a lone pass of five needs e of
  about 2,600, was 50); an id is tested once. Round 3: twins are drawn only from look-alikes whose supply can take
  the parent's money (challenger-to-twin exposure 1.51x to 1.37x; no false pass returns: highest e 6.4 on the null
  replays). Still open: Timekeepers' twins hold ~1.8x less (too few deep look-alikes); Pawnbrokers pass on random
  walks that drift under vendor (a real arbitrage there; real data rarely trades under vendor); the yearly budget's
  power cost is arithmetic only (a planted-edge run with evolved candidates would take hours).
- Tracked set: an incomplete day set (chosen by a run with no new snapshot) is chosen again by the next run with
  listings (today's was 376 curated items instead of ~1,300).
- **Flips you take yourself** (owner, Nov 28 afternoon): rule 3 now allows buttons he clicks. The AH panel's tall
  Search flips searches the flip watch list (items most often under the merchant floor, `learn/flips/`) in
  Auctionator capped at the merchant price; purchases under it become flip lots; a Sell flips button at a merchant
  sells only those. Trial threshold 1s (`flips.min_profit`); the addon is installed on the Mac (a full game restart
  loads the new file). The watch list starts empty and fills as hourly snapshots find flips.
- Tests: 303 that night (`pytest -q`), ruff clean; CI green on every push.

## Waiting on the owner
- [x] Research update 20261129-2001 (issue #10): closed Nov 29 as replaced by the sweep's groups (above).
- [x] (accepted Nov 29, 59a614d) Fishing, four findings (one yes covers them): the waters (R20261128-2146-01: "On your walk" moves from the
      Desolace coast to the Barrens oases, about 21s against 8s 69c per 10 minutes), Winter Squid's season (-02),
      his Gadgetzan flight path (R20261128-2309-02) and his hour-long walks (-03). His Nov 28 answer gave the two
      facts but did not say "accept", so nothing was applied on his behalf.
- [x] (both accepted Nov 29, 59a614d) Two judgment calls of 20261128-0757 were open: #13 (vendor when the AH pays under 1.3x the merchant,
      now 1.16x) and #16 (a spring 2027 update on Mar 3). The session's lean: accept #13, ignore #16.
      (#05 accepted Nov 29; R20261128-2309-01 replaced by R20261129-2144-11 the same day.)
- [ ] Post the shells (decided; the click is his). The eggs: the plan lists all 80 at the lowest listing, never
      under their 4s 50c target (1s 92c a day in deposit, back when they sell); at a just-jumped price the line
      says it may sit. Both come out of the mail before Dec 27.
- [x] `/reload` (the addon files were replaced at 23:15 UTC on Nov 28; only existing files changed, so his login
      on Nov 30, session start 17:25 UTC, loaded them). No catch is logged yet: he has not fished since.
- [x] The private repository `poetac/wowgold-lab`: created by the owner on Nov 30; the lab is in it.
- [ ] The heartbeat: reminded with the steps on Sun Nov 29, 10:00 Phoenix (his commit is what registers the
      schedule, so a session must not edit the two workflow files for him).
- [x] Research update 20261128-0757: his picks applied ("Apply your picks", Nov 28): #14 lowers the Grave Moss
      estimate from about 34s to about 25s per 8 minutes.
- [x] Keep the day's first two raw snapshots: yes (Nov 28).
- [x] "yes scrub" (owner, 04:40 Phoenix Nov 28): main's history rewritten with git filter-repo (the two WoW
      account folder names and the old reversible alias replaced; identical tree, 163 commits, force-pushed with
      lease); the data branch squashed to one commit by the collect job's first weekly squash (11:58 UTC), with a
      derived-only backup on `backup-2026-11`. **Still holding old commits, which the session could not change
      (blocked): the branch `weekly-squash` (merged; delete it), the tags `archive-2026-11` and `raw-2026-11`
      (point at the old main commit 9c4eb0e; the scrubbed twin with the same tree is 10a5328), and the Dependabot
      PR refs #3-#8 (only GitHub Support can drop those and the cached views).** Sent him a one-line Terminal
      command that moves both tags to 10a5328 and deletes the branch; deleting the tags is also safe now.
- [ ] `/reload` in game; train Expert Herbalism; check Auctionator's selected duration (8 h vs 24 h).
- [ ] **A heartbeat that survives the laptop sleeping** (was "optional"; on Nov 30 the ticks came 45 to 60 minutes
      apart from 3:33 to 7:06 am Phoenix and no snapshot was lost, once by twenty minutes): the Windows heartbeat
      (`windows/README.md`, one line in PowerShell, the PC stays on), or the cron-job.org dispatch in the RUNBOOK.
      An hour without a run is a snapshot lost for good.
- [ ] Bank alt (planned today): keep it at level 25 or lower if it may farm Frilled Lichen.
- [ ] Flip trial: after a week or two, look at `flips` in Discord (bought, sold, profit per item) and raise
      `flips.min_profit` from 1s to what pays for the taps.
- [x] Arena trial lengthened to 24 weeks (`promote.expire_days` 168) and the deposit setting corrected to the game
      rule (`game.fees.deposit_fraction_24h` 0.60, which the Arena now reads; Blackwater 5x): owner in chat, Nov 28
      09:09 Phoenix, applied as research update 20261128-1613 (both accepted, logged in decisions.jsonl).

## Next
- **The learning loop first** (owner, Nov 28: the long-term edge is the point). In order:
  1. ~~Card chances that swing hour to hour~~ Done Nov 29: it was the newcomer's chance shown to a holder (above).
     Still open from it: the holder's chance is not graded by the odds check, and a "hit" is the lowest listing
     touching the target for one hourly look, not his 80 units selling there (item 2 is the same question).
  2. ~~Paper trades: fills and hits~~ Done Nov 29 (rules 2, above). Still open from it: a hit leans on the hourly
     sales estimate (item 3), and a card's simulated chance knows nothing about size. An OPEN trade is still marked
     at the lowest listing of the moment, which a buyout and relist inflates: 279 Lightning Eel bought near 12c
     read +14,498% on Nov 29 with 27 units listed at 19s 80c (the averages cap any trade at +200%).
  3. ~~The hourly sales estimate split into certain and the rest~~ Done Nov 29 (`sold_sure`, `wowgold sales-check`).
     Next from it, once pairs exist (Nov 30): run the check on several days, see what share of `sold_lo` is certain
     and how much of the rest leaves in walls or comes back repriced, then decide whether a hit should need certain
     sales, and whether reprices leave `sold_lo`.
  4. ~~"Costs N to make" on a crafted item's card~~ Done Nov 29 for the dashboard and Discord; the game's rows with
     the next addon update.
  5. The addon says when a purchase is bigger than its card.
- **Research on the seven houses** (owner, Nov 29: "what is stopping you from ... simulating trades on historical
  markets"; the answer was that history is short, so use the other houses and short horizons). Started with
  `research/studies/2026-11-29-relists-and-dumps.md`. Next, in order:
  1. The same study over a full week (Nov 28 to Dec 4, archives are kept 30 days), split by hour of day; then
     refresh the numbers in `plan.JUMP_STUDY` or drop the sentence if they do not hold.
  2. The bargain rule on its own definitions (`betting.is_snipe`, a week's anchor): the study's dumps with the
     most on the table made nothing more than half the time, and `bargains` ranks by profit.
  3. An open paper trade marked at a just-jumped lowest listing (item 2 above): mark it at `jump_from` while
     `analytics.jumps` shows a jump, and see what the averages do.
  4. ~~`wowgold sales-check` on the first raw pair~~ Done Nov 30 (top section): 21% of the units counted as sold
     were certain, 9% by value. Next: the same on every day's pair, and a per-good reading (which goods' `sold_lo`
     is mostly walls leaving), before any number that rests on `sold_lo` is used to size a purchase.
  5. A listing that rests above the market until a buyout takes it. The plan already says to keep the eggs listed
     at their target "to catch a spike while you're away", and on Nov 28-29 three buyouts in one day would each
     have taken a listing at 1.5x the usual low. For a seller who is at the house once a day this may be the edge
     the jump study points at: measure, per item, how often a jump reaches 1.3x, 1.5x and 2x the usual low within
     24 hours (the archives have every house), against the deposit a day costs. Nothing changes in the plan until
     that is measured.
- Done (10:28 UTC Nov 28): the first API market day (Nov 27) closed cleanly. `daily/<house>/2026-11.csv` for all 7
  houses (4,490-7,217 items a day; 0.37-0.61 MB a house-day, so about 19 MB for the biggest month file, well under
  the 40 MB warning), `learn/book/114/2026-11-27.csv.gz` (9 KB), the `archive-2026-11` release (7 hourly files,
  185-418 KB) and `raw-2026-11` (2.3 MB), no errors or storage warnings, data branch 16 MB. That first day had only
  8 snapshots; watch the size of a full day. Long term the tree grows by about 25 MB a month once closed months are
  gzipped: fine for a year, worth revisiting after that.
- `static/items.jsonl` / `recipes.jsonl`: API lines now carry `fetched`, are refreshed after 25 days and expire after
  30 (`metadata.compact_static`, daily). Watch the first refresh wave around Dec 22 (3,842 items, 600 per run).
- Refit the calibration on API-era cases (`python -m wowgold.calibrate fit --shape shipped`) once 2-3 weeks are
  gradable; `calibrate.find_refit` proposes it when the live odds check drifts. (Simulated and paper buys both cost
  the listing taken since tonight.)
- Forecast scoring on backfill-only items compares market days with Auctionator's UTC days (money review #9, low).
- Dec 9-16: raid unlock event study (scheduled session Dec 16); compare with finding #04's smaller-bump prior.
  In the same session: `WOWGOLD_DATA=<copy> python research/studies/run_up_before_the_raids.py --score` (agenda
  E1) and its verdict into the agenda's table and log.
- **From the curated list sweep (Nov 29 afternoon):**
  1. A set view for quest sets (the owner's idea): per set, the cost of a full set at the lowest listings, the
     piece with the fewest days of supply (copies listed over copies sold a day), and an alert when one piece
     falls under a day of supply while the rest hold a week. The pieces are tracked hourly from Nov 30.
  2. Rerun `research/studies/power_leveling_goods.py` with later windows (first in the Dec 16 session). A rise of
     10% or more in the leveling groups over three weeks while the rest stays flat is the evidence for a positive
     `profession_leveling` drift; if the gap in day-to-day swing closes, the `multi_profession` tag goes.
  3. Gear and recipes are on the list at the owner's choice. Their sales figures count relistings: once the raw
     snapshot pairs can tell a sale from a relist (`wowgold sales-check`), check their paper trades first.
  4. `universe.auto_tags` gives every "Parts" trade good `endgame_crafting` whatever its level (copper bolts).
     Give parts under item level 45 `profession_leveling` instead, as the curated lines now do.
  5. Not confirmed for Forever, and worth a look when the raids open: whether camp buffs (Fish Bowl: +8% stats
     for an hour) work inside raids, whether the Blasted Lands buffs do, and whether the e'ko hand-ins exist.
     The lines carry no raid tag where nothing confirms it.
  6. The undeciphered scrolls ("Scroll: ...", 13 on the list): what they decipher into and who can do it was not
     checked. His alt is a mage.
  7. (Done Nov 29 evening: `anomalies.detect(merchant=)`.) A spike alert on a good a merchant sells is noise: on Nov 29 the plan's headline alert was "Skinning Knife
     spiked to 400.0x" (one listing at 99s 99c against a 25c median; he holds 2). Nobody pays that with the
     merchant next door: make such alerts quiet, or drop them.
  8. GitHub issue #10 was left open (a session does not close his issues); every finding in it is decided, so
     closing it runs `research-apply` with nothing to do.
- From the Nov 29 research session (code, for a session; nothing here changes config):
  1. ~~`analytics.market_view`: `turnover_day` multiplies the estimated sales by the latest snapshot's price~~
     Done Nov 29 afternoon: the window's median price, or the latest when lower.
  2. `research.find_runup_checks` takes its base from hourly rows in the three days before a ramp starts, so it
     never judges the Dec 9 run-up of raid consumables, the raid roles or fire resistance (ramps from Nov 24;
     hourly rows from Nov 28). Fall back to the daily rows, comparing like with like (the scans' lowest listing
     against `min_med`), and it can speak on Dec 1-8.
  3. The Faire tag: drop turn-ins spiked at the first Faire, crafted ones did not; the tag needs a split (no patch
     op removes a tag). Next Faire: Dec 7, Mulgore.
  4. Small Eggs' lowest listing went from about 2s to about 4s on Nov 28-29, 16 days before Winter Veil; the prior
     expects no rise before Dec 16 (a one-day ramp to a peak on Dec 17). Watch whether it holds through the week
     before proposing an earlier run-up.
- Arena opens about Dec 5: watch the first season; Discord/addon words assume the v2 score ("edge over twins").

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
- **Scheduled for 10:45 UTC Nov 30 (3:45 am Phoenix), in the same session:** the first natural day boundary under
  the clock-based close (Nov 29 closed on all seven houses, no doubled rows, archives uploaded after the close);
  `wowgold sales-check` on the first raw snapshot pair; the jump and dump study rerun on two days, to see whether
  the numbers behind the plan's sentence hold (if not, the sentence comes out).
- 04:54 UTC Nov 28: has the collect cron fired? If not, disable/enable the workflow to re-register it.
- 06:30 UTC Nov 28: did tonight's four setup steps land (secrets, Pages, Discord, Mac sync)? Then the first-real-data
  checks (ROADMAP item 2) and a short report to the owner.

## Scheduled Claude sessions (created 2026-11-28)
- **wowgold weekly research**: Sundays 12:38 Phoenix. Web research + data findings + event studies for events 5+
  days old, validated in a scratch copy, one research-update issue, short summary to the owner. The Actions
  `research` workflow moved to Monday as a fallback and skips itself when a session update from the last 3 days exists.
- **wowgold raid unlock study**: once, Dec 16, 2026 13:10 Phoenix: the Dec 9 unlock event study.
- **wowgold daily study** (created Nov 29): every day 2:47 pm Phoenix, last run Dec 16 (it turns itself off after):
  reruns `research/studies/reagents_and_products.py` on the new archives and works `research/AGENDA.md` (S1 when
  its raw pair exists). Since Nov 30, at the owner's word, it then runs the private lab's daily block (the board's
  forward day, the frozen posting rule's test day) and pushes to `poetac/wowgold-lab`; nothing of that comes here.

## Open questions for the owner
- None open. The owner has made no bets yet (tabula rasa, Nov 28): `ledger/bets.yaml` is empty; suggestions are
  paper-traded automatically. The Nov 27 cut-off message is to be ignored (owner's request).
