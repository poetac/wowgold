# sheet-stats: how Edgarr's character sheet numbers are built (Dec 25, 2026)

Scratch scripts: `/home/user/gaps/work/sheet-stats/` (`hist.py` every dated stats reading, `gear25.py` gear changes
by commit, `recon.py` the item table). Nothing was edited in the read-only folders. No web call was used.

## 0. The answer in four lines

- **The 111 is 15 + 16 + 80.** 15 = three Mystic Thick Armor Kits (+5 "Spell Power" each, which counts for healing
  and damage). 16 = Jewel of the Guard Captain, whose 8 is tripled in Forest and Grassland zones (he was in Azshara
  and Ashenvale). 80 = the world buff Rallying Cry of the Dragonslayer, which in Forever also gives "+80 spell damage
  and healing" and 10% spell crit.
- The item sum 289 is right for item lines alone. The addon's per-item sum (325 now, 322 on Dec 24) is wrong by 18
  for each Devout piece: it adds the grey 3-piece line.
- **His own healing with no world buff is 304 (320 in a forest or grassland zone), not 400.** Spell power is 187
  (203), not 283 or 325. Spell crit is about 6.0%, not 16%. Health is 3,090, not 3,390. World buffs do nothing in a
  raid.
- The buff list is not synced, so the two world buffs are identified by four independent exact fits (below), not by
  a record of the buff. One look at his buff bar settles it.

## 1. Every dated sheet reading

Source: `sync/acct-*/WowGold.lua`, `chars.Edgarr.stats` and `statsAt`, read from each commit of the data branch
(`git log -- sync/`). The addon wrote its first reading on Dec 25 15:34 UTC (addon 0.11.0 was first run that
morning), so there is no earlier date. Talent group 2 (Shadow 14/0/32) was active in all of them. Gear was the same
17 pieces in all of them (only durability changed). Times UTC; Phoenix is 7 hours earlier.

| # | statsAt (UTC) | Zone (`where`) | heal | spell power (all six schools equal) | Int | Spi | Sta | health | mana | armor | crit % | regen /s | regen casting /s | haste % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 15:34:36 | Azshara, Thalassian Base Camp | 400 | 325 | 253 | 245 | 152 | 3,390 | 4,753 | 2,234 | 16.23 | 39.28 | 20.84 | 15 |
| - | 16:56:57 | (logout) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B | 18:25:02 | Ashenvale, Nightsong Woods | 400 | 283 | 242 | 245 | 152 | 3,390 | 4,588 | 1,784 | 16.02 | 39.28 | 20.84 | 15 |
| - | 18:30:45 | (logout) | 0 | all 0 | | | | | | | | | | |
| - | 20:53:51 | (logout) | 0 | all 0 | | | | | | | | | | |
| C | 22:12:33 | Orgrimmar, Valley of Strength | 384 | 295 | 254 | 256 | 163 | 3,555 | 4,768 | 2,069 | 16.25 | 40.65 | 21.53 | 15 |
| D | 22:19:19 | Orgrimmar | 384 | 267 | 254 | 256 | 163 | 3,555 | 4,768 | 2,069 | 16.25 | 40.65 | 21.53 | 15 |
| E | 22:20:53 | Orgrimmar | 384 | 267 | 254 | 256 | 163 | 3,555 | 4,768 | 899 | 16.25 | 40.65 | 21.53 | 15 |
| - | 22:42:12 | (logout) | 0 | all 0 | | | | | | | | | | |
| - | 23:12:18 | (logout, the latest) | 0 | all 0 | | | | | | | | | | |

Grade: MEASURED (commits 309ee678, 5574b287, 2aef07d6, 3e146e52, 12f60888, 0fdbda2e, 62ea9830, 8e19baa5, 69fa6bae,
8b1e5eff of the data branch).

## 2. Each equipped item from game data

Source: `/home/user/sim/assets/database/db.json`, `items[].scalingOptions."0".stats`, key "4" = healing power,
key "5" = spell damage (`proto/common.proto:227-228`). In this database an item that says "damage and healing by N"
carries N under both keys; a healing-only line is under "4" alone. Random suffix value = round(randPropPoints x
suffix value / 10000). The suffix ids are my match (the addon stores only the item id): they are the only "of the
Channeler" and "of the Elder" rows that give the 6, 5 and 3 the addon read off his tooltips.

