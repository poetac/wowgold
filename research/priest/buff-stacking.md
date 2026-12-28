# What adds together and what cancels: the healing priest's buffs (Dec 28, 2026)

Owner, Dec 28: "i cant use elixir of sage and greater intellect at the same time", "when i canceled sages it didn't
change my spirit", "elixir of fortitude does stack with my fort buff". The goal: never buy or drink something that
does nothing. This page wins over older stacking lines where they differ (README section 1 points here).

Grades: **OWN** he measured it in his client. **LOG** a Forever combat log or in-game reading another player recorded
(the Forever simulator's evidence notes, github.com/wowsims/forever `docs/evidence`). **A** Blizzard's own words.
**T** a Forever tooltip or the Forever client's game data (wago.tools, build 1.60.1.71619). **B** a Forever guide.
**?** unknown.

## The rule, and where it lives

The client's spell tables hold **no stacking table**. Checked Dec 28 in SpellLabel, SpellCategories, SpellAuraOptions
and SpellEffect: the class buffs carry only their class's label (17 mage, 18 priest, shared with every talent of the
class); the elixirs carry one "consumable" label (4519) that no other buff has; Rising Spirit, Wisdom of Agamaggan and
the camp buffs carry none. So the server decides, and the rule below is pieced together from what has been measured:

