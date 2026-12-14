# Unannounced market shocks: a detector, its record on the known events, and what else it finds (Dec 14, 2026)

Script: `research/studies/market_shocks.py` (about a minute with its panel cache, two from scratch; the same output on
a second run). Detector: `src/wowgold/shocks.py` (its docstring is the method), tested on a synthetic seven-house
market in `tests/test_shocks.py`. Data: the hourly lowest listing (`min`) and units listed (`qty`) of the seven
Normal houses (111, 113, 114, 116, 117, 120, 124), Nov 28 07:00 to Dec 14 07:00 UTC, 385 hours of which 327 have a
snapshot (the collector sleeps with the Mac): the release archives through market day Dec 12, the data branch's tree
after. Read: 1,120 commodities (stackable, not recipes, gear or quest items; a median of 5+ units listed; listed in
half the hours on 5+ houses). Alarms are possible from Dec 1 11:00 UTC (a week of history is wanted; 48 hours is the
least).

## The answer in plain words

1. **It finds the shocks that were sharp and shared, and dates them to the hour.** Of the seven known events since
   Dec 1, it found four as one burst each (the Darkmoon Faire, a merchant-price cut nobody posted, the raid unlock,
   the Dec 11 consumables hotfix), and dated a fifth from the listings alone: the Dec 7 bind-on-pickup change that
   only a fan site reported (below). It missed the Dec 1 hotfix (which the raid study measured as moving nothing that
   matters) and the Dec 8 hotfix's named goods (Mooncloth's -22% came over days, not hours).
2. **It is not early against a Blizzard post.** On Dec 11 the sharp, simultaneous fall began at 23:00 UTC and the
   detector called it at 00:00 UTC, **1.9 hours after** the 22:06 "now live" post (5 pm Phoenix). The raid study's
   "four hours early" was a slow drift from 18:00 that no house-by-house test can tell from noise: in those hours
   0 to 1 of the 50 goods the hotfix named moved even weakly on 5 of 7 houses; 4 did at 23:00, 9 at 00:00, 12 at 02:00.
3. **It is early where nobody posts.** The six camp-station reagents (Lich's Index Finger, Golem Heart, Maker's
   Spark, Essence of Anarchy, Undeath Engine, Bottled Screams) fell 47-68% on all houses from **Dec 8 00:00-03:00 UTC
   (Dec 7, 5-8 pm Phoenix)**. The client tables showed why only in build 71346, created Dec 9 00:58 UTC: their merchant
   price went from 10g to 2g (sell 2g 50c to 50c). No hotfix text, news sweep or history file names it. The
   detector saw it **22 hours before the client build**, and listings doubled to quadrupled at the same time.
4. **False alarms.** With every house's hours rolled by a different whole number of days (nothing is simultaneous any
   more; hour of day and each house's noise stay), a **burst** (many goods at once) came up **0.02 times a day** (one
   in about 50 days) on the full market and 0.14 a day on the 619 tracked goods the research run reads; a proposal
   (a burst or a group that still held a day later) **0.02 a day**, one in about seven weeks. Single goods are
   noisier: 0.64 chance alarms a day (0.17 that also held), against 1.66 a day seen on calm hours. So a single good's
   alarm is a lead to check, not a fact, and only groups become calendar proposals.