| Slot | Item (id) | Healing | Spell power | Enchant (effect id): healing / spell power | Addon `h` (latest) |
|---|---|---|---|---|---|
| Head | Dreamweave Circlet (10041) | 21 | 21 | - | 21 |
| Neck | Glowing Eye of Mordresh (10769) | 20 | 7 | - | 20 |
| Shoulder | Rotgrip Mantle (17732) | 13 | 13 | - | 13 |
| Chest | Dreamweave Vest (10021) | 18 | 18 | Mystic Thick Armor Kit (8489): 5 / 5 | 18 |
| Waist | Devout Belt (16696) | 11 | 4 | - | **29** |
| Legs | Dalewind Trousers (13008) | 0 | 0 | Mystic Thick Armor Kit (8489): 5 / 5 | none |
| Feet | Abjurer's Boots of the Channeler (9936, suffix 12747, 15 points) | 6 | 6 | Minor Speed (911): 0 / 0 | 6 |
| Wrist | Devout Bracers (16697) | 11 | 4 | Greater Spirit (907): 0 / 0 (+7 Spirit) | **29** |
| Hands | Dreamweave Gloves (10019) | 18 | 18 | Mystic Thick Armor Kit (8489): 5 / 5 | 18 |
| Ring | Bloodmaster's Ring (275043) | 9 | 9 | - | 9 |
| Ring | Band of Crimson Light (274295) | 18 | 6 | - | 18 |
| Trinket | Jewel of the Guard Captain (270225) | 8 (24 in Forest/Grassland) | 8 (24) | - | 8 |
| Trinket | Rune of the Guard Captain (19120) | 0 | 0 | - | none |
| Back | Deep Woodlands Cloak (19121) | 12 | 12 | Resistance (903): 0 / 0 | 12 |
| Main hand | Charstone Dirk (17710) | 116 | 38 | - | 116 |
| Off hand | Opulent Scepter of the Channeler (15984, suffix 12747, 14 points) | 5 | 5 | - | 5 |
| Wand | Glowstar Rod of the Elder (15281, suffix 12746, 8 points) | 3 | 3 | - | 3 |
| | **Item lines** | **289** | **172** | | 325 |
| | **Three kits** | **+15** | **+15** | | |
| | **Worn, no buffs, outside forest** | **304** | **187** | | |
| | **Worn, in a Forest/Grassland zone** | **320** | **203** | | |

Grade: SOURCED-GAME. Also from the same rows: gear Intellect 118, gear Spirit 99 (92 items + 7 enchant), gear armor
448 + 96 from the kits, 2 mp5 (Charstone Dirk, key "31").

Where each extra comes from:
- Kit: `db.json enchants[effectId 8489]`, `unitStats.stats[4] = 5, [5] = 5, [28] = 32`; enchant text
  `tooltips.json enchants."8489"` = "Spell Power +5 and Armor +32". The addon's pattern does not match that wording,
  so the kits never appear in `h`.
- Jewel: `db.json items[270225].scalingOptions."0".areaStats` = areaType 1, +16 / +16;
  `tooltips.json spells."1287561"`: "Increases damage and healing done by magical spells and effects by up to 8. This
  effect is tripled in Forest and Grassland areas."; `spells."1318002"`: "... increased by an additional 16."
  areaType 1 is `AreaTypeForestGrassland` (`proto/common.proto:605`). `db.json zones`: Azshara [1, 2], Ashenvale
  [1], The Hinterlands [1, 2], Felwood, Feralas, Un'Goro, Winterspring, both Plaguelands, Mount Hyjal, Dire Maul,
  Blackmaw Hold, Warsong Gulch, Arathi Basin, Alterac Valley all carry 1. Orgrimmar [4, 6, 10], Blackrock Depths
  [8, 9, 10], Temple of Atal'Hakkar [5, 7, 10], Tanaris, Silithus, Burning Steppes, Searing Gorge, Molten Core and
  Onyxia's Lair do not.
- Devout: set 182 bonuses are 2 pieces spell 18679 "+8 All Resistances", 3 pieces spell 9346 "Increases damage and
  healing done by magical spells and effects by up to 18", 4 pieces 27778, 5 pieces 450576, 6 pieces 18378
  (`tooltips.json sets."182"`, `sim/common/forever/items_sets.go:106-108, 190-199`). He wears two pieces, so only
  the resistances are on. No healing comes from Devout today.

## 3. Reconstruction against each reading

