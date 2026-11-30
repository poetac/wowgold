# Research agenda: connections that could be an edge

The owner, Nov 29, 2026: "Finding an edge is the game we are playing." This file is the running list of ideas about
how prices are connected, each with the test that would show it, what the data said so far, and what gets built if
it holds. A session that studies the market reads this first, works the top open item, and writes its reading here.

## Rules for every test
1. **Say the test before running it.** A new idea gets a line here (what is compared with what, over which
   horizon, what result would count) before any number is looked at. Readings are appended, never rewritten.
2. **Compare like with like.** An item is compared with the same item on the other houses at the same time, or with
   its own earlier price from the same source. Each house's own level and each day's drift are taken out.
3. **Hold something out.** Fit on six houses and score on the seventh, or fit on some days and score on others.
   A result that only shows in the fit is not a result.
4. **Ranges, not points.** Every number carries a 90% range from resampling whole items (or whole days).
5. **Derived numbers only in the repository.** The hourly archives are read from a directory outside it.
6. **Assumptions are the owner's.** A supported result becomes code with tests when it only measures or shows
   something; when it would change what the forecasts or the plan assume, it goes to him as a finding
   (docs/RUNBOOK.md), and nobody applies it for him.

## The bars
- **Supported**: on at least 5 full market days pooled, the 90% range excludes zero, and the held-out ranking is
  positive on at least 6 of 7 houses and on house 114. For something added to another predictor: the held-out rank
  correlation improves by at least 0.02 on at least 5 of 7 houses.
- **Tradeable**: bought at the base price and sold at the outcome price after the 5% cut, the median result is above
  zero and more than half win, on days that were not used to choose the threshold.
- **Dropped**: after 10 full days the range still includes zero and nothing improves held out.

## How to run
```
mkdir -p /tmp/arch && cd /tmp/arch        # an empty directory outside the repository
# every h<house>_<day>.csv.gz of the monthly releases archive-YYYY-MM (the repository is public):
#   https://github.com/poetac/wowgold/releases/download/archive-2026-11/h114_2026-11-28.csv.gz
git -C <repo> fetch origin data && git -C <repo> worktree add /tmp/ds origin/data     # or refresh an existing copy
PYTHONPATH=src python research/studies/reagents_and_products.py --archives /tmp/arch --data /tmp/ds --out /tmp/rp.json
```
A market day starts 10:00 UTC; its archive is uploaded when the day closes. The script uses every full day it
finds: state in the day's first 6 hours, base in hours 6 to 8, outcome in the last 4 hours of the same day and
1, 2, 4 and 7 days later. The longer horizons fill in by themselves as days are added.

## Open ideas, in working order

