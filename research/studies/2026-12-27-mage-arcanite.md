# The mage's path to Arcanite: Alchemy 225 -> 275 priced, and whether it pays (Dec 27, 2026)

Script: `research/studies/mage_alchemy_275.py` (house 114: the last 24 hours of snapshots to Dec 27 10:00 UTC, and
the seven market days to Dec 25). It closes the gap `research/gaps-2026-12-25/glas.md` left open (C1, C2: "225 -> 275
is not priced"). Grades as there: **sourced** (Forever's client tables or a Wowhead Forever tooltip), **measured**
(our house data), **guide** (a Forever guide, unchecked), **unknown**.

**On hold (owner, Dec 28): "Assume we only have him at 20".** Artisan Alchemy needs level 35, so nothing below is
planned; the prices are kept for when a character gets there.

## Answer

- **Alchemy 225 to the first Arcanite cast costs about 20g in cash and 14-17.5g after the crafts are sold back**
  (14g if they go on the auction house, 17.5g to a merchant): 10g fixed (5g Artisan training, 5g transmute recipe),
  1.5g for the Philosopher's Stone and its recipe, 2.1g of trainer recipes, 6.7g of herbs and vials.
- **The route is two recipes**: about 21 Greater Mana Potions (226-240), then about 42 Elixirs of Greater Agility
  (240-275). The skill colours are Forever's own (client table SkillLineAbility, through wago.tools) and the trainer
  fees and learn skills are Forever's trainer windows (EG Link), so the counts are expected values from the game's
  data, not a guide's.
- **It pays back in two or three casts at today's margin** (7.5g a cast now, 10.3g on the 7-day median): about a week
  if Glas casts every 47 hours, two weeks if she only logs in for the Mooncloth every 95 hours.
- **But the margin is falling fast**: 15.3g on Dec 13, 7.9g on Dec 25, a slope of -0.53g a day over 14 market days
  (the Arcane Crystal rose from 11g to 17g while the bar sat near 26g). Glas reaches Artisan at level 35 in late
  January at the earliest. If the slide went on that long the transmute would be worth nothing. A straight line over
  four weeks is not a forecast; it is why the decision should wait.
- **Rule: decide at Alchemy 225, not now.** When Glas reaches 225 (Expert Alchemist Legacy point, the plan anyway),
  run the script and read the 7-day margin of the better transmute. At **4g a cast or more**, go to 275: the 17g comes
  back within five casts (10 to 20 days). Below that, stop at 225 and look again in a month.
- **Alchemy 300 is a cheap Legacy point once 275 is done**: about 32 Elixirs of Greater Defense (recipe 1.61g on the
  AH), 4.3g of materials, 3.7-4.3g net after they sell. The point (Artisan Alchemist, "reach 300 for the first time") is account-wide and nobody on
  the account has it.
- **Stopping at 225 earns nothing from Alchemy beyond its Legacy point**: Iron to Gold makes about 8s an hour and
  Mithril to Truesilver about 11s (1-hour cooldowns, sourced). The old pair-test line "Alchemy 4.9g a day" assumed a
  cast every 47 h at 9.6g; at a cast per Mooncloth login and 7.5g it is **about 1.9g a day**, at every 47 h 3.8g.

## Margins (measured, after the 5% cut)

| | now (median of the last 24 h) | 7-day median | bars sold a day (sure) |
|---|---|---|---|
| Arcanite Bar - Thorium Bar - Arcane Crystal | 25.84 - 0.23 - 16.79 = **7.53g** | 26.04 - 0.26 - 14.16 = **10.32g** | 23 |
| Legionite Bar - Heavy Thorium Bar - Fel Crystal | 31.47 - 0.34 - 21.47 = **8.09g** | 33.28 - 0.33 - 21.85 = **9.44g** | 3 (72 listed) |

**Arcanite and Legionite share one cooldown** (sourced: both spells are in client spell category 310, "Transmute -
Alchemy", with a 47-hour category recovery; the elemental transmutes are in the same category at 23 hours; Iron to
Gold and Mithril to Truesilver have their own 1-hour timers outside it). So Legionite is not a second income: it is
the other choice for the same 47 hours, worth casting when its margin is higher. Recipe: Transmute Legionite is
learned at 275 and does not bind (client tables, item 284871); 40 are listed on 114 at about 6.15g, and
warcraft.wiki.gg says it drops from Felguard Sentinels in Mount Hyjal (guide). Its market is thin (3 sure sales a day).

## The route, 225 -> 275 (and on to 300)

Colours from the client: yellow at `TrivialSkillLineRankLow`, grey at `TrivialSkillLineRankHigh`, green halfway. A
craft always gives a point while orange, then with chance (grey - skill) / (grey - yellow). The script tries every set
of recipes Glas could buy and, at each point, the cheapest expected cash per point after the merchant price of what it
makes; the set with the lowest total including its fees wins.

| Skill | Expected crafts | Recipe: learn / yellow / grey; source and fee (Neutral) | Materials each |
|---|---|---|---|
| 225-226 | 1 Philosopher's Stone (the transmute tool, binds on pickup) | 225 / 240 / 280; recipe 80s at Pestlezugg, Gadgetzan, or 1.31g on the AH (tradeable) | 4 Iron Bar, Black Vitriol, 4 Purple Lotus, 4 Firebloom: 0.71g |
| 226-240 | ~21 Greater Mana Potion | 205 / 220 / 260; Halsey (Undercity), Rogvar or Shurome, 90s | Khadgar's Whisker, Goldthorn, Leaded Vial: 5s |
| 240-275 | ~42 Elixir of Greater Agility (orange to 255, yellow to 275) | 240 / 255 / 295; Rogvar or Shurome only, 1.20g | Sungrass, Goldthorn, Crystal Vial: 13s (16s on the 7-day median) |
| 275-300 | ~32 Elixir of Greater Defense | 265 / 280 / 320; Recipe: Elixir of Superior Defense (learn 265, client; 1.61g on the AH) | 2 Stonescale Oil, Sungrass, Crystal Vial: 13s |

Greater Agility sells about 216 a day on 114 and Greater Mana 286, so selling 63 of them back over a few days is
realistic. Shopping list for 225 -> 275 (about 10% over the expected counts): 23 Khadgar's Whisker, 70 Goldthorn,
23 Leaded Vial, 47 Sungrass, 47 Crystal Vial, and the stone's 4 Iron Bar, Black Vitriol, 4 Purple Lotus, 4 Firebloom.

What the guides got wrong, against the client colours: wow-professions starts 225-235 with Nature Protection Potion,
which is yellow from 210 and nearly grey by 225, and whose recipe binds on pickup; Wowhead's guide spends 23 Draughts of
Detect Undead (3 sell a day) where Greater Agility is as cheap and sells; Stonescale Oil (both guides' 250-260) is
yellow from its first craft. Major Discolored Healing Potion is orange from 250 to 290 (learn 250, yellow 290), a fine
route if Glas had its recipe, but it binds on pickup and comes from a quest chain in Silverpine (guide); it is left out.
Forever's ~60 new Alchemy recipes (Cleric's, Mender's, Spellblasting, Frenzy, Phalanx and others) have 5-point bands and
recipes that bind on pickup: none helps here.

## Level, trainers and travel

- **Artisan Alchemy: level 35, skill 200, 5g at Neutral** (measured: EG Link's record of Rogvar's and Shurome's
  trainer windows, builds 71091 and 71139; Expert: level 20, skill 125, 50s). Horde trainers: **Rogvar, Stonard,
  Swamp of Sorrows** and **Master Mycologist Shurome, Felwood**. Halsey in Undercity stops at Expert and teaches no
  recipe above 215, so Greater Agility is bought at the Artisan trainer. Forever's client gives the rank spells no
  level (no SpellLevels row): the gate is the trainer's, server-side, which only a record of the window settles.
- **Travel**: Stonard is the only trip (Grom'gol by zeppelin, then north through Stranglethorn, Duskwood and Deadwind
  Pass, or the flight point if she has it). **No Gadgetzan trip is needed**: Transmute Arcanite (6.10g, 31 listed),
  the stone recipe and Superior Defense are tradeable and listed on the AH; buying the first two at Pestlezugg saves
  about 1.6g, worth it only if the priest is in Gadgetzan anyway (he can buy and mail them).
- Glas's Tailoring Artisan (Daryl Stack, Tarren Mill) is a separate trip at 35, already planned.

## What only Andrew can decide

**His call at Alchemy 225**: go to 275 if the margin rule above says so. Nothing is spent before then. The level gate
he was going to check in game is settled by the trainer record above.

## Sources
- Forever client tables, build 1.60.1.71619, via [wago.tools](https://wago.tools) (game data (c) Blizzard Entertainment):
  SkillLineAbility (skill colours), SpellCategories, SpellCategory and SpellCooldowns (the shared transmute cooldown),
  SpellLevels (no row for the rank spells); item table on the data branch (`static/client/items.jsonl`: recipe learn
  skills, merchant prices, binding).
- EG Link trainer windows (Efficient Games, CC BY 4.0; github.com/JIVESCORP/eg-link-output-wowf, `data/wowf/<build>/trainers.json`).
- Wowhead Forever tooltips: spell 17187 (Transmute: Arcanite, 1.958 days, Philosopher's Stone), spell 11611 (Artisan Alchemy), npc 1386 (Rogvar).
- Wowhead, WoW Forever Alchemy Leveling Guide 1-300 (updated Nov 3, 2026): https://www.wowhead.com/forever/profession-leveling-guides/alchemy
- wow-professions, Forever Alchemy leveling guide: https://www.wow-professions.com/forever/alchemy-leveling-guide
- warcraft.wiki.gg, Transmute: Legionite: https://warcraft.wiki.gg/wiki/Transmute:_Legionite