| # | Gear + kits | Jewel in forest | Rallying Cry (22888) | Healing predicted | Healing read | Spell power predicted before damage-only buffs | Spell power read | Left over (damage only) |
|---|---|---|---|---|---|---|---|---|
| A Azshara | 304 / 187 | +16 | +80 | **400** | 400 | 283 | 325 | +42 |
| B Ashenvale | 304 / 187 | +16 | +80 | **400** | 400 | 283 | 283 | 0 |
| C Orgrimmar | 304 / 187 | 0 | +80 | **384** | 384 | 267 | 295 | +28 |
| D Orgrimmar | 304 / 187 | 0 | +80 | **384** | 384 | 267 | 267 | 0 |
| E Orgrimmar | 304 / 187 | 0 | +80 | **384** | 384 | 267 | 267 | 0 |

Every healing number is hit exactly, and every spell power number once a damage-only buff is allowed for.

Why Rallying Cry of the Dragonslayer and Warchief's Blessing (grade: MEASURED residuals matched to SOURCED-GAME
tooltips; the buff itself is not in the sync):
1. +80 on both healing and spell power in all five readings, unchanged while Int moved 242 to 254 and Spirit 245
   to 256, so it is flat, not a share of a stat. `tooltips_extra.json spells."22888"`: "Increases critical chance of
   spells and attacks by 10%, increases Attack Power by 140, and increases spell damage and healing by up to 80.
   Lasts 2 hrs. No effect while in a raid instance." I searched every spell tooltip in `tooltips.json` for an 80
   beside healing or spell power: nothing else a priest can have.
2. Spell crit is about 10 points above what Intellect and base can give (section 5).
3. Haste reads exactly 15 with no haste on his gear. `tooltips_extra.json spells."16609"` Warchief's Blessing:
   "Increases hitpoints by 300. 15% haste to all spells and attacks. 10 mana regen every 5 seconds. No effect while
   in a raid instance." The simulator's EV-0302 (a measured log study, `docs/evidence/EV-0302-...md:35-37`) found
   its haste aura gives 15% cast speed.
4. Flat mana regeneration is exactly 12 per 5 seconds in every reading (section 5): 10 from Warchief's Blessing
   plus the Dirk's 2.

The other buffs, each matched exactly:
- Inner Fire rank 5: armor +1,170 (`tooltips.json spells."10951"`). Gear 448 + kits 96 + Agility 35 x 2 = 614;
  614 + 1,170 = 1,784 = reading B. Reading E (899) is Inner Fire gone and Mark of the Wild on: 614 + 263 + 22.
- Mark of the Wild rank 5 on C, D, E: "+263 armor, all attributes +11" (`spells."8907"`): Str 32 to 43, Agi 35 to
  46, Sta 152 to 163, Spi 245 to 256, health +165 (11 x 15), armor +285 (263 + 11 Agility x 2).
- A's extra 450 armor = the Greater Armor aura of Elixir of Greater Defense (`spells."11348"`; he holds 8).
- A's +42 damage only: fits Spotted Yellowtail 22 + Arcane Elixir 20 (`db.json consumables` 6887, 9155; he held 15
  and 3 the night before). C's +28 fits Lobster Stew (13933, +28; he holds 17). Which he actually used is not
  recorded: STILL UNKNOWN, and it does not matter for the 111.
- "Heal stayed 400 when the damage buffs dropped": food and Arcane Elixir are spell-damage-only (key "5" alone), and
  the healing number does not count damage-only bonuses.

"The addon over-reads Devout" and "true healing 289": both are right, about different things. 289 is the item-line
sum. The addon's `h` adds the grey "(3) Set" line to each Devout piece (11 + 18 = 29), so its sum is 325 (36 too
many) and it misses the kits (15 too few). README's pair "289 ... the addon reads 322" mixes two evenings: 322 was
Dec 24 with Briny Sash (26) and one Devout piece; with the Devout Belt the addon reads 325. At the 15:34 UTC login
scan the addon read 11 for both Devout pieces and nothing for the Jewel, because the tooltip had not loaded its set
and effect lines yet: more proof the 18 is the set line.

## 4. The all-zeros `stats` block (addon bug; described, not fixed)

- `wowgold quests --json` prints zeros because `chars.Edgarr.stats` in the latest sync is all zeros, `statsAt`
  1798240338 = Dec 25 23:12:18 UTC.
