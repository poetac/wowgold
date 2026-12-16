# The Dec 9 raid unlock through its first raid week, in market days (Dec 16, 2026)

Script: `research/studies/raid_unlock_week.py` (`WOWGOLD_DATA=<copy of the data branch>`, about 10 seconds; numbers in
`research/studies/data/raid_unlock_week_2026-12-16.json`). Adds to `2026-12-14-raid-unlock-event.md`, which read the
unlock hour by hour to day 4: this reads the API's daily rollups of the seven Normal houses (111, 113, 114, 116, 117,
120, 124) through market day Dec 15, with supply beside price. External findings:
`2026-12-16-raid-unlock-week-external.yaml`; the update is `research/updates/20261216-2024.yaml`.

**Unlock time used:** `config/calendar.yaml` `raids-dec9` start `2026-12-09T23:00:00Z` (Blizzard, Dec 3: 3 pm PST),
inside market day Dec 9. The run-up ends with market day Dec 8; Dec 9 is the first day of the response.

**Data:** every market day Nov 28 to Dec 15 has a row on every house with 15 or more hours covered (house 114: Dec 8
15.3 h, Dec 13 17.0 h, Dec 1 18.6 h, the rest 20-26 h); none was left out for the 12-hour rule. **Nov 25, 26 and 27
are left out**: the API collector started Nov 27 (2 hours that day), and Nov 25-26 exist only as Auctionator scans,
another source with another price, which this study does not mix in. The base is Nov 28-30, eleven to nine days
before the unlock; the prior's 10-14-day ramp had begun by then, so each prior is taken less its own base value.

## The answer in plain words

1. **The raid priors decided on Dec 14 hold through the first raid week.** Raid consumables ran +22% by Dec 8, peaked
   +40% on the unlock day, averaged +19% over Dec 9-15 and sat +15% at the week's end (Dec 13-15), where today's
   prior says +29%, +35% and +16%. Healer goods +32%, +65%, +23% (prior +37%, +45%, +20%). Herbs, enchanting
   materials, endgame crafting goods and elementals sit inside their intervals too. No change proposed for them.
2. **One prior is off: fire resistance did not go to zero.** On Dec 14 it read -2% on day 3 and its persist was cut to
   0.05. Day 3 was Dec 12, the hotfix's low day; it came back to +4%, +20%, +10% on Dec 13-15 (+9%, interval -3% to
   +23%), and +15% over the week (+6% to +25%). One finding: persist 0.05 to 0.20.
