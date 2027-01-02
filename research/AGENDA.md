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
7. **Sequential looks and day-level ranges** (Dec 2, 2026; for tests stated from now on, never retrofitted to a
   test or a reading above). With a handful of market days the day is the unit that repeats least: every item on
   a day shares its weather, so a range from resampling items can exclude zero while the number moves by its own
   size from one day to the next. A test stated from now on writes down, before its first number, its per-day
   reading, and reports beside rule 4's range the day-level ones of `wowgold.research_stats.day_cluster_ci`
   (items and days resampled together, and a t-interval on the per-day readings). Its bar is met only when the
   day-level range excludes zero too. A test that will be read every day also states a scale that bounds its
   per-day reading and the direction that counts; `sequential_verdict` then reads it as an e-value that stays
   valid however often it is looked at (a reason to look, not a result: the bars still decide). Before a test is
   run on few days, `research/studies/days_needed.py` says roughly how many days its reading needs. The swarm's
   scorer reports the same for a model with `harness.py --ranges`: the t's with the hours' overlap counted, the
   ic and the beyond-known reading against the same scores handed to other items (`ic_item_swap`,
   `ic_binned_item_swap`), and one ic per market day.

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
PYTHONPATH=src python research/studies/what_resetters_made.py --archives /tmp/arch --data /tmp/ds --out /tmp/f2.json   # F2, F2b
```
A market day starts 10:00 UTC; its archive is uploaded when the day closes. The script uses every full day it
finds: state in the day's first 6 hours, base in hours 6 to 8, outcome in the last 4 hours of the same day and
1, 2, 4 and 7 days later. The longer horizons fill in by themselves as days are added. The second script joins a
house's days and follows every reset for 24 hours, so each new archive gives the day before its outcome.

## Open ideas, in working order

| id | idea | test | first reading (one day: Nov 28, seven houses) | status |
|---|---|---|---|---|
| H7 | A price out of line with the same item on the other houses comes back | X1 | 28% of the gap closed in about 15 hours (25% to 32%); held out it ranked the moves on all 7 houses (0.33; house 114: 0.30). Buying what is 20%+ below the other houses beat the cut in 44% against 25% for any liquid item, with the median exactly at the cut (the price had not moved yet) | two days: holds (31%, held out on 7 of 7). One day later 37% closed and the purchase reached the line of its bar, both ranges across it (one pair of days). Supported needs 5 days; not yet tradeable; **Dec 5, four days** (Nov 28 to 30, Dec 2): 31% closed the same day (30% to 34%), 40% a day later (37% to 43%, three pairs); held out 7 of 7 to 4 days (114: 0.30). The purchase a day later, three pairs: 51% won (48% to 52%), median +0.3% (-1.2% to +1.7%), weaker than the first pair. One more full day for Supported; not tradeable; **Dec 5 evening, five days (Nov 28 to 30, Dec 2, 3): Supported.** 31% closed the same day (29% to 33%), 39% a day later (36% to 41%, four pairs); held out 7 of 7 at every horizon (114: 0.29 same day, 0.27 a day later). The purchase a day later, four pairs: 50% won (48% to 51%), median -0.3% (-1.7% to +1.0%): not tradeable. Built: the other houses' price beside every item (crosshouse.py); the sell switch is a finding; **Dec 6, seven days** (Dec 5 added): 31% closed the same day (30% to 33%), 39% a day later (36% to 41%, five pairs), 41% a week later (37% to 45%, the first pair, Nov 28 to Dec 5); held out 7 of 7 at every horizon (114: 0.30 same day, 0.26 a day later, 0.28 a week later). The purchase 20%+ under: a day later 49% won (47% to 50%), median -1.0% (-2.1% to 0.0%), weaker again; 2 days 50% (48% to 53%), +0.3% (-2.0% to +2.0%, three pairs); a week later 63% won (60% to 66%), median +14% (+10% to +19%) against any liquid item's 43% and -4.6%, one pair whose base (Nov 28) is the day the line was chosen on, so in the fit: a lead for the week horizon, not tradeable; **Dec 7, eight days** (Dec 6 added): 31% closed the same day (30% to 33%), 39% a day later (37% to 41%, six pairs), 37% at 2 days, 39% at 4 days, 38% a week later (35% to 42%, two pairs); held out 7 of 7 at every horizon (114: 0.29 same day, 0.26 a day later, 0.28 a week later). The purchase 20%+ under: a day later 50% won (48% to 51%), median -0.1% (-1.3% to +1.0%; goods and days -2.8% to +2.1%), the base day Dec 5 alone +4.2% (56% won) after four falling days; 4 days 55% won, +3.8% (+1.8% to +5.9%; goods and days +0.2% to +6.9%, three pairs); a week later 62% won, +13% (two pairs), the first held-out base day of X7 (Nov 29) +12.6% (60% won) against any liquid item's -4.4%: one of the five X7 needs, no verdict; **Dec 11, nine days** (Dec 10 added; it only adds pairs at the same day, 4 days and a week, since Dec 11 has not closed): 30% closed the same day (29% to 32%), 40% at 4 days (38% to 44%, four pairs), 40% a week later (37% to 43%, three pairs); held out 7 of 7 at every horizon (114: 0.29 same day, 0.25 at 4 days, 0.24 a week later). The purchase 20%+ under: 4 days 54% won, +3.5% (+1.9% to +5.7%; goods and days +1.1% to +6.9%, four pairs; base Dec 6 alone +2.8%, 53% won); a week later 58% won, +8.4% (+5.6% to +12.0%; goods and days +1.8% to +15.0%, three pairs), weaker than at two pairs: X7's second held-out base day (Dec 3, sold Dec 10, inside the raids' first days) was flat, -0.1% (50% won) against any liquid item's -5.0% (39% won). Two of the five X7 needs, no verdict; **Dec 12, ten days** (Dec 11 added: new pairs at the same day, a day later (base Dec 10) and a week (base Dec 4)): 29% closed the same day (27% to 31%), 37% a day later (35% to 39%, seven pairs), 38% a week later (35% to 42%, four pairs); held out 7 of 7 at every horizon (114: 0.29 same day, 0.26 a day later, 0.25 a week later). The purchase 20%+ under: a day later 47% won, -2.9% (-3.9% to -1.7%; goods and days -5.0% to +1.1%), base Dec 10 alone -15.9% (29% won) against any liquid item's -19.2% (19% won), the worst day yet for both; a week later 55% won, +5.4% (+3.2% to +7.8%; goods and days -1.5% to +13.0%, four pairs), weaker again: X7's third held-out base day (Dec 4, sold Dec 11) lost, -3.0% (46% won), against any liquid item's -6.5% (33% won). The three held-out days pooled: +2.2% (goods and days -2.8% to +9.8%). Three of the five X7 needs, no verdict; **Dec 15, twelve days** (Dec 14 added; new pairs at the same day, 2 days (base Dec 12), 4 days (base Dec 10) and, by the sale-day amendment, a week for base Dec 6 (sold Dec 13)): 28% closed the same day (27% to 30%), 37% at 2 days (35% to 40%, five pairs), 38% at 4 days (34% to 41%, five pairs); held out 7 of 7 at every horizon (114: 0.30 same day, 0.26 at 2 days, 0.27 at 4 days). The purchase 20%+ under: 2 days 51% won, +0.5% (goods and days -1.7% to +2.6%), base Dec 12 +1.6% against any liquid item's -5.5%; 4 days 50% won, -0.1% (goods and days -5.0% to +5.5%), weaker than at four pairs (+3.5%): base Dec 10 (sold Dec 14) -10.3% (36% won) against any liquid item's -16.3%. X7's fourth held-out base day (Dec 6, sold Dec 13) lost, -2.0% (48% won), against any liquid item's -5.1% (35% won): it beat the control on 4 of 4, but the four pooled are +0.9% (goods and days -2.7% to +6.5%; t on the days -6.7% to +10.4%), across zero. Four of the five X7 needs, no verdict; **Dec 16, thirteen days** (Dec 15 added, 23 of 24 hours; new pairs at the same day, a day later (base Dec 14) and 4 days (base Dec 11); none at 2 days or a week, whose base days Dec 13 and Dec 8 are not full): 28% closed the same day (26% to 30%), 35% a day later (33% to 38%, eight pairs), 38% at 4 days (35% to 41%, six pairs); held out 7 of 7 at every horizon (114: 0.30 same day, 0.27 a day later, 0.27 at 4 days). The purchase 20%+ under, weaker at both new horizons: a day later 46% won, -3.2% (-4.3% to -2.0%; goods and days -5.0% to +0.7%), base Dec 14 -5.0% (44% won) against any liquid item's -7.6% (28% won); 4 days 49% won, -1.3% (-2.5% to +0.2%; goods and days -5.0% to +4.3%), base Dec 11 (sold Dec 15) -5.0% (43% won) against any liquid item's -9.4% (29% won). It beats the control on every new base day and loses money on each. X7 unchanged (four held-out days, +0.9%); its fifth, Dec 10 (sold Dec 17), goes to the Sunday run |
| H5 | An item's own listed quantity says where its price goes | L3, X1 | Quantity up 10% during the morning: 0.8% lower by night (0.6% to 1.1%). Up 30%+: the price rose in 35% against 41% when the quantity held. Quantities alone ranked the held-out moves at 0.18 on all 7 houses; with the price gap 0.33 becomes 0.34 (house 114: 0.30 becomes 0.33) | two days: holds on its own, small; adds nothing to H7 held out (better by 0.02 on 0 of 7 houses); fades a day later; Dec 5, four days: 0.9% lower the same day (0.7% to 1.1%), 0.5% a day later (0.3% to 0.8%); adds to H7 on 1 of 7 houses the same day, 0 a day later; Dec 5 evening, five days: 0.8% lower the same day (0.7% to 1.0%), 0.5% a day later (0.3% to 0.7%), 0.7% and 0.5% at 2 and 4 days (two pairs each); adds to H7 on 0 of 7 houses at 0 to 2 days, 2 of 7 at 4 days; Dec 6, seven days: 0.9% lower the same day (0.7% to 1.0%), 0.5% a day later (0.3% to 0.7%), 0.6% at 2 and 4 days, 0.5% a week later (0.1% to 0.8%, one pair); adds to H7 on 0, 0, 1, 2, 0 of 7 houses; Dec 7, eight days: 0.9% lower the same day (0.8% to 1.1%), 0.5% a day later (0.3% to 0.6%), 0.6% at 2 days, 0.5% at 4 days, 0.7% a week later (0.4% to 0.9%, two pairs); adds to H7 on 0, 0, 0, 0, 1 of 7 houses; Dec 11, nine days: 1.0% lower the same day (0.8% to 1.1%), 0.5% at 4 days (0.4% to 0.7%, four pairs), 0.5% a week later (0.3% to 0.8%, three pairs); adds to H7 on 0, 0, 0, 1, 0 of 7 houses |
| H9 | Supply and prices have a daily tide | C1 | Listed quantity: lowest near 14:00 UTC (7 am Phoenix), highest near 05:00 UTC (10 pm), 43% apart; the houses agree (0.93). Sales an hour: about 3% of the day at 11:00 to 15:00 UTC, about 5% at 01:00 to 06:00 and 20:00 UTC. Prices, with the day's drift taken out: about 5.5% higher at 16:00 to 19:00 UTC than at 05:00 UTC, and the houses agree only loosely (0.47) | quantity: repeats over 51 hours (47% apart, houses agree 0.96); price: 4.5%, houses still loose (0.51), open; Dec 5, 135 hours on 5 days: quantity 50% apart (houses 0.98); price 5.9% higher at 21:00 than at 06:00 UTC and the houses now agree 0.80 (was 0.51); Dec 5 evening, 159 hours on 6 days: quantity 49% apart (houses 0.98); price 6.2% higher at 21:00 than at 06:00 UTC, houses agree 0.87; Dec 6, 182 hours on 7 days: quantity 49% apart (houses 0.98); price 5.8% higher at 21:00 than at 08:00 UTC, houses agree 0.87; Dec 7, 204 hours on 8 days: quantity 48% apart (houses 0.98); price 5.4% higher at 21:00 than at 08:00 UTC, houses agree 0.85; Dec 11, 268 hours on 9 days and the short days' hours: quantity 48% apart (houses 0.98); price 7.6% higher at 21:00 than at 06:00 UTC, houses agree 0.90 (the swing and the agreement both up); Dec 12, 291 hours on 10 days: quantity 46% apart (houses 0.98); price 9.1% higher at 21:00 than at 08:00 UTC, houses agree 0.92 (up again); Dec 13, 311 hours on 11 days (Sunday reading): quantity 45% apart (houses 0.98); price 9.0% higher at 21:00 than at 08:00 UTC, houses agree 0.94 |
| H3 | Cost push: reagents got dearer, the product follows | L2, D1 | Where the reagents are 10% dearer than elsewhere the product gained 0.5% in 15 hours beyond its own move (0.0% to 0.9%); held out it added nothing (0.332 against 0.331). House 114's daily scans: no verdict (3 days: -0.18, range -0.44 to +0.09) | in the fit on two days (+0.5% at 15 hours, +1.5% a day later, ranges clear of zero); held out it adds nothing at either, so the bar for an added predictor is not met; open at 2 to 7 days; Dec 5: same day +0.4% (-0.1% to +0.8%, across zero again), a day later +1.0% (0.5% to 1.4%), 2 and 4 days +2.0% and +0.9% (one pair each); held out better on 0, 0, 1, 0 of 7 houses: still nothing out of the fit; Dec 5 evening, five days: same day +0.5% (+0.1% to +0.8%, clear of zero again), a day later +0.9% (0.5% to 1.3%), 2 and 4 days +1.8% (1.2% to 2.3%) and +0.9% (0.4% to 1.4%), two pairs each; held out better on 0 of 7 houses at every horizon: nothing out of the fit; Dec 6, seven days: same day +0.5% (+0.2% to +0.8%), a day later +1.0% (0.6% to 1.3%), 2 days +1.7% (1.2% to 2.1%, three pairs), 4 days +0.9% (0.4% to 1.4%), a week later +0.8% (0.0% to +1.6%, one pair); held out better on 0, 0, 1, 0, 0 of 7 houses: nothing out of the fit; Dec 7, eight days: same day +0.5% (+0.2% to +0.8%), a day later +1.0% (0.7% to 1.3%), 2 days +1.5% (1.1% to 1.8%), 4 days +1.2% (0.7% to 1.7%), a week later +0.4% (-0.2% to +0.9%, two pairs, across zero); held out better on 0 of 7 houses at every horizon: nothing out of the fit; Dec 11, nine days: same day +0.6% (+0.3% to +0.9%), 4 days +1.0% (0.7% to 1.5%, four pairs), a week later +0.5% (+0.0% to +1.0%, three pairs, just clear of zero again); held out better on 0 of 7 houses at every horizon: nothing out of the fit |
| H4 | Demand pull: the product got dear, its reagents follow | L2, L3, D1 | Product 10% dearer: reagents +0.2% in 15 hours (-0.1% to +0.4%). Per reagent, the state of its products added nothing held out (0.24 fell to 0.20). The hint from the scans (reagents +2.0% in 3 days after a 15% product jump) is now +1.4% (-0.1% to +3.3%) | not shown at 15 hours on two days, nor a day later (one pair of days); open at 2 to 7 days; Dec 5: 0.0% the same day (-0.4% to +0.4%), +0.1% a day later, -0.4% and -0.5% at 2 and 4 days, every range across zero; Dec 5 evening: +0.2% the same day (-0.1% to +0.5%), +0.2% a day later (-0.2% to +0.6%), +0.2% and -0.3% at 2 and 4 days, every range across zero; Dec 6: +0.2% the same day (-0.1% to +0.5%), +0.3% a day later (-0.1% to +0.6%), +0.1% at 2 days, -0.3% at 4 days, -0.2% a week later (-1.0% to +0.6%): every range across zero; Dec 7: +0.2% the same day (-0.1% to +0.5%), +0.2% a day later (-0.1% to +0.5%), +0.3% at 2 days (-0.1% to +0.6%), 0.0% at 4 days, -0.4% a week later (-1.0% to +0.2%): every range across zero; Dec 11: +0.3% the same day (+0.0% to +0.5%, the first range clear of zero, by a hair), +0.2% at 4 days (-0.2% to +0.6%), -0.2% a week later (-0.6% to +0.3%): the same-day edge alone, in the fit and small |
| H6 | The reagent's listed quantity says where the product goes | L3 | Twice the reagent listed: product 1.4% lower (0.0% to 2.7%) | weaker: on two days the range includes zero; open; Dec 5: 0.7% lower the same day (range across zero), 3.3% lower a day later (1.8% to 4.6%), 1.9% and 1.8% at 2 and 4 days (across zero); Dec 5 evening: 0.7% lower the same day (0.1% to 1.4%, just clear of zero), 2.1% a day later (1.2% to 3.0%), 0.9% at 2 days (across zero), 1.6% at 4 days (0.4% to 2.9%); Dec 6: 0.6% lower the same day (0.1% to 1.2%), 2.0% a day later (1.2% to 2.9%), 0.8% at 2 days (across zero), 1.6% at 4 days (0.4% to 2.9%), 2.1% a week later (0.0% to 4.0%, one pair); Dec 7: 0.5% lower the same day (-0.1% to 1.0%, across zero again), 1.7% a day later (1.1% to 2.4%), 0.9% at 2 days (0.0% to 1.7%), 1.5% at 4 days (0.5% to 2.6%), 1.8% a week later (0.3% to 3.2%, two pairs); Dec 11: 0.5% lower the same day (0.0% to 1.1%), 1.0% at 4 days (0.1% to 2.0%), 2.5% a week later (1.2% to 3.6%, three pairs): the week grows |
| H2 | A fat or thin crafting margin closes, and the product does the closing | L2 | Margin 10% fatter than elsewhere: product -2.2% (1.8% to 2.5%), reagents +0.7% (0.3% to 1.0%). Fattest tenth: product -14%, fell in 72%. Thinnest tenth: product +5%, rose in 57%. It is each side coming back to its own norm (H7), not one side pulling the other | holds on two days and grows with the day (product -3.7% a day later); Dec 5, four days: product -2.3% the same day (2.1% to 2.6%), -3.8% a day later (3.4% to 4.1%), -4.2% and -3.7% at 2 and 4 days; fattest tenth -30% a day later, -34% at 4 days; Dec 5 evening, five days: product -2.4% the same day (2.2% to 2.5%), -3.7% a day later (3.4% to 4.0%), -4.2% and -3.9% at 2 and 4 days (two pairs each); Dec 6, seven days: product -2.4% the same day (2.2% to 2.5%), -3.6% a day later (3.4% to 3.9%), -4.1% at 2 days (three pairs), -3.9% at 4 days, -3.6% a week later (3.0% to 4.1%, one pair); Dec 7, eight days: product -2.5% the same day (2.3% to 2.6%), -3.6% a day later (3.4% to 3.9%), -3.9% at 2 days, -4.1% at 4 days, -3.5% a week later (3.1% to 3.9%, two pairs); fattest tenth -13% the same day (fell in 70%), -35% at 4 days; Dec 11, nine days: product -2.5% the same day (2.3% to 2.6%), -4.0% at 4 days (3.7% to 4.3%, four pairs), -3.6% a week later (3.2% to 4.0%, three pairs); fattest tenth -13% the same day (fell in 70%), -34% at 4 days |
| H1 | Reagent cost sets the level of the product | L1 | Across houses a recipe 10% dearer shows as 3.4% in the product (2.8% to 4.1%), 6.5% once hour-to-hour noise in the cost is corrected (5.2% to 7.8%). 53% of crafted goods sell under their reagents | supported; a level, not a signal. The noise-corrected figure is the steady one (6.5% and 6.8% on the two days; the plain one 3.4% and 5.3%); Dec 5, five days: 4.3% (3.9% to 4.8%), corrected 7.1% (6.2% to 8.0%); Dec 5 evening, six days: 4.1% (3.6% to 4.5%), corrected 7.3% (6.5% to 8.3%); Dec 6, seven days: 4.1% (3.7% to 4.5%), corrected 7.3% (6.5% to 8.1%); Dec 7, eight days: 4.1% (3.8% to 4.5%), corrected 7.3% (6.5% to 8.1%); Dec 11, nine days: 4.2% (3.9% to 4.6%), corrected 7.5% (6.8% to 8.2%); Dec 13, eleven days (Sunday reading): 4.3% (4.0% to 4.7%), corrected 7.6% (7.0% to 8.3%) |
| H8 | Goods named by a Craftsman's Writ have demand of their own | W1 | The 135 named goods sell twice as much as the other goods of their professions (1.7x to 2.5x) at margins 10% fatter (4% to 17%). On houses where the writ is listed more, the good sells more but is cheaper: busy professions, not proof that writs cause it | connection repeats on the second day; cause open; Dec 5, five days: 2.2x the sales (1.7x to 2.7x), margins 11% fatter (5% to 17%); sales from Dec 1 are the new count; Dec 5 evening, six days: 2.3x the sales (2.0x to 2.7x), margins 10% fatter (5% to 15%); Dec 6, seven days: 2.3x the sales (2.0x to 2.7x), margins 10% fatter (5% to 15%); Dec 7, eight days: 2.1x the sales (1.8x to 2.6x), margins 10% fatter (4% to 14%); Dec 11, nine days: 2.4x the sales (1.8x to 2.7x), margins 11% fatter (5% to 15%); Dec 13, eleven days (Sunday reading): 2.3x the sales (1.8x to 2.7x), margins 10% fatter (5% to 14%) |
| B1 | The two factions of his realm: a move on one house comes before a move on the other | B1 | 1,259 items liquid on both, 27 hours, 6-hour steps. House 114 (Horde) followed house 111 (Alliance): 5% of the Alliance house's last 6-hour move showed up on his house in the next 6 (2% to 10%), while a house of another realm (113) said nothing (-1%, range -5% to +2%). The reverse did not show (111 after 114: -1%, range -4% to +2%). The gap between the two closes from both sides, his house moving more (22% of it in 6 hours against 13%) | 5% over 51 hours in a row (2% to 8%); the middle of the second day alone shows nothing (1%, -3% to +4%); open; **Dec 5, 135 hours: 2% (0.5% to 3.5%), fading**; foreign house 0%, reverse 0%; Dec 5 evening, 159 hours: 1.7% (0.5% to 3.0%); foreign house 0.5% (-0.7% to +1.8%), reverse 0.2% (-1.1% to +1.5%); **Dec 6, 182 hours: 1.0% (-0.2% to +2.2%), the range now across zero**; foreign house 0.4% (-0.7% to +1.4%), reverse -0.2% (-1.5% to +1.1%); Dec 7, 203 hours: 0.6% (-0.4% to +1.7%), across zero; foreign house 0.0% (-1.0% to +0.9%), reverse 0.0% (-1.1% to +1.2%); Dec 11, 267 hours (the short days' hours in): 1.3% (0.3% to 2.2%), clear of zero again, but the reverse is as large, 1.1% (0.0% to 2.2%), and the foreign house 0.2% (-0.7% to +1.0%): the two factions move together, neither leads; Dec 13, 310 hours (Sunday reading): 2.1% (1.1% to 3.1%), the reverse 1.8% (0.9% to 2.8%) and now the foreign house too, 2.1% (1.1% to 3.2%): what shows is the whole market moving together, not one faction leading |
| H10 | Goods used to power-level professions rise once players reach the level cap | research/studies/power_leveling_goods.py | Nov 8 to 28: they held their price (+2%) while raid consumables fell 32%; no rise yet | open: rerun Dec 16 (scheduled); **Dec 16 rerun** (to Nov 22 against Dec 9-15): goods one profession levels on +10% (66), several +7% (23), raid consumables +11% (88), other goods on the list +7% (556), everything else 0% (2,477): they rose, but no more than the rest of the list; no separate effect of 60 yet. LC1 at M2 decides |
| E1 | A rise already made counts against an event's lift (the forecast stacks the rest of the ramp on today's level) | research/studies/run_up_before_the_raids.py --score | Nov 30: raid group 5% above the control, 23% of it already above its whole lift | **Dec 16, scored once: undecided.** Raid slope -0.04 (-0.29 to +0.20, 184 goods), control +0.06 (-0.18 to +0.29, 132), raid minus control -0.10 (-0.44 to +0.24): not anchor, not every-good-comes-back, not dropped (the raid range reaches under -0.25). Runs again at the next event with a prior |
| F2 | Buying out a good and relisting it much higher pays, on thin goods above all | research/studies/what_resetters_made.py | Resets of market day Nov 28 followed 24 hours. Thin goods (under 20 sold a day), 127 resets: 12% ended ahead (7% to 17%; harsh reading 9%), median 47% under what was paid (34% to 58%); nothing sold at his price after 84%, and somebody stood under it within 24 hours after 98%. With no deposit at all: 13% ahead. A quarter took units listed at the merchant's floor: not resets. Books of 3 to 5 listings (109 resets, any speed): 51% ahead kind, 31% harsh | one day: leans "does not pay"; the verdict needs a second day (Nov 29's resets, tomorrow); **Dec 5: does not pay** (rule met: five days, 96 to 151 thin resets each, kind median -30% to -47% every day; pooled 634, -35% (-39% to -31%), 8% ahead). Closed |
| F2b | The same, for a resetter who posts again under whoever undercut him while a sale still pays; merchant-floor sweeps left out | research/studies/what_resetters_made.py | Nov 28, the day that shaped the test (in the fit): thin goods 30% ahead kind, 25% harsh (median -15%, -17%). Goods selling 20 to 200 a day: 58% to 49% ahead (median +11% to -1%); 200 or more a day: 75% to 50% (+29% to 0%) | stated; read on market days after Nov 28 only; **Dec 5: does not pay** (held out Nov 29 to Dec 2, 417 resets: kind median -11% (-16% to -6%), 35% ahead, under zero every day). Closed |

## Next tests (stated now, not yet run)
- **S1 The buyer's order on a second raw pair.** (Stated Nov 30; the pair of market day Nov 30 is in the release
  `raw-2026-11` after 10:00 UTC on Dec 1.) The sales count walks a good cheapest first and, at an equal price,
  newest first from market day Dec 1. That order was read off one hour (house 114, Nov 29, 10:26 to 11:26 UTC:
  391 goods with a certain fill, 0 of 3,727 cheaper listings unchanged, 1,218 of 1,218 newer listings at the
  fill's price gone, 155 of 2,946 older long-dated ones gone). `research/studies/buyers_order.py` is the same
  check for any pair. The bar, written before a second pair existed: under 1% of cheaper listings unchanged, 95%
  or more of the newer ones gone, and the older long-dated ones gone at under a third of the newer ones' rate.
  If the first two fail, the new series is not used until the walk has been looked at again.
  **Read Dec 5 on the Nov 30 pair: the order holds** (1 of 3,673 cheaper listings unchanged, 1,106 of 1,106 newer
  ones gone, older long-dated ones gone at 3%). Run once; S1 is closed.
- **S2 Reposts inside sold_lo.** (Stated Dec 2, 2026. The raw pairs of Nov 29 and 30 were looked at while the
  detector was built and are not part of the reading; Nov 28's first raw file is not an hour before its second.)
  Two studies found sold_lo many times the certain sales on many goods and about twice as many units newly listed
  each hour as counted sold; the guess was that much of sold_lo is sellers cancelling and posting again to stand
  first in line. `snapshot.repost_twins` marks a whole listing gone whose twin was posted in the hour (same good,
  same quantity, at its price or up to 5% under; one new listing twins one gone listing at most), and
  `diff_snapshots` adds `repost_units`, the units of sold_lo so marked (sold_lo itself unchanged).
  `research/studies/reposts.py` reads it on the raw pairs (house 114, commodities) with the same mark on three
  groups whose fate is known or bounded: listings partly bought in the hour (`partial`: certain sales), untouched
  listings at or under the dearest gone price of their good (`survivor`), and listings pulled from behind the walk
  with long time left (`pulled`: cancels). Read on the pairs of the first 5 market days from Dec 1 (release
  `raw-2026-12`), each day one reading; ranges per rule 7 (`day_cluster_ci`, goods and days resampled).
  - *S2a Does the mark separate?* x = the share of gone_lo listings with a twin, y = the same share among partial
    listings. **Separates** if x - y has its range above zero pooled and on at least 4 of 5 days: then
    `repost_units` goes into the hourly rows as a column and sold_lo - repost_units is read as a middle count beside
    the range (a public instrument change: method, no number). **Does not** if the range of x - y includes zero or
    lies under it: the mark is a coincidence of stack sizes, `repost_units` stays a pair-report number only, and the
    churn question goes to P1d (pulls from behind the walk) and to quantity-free signs. The pairs of Nov 29 and 30,
    seen while building (not a reading): x 0.11 and 0.12, y 0.16 and 0.18, survivors 0.25 and 0.17.
  - *S2b How much, by kind and price.* The share of sold_lo units marked, per item class/subclass with 2,000 or
    more sold_lo units over the 5 days and per price band (under 10c, 10-99c, 1-9s, 10-99s, 1g+). A number with its
    range, no bar.
  - *S2c The check.* sold_lo - repost_units >= sold_sure on every good and hour (by construction: only whole
    listings are marked). A single breach stops the reading until the count is fixed.
  **Read Dec 6 on four pairs (Dec 2 to 5): does not separate.** The Dec 1 pair is 2.6 hours apart, outside the
  script's 30 to 90 minutes, so the first five market days give four readable pairs. x - y (twin share of the
  whole listings counted sold, minus that of listings partly bought, which are certain sales) is under zero on all
  four days (-0.015, -0.068, -0.029, -0.082); pooled -0.050 (items -0.068 to -0.032; goods and days -0.082 to
  -0.014; t on the days -0.086 to -0.012). Separates needs x - y above zero on 4 of 5 days, out of reach whatever
  the Dec 6 pair says, so the verdict stands on four: the mark is a coincidence of stack sizes (sold listings are
  followed by a same-size post as often as or more than counted ones), `repost_units` stays a pair-report number,
  and the churn question goes to P1d. S2b: 3.7% to 5.2% of sold_lo units marked a day; by price, under 10c 0.5%,
  10-99c 5.3%, 1-9s 7.2%, 10-99s 5.4%, 1g+ 12%; by kind, bullets 0.8%, cloth 11%, potions 12% (no ranges from the
  script). S2c: no breach. Run once; the Dec 6 pair is read once by the next run to complete the record, verdict
  unchanged. S2 is closed.
  **Dec 6 pair, read Dec 7 to complete the record:** x 0.140, y 0.168, x - y -0.028 (under zero on 5 of 5 days);
  4.2% of sold_lo units marked; S2c no breach. Verdict unchanged.
- **P1 What happens to a post in its first hour.** (Stated Dec 2, before any hour was recorded. The only numbers
  seen were the totals of the raw pairs of Nov 29 and 30, run once to size the file; those two hours are not part
  of the reading.) Every posting number so far rests on one raw hour a day. From the release that ships `fates.py`,
  every counted hour on every house goes to `learn/fates/` (docs/DATA.md): each listing taken, partly taken,
  pulled, lapsed, passed by a newer post, or still standing, per cell of price against the lowest, place in the
  buyers' order and age. Read after 5 full market days with at least 20 recorded hours each on house 114; commodities
  only; 90% ranges from resampling whole market days; every share per house and pooled.
  - *P1a The matched post goes first.* RUNBOOK's posting advice: match the lowest price, the newest sells first.
    x = the share of listings first in line at the lowest (`band eq1, pos 1`) taken or partly taken within the
    hour; y = the same for those second to fifth at the lowest (`eq1, 2-5`). **Holds** if x - y has its range above
    zero pooled, on house 114, and on at least 6 of 7 houses. **Fails** if the range of x - y includes zero pooled
    and on house 114: the advice goes back to the owner as a finding.
  - *P1b How soon a post is passed.* Of fresh listings first in line at the lowest (`eq1, 1, fresh`), the share
    passed within the hour (a newer post now at or under its price), and the share that kept first place. A number
    with its range, no bar: it says how long a matched post stays first in line, for the posting hint (H5, H9).
  - *P1c How the market posts.* Of new posts (`born`), the share under the lowest (`lt1`), at it (`eq1`), and above
    it, per house: how many sellers undercut rather than match.
  - *P1d How much of a whole-listing sale could be a cancel.* Long-dated listings at the lowest that left from
    behind the walk (`pulled`) against those that left from its front (`taken`), in the same cells: if sellers
    pull a listing at the lowest about as often from behind as the walk takes it from the front, the
    whole-listing part of `sold_lo` carries that much doubt; if pulls are rare there, it carries little.
  - *The recorder's own check, first.* For every market day after the release, the pair in `raw-YYYY-MM`
    (`raw114_<day>`, `rawb114_<day>`) recounted with `fates.listing_fates` must equal that hour's stored cells
    with `age` pooled. A difference stops the reading until the recorder is fixed.
  - *How it is read* (written Dec 7, before any number of the reading was looked at): the five days are market
    days Dec 2 to 6 (house 114 recorded 21, 23, 24, 23 and 21 hours; Dec 1 has 2). Script
    `research/studies/listing_fates.py`. Only hours whose two snapshots are at most 1.5 hours apart count ("within
    the hour"). Every share is a ratio of sums over a market day's hours; its ranges are whole market days
    resampled and a t-interval on the per-day shares, and a range "above zero" must be above zero under both.
    x and y count taken plus partial over the listings in the cell, all ages pooled. P1b's "kept first place" is
    `stood`. P1d reads pulled against taken in the eq1 cells, per pos. Known before the reading: in the walk a
    listing second at the lowest can only be taken once the first one is gone or partly taken, so x > y is close
    to built in; a reading of "holds" says the walk and the fates agree with the advice, not that matching beats
    undercutting (P1c and P1b say more about that).
  - **Read Dec 7 on market days Dec 2 to 6: P1a holds.** The recorder's check first: the raw pair of each of the
    five days recounted equals the stored hour, every cell (32 or 33 cells, 265,000 to 291,000 listings a pair).
    Commodities, hours at most 1.5 hours apart (house 114: 20, 21, 24, 22, 18 hours). Ranges below are whole days
    resampled; the t-interval on the days agrees to the third digit or wider by a little.
    *P1a*: first in line at the lowest, taken or partly taken within the hour: house 114 54.3%, second to fifth
    38.4%, x - y +15.9 points (15.7 to 16.2; t 15.5 to 16.3); pooled +13.7 (13.6 to 13.9); above zero on 7 of 7
    houses (111, 113, 114 about +16, the other four +13.5 to +14.2; on those four x is about 34%). The advice to
    match the lowest stands, with the caveat stated above (the walk builds much of it in). No finding.
    *P1b*: a fresh listing first in line at the lowest, within the hour, house 114: taken or partly taken 59.3%
    (58.9% to 59.6%), passed by a newer post 34.8% (34.5% to 35.1%), stood untouched 6.0%. Pooled 50.1%, 40.2%,
    9.7%; passed 34% to 35% on 111, 113, 114 and 45% to 48% on the other four. A matched post is passed within
    the hour about one time in three on his house.
    *P1c*: of the posts of an hour on a good that had listings, house 114: 39.5% under the lowest (38.6% to
    40.2%), 20.1% at it, 40.4% above it. Pooled 40.8%, 23.3%, 36.0%. On 116, 117, 120 and 124 more match (35% to
    43%); on 111, 113 and 114 about 20%. Twice as many sellers undercut as match on his house.
    *P1d*: at the lowest, listings pulled from behind the walk are 5.4% of pulled plus taken on house 114 (5.2% to
    5.6%): none at pos 1 (a gone listing first in line is taken by definition), 3.6% at pos 2 to 5, 8.4% at pos 6
    and after; pooled 6.1%. Pulls at the lowest are rare against what the walk takes from the front, so the
    whole-listing part of sold_lo carries little doubt from listings pulled there; a seller who cancels the very
    front listing still looks like a sale, and nothing here can see that.
    P1 is read; it is read again only if a session states a new test on these cells.
- **G1 His own listings as known answers for the sales count.** (Stated Dec 2, 2026, before any count was read.)
  When a whole listing leaves the book, the sales count cannot tell a sale from a cancel or an expiry. His own
  listings are the only ones whose seller and end are both known: the addon logs each post (item, quantity, unit
  price, length) and the auction id the game gave it, each cancel by id, and each "sold" and "expired" mail.
  `research/studies/own_listings.py` finds each of his posts in the raw snapshots (by its logged id; for a post
  without one, a new listing in the next snapshot with the same item, quantity and unit price and the time left
  its length implies, and several such listings count as ambiguous, never guessed), follows it to the snapshot
  it is gone from, labels its end from his log (sold per mail, cancelled per the game's cancel event before its
  time was up, expired at its end or per mail) and puts beside it what `snapshot.diff_snapshots` (the walk from
  market day Dec 1) counted for that very listing in sold_sure, sold_lo and sold_hi.
  The bar, for whole listings of his that left between two snapshots at most 90 minutes apart (a listing that ran
  out in the gap is an expiry, and counting it into sold_lo is as wrong as counting a cancel): the count **holds** if a cancelled or expired listing of his is counted into sold_lo in under 25% of cases and
  a sold one in at least 75%, and every sold unit is inside sold_hi. **It overcounts** if 50% or more of his
  cancelled or expired listings went into sold_lo (then sold_lo is read as an upper bound wherever whole listings
  leave and a finding goes to the owner). It is read only with 20 such listings, 5 of each kind at least; until
  then each case is logged as it comes. Partial fills of his listings (sold for sure) are counted beside it.
  Known limit: the raw release keeps two snapshots a market day (about 10:26 and 11:26 UTC), so a listing of his
  must leave inside that one hour; cases will be few unless more hours are kept.
  (Added Dec 2, before any count was read.) From Dec 2026 the hourly collection keeps every counted hour of each
  listing of his on house 114 (only the ids his addon logged; `learn/own_listings/`, src/wowgold/own_hours.py,
  with what the count put on that listing), and the script scores a listing from those rows first and from the
  raw pair only where no row covers it; the bar is unchanged.
  **Read Dec 13 (first day with enough cases): neither, between the bars.** `own_listings.py` on the data branch of
  Dec 13 (1,009 hourly rows of 174 of his listings) and the raw pairs of Nov 27 to Dec 12: 64 whole listings of his
  left between two snapshots at most 1.5 hours apart, 19 of them with a known end (14 sold, 5 expired, no cancel).
  Expired counted into sold_lo: **0 of 5** (90% range 0% to 45%), under the 25% line. Sold counted into sold_lo:
  **10 of 14, 71%** (46% to 90%), under the 75% line by one listing; the other four (one unit each) were in sold_hi
  only. Every sold unit (31) was inside sold_hi. So the count is not shown to overcount (nothing of his that came
  back was counted sold), and it may undercount single-unit sales; no finding, nothing changes. Method note, not
  part of the reading: three single-unit expiries of one good are labelled expired when the script sees only the
  hourly rows (then 8 came back, 0 counted) and unknown once the November raw pairs are added, because an earlier
  listing of the same good then takes their expiry mail (`selling.label`). Neither labelling moves the verdict; the
  mail-to-listing match should be looked at before any later reading of G1.
- **P2 Listing length and how much to post at once, for someone who visits once a day.** (Stated Dec 2, 2026, after
  `research/studies/post_timing.py` was read on market days Nov 28 to 30: those days shaped it and do not count.)
  The plan says 2 or 8 hours (`plan.listing_hours`) and "between 4 and 8 pm" (`plan.PEAK_HOURS`). On the shaping
  days a 24-hour listing did as well or better per unit sold than an 8-hour one in every reading and sold 2.5 to 4
  times more per visit; posting more than about 2 hours of a good's certain sales at once lowered the value per
  unit sold; the posting hour made no difference. Read with `post_timing.py` on the first 5 full market days from
  Dec 3 on, house 114 and pooled over the seven houses, the goods he posted in the last 14 days, all three sales
  readings (certain, raw-pair middle, full count), 90% ranges from resampling whole market days. **24 hours holds**
  if 24h minus 8h value per unit sold has its range at or above zero under all three readings and the share sold
  within the listing is higher for 24h; **the cap holds** if value per unit sold at 2 hours of sales minus at 8
  hours has its range above zero under the certain and middle readings; **the hour stays irrelevant** if the evening
  minus other hours range includes zero. Each that holds goes to the owner as a finding against the plan's advice;
  none is applied by hand. Once the listing-fates recorder (P1) has those days, its cells are read beside it.
  *How it is read* (written Dec 11, 2026, before any number of these days was looked at;
  `research/studies/p2_listing_length.py`): the five days are market days Dec 3, 4, 5, 6 and 10 (Dec 7 to 9 have
  under 20 hours). A made-up post is `post_timing.py`'s own (`simulate_posts`, a normal lowest price, goods with a
  certain sale every four hours), started at an hour of one of the five days; its later hours run into the next
  day as they happened. Goods: `post_timing.py`'s list (what he gathers, what he posted 5+ units of), kept where
  his log has a post of it from Nov 27 10:00 UTC to Dec 11 10:00 UTC. The mid reading's chain shares come from the
  raw pairs of the five days. Value per unit sold and share sold are ratios of sums over the posts of a day; a
  contrast is the pooled ratio of sums, and its 90% range draws the five days with replacement (2,000 draws; with
  five days the range is coarse and is read as it is). Length: 24 h minus 8 h at a size of 2 hours of sales. The
  cap: 2 hours of sales minus 8 hours, on 24-hour listings (on 8-hour ones beside it, not part of the bar). The
  hour: evening (7 pm to midnight Phoenix) minus the other hours, 24-hour listings of 2 hours of sales, under each
  reading; it stays irrelevant only if every reading's range includes zero. House 114 and the seven houses pooled
  are both printed; the bar is read on the pool, house 114 beside it.
  **Read Dec 12 on market days Dec 3, 4, 5, 6 and 10** (run once; 64 goods, 63 on house 114; 5,362 posts a side;
  the mid reading's chain shares from the five raw pairs). Pooled over the seven houses, value per unit sold
  (sure / mid / count), 90% ranges drawing whole days:
  - *Length*, 24 h minus 8 h at 2 hours of sales: +1.4% (+0.4% to +2.4%) / +0.4% (+0.0% to +0.7%) / +0.3%
    (-0.03% to +0.6%); share sold higher for 24 h under all three (+27, +8, +8 points). **Not met by the letter**:
    the count reading's range reaches 0.03 points under zero. House 114 meets it under all three (+2.6%, +0.7%,
    +0.6%; lowest ends +0.1%, +0.4%, +0.3%). 24 hours is never worse here, but the bar is read on the pool.
  - *The cap*, 2 hours of sales minus 8 hours on 24-hour listings: +7.6% (+5.8% to +10.3%) / +0.8% (+0.4% to
    +1.2%) / +0.6% (+0.3% to +0.9%). **Holds** (sure and mid above zero; the count too). On 8-hour listings beside
    it: +9.3%, +1.1%, +0.8%, all above zero. Positive on every one of the five days under sure and mid.
  - *The hour*, evening (7 pm to midnight Phoenix) minus other hours: +0.9% (-2.7% to +3.8%) / -0.0% (-0.2% to
    +0.2%) / -0.1% (-0.3% to +0.2%). **Stays irrelevant**: every range includes zero (house 114 alike).
  The two that hold go to the owner as one finding against the plan's advice (research/updates, Dec 12): the plan
  says "List for 2 h between 4 and 8 pm" for goods with a dear deposit and nothing about how much to post at once.
  Nothing is applied. Length gets no finding: it missed its bar. P2 is closed.
- **E1 Does a rise already made count against an event's lift?** (Stated Nov 30; scored on or after Dec 9 with
  `research/studies/run_up_before_the_raids.py --score`.) The forecast puts the rest of an event's ramp on top of
  today's level, whatever the good has done since the ramp began. Small Eggs showed what that can do: the Winter
  Veil target went 5s 94c, 12s 55c, 20s 05c on three mornings as the price rose. For the Dec 9 raids, on house 114,
  commodities, lowest listings: x = a good's rise from the scans of Nov 22 to 25 to the first half of Nov 30;
  y = its rise from the second half of Nov 30 to the 24 hours before Dec 8, 15:00 UTC (the two halves share no
  hour, so an error in "today's price" cannot make a slope). The slope of y on x among the 186 goods whose raid
  tag peaks the day before the unlock, against the 139 with no raid tag; 90% ranges from resampling goods. x is
  frozen in `research/studies/data/run_up_2026-11-30.csv` and is not computed twice.
  *Note added Dec 5 (no change to the test):* the calendar's unlock moved to 23:00 UTC Dec 9 on Dec 5 (#31), so
  the prior's peak (the day before the unlock) is now Dec 8, 23:00 UTC, eight hours after this window ends. The
  window stays as written. Its 24 hours need 12 or more hourly snapshots of house 114 between Dec 7, 15:00 and
  Dec 8, 15:00 UTC (8 am Dec 7 to 8 am Dec 8 Phoenix): a heartbeat must run that night, or every good drops out.
  The session that scores E1 (the Dec 16 raid study) also runs H10's scheduled rerun (its row above): once,
  `power_leveling_goods.py --early-until 2026-11-22 --late-from 2026-12-09`, its reading into the table and the Log.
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
  **Stated in full on Nov 30 by the daily session, before any of its numbers was looked at**
  (`research/studies/what_resetters_made.py`):
  - *A reset* is production's (`analytics.reset_events`) on each of the seven houses, kept where the snapshot an
    hour before exists: that is the book he bought from. *What he bought* is the units the hourly count says left
    the bottom of that book in the hour.
  - *What they cost* is not in the hourly rows. It is bounded from the book's columns the hour before: the cheapest
    layer costs exactly what `cost10` or `mkt` say, every further unit lies between the percentile prices on either
    side of it (and the 5%, 10% and 25% bands above the lowest), and none cost more than his own relist price. That
    gives a low cost and a high cost.
  - *What sold*: in each of the next 24 hours, the units the count says sold while the lowest listing stood at 90%
    of his relist price or more, until the first snapshot with a lowest listing under that, never more than he
    bought. A unit pays the lowest listing its hour began with, at most his price, less the house's cut (5%; 15% on
    the two neutral houses).
  - *What was left* after the 24 hours loses a 24-hour deposit (60% of the merchant's price a unit; five times
    that on the neutral houses) and counts at what he paid a unit, or at the lowest listing then when that is
    lower, less the cut. A listing is never valued at its own asking price.
  - *Two readings.* Kind: the low cost; every hour that began at his level counts and all of it is his. Harsh: the
    high cost; only hours that began and ended at his level, and of those his share of what was listed right after
    the reset.
  - *Thin*, the bar's group: under 20 units a day sold over the measured hours before the reset, at least six of
    them. The splits, fixed now: under 20, 20 to 200, 200 or more a day; 3 to 5, 6 to 15, 16 or more listings in
    the book he bought from.
  - *The verdict*, on resets of thin goods followed for the full 24 hours, 90% ranges from resampling whole items.
    **It pays** if under the harsh reading the median reset ends above zero and more than half win, pooled over at
    least two market days with 30 or more such resets each, every one of those days' medians above zero, and the
    median above zero on at least 6 of the 7 houses taken one at a time, house 114 among them. **It does not pay**
    if under the kind reading the median is at or under zero or half or fewer win, on each of at least two such
    days. Anything else is undecided. One market day of resets is a first reading, whichever way it leans.
  - *Beside it*, the same accounting cut off after six hours on every reset that can be followed that long, by
    market day: only to see whether a second day repeats the first. And *a check on the cost bounds*: for resets
    seen between the two raw snapshots kept each day on house 114, the true cost of the listings counted as bought
    against the two bounds.
  - *What this cannot see.* A seller who cancels his own cheap listings and posts them again at double looks the
    same as a buyout; for him the cost is what he passed up. The count takes a cancelled listing for a sale, so
    both readings lean his way on what sold.
  - *First run Nov 30* (the table, the Log, `research/studies/2026-11-30-what-resetters-made.md`). **Rerun it with
    every new archive** (second line under "How to run") and log each market day that gains its 24 hours, until
    the rule above gives a verdict.
- **F2b The resetter who follows the market down.** (Stated Nov 30 by the daily session, after F2's first reading
  and before any of F2b's own numbers. Market day Nov 28 shaped it, so what it says about Nov 28 is in the fit:
  its verdict is read on later days only.) F2 credits a resetter with what sold at his relist price and nothing
  else, and that price almost never held: on Nov 28 somebody stood under it within 24 hours after 98% of the
  resets of thin goods, within two hours after more than half. A resetter is not bound to his first price. He
  can cancel and post again under whoever undercut him for as long as a sale still pays. Same resets, cost bounds,
  24 hours, deposit and value of what is left as F2. What changes:
  - *What sold* is the units of every hour that began with the lowest listing at or above his break-even (what he
    paid a unit, divided by one less the cut), each paid at that lowest listing and at most his relist price, with
    no stop when the lowest listing dips under the break-even. Kind: every such hour, all of it his. Harsh: only
    hours that began and ended at or above the break-even, and his share. The deposit each new post costs is not
    counted.
  - *Merchant-floor sweeps are left out* and counted apart: resets whose units cost at most 1.05 times what a
    merchant pays for them. A quarter of Nov 28's thin "resets" were bought at or under the merchant's price; that
    buyer sells to the merchant, and what is listed afterwards is what he did not want.
  - *The verdict* is F2's rule, on thin goods bought above the merchant's floor, on market days after Nov 28.
  - *Changed once, the same day, after the first run on Nov 28 and before any later day existed:* the harsh reading
    pays the lower of the lowest listings at an hour's two ends. A unit he cancelled to post again lower looks,
    in the count, like a sale at the price the hour began with. (It moved Nov 28's harsh medians by under a point.)
  - The same script prints it; its first held-out day is Nov 29, with the archive of Nov 30.
- **LC1 to LC4 How players' spending moves as the server ages.** (Stated Dec 1, 2026, with the base frozen the same
  morning before any later price existed: `research/studies/server_lifecycle.py --freeze` wrote
  `research/studies/data/lifecycle_2026-12-01.csv` and `.groups.json`; never run again.) The owner's idea, Dec 1,
  after a gold-making video recorded Nov 27: early in a server most gold goes to what the game sells (training,
  riding, leveling professions); once raids open it moves to what players sell each other (consumables, enchants,
  recipes). It is an outside idea, not outside data: every number here is Forever's own. The project already
  assumes a version of it, untested: `priors.yaml: lifecycle_drift_per_week`. Common to all four:
  - *Baskets*, fixed in the script and the frozen file: `leveling_metal` (10 bars, ores and stones professions are
    leveled on), `scarce_endgame` (17 rare gems, essences, elementals, Arcanite Bar, Black Lotus, the high
    enchanting shards), `raid_goods` (14 raid potions, flasks and their herbs and fish, Free Action Potion among
    them), `high_end_recipes` (the three flask recipes, Transmute Undeath to Water, Greater Arcane Elixir, Plans:
    Lionheart Helm).
  - *Prices*: the daily rows' `min_med`, the median over a window's days, API days with 12 or more hours only. Base:
    market days Nov 28 and 29. A good counts on a house with a price on 2 or more of a window's days and a median
    of 20 or more units listed (recipes 3).
  - *Against the house's own level*: every change is a log change minus the median log change of every commodity
    with a price in both windows on that house, so gold piling up in players' bags does not count as a rise. A
    basket's figure is the median over goods of each good's mean over the houses, with a 90% range from resampling
    goods.
  - **LC1 Scarce endgame inputs gain on leveling metal.** Scored at M1 (market days Dec 29 to 31), M2 (Jan 28 to
    30), M3 (Feb 26 to 28); the verdict at M2. The spread: `scarce_endgame` minus `leveling_metal`, both against
    the control. **Supported** if the spread is +15% or more with its range above zero, and above zero on house 114
    and on at least 5 of 7 houses. **Reversed** if its range lies under zero (the owner's H10, that leveling goods
    rise as players at 60 level alts, is the reading that would make it so). Anything else is read again at M3,
    and dropped if M3 is still undecided. What the priors say for M2: about -5% (scarce_material -2% a week to
    week 8 after launch, then +1%; profession_leveling 0). Supported, it goes to the owner as a finding on those
    two drifts.
  - **LC2 High-end recipes rise.** Scored at M2 and M3; the verdict at M3. `high_end_recipes` against the control,
    pooled over the houses where each is listed. **Supported** if +25% or more with its range above zero and the
    median listings count down (fewer players farming the drops). **Dropped** if the range includes zero at M3. Six
    thin goods: a first look, not a rule, whatever it shows. Supported, the plan learns to hold such recipes as a
    finding; there is no drift for `recipe` today (0).
  - **LC3 A spending index.** Each market day from Dec 1 (the new sales count) on each house: of the gold spent on
    two groups, the share that went to endgame goods (`scarce_endgame`, `raid_goods` and every good tagged
    `raid_consumable`) rather than to the goods the leveling routes buy 10 or more of
    (`research/studies/data/power_leveling_routes.csv`); a good in both counts in neither. Gold = `sold_lo` times
    `min_med`. `--index` prints it with each house's slope a week. **It rises** if the slope over Dec 1 to Jan 31
    is above zero on at least 6 of 7 houses, house 114 among them; **it does not** if the slope is at or under zero
    on 4 or more. It only measures, so if it rises it becomes a line on the dashboard (rule 6), and it is the
    variable the other three can later be conditioned on. A first look on the old count, Nov 28 and 29: about 0.5
    to 0.7 already, 114 at 0.68 and 0.71.
  - **LC4 Raid goods stop falling once the raids are open.** From market days Dec 12 to 14 (past the unlock's own
    days, after E1's window) to Jan 9 to 11, `raid_goods` and, beside it, every good tagged `raid_consumable`
    (leveling metal left out), against the control. **Stopped falling** if the lower end of `raid_goods`' range is
    at -5% or above; **still falling** if the upper end is under -5%; anything else undecided. What the priors say
    in absolute terms over those four weeks: about -11% from the drift alone (-4% a week to Dec 30, -1% after),
    more with the raid lift's decay. Stopped, it goes to the owner as a finding on raid_consumable's drift.
  - *The video's named calls*, printed with every `--score` on house 114 in absolute prices, for the record and not
    a bar: Thorium Bar and Mithril Bar down; Arcane Crystal, Blue Sapphire, Huge Emerald, Elemental Earth, Dreamfoil,
    Black Lotus, the Flask of the Titans recipe and Lionheart Helm plans up; Free Action Potion at 25s or more.
    Where the house stood on Nov 28 and 29: Arcane Crystal about 14g (the video said 8g; `universe.yaml` caps it
    at 50g at the Black Market), Free Action Potion 7s and 9s, Black Lotus 80g and 89g against its 50g cap.
  - Dates: M1 in the daily session of Jan 1, M2 of Jan 31, M3 of Mar 1; LC4 on Jan 12; LC3 each Sunday's weekly
    session and its verdict on Feb 1. The windows are market days; their rows exist once each day has closed. The
    scheduled daily study runs to Dec 16 today: the dates after it need a session or a task the owner agrees to.
    (Dec 5: each date has its own scheduled task now. The Jan 12 session also scores C1, whose base and outcome
    windows are written under C1 below; the Feb 1 session also gives C2's final reading.)
- **F3 Selling into someone else's reset.** After a reset on a good, what does a holder who lists at once at the
  lowest listing sell in the next three hours, against one who waits six? Same events as F2.
- **H7 in the Arena.** (What its bar builds, not built Dec 5.) A Gurubashi Arena family that buys what is cheap
  against the other houses, scored against its Murloc twins like every family; it needs the other houses' daily
  rows in the Arena's world (today it reads one house at a time).
- **H7, H5 at 1, 2, 4 and 7 days.** The same script as days are added. For H7 also the half-life of a gap, and
  whether the part that never closes belongs to the house (the neutral houses 116 and 117 keep 15%).
- **X7 The cheap-house purchase held a week.** (Stated Dec 6, 2026, after one week-later pair was seen: Nov 28 to
  Dec 5, 20%+ under, 63% won, median +14%. That pair is the fit and is not part of the reading.) Buy at the base
  (hours 6 to 8 of market day D) every liquid item 20% or more under the other houses' median, as
  `reagents_and_products.py`'s `buy_the_cheap_house` does (its `by_base_day`), and sell at the outcome window of D+7,
  after the 5% cut.
  Held out: the base days from Nov 29 on, full market days only (Nov 29, 30, Dec 2, 3, 4 first; their week ends
  Dec 6 to 11). Per-day reading: the median net of each base day, and the same for any liquid item as the control.
  Read once five held-out base days have their week (the run after market day Dec 11 closes), and once again at ten.
  **Holds** (the Tradeable bar for a week's hold) if the pooled median is above zero and more than half win, the
  day-level range of the median (`day_cluster_ci`) excludes zero, and the median beats the control's on at least 4
  of 5 days. **Fails** if the day-level range includes zero or the median is at or under the control's. Listing
  deposits and unsold units are not counted: a hold reading still has to pass that cost before it builds anything.
  The raids open Dec 9, inside every held-out week: say so beside the reading. If it holds, what it builds is the
  Arena family of "H7 in the Arena" with a week's hold, and a finding for the sell switch's waiting time.
  *Note Dec 13 (no change to the test):* market day Dec 12 has 20 hours but only one (07:00 UTC) of its last four,
  so it has no outcome window and base day Dec 5 gets no week. X7's held-out base days with a week are now Nov 29,
  Dec 3, 4 and, if market day Dec 13 is full, Dec 6; the fifth is Dec 10 (sold Dec 17), after the daily study's last
  run (Dec 16). The read at five moves to the first session after market day Dec 17 closes.
  *Note Dec 14 (no change to the test):* market day Dec 13 has 18 hours (none at 10:00 to 15:59 UTC), so base
  day Dec 6 gets no week either. The held-out base days with a week are Nov 29, Dec 3 and 4; the fourth and fifth
  are Dec 10 and 11 (sold Dec 17 and 18) if those sale days are full. The read at five moves to the first session
  after market day Dec 18 closes.
  *Amendment Dec 14 evening (sale days only; made by the project's coordinator on the owner's behalf after he saw
  the question and answered "keep pushing for more"; he can reverse it):* a sale day needs only its outcome window
  (hours 20 to 23) collected in full, as it would be read on a full day; base days stay full days only. Market day
  Dec 13 lost hours 0 to 5 and kept 20 to 23, so base day Dec 6 gets its week back: the held-out base days with a
  week are Nov 29, Dec 3, 4 and 6, and the fifth is Dec 10 (sold Dec 17). `reagents_and_products.py`
  (`load_outcome_days`, `test_realms(F, sale_days)`) applies it to the +7d purchase only; every other reading is
  unchanged. Why it is safe: the prices X7 reads on its sale day are the same four hours either way; the missing
  hours feed only the state and base windows, which a sale day does not use.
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
- **D1 Do the lifecycle drifts in priors.yaml match what the houses do?** (Stated Dec 5, 2026, before any reading
  counted.) `lifecycle_drift_per_week` adds a weekly trend per tag to every forecast (`lowlevel_mat` +3% until week
  12, `raid_consumable` -4% until week 8, `cooldown_product` -3%, `pre_raid_bis` -5%, `scarce_material` -2% then
  +1%, `collectible` +1%); the numbers came from Classic and from two weeks of one house's Auctionator scans, and
  nothing scored them on the API's days. `src/wowgold/tag_drift.py` reads, per (house, good, market day), the good's
  day-to-day log move of `min_med` minus the market index's move that day on that house (`analytics.market_index`,
  the index the forecast's market drift is half of) minus the priors' own expected move for that good that day (its
  tags' drift / 7 plus the change of its event effect); daily moves capped at +-30%; API days with 12 hours or more,
  consecutive days only, 20 or more units listed. Per tag: the mean x 7 (weekly), with rule 4's item range and rule
  7's day-level ranges (`day_cluster_ci`: goods and days resampled together, and the t-interval on the per-day
  readings). Per-day reading: the tag's mean residual that day; scale +-0.3 a week, either direction counts.
  **Off** when, on 10 or more market days pooled with 20 or more goods, the two-way range excludes zero, the residual
  is 2% a week or more, and it has the same sign on at least 6 of 7 houses: the research update (`find_tag_drift`,
  every run) then proposes half the measured drift against the market for the tag's current phase, inside the
  forecast's -6% to +3%; the owner accepts or ignores it. A tag whose goods had an event effect moving in the window
  (more than a quarter of its rows) is put to him as information only, with no patch: its residual cannot tell a
  wrong drift from a wrong event prior, and the event study after the event decides that one. **Holds** otherwise;
  read again with every research update.
- **C1 Does crafted Tier 1 pull its inputs?** (Stated Dec 5, 2026, before the raids open; research/history/phases.md.)
  The datamined crafted Tier 1 needs Malleable Essence of Nature from disenchanted Hyjal Summit and Barrow Deeps gear,
  so its pull on the other inputs can only start after the first kills. House 114, commodities, lowest listing
  (`min_med`, days with 6 hours or more). Group: Rugged Leather, Rugged Hide, Cured Rugged Hide, Enchanted Leather,
  Runecloth, Bolt of Runecloth, Mooncloth, Felcloth, Heavy Thorium Bar (and the essence itself if it is listed: its
  first listed day is recorded, not scored). Control: commodities with no raid and no `crafted_tier_mat` tag, at
  least 20 units listed on both windows. Per-day reading: the group's median log change from the base window to that
  day minus the control's. Base: market days Dec 1-8; outcome: Jan 5-11; scored Jan 12 (the lifecycle scoring day)
  with rule 4's item range and rule 7's day-level ranges. **Supported** if the difference is +0.10 or more and both
  ranges exclude zero: the hold-leather advice stands and the `crafted_tier_mat` profile (runup 0.2, peak 21 days)
  goes to the owner as confirmed; **dropped** if the item range lies inside -0.05 to +0.05: the advice is withdrawn
  and a smaller profile is proposed; anything else is undecided and is read again Feb 1.
- **C2 How fast does the raid run-up fade?** (Stated Dec 5, 2026; research/history/phases.md.) The prior keeps half
  of a raid unlock's lift after 21 days (`persist: 0.50`); Classic guides said stockpiles burned through in about two
  raid weeks. House 114, the same control as C1. Group: commodities whose raid tag's ramp ends the day before the
  unlock (E1's "raid" group), and the flask herbs (Dreamfoil, Mountain Silversage, Golden Sansam, Gromsblood,
  Plaguebloom, Icecap, Black Lotus). Per-day reading: the group's median log level against Nov 24-27, minus the
  control's. The run-up's size is the reading on Dec 8; the answer is the first market week after Dec 9 whose
  seven-day median reading is under half of it, and the first under 0.10 (the spring buy window opens there). Read in
  each Sunday's weekly session from Dec 20; final Feb 1. **The prior holds** if half of the lift is still there on
  Dec 30 (both ranges above half of Dec 8's reading); **faster than the prior** if the reading is under half by Dec 30
  with its range under it: a shorter `decay_days` or a smaller `persist` goes to the owner as a finding. Whatever
  the verdict, the week counts go into phases.md as the timing of the spring stock window.
  *Note added Dec 6 (no change to the test):* Dreamfoil, Golden Sansam and Mountain Silversage also carry
  `hyjal_raid`, whose prior peaks 14 days after the unlock (Dec 23, runup 0.3, confidence 0.2): that second hump is
  why the forecast and the raid shopping list say these herbs sell best Dec 18 to 29, where STRATEGY.md says sell
  before the unlock. The Dec 16 raid study cannot see a Dec 23 peak. The Sunday readings of Dec 27 and Jan 3 are the
  first that can: say beside them whether those three rose into Dec 21-25 against the other flask herbs.
- **C3 The test realm as the earliest signal.** (Stated Dec 5, 2026.) From January, the weekly research session reads
  the test realm's client builds (the same `wago` tables, the PTR product) for new items, recipes and spells. A new
  raid consumable, resistance good or crafting material gets a stated test here before its update ships, and its
  first price is the day it appears in a live build's tables. Nothing is bought on a datamine (play money rules).

## What gets built when a bar is met
The owner, Dec 5, 2026, after H7 was built as the other houses' price beside every item and a sentence on sell
lines: "i like it - keep adding more things like that". So a result that clears a bar becomes something he sees,
on the dashboard pages, the sell lines or the addon, in the same session, as a number shown (rule 6); what it would
change in the advice still goes to him as a finding.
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
- 2026-11-30, daily session: `reagents_and_products.py` on two full market days (Nov 28 and 29, seven houses: 8,693
  crafted rows on 1,173 goods, 7,637 liquid rows on 764 items) and, new, **one day later** (state on Nov 28,
  outcome in the last four hours of Nov 29, about 39 hours after the base: one pair of days). Nov 28 alone gives
  the first reading back to the digit. The script now puts 90% ranges on the purchase test and prints each
  held-out score house by house, with the count of houses an added predictor improves by 0.02.
  - **H7.** Both days: 31% of the gap closed in 15 hours (28% to 34%; Nov 29 alone 33%, 29% to 37%); held out it
    ranked the moves on 7 of 7 houses (0.34; house 114: 0.32). One day later 37% had closed (33% to 41%); held out
    0.34 on 7 of 7 (114: 0.33). The purchase, 20%+ below the other houses and sold after the cut: the same day 44%
    beat the cut (42% to 46%) with the median at the cut, as on day one; **a day later 52% won (49% to 55%) with a
    median of +1.6% (-0.2% to +3.8%)**, against 34% (33% to 35%) and -5.0% for any liquid item. That is the line
    of the tradeable bar with both ranges across it, on one pair of days, deposits and unsold listings not counted.
  - **H5.** Both days: listed quantity up 10% in the morning, the price 0.9% lower by night (0.7% to 1.1%); up 30%+
    the price rose in 35% against 42% when the quantity held. A day later 0.6% lower (0.3% to 0.9%) and the two
    groups no longer differ (42% against 41%). Held out, quantities alone ranked 0.18 the same day and 0.11 a day
    later (7 of 7 both; house 114: 0.18 and 0.05). Added to the price gap they moved the ranking from 0.344 to
    0.349 the same day and from 0.340 to 0.334 a day later, better by 0.02 on 0 of 7 houses at both. Weaker than
    the first reading made it look: real on its own, nothing on top of H7.
  - **H9.** 51 hours in a row (was 27). Listed quantity: lowest 14:00 UTC, highest 05:00 UTC, 47% apart, houses
    agree 0.96. Sales an hour: about 3% of the day from 10:00 to 14:00 UTC, about 5% from 01:00 to 05:00 and at
    20:00 and 22:00. Price, drift taken out: 4.5% higher at 17:00 than at 05:00 UTC (was 5.5%), houses agree 0.51
    (was 0.47). Still two days of one weekend.
  - **H3.** Both days, 15 hours: reagents 10% dearer than elsewhere, the product +0.5% beyond its own move (0.2% to
    0.9%; the range now clears zero). A day later +1.5% (0.9% to 2.2%). Held out it adds nothing: 0.353 becomes
    0.351 the same day and 0.388 becomes 0.389 a day later (better by 0.02 on 0 and on 1 of 7 houses). In the fit
    and not out of it, so by rule 3 not a result yet. House 114's daily scans: unchanged, no verdict.
  - **H4.** Both days: product 10% dearer, its reagents +0.1% in 15 hours (-0.1% to +0.3%); a day later -0.1%
    (-0.4% to +0.2%). Per reagent, held out, the state of its products made the ranking worse at both horizons
    (0.25 to 0.23; 0.22 to 0.21).
  - **H6.** Weaker. Both days: twice the reagent listed, the product 0.6% lower (1.5% lower to 0.3% higher); on
    Nov 29 alone +0.2%. A day later 1.7% lower (0.0% to 3.3%).
  - **H2.** Both days: margin 10% fatter than elsewhere, product -2.4% (2.1% to 2.6%), reagents +0.6% (0.4% to
    0.8%); fattest tenth: product -15%, fell in 72%; thinnest tenth +5%, rose in 60%. A day later: product -3.7%
    (3.2% to 4.2%), reagents +0.7% (0.3% to 1.1%); fattest tenth -34%, fell in 76%; thinnest tenth +11%, rose in
    62%. Holds, and the product keeps closing it.
  - **H1.** Both days: a recipe 10% dearer shows as 4.3% in the product (3.8% to 4.9%), 6.6% noise-corrected (5.5%
    to 7.8%). The plain figure differs by day (3.4%, then 5.3%); the corrected one does not (6.5%, 6.8%). 52% of
    crafted goods sell under their reagents.
  - **H8.** 140 named goods against 850 others: they sell 2.1 times as much (1.7x to 2.8x; Nov 29 alone 1.8x) at
    margins 14% fatter (5% to 19%). Across houses as before: where the writ is listed more the good sells more
    and is cheaper.
  - **B1.** 51 hours in a row, 1,317 items: 5% of the Alliance house's last 6-hour move showed on his house in the
    next 6 (2% to 8%); the foreign house 0% (-2% to +2%); the reverse -1% (-3% to +1%). Run on each day alone
    (the middle 12 hours of a day): Nov 28 5% (1% to 8%), **Nov 29 1% (-3% to +4%)**. The gap closes from both
    sides: 17% of it in 6 hours on his house, 15% on the Alliance house (was 22% and 13%).
  - Nothing clears a bar: Supported needs five full days and the archives hold two.
- 2026-11-30, daily session, **F2 first run** (`what_resetters_made.py`; write-up
  `research/studies/2026-11-30-what-resetters-made.md`). 1,688 resets on the seven houses in 51 hours; 867 followed
  for 24 hours, all of market day Nov 28 (two hours before it included), so this is one day and a first reading.
  - Thin goods (under 20 sold a day), 127 resets on 120 goods: **12% ended ahead under the kind reading (7% to
    17%), 9% under the harsh (5% to 13%)**; median 47% under what was paid (34% to 58%), harsh 53% (43% to 60%).
    Nothing sold at his price in 24 hours after 84% to 87%; somebody stood under 90% of it within 24 hours after
    98%, within two hours after 57%. The median under zero on all seven houses (house 114: 1 of 32 ahead). The
    rule's word: "a first reading on one market day of resets, leaning: it does not pay".
  - Beside the bar. A day's deposit is a median 42% of what these units cost (they are bought near the merchant's
    price); with no deposit at all the median is -5% and 13% end ahead, so the direction does not hang on the
    deposit. 32 of the 127 took units listed at or under 1.05 times the merchant's price: merchant-floor sweeps
    (or a seller taking such a listing back), not resets. The mean is +1% (-40% to +59%) with 87% of all gains in three resets; weighted by cost -25% (-40% to
    -17%). The lowest listing 24 hours on stood a median 1.4 times what he paid: what is left may yet sell.
  - The splits fixed beforehand. By speed: 20 to 200 a day 22% ahead (18% to 27%), 200 or more 18% (14% to 21%).
    By book: **3 to 5 listings 51% ahead kind (44% to 59%), 31% harsh (25% to 38%)**; 6 to 15 listings 23% and 12%;
    16 or more 11% and 5%. A nearly empty book protects a reset; thin sales do not.
  - Six hours, by day: Nov 29's resets repeat Nov 28's (thin goods 8% ahead on both days; all resets 17% and 19%).
  - The check on the cost: one raw pair is an hour apart (Nov 29, 10:26 and 11:26 UTC; Nov 28's first snapshot
    carries no time and its second is 13 hours later). 7 resets in it, most of them plain buyouts by their listings
    (many sellers' cheap listings gone at once; one could have been a seller alone). The
    true cost lay inside the bracket for 4 and above it for 3 (by 1%, 7%, 18%), a median 2% over the low cost:
    the count leaves out listings with under two hours left, which were among the cheapest.
- 2026-11-30, daily session, **F2b stated and run on the day that shaped it** (in the fit; not a result). Thin goods
  above the merchant's floor, 95 resets: 30% ahead kind (22% to 38%), 25% harsh (18% to 33%); median -15% and
  -17%. Goods selling 20 to 200 a day (219): 58% ahead kind (52% to 63%), 49% harsh (43% to 54%); median +11% and
  -1%. 200 or more a day (351): 75% (71% to 79%) and 50% (45% to 55%); median +29% and 0%. The two readings are 30
  points apart exactly where it would matter, and the kind one gives him every unit that sold above his
  break-even. Its first held-out day is Nov 29.
- 2026-11-30, daily session: S1 not run. The release `raw-2026-11` holds no pair for market day Nov 30 yet (it
  closes at 10:00 UTC on Dec 1). E1 is the Dec 16 session's. Nothing cleared a bar today, so nothing was built
  and no finding was raised.
- 2026-12-01: LC1 to LC4 stated (the owner's idea after a video on how spending moves as a server ages) and their
  base frozen before any later price: `server_lifecycle.py --freeze`, 329 rows (47 goods on 7 houses; 13 thin
  rows without a base, recipes and flasks on the small houses). Nothing scored; the first reading is M1 on Jan 1.
- 2026-12-02: G1 stated, then run on the raw files of market days Nov 27 to 30 (seven snapshots; the two without a
  time placed by their ids) and his log: 48 posts in their window. The one with a logged id that a snapshot held
  (Nov 28, 3 units) sat there under that id with the logged item, quantity and price: the game's id is the API's.
  46 were never seen (Nov 27's posts were sold or expired before the next snapshot; the Nov 30 posts came after its
  last), one was ambiguous (9 identical listings). One whole exit, an expiry across a 13-hour pair, which the count
  left out of sold_lo and sold_hi alike: outside the bar. **Not enough cases yet** (0 of 20). His listings are
  posted in his evening for 8 hours and the raw files are 10:26 and 11:26 UTC (3:26 am Phoenix), so they almost
  never cross that hour: cases come only if more snapshots are kept (the hourly collector holds every hour's book
  while it diffs; a few rows a day for his own posted ids would do).
- 2026-12-02: method, not a reading. Rule 7 added (day-level ranges and sequential looks, for tests stated from
  now on). `research/studies/days_needed.py` read the Log's per-day numbers: H7 (28%, 33%) already excludes zero
  on days alone, and a range 10 points wide needs about 4 days (8 if the days scatter twice as much); H1's plain
  figure (3.4%, 5.3%) needs 3 days to exclude zero, its noise-corrected one (6.5%, 6.8%) 2; B1 (5%, 1%) needs
  about 5 days, 8 for a test to find it four times in five (12 and 24 if the days scatter twice as much). H5's
  second day is not in the Log by itself (inferred from the pooled figure), so its line is the roughest. Two
  days give one difference: these are guides, and Supported still needs five full days. On a synthetic market
  the X1 script recovered a planted closing to within 0.02 and reported nothing on a null; when the share that
  closes moved from day to day its item range was less than two thirds as wide as the day-level ones.
- 2026-12-02: method, not a reading. G1's labels were wrong before this fix: `own_listings.py` took the game's
  AUCTION_CANCELED ("cancelled_now") for a cancel and then refused the listing's sale mail, but the event fires
  whenever an auction leaves his list (Nov 30: the alt's posts went within a minute and their sale mails followed;
  a Thick Armor Kit on Nov 28; Dec 2: 31 writs at the minute their 8 hours ended). An early end is now a sale when
  its sale mail follows, a cancel only when he clicked cancel (the addon's `asked`, from Dec 2) or a cancel mail
  says so, and "sold_or_cancelled" (not scored) until then. Also repaired when read: a post of several pieces of
  gear logged its unit as the buyout over the pieces (Dec 1: "unit 100" for writs at 31s each). No G1 case was
  in the bar before this either (0 of 20), so the Dec 2 reading stands.
- 2026-12-05, daily session (the first since Nov 30; the scheduled task delivered no run Dec 1 to 4):
  `reagents_and_products.py` on the archives to market day Dec 3. It used five full days (Nov 28, 29, 30, Dec 2,
  Dec 3); Dec 1 is left out (18 hours on house 114). The same-day readings pool four days, a day later three pairs,
  2 and 4 days later one pair each. Readings are in the table under "Dec 5". What moved:
  - **H7** holds on four days (31% of the gap closed the same day, 40% a day later; held out 7 of 7 at every
    horizon, house 114 0.30). The purchase a day later got weaker with two more pairs: 51% won (48% to 52%), median
    +0.3% (-1.2% to +1.7%), against +1.6% on the first pair. Longer: 2 days 53% won, +2.9% (+0.2% to +5.0%);
    4 days 58% won (54% to 61%), +6.6% (+3.3% to +11.0%); one pair each, the base Nov 28 or 29, the days the 20%
    line was first read on, so in the fit. Any liquid item 4 days on: 42%, -4.7%. Deposits and unsold listings
    are not counted. Supported needs a fifth full day in the same-day pool.
  - **B1 faded**: 2% over 135 hours (0.5% to 3.5%), from 5% over 51. Read on the days alone it was 5% then 1%.
  - **H9's price tide** firmed: 5.9% from 06:00 to 21:00 UTC, the houses agreeing 0.80 (was 0.51 on two days).
  - **H3**'s same-day figure is back across zero (+0.4%, -0.1% to +0.8%); held out it still adds nothing at any
    horizon. H4 not shown at any horizon. H6 shows a day later (-3.3%) and not at the other horizons.
  - H2, H1, H8, H5: as before, see the table.
  - The daily scans (D1, 18 days): not supported.
  - Nothing clears a bar; nothing built; no finding raised.
- 2026-12-05, daily session: **S1 read on the Nov 30 pair** (`buyers_order.py`, run once): 333 certain fills;
  1 of 3,673 cheaper listings unchanged (0.03%, bar under 1%), 1,106 of 1,106 newer listings at the fill's price
  gone (bar 95%), 110 of 3,666 older long-dated ones gone (3%, under a third of the newer ones' rate). **The order
  holds**: the sales count's walk from market day Dec 1 stands.
- 2026-12-05, daily session: **F2 and F2b have their verdicts: resetting thin goods does not pay.**
  `what_resetters_made.py` on five market days of resets followed 24 hours (Nov 28 to Dec 2; 3,818 resets on the
  seven houses). F2, thin goods: 127, 134, 151, 126 and 96 resets a day, kind median -47%, -37%, -30%, -31%, -35%,
  5% to 12% ahead each day; pooled 634 resets: -35% (-39% to -31%), 8% ahead (7% to 10%); every house under zero
  (house 114: 158 resets, -35%, 6% ahead). With no deposit at all the median is -5% and 12% end ahead. F2b, the
  resetter who follows the market down, thin goods above the merchant floor, held out Nov 29 to Dec 2: 417 resets,
  kind -11% (-16% to -6%), 35% ahead (31% to 39%); harsh -15%, 30%; the kind median under zero on every day
  (-15%, -10%, -8%, -11%); house 120 alone was above zero under harsh (+4%). Beside it, for goods that sell 20 or
  more a day, kind says ahead (+11%, +28%) and harsh says -5%: the two readings still split there, untested by a
  bar. By the agenda's build list, resets of thin goods stay off the flip board.
- 2026-12-05: D1 stated (lifecycle drifts against the houses, `tag_drift.py`) and wired into every research update.
  A first look on market days Nov 29 to Dec 4 (6 days, under the bar's 10: not a reading), weekly, against the market
  index: `lowlevel_mat` +3.2% (the prior +2.8%: on plan; house 114's low herbs flat to up, so the Dec 5 consensus
  note that low-level herbs fell 24-30% is not what our houses show); `collectible` -44% where the prior says +1%
  (7 of 7 houses); `pre_raid_bis` -28% (prior -5%); `raid_consumable` +1.5% where drift and run-up together said
  +12%, about 11% a week short on 7 of 7 houses (event-driven: the Dec 16 study's question, not D1's). While building
  it: house 111's market index went x1,000,000 for one day (Dec 1) because one hour's joke listing (9,999,999,999c,
  the only Dense Sharpening Stone left after a sweep) set the day's mean market value to 55,555g and so the item's
  index weight; fixed in `market_index` (weights from each item's median price) and `daily_from_archive` (hours over
  10x the item's median hour left out of the day's typical prices). House 114 had no such day yet.
- 2026-12-05: `power_leveling_goods.py` (H10, rerun Dec 16) and `server_lifecycle.py` (LC1 to LC4) now run in tests on
  a planted store; two faults fixed on the way: H10 read only the last three months (from February its early window
  would be gone) and crashed when the Auctionator backfill was empty.
- 2026-12-05, evening daily session: `reagents_and_products.py` with market day Dec 4 added (six full days, Nov 28
  to Dec 4 less Dec 1; same-day readings pool five, a day later four pairs, 2 and 4 days two pairs each).
  - **H7 is Supported** (bar: five full days pooled, range clear of zero, held out positive on 6 of 7 houses and on
    114): 31% of the gap closed the same day (29% to 33%), held out 7 of 7 (114: 0.29). Not tradeable: buying 18% or
    more under the other houses and selling a day later, four pairs: 50% won (48% to 51%), median -0.3% (-1.7% to
    +1.0%), after the cut; two pairs at 4 days: 54% won, +3.6% (+1.3% to +6.0%). H7 was stated before rule 7, so
    its bar is read without the day-level range.
  - **Built** (what the bar names): `src/wowgold/crosshouse.py`, the other houses' median price and the gap (house
    level taken out, the study's 6-hour window and liquidity) beside every item on the market and item pages, and a
    sentence on every sell line 0.20 or more out of line (18% under, 22% over). On the real data of Dec 5: 498
    items compared, median gap +3%, 144 of them past the line. Waiting a day when cheap and selling when dear is
    behind `selling.cross_house` (false): research finding `R20261205-2159-01` for the owner (it changes nothing
    while he saves for riding). The Arena family is listed under Next tests.
  - Moved: H3's same-day figure is clear of zero again (+0.5%, +0.1% to +0.8%) and still adds nothing held out. H6
    shows at the same day, a day and 4 days. B1 faded further (1.7%). H9's houses agree on the price tide 0.87.
  - Next tests: G1 has 16 of 20 cases (2 known ends, both expiries, counted 0 in sold_lo: right); P1 has 3 of 5
    recorded market days (Dec 2 to 4); P2 2 of 5; S2 4 of 5 raw pairs. None read today.
- 2026-12-05, after the evening session: the owner liked the H7 build ("keep adding more things like that"),
  written under "What gets built when a bar is met". Finding `R20261205-2159-01` stays pending until he answers it.
- 2026-12-06: the research update's event study (`find_event_studies`) measured a tag as soon as one day of its
  peak window existed: for `hyjal_raid` (peak Dec 23) the Sunday run of Dec 20 or 27 would have read a day or two as
  the peak and proposed a new prior. It now waits until the window has closed (tests/test_event_studies.py). The
  forecast scorecard now reads per demand tag (`forecast.scorecard_by_tag`, the dashboard's "By kind of good"): on
  Nov 28 to Dec 4 no tag's forecasts lose to standing still past doubt; 14 of 90 tag and horizon pairs beat it (leveling
  +1d by 4.0 log points x100, 2.1 to 6.3). Checked and fine: the scan-to-API switch is unbiased at the median on the
  one overlap day (Nov 27, 7,059 goods: 0.3%), though 18% of goods differ by more than 20% that day, so a single
  good's move across the switch is noise; the joke-listing hours on house 114 (8 in a week, 3 goods) are filtered by
  the medians and liquidity tests of every advice path.
- 2026-12-06, round 3 of the gaps: `sales_of_every_item.py` (write-up `2026-12-06-sales-of-every-item.md`) measured
  the rule "30% of the listing sells a day" the tools used for 6,410 of house 114's 7,514 goods. A measurement, not a
  test: nothing was stated in advance. Dec 1 to 4, seven houses: goods 153% (134% to 173%, goods and days resampled;
  144% to 162% on the days), gear 38%, recipes 36%; only goods of 100g and over sit at the rule (35%). Of the goods'
  share 23% a day is certain (units taken from a listing still there). Read forward as the tools use it, the count
  says the next day with log error 0.54 against the guess's 0.86. Built: `auctionator.daily_sales`, the count for
  every good from the daily rows. The paper record and the odds check now read with rule 7: a verdict or a refit
  needs the per-day gaps' 90% range on one side, and a result counts at its date (`docs/MODEL.md`).
- 2026-12-06, weekly research: **LC3, first Sunday reading** (`server_lifecycle.py --index`, market days Dec 1-5 on
  the new sales count). The endgame share sits at 0.54 to 0.73; slopes a week: 111 +0.06, 113 -0.10, 114 -0.04, 116
  -0.12, 117 -0.07, 120 +0.05, 124 +0.09 (3 up, 4 down; on the stated rule that is "does not" so far, but five days
  hold no verdict, which is read on Dec 1 to Jan 31). House 114: 0.75 on Dec 1, 0.70 to 0.72 since, while the gold
  spent on both groups rose (endgame +64%, leveling +96% from Dec 1 to Dec 5). C2 starts Dec 20.
- 2026-12-13, weekly research: **LC3, second Sunday reading** (`server_lifecycle.py --index`, market days Dec 1-12).
  The endgame share rose on all seven houses; slopes a week: 111 +0.08, 113 +0.07, 114 +0.07, 116 +0.12, 117 +0.09,
  120 +0.10, 124 +0.09 (7 up; on the stated rule that is "rises" so far, the verdict is read on Dec 1 to Jan 31).
  House 114: 0.70 to 0.72 on Dec 2-5, 0.78 on Dec 7, a peak of 0.85 on Dec 9 (the raid unlock), 0.79 on Dec 11-12.
  The rise is the raid week's; whether it holds past the run-up is what the next Sundays read. C2 starts Dec 20.
- 2026-12-06, daily session: `reagents_and_products.py` with market day Dec 5 added (seven full days, Nov 28 to
  Dec 5 less Dec 1; same-day readings pool six, a day later five pairs, 2 days three, 4 days two, and the first
  week-later pair, Nov 28 to Dec 5). Readings are in the table under "Dec 6". What moved:
  - **H7** holds (31% same day, 39% a day later, 41% a week later; held out 7 of 7 at every horizon). The purchase a
    day later weakened again: 49% won, median -1.0% (-2.1% to 0.0%). The first week-later pair is the strongest
    reading yet: 20% or more under the other houses, 63% won (60% to 66%), median +14% (+10% to +19%), against
    43% and -4.6% for any liquid item. It is one pair, its base is Nov 28 (the day the 20% line was chosen on, so
    in the fit), and deposits and unsold listings are not counted: a lead to state, not a result. Stated under
    Next tests as X7 before any held-out week exists (read after market day Dec 11).
    The script now prints each purchase per base day with rule 7's ranges (`by_base_day`). A day later, by base
    day: Nov 28 +1.6% (52% won), Nov 29 +0.5%, Dec 2 -1.4%, Dec 3 -2.6%, Dec 4 -3.7% (45% won): falling each day.
  - **B1 is across zero** for the first time (1.0%, -0.2% to +2.2%): the Alliance house's lead on his house has
    faded from 5% over 51 hours to nothing measurable over 182.
  - H3 at a week: +0.8% (0.0% to +1.6%), still nothing held out. H6 at a week 2.1% (0.0% to 4.0%). H4 not shown at
    any horizon. H2, H1, H8, H5, H9: as before.
  - Nothing new clears a bar; nothing built; no finding raised.
- 2026-12-06, daily session: **S2 read: the repost mark does not separate** (four pairs, Dec 2 to 5; Dec 1's pair
  is 2.6 hours apart and was skipped by the script). Whole listings counted sold carry a twin less often than
  listings partly bought (-5.0 points, -8.2 to -1.4 on goods and days), on every day. `repost_units` stays out of
  the hourly rows; the doubt in sold_lo's whole-listing part goes to P1d. About 4% to 5% of sold_lo units are
  marked a day. Details under S2.
- 2026-12-07, daily session: `reagents_and_products.py` with market day Dec 6 added (eight full days, Nov 28 to
  Dec 6 less Dec 1; same day seven, a day later six pairs, 2 days four, 4 days three, a week two). Readings are in
  the table under "Dec 7". What moved:
  - **H7** holds (31% same day, 39% a day later, 38% a week later; held out 7 of 7 at every horizon). The purchase
    a day later, which had fallen each base day, turned on the newest one (Dec 5: +4.2%, 56% won); pooled it is
    back at the line (50% won, median -0.1%, -1.3% to +1.0%): still not tradeable. At 4 days, three pairs: 55%
    won, +3.8% (goods and days +0.2% to +6.9%). **X7's first held-out base day** (Nov 29, sold Dec 6): 20% or more
    under the other houses, median +12.6% after the cut, 60% won, against any liquid item's -4.4%. One of five;
    read after market day Dec 11 as stated.
  - B1 stays across zero (0.6%, -0.4% to +1.7%). H3 a week later fell to +0.4% (across zero). H6 the same day is
    across zero again (0.5% lower, -0.1% to 1.0%). H2, H1, H5, H8, H9, H4: as before.
  - **P1 read** (`research/studies/listing_fates.py`, market days Dec 2 to 6, the recorder's check equal on all
    five raw pairs): P1a holds on 7 of 7 houses (house 114: first in line at the lowest taken within the hour
    54%, second to fifth 38%, +15.9 points, 15.7 to 16.2), largely built into the walk, as written before the
    reading. On his house a matched fresh post is taken within the hour 59% of the time and passed by a newer post
    35%; of new posts 40% undercut, 20% match, 40% go above; pulls at the lowest are 5.4% of pulled plus taken
    (5.2% to 5.6%), so the doubt S2 sent to P1d is small there. Details under P1.
  - S2's Dec 6 pair read to complete the record: x - y -0.028, under zero on 5 of 5 days; verdict unchanged.
  - Nothing new clears a bar for building; P1a keeps the posting advice as it is; no finding raised.
- 2026-12-08, daily session: **no new full market day.** Market day Dec 7 closed with 15 of 24 hourly snapshots on
  all seven houses (none in the hours of 10:00, 11:00, 19:00, 01:00, 02:00, 05:00, 06:00, 08:00 and 09:00 UTC: no
  heartbeat ran), under the 20 the study needs, so `reagents_and_products.py` still reads Nov 28 to Dec 6 less Dec 1
  and A to C were skipped. What it costs the stated tests: P2 needs five full days from Dec 3 and has four (Dec 3
  to 6); market day Dec 8 is already short too (nothing from 10:00 to 13:59 UTC), so P2 waits for Dec 9. X7's
  held-out base day Nov 30 has no week (its sale day is Dec 7), so its fifth base day is now Dec 5 and the read
  moves from the run after Dec 11 to the run after Dec 12, if those days are full.
- 2026-12-09, daily session: **no new full market day again.** Market day Dec 8 closed with 11 of 24 hourly
  snapshots on all seven houses (14:00, 16:00 to 21:00, 23:00, 00:00, 01:00 and 05:00 UTC; the release archives
  agree), under the 20 the study needs, so A to C were skipped and the readings stand as of Dec 7. Market day Dec 9
  has already missed 10:00 to 12:59 UTC, so it can reach 21 hours at most: enough for the study's 20 if the
  heartbeat holds through 09:00 UTC tomorrow. P2 waits for that day; X7's fifth held-out base day (Dec 5, sold
  Dec 12) still needs Dec 12 to be full.
- 2026-12-10, daily session: **no new full market day for the third run.** Market day Dec 9 closed with 17 of 24
  hourly snapshots on all seven houses (13:00 to 04:00 and 09:00 UTC; none at 10:00 to 12:59 or 05:00 to 08:59;
  the release archives and the data branch agree), under the 20 the study needs, so A to C were skipped and the
  readings stand as of Dec 7. P2 still has four of its five days (Dec 3 to 6). Market day Dec 10 has already missed
  10:00 to 12:59 UTC and can reach 21 hours at most if the heartbeat holds through 09:00 UTC tomorrow. X7's fifth
  held-out base day (Dec 5, sold Dec 12) still needs Dec 12 to be full.
- 2026-12-11, daily session: **market day Dec 10 is full** (21 of 24 hourly snapshots on all seven houses; none
  at 10:00 to 12:59 UTC), the first since Dec 6. `reagents_and_products.py` reads nine days (Nov 28 to Dec 6 less
  Dec 1, and Dec 10); Dec 10 adds pairs only at the same day, 4 days (base Dec 6) and a week (base Dec 3), since
  Dec 11 has not closed. Readings are in the table under "Dec 11". What moved:
  - **H7** holds (30% same day, 40% at 4 days and a week; held out 7 of 7). The purchase a week later fell from
    +13% to +8.4% (+5.6% to +12.0%, three pairs; goods and days +1.8% to +15.0%): **X7's second held-out base day,
    Dec 3, was flat** (-0.1%, 50% won) against any liquid item's -5.0%. It still beat the control, but by 5 points
    where Nov 29 beat it by 17. The raids opened Dec 9, inside that week. Two of five; the read stays at five.
  - H9's price tide grew: 7.6% higher at 21:00 than at 06:00 UTC (was 5.4%), the houses agreeing 0.90 (was 0.85).
  - B1 moved back above zero (1.3%, 0.3% to 2.2%), but the reverse is as large (1.1%, 0.0% to 2.2%): the two
    factions move together and neither leads. H4's same-day range is clear of zero by a hair (+0.3%, 0.0% to
    +0.5%), in the fit. H6 a week later grew to 2.5% lower (1.2% to 3.6%). H3 a week later is clear of zero again
    (+0.5%, +0.0% to +1.0%). H1, H2, H5, H8: as before.
  - **P2** has its five days (Dec 3 to 6, Dec 10) but not their outcomes: a 24-hour post made on Dec 10 ends in
    market day Dec 11, which is not archived until it closes (10:00 UTC Dec 12). How it is read is now written
    under P2 (before any number), with `research/studies/p2_listing_length.py`, which refuses a day whose posts
    have no full 24 hours behind them; it ran once to check that it does so, its numbers not looked at. Read in the
    next run.
  - Nothing new clears a bar for building; no finding raised.
- 2026-12-12, daily session: **market day Dec 11 is full** (23 of 24 hourly snapshots on all seven houses; none at
  12:00 UTC), so `reagents_and_products.py` reads ten days (Nov 28 to Dec 6 less Dec 1, Dec 10 and 11). Dec 11 adds
  pairs at the same day, a day later (base Dec 10) and a week (base Dec 4). What moved:
  - **H7** holds (29% same day, 37% a day later, 38% a week later; held out 7 of 7). **X7's third held-out base day,
    Dec 4, lost**: -3.0% after the cut (46% won) against any liquid item's -6.5%; it beat the control by 3.5 points
    (Nov 29 by 17, Dec 3 by 5: shrinking each time). The three pooled: +2.2% (goods and days -2.8% to +9.8%). The
    raids opened inside the last two weeks. X7's held-out list lost Nov 30 and Dec 2 to short sale days (Dec 7, 9),
    so its five are Nov 29, Dec 3, 4, 5 and 6: read once market day Dec 13 closes (the run of Dec 14), if Dec 12 and
    13 are full (Dec 12 has every hour so far). A day later the purchase had its worst base day (Dec 10: -15.9%,
    any liquid item -19.2%): the whole market sold off from Dec 10 to Dec 11.
  - H9's price tide grew again: 9.1% higher at 21:00 than at 08:00 UTC (houses agree 0.92).
  - **P2 read** (`p2_listing_length.py`, once, as written Dec 11): the cap holds (posting 2 hours of a good's sales
    at once beats 8 hours, +7.6% per unit sold on the certain reading, +0.8% on the middle one), the posting hour
    stays irrelevant, and 24 hours against 8 misses its bar by 0.03 points on the full count (it holds on the other
    two and on house 114). One finding raised for the owner (cap and hour, grouped); nothing applied. P2 closed.
  - Under the reset of Dec 11 ("no daily write-ups when nothing changed"), H1 to H6, H8 and B1 are read on Sundays
    from now on, not daily. Today they moved by less than their ranges (B1 again shows both factions leading each
    other equally, 1.8% and 1.6%).
- 2026-12-13, daily session: **market day Dec 12 has 20 of 24 hours** (none at 05:00, 06:00, 08:00 and 09:00 UTC),
  enough for the study's count but with one of its last four hours, so it has no outcome window: the rerun reads
  eleven days and gains **no new pair at any horizon** (H2 to H7 read exactly as on Dec 12). What it costs: X7's
  base day Dec 5 gets no week, so its five held-out days now end with Dec 10 (sold Dec 17), after this study's last
  scheduled run (note under X7). The Sunday reading of the slow ideas, from the state windows and the hours:
  - H1 4.3% (4.0% to 4.7%), corrected 7.6%; H8 2.3x the sales, margins 10% fatter; H9's price tide 9.0% at 21:00
    against 08:00 UTC, houses agree 0.94. All within their ranges of Dec 11 and 12.
  - **B1**: his house after the Alliance house 2.1% (1.1% to 3.1%), the reverse 1.8%, and the house of another
    realm now as large (2.1%, 1.1% to 3.2%; it was 0.2% on Dec 11). What B1 measures on these days is the whole
    market moving together across a 6-hour gap, not one faction leading the other.
  - **G1 read** (the first item of Next tests that today's data can answer: 64 of his listings in the bar's
    window, 14 sold and 5 expired):
    neither bar. His expired listings were never counted as sales (0 of 5); 10 of his 14 sold listings were counted
    into sold_lo (71%, 46% to 90%), one short of the 75% line, the other four inside sold_hi. No finding; a labelling
    question in the script (which listing an expiry mail belongs to) is written under G1.
  - Nothing clears a bar for building; no finding raised.
- 2026-12-14, daily session: **no new full market day.** Market day Dec 13 closed with 18 of 24 hourly snapshots on
  all seven houses (none at 10:00 to 15:59 UTC; the release archives and the data branch agree), under the 20 the
  study needs, so A to C were skipped and the readings stand as of Dec 12 (the Sunday reading of Dec 13 included).
  What it costs: X7's base day Dec 6 gets no week (its sale day is Dec 13), so its held-out base days with a week
  are Nov 29, Dec 3 and 4; the next two are Dec 10 and 11 (sold Dec 17 and 18), both after this study's last run
  (Dec 16), so the read at five is left to the first session after market day Dec 18 closes (note under X7).
  Market day Dec 14 has every hour so far (10:29 to 21:29 UTC). The private lab's daily block is retired (its
  CLAUDE.md, Dec 14): nothing was run there.
- 2026-12-15, daily session: **market day Dec 14 is full** (24 of 24 hours on all seven houses), so
  `reagents_and_products.py` reads twelve days (Nov 28 to Dec 6 less Dec 1, Dec 10, 11, 12 and 14). Dec 14 adds pairs
  at the same day, 2 days (base Dec 12) and 4 days (base Dec 10); Dec 13 serves as a sale day by the amendment of
  Dec 14 evening, so base Dec 6 gets its week. What moved:
  - **H7** holds (28% closed the same day, 37% at 2 days, 38% at 4 days; held out 7 of 7 at every horizon, 114 0.26
    to 0.30). The 4-day purchase weakened from +3.5% (four pairs) to -0.1% (goods and days -5.0% to +5.5%, five
    pairs): base Dec 10, sold Dec 14, lost 10.3% while any liquid item lost 16.3%.
  - **X7's fourth held-out base day, Dec 6 (sold Dec 13), lost**: -2.0% after the cut (48% won) against any liquid
    item's -5.1% (35% won). The purchase has beaten the control on 4 of 4 held-out days (by 17, 5, 3.5 and 3.1
    points), but in money the four pooled are +0.9% (goods and days -2.7% to +6.5%), across zero: on today's
    numbers it would fail the hold bar. The fifth day is Dec 10 (sold Dec 17), read in the Sunday run (DECISIONS,
    Dec 13: "X7 to its five weeks in the Sunday run"). The raids opened inside every held-out week.
  - H1 to H6, H8, H9 and B1 are read on Sundays (Dec 11 reset); nothing to add on a Tuesday.
  - **B: no test worked.** Every item under Next tests is closed (S1, S2, P1, G1 read, P2, F2, F2b), scheduled for
    another session (E1 Dec 16, C1 Jan 12, C2 from Dec 20, LC1 to LC4, D1 in the research updates, X7 on Sundays)
    or a short-horizon trading search, which the owner stopped on Dec 13 (DECISIONS, Dec 13: "Stop: the search for
    short-horizon (1 to 24 hour) trading signals"). F3, "H7 against his own house's history", B2, B3 and "H8 in
    time" are left unstated for that reason; a later long-horizon session can take them up.
  - Nothing clears a bar for building; no finding raised. The private lab's daily block is retired (its CLAUDE.md,
    Dec 14): nothing was run there.
- 2026-12-15, second daily session (14:48 Phoenix): **no new full market day.** The archives' last day is Dec 14,
  already read this morning (#128); market day Dec 15 closes at 10:00 UTC on Dec 16. A to C skipped, readings stand.
  The private lab's daily block is retired (its CLAUDE.md, Dec 14): nothing was run there. Tomorrow (Dec 16) is
  this study's last run.
- 2026-12-16, the raid study (scheduled): **E1 scored once: undecided** (raid slope -0.04, -0.29 to +0.20; control +0.06; raid minus control -0.10, -0.44 to +0.24; research/studies/data/e1_score_2026-12-16.json); it runs again at the next event with a prior. **H10 rerun**: power-leveling goods +7% to +10% from Nov 8-22 to Dec 9-15, the same as the rest of the curated list (+7%), everything else 0%: no separate effect of reaching 60 yet; LC1 at M2 decides. The unlock through its first raid week: research/studies/2026-12-16-raid-unlock-week.md.
- 2026-12-16, daily session (the last; 14:50 Phoenix): **market day Dec 15 is full** (23 of 24 hours on all seven
  houses, none at 15:00 UTC), so `reagents_and_products.py` reads thirteen days (Nov 28 to Dec 6 less Dec 1, Dec 10,
  11, 12, 14 and 15). Dec 15 adds pairs at the same day, a day later (base Dec 14) and 4 days (base Dec 11). What moved:
  - **H7** holds as a ranking (28% closed the same day, 35% a day later, 38% at 4 days; held out 7 of 7 at every
    horizon, 114 0.27 to 0.30). As a purchase it weakened again: a day later -3.2% (goods and days -5.0% to +0.7%,
    eight pairs), 4 days -1.3% (-5.0% to +4.3%, six pairs). Both new base days lost 5.0% after the cut while any
    liquid item lost 7.6% and 9.4%: the cheap house keeps beating the control and keeps losing money in a falling
    market. Not tradeable at 1, 2 or 4 days.
  - X7 gains nothing (no full base day Dec 8); four held-out days, +0.9% pooled, across zero. The fifth (Dec 10, sold
    Dec 17) is read by the Sunday research run (DECISIONS, Dec 13).
  - H1 to H6, H8, H9 and B1 are read on Sundays (Dec 11 reset); nothing to add on a Wednesday.
  - **B: no test worked**, for the reasons of Dec 15 (every Next test closed, scheduled for another session, or a
    short-horizon search the owner stopped on Dec 13). Nothing clears a bar for building; no finding raised. The
    private lab's daily block is retired (its CLAUDE.md, Dec 14): nothing was run there.
  - **The daily study ends with this run** (its last date, Dec 16). From here the agenda is read by the Sunday research
    session (X7's fifth day, the Sunday ideas) and the scheduled event sessions (C1 Jan 12, C2, LC1 to LC4, D1).
    Nixxle's 36-hour check on this Log stops on its own (`health.STUDY_UNTIL`, Dec 18 00:00 UTC).
- 2026-12-20, weekly research: **C2, first Sunday reading** (`research/studies/raid_fade_c2.py`, new: the group is
  E1's frozen "raid" goods and the seven flask herbs, n=186; control C1's, n about 1,000; base Nov 24-27 from the
  Auctionator scans). Run-up on Dec 8: +0.34 (log, against the control). Week from Dec 9: median +0.18 (just over half,
  0.17); week from Dec 16 (four days so far): +0.03, under half and under 0.10; daily Dec 18 -0.06, Dec 19 -0.15.
  The drop from Dec 18 is the Dec 17 herb hotfix (twice the herbs a node; flask herbs are in the group), not
  demand running out: on the stated rule the Dec 30 verdict will read "faster than the prior", and a session must say
  beside it that a supply shock, not the fade, made it. The Dec 21-25 hump of the three `hyjal_raid` herbs is read
  from Dec 27. **LC3, third Sunday reading** (`server_lifecycle.py --index`, Dec 1-19): slopes a week 111 +0.05,
  113 +0.05, 114 +0.04, 116 +0.09, 117 +0.08, 120 +0.05, 124 +0.03 (7 up: "rises" so far; verdict on Dec 1 to Jan 31).
  House 114 held 0.78 to 0.83 since the unlock (0.85 on Dec 9, 0.78 on Dec 19), down from the run-up's peak but
  above the 0.70-0.75 of early December.
- 2026-12-27, weekly research: **C2, second Sunday reading** (`raid_fade_c2.py`, to market day Dec 26). Run-up Dec 8
  +0.34; week from Dec 9 median +0.18; week from Dec 16 -0.06; four days from Dec 23 -0.17 (Dec 25 -0.26, Dec 26
  -0.18). First week under half and under 0.10: Dec 16. The group is now below its pre-run-up base: the Dec 17 herb
  hotfix measured nine days on (`research/history/scripts/dec17_events.py`) has herbs -57% to -64% and potions and
  flasks -44% against the control, so the Dec 30 verdict ("faster than the prior") reads a supply shock, not the
  fade; the session that writes it must say so. The `hyjal_raid` herb hump of Dec 21-25 is not visible in the group
  median. **LC3, fourth Sunday reading** (`server_lifecycle.py --index`, Dec 1-26): slopes a week 111 +0.02, 113
  +0.03, 114 +0.02, 116 +0.06, 117 +0.05, 120 +0.03, 124 +0.02 (7 up, flatter than Dec 20's +0.03 to +0.09). House
  114 0.79-0.83 Dec 17-23, 0.75 on Dec 24-25 (Christmas; leveling spending held while endgame dipped), 0.80 Dec 26.
- 2027-01-01, the M1 scoring (scheduled): **LC1, LC2 and the named calls, first reading** (`server_lifecycle.py
  --score M1`, market days Dec 29-31 against Nov 28-29; all three days on all seven houses with 24 hours covered).
  Control (every commodity) by house: 111 +0.1%, 113 +6.0%, 114 +1.7%, 116 +7.5%, 117 +0.6%, 120 +2.3%, 124 +1.7%.
  Against the control, median over goods with 90% ranges: `scarce_endgame` -25.9% (-38.9 to -8.0; 114 -10.8%),
  `leveling_metal` +12.2% (-0.6 to +27.8; 114 +11.6%), `raid_goods` -16.3% (-42.1 to +0.2; 114 -6.6%),
  `high_end_recipes` -32.3% (-51.3 to +19.3; 114 -28.2%; listings +12.3%). **LC1 spread -34.0% (-49.2 to -13.9)**,
  under zero on all seven houses (114 -20.1, 111 -11.4, 113 -27.4, 116 -32.6, 117 -27.9, 120 -28.2, 124 -27.7). M1
  is not LC1's verdict: **read again at M2** (Jan 28-30). Said plainly: so far it goes against the video and the
  way the reversal rule is written, the owner's H10 reading (leveling goods hold up while endgame inputs fall), and
  further than the priors' about -5% at M2. Part of the scarce fall sits with the Dec 17 herb hotfix (Black Lotus is
  in the basket); the rule does not take it out and neither does this reading. **LC2** (verdict at M3, first look
  only): recipes -32% with listings up 12%, the opposite of its bar. **The video's named calls on 114** (absolute
  prices, base to now): 5 of 11 hit. Hits: Arcane Crystal 14.1g to 15.9g, Blue Sapphire 3.9g to 8.9g, Huge Emerald
  1.08g to 1.09g (flat, counted as up), Elemental Earth 25s to 1.30g, Dreamfoil 23s to 38s. Misses: Thorium Bar 23s
  to 24s and Mithril Bar 12s to 12s (not down), Black Lotus 84g to 77g (down), Free Action Potion 8s to 11.5s (under
  25s), Recipe: Flask of the Titans 159g to 100g and Plans: Lionheart Helm 513g to 298g (down). **LC3, reading at
  Dec 31** (`--index`, Dec 1-31; verdict Feb 1): slopes a week 111 +0.016, 113 +0.020, 114 +0.012, 116 +0.051, 117
  +0.041, 120 +0.020, 124 +0.015: 7 of 7 up so far, flatter again than Dec 26's. House 114 0.79-0.83 Dec 26-30 and
  0.74 on Dec 31 (New Year's Eve). No finding raised: no test is supported.