- Cause: `addon/WowGold/Extras.lua:228` runs `X.ScanAll()` on `PLAYER_LOGOUT`. On a real logout or exit the client
  has already let go of the player: `UnitStat`, `UnitHealthMax`, `UnitPowerMax`, `GetSpellBonusHealing` and the rest
  return 0. `X.ScanStats` (lines 98-123) only guards against nil (`if not s.int then return end`, line 108), and 0
  is a number, so the zeros replace the last good reading. On a `/reload` the same event still sees the player, which
  is why A to E exist.
- Proof: in every zero reading `statsAt` = `lockoutsAt` = `whereAt` (one ScanAll) while `doneAt` is older, because
  `X.ScanDone` has the guard this needs ("none at all ... keep the last reading", lines 77-78). In every good reading
  all four stamps are equal.
- Since when: the first logout after 0.11.0 ran, Dec 25 16:56:57 UTC (commit 5574b287). Five of the ten readings are
  zeros. Every sync that follows a logout will be zeros until fixed.
- Fix to describe: keep the last reading when `hp`, `mana` or `int` is 0; or do not scan stats on `PLAYER_LOGOUT`.
  The good readings are still in the data branch history (section 1).

## 5. Findings table

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Healing 400 against item sum 289 | 289 items + 15 (three kits) + 16 (Jewel tripled in Forest/Grassland) + 80 (Rallying Cry of the Dragonslayer) = 400. In Orgrimmar 384 | Item parts SOURCED-GAME; buff identity MEASURED fit (not recorded) | Sections 2-3 | PR 194 `model/heal_model.py:404-405` "The sheet's 400 is 111 above the sum of the item tooltips (289): unexplained" -> "400 = 289 item lines + 15 (three Mystic Thick kits) + 16 (Jewel of the Guard Captain, tripled in Forest and Grassland) + 80 (Rallying Cry of the Dragonslayer world buff; off in raids). His own figure is 304, 320 in a forest zone." |
| "The addon over-reads Devout" | True: +18 on each Devout piece (the inactive 3-piece line). It also misses +5 per kit. Addon sum 325; items 289; worn 304 | MEASURED + SOURCED-GAME | `Character.lua:54-72`; sets."182" | `research/priest/README.md:290` -> "His gear healing is 304: 289 on item lines plus 15 from three Mystic Thick kits; 320 in Forest and Grassland zones (Jewel of the Guard Captain). The addon's per-item sum reads 325: it adds the inactive Devout 3-piece line twice and misses the kits." `06-preraid-gear.md:293` "about **300**" -> "**304**" |
| What the sheet's "healing" is | `GetSpellBonusHealing()`: every "damage and healing" bonus plus every healing-only bonus. Damage-only bonuses (food, Arcane Elixir) are not in it | SOURCED-GAME (code) + MEASURED | `uisrc/.../Camelot/PaperDollFrame.lua:1139-1149`; readings A/B and C/D | new line for README section on the sheet |
| What the sheet's "spell power" is | The lowest of `GetSpellBonusDamage(school)` over schools 2 to 7 (Holy to Arcane); the tooltip shows the highest. "Damage and healing" plus damage-only bonuses; healing-only lines are not in it | SOURCED-GAME (code) + MEASURED | `Camelot/PaperDollFrame.lua:1072-1117` | same |
| Healing minus spell power | 117 at every reading without a damage-only buff = 289 - 172, the healing-only part of his items | MEASURED | B, D, E | - |
| Mana from Intellect | 1 mana for each of the first 20 Intellect, 15 for each point above. Measured: 242 to 253 Int = +165 mana; 253 to 254 = +15. Mana at 53 = 1,238 + 20 + 15 x (Int - 20), which is the PR's "958 + 15 x Int" | SOURCED-GAME + MEASURED | `Camelot/PaperDollFrameConstants.lua:25-26` (`INTELLECT_BREAK = 20`, `MANA_PER_INTELLECT = 15`), `PaperDollFrameStats.lua:282-283`; `sim/core/mana.go:82-83` | README rules line "mana at 60 = 1,096 + 15 x Intellect" stays; add "at 53: 958 + 15 x Intellect (his sheet)" |
| Base mana at 53 | 1,238 (4,588 - 3,350) | MEASURED (derived) | reading B | - |
| Health from Stamina | 1 health for each of the first 20 Stamina, 15 for each point above. Measured: +11 Stamina = +165 health | SOURCED-GAME + MEASURED + SOURCED-SIM | `PaperDollFrameConstants.lua:24`, `PaperDollFrameStats.lua:288-290` (`UnitHPPerStamina`); C against B; `sim/core/character.go:298` and EV-0245 (measured logs) | - |
| His health without Warchief's Blessing | 3,090 at 152 Stamina (3,390 less the buff's 300). Class base at 53 = 1,090 if the buff was on | MEASURED less a SOURCED-GAME 300; rests on the buff being on | reading B; spells."16609" | PR 194 `model/shadow_model.py` `max_health=3390.0` -> 3090.0 for unbuffed play |
| Spell crit from Intellect at 53 | Slope measured 0.019% per Intellect (between 0.018 and 0.020): 1% per about 52 Intellect. The simulator's 0.0168 (1% per 59.5) is its level-60 value and does not fit his sheet at 53 (it predicts 16.20 at Int 253; he read 16.23) | MEASURED at 53; SOURCED-SIM at 60 | A, B, C; `sim/core/base_stats_auto_gen.go:113` | - |
| Base spell crit | At 60 the simulator uses 0.8% (hand-kept table, not a game file). At 53 his sheet gives base + 7 crit rating (Jewel) = 1.4% (1.2 to 1.6) | SOURCED-SIM at 60; MEASURED at 53 with the 10% buff taken off | `base_stats_auto_gen.go:141-145`; `base_stats.go:223` | - |
| His real spell crit | 16.02 - 10 (Rallying Cry) = about 6.0% at 242 Intellect. The sheet's "Critical Strike" row shows the highest of spell, ranged and melee crit to one decimal | MEASURED less SOURCED-GAME 10 | `PaperDollFrameStats.lua:595-612` | PR 194 README:278 "crit 16%" -> "crit 16% under Rallying Cry of the Dragonslayer; 6% without" |
| Crit rating per 1% | 14 at level 60; hit 10; haste 10 | SOURCED-SIM (generated constants) | `base_stats_auto_gen.go:17-19` | `01-build-sheets.md:113-114` "How many rating points make 1% at 60 in Forever was not read" -> "14 crit rating, 10 hit rating, 10 haste rating per 1% at 60 (simulator constants)" |
| Sheet "regen" (out of casting) | Spirit/4 per second up to 50 Spirit, 6.25 + Spirit/8 above, plus mp5/5. His sheet: 6.25 + 245/8 + 12/5 = 39.275 (read 39.28); 6.25 + 256/8 + 2.4 = 40.65 (read 40.65) | MEASURED, exact; SOURCED-SIM (EV-0253, measured) | A-E; `sim/core/mana.go:15-18, 177-183` | `01-build-sheets.md:349` check 4 is closed: "measured on his sheet Dec 25, exact" |
| Sheet "regen while casting" | Meditation share x Spirit regen + mp5/5. Meditation 3/3 = 50%: 0.5 x 36.875 + 2.4 = 20.84 (read 20.84); 0.5 x 38.25 + 2.4 = 21.53 (read 21.53) | MEASURED, exact; SOURCED-GAME for 50% | spell 14521 `BasePoints: 50` (`spells_auto_gen.go:11420-11422`) | - |
| What the in-game sheet shows for regen | The addon stores mana per second. The sheet multiplies by 5 and floors, shows the **casting** value as the main number and the out-of-casting value in the tooltip: he would see 104 with 196 in the tooltip (B) | SOURCED-GAME (code) | `Camelot/PaperDollFrame.lua:1245-1255` | `src/wowgold/questlog.py:302-305` prints "regen 39.28" with no unit |
| Flat mp5 on him | 12: Charstone Dirk 2 + Warchief's Blessing 10 | MEASURED (12) + SOURCED-GAME (2 and 10) | fits above; items[17710] key "31" | - |
| Mental Strength 5/5 | Game row says 15% of total Intellect at 5/5. His sheet cannot confirm: +11 raw Intellect (Mark of the Wild) showed as +12, which fits 10% with rounding down or 15% with rounding to nearest | SOURCED-GAME for 15%; the check is STILL UNKNOWN | `spells_auto_gen.go:15999-16001` `BasePoints: 15`; C against B | `01-build-sheets.md:226` "(a code comment says 3% a rank; value is read from the game row)" -> "15% at 5/5 in the game row (spell 18551)" |
| Litany of Light 2/2 | Per-rank text: 5% at 1/2, 10% at 2/2. The "20%" is the unranked description | SOURCED-GAME | `tooltips.json spells."1317006"` field `x` | `01-build-sheets.md:229, 336`: "mark 10% as unconfirmed" -> "10% at 2/2 (game tooltip rows)" |
| Spiritual Guidance in the Shadow group | Not in his Shadow talents, and all six schools read the same, so nothing school-specific was on. Whether Shadowform suppresses it is still the simulator's open TODO | MEASURED; STILL UNKNOWN for the Shadowform part | `sim/priest/talents_holy.go:257` | - |
| Spell Piercing items | 108 items carry it. He wears one: Band of Crimson Light, 3. No random suffix carries it. Cloth below 60: High Priestess's Kilt (286640, req 54, 5), Beastbond Robe (276745, req 50, 5), Alanna's Embrace (13314, req 57, 5) | SOURCED-GAME | `db.json` items with stats key "12" | `01-build-sheets.md:111-112` "unknown (not searched)" -> the list |
| Names left unread in 01 | Food 249869 = Sunny Tea (+33 healing). Healer pre-raid set: Mooncloth Circlet, Beads of Ogre Mojo, Mooncloth Shoulders, Battle Healer's Cloak, Stormcloth Vest, Nethergeld Cuffs, Gilded Gloves, Wisdom of the Timbermaw, Mooncloth Leggings, Swarmtender's Footpads, Ring of Nature's Cycles, Jereman's Bauble, Shard of the Splithooves, Serenity Field, Dreamstaff, Brilliant Wand. Spell 1240772 is not in the tooltip file | SOURCED-GAME; 1240772 STILL UNKNOWN | `db.json` items, consumables | `01-build-sheets.md:191, 201-203` |
| "The addon cannot read talents" | It does since 0.11.0: both groups are in the sync (Holy 13/32/0 with 1 free, Shadow 14/0/32) | MEASURED | `WowGold.lua` `talents` | `01-build-sheets.md:352` check 7 is closed |
| Which Intellect elixirs count together (12, check 3) | Not settled by his sheet: reading A shows +11 Intellect over B from an unrecorded buff | STILL UNKNOWN from his data; SOURCED-SIM rule stands (EV-0185: strongest only) | - | - |
| 12-own-records: rested jumps, training bills, Noggenfogger, Durotar Supply | Not sheet numbers; nothing in the sheet data bears on them | not checked here | - | left for the agents on XP and gold |

