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
| Elixirs: one per kind counts, and the kinds are separate: healing, mana regeneration, Intellect, Spirit, armor, max health, spell damage, each school's damage, the 2% crit. No battle/guardian split | B (Wowhead's table, Dec 9; three sites copy it) |
| An elixir adds nothing to a stat a class buff gives (Intellect under Arcane Intellect, Spirit under Divine Spirit). Its second effect (the 2% crit of Owl, Whale, Sages) still counts | B |
| Elixir of Fortitude raises max health, not Stamina, so Power Word: Fortitude should not cancel it | T for the wording, C for the stacking; untested |
| Elixir of Greater Defense (+450 armor) works beside Inner Fire | OWN (his in-game test, Dec 25) |
| One Well Fed. The teas and smoothies are drinks that also give Well Fed, so they replace a food buff. Every Well Fed food gives +5% kill XP | T |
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
- **Dark Sacrifice**: rank 4 (his, T): 1,330 health over 15 s for 1,330 + Spirit mana, 10-minute cooldown; the level 60
  rank is 1,600 in the simulator's data and 1,640 on an older tooltip copy.
- **Will of the Forsaken**: removes charm, fear and sleep; 2-minute cooldown; no immunity afterwards.
- **Shadow Word: Death**: 18 s cooldown; if the target lives, he takes 30% of his max health. A finisher only.
- **Devouring Plague**: 24 s cooldown, heals him. **Devouring Contagion**: half its mana cost, and it jumps to 2
  enemies within 10 yards when the target dies. **Improved Mind Flay**: each tick 18% (1/2) or 35% (2/2) stronger than the last (the game's per-rank text; Wowhead
  shows a generic 20%), so the third tick is 44% of a channel: never cut a Mind Flay short. **Dark Inspiration**: Mind Blast or a full Mind Flay gives him and his party +15%
  Spirit for 10 s. **Early Demise**: +30% crit for Shadow Word: Death under 20% health.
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
| Brilliant Mana Oil (20748) | 45 | 15 mana per 5 s, +30 healing | never listed | reportedly not craftable before Zul'Gurub (B) |
| Flask of Distilled Wisdom (13511) | 50 | +2,000 mana, 2 h, survives death | 15g (was 34g Dec 14) | raid luxury |
| Elixir of the Owl / Whale / Sages (250337 / 250348 / 250338) | 55 | +25 Int or Spirit, +2% crit | 1g 16s-1g 37s | only the crit counts for him in a raid |
| Elixir of the Mongoose (13452) | 46 | +25 Agility, +2% "chance to get a critical hit" | 30s | **test**: if it moves spell crit it is the Owl's crit for a quarter of the price |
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
| Elixir of Greater Intellect (9179) | 37 | +25 Intellect, 1 h (nothing under a mage's buff) | 26s |
| Elixir of Intellect (250354); Elixir of the Sages (13447) | 45 / 38 | +10 Int; +18 Int and Spirit (Spirit lost under Divine Spirit) | 8s / 31s: not worth drinking beside the Greater |
| Elixir of Greater Defense (13445); Elixir of Defense (8951) | 43 / 29 | +450 / +250 armor, 1 h | 7s / 3s |
| Elixir of Fortitude (250334) / Greater (250335) | 45 / 55 | +200 / +400 max health, 1 h | 16s / 27s |
| Elixir of the Phalanx (250329) | 55 | +400 health and +500 armor, 1 h (takes both kinds) | 41s |
| Scroll of Intellect IV (10308) | 50 | +16 Intellect, 30 min | 5s; guides disagree on whether a scroll counts beside an elixir or class buff: untested |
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
- Read (T): Necklace Spell Power +6 (Truesilver rod), Necklace Healing Power +11 / +4 (5 Large Radiant Shards, not 2
  as `config/gear.yaml` says), Boots Speed 8%, Weapon Insight (chance on cast: +100% Spirit for 10 s; Runed Silver Rod,
  skill 140; formula from the Merchant's Favor vendor), Bracer Greater Spellpower +16 and 2H Mighty Spell Power +55
  (both Runed Arcanite Rod, about 103g of materials), Gloves Minor Haste +1% attack and casting speed (250).
- Chest enchants at 60: pay another enchanter (the Greater Stats formula is 390g on our house).
- Everything else on Method's enchant list is B and unchecked; do not quote a number from it without a tooltip.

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
  `/mnt/project-files/analysis/priest-stat-weights.py` (in `gear.py` as two profiles): when mana lasts the fight,
  healing 1, Spirit 0.25; when it runs out, Spirit 2.0, Intellect 1.6, 1 mp5 5.7.
- **Shadow questing**: Shield, Mind Blast, Shadow Word: Pain, Devouring Plague on a tough mob, Mind Flay to the end
  of the channel, wand to finish. Shadow Word: Death only as the killing blow. On packs, kill the plagued target first
  so the plague jumps. Wands need half a second standing still (one guide).
- **Shadow builds**: Timesaver (Dec 23) leveling 17/0/34, raid 15/3/33; no guide gives a point order for 40-60.
  His own talents do not sync (the addon cannot read them), so ask before advising on points.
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
- Unknown: whether camp buffs survive a raid door or a battleground (no source confirms; test once).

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

1. Drink an Elixir of the Mongoose (30s) and read spell crit on the character sheet before and after.
2. Drink Elixir of Fortitude under his own Fortitude: does max health rise by 200?
3. Use a Scroll of Intellect IV with Elixir of Greater Intellect up: does Intellect rise by 16?
4. Read his own tooltips for Spirit Tap (the chance), Litany of Light and Holy Binding, and tell a session his two
   talent builds.
5. Hover "of the Channeler", "of the Elder", "of the Prophet", "of Healing" and "of Shadow Wrath" greens on the
   auction house: what does each suffix give?
6. Cannibalize in Shadowform: does it work?
7. Camp buffs: do they survive entering a raid and a battleground? Does lying in the sleeping bag beside a fire count
   as sitting at it?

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

**Shadow questing (model, B-sim inputs; rerun Dec 25 on his synced talents 14/0/32 and sheet: spell power 325 as
worn and buffed, Spirit 245, Intellect 253, mana 4,753).**
- Cast to the kill: Mind Blast, Shadow Word: Pain, Devouring Plague, then Mind Flay / Mind Blast; Shadow Word: Death as
  the killing blow only (+3.4%). 28,180 kill XP/h against 27,040 for "two Flays then wand", 24,200 for "one Flay then
  wand" and 14-16.5k for wand-heavy: at his real spell power the gain over a light wand finish is 4% to 16%.
  Section 6's "wand to finish" is withdrawn. Meditation and Spirit Tap add to full Spirit regeneration while casting.
- Shield is 2% behind no Shield at his pace and costs 355-425 mana; use it when the mob will reach him, because one
  landed hit removes Mind Flay's third tick (EV-0240). A wand never triggers Vampiric Embrace (0 of 775).
- Worth per hour: Well Fed +4.8%, mobs one level up +6.1% (one down -7.6%), 2 s less walking a kill +5.1%; Shadow Power
  +0.6%, Greater Arcane +0.5%, Lobster Stew +0.4%, Spotted Yellowtail +0.3%, Wizard Oil +0.3%, the whole kit +1.8%; wand dps, Spirit, armor 0%.
- His build already has Meditation 3, Inner Focus, Shadow Focus 5 and Dark Inspiration 3; next points Mental Agility.

**Holy (model, B-sim).**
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
Owl, Whale, Sages) are one aura and apply to spells, one counts: the Mongoose test in section 8 is still worth doing.
Elixir of the Sages 13447 (+18 Int and Spirit, no crit; T) is not Elixir of Sages 250338 (2% crit). Well Fed from
Sage's Tea and Lobster Stew lasts 15 minutes (T). No Brilliant oil exists in the data. Natural flasks (274273-274276,
level 55) work only in Hyjal and the Barrow Deeps. The kit in `config/consumables.yaml` follows the owner's rule of
that night: the best he can use, fewer kinds.

