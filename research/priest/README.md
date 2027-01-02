# The priest reference: Holy and Shadow on Forever (checked 2026-12-25)

Owner, Dec 25: "ingest endgame minmaxing guide content ... dont rely on classic - forever is the game ... i want to be
able to trust your knowledge of the details going forward". This is the one page a session reads before it advises the
priest (Edgarr, Undead, level 53 on Dec 25; Shadow for questing, Holy for dungeons; at 60 most likely two healing
specs). **Section 9 is a second, deeper pass of the same night and corrects several lines below: read it first.** It replaces nothing in `research/coach-2026-12-14/`; where the two differ, this page is newer and says why.

**How it was made.** Ten research passes read about 300 guide pages (Method, Icy Veins, Warcraft Tavern, Timesaver,
RankedBoost, ConquestCapped, Wowhead, wow.gg, Blizzard's posts); their full notes, with every source link, are in
`notes-2026-12-25/` (01 Holy guides, 02 Shadow guides, 03 consumables, 04 enchants, 05 healer gear, 06 Shadow gear,
07 mechanics, 08 raid prep, 09 leveling; 10 camping, added later the same day). Then about 290 item and spell tooltips were read on Forever's own data
(`nether.wowhead.com/forever/tooltip/item|spell/<id>`, Dec 25). Prices are house 114, Dec 25 03:16 UTC.

**Grades.** **T** = Forever tooltip read Dec 25 (as good as the game's own). **A** = a Blizzard post. **B** = a
Forever guide, unchecked. **C** = a comment or one site. **OWN** = his records or his word. Anything not on this page
is unknown in Forever: do not fill it in from Classic.

**The leveling route** from 53 to 60 (dungeon quests with their Forever XP and minimum levels, the pickup order, and the
quest rewards worth taking, each from its tooltip) is in `route-53-60.md`. **Priest-only quests** (what each unlocks, which
he has done, what is not in Forever yet) are in `class-quests.md` (Dec 26).
**Which dungeon to run for which drop** from 54 to pre-raid (drop chances, runs per piece, quests to carry, when to stop,
Reals, keys) is `dungeon-plan-preraid.md` (Dec 28).

**Best in slot at 60** (every item he can wear, scored per raid zone on the game data of Dec 25, Holy and Shadow full
sets, loot priority, trinkets by raid): `bis-60.md` (Dec 26). Raid items were upgraded around Dec 15: tooltips and guides
from before then show the old numbers.

## 1. Rules that decide most questions

| Rule | Grade |
|---|---|
| Healing and spell damage are **not** one stat. A "healing" item reads "healing up to N and damage up to N/3". A "damage and healing" item (Dreamweave, wizard oils, Runecloth Cuffs, Ghostweave) gives the full number to both. A school line (Shadow, Holy, Arcane damage) gives nothing to healing | T (40 items) |
| So gear that says "damage and healing" serves both specs; healing gear is worth a third in Shadow; Shadow-damage gear is worth nothing in Holy | T |
| Spiritual Guidance: 25% of Spirit as healing, **8%** as spell damage (not 25% for both, as our older notes said) | T (spell 14901) |
| Meditation: 50% of mana regeneration while casting. Spirit Tap: +100% Spirit for 15 s after a kill that gives XP, and 50% regeneration while casting for that time; a target dying under Vampiric Embrace also triggers it | T |
| Shadowform: +10% Shadow damage, Shadow spells cost 50% less, Shadow crits hit twice as hard, 15% less physical damage, no healing spells | T |
| **All stacking in one table: `buff-stacking.md` (Dec 28: his tests, a raid log, Blizzard's camp hotfix); it wins over the rows below.** | |
| Elixirs: the game files hold no stacking table. An elixir's kind is the first aura of its spell, one elixir per kind, and each stat counts once at the strongest amount (healing, mana regeneration, Intellect, Spirit, armor, max health, spell damage, each school's damage, the 2% crit). No battle/guardian split | B-sim (simulator ruling R-0054 and EV-0185: in-game reads, no combat log) |
| Only three class buffs overwrite an elixir's stat: Arcane Intellect, Divine Spirit and Power Word: Fortitude (Stamina only). Mark of the Wild, Inner Fire, food, flasks, oils and camp buffs stack. The second effect (the 2% crit) still counts. At 53 the buff ranks are: Arcane Intellect +22 from a mage of 42-55 and +31 from 56 on, his Divine Spirit +33, Fortitude +56, Inner Fire 1,170 armor (game data); whether a +25 Intellect elixir adds 3 over a rank 4 Arcane Intellect is unknown. Dec 28, his client: cancelling Elixir of the Sages under Divine Spirit left his Spirit unchanged | B-sim for the rule, OWN for Divine Spirit over Sages (Dec 28), game data for the ranks |
| Elixir of Fortitude raises max health, not Stamina, and adds to Power Word: Fortitude | T for the wording; OWN (his in-game test, Dec 28) |
| Elixir of Greater Defense (+450 armor) works beside Inner Fire | OWN (his in-game test, Dec 25) |
| One Well Fed. The teas and smoothies are drinks that also give Well Fed, so they replace a food buff. The +5% kill XP is a separate buff (Well Fed XP Boost, spell 1243969); the tooltips of Sage's Tea and Lobster Stew both carry its line (read Dec 26); other foods are unchecked | T |
| Food, alcohol and Blasted Lands buffs do stack with class buffs | B |
| A weapon oil has **5 charges** of 30 minutes each; one oil on the main hand at a time | T |
| Potions share one 2-minute cooldown; Dark/Demonic Rune, Healthstone, Night Dragon's Breath and Whipper Root share another | T for each cooldown, B for the grouping |
| "Stat elixirs last an hour": every elixir tooltip read on Dec 25 says 1 hour | T (was graded A on a hotfix post nobody could re-find) |
| Low ranks keep coefficient x clamp((32 + the rank's max level - his level) / 20, 0.1, 1); the base amount is untouched. Whole at 60: Greater Heal 2+, Flash Heal 5+, Renew 7+; Heal 4 keeps 55% | B-measured (wowsims EV-0243, 727 log points) |
| World buffs fall off at a raid's door (Nov 23 hotfix); they work in dungeons | A + T (Blizzard's text and the buff tooltips, Dec 25) |
| Spell hit: miss 4% on an equal-level mob, 5% at +1, 6% at +2, 17% on a boss. Hit is worth nothing while questing | B |
| Enchants cannot be sold on the auction house: scroll items exist in the client and none has ever been listed on our seven houses | OWN |

## 2. His undead and priest tools (all T)

- **Cannibalize**: 7% of health **and** mana every 2 s for 10 s, 2-minute cooldown, humanoid or undead corpse.
- **Dark Sacrifice**: rank 4 (his) is 258 a tick plus 1 a level from 50, five ticks: **1,305 health at 53** for
  1,305 + Spirit mana, rising to 1,330 at 58 (the tooltip shows the level 58 number); rank 5, trained at 60, is 1,600.
  10-minute cooldown, on the global cooldown, cannot be cancelled, allowed in Shadowform (game data). The "1,640" in
  older notes was rank 5 read at level 68.
- **Touch of Weakness** is his other undead priest spell; Desperate Prayer is Dwarf only (game data).
- **Shadowform bars a fixed list of spells** (game data, `sim/core/shapeshift.go:22-34`): Lesser Heal, Heal, Greater
  Heal, Flash Heal, Renew, Prayer of Healing, Prayer of Mending, Holy Nova, Desperate Prayer, Penance. Not barred:
  Power Word: Shield, Dispel Magic, Cure and Abolish Disease, Fear Ward, Dark Sacrifice, Inner Focus, Resurrection,
  bandages, potions, the wand. Re-entering costs 40% of base mana. **Cannibalize works in Shadowform** (OWN: his
  in-game check, Dec 25).
- **Will of the Forsaken**: removes charm, fear and sleep; 2-minute cooldown; no immunity afterwards.
- **Shadow Word: Death**: 18 s cooldown; if the target lives, he takes 30% of his max health. A finisher only.
- **Devouring Plague**: 24 s cooldown, heals him. **Devouring Contagion**: half its mana cost, and it jumps to 2
  enemies within 10 yards when the target dies. **Improved Mind Flay**: each tick 18% (1/2) or 35% (2/2) stronger than the last (the game's per-rank text; Wowhead
  shows a generic 20%), so the third tick is 44% of a channel: never cut a Mind Flay short. **Dark Inspiration**: Mind Blast or a full Mind Flay gives him and his party +3% Spirit a rank
  for 10 s: +9% at his 3/5, +15% at 5/5. **Early Demise**: +30% crit for Shadow Word: Death under 20% health.
- **Vampiric Embrace**: the party is healed for 10% of his Shadow damage, he for twice that.
- **Inner Fire**: rank 6 is +1,395 armor, 20 charges, 10 minutes; no spell power.
- **Fear Ward**: every priest, level 20, 3-minute cooldown. **Power Infusion**: +20% damage and healing for 15 s on
  the priest and the target. **Prayer of Fortitude 2** and **Prayer of Spirit**: raid-wide, a Sacred Candle each.

## 3. Consumables, every tooltip read (T), with today's price

**Holy / healing**
| Item (id) | Level | Effect | Price | Verdict |
|---|---|---|---|---|
| Lesser Mageblood Elixir (250340) | 25 | 6 mana per 5 s, 1 h | 3.5s | best value there is |
| Greater Mageblood Elixir (250341) | 55 | 20 mana per 5 s, 1 h | 62s | raids and hard runs |
| Lesser Cleric's Elixir (250331) | 25 | +20 healing, 1 h | 8s | the pick to 54 |
| Cleric's Elixir (250332) | 45 | +30 healing, 1 h | 64s | never: 10 more for eight times the price |
| Greater Cleric's Elixir (250333) | 55 | +40 healing, 1 h | 27s | the pick from 55 |
| Sage's Tea (249870) | 45 | 3,525 mana drink; Well Fed +44 healing | 10s | the Holy food |
| Wicked Smoothie (249876) | 45 | drink; Well Fed +20 Spirit | 17s | loses to Sage's Tea on our weights |
| Bat Hachee / Pulled Raptor / Soaring Pamplona | 45 | Well Fed +20 Intellect | 9s | loses to Sage's Tea |
| Lesser Mana Oil (20747) | 40 | 10 mana per 5 s, +20 healing, 5 charges | 14s | 3s a half hour |
| Brilliant Mana Oil (20748) | 45 | 15 mana per 5 s, +30 healing | never listed | in the game files; its formula needs Zandalar Tribe Friendly and Enchanting 300 (T), and the simulator marks it not in phase 1 |
| Flask of Distilled Wisdom (13511) | 50 | +2,000 mana, 2 h, survives death | 15g (was 34g Dec 14) | raid luxury |
| Elixir of the Owl / Whale / Sages (250337 / 250348 / 250338) | 55 | +25 Int or Spirit, +2% crit | 1g 16s-1g 37s | only the crit counts for him in a raid |
| Elixir of the Mongoose (13452) | 46 | +25 Agility, +2% "chance to get a critical hit" | 30s | **the crit elixir**: its second effect is the same crit aura as the Owl, Whale and Sages (game data: spell 17538, all spells and attacks), for a quarter of the price |
| Major / Superior / Greater Mana Potion | 49 / 41 / 31 | 1,350-2,250 / 900-1,500 / 700-900 | 84s / 31s / 1.6s | Greater while leveling |
| Dark Rune (20520); Demonic Rune (12662) binds on pickup | - | 900-1,500 mana for 600-1,000 health | 1g 40s | raids |
| Major Mender's Potion (250949) | 55 | +88 healing for 30 s, on the potion cooldown | 50s | skip: costs a mana potion |
| Night Dragon's Breath (11952), Whipper Root Tuber (11951) | 45 | 394-456 mana and 492-570 health; 875-1,125 health | free, Felwood, bind on pickup | free rune-timer uses |

**Shadow / spell damage**
| Item (id) | Level | Effect | Price | Verdict |
|---|---|---|---|---|
| Spotted Yellowtail (6887), Nightfin Soup (13931) | 35 | Well Fed +22 spell damage | 1s | the Shadow food; he cooks Yellowtail |
| Lobster Stew (13933), Baked Salmon (13935) | 45 | Well Fed +28 spell damage | 5s / 7s | 6 more for five times the price |
| Grilled Squid (13928), Hot Smoked Bass | 35 | Well Fed +1% crit | 1.7s | not better than 22 damage at his gear |
| Lesser Arcane Elixir (250342) | 25 | +15 spell damage (no healing), 1 h | 6s | the value pick |
| Arcane Elixir (9155) / Greater (13454) | 37 / 47 | +20 / +35 spell damage | 29s / 82s | only at 60 |
| Elixir of Shadow Power (9264) | 40 | +40 Shadow damage, 1 h | 45s | counts beside an Arcane elixir; hard fights |
| Lesser Wizard Oil (20746) | 30 | +16 damage and healing, 5 charges | 11s | 2s a half hour; he can make it |
| Wizard Oil (20750) / Brilliant (20749) | 40 / 45 | +24 / +36 and 1% crit | 55s / never listed | at 60 |
| Flask of Supreme Power (13512) | 50 | +150 spell damage, 2 h | 15g | raid luxury |
| Major Spellblasting Potion (250937) | 55 | +47 spell damage for 30 s | 75s | raids only |
| Potion of Elemental Purging (250954) | 40 | +105 spell damage against elementals, 5 min | 65s | elemental bosses |

**Both specs**
| Item (id) | Level | Effect | Price |
|---|---|---|---|
| Elixir of Greater Intellect (9179) | 37 | +25 Intellect, 1 h (nothing under a level 56+ mage's Arcane Intellect, +31; a 42-55 mage's is +22) | 26s |
| Elixir of Intellect (250354); Elixir of the Sages (13447) | 45 / 38 | +10 Int; +18 Int and Spirit (Spirit lost under Divine Spirit) | 8s / 31s: not worth drinking beside the Greater |
| Elixir of Greater Defense (13445); Elixir of Defense (8951) | 43 / 29 | +450 / +250 armor, 1 h | 7s / 3s |
| Elixir of Fortitude (250334) / Greater (250335) | 45 / 55 | +200 / +400 max health, 1 h | 16s / 27s |
| Elixir of the Phalanx (250329) | 55 | +400 health and +500 armor, 1 h (takes both kinds) | 41s |
| Scroll of Intellect IV (10308) | 50 | +16 Intellect, 30 min | 5s; cannot be used under Arcane Intellect (EV-0329, an in-game check); beside an Intellect elixir still unknown (the simulator rules strongest only, its one in-game read said they add) |
| Mystic Thick Armor Kit (252462) | 40 | +5 spell power and 32 armor on chest, legs, hands or feet, for good | 60s; he has it on chest, legs and gloves (enchant 8489) |
| Greater Fire / Frost / Nature / Shadow / Arcane Protection Potion | 48 | absorbs 1,950-3,250, lasts 2 min, potion cooldown | 43s / 25s / 95s / 80s / 50s |
| Limited Invulnerability Potion (3387) | 45 | immune to physical attacks for 6 s | 73s |
| Major Healing Potion (13446) | 45 (not 55) | 1,313-2,188 health | 22s |

Not for a priest: every "Scroll of Imbue" and familiar scroll is mage-only (T); Thistle Tea is rogue and druid only;
Spirit elixirs (Divine Spirit); Discolored healing potions (75% comes back as a poison or disease).

## 4. Gear, every tooltip read (T)

**What he wears (Dec 25 sync).** Dreamweave Circlet (21 damage and healing, 10 Int, 12 Spi), Rotgrip Mantle (13, 18
Int), Dreamweave Vest (18, 9 Int, 14 Spi), Dreamweave Gloves (18), Devout Bracers (healing 11 / damage 4, 8 Int, 10
Spi), Devout Belt (not the Briny Sash this page first listed), Dalewind Trousers (no spell power; 9 Int, 25 Spi), Charstone Dirk (116 / 38, 11 Int, 2
mp5), Glowstar Rod (50.0 dps). Most of it is "damage and healing", which is why one set has carried both specs.

**Holy pieces to buy** (bind on equip; "gain" is healing-power on the dungeon weights of `gear.py`, in brackets on the
raid weights that count Spirit 2.0 and Intellect 1.6):
| Wear at | Item (id) | Stats | Price | Gain over what he wears |
|---|---|---|---|---|
| 53 | Earthenweave Leggings (254125) | healing 37 / damage 13, 16 Spi | 3.0g | +34 (+5); also +13 damage for Shadow |
| 54 | Earthenweave Vest (254121) | 40 / 14, 17 Spi | 2.4g | +22 (+14) |
| 52 | Earthenweave Mantle (254119) | 26 / 9, 12 Spi | 1.9g | +15 (+8); 4 less damage and 18 less Int, so keep Rotgrip for Shadow |
| 42 | Cassandra's Grace (13102) | 44 / 15, 9 Spi, 7 Sta | about 5g | +21 (+1) |
| 55 | Ghostweave Boots (254129) | 16 damage and healing, 13 Spi | 2.6g | about +10 in both specs (he loses Minor Speed) |
| 56 | Earthenweave Crown (254137) | 40 / 14, 18 Spi | 2.5g | +20 (+15); Bad Hat (quest, 37 / 12, 17 Int, 17 Spi) is better and free |
The first three cost about 7.3g for +71 healing in dungeons. Every Earthenweave piece is cheaper bought than made.
T0.5 turn-ins that bind on equip: Devout Belt (16696) and Devout Gloves (16692), usually about 1.9g and 2.7g.

**Free upgrades by level** (bind on pickup, T): Senior Designer's Pantaloons (50, BRD: 37 / 12, 7 Int, 18 Spi), Mantle
of Lost Hope (48, BRD: 26 / 9, 11 Int, 4 mp5), Hands of the Exalted Herald (54, BRD Moira chain: 31 / 10, 13 Int, 12
Spi), Second Wind (54, BRD: 15 healing, use: 630 mana in 10 s, doubled in mountains), Penelope's Rose (55 quest: 22 /
7, 11 Int, 10 Spi), Bad Hat (56 quest), Lorespinner (57 quest: 124 / 41, 6 Int, 5 Spi, 3 mp5), and in Hyjal Ring of
Nature's Cycles (20 / 7, 14 Spi) and Jereman's Bauble (15 damage and healing, 11 Int, 7 Spi).

**Shadow pieces** (T):
| Wear at | Item (id) | Stats | Price | Note |
|---|---|---|---|---|
| 38 | Umbral Crystal (13029), off hand | +17 Shadow damage, 5 Sta | about 3g | about +12 over his scepter, Shadow only |
| 53 | Torch of Austen (13004), wand | 56.8 dps | 3.4g | +14% wand damage over Glowstar Rod |
| 54 | Satyr's Touch (287036) / Wand of Arcane Potency (18338) | 58.4 dps | 3.7g / 6g | the best tradeable wands before 59 |
| 50 | Felcloth Pants (14107) | +26 Shadow, 12 Int | 6-8g | +13 over Earthenweave Leggings, Shadow only |
| 55 | Grove Subjugator's Blade (287034) | 68 damage and healing, 1% crit, -10 Spi | 6.5-14g | +30 damage over the Dirk but 48 less healing: Shadow only |
| 52 | Robe of Winter Night (14136) | +40 Shadow, 12 Int | 41g | not now |
Felcloth Hood (+30 Shadow, 53) and Shadoweave Mask (+24) barely beat his Circlet's 21 and lose its Spirit: skip. He
can craft, bind on pickup, with Merchant's Favor patterns: Black Waistcord (47: +19 Shadow, 12 Sta, 9 Int), Black
Gloves and Black Sandals (50: +19 / +20 Shadow), Netherpearl Cuffs (45: +13 Shadow).
Wand dps read: Lesser Eternal 45.8, Glowstar Rod 50.0, Greater Eternal 53.3 (+9 spell power), Dragon Finger 53.2,
Wail of Death 54.2, Lunar Wand 56.8 (59), Brilliant Wand 59.6 (enchanter-made, bind on pickup, 55), Woestave 51.3
(+11 Shadow; Sunken Temple quest). Guides say spell power adds nothing to wand damage (B).

**At 60** (see notes 05 and 06 for the slot tables): the guides split between the Virtuous set (T0.5; set bonuses T:
8 mp5 at 3, 5% chance of 200 mana at 4, +23 at 6) and crafted Mooncloth / Truefaith Vestments (T: 73 / 25, 16 Spi, 14
Sta; Tailoring 295, priest only). Reals pieces need 60. T0.5 is not a no-gold route (level 58, about 496g for the whole chain, Argent Dawn
Honored for its last stage: `research/endgame/README.md`); the free route is dungeon drops, quests and Reals.

## 5. Enchants (notes 04)

- He is at Enchanting 225/225 with a Runed Truesilver Rod; Artisan is Annora in Uldaman (5g). He knows few useful
  formulas beyond Bracer Greater Spirit and Boots Minor Speed, both already on.
- Read (T): Necklace Spell Power +6 (Truesilver rod), Necklace Healing Power +11 / +4 (2 Large Radiant Shards on the
  Forever tooltip read Dec 29, 2026; an earlier read said 5), Boots Speed 8%, Weapon Insight (**on hold Dec 30: heals reported not to trigger it, section 15**; chance on cast: +100% Spirit for 10 s; Runed Silver Rod,
  skill 140; formula from the Merchant's Favor vendor), Bracer Greater Spellpower +16 and 2H Mighty Spell Power +55
  (both Runed Arcanite Rod, about 103g of materials), Gloves Minor Haste +1% attack and casting speed (250).
- Chest enchants at 60: pay another enchanter (the Greater Stats formula is 390g on our house).
- Method's enchant list, checked Dec 26: all 24 quoted effects match the game files. Not in the game yet: Gloves
  Healing Power and Shadow Power, Cloak Subtlety (Ahn'Qiraj), Chest Living Stats, the Zul'Gurub head and shoulder
  enchants (0 of 3,055 logged raiders wear them, EV-0282). Armor kits go on chest, legs, hands, feet, not the head.
  Details: notes-2026-12-26-gaps/07-enchants.md.

## 6. Talents and play (guide claims, B, unless marked)

- **Two healing specs at 60** (Method, Dec 16, the one guide written after the Dec 15 tuning): deep Holy 16/35/0 for
  raids, and a Penance + Soul Warding hybrid 21/30/0 for dungeons, the 10-player Barrow Deeps and movement fights. No
  guide recommends 31-point Discipline for raids. Both keep Meditation, Spiritual Guidance and Litany of Light, so
  one gear set and one consumable kit serve both.
- **Litany of Light**: 5% at 1/2, 10% at 2/2 of base cost when the previous heal was a different spell (ranks of one
  spell are the same spell; Shield is not a heal for it). Wowhead's tooltip shows a generic "20%".
- **Holy tricks**: cancel a Greater Heal that is not needed (no mana spent); Inner Focus on Prayer of Healing; Prayer
  of Mending before the pull; no Renew before the tank has the pack; Fear Ward on the tank and Will of the Forsaken
  for himself; wand between heals.
- **Stat priority for healing**: four guides give four orders and none shows its working. Ours is the script
  `/mnt/project-files/analysis/priest-stat-weights.py` (in `gear.py`, since Dec 28 one boss-fight profile: see
  `preraid-path.md`): when mana lasts the fight,
  healing 1, Spirit 0.25; when it runs out, Spirit 2.0, Intellect 1.6, 1 mp5 5.7. (Superseded: section 11's weights
  on his own unbuffed stats.)
- **Shadow questing**: Shield, Mind Blast, Shadow Word: Pain, Devouring Plague on a tough mob, Mind Flay to the end
  of the channel, wand to finish. Shadow Word: Death only as the killing blow. On packs, kill the plagued target first
  so the plague jumps. A wand's first shot comes 0.5 s after pressing Shoot or one full
  wand speed after the last cast, whichever is later (simulator code, no log). Spell power adds nothing to a wand.
- **Shadow builds**: Timesaver (Dec 23) leveling 17/0/34, raid 15/3/33; no guide gives a point order for 40-60.
  His talents sync since addon 0.11.0 (`wowgold quests`): Holy 14/32/0 and Shadow 14/0/32 on Dec 26.
- **Raids open**: The Barrow Deeps (10), Hyjal Summit (20), Onyxia's Lair (40; the only attunement). No Molten Core.
  Protection potions by boss (ConquestCapped, Dec 24): Nature in Hyjal, Frost and Arcane in Barrow Deeps, Fire for
  Onyxia.
- **Leveling**: rested XP and Well Fed raise kill XP only; dungeon kill XP is cut and split, dungeon quest XP is large:
  clear each dungeon once with all its quests. No XP event is announced before Jan 12. New dungeons in range: Alcaz
  Island Prison (48-55), Blackmaw Hold (55-60).

## 7a. Camping (notes 10; T unless marked)

- **A camp feature needs its profession to place, not only to make.** He can place the Fish Bowl (Fishing), the
  Enchanted Lute (Enchanting), the Faction Banner (Tailoring) and the First Aid Kit, and build the fire (Cooking). He
  cannot place a Camp Tent (Leatherworking 20), Mana Well (Alchemy), Camp Chair (Skinning) or Incense Candle (Herbalism).
- One feature per player per hour (shared cooldown); sit one minute at any camp, anyone's, for an hour of its buffs.
  Since Dec 18 a camp buff counts as 0 under its class twin and returns after: his own Divine Spirit zeroes the Banner
  and his Fortitude the First Aid Kit. **His feature is the Fish Bowl, +8% all stats** (zero only under Blessing of Kings).
- **Camp Tent**: rested XP up to 5% of a level, once an hour, from other players' camps only. His pool drains by a
  kill's whole XP (OWN), so a tent pays 2.5% of a level: 4.2k XP at 53, ten minutes of his play. Works in dungeons (OWN).
- **Cozy Sleeping Bag**: he has it and keeps it up; +3% applies to quest XP too (OWN: 92 of 107 turn-ins at base x 1.03).
- Carry: 20 Basic Campfire Kits (1s 20c each) and 20 Fish Bowls (1s 81c); optionally 10 Camp Tents (2s 27c) to hand
  to a leatherworker in the group. Skip the bigger kits and every blueprint.
- Fires and features both stand 15 minutes; the one-minute sit breaks on moving; the tent needs 30 s (game data).
- Unknown: whether camp buffs survive a raid door or a battleground (the game data has no flag either way; test once).

## 7b. Blood Shard buffs (Mangletooth, Camp Taurajo; checked Dec 28)

Owner, Dec 28: "research the shards deeper. id like to understand that for raids etc".

| Fact | Grade |
|---|---|
| Six buffs, bought from Mangletooth (caged in Camp Taurajo, 44.6 59.2) after "Blood Shards of Agamaggan" (quest 5052, one shard; **done**, his synced quest list): Wisdom of Agamaggan +10 Int (4 shards, 30 min, Magic), Rising Spirit +25 Spirit (4, 30 min), Agamaggan's Strength +10 Str (4, 30 min), Agamaggan's Agility +10 Agi (4, 30 min), Razorhide armor and thorns (4, 10 min), Spirit of the Wind run speed (10, 5 min) | T (spells 7764, 10767, 16612, 17013, 16610, 16618); costs and the 30% speed: B (Method, Oct; conquestcapped, Nov 16) |
| **No "No effect while in a raid instance" line on any of the six.** Warchief's Blessing (16609) and Rallying Cry (22888) carry that line; these do not. So they should work inside a raid, unlike the world buffs | T (tooltips read Dec 28); untested in a raid |
| The timer starts at the turn-in. Different buffs stack with each other; the same one twice does not | B (two guides) |
| Kept through a dungeon, battleground or continent loading screen; whether death removes them is not said | B (conquestcapped); death unknown |
| Blood Shard (5075): stacks to 10, sells to a vendor for 25c, about 25c on house 114 (his own scan, Dec 28). Four shards are about 1s | T + OWN |
| **Divine Spirit wiped Elixir of the Sages' Spirit** (he cancelled the elixir and his Spirit did not move) | OWN (Dec 28) |
| Whether Rising Spirit counts under Divine Spirit / Prayer of Spirit, and Wisdom under Arcane Intellect, is **unknown**. Elixirs and camp buffs lose their stat to the class buff (section 1, 7a), so expect the same until tested | unknown |

What it is worth to him, Holy at 60 (weights of section 11: Spirit 1.06, Intellect 0.63 of a point of healing):
Rising Spirit is worth about 26 healing **if it counts**, Wisdom about 6, Strength, Agility and Razorhide nothing.
Under Divine Spirit (his own, or a raid's) and Arcane Intellect both may be worth zero.

Where it reaches (his measured flights): Brackenwall to Taurajo took 4 min 12 s, so the flight out is about 4 minutes, then a short ride to Onyxia's Lair,
so **Onyxia is the one raid a 30-minute buff can reach**, and only if the pull comes within about 20 minutes.
Barrow Deeps (Winterspring or Mount Hyjal doors) and Hyjal Summit are far longer flights: the buffs would run out
on the way. Dungeons on his route (Sunken Temple, Blackrock Depths, Dire Maul) are also too far. Spirit of the Wind
(5 min) is for a run on foot that starts at Taurajo, nothing else.

Verdict: not a raid tool. Worth 1s only when he is already at Taurajo (his hearth is set there) and about to quest
or heal within 30 minutes, and then only Rising Spirit, after the one-minute test below shows it counts. Do not
farm shards or route through Taurajo for them.

## 7. Corrections to what earlier sessions told him

1. Spiritual Guidance gives 8% of Spirit as damage, not 25%.
2. Elixir of Fortitude is +200 health and is not cancelled by Fortitude as far as any source says (we had told him to sell it).
3. Cleric's Elixir was on his list at 64s; the Lesser gives two thirds of it for 8s.
4. Lobster Stew was on his list at 20; Spotted Yellowtail does 22 of its 28 for a fifth of the price.
5. An oil is 5 charges, so "Wizard Oil is five times the price" compared bottles that last the same; the list
   carried 5 bottles (12 hours) of each.
6. Arcane Elixir and Elixir of Shadow Power count together (Wowhead's table); Arcane elixirs add no healing.
7. Major Healing Potion is usable at 45, not 55.
8. Shadow Word: Death's cooldown is 18 s and Devouring Plague's is 24 s.
9. `config/shopping.yaml` says Hyjal's Snow Giants are frost; the boss table found gives no support for that.
10. Umbrinoth's Mark of Doom is a Curse (Wowhead's Forever spell page), so a priest cannot remove it; note 08 had
    its type as not given. Mark of Chaos is the Magic one, and dispelling it spawns its Infernal.

## 8. In-game checks that would settle what no source does

1. (Settled Dec 26 from the game data: Mongoose's crit is the Owl's aura. Section 11.)
2. Drink Elixir of Fortitude under his own Fortitude: does max health rise by 200?
3. Use a Scroll of Intellect IV with Elixir of Greater Intellect up: does Intellect rise by 16?
4. Read his own tooltips for Spirit Tap (the chance), Litany of Light and Holy Binding, and tell a session his two
   talent builds.
5. (Settled Dec 26: every suffix is in the game data and matches his own three greens. Section 11.)
6. Cannibalize in Shadowform: does it work?
7. Camp buffs: do they survive entering a raid and a battleground? Does lying in the sleeping bag beside a fire count
   as sitting at it?
8. Rising Spirit (Blood Shards, section 7b): with Divine Spirit up, note the Spirit number on the character sheet, buy
   Rising Spirit (4 shards) and look again. +25 means it counts; no change means it is wiped like the Sages elixir.

## 9. Second pass, Dec 25 night: min-max from 53 into raids (owner: "fully investigate min maxing this character")

Eighteen research passes; their notes are in `notes-2026-12-25-minmax/` (01 build sheets, 02 talents, 03 healing math,
04 Shadow math, 05 route, 06 pre-raid gear, 07 raids, 08 enchants and professions, 09 reputation and Legacy, 10 new
sources, 11 macros and addons, 12 his own records, 13 simulator spell data, 14 simulator evidence notes, 15 simulator
items, 16 simulator talents and consumables, 17 tooltip re-reads, 18 PvP) with two scripts in `model/`
(`heal_model.py`, `shadow_model.py`; `python <script>` prints every table). The owner's page:
https://claude.ai/artifact/JZo2sJn1ZTioNAEJLbvh1N

**New grades.** **B-sim** = the open-source Forever simulator `github.com/wowsims/forever` (built from the game files;
commit 81ff9b7 of Dec 24; `assets/database/tooltips.json` has per-rank text for every talent and spell, `db.json` every
item and consumable with its exclusive group, `docs/evidence/EV-*.md` 317 measured notes). **B-measured** = one of its
evidence notes with a stated measurement. Neither is our own reading. Wowhead's talent tooltips show one generic line
per talent, and the fetch tool can serve stored copies: a per-rank number comes from the simulator data or his client.

**Shadow questing (model, B-sim inputs). The numbers in this block were run on the Dec 25 sheet, which carried two
world buffs (section 12); the rerun on his own stats is in section 12 and replaces them.**
- Cast to the kill: Mind Blast, Shadow Word: Pain, Devouring Plague, then Mind Flay / Mind Blast; Shadow Word: Death as
  the killing blow only (+3.4%). 28,180 kill XP/h against 27,040 for "two Flays then wand", 24,200 for "one Flay then
  wand" and 14-16.5k for wand-heavy: at his real spell power the gain over a light wand finish is 4% to 16%.
  Section 6's "wand to finish" is withdrawn. Meditation and Spirit Tap add to full Spirit regeneration while casting.
- Shield is 2% behind no Shield at his pace and costs 355-425 mana; use it when the mob will reach him, because one
  landed hit removes Mind Flay's third tick (EV-0240). A wand never triggers Vampiric Embrace (0 of 775).
- Worth per hour: Well Fed +4.8%, mobs one level up +6.1% (one down -7.6%), 2 s less walking a kill +5.1%; Shadow Power
  +0.6%, Greater Arcane +0.5%, Lobster Stew +0.4%, Spotted Yellowtail +0.3%, Wizard Oil +0.3%, the whole kit +1.8%; wand dps, Spirit, armor 0%.
- His build already has Meditation 3, Inner Focus, Shadow Focus 5 and Dark Inspiration 3; next points Mental Agility.

**Holy (model, B-sim). The weights in this block used healing 400 and crit 16%, which were world buffs; section 12
has the rerun.**
- Prayer of Mending (rank 3 at 60: 390 mana, 413 + 0.429 x healing, five heals, 10 s) and Penance (rank 4: 385 mana,
  3 x 850, 12 s) give about 8 healing per mana against Greater Heal's 3.8: on cooldown, top rank. A recast deletes the
  old Mending chain. Greater Heal ranks cost the same per point: size to the hole. Flash Heal 2.6 per mana; Shield 1.8
  in deep Holy, 5.0 with Soul Warding; Renew 6 at 55 and Renew 7 at 60 are the efficient ranks.
- Stat weights at 60 with Mending (healing = 1), 2 / 5 / 8 min: Spirit 1.04 / 1.34 / 1.37, Intellect 1.52 / 0.84 /
  0.58, mp5 2.05 / 2.70 / 2.79, 1% crit 5.4; when mana lasts: Spirit 0.25, Intellect 0.14. The older 2.0 / 1.6 / 5.7
  hold only without Mending on a 5-minute fight. At 55 on his synced Holy build (13/32/0 with Mending, Holy
  Specialization 1, no Inner Focus; one point unspent, which goes to Inner Focus): Spirit 1.2 / 1.6 / 1.6,
  Intellect 1.8 / 0.95 / 0.6, mp5 2.5 / 3.2 / 3.3, 1% crit 3.5 (sheet of Dec 25 11:25 am: bonus healing 400 before
  Spiritual Guidance, Intellect 242, Spirit 245, mana 4,588, crit 16%). Sage's Tea (+44 healing) adds 3.5% healing,
  Wicked Smoothie (+20 Spirit) 1.9% to 2.7%: the Tea wins at every fight length. `gear.py`'s two profiles are not yet changed to these.
- Rules: Spirit regeneration 6.25 + Spirit/8 mana a second above 50 Spirit; mana at 60 = 1,096 + 15 x Intellect;
  Stamina 15 health; heals crit x1.5; Spiritual Healing 10%; Twin Disciplines covers Renew, Mending, Penance, Pain,
  Flay, Plague, Death, not Shield or Mind Blast; Inner Focus and Power Infusion 3 min.
- Builds: raid 16/35/0 (Method, simulator) or 17/34/0 (most played top-100, Dec 24); at 53 for dungeons 13/31/0 with
  Prayer of Mending. Logs: Holy 837-922 HPS against Discipline 676. PvP and the second slot: Discipline 31/20/0.

**Consumable rules (B-sim rulings; replaces rows in section 1).** One elixir per stat, the strongest; a scroll counts
as its stat's elixir and cannot be used under Arcane Intellect (EV-0329); the five crit elixirs (Mongoose, Grizzly,
Owl, Whale, Sages) are one aura and apply to spells, one counts: settled from the game data Dec 26 (section 12).
Elixir of the Sages 13447 (+18 Int and Spirit, no crit; T) is not Elixir of Sages 250338 (2% crit). Well Fed from
Sage's Tea and Lobster Stew lasts 15 minutes (T). Brilliant oils are in the data but not obtainable in phase 1 (section 3). Natural flasks (274273-274276,
level 55) work only in Hyjal and the Barrow Deeps. The kit in `config/consumables.yaml` follows the owner's rule of
that night: the best he can use, fewer kinds.

**Gear (B-sim item database; drop chances are not in it).**
- His gear's item lines sum to 289 healing and 172 spell damage; three Mystic Thick Armor Kits make it **304 and 187
  as worn** (Dec 25 gear). The addon's per-item reading adds the inactive Devout 3-piece line to each Devout piece and
  misses the kits.
- Free now: Theka's Last Breath (bank, 6 mp5) for Rune of the Guard Captain when healing; Devout Gloves at 54 (3-piece
  +18 damage and healing, T). Swap the trio only when two replacements are held.
- Blackrock Depths covers six slots at 53: Senior Designer's Pantaloons, Soot Encrusted Footwear, Mantle of Lost Hope,
  Burst of Knowledge (8 mp5), Wand of Eternal Light (req 52, T), Verek's Loyal Wraps.
- Stormcloth Vest (10020, T: 58 / 10, req 40, bind on equip, Tailoring 190); pattern 254683, source unknown.
- Random-suffix greens: "of Healing" up to 55 on hat, chest, legs at 53; "of Shadow Wrath" up to 36. Prices unknown.
- Bad Hat's tooltip has no level requirement (T). Trinkets for long fights: Mindtap Talisman + Burst of Knowledge.
- T0.5: level 58; about 496g for the whole chain at Dec 24 prices (220g is the fees alone); Argent Dawn Honored only
  for the last stage (`research/endgame/README.md`). Truefaith: about 335g of materials.
- Realistic free set at 60: 544 healing with 37 mp5, or 605 healing.

**Raids and PvP.** Jan 12 is only the weekly reset. Raids were nerfed Dec 10, 15, 16. Tier set Vestments of
Conviction (T): 2 +10 Spirit, 3 Fear Ward 2 min, 4 +26 healing, 5 Penance and Mending -1 s. Umbrinoth's big hit is
Fire. PvP: Honor Points buy gear (cap 25,000); Champion's Investiture (rare, level 55; no rank line on the tooltip, cost unknown) gives +44 healing at
two pieces; no reason to queue before 60 (about 4,300 XP a game against 8,700 questing).

**Interface.** Forever runs the modern client with its addon restrictions (no WeakAuras, no combat log for addons,
numbers hidden in combat). Built-in click casting and mouseover keys; HealKit has a Forever build (Dec 23).

**Still open (his client).** The character sheet in Holy and unbuffed (talents, perks and the Shadow sheet sync since
Dec 25: `wowgold quests`); ten kills each way for the rotation;
hover Improved Mind Flay and Litany of Light; the Mongoose test; "of Healing" / "of Shadow Wrath" / Stormcloth prices;
Greater Mageblood's duration (one tooltip copy says 30 minutes).

## 10. Raid debuffs: what a priest can and cannot remove (checked Dec 25)

For the raid healing playbook (project document "Raid healing playbook: Holy priest", Dec 25). **D** = Wowhead's
Forever spell page ("Dispel type" row) or tooltip, read Dec 25 through the built-in browser; the copy's date is not
shown, so damage numbers may predate the Dec 16 cuts. **B** = a Forever guide says so (Method's boss pages, Dec 7-22;
Warcraft Tavern's boss pages), unchecked. **T** = tooltip or the client's spell table, read Dec 25 in the second pass
(`research/endgame/notes-2026-12-25/02-raid-bosses.md`, which has the spell ids and the four rewritten boss cards).
A priest removes Magic and Disease only. Mass Dispel does not exist in Forever; Shadow Protection has single-target
ranks at 30, 42 and 56; the two Prayer books do not bind (about 1g 48s each on house 114, Dec 24).

| Raid | Boss | Debuff (spell id) | Type | Source | Note |
|---|---|---|---|---|---|
| Barrow Deeps | Khalith / Arrax | Ruinous Blight (1292328) | Poison | D | 1,613 Nature to all, then 239 every 3 s. Not a priest's |
| | Elder Tangleclaw | Crushing Waters (1301177) | none (Incapacitated) | D | The bubble is killed, not dispelled |
| | Sonya Darkhallow | Fan of Knives (1292396) | none (Bleeding) | D | |
| | Del'lynar Songwood | Runic Tempest (1295651) | none | D | 366-384 Arcane within 5 yd for 12 s |
| | Ravus and Darlissa | Primal Attraction (1292375) | none | D | Mind control with no dispel type and no mechanic (Wowhead spell data, Dec 27): Dispel Magic does nothing, and Will of the Forsaken (immunity to the Charm mechanic) probably does nothing. Breaks at about 50% health (B); picks the furthest non-tank player; Heartbreak kills short of the boss |
| | Umbrinoth | Mark of Doom (1295704) | Curse | D | Kills at expiry; removal detonates 17,807-19,681 Shadow within 3 yd |
| | Umbrinoth | Mark of Chaos (1295767) | Magic | D | An Infernal spawns when it ends or is dispelled: dispel only on a call |
| Hyjal Summit | Anara Chillwind | Lunar Mark (1271351) | Magic | D | 623-655 Arcane a second until removed; removal leaves a Collapsing Star |
| | Anara Chillwind | Umbral Mark (1271352) | Magic | T | Removal leaves a pull-in pool |
| | Bandalar | Entangling Roots | Magic | T | 5 players, 3-5 s before Heaven's Wrath |
| | Ancient of Decay | Mycosis | Disease | T | Removal drops a mushroom patch: cure only in the agreed spot |
| | Time-Lost Battalion | Fel Kindling; Arcane Bloom | Magic | T | Arcane Bloom explodes on removal |
| | Time-Lost Battalion | Curse of the Mountain; Poison Spear | Curse; Poison | T | |
| | Sylvestris / Stormwraith | Ruination (1272973) | Curse | T | Tooltip (D): 8,669-10,075 Shadow after 15 s |
| | Kathris | Tortured Mind (1289435) | Curse | T | Mind control after 12 s, likely Cause Insanity (1289434): a charm with no dispel type and no mechanic, so neither Dispel Magic nor (probably) Will of the Forsaken ends it (Dec 27) |
| | Kathris | Soul Rip (1269555) | none | T (client table) | Nothing to dispel. The tooltip line about dispelling refers to the Phantasm, not the player |
| | Elder Minderel | Wither; Bloom; Enfeeble | Disease; Poison; Curse | T | Prismatic Affliction picks one; Wither is his to remove. Moonfire and Faerie Fire on this boss cannot be dispelled |
| | Council of Thorns | Moonfire (Starsong); Mass Insect Swarm | Magic; Poison | T | Rejuvenation on the bosses is dispelled offensively |
| | The Wild King | Dreadful Screech; Malignancy | Magic (a fear); Poison | T | The fear lands on 5 random players: Dispel Magic is the answer; Fear Ward should block it (data), untested |

Dec 27 follow-up: `research/endgame/notes-2026-12-27-raid-gaps.md` (Kathris's mind control, the charm and Will of the
Forsaken, Sonya, Onyxia fire resistance). Wowhead's bot check stopped the spell-page reads after about 25 pages: tooltips (nether.wowhead.com) kept answering,
spell pages did not. Space page reads out, and do not retry through the check.

## 11. Life at 60: the second pass (Dec 25)
`research/endgame/README.md` holds what was corrected about raid entry, the boss cards, Reals, Tier 0.5, reputations,
level 60 dungeons, PvP, Forever's other systems and the guild scene, each graded, with what is still unknown and the
checks only he can make. Where it differs from sections 9 and 10 above or from the notes of Dec 25, it wins.

## 12. Gap pass, Dec 26: what was a guess and is now settled (owner: "fill ALL GAPS")

Nine research passes over the simulator's game data (`wowsims/forever`, `db.json`, `tooltips.json`,
`tooltips_extra.json`), Forever's interface code (`Gethe/wow-ui-source`, branch `forever`), his synced data and 90
Forever tooltips read on Dec 26. Full reports with evidence lines: `notes-2026-12-26-gaps/` (start at its README).
Grades here: **M** measured on his own data, **G** game data or a Forever tooltip, **S** simulator code or its
evidence notes, **U** still unknown. Where this section and an earlier one differ, this one wins.

**His sheet (the "400 against 289" question).**
- The 111 is 15 + 16 + 80 (M + G). Three Mystic Thick Armor Kits give +5 each. Jewel of the Guard Captain gives 8,
  tripled to 24 "in Forest and Grassland areas" (T), and he was in Azshara and Ashenvale. The last 80 is the world
  buff Rallying Cry of the Dragonslayer: "+80 spell damage and healing, 10% crit, 140 attack power, 2 hours, no effect
  while in a raid instance" (T). The reconstruction hits all five Dec 25 readings exactly (400 in forest zones, 384
  in Orgrimmar). Warchief's Blessing (300 health, 15% haste, 10 mp5; T) fits the haste 15 and mp5 12 on the same
  readings. The addon does not record buffs; the owner confirmed on Dec 25 that he has both buffs "often but not
  always" while questing (OWN).
- **His own numbers at 53 are healing 304 and spell damage 187 as worn (320 and 203 in forest and grassland zones),
  crit about 6%, 2 mp5.** Holy adds Spiritual Guidance (25% of Spirit). Raid plans use these, not 400 and 16%.
- The Jewel is 24/24 in Felwood, Winterspring, the Plaguelands, Un'Goro, Dire Maul, Blackmaw Hold and the
  battlegrounds, and 8/8 in Blackrock Depths, Sunken Temple and cities (G: `areaStats`, `areaTypes`).
- Formulas (M on his sheet to the last digit, code lines in note 01): mana 15 per Intellect above 20, base 958 at 53
  (1,096 at 60, S; 54-59 unknown); health 15 per Stamina above 20; Spirit regeneration 6.25 + Spirit/8 mana a second;
  Meditation 3/3 keeps exactly 50% while casting; mp5 is never paused; crit about 52 Intellect per 1% at 53 (59.5 at
  60, S). 14 crit rating or 10 hit rating is 1% at 60. Mental Strength 5/5 is 15% Intellect (T).
- The sheet's "Healing" is `GetSpellBonusHealing()` and leaves out damage-only bonuses; "Spell Power" is the lowest
  school; the mana regeneration line shows the casting value per 5 seconds. Our synced `regen` fields are per second.
- Addon faults found (not fixed here: addon changes wait for his word): the stats scan at logout stores zeros (five of
  ten readings since 0.11.0), the per-item healing over-reads Devout pieces, and `WowGold.lua:776` errors on system
  messages in his client.

**Talents.**
- The cap is 51 points and Talented only brings them earlier (T: "starting at level 5 ... not more than 51"). He has
  46 at 53 and gets the 51st at 58; **levels 59 and 60 give no point**. Plans that spend points at 59-60 are wrong.
- All 52 priest talents with per-rank values are in note 03. Wowhead's one-line text is wrong for 13 of them.
  Corrections to our notes: Litany of Light 5 / 10%; Improved Mind Flay 18 / 35%; Blackout 2% a rank, 3 s stun;
  Improved Inner Fire +15 / 30 / 45% armor and +4 / 8 / 12 charges; Twin Disciplines does cover Devouring Plague;
  Shadow Weaving raises only his own Shadow damage; Spirit Tap and Meditation add (S).
- His builds have no mistake worth a reset. The unspent Holy point goes to **Inner Focus** (reachable at 13
  Discipline points; a free Greater Heal or Prayer of Healing with +25% crit every 3 minutes; it does not help
  periodic spells, T).
- Exact end builds (G for every talent's existence and numbers; the ranking between close builds is a simulator model):
  deep Holy 16/35/0 from where he is, no reset: Inner Focus now, Mental Agility 2 at 54-55, Holy Specialization to 4
  at 56-58. Shadow 17/0/34 at 58: Mental Agility 3 at 54-56, Dark Inspiration to 5 at 57-58. Penance hybrid 21/30/0
  for a later second slot; Penance and Prayer of Mending cannot both be taken (52 points). "17/34/0" and "18/33/0"
  were never itemised by any source. The "zug zug" Holy build could not be read (U) and no longer matters: his points
  sync.
- Switching spec is a 5 s cast (T). The reset price is sent by the trainer (U). A Legacy perk "Adaptability" (6 s
  cast, 4 h cooldown, resets talents; T) exists in the data; whether he can buy it is U.

**Spells.**
- Spell miss against mobs is 4 / 5 / 6 / 17% at +0 / +1 / +2 / +3 levels with no 1% floor (S, measured in EV-0301).
  With Shadow Focus 5/5 his Shadow miss is 0 / 0 / 1 / 12%: hit gear is worth nothing for questing, and the "1% floor"
  and "+4 = 28%" in note 02 are wrong. Heals have no hit roll. Mob level adds no resistance; mob Shadow resistances
  are U.
- Each hit on an unshielded Mind Flay removes a tick, the 44% tick first (S, EV-0240). Ticks of Pain, Flay, Plague,
  Renew and Holy Fire can crit (G). Vampiric Embrace lasts 30 s on a 30 s cooldown and never heals off a wand.
  Prayer of Mending: 10 s cooldown, five heals, 42.9% each. Shield coefficient 0.10; Penance 0.19 a bolt (G).
- His Shadow spec has **no Wand Specialization** (M): his wand is 50.0 dps, not 62.5. By their aura types Shadowform
  and Darkness reach a Shadow wand only (S, no log).

**Models rerun on his own stats (model output; inputs graded in note 02; files in `notes-2026-12-25-minmax/model/`).**
- Wrong inputs fixed: Shadow had Wand Specialization on, Meditation and Twin Disciplines off, Dark Inspiration 15%,
  Pain 18 s (24 s), spell power 325 (203), casting regeneration as the larger of Spirit Tap and Meditation instead of
  the sum; Holy lacked Improved Renew 3/3 and used healing 400, 12 mp5 and a 30-minute Well Fed.
- Holy weights (healing = 1), 5-minute mana-limited fight at 53-55: Spirit 1.48, Intellect 0.89, mp5 2.98, 1% crit 3.3
  (was 1.6 / 0.95 / 3.2 / 3.5). When mana lasts: 0.25 / 0.10 / 0 / 4.7. At 60 with Mending and his Improved Renew:
  1.06 / 0.63 / 2.00 / 4.2 (the older 1.34 / 0.84 / 2.7 / 5.4 holds only without Improved Renew): treat 60 as a
  range, its stat block is still assumed. Sage's Tea still beats Wicked Smoothie at every fight length.
- Shadow: cast to the kill is +5.2% kill XP an hour over "two Flays then wand" at his pace (+9% in a dense camp,
  +19-23% over one Flay then wand). Best is no Shield: Mind Blast, Pain, Plague, Flay and Blast to the end. Spirit and
  mp5 are worth 0 for questing (never mana-limited), a point of spell damage 0.02% XP an hour, wand upgrades 0.0%.
  Shadow consumables are worth half the earlier figures (Shadow Power +0.7%, Greater Arcane +0.6%, Lobster Stew
  +0.5%). "Mobs one level up +6.1%" does not come from spell miss; treat it as unexplained model output.

**Consumables.**
- Elixir of the Mongoose's 2% crit is the same aura as the Owl, Whale, Sages and Grizzly, and the Camp Chair's text
  for that aura reads "all spells and attacks" (G). It is the crit elixir from 46 at about a quarter of the price.
- Greater Mageblood is 20 mp5 for 1 hour (G). Cleric's are +10 / 20 / 30 / 40 healing at levels 5 / 25 / 45 / 55.
  Major Healing Potion needs 45. Flasks need level 50 and stack with elixirs: Distilled Wisdom +2,000 mana, 2 hours,
  survives death. Night Dragon's Breath is 394-456 mana and 492-570 health on the rune timer.
- Oils: 30 minutes, 5 charges, separate from the permanent enchant (G). Recipes: Lesser Wizard 200, Lesser Mana 250,
  Wizard 275. His synced recipes hold Lesser Wizard Oil only: he cannot make Lesser Mana Oil at 225 (M).
- Sage's Tea restores 3,525 mana on the tooltip (the game-file row says 3,666; the tooltip is what he sees).
- Strongest Holy kit: at 53, +94 healing, 16 mp5, 2% crit (Sage's Tea, Lesser Mana Oil, Cleric's, Lesser Mageblood,
  Mongoose); at 55 and 60, +104 healing, 30 mp5, 2% crit (Greater Cleric's, Greater Mageblood). Strongest Shadow kit:
  +127 Shadow damage and 2% crit. Greater Arcane and spell-damage food give nothing to healing.

**Random-suffix greens.**
- Every suffix is in the game data (269 rows, 49 names): a stat is round(allocation x the item's random points /
  10,000). His three worn greens match (M) and five Wowhead tooltips with bonus ids match (T, Dec 26).
- Per point on cloth: "of Healing" is healing 2.2 with a third as damage and nothing else; "of Shadow Wrath" is
  Shadow damage 1.43; Prophet is Intellect, healing, Spirit; Elder is Intellect, Spirit, damage and healing;
  Channeler is Stamina, Spirit, damage and healing. No cloth suffix gives mp5. Only Channeler and Defender are
  Forever's own.
- At required level 53: head, chest, legs 55 healing or 36 Shadow; shoulder, hands, waist, feet 40-42 or 26-27; back,
  wrist, off hand 31 or 20; wand 18 or 11. At 58-60: 62-64 / 46 / 33-35 / 20. Green rings and necks cannot roll
  Healing or Shadow Wrath; their cheap suffix is "of Concentration", 6 mp5 (T).
- Prices: the Blizzard snapshots keep only the item id, so they cannot price a suffix. His Auctionator database can
  (`gr:<item>:<suffix code>`; our importer mislabels the code as an item level and drops it). Dec 19-25 medians of
  the daily low on his house: Councillor's Pants of Healing 3.65g, Councillor's Circlet 2.77g, Mystical Armor 4.53g,
  Celestial Slippers 3.80g, Resplendent Belt 2.45g, Celestial Handwraps 3.99g, Councillor's Shoulders 4.01g. "of
  Shadow Wrath" is dear: 13-40g a piece at 53, hundreds at 58-60. Codes 20 (Healing) and 45 (Shadow Wrath) are
  inferred from order and price pattern; twelve other codes are measured from his own purchases.

**Gear and enchant facts corrected.**
- Healing items give a third as damage and "damage and healing" items give full value to both (G, 705 items). One set
  for both specs holds: buy healing pieces, do not buy Shadow-only pieces.
- Devout: Bracers from Stratholme trash, Belt from Blackrock Spire trash, Gloves from Archivist Galford. Bonuses: 2 =
  +8 resistances, 3 = +18 damage and healing, 4 = 488 shield, 5 = 5% for 200 mana, 6 = 8 mp5. His Devout Gloves are in
  his bags, not the bank (M, Dec 25 23:12 UTC); Theka's Last Breath is in the bank.
- Crafted Conviction pieces are weaker than notes 05 and 06 said: Pauldrons 32 healing / 11 Intellect / 13 Spirit;
  Handguards 20 healing, 12 Intellect, 11 Spirit, 5 mp5. The tooltip says "Unique-Equipped: Artisan's Tier (1)"; the
  simulator's row says 2: the tooltip stands until he hovers one.
- Tarnished Undermine Real: a currency with a total cap of **165** (T and his currency window, Dec 29; the 250 was the old
  item's row). It drops below 60 (he holds 6 at 55). Its items need 60.
- Felcloth Boots are +17 Fire, not Shadow (T). Satyr's Touch shows plain damage with no school (T). Woestave (Blood of
  Morphaz) is a 51.3 dps Shadow wand with +11 Shadow; Blessed Prayer Beads 11 healing and a 583-713 heal on use.
- Mooncloth Shoulders need Tailoring 275. Stormcloth Vest's pattern has no known source and the vest was never
  listed on his house: `get: ah` in gear.yaml is unsupported (U).
- Formula: Enchant Bracer - Lesser Healing Power (+16 healing, +6 damage, skill 205) needs Exalted with the Magram or
  Honored with the Gelkis centaurs (T): gear.yaml was right. Bracer Healing Power needs Argent Dawn Revered, Mana
  Regeneration Honored. 2H Major Spirit and Major Intellect are skill 300 with the Arcanite rod. Weapon Healing Power's
  formula binds on pickup and drops in the raids. Necklace Healing Power is +11 healing; its tooltip lists 2 Large
  Radiant Shards while Blizzard's live recipe table lists 5: U until he reads his own recipe.
- Battleground items do carry standings on the tooltip (Lei of the Lifegiver Exalted, Battle Healer's Cloak Honored
  with the Warsong Outriders, Advisor's Ring Honored). Note 18's standings are each one step too high.
- He stands Unfriendly with Timbermaw Hold, 300 into Neutral with the Cenarion Circle, 550 Neutral with the Argent
  Dawn, 90 Favor with Durotar Supply and Logistics (M, Dec 25).

**Training from 54 (owner, Dec 25: "I'll stick to healing ranks only now").** He trains healing ranks only, so his
Shadow spells stay at the ranks he holds at 53 while he quests to 60. The Shadow model's numbers above assume ranks
trained as they open: its kill times past 54 are optimistic, and cast-to-the-kill against the wand should be read as
a level 53 result. Advice that names a new Shadow rank (Dark Sacrifice rank 5 at 60 is his racial, not a damage rank)
checks this line first.

**Still unknown, each a check of under a minute in his client.**
1. (Answered Dec 25, OWN: both world buffs are on him often but not always while questing.)
2. (Answered Dec 25, OWN: Cannibalize does start in Shadowform.)
3. Elixir of Fortitude under his own Fortitude: does max health rise by 200?
4. Scroll of Intellect IV with an Intellect elixir up and no mage buff: does Intellect rise by 16?
5. Camp buff (Fish Bowl) at a dungeon door: is it still there inside?
6. Answered Jan 2: Necklace - Healing Power takes 2 Large Radiant Shards (client table and live hotfix agree; section 16).
7. Answered Jan 2: crafted Pauldrons of Conviction read "Unique-Equipped: Artisan's Tier (1)" (tooltip; section 16).
8. Answered Jan 2 (players, C): first talent reset 1g; the Legacy reset is 10g (section 16).
9. Answered Dec 28: "Adaptability" is not in the live Legacy trees (Wowhead calculator data, build 1.60.1.71346, lists
   every node: 9 per tree, 2 of them locked "To be added in a future update"). No free respec; see section 13.
10. Answered Dec 27: Blood of Morphaz gives all three (`research/consistency-2026-12-27.md`).
11. Search the auction house for "of Healing" and hover one piece: does it read healing only, as the table says?

## 13. Talents and Legacy perks at 54, and the order to 60 (Dec 28; owner: "help optimizing my talent and legacy trees")

**His points (M, sync Dec 28 08:25 UTC, level 54, 47 points a group: Talented 2 starts points at level 8).**
- Holy group 14/33/0: the Dec 26 build plus Inner Focus and **Holy Reach 1** (the level 54 point). Holy Reach only
  widens Holy Nova (Prayer of Healing is already 40 yd, section 12): near zero, not worth a paid reset.
- Shadow group 14/0/33: the Dec 26 build plus **Blackout 2** (2% stun a rank, unmodelled, under 0.5%): the same.
- Points left: one a level at 55-58 (cap 51 at 58; 59 and 60 give none).

**Order from here (no reset; section 12's model puts every choice here within 2%).** Dec 30: a reset to 18/33/0 with Soul
Warding models better if he shields two or more people (section 15); not planned, the order below stands.
| Level | Holy group | Shadow group |
|---|---|---|
| 55 | Mental Agility 1 | Mental Agility 1 |
| 56 | Mental Agility 2 | Mental Agility 2 |
| 57 | Holy Specialization 2 | Mental Agility 3 |
| 58 | Holy Specialization 3 -> **16/35/0** | Dark Inspiration 4 -> **17/0/34** |

**Legacy perks (T: Wowhead's Legacy calculator data `nether.wowhead.com/forever/data/legacy-calculator?dv=4`, build
1.60.1.71346, read Dec 28; spending cap 16 a character).** Adventure: Well Rested 5, Thrill of Adventure 5, Talented
5 (needs 5), High Alert 2 (needs 5; not in battlegrounds), Field Guide 3 (needs 5; camp cooldown -25% a rank), Field
Medicine 2 (needs 5), Frequent Flier 1 (needs 10: flights -50% gold, +20% speed). Resourcefulness: Gourmand 3, The
Quick and the Dead 2, Reinforce 5, Permanence 2 (needs 5), Diplomat 5 (needs 5), For Great Honor 5 (needs 5: honor
+10%), Reagent Economy 1 (needs 10). Professions: as in `research/gaps-2026-12-25/legacy.md` section 4. Two locked
nodes a tree. **No Adaptability (free respec) node.**

- Now to 60: keep Well Rested 5 + Talented 2. His rested pool was 1.4k of 173.9k at the Dec 28 sync (M): he spends
  it all, so the fill rate counts. Logging out in an inn or city fills 4 times faster than in the field
  (`leveling-xp-rules.md`), about 12% of a level for 16 h offline with Well Rested 5. Thrill of Adventure does
  nothing in dungeons and his measured rest time is 0%: no reason to swap.
- At 60: one reset (10g, players Dec 29 and 31; keep about 20g spare in case the game again asks for both talent groups
  to be reset first, section 16). Then Resourcefulness for a raiding healer, in this order: Quick and the Dead 2,
  Gourmand 3, Reinforce 3, Reagent Economy 1, then Diplomat or For Great Honor by whether reputations or PvP rank matter
  more then. **Permanence is out until fixed** (Jan 2: still not lengthening class buffs, reports to Jan 2; it only
  lengthens camp buffs). Quick and the Dead fails after a release in Sonya Darkhallow's room (two players). Frequent Flier needs 10 Adventure points first:
  not worth it for a 60.
- Glas spends the same account points separately: if she levels again (no plan past about 20: owner, Dec 28), Thrill of Adventure 5
  first (solo mage drinking), then Well Rested.

**When to chase points: not as a goal of its own.** Points already on the plan: Master Priest (60), the three raids
(regular raiding), Enchanting 300 (before 60, on the January Mooncloth casts: owner, Dec 28) and Tailoring 300 (as gold allows), Master Spelunker (dungeons
at 60), trades to 225 on Glas at level 20 (no level 25 or 35 planned: owner, Dec 28), Field of Honor weeks and rank 3 with battleground play.
That is 7 + 13 or more, past the cap of 16, without a detour. The one cheap detour is Novice Spelunker (VanCleef and
Mutanus): best done by Glas at 20-24 in groups, where those runs are also her leveling.

## 14. Outside healing material read Dec 29 (`notes-2026-12-29-guides/README.md`)
- **Trinkets**: Mindtap Talisman (DM, 56), Burst of Knowledge and Second Wind (both BRD, wearable now) beat Serenity Field
  and the Royal Seal whenever mana runs out. At 55, Second Wind + Burst is +7.3% over his two trinkets on a 3-minute
  boss, +5.2% on 5 minutes (model; order and figures in `preraid-path.md` section 6). The three share a 10-second on-use lockout.
- **Raiding Holy priests** (5,305 with 5+ raid bosses, armory data Dec 29) wear most of his path: Bad Hat is their most
  worn head; Animated Chain, Robes of the Exalted, Fordring's Seal, Blessed Band, Gift + Penelope's Rose lead their slots.
- **Not learnable yet**: Greater Heal 5, Renew 10, Prayer of Healing 5 (Ahn'Qiraj books, T). The model had them;
  the 5-minute weights do not change without them. Bar at 60: Greater Heal 2 and 4, Renew 7 and 9, Flash Heal 7, Prayer
  of Healing 4.
- **Inner Focus**: the cooldown starts when the buff is spent (wowsims EV-0346, 4,333 recasts). Press it right before the
  heal, early in the fight, never hold it.
- The level-60 stat block behind section 12's weights is close to what raiders wear (485 / 270 / 312 assumed, about 492 /
  273 / 325 from the most-worn set with buffs).

## 15. Forum pass, Dec 30 (`notes-2026-12-30-forums/README.md`; player reports there are unconfirmed)
- **Weapon - Insight**: about 8 players report that heals stopped triggering it around Dec 8-10; it worked in November logs.
  Do not spend the 45 Favor or the materials until it is fixed or tested.
- **18/33/0 with Soul Warding and Prayer of Mending** models 6-8% above the no-reset plan in dungeons when two people are
  shielded, 2-4% with one. It needs one Holy reset (a player says 1g; read it at the trainer). From level 56: 18/31/0. **Not planned** (Dec 30): the
  no-reset order in section 13 stands, and Prayer of Mending on cooldown comes before any shield.
- **Two Holy priests' Mendings eat each other** on the same target (many reports): start on different targets.
- **A stuck Mending** moves on with Rank 1 Lesser Heal; Renew does not move it (tooltip).
- **Burst of Knowledge** takes its 150 off the cost before talents: use the 10 seconds for Greater Heal, Flash Heal or
  Prayer of Healing. The trinket order is unchanged.
- **Quest rewards** can be missing from the window: close and reopen it before accepting.

## 16. Gap pass, Jan 2 (`notes-2027-01-02-gaps/README.md`; owner: "push to further improve our research and analysis")
- **His save (Jan 1)**: level 56, Holy group 14/34/0 with one point free (section 13: Mental Agility), Shadow 14/0/35.
  The sheet's Spirit 678 is Spirit Tap (Shadow, +100% for 15 s after a kill): his own is about 339.
- **Settled (T)**: Greater Mageblood lasts 1 hour; Necklace - Healing Power takes 2 Large Radiant Shards; crafted
  Conviction is Unique-Equipped (1); Torch of Light's formula drops from Hyjal Summit and Barrow Deeps trash, about 1 in
  1,400 kills, BoP: the wand plan can't count on it. No Forever hotfix since Dec 18, so **Weapon - Insight stays on hold**.
- **Players (C)**: Legacy reset 10g; Permanence still does not lengthen class buffs (dropped from the order, section 13);
  Quick and the Dead fails in Sonya's room; camp and Well Fed buffs were lost inside a dungeon and camp objects can't be
  placed there, so a Fish Bowl before a dungeon is likely wasted.
- **wowsims (B-sim)**: a Scroll of Intellect adds nothing beside a stronger Intellect elixir, and Arcane Intellect wipes
  an elixir only when it is bigger (R-0054); Shadow Resistance Aura adds to Shadow Protection (EV-0350).
- **Macros**: Method's Holy page adds stop-cast Greater Heal, Inner Focus + Prayer of Healing, and one smart Dispel key.
- **Shadow (Mobalytics, C)**: no pandemic, so never recast a DoT before it ends; DoTs can crit.