## 6. Wrong facts found

1. PR 194 `README.md:278` and `model/heal_model.py:401-407`: "bonus healing 400 before Spiritual Guidance ... crit
   16%" is treated as his own stats. 80 of the healing and 10 of the crit points are a world buff that is off in
   raids, and 16 more healing is zone-bound. `crit_extra=11.15` is that buff plus about 1.15.
2. PR 194 `model/shadow_model.py:94`: `spell_power=325.0` "as worn and buffed" holds 80 (world buff), 16 (zone), 42
   (food and elixir). Worn is 187. `max_health=3390.0` holds Warchief's 300. `intellect=253.0` holds a +10 buff.
3. `main` `model/heal_model.py:401`: `heal=325.0` is the addon's over-read sum; worn is 304.
4. `README.md:290`: "the addon reads 322" is the Dec 24 gear; and 289 leaves out the kits.
5. `06-preraid-gear.md:293`: "about 300" is 304; "settle by reading the character sheet" would have misled, since
   the sheet read 400 for the reasons above.
6. `15-sim-items.md:232, 344`: "Gear healing tonight is 289" is item lines only (the table's caption says "no
   enchants"); with his kits it is 304.
7. `01-build-sheets.md:225`: "Meditation ... Agrees (50% at 3/3)" is right, and now measured on his sheet.

## 7. Changes to advice

1. Plan raid healing on **304 healing (plus Spiritual Guidance in the Holy group), not 400**: 24% less bonus
   healing than the model assumed. SOURCED-GAME + MEASURED.
2. Plan raid crit on **about 6%, not 16%**. The value of crit and of Inspiration and Divine Aegis-style effects in the
   model falls with it. MEASURED less the buff.
3. **Keep Rallying Cry and Warchief's Blessing for questing and dungeons**: +80 spell power is +43% on his worn 187,
   plus 10% crit, 15% cast speed, 10 mp5 and 300 health. If he has been picking them up in Orgrimmar on purpose, that
   is the best free buff he has. Grade: tooltips SOURCED-GAME; that he had them is a measured fit.
4. **Jewel of the Guard Captain is a 24 / 24 trinket in forest and grassland zones and an 8 / 8 one elsewhere.** Good in
   Felwood, Winterspring, the Plaguelands, Un'Goro, Dire Maul, Blackmaw Hold and all three battlegrounds; weak in
   Blackrock Depths, Sunken Temple, Tanaris, Silithus, Burning Steppes, Molten Core. SOURCED-GAME.
5. **Devout Gloves at 54 turn on +18 damage and healing** (3 pieces): 304 to 322 plus the gloves' own line. This
   was already advised; the size is now exact. SOURCED-GAME.
6. Leveling model: his spell power while questing is 187 to 203 worn, 267 to 283 with Rallying Cry, 295 to 325
   with food and elixir on top. The Shadow kill-time and XP-per-hour figures run at 325 are the best case.

## 8. In-game checks only he can do

1. Hover the buffs at the top right: are **Rallying Cry of the Dragonslayer** and **Warchief's Blessing** there, and
   what time is left on each? (Settles the 80 and tells us how he keeps them all day.)
2. Open the character sheet, hover **Intellect**: read the white base number and the green bonus. (Settles Mental
   Strength 10% or 15%.)
3. In Orgrimmar with no food buff, read **Healing** on the sheet, then right-click Rallying Cry off (or wait for it
   to end) and read again: expect 384 then 304.

## 9. TOOLTIPS WANTED

- Spell 22888 (Rallying Cry of the Dragonslayer): confirm "+80 spell damage and healing", 10% crit, duration, "no
  effect in a raid instance".
- Spell 16609 (Warchief's Blessing): confirm "15% haste to all spells and attacks", 10 mp5, 300 health, duration.
- Spell 18551 (Mental Strength rank 5): 15%?
- Item 270225 (Jewel of the Guard Captain): the "tripled in Forest and Grassland" line and the 7 crit rating.

## 10. Config and code corrections (described, not applied)

| File | Field | Old | New | Grade |
|---|---|---|---|---|
| `addon/WowGold/Extras.lua:108` (`X.ScanStats`) | guard | `if not s.int then return end` | also keep the last reading when Int, health or mana is 0; or drop stats from the `PLAYER_LOGOUT` scan (line 228) | MEASURED |
| `addon/WowGold/Character.lua:54-72` (`S.HealingIn`, `tooltipHealing`) | per-item healing | sums every line with "healing ... up to N" | skip "(N) Set:" lines that are not active; count "Spell Power +N" enchant lines; or read the sheet's healing instead | MEASURED + SOURCED-GAME |
| `src/wowgold/questlog.py:302-305` | Sheet line | "regen 39.28, regen_casting 20.84" | say "mana a second"; or print x5 as the game does (196 / 104) | SOURCED-GAME |
| `src/wowgold/questlog.py` (`clean_stats`) | zero block | printed as a reading | treat an all-zero block as "no reading" | MEASURED |
| PR 194 `model/heal_model.py:407` `STATS_55` | `heal`, `crit_extra` | 400.0, 11.15 | 304.0 (320 in forest zones), about 1.15; note the numbers are level 53 | SOURCED-GAME + MEASURED |
| PR 194 `model/shadow_model.py:94-100` | `spell_power`, `intellect`, `max_health` | 325.0, 253.0, 3390.0 | 187.0 worn (267 with Rallying Cry as a named option), 242.0, 3090.0 | same |
| `main` `model/heal_model.py:401` | `heal` | 325.0 | 304.0 | SOURCED-GAME |
| `research/priest/README.md:290` | gear healing line | "289 (the addon reads 322 ...)" | the sentence in section 5 | SOURCED-GAME |
| `docs/FOREVER-SYSTEMS.md` | new rows | - | world buffs carry spell power and cast speed in Forever (22888, 16609); zone-bound item stats ("tripled in Forest and Grassland") | SOURCED-GAME |

## 11. Worth remembering (for the lead to decide)

- The data branch keeps every sync as a commit: `git log -- sync/` in `/home/user/datastore` gives dated history of
  any saved field. (Learned from the worktree itself.)
- Forever item stats can depend on the zone's terrain type: `db.json` `areaStats` on items and `areaTypes` on zones.
- `tooltips_extra.json` holds live world-buff text that `tooltips.json` lacks.