3. **The minor resistances kept most of their spike** (frost +53%, nature +39%, shadow +101%, arcane +149% at the
   week's end, 0.5-0.9 of their peaks), far above the prior's +25%. The runup they were given on Dec 14 (0.35,
   halfway from 0.05) came from this same event; it is not proposed again from it. The next unlock is the test.
4. **Pre-raid BoE gear kept falling**: -19% by Dec 8, -30% (-40% to -17%) at the week's end against a prior of -18%;
   the weekly drift finding of the same update (pre_raid_bis -20% a week off the priors) covers it.
5. **Supply rose with the price, not against it.** Units listed of raid goods rose +50% to +100% against the control
   by Dec 8 and stayed there through the week: sellers listed into the spike. The price fell back while listings
   stayed high.
6. **The Dec 11 hotfix, read over the week:** the products it changed held their step (-24%, -30% to -18%, against
   raid goods it did not name), Dark Rune and Death Lotus too (-47%); **the herbs it cut came all the way back** (-13%
   on Dec 12, -3% by Dec 13-15, -6% to 0%). The raid goods it did not name themselves fell 8% from Dec 10.
7. **His kit on house 114** (8 Major Mana Potion, 4 Greater Mageblood, 4 Dark Rune, 4 Sage's Tea): 18.2g Nov 28,
   26.3g Dec 5, 35.8g Dec 8, **43.1g Dec 9**, 39.8g Dec 10, 23.0g Dec 12, then flat at 27.3-27.9g Dec 13-15. The
   Dec 14 study's advice stands: buy the kit each week, not ahead, and outside 6-10 pm Phoenix.

## Table 1: tags against the control (mean over 7 houses, 90% interval widened by the design effect)

| tag | goods (114) | Dec 8 | peak day | peak | week Dec 9-15 | Dec 13-15 | kept | prior Dec 8 / peak / end | supply Dec 8 / week / end |
|---|---|---|---|---|---|---|---|---|---|
| raid_consumable | 162 | +22% (+7..+39) | 0 | +40% | +19% (+8..+31) | +15% (+4..+28) | 0.43 | +29% / +35% / +16% | +51% / +62% / +51% |
| raid_melee | 27 | +21% (+3..+42) | 0 | +41% | +17% (+6..+29) | +13% (+2..+26) | 0.36 | +29% / +35% / +16% | +85% / +90% / +77% |
| raid_caster | 25 | +18% (+1..+38) | 1 | +47% | +17% (+6..+30) | +14% (+2..+27) | 0.33 | +29% / +35% / +16% | +52% / +84% / +74% |
| raid_healer | 24 | +32% (+12..+55) | 0 | +65% | +31% (+19..+44) | +23% (+11..+36) | 0.42 | +37% / +45% / +20% | +49% / +75% / +69% |
| raid_tank | 13 | +11% (-11..+39) | 1 | +57% | +14% (-4..+36) | +2% (-14..+21) | 0.04 | +23% / +28% / +12% | +95% / +116% / +96% |
| raid_hunter | 12 | +2% (-13..+19) | 0 | +23% | +3% (-7..+14) | +4% (-7..+16) | 0.20 | +23% / +28% / +12% | +98% / +96% / +77% |
| resist_fire | 21 | +26% (+14..+38) | 0 | +57% | +15% (+6..+25) | +9% (-3..+23) | 0.20 | +35% / +40% / -3% | +38% / +66% / +50% |
| resist_frost | 10 | +47% (+18..+84) | 0 | +106% | +61% (+46..+78) | +53% (+27..+84) | 0.59 | +34% / +42% / +25% | +37% / +71% / +60% |
| resist_nature | 9 | +46% (+21..+75) | 0 | +89% | +47% (+30..+65) | +39% (+20..+61) | 0.52 | +34% / +42% / +25% | +27% / +49% / +30% |
| resist_shadow | 9 | +119% (+98..+143) | 1 | +173% | +116% (+88..+149) | +101% (+72..+135) | 0.70 | +34% / +42% / +25% | +44% / +55% / +41% |
| resist_arcane | 5 | +79% (+48..+116) | 5 | +168% | +131% (+101..+165) | +149% (+109..+197) | 0.93 | +34% / +42% / +25% | +62% / +89% / +69% |
| hyjal_raid | 13 | +14% (-7..+41) | 5 | +42% | +18% (+9..+28) | +24% (+11..+39) | 0.62 | +41% / +48% / +30% | +39% / +85% / +76% |
| enchanting_mat | 35 | +10% (+5..+16) | 1 | +32% | +17% (+12..+21) | +11% (+7..+16) | 0.39 | +16% / +22% / +15% | +7% / +15% / +17% |
| endgame_crafting | 186 | +5% (+1..+9) | 0 | +11% | +3% (-1..+8) | +2% (-3..+7) | 0.17 | +7% / +8% / 0% | +33% / +32% / +26% |
| pre_raid_bis | 136 | -19% (-33..-1) | -7 | -2% | -26% (-37..-13) | -30% (-40..-17) | | -9% / -18% / -18% | +31% / +33% / +46% |
| farm_herb | 40 | +40% (+25..+56) | 0 | +64% | +31% (+23..+39) | +25% (+16..+35) | 0.45 | +34% / +42% / +19% | +20% / +38% / +31% |
| farm_elemental | 18 | +3% (-4..+10) | -6 | +17% | -3% (-4..-1) | -4% (-9..+1) | | 0% / 0% / 0% | +35% / +51% / +45% |
| crafted_tier_mat | 10 | +5% (-1..+11) | -1 | +11% | -7% (-14..0) | -10% (-16..-3) | | 0% / +22% (day 21) / 0% | +61% / +81% / +77% |

"peak" is the highest market day Dec 1 to Dec 15 (a maximum: it reads high); "kept" is Dec 13-15 over the peak. The
prior columns are today's `config/priors.yaml` (with the calendar's emphasis: resist_fire x1.3, hyjal_raid x1.5) at
the middle of market day Dec 8, at its peak and at day 5, less their base value. crafted_tier_mat's fall is the Dec
8 Mooncloth cut, not the unlock (the Dec 14 study). The pooled daily paths are in the JSON and printed by the script.

## Table 2: the Dec 11 alchemy hotfix over the week (against raid goods it did not name)

| group | goods a house | Dec 12 less Dec 10 | Dec 13-15 less Dec 10 |
|---|---|---|---|
| herbs it cut | 11 | -13% (-16..-10) | **-3% (-6..0)** |
| products it changed (flasks, mana potions, Mageblood) | 30 | -23% (-29..-16) | -24% (-30..-18) |
| crate adds (Dark Rune, Death Lotus) | 2 | -46% (-52..-38) | -47% (-52..-42) |
| reference: raid goods not named, against themselves | 263 | 0 | -8% (-9..-7) |

## Paper bets on the unlock (learn/paper, results frozen in learn/paper_closed)

62 event cards targeted the unlock (dates Dec 8 15:00 or 23:00 UTC, three Dec 12): 12 never filled, 50 filled, 49 of
them on raid-tagged goods. **38 of 50 hit, median return +52%, mean +60%**, about 17g on 34g of paper cost. But 24 of
the 38 hits came within 48 hours of the fill, mostly in the Nov 28-30 cards' first hours: they were quick bounces
off a low listing (the Arena audit's point), not the unlock's run-up. The 12 that expired include Red and Black
Dragonscale (-76%, -64%) and Savory Turtle Stew (-22%). For the Darkmoon Faire's Dec 9 target, 8 of 11 hit.

## Agenda E1 and H10 (scored once, today)

- **E1** (`run_up_before_the_raids.py --score`, house 114): raid slope -0.04 (90% -0.29 to +0.20, 184 goods), control
  +0.06 (-0.18 to +0.29, 132), raid minus control -0.10 (-0.44 to +0.24). Not anchor (needs -0.5 or lower), not
  "every good comes back"; not dropped either, because the raid range reaches under -0.25. **Undecided: the same test
  runs at the next event that has a prior.** (`research/studies/data/e1_score_2026-12-16.json`)
- **H10** (`power_leveling_goods.py --early-until 2026-11-22 --late-from 2026-12-09`): goods one profession levels on
  +10% (66 goods), several professions +7% (23), raid consumables and parts +11% (88), other goods on the list +7%
  (556), everything else 0% (2,477). The leveling goods rose, but no more than the rest of the curated list did: no
  separate effect of reaching 60 yet. LC1 (at M2, Jan 28-30) is the test that decides it.

## What the web adds (sources from this session's searches)

- Onyxia's Lair: three of its four abilities deal fire damage; prep lists name the Greater Fire Protection Potion
  ([rankedboost](https://rankedboost.com/world-of-warcraft/forever/raids/raid-prep/)). A 40-player weekly lockout
  keeps that demand coming each week, which fits the fire tag holding +9% to +15%.
- Dec 10 hotfixes cut enemy melee 25% in the Barrow Deeps and Hyjal Summit and boss health 10-20%
  ([Warcraft Tavern](https://www.warcrafttavern.com/forever/news/barrow-deeps-hyjal-summit-raid-nerfs-wow-forever-hotfixes-for-december-10/)).
  The page names no damage schools; the frost names (Chillhowl's Blizzard, Frost Breath, Frostbolt Volley, Frost Nova),
  Hyjal's Moonfire, Starfall and Lunar Cascade (arcane) and the Barrow Deeps' poison and blight are this session's
  inference for why frost, arcane, nature and shadow protection ran. Not checked against logs.
- Dec 11 hotfix (alchemy and the supply crate), reported by [Warcraft Tavern](https://www.warcrafttavern.com/forever/news/alchemy-supply-crate-changes-wow-forever-hotfixes-for-december-11/)
  and [Icy Veins](https://www.icy-veins.com/wow-forever/news/consumable-adjustments-riad-boss-tuning-absorb-and-drain-buffs-wow-forever-hotfixes-december-11th/).

## Method notes

- Market days, not unlock-anchored bins: Dec 9 holds the 13 hours before the unlock and its first 11, so Dec 9's
  reading mixes the last run-up hours and the first raid night. The hourly study is the better instrument for the
  peak; this one for the week after.
- Control and members as `event_study.py` (trade goods of level 35+, no raid_unlock, Faire or holiday tag, no quest
  turn-ins, 20+ listed in the base, priced every day before Dec 9: 44-57 a house; flat within 2% on 114 throughout).
  Hotfix-named goods are kept in their tags here (the Dec 14 study read both ways).
- Houses as replicates, rho from the daily changes Nov 28 to Dec 6; one event: the houses replicate the market's noise,
  not the unlock.
