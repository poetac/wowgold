# The Discord callouts replayed over Nov 28 to Dec 14 (Dec 14, 2026)

**Question** (owner, Dec 13-14): "most of the discord notifications haven't been actionable ... I want discord as
active as it can be useful. I'd be happy with hourly updates if they were actually valuable." Would the coach's
callouts (PR 79) have been worth his time over the weeks we have, which valuable moments did they miss, and which
new callout earns a place?

**Method**: `wowgold replay` (`src/wowgold/replay.py`, its docstring has the rules in full). One check an hour at
:30 UTC from Nov 28 00:00 to Dec 14 09:00 (393 checks; 354 had a snapshot under 90 minutes old, the rest are hours no
heartbeat ran). At each check the rules see only what was known then: the hourly snapshots of house 114 up to that
hour, the closed market days, his gold and level up to the day before, and his inventory as synced at that hour (the
data branch's own history of `ledger/inventory.json`, from Dec 12 00:14) or, before that, a stand-in made of the goods
his log shows him posting in the next 72 hours. Each callout carries a claim, scored from the data after it, as
strictly as the spike audit:

- sell this now: right only if the lowest listing stayed at 98% of the price or more for 3 hours from the next
  snapshot, with sales counted meanwhile. Worth: against what his mail shows he got within 7 days (else the price 7
  days on), times his units, less the 5% cut.
- sell on every trip (falling): right if the price is lower 7 days on (3 at least).
- buy this now: right if the price was still there an hour on and no cheaper by 5% in the next 72 hours. Worth: the
  next 7 days' median less the price, times his units.
- a step or a state (train, a stage affordable, a goal reached): right if still true a day on.
- noise: wrong, unscorable, or right and worth under 50s (the held-stock floor of the market alerts).

Rerun it: `git worktree add datastore origin/data && cp -r datastore /tmp/ds && WOWGOLD_DATA=/tmp/ds wowgold replay
--from 2026-11-28 --to 2026-12-14T09:00` (about 2 minutes; `--with dip,sell_window` adds the candidates below,
`--only` drops the shipped rules).

## What the shipped coach rules would have sent

| | sent | right | worth |
|---|---|---|---|
| PR 79's rules as shipped | 2 in 16.4 days | 2 | 7s (Thick Leather, Dec 5, a falling good, 9 units) |
| after this change | 1 | 1 | a step: "Enchanting 1 to 130 is affordable", Dec 13, 6 pm |

Plus one coach card a day (17). Quiet for a reason the replay makes plain: most of their conditions only became
true on Dec 13-14 (Enchanting learned Dec 13, level 46 at 1:38 am Phoenix Dec 14, the training table starting at 46,
the Tailoring trigger at 135g that his gold never reached, no prediction card due before Feb 2027). The raid kit was
never 25% under its 30-day median, and Mooncloth never under its 15g floor.

## What went out for real: the market alerts, scored the same way

The 21 headline market alerts sent Dec 6-12 (`learn/alerts/sent`): **none right, 9 wrong, 12 unscorable** (the
snapshots after them were too few, or the good isn't in the hourly set).

- Spikes (sell what you hold into it): 0 of 5 scored held 3 hours. Bolt of Woolen Cloth fell to 6s 20c within 3
  hours of its 2.9x call; Oily Blackmouth to 88c; Filet of Redgill to 40c; the Craftsman's Writ relists to 1s.
- Vendor flips: 5 of 9 wrong, all from Dec 7: Maker's Spark, Golem Heart, Essence of Anarchy, Bottled Screams and
  Lich's Index Finger "listed under its vendor price" of 2g 50s. His own merchant log (the addon's vendor table,
  read Dec 7, 10:55 pm UTC, the evening of the alerts) says a merchant pays 50s for each. Followed with the gold he
  had then (about 32g), each would have lost 7g 54s to 24g 63s. The confirmed-price rule of Dec 7-8 already stops
  this kind; the replay shows why it was needed. The other four (Blinding Powder, Spiritchaser Staff) are not in
  the hourly set: unscored.

## What the rules missed (hindsight, an upper bound)

The best hour for each good he held, when a listing at the lowest price then would have passed the "sell now" test,
against what he really got: **5g 68s in 16.4 days, about 35s a day**. The largest: 80 Small Egg on Nov 29 (2g 28s
over his 4s 49c), 2 Superior Mana Potion on Dec 10 (1g 22s), 110 Heavy Leather on Dec 9 (80s), 53 Thick Leather on
Dec 9 (72s), 500 Thorium Shells on Nov 28 (67s). No purchase of his was 20% or more over a price that stood in the 72
hours before it, for his units: his auction house spending was 35g in the window, and no buy timing callout would have
saved 50s on any of it.

Two more checks from his own log, outside the replay: his posts against the lowest listing at the time cost him
1g 85s in 16 days at most (23 posts under 85% of it, most of them Craftsman's Writs at 1-3c), and his 186 sales netted
75g 62s. The market side of his play is small money next to questing; the hindsight ceiling of better timing on it
is about 35s a day, and a rule only gets a part of a ceiling.

## Candidate callouts tested, not shipped

| candidate | sent | right | noise | worth when right |
|---|---|---|---|---|
| **sell window**: a good he holds, listed 25% over its 7-day median on 2 snapshots in a row, with sales | 57 | 4 | 57 | 38s |
| **buy dip**: a good the plan will buy (Enchanting to 250, the raid kit), 25% under its 7-day median on 2 snapshots | 17 | 4 | 14 | 3g 89s |

Grids tried (rise or drop 15, 20, 25, 30, 40, 60%; 1, 2 or 3 snapshots in a row): the sell window never passed 1 in 7
right or 1g 41s in all; the buy dip never better than 1 in 3 right or 4g in all. The dips that failed were mostly the raid consumables'
fall of Dec 12-13 (Major Mana Potion, Greater Mageblood Elixir, Dark Rune, Greater Cleric's Elixir about 30% under a
week's median): it kept falling, so "buy" was early every time. The Enchanting materials (Soul Dust, Vision Dust,
Lesser Magic Essence) never dipped 25%: commodity books with thousands of units don't. Neither earns a message.

## Changes made

- **A good he holds is called out only when a week of waiting puts 50s or more of it at stake**
  (`coach.held_min_stake_copper`: units x price x the weekly drift), not when the stock is worth 50s. The one held
  callout in the replay was right and worth 7s. The message now says the stake.
- **The cheap raid kit goes out once a raid week** (Tuesday to Tuesday), not once a price day: the same cheap kit is
  one decision.
- **New: a profession rank to train.** When Enchanting or Tailoring reaches a rank's skill (Journeyman at 50, Expert
  at 125, Artisan at 200; level 35 for Artisan) and his cap is still below it, one callout names the rank, the trainer
  (from `config/professions/*.yaml`: Undercity, then Hgarth at Sun Rock Retreat, Annora in Uldaman, Daryl Stack in
  Tarren Mill) and the fee. Every skill point past the cap is lost until he trains, so it is worth acting on within
  the hour. The replay had no such moment (Enchanting was learned Dec 13, Tailoring not yet): it is a step, right by
  construction, and its first test is Enchanting 50 in the coming days.
- **`wowgold replay`** stays: any new rule is a function with a claim, added to `replay.CANDIDATES` and run with
  `--with` before it ships.

## What this does not settle

- 16 days, one realm, one player who plays about 30 hours a week. Before Dec 12 his inventory is a stand-in (goods he
  posted within 72 hours); it misses what he held and never sold.
- The daily coach card is not scored: it carries no single claim.
- The spike alerts keep going out: their floors and thumbs are his (Dec 4-5). 0 of 5 scored held three hours; whether
  they stay on Discord is his call.