| id | idea | test | first reading (one day: Nov 28, seven houses) | status |
|---|---|---|---|---|
| H7 | A price out of line with the same item on the other houses comes back | X1 | 28% of the gap closed in about 15 hours (25% to 32%); held out it ranked the moves on all 7 houses (0.33; house 114: 0.30). Buying what is 20%+ below the other houses beat the cut in 44% against 25% for any liquid item, with the median exactly at the cut (the price had not moved yet) | supported for one day; not yet tradeable |
| H5 | An item's own listed quantity says where its price goes | L3, X1 | Quantity up 10% during the morning: 0.8% lower by night (0.6% to 1.1%). Up 30%+: the price rose in 35% against 41% when the quantity held. Quantities alone ranked the held-out moves at 0.18 on all 7 houses; with the price gap 0.33 becomes 0.34 (house 114: 0.30 becomes 0.33) | supported for one day, small |
| H9 | Supply and prices have a daily tide | C1 | Listed quantity: lowest near 14:00 UTC (7 am Phoenix), highest near 05:00 UTC (10 pm), 43% apart; the houses agree (0.93). Sales an hour: about 3% of the day at 11:00 to 15:00 UTC, about 5% at 01:00 to 06:00 and 20:00 UTC. Prices, with the day's drift taken out: about 5.5% higher at 16:00 to 19:00 UTC than at 05:00 UTC, and the houses agree only loosely (0.47) | quantity: supported; price: one day, open |
| H3 | Cost push: reagents got dearer, the product follows | L2, D1 | Where the reagents are 10% dearer than elsewhere the product gained 0.5% in 15 hours beyond its own move (0.0% to 0.9%); held out it added nothing (0.332 against 0.331). House 114's daily scans: no verdict (3 days: -0.18, range -0.44 to +0.09) | not shown at 15 hours; open at 1 to 7 days |
| H4 | Demand pull: the product got dear, its reagents follow | L2, L3, D1 | Product 10% dearer: reagents +0.2% in 15 hours (-0.1% to +0.4%). Per reagent, the state of its products added nothing held out (0.24 fell to 0.20). The hint from the scans (reagents +2.0% in 3 days after a 15% product jump) is now +1.4% (-0.1% to +3.3%) | not shown at 15 hours; open at 1 to 7 days |
| H6 | The reagent's listed quantity says where the product goes | L3 | Twice the reagent listed: product 1.4% lower (0.0% to 2.7%) | weak; open |
| H2 | A fat or thin crafting margin closes, and the product does the closing | L2 | Margin 10% fatter than elsewhere: product -2.2% (1.8% to 2.5%), reagents +0.7% (0.3% to 1.0%). Fattest tenth: product -14%, fell in 72%. Thinnest tenth: product +5%, rose in 57%. It is each side coming back to its own norm (H7), not one side pulling the other | supported for one day |
| H1 | Reagent cost sets the level of the product | L1 | Across houses a recipe 10% dearer shows as 3.4% in the product (2.8% to 4.1%), 6.5% once hour-to-hour noise in the cost is corrected (5.2% to 7.8%). 53% of crafted goods sell under their reagents | supported; a level, not a signal |
| H8 | Goods named by a Craftsman's Writ have demand of their own | W1 | The 135 named goods sell twice as much as the other goods of their professions (1.7x to 2.5x) at margins 10% fatter (4% to 17%). On houses where the writ is listed more, the good sells more but is cheaper: busy professions, not proof that writs cause it | connection real, cause open |
| B1 | The two factions of his realm: a move on one house comes before a move on the other | B1 | 1,259 items liquid on both, 27 hours, 6-hour steps. House 114 (Horde) followed house 111 (Alliance): 5% of the Alliance house's last 6-hour move showed up on his house in the next 6 (2% to 10%), while a house of another realm (113) said nothing (-1%, range -5% to +2%). The reverse did not show (111 after 114: -1%, range -4% to +2%). The gap between the two closes from both sides, his house moving more (22% of it in 6 hours against 13%) | a small lead on one day; open |
| H10 | Goods used to power-level professions rise once players reach the level cap | research/studies/power_leveling_goods.py | Nov 8 to 28: they held their price (+2%) while raid consumables fell 32%; no rise yet | open: rerun Dec 16 (scheduled) |