5. **Listings that vanished.** A price cannot show a good that stops being sold, so the detector also reads the
   listings: a good listed on 5+ houses that leaves every house at once. Two such shocks since Nov 27:
   - **Dec 7, between 18:04 and 20:04 UTC (11 am-1 pm Phoenix): Gold Nugget, Huge Quartz Gem, Silver Necklace and
     Gold Ring** (the last two too thin for the bar, but their last listing on any house is the same 18:04 snapshot);
     none has been listed on any house since. This is the bind-on-pickup change of the news sweep's fact 15 (grade C,
     foreverchanges.pro, not in Blizzard's text): the data support it and give its hour. Golden Statue was never
     listed.
   - **Dec 8, between 17:00 and 18:00 UTC: Document Box** (the Forever secret quest's item, 25g at a merchant), listed
     on all 7 houses for two weeks, gone from all 7 in one hour and not back in 89 snapshots. Nothing names it.
     Probably made bind on pickup with the Dec 8 hotfixes.
6. **New candidates** (nothing in the calendar, `research/history/forever.md` or the Dec 14 news sweep):
   - **Dec 11 03:00 UTC (Dec 10, 8 pm Phoenix): Waylaid Crates and Sealed Artisan's Writs -30%** on most houses with
     14 other goods (a burst of 20; held -27% the next day). Four hours before the Dec 10 emergency restart (07:00
     UTC), so not that. Most likely the reputation-crate market of the Dec 8 quests deflating at once, or a stealth
     change to crate or writ drops. Worth a look by anyone holding crates.
   - **Dec 13 03:00 UTC (Saturday, 8 pm Phoenix Dec 12): Raw Redgill +313%, Cresting Charm +111%, Greater Arcane
     Protection Potion +81%, Ironfeather +57%, and Golden Sansam, Dense Weightstone, Magic Dust, Mountain
     Silversage, Winterfall Firewater, Sage's Tea +37-47%** (16 of the tracked goods; held +18% the next day). Weak: a weekend raid night looks the
     same, and the null keeps no weekday.
   - **Dec 8 15:00 UTC (the weekly reset): low-level herbs and materials +53%** (Swiftthistle, Wild Steelbloom,
     Kingsblood, Grave Moss, Large Fang, Big Bear Meat, Light Feather, Minor Troll's Blood Elixir; held +32%). The Dec
     8 hotfix's one-time writ quests ("You're Hired!" needs crates of such goods) are the likely buyer; the post gave
     no hour, and this is when their demand arrived.
   - Single goods that held the next day (leads only): Tough Jerky +544% (Dec 2 22:00), Red Dragonscale +216% (Dec 4
     20:00, listings +40%), Light Feather +262% (Dec 6 00:00), Lesser Invisibility Potion +94% (Dec 6 09:00), Tel'Abim
     Banana -69% (Dec 6 22:00), Cresting Charm +122% (Dec 12 23:00). Three are cheap merchant-type goods priced
     in copper (Tough Jerky, Light Feather, Tel'Abim Banana); the client tables show no merchant-price change for any
     of the six, so these are more likely a buyer or a restock than a rule.
7. **What changes for him.** The research run now proposes such shocks as calendar entries (finding type
   `market_shock`, a dated `market_rule` event, estimated; nothing applied). Run on the data as of Dec 14 08:00 UTC it
   would ask about three: the camp-reagent price cut (Dec 8 03:00), the Dec 11 hotfix (the calendar has no entry for
   it, so the event studies cannot measure it until one is accepted), and the Dec 13 03:00 candidate. The coach page
   now calls out, in one line, a shock of the last 24 hours on a good he uses or sells (the raid kit, enchanting
   materials, leather, cloth), 25% or more, with no calendar event behind it. Replayed on the archive it would have
   spoken twice: Dec 12 (Greater Mageblood Elixir -34%, Greater Cleric's Elixir -32%: the Dec 11 hotfix) and Dec 13
   (Ironfeather +57%, Cured Medium Hide +54%, Sage's Tea +37%: the weak candidate). It stayed silent for the raid
   unlock, which the calendar holds.

## 1. The known events

"Named" are the goods each event's post or table named (or its tag); "flagged" means a shock breaking in the window
holds the good. The first alarm is the first hour a named good or a tag of the event was in an alarm or a burst.

| event | hour (UTC) | window | found | named flagged / read | first alarm | against the announcement | the shock |
|---|---|---|---|---|---|---|---|
| Dec 1 consumables hotfix | Dec 1 18:00 | -12 to +24 h | no | 0 / 195 | none | | nothing sharp: food -3%, healing potions -10% in the raid study |
| Dec 7 hotfix (slaying potions, Molt, buzzards) | not published | Dec 7 00-24 | inside the Faire's burst | 1 / 2 | Dec 7 16:00 | | Potion of Beast Slaying in the Faire's burst; cannot be told apart |
| Dec 7 bind on pickup (fan site only, grade C) | not published | | **yes, from the listings** | 4 / 4 listed | Dec 7 20:00 | | every listing of Gold Nugget, Huge Quartz Gem, Silver Necklace, Gold Ring gone between 18:04 and 20:04 on every house |
| Darkmoon Faire (Mulgore) | Dec 7 12:00 | -6 to +24 h | **yes** | 5 / 10 turn-ins | Dec 7 16:00 | +4 h after it opened | burst at 13:00: 29 goods +49% (held +28%); turn-ins 20x over-represented |
| Camp-station reagents, merchant 10g to 2g (build 71346, no post) | not published | Dec 7 00 to Dec 9 12 | **yes** | **6 / 6** | Dec 8 03:00 | **22 h before the client build** | burst at 03:00 (after a 2-hour gap), through 14:00: 19 goods -37%, held -38%; the six fell 47-68%, listings up 2-5x |
| Dec 8 hotfix (writs, reputation recipes) | not published | Dec 8 00-24 | named goods no | 0 / 44 | none | | Mooncloth and the dyes moved over days; the burst of 15:00 (above) is probably its quests' demand |
| Raid unlock | Dec 9 23:00 | -24 to +24 h | **yes** | 35 / 196 | Dec 9 14:00 | -9 h (the final step of a week's run-up) | burst at 13:00 after a 7-hour gap: 72 goods +52%, held +47% |
| Dec 11 consumables hotfix | post Dec 11 22:06 | -12 to +24 h | **yes** | 13 / 50 | Dec 12 00:00 | **+1.9 h after the post** | burst at 23:00: 28 goods -24%, held -28%; flasks, Mageblood, Cleric's, Dark Rune, Death Lotus |

The weekly resets (Dec 1 and 8, 15:00) are read as known too (within 3 hours): Dec 8's is the burst above.

## 2. False alarms

| | single goods a day | that held a day later | bursts a day | proposals a day |
|---|---|---|---|---|
| null: houses rolled by whole days (5 draws, 12.9 days) | 0.64 | 0.17 | 0.02 | |
| calm hours (6.0 days in no known window) | 1.66 | 1.16 (shocks) | 0.17 | |
| null, the research run's 619 tracked goods (a burst needs 8) | | 0.14 | 0.14 | **0.02** |
| calm hours, the 619 tracked goods | | 0.83 | 0.33 | |

The null's weak movers an hour (one sign): median 1, q90 4, q99 8, q99.9 10; the burst bar on the full market is 14
(1.25% of the goods read), reached in 0.03% of the null's hours. Calm hours hold real unannounced moves as well as
false ones, so their rate is an upper bound and the null's the floor.

Why 6 of 7 houses for one good's alarm (the task said 5 or more): in a sweep on the same data, at z 6 with the q90
scale, 5 of 7 let in about 4.9 chance alarms a day (13.3 seen), 6 of 7 about 0.8 (6.5 seen). A burst's weak movers
keep 5 of 7: there the count of goods carries the evidence. The volatility is the q90 of the good's own |move| over the
week before, not its median: a thin good's lowest listing sits still most hours and jumps on the rest, and a median
scale let through about three times the chance alarms.

## 3. Candidates outside every known window

| break (UTC) | first seen | move | held next day | goods | reading |
|---|---|---|---|---|---|
| **Dec 11 03:00** | 05:00 | -30% (burst of 20) | -27% | Waylaid Crates (Expert Curiosities, Expert Ore, Artisan Parts, Journeyman Parts), Sealed Artisan's Writ, Lesser Spellblasting Potion, Incense Candle, Elemental Water | crate and writ market deflating, or a stealth drop change |
| Dec 13 03:00 (tracked goods) | 04:00 | +39% (16 goods, 10 at the peak) | +18% | Raw Redgill, Cresting Charm, Greater Arcane / Nature Protection Potion, Ironfeather, Golden Sansam, Dense Weightstone, Magic Dust, Mountain Silversage, Winterfall Firewater, Sage's Tea | Saturday raid night, or new demand |
| Dec 2 22:00 | Dec 3 02:00 | +544% | +300% | Tough Jerky | a buyer; copper |
| Dec 4 20:00 | Dec 5 00:00 | +216% | +101% | Red Dragonscale | new demand (a recipe or quest), listings +40% |
| Dec 6 00:00 | 02:00 | +262% | +187% | Light Feather | a buyer; copper |
| Dec 6 09:00 | 10:00 | +94% | +68% | Lesser Invisibility Potion | new demand |
| Dec 6 22:00 | Dec 7 02:00 | -69% | -70% | Tel'Abim Banana | a restock; copper |
| Dec 12 23:00 | Dec 13 03:00 | +122% | +73% | Cresting Charm | new demand (it is in the Dec 13 group too) |

Before the warm-up: a burst on Nov 30 18:00 UTC (+49%: Waylaid Crates, Small Spider Leg, Deeprock Salt, Rough Stone,
low-level materials), with under three days of history behind its yardstick; read it with care.

Inside known windows, but not among the named goods: Heavy Leather Ball -63% on Dec 7 20:00 (the Faire's day),
Elixir of Greater Defense +56% on Dec 7 00:00, Silver Skeleton Key -36% on Dec 10 17:00.

## Method

- **Grid**: per house, one row per UTC hour, log(lowest listing) and log(1 + units listed).
- **Step**: at each hour a, the median of the last 4 hours less the median of the 24 hours before them; no hour after
  a is read (tested: the same numbers with the data cut at a).
- **Drift**: each house's median step over all its goods at that hour is taken off (a whole house moving is not a
  shock; tested with one house's goods all +30%).
- **Across houses**: the median of the 7 steps, and the count of houses moving the same way by 10% or more.
- **z**: that median over the q90 of its own |value| in the previous week (ending before the window read), as a sigma.
- **Alarm** (one good): |z| >= 6, 20% or more at the median house, 6 of 7 houses. Raised only at an hour with a
  snapshot; the hours the collector slept are read when it wakes, and `gap_before` says how many hours the break may
  sit in.
- **Burst**: an hour in which 1.25% of the goods read (8 at least on the tracked set, 14 on the full market) are weak
  movers of one sign (|z| >= 3, 10%, 5 of 7 houses). This finds a hotfix whose goods each moved too little to alarm
  alone. Its goods' tags that are over-represented two-fold or more are listed. Single goods' episodes breaking in
  the burst's hours join it; other episodes join each other when they share a narrow tag or a recipe (a product and
  its reagents; a reagent of more than 8 recipes links nothing). Tags of 4 or more goods are also read as one good.
- **Held**: the next 24 hours' level against the 24 hours before, house drift out. A proposal needs half the move
  still there.
- **Supply or price**: the same step on units listed. Halved or worse is a supply cut; doubled or more a flood;
  otherwise price only. Of the shocks here only single goods passed either bar (the camp reagents: a flood, with
  the price down, as the cheaper merchant source predicts).
- **Vanished** (`vanished`): any good, gear included, listed on 5+ houses in the median of its last 24 snapshots and
  then on none for 12 snapshots or more; goods vanishing within 2 snapshots of each other are one shock (supply gone).
  Under the same day-rolled null nothing vanished.
- **Known**: a shock within 12 hours of a dated calendar event, or 3 of a recurring one's start, is that event; a
  shock proposed before (any status) is not asked again within 6 hours of it.

## Caveats

- The null rolls whole days, so it keeps the hour of day but not the weekday: a Friday or Saturday evening that
  every house shares passes as real. The Dec 13 candidate may be just that.
- Gaps. 58 of 385 hours have no snapshot, mostly overnight Phoenix. A break inside a gap is dated to the waking hour
  (Dec 8 14:00 and Dec 9 13:00 came after 6 and 7 dark hours).
- Slow moves are not shocks. A cut that the market prices in over days (Mooncloth after Dec 8, the run-up to the
  unlock) is the event study's job, not this detector's.
- Thin goods. The lowest listing of a good with five units listed is one seller; the 6-of-7 rule and the q90 scale
  hold the chance alarms near 0.6 a day, not zero.
- Gear and recipes are not read (a random suffix makes their lowest listing jump); a BoE drop change would be missed.
- The vanished-goods reader needs every good, so the study reads it on the archives only (to Dec 13 07:00 UTC):
  the tree after them holds only the tracked goods, and every other good would seem to vanish where the archives
  end. The research run reads it only among the goods `state/tracked.json` still tracks; a good dropped from the
  tracked list and re-added on a day it happens not to be listed could still pass for vanished.
- The research run reads only the tracked goods of the data branch (619 commodities on Dec 13), so it sees less
  than this study; its burst bar scales with what it reads.