1. **Elixirs (and scrolls) of the same stat: only the strongest counts.** An elixir's kind is the first aura of its
   spell, one elixir per kind. Elixir of the Sages (13447) starts with Intellect, so it takes Greater Intellect's slot
   (OWN, Dec 28; T: spell 17535 aura 1 is Intellect +18, aura 2 Spirit +18). Only one 2% crit from an elixir counts
   (LOG: EV-0185, the second crit elixir's tooltip reads "increased by 0%").
2. **Three class buffs wipe an elixir's stat: Arcane Intellect, Divine Spirit (and Prayer of Spirit), Power Word:
   Fortitude (Stamina only).** The elixir stays up and reads 0 for that stat; its other stats still count (OWN: Sages'
   Spirit under his Divine Spirit, Dec 28; LOG: EV-0185 Sages "spirit increased by 0", Cunning's Intellect under
   Arcane Intellect, Brute Force's Stamina under Fortitude). No other class buff does: Mark of the Wild, Inner Fire,
   Blessing of Wisdom, totems and Moonkin/Leader of the Pack all add to elixirs (LOG for MotW, Mana Spring, crit auras).
3. **Camp buffs: each has one class twin, and under it the camp buff counts 0, any rank, then comes back** (A: hotfix
   Dec 18, via Warcraft Tavern: "Blessing of Wisdom ... sets Mana Well to 0 mp5", even a weaker rank). The pairs (B:
   conquestcapped, Dec 26): First Aid Kit / Power Word: Fortitude, Fish Bowl / Blessing of Kings, Mana Well /
   Blessing of Wisdom, Incense Candle / Arcane Intellect, Faction Banner / Divine Spirit, Enchanted Lute / Mark of the
   Wild, Camp Chair / Moonkin Aura and Leader of the Pack, Sharpening Wheel / Strength of Earth. Camp buffs add to
   elixirs and food (LOG-based sim rule).
4. **Not every other buff of the same stat is wiped.** A raid log shows Headmaster's Charge (an item's on-use +20
   Intellect) and the mage's Cat Familiar adding on top of Arcane Brilliance (LOG: EV-0329, 21 encounter lines). So a
   buff that is neither an elixir nor a camp buff, such as the Blood Shard buffs, cannot be assumed wiped or kept: it
   needs its own test (below).
5. **Slots that hold one thing:** one Well Fed (food, Sage's Tea and the smoothies share it), one weapon oil, one
   flask, one potion every 2 minutes (runes on their own cooldown) (T; runes B).
6. **World buffs do nothing inside a raid** and work in dungeons (A, Nov 23 hotfix; T on Rallying Cry and Slip'kik's
   Savvy).

## The table

| Pair | Adds or cancels | Grade |
|---|---|---|
| Elixir of Fortitude (+200 health) + Power Word: Fortitude | **adds** | OWN (Dec 28) |
| Elixir of Greater Defense (+450 armor) + Inner Fire | **adds** | OWN (Dec 25) |
| Elixir of the Sages (13447) + Elixir of Greater Intellect | **cancels**: one Intellect elixir | OWN (Dec 28) |
| Elixir of the Sages' Spirit + Divine Spirit | **cancels**: the Spirit reads 0 | OWN (Dec 28) |
| Any Spirit elixir, and Elixir of Sages (250338, +25 Spirit, 2% crit) + Divine Spirit | Spirit **cancels**, the crit counts | LOG |
| Elixir of Greater Intellect + Arcane Intellect / Brilliance from a mage of 56+ (+31) | **cancels** | LOG + B (leprestore, Dec 26) |
| Elixir of Greater Intellect (+25) + rank 4 Arcane Intellect (+22, a mage of 42-55) | ? the stronger may count, or it may read 0 | ? |
| Two crit elixirs (Mongoose, Owl, Whale, Sages 250338) | **cancels**: one 2% crit | LOG |
| Crit elixir + Moonkin Aura / Leader of the Pack | **adds** | LOG |
| Cleric's (healing) + Mageblood (mp5) + Greater Intellect + Fortitude + Greater Defense + Mongoose | **adds**: each a different stat | LOG + B |
| Greater Mageblood + Mana Spring Totem | **adds** | LOG |
| Greater Mageblood + Blessing of Wisdom | **adds** (not an overwriting buff) | LOG-based rule; not read in game |
| Lesser Mana Oil + any elixir or food | **adds** (a weapon slot) | T |
| Sage's Tea + Lobster Stew (or Sweetpaw Jam) | **cancels**: one Well Fed | T |
| Lesser Mana Oil + Wizard Oil | **cancels**: one oil on the weapon | T |
| Food + class buffs | **adds** | B |
| Flask of Distilled Wisdom + elixirs | **adds**; a second flask cancels | B |
| Fish Bowl (+8% all stats) + elixirs, food, his own buffs | **adds** | LOG-based rule + A |
| Fish Bowl + Blessing of Kings (Horde has Undead paladins in Forever) | **cancels** while Kings is up | A + B |
| Faction Banner (+Spirit) + his Divine Spirit | **cancels** | A + B |
| First Aid Kit (+Stamina) + his Fortitude | **cancels** | A + B |
| Incense Candle (+Intellect) + Arcane Intellect | **cancels** | A + B |
| Mana Well (mp5) + Blessing of Wisdom | **cancels** | A |
| Camp buffs through a raid door or a battleground | ? | ? |
| Rising Spirit (Blood Shards, +25 Spirit) + Divine Spirit | ? same Spirit aura as the Sages elixir, but not an elixir (rule 4) | ? |
| Wisdom of Agamaggan (+10 Int) + Arcane Intellect, or + Greater Intellect | ? | ? |
| Blood Shard buffs with each other | **adds** (the same one twice does not) | B |
| Rallying Cry of the Dragonslayer, Warchief's Blessing + elixirs, food, class buffs | **adds** in the open world and dungeons (his sheet: +80 healing on top of his kit) | OWN (Dec 25 sheet) + T |
| Any world buff inside a raid | **nothing** | A + T |
| Songflower Serenade (+15 all stats, +5% crit) + Divine Spirit / Fortitude | ? | ? |

Forever world-buff tooltips worth knowing (T, read Dec 28): Fengus' Ferocity is **+115 spell damage and healing**
(and 200 attack power) in Forever, not Classic's attack power only; Mol'dar's Moxie +15% Stamina; Slip'kik's Savvy
+3% crit; Songflower +15 all stats and +5% crit. All drop at a raid door.

## What this changes in his kits

- **Elixir of Greater Intellect: in dungeons only when no mage is in the group; never in a raid** (a raid always has
  Arcane Brilliance, +31). The raid list already leaves it out; the leveling line's note now says so.
- **Elixir of the Sages (13447) and Elixir of Sages (250338): never buy.** Their Spirit is wiped by his own Divine
  Spirit; the first fights Greater Intellect for the Intellect slot; the second's crit is the Mongoose's crit, which
  he already carries for less.
- **Elixir of Fortitude: on the raid list now** (2, one a night, extra), since it is measured to add to Fortitude and a
  healer's health matters most where splash damage is (Onyxia's fire, Barrow Deeps' pulses). It was on the leveling
  kit already.
- **Fish Bowl: keep**, but expect nothing from it while an Undead paladin's Blessing of Kings is up.
- **No Faction Banner, First Aid Kit, Incense Candle or Spirit/Stamina/Intellect camp feature for him**: his own
  buffs or any mage zero them.
- **Blood Shards: not on any list** (README section 7b: not a raid tool), and Rising Spirit is worth 4 shards only
  after the test below.
- Everything else on the Holy kit adds: Cleric's, Mageblood, Greater Intellect (no mage), Fortitude, Greater Defense,
  Mongoose, Lesser Mana Oil, Sage's Tea, Fish Bowl, Major potions. Nothing on it is wasted.

## In-game tests that settle the open rows (one minute each, most useful first)

1. **Rising Spirit under Divine Spirit** (next time at Taurajo, 4 shards): with Divine Spirit up, note Spirit on the
   character sheet, buy Rising Spirit, look again. +25 = it counts; no change = wiped. Then cancel Divine Spirit: if
   Spirit only now rises by 25, it was held at 0 like a camp buff.
2. **Greater Intellect under a low mage's Arcane Intellect**: in a group with a mage below 56, drink it, note
   Intellect, then cancel the elixir. A drop of 25 = it counted; no change = Arcane Intellect wiped it.
3. **Wisdom of Agamaggan beside Greater Intellect** (only if he is buying shards anyway): note Intellect, buy it, look
   again (+10 = adds).
4. **Fish Bowl inside a raid** (first raid night): sit at a Bowl outside, zone in, see whether the buff is still up
   and his sheet stats still carry the 8%.