## Next tests (stated now, not yet run)
- **S1 The buyer's order on a second raw pair.** (Stated Nov 30; the pair of market day Nov 30 is in the release
  `raw-2026-11` after 10:00 UTC on Dec 1.) The sales count walks a good cheapest first and, at an equal price,
  newest first from market day Dec 1. That order was read off one hour (house 114, Nov 29, 10:26 to 11:26 UTC:
  391 goods with a certain fill, 0 of 3,727 cheaper listings unchanged, 1,218 of 1,218 newer listings at the
  fill's price gone, 155 of 2,946 older long-dated ones gone). `research/studies/buyers_order.py` is the same
  check for any pair. The bar, written before a second pair existed: under 1% of cheaper listings unchanged, 95%
  or more of the newer ones gone, and the older long-dated ones gone at under a third of the newer ones' rate.
  If the first two fail, the new series is not used until the walk has been looked at again.
- **E1 Does a rise already made count against an event's lift?** (Stated Nov 30; scored on or after Dec 9 with
  `research/studies/run_up_before_the_raids.py --score`.) The forecast puts the rest of an event's ramp on top of
  today's level, whatever the good has done since the ramp began. Small Eggs showed what that can do: the Winter
  Veil target went 5s 94c, 12s 55c, 20s 05c on three mornings as the price rose. For the Dec 9 raids, on house 114,
  commodities, lowest listings: x = a good's rise from the scans of Nov 22 to 25 to the first half of Nov 30;
  y = its rise from the second half of Nov 30 to the 24 hours before Dec 8, 15:00 UTC (the two halves share no
  hour, so an error in "today's price" cannot make a slope). The slope of y on x among the 186 goods whose raid
  tag peaks the day before the unlock, against the 139 with no raid tag; 90% ranges from resampling goods. x is
  frozen in `research/studies/data/run_up_2026-11-30.csv` and is not computed twice.
  The rule, written before any outcome: **anchor** (count the rise against the lift, as a finding) if the raid
  slope is -0.5 or lower with its range under -0.25 and the range of raid minus control is under zero; **every good
  comes back** (shade every forecast's level, as a finding) if the control slope is -0.25 or lower with its range
  under zero; **dropped** if the raid slope's range lies inside -0.25 to +0.25; anything else is undecided and the
  same test runs at the next event that has a prior.
  Where things stand on Nov 30: since Nov 22 to 25 the raid group is 5% above the goods with no raid tag, where
  the prior says 7% by now; 23% of it already stands above its whole lift and 43% below where it started. The
  lowest listing of the same good differs by 8% (median) between the two halves of one day.
- **F2 What did the people who reset a market make?** (The owner's idea, Nov 29: buy out a good's whole stock and
  relist it much higher.) For every buyout-and-relist found on the seven houses (`analytics.resets`, and the same
  rule run over the other houses' archives): what the units bought cost, what then sold at or within 10% of the
  relist price before the lowest listing fell back under it, after the 5% cut and a 24-hour deposit on what was
  left. Split by how fast the good sold before (units a day) and by how thin its book was (listings). It counts
  for resetting thin goods if, among goods selling under 20 units a day, the median reset ends above zero and more
  than half win, on at least 30 resets. What is already known points the other way for goods that sell: a jumped
  price sold nothing for six hours in 51% to 87% of cases and was back near 1.3x within six hours.
- **F3 Selling into someone else's reset.** After a reset on a good, what does a holder who lists at once at the
  lowest listing sell in the next three hours, against one who waits six? Same events as F2.
- **H7, H5 at 1, 2, 4 and 7 days.** The same script as days are added. For H7 also the half-life of a gap, and
  whether the part that never closes belongs to the house (the neutral houses 116 and 117 keep 15%).
- **H7 against his own house's history.** Does the gap to the other houses still rank the moves once the item's
  own 7-day median on its house is known? Needs 8 days of API history.
- **H3, H4 with daily medians.** The 15-hour window is noisy for costs. With day-over-day medians per house the
  cost push and the demand pull get their fair test at 1 to 7 days, by profession.
- **H9 with a week.** Read `learn/intraday/` (the pipeline writes one profile a week) or 7 archives: is the price
  tide there on weekdays, and does it survive taking out each day's drift without the straight-line shortcut?
- **B1 The two factions of his realm.** Houses 111 (Alliance) and 114 (Horde) share players through 117. Does a
  move on one lead the other by hours? Test: the other house's change over the last 6 hours against this house's
  next 6, items priced on both, each hour of the day. (First run Nov 29, in the table. Next: the same over 5+
  days, by kind of item, and at 3 and 12 hours; then whether house 117's listings say which goods are crossing.)
- **B2 Goods that move together without a shared tag.** Cluster the daily moves of liquid items over 14+ days;
  list pairs that move together and share neither a recipe nor a tag.
- **B3 What follows a "supply fell" alert.** The plan raises them; score each against the price 1 and 3 days on.
- **H8 in time.** Does a jump in a writ's listings come before a rise in the sales of its good on the same house?

## What gets built when a bar is met
- **The flip board** (owner, Nov 29: "an interface for executing quick flips ... a fast paced desktop session").
  His decisions: in game, in the addon; on paper until riding is bought, real stakes after (merchant-floor flips
  stay real: they cannot lose); every buy and post his own click in Auctionator's windows (rule 3). The pipeline
  does the homework (each good's usual price, the most to pay, how many units an hour the market takes, the
  merchant floor) and syncs it; the addon compares that table with his live Auctionator scan, because hourly API
  data is an hour behind the competition, and lists the flips; one click opens Auctionator's search. Every flip
  shown is scored on paper. Order, by evidence: fresh dumps first (the swarm's jump family, once it has sat the
  exam), selling into others' resets second, resets of thin goods only if F2 supports them.
- H7: the other houses' price beside every item, used by the sell lines (wait when the house is cheap, sell when it
  is dear), and an Arena family that buys what is cheap against the other houses, scored against its twins.
- H5, H9: a posting hint in the plan (when the listed quantity is at its low, how long to list).
- H3, H4: the weekly research update already proposes `forecast.cost_push` when costpush.py's study is proven;
  the proposal goes to the owner.
- H8: a tag for writ-named goods on the curated list, as a finding.

## Log
- 2026-11-29: first run of `reagents_and_products.py` (7 houses, market day Nov 28; write-up in
  `research/studies/2026-11-29-reagents-and-products.md`). Readings in the table above.
- 2026-11-29, later: B1 run as stated (test `B1_factions` in the script). The Alliance house led his by a little;
  the reverse and a foreign realm's house did not. Row B1 added to the table.
- 2026-11-30: E1 stated and its x frozen (409 goods: 186 raid, 84 raid goods that peak later, 139 with no raid
  tag). A first idea, taking the lowest week since Nov 8 as the base, was thrown out before any outcome: mid-
  November's lows on level-50 goods are the Blackmaw farm's (`research/history/analogs.yaml`), so the rise from
  them is recovery as much as anything, and the daily rows' market price overstates moves on deep books.