**Gear (B-sim item database; drop chances are not in it).**
- His true gear healing is 289 (the addon reads 322: it adds the inactive Devout set line).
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
Fire. PvP: Honor Points buy gear (cap 25,000); Champion's Investiture (rare, level 55, no rank) gives +44 healing at
two pieces; no reason to queue before 60 (about 4,300 XP a game against 8,700 questing).

**Interface.** Forever runs the modern client with its addon restrictions (no WeakAuras, no combat log for addons,
numbers hidden in combat). Built-in click casting and mouseover keys; HealKit has a Forever build (Dec 23).

**Still open (his client).** The character sheet in Holy and unbuffed (talents, perks and the Shadow sheet sync since
Dec 25: `wowgold quests`); ten kills each way for the rotation;
hover Improved Mind Flay and Litany of Light; the Mongoose test; "of Healing" / "of Shadow Wrath" / Stormcloth prices;
Greater Mageblood's duration (one tooltip copy says 30 minutes); Reals below 60 (the cap is 250: tooltip).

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
| | Ravus and Darlissa | Primal Attraction (1292375) | none | D | Charm with no dispel type: Dispel Magic does nothing. Breaks at 50% health (Method, B); picks the furthest non-tank player. Will of the Forsaken on it is unproven |
| | Umbrinoth | Mark of Doom (1295704) | Curse | D | Kills at expiry; removal detonates 17,807-19,681 Shadow within 3 yd |
| | Umbrinoth | Mark of Chaos (1295767) | Magic | D | An Infernal spawns when it ends or is dispelled: dispel only on a call |
| Hyjal Summit | Anara Chillwind | Lunar Mark (1271351) | Magic | D | 623-655 Arcane a second until removed; removal leaves a Collapsing Star |
| | Anara Chillwind | Umbral Mark (1271352) | Magic | T | Removal leaves a pull-in pool |
| | Bandalar | Entangling Roots | Magic | T | 5 players, 3-5 s before Heaven's Wrath |
| | Ancient of Decay | Mycosis | Disease | T | Removal drops a mushroom patch: cure only in the agreed spot |
| | Time-Lost Battalion | Fel Kindling; Arcane Bloom | Magic | T | Arcane Bloom explodes on removal |
| | Time-Lost Battalion | Curse of the Mountain; Poison Spear | Curse; Poison | T | |
| | Sylvestris / Stormwraith | Ruination (1272973) | Curse | T | Tooltip (D): 8,669-10,075 Shadow after 15 s |
| | Kathris | Tortured Mind | Curse | T | Mind control after 12 s |
| | Kathris | Soul Rip (1269555) | do not dispel | D (tooltip) | "When the Phantasm is dispelled it will cause damage to the dispeller" |
| | Elder Minderel | Wither; Bloom; Enfeeble | Disease; Poison; Curse | T | Prismatic Affliction picks one; Wither is his to remove. Moonfire and Faerie Fire on this boss cannot be dispelled |
| | Council of Thorns | Moonfire (Starsong); Mass Insect Swarm | Magic; Poison | T | Rejuvenation on the bosses is dispelled offensively |
| | The Wild King | Dreadful Screech; Malignancy | Magic (a fear); Poison | T | The fear lands on 5 random players: Dispel Magic is the answer; Fear Ward should block it (data), untested |

Wowhead's bot check stopped the spell-page reads after about 25 pages: tooltips (nether.wowhead.com) kept answering,
spell pages did not. Space page reads out, and do not retry through the check.

## 11. Life at 60: the second pass (Dec 25)
`research/endgame/README.md` holds what was corrected about raid entry, the boss cards, Reals, Tier 0.5, reputations,
level 60 dungeons, PvP, Forever's other systems and the guild scene, each graded, with what is still unknown and the
checks only he can make. Where it differs from sections 9 and 10 above or from the notes of Dec 25, it wins.
