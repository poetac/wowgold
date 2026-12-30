# Forum and guide pass, Dec 30, 2026 (priest)

Owner, Dec 30: "read forums etc to ensure we are keeping up with the most recent tips and tricks". Forever sources only.
**(T)** tooltip read Dec 30, **(L)** combat logs analysed by wowsims, **(B)** Blizzard post, **(P)** players' word, unconfirmed.

## 1. Weapon - Insight: heals seem to have stopped triggering it (P). Hold the purchase
- Tooltip (T): 35% chance on cast, 45 s cooldown, +100% Spirit for 10 s.
- US bug forum 2445042 (Dec 10-29, about 8 players): no procs from Flash Heal, Heal or Greater Heal since about Dec 8-10,
  one count of 400 Healing Waves without any; damage spells still trigger it. "still not procing" on Dec 29. No Blizzard reply
  and no hotfix entry found.
- It did work before (L): logs of Nov 25-26 show heals triggering it about a third of the time (wowsims EV-0229). So this
  looks like a break in the December 8-10 build, not a rule we misread. ConquestCapped (Dec 30) still recommends it.
- **Do now**: no 45 Favor and no materials (about 5.4g) until a fix is posted or 20 heals in combat on somebody's
  enchanted weapon show a proc.

## 2. Holy with cheap shields and Prayer of Mending: 18/33/0
Soul Warding (B, Dec 15 hotfix) makes Power Word: Shield 60% cheaper with no cooldown. We had only priced it with Penance.
It also fits with Mending:
- Discipline 18: Twin Disciplines 5, Mental Strength 5, Inner Focus 1, Meditation 3, Improved Shield 3, Soul Warding 1.
- Holy 33: Holy Specialization 5, Improved Renew 3, Divine Fury 5, Holy Nova 1, Inspiration 3, Improved Healing 3, Holy
  Binding 1, Litany of Light 2, Spirit of Redemption 1, Spiritual Guidance 5, Spiritual Healing 3, Prayer of Mending 1.

Model (`shield_build.py`, output `out.txt`), against the plan without a reset:

| Fight | 1 person shielded | 2 | 3 |
|---|---|---|---|
| Level 56 dungeon (18/31), 2 / 5 min | +2.1 / +3.2% | +5.9 / +8.1% | +9.7 / +9.0% |
| Level 58 dungeon (18/33), 2 / 5 min | +2.9 / +3.5% | +6.7 / +8.3% | +10.5 / +9.2% |
| Level 60 raid, against 16/35/0, 2 / 5 min | +1.1 / +1.5% | +3.8 / +5.1% | +6.5 / +8.8% |

- It counts 85-90% of each absorb as useful. Shields on people who take no damage are worth nothing, and Weakened Soul is
  shared, so two priests cannot both shield one person. No boss log of his tests this yet.
- **Improved Shield without Soul Warding is worse than Mental Agility** (about -2%). He is one point short of both from
  here (4 needed, 3 left by 58), so it takes one talent reset.
- Exact 18/31/0 at level 56 (49 points): the build above without Holy Nova and with Litany 1. Then Litany 2 at 57 and
  Holy Nova (or a free choice) at 58. It gives up Twilight Focus 3; a shield also stops pushback.
- Reset price (P, 2439862, Dec 5): 1g the first time, active spec only, and the price then rises for **both** specs.
  Read it at the trainer before paying.
- **Status: not planned** (Dec 30). The owner has heard shields matter less than managing Prayer of Mending well. Cast for
  cast the model agrees; no source read compares the two directly. Healing per mana at 60, with four of five Mending
  heals landing (assumed): Prayer of Mending about 10, Greater Heal 5, Shield 2.2 without Soul Warding and 6 with it. Mending
  has a 10-second cooldown, so shields only fill the time between; both builds have Mending.
- **The sites split.** For Soul Warding: talentsforever (Improved Shield in 60% and Soul Warding in 49% of 11,813
  Holy-leading builds), foreverspec, and as 20/31/0 wowforever.be (Dec 17) and warcraftmaps (Dec 27). Against: Method's
  16/35/0, ConquestCapped (Dec 30), damagemeters (Dec 23), theforeverguides (Dec 16). Most played on warcraftmaps's
  armory count is 17/34/0 (1,054 of 6,413; 18/33/0 has 283).

## 3. Prayer of Mending
- **Two priests' Mendings clash (P, many reports)**: when both reach one person, one is eaten. US 2439971 (Dec 5-27),
  2445436, 2449456; EU 650415, 650011 (three priests used 83%, 74% and 54% of their charges). No Blizzard reply. Players
  start on different targets; it still beats Penance for them.
- **A stuck Mending**: it moves on damage "or non-periodic healing" (T, spells 1240826 and 1240827). So Rank 1 Lesser Heal
  on the holder moves it and pays its heal. Renew does not. This was "unchecked" in our notes.
- It can vanish on pets, much lower-level or banished targets (P, 2433258), and a Shadow priest's Vampiric Embrace may
  burn charges (P, one report).

## 4. Burst of Knowledge saves less than 150 on talent-discounted heals (L, EV-0347)
The 150 comes off the base cost before talents: Greater Heal 4 costs 428 instead of 556, Mending 204 instead of 332, Flash
Heal 230 instead of 380. Rescored it is +3.2% (was +3.5%) on a 5-minute dungeon boss at 60. The order is unchanged:
Mindtap first, Burst and Second Wind a tie. One report of spells costing 150 more until relog (P, 2460212).

## 5. Bugs worth knowing
- **Missing quest rewards (P, US 2441193, Dec 6-30, 19 posts)**: the window sometimes shows one reward or none. Close and
  reopen it before accepting; if the choice is still missing, do not accept. Support has not swapped rewards.
- Lower Blackrock Spire (P, one report): after Mor Grayhoof three of five stayed in combat 45 minutes; the hearthstone
  cleared it.
- Mind Control on casters can break spell macros until relog (P, one report).

## 6. No change
- Shadow: guides of Dec 5, 7 and 29 match our questing rotation. The "nerf on Jan 1" post (US 2463859) names no source.
- Last priest change is still Dec 15; Blizzard's hotfix page has nothing after Dec 18 and mage tuning on Dec 22. Its Dec 19
  letter promises fewer and smaller changes (B).
- Wrong or unusable claims met: Brilliant Mana Oil, Fear Ward for Dwarves only, Litany at 20%.

## Read and not read
Read: US and EU official forums to Dec 30, hotfixly, bigdps, ConquestCapped, lootguard, Wowhead, damagemeters, midgardhub,
classicwowforever, Timesaver, talentsforever, warcraftmaps, wowforever.be, foreverspec, theforeverguides, Blizzard's hotfix
page (its newest part), wowsims. Not read: Reddit (blocked for us), Method's Holy macros, the Mobalytics Shadow
guide, three YouTube videos, class Discords.
