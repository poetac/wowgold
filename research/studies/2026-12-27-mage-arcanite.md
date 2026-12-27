# The mage's path to Arcanite: Alchemy 225 -> 275 priced, and whether it pays (Dec 27, 2026)

Script: `research/studies/mage_alchemy_275.py` (house 114, prices of Dec 26 10:00 UTC to Dec 27 08:00 UTC and the
seven market days to Dec 25). It closes the gap `research/gaps-2026-12-25/glas.md` left open (C1, C2: "225 -> 275
is not priced"). Grades as there: **sourced** (Forever client tables or a Wowhead Forever tooltip), **measured**
(our house data), **guide** (a Forever guide, unchecked), **unknown**.

## Answer

- **Cost from Alchemy 225 to the first Arcanite cast: about 21g in cash, about 16.5g after the crafted potions and
  oils are sold back** (route C below: ~11g of herbs, vials and recipes with a 25% buffer for skill-ups that do not
  come, 5g Artisan training, 5g for the transmute recipe; ~5g back). Wowhead's own route costs about 3g more.
- **It pays back in two or three casts at today's margin** (7.4g a cast now, 10.3g on the 7-day median): about a
  week if Glas casts every 47 hours, two weeks if she only logs in for the Mooncloth every 95 hours.
- **But the margin is falling fast**: 15.3g on Dec 13, 7.9g on Dec 25, a slope of -0.53g a day over 14 market days
  (the Arcane Crystal rose from 11g to 17g while the bar sat near 26g). Glas reaches Artisan at level 35 in late
  January at the earliest (the priest first, then 16 levels). If the slide went on that long, the transmute would be
  worth nothing by then. A straight line over four weeks is not a forecast; it is why the decision should wait.
- **Rule: decide at Alchemy 225, not now.** When Glas reaches 225 (Legacy point Expert Alchemist, the plan anyway),
  read the 7-day Arcanite margin (`python research/studies/mage_alchemy_275.py`). At **4g a cast or more**, go to 275:
  the 16.5g comes back within five casts (10 to 20 days). Below that, stop at 225 and look again in a month.
- **Alchemy 300 is a nearly free Legacy point once 275 is done**: 275 -> 300 costs 4-6g in herbs and sells back
  about as much (Major Discolored Healing Potions, 185 sold a day) or costs ~2-3g net with Elixirs of Greater Defense.
  The point (Artisan Alchemist, "reach 300 for the first time") is account-wide and nobody on the account has it.
- **Stopping at 225 earns nothing from Alchemy beyond its Legacy point**: Iron to Gold makes about 8s an hour and
  Mithril to Truesilver about 11s (1-hour cooldowns, sourced). The old "Alchemy 4.9g a day" pair-test line assumed a
  cast every 47 h at 9.6g; at a cast per Mooncloth login and 7.4g it is **about 1.9g a day**, at every 47 h 3.8g.

## Margins (measured, after the 5% cut)

| | now (median since 10:00 UTC Dec 26) | 7-day median | bars sold a day (sure) |
|---|---|---|---|
| Arcanite Bar - Thorium Bar - Arcane Crystal | 25.84 - 0.23 - 16.90 = **7.42g** | 26.04 - 0.26 - 14.16 = **10.32g** | 23 |
| Legionite Bar - Heavy Thorium Bar - Fel Crystal | 31.30 - 0.34 - 21.45 = **7.94g** | 33.28 - 0.33 - 21.85 = **9.44g** | 3 (72 listed) |

**Legionite is the second 47-hour transmute at the same skill (275).** Recipe: Transmute Legionite is learned at 275
and does not bind (client tables, item 284871; its client price is 5g, but no merchant for it is known); 40 are listed on 114 at 6.15g, and
warcraft.wiki.gg says it drops from Felguard Sentinels in Mount Hyjal (guide), where the priest quests. Whether it
shares Arcanite's cooldown is **unknown** (kami-labs, Nov 24: "community guides contradict each other ... nothing was
checked in game"). If the two timers are separate, 275 is worth about twice the figures above; Legionite's market
is thin (3 sure sales a day), so one bar every two days is about what it takes.

## The route, 225 -> 275 (route C: no bind-on-pickup recipe that needs a trip)

| Skill | Crafts | Recipe and source | Materials (now) | Sells back |
|---|---|---|---|---|
| 225-226 | 1 Philosopher's Stone (the transmute tool) | Recipe 80s, Pestlezugg, Gadgetzan, or 1.31g on the AH (50 listed); tradeable (client) | 4 Iron Bar, 1 Black Vitriol, 4 Purple Lotus, 4 Firebloom: 0.72g | kept; binds on pickup |
| 226-240 | 20 Greater Mana Potion | Trainer (Halsey, Undercity; sourced Dec 25) | Khadgar's Whisker, Goldthorn, Leaded Vial: 1.10g | 0.34g |
| 240-250 | 10 Elixir of Greater Agility | Trainer (guide: Artisan trainer) | Sungrass, Goldthorn, Crystal Vial: 1.37g | 1.33g |
| 250-260 | 47 Stonescale Oil (2 each) | Trainer (guide) | Stonescale Eel, Leaded Vial: 1.07g | 1.40g (keep 20 for the next step) |
| 260-265 | 9 Elixir of Greater Agility | | 1.23g | 1.20g |
| 265-275 | 10 Elixir of Greater Defense | Recipe: Elixir of Superior Defense (learned at 265, client; 1.3g at Kor'geld, Orgrimmar, guide; 1.61g on the AH) teaches it | 2 Stonescale Oil, Sungrass, Crystal Vial: 1.37g | 0.67g |
| | | | **6.86g, 8.58g with the buffer; recipes and fees 2.91g** | **4.95g** |

Net 6.5g (6.8g on 7-day prices). Wowhead's Forever guide route (A: Draught of Detect Undead 240-260, Superior Mana
Potion 260-270, Major Discolored Healing Potion 270-300) nets 9.5-10.5g: Detect Undead sells 3 a day, so its 23
potions go to a merchant at 3s. wow-professions' route (B) nets 6.2-6.7g but starts with Nature Protection
Potion, whose recipe binds on pickup (client) and is sold in Booty Bay or Gadgetzan only (guide).

Recipe learn levels are **sourced** for every recipe sold as an item (client tables, `rr`): Philosopher's Stone 225,
Transmute Arcanite 275, Transmute Legionite 275, Superior Mana Potion 260, Elixir of Superior Defense 265, Major
Discolored Healing Potion 250, Mageblood Elixir 275. **The colours of trainer recipes (where each turns yellow and
green) are not in our tables**: the craft counts are the guides', hence the 25% buffer (about 1.7g). Forever's
client table that holds them (SkillLineAbility, via wago.tools) would settle every colour and Forever's ~60 new Alchemy
recipes (Cleric's, Mender's, Spellblasting, Frenzy, Mageblood elixirs and potions), some of which may be cheaper
skill-ups; the session could not reach it.

## Level, trainers and travel

- **Artisan Alchemy**: skill 200 and 5g (sourced, spell 11611). Horde trainers: **Rogvar, Stonard, Swamp of Sorrows**
  (tooltip map: zone 8) and **Master Mycologist Shurome, Felwood** (sourced Dec 25). No city trainer.
- **Character level 35 for Artisan: still guide, unchecked.** Wowhead Forever's rank spells show skill and fee
  only; wow-professions' Forever page says 10 / 20 / 35 and adds that Apprentice has no level requirement in
  Forever, so Forever did change some of these gates. The plan takes Glas to 35 anyway, so this only decides whether
  she could start earlier. Andrew's one-minute check on Glas (19) settles it for every trade: does the Expert tailor
  in Undercity show "Requires Level 20"?
- **Travel**: Stonard is the only trip the route needs (Grom'gol by zeppelin, then north through Stranglethorn,
  Duskwood and Deadwind Pass, or the Stonard flight point if she has it). **No Gadgetzan trip is needed**: Transmute
  Arcanite (6.10g, 31 listed), the stone recipe, Superior Defense and Superior Mana recipes are all tradeable and all
  listed on the AH; buying them at Pestlezugg instead saves about 1.6g, worth it only if the priest is in Gadgetzan
  anyway (he can buy and mail them).
- Glas's Tailoring Artisan (Daryl Stack, Tarren Mill) is a separate trip at 35, already planned.

## What only Andrew can check or decide

1. **Level gate** (one minute, on Glas): Josef Gregorian, Undercity, "Tailoring (Expert)": red "Requires Level 20" or
   not. Settles Expert for every trade; Artisan (35) by analogy only.
2. **Shared cooldown** (later, when Glas has both or a friend does): after Transmute: Arcanite, does Transmute:
   Legionite show a cooldown?
3. **His call at Alchemy 225**: go to 275 if the margin rule above says so. Nothing is spent before then.

## Sources
- Wowhead, WoW Forever Alchemy Leveling Guide 1-300 (updated Nov 3, 2026): https://www.wowhead.com/forever/profession-leveling-guides/alchemy
- wow-professions, Forever Alchemy leveling guide: https://www.wow-professions.com/forever/alchemy-leveling-guide
- warcraft.wiki.gg, Transmute: Legionite: https://warcraft.wiki.gg/wiki/Transmute:_Legionite
- kami-labs, Forever profession cooldowns (Nov 24, 2026): https://kami-labs.fr/en/wow-forever/temps-de-recharge-metiers-wow-forever/
- Wowhead Forever tooltips: spell 17187 (Transmute: Arcanite, 1.958 days, Philosopher's Stone), spell 11611 (Artisan Alchemy), npc 1386 (Rogvar).
- Forever client tables, build 1.60.1.71619 (data branch `static/client/items.jsonl`): recipe learn skills, merchant prices, binding.
