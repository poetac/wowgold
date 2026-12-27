# consumables: every consumable and buff stacking question for the priest, from game data (Dec 25, 2026)

Sources used (all local; no web page could be read: `nether.wowhead.com` is blocked from this session):
- **DB** = `/home/user/sim/assets/database/db.json`, key `consumables` (437 entries; `lvl` is the item's required
  level, or its item level where the game states none: `tools/database/dbc/consumable.go:98-113`).
- **SP** = `/home/user/sim/sim/core/spelldata/spells_auto_gen.go` (the spell rows extracted from the game files).
- **TT** = `/home/user/sim/assets/database/tooltips.json` + `tooltips_extra.json` (the game's own spell and item text,
  keys `spells.<id>`, `items.<id>`).
- **DOC** = `/home/user/sim/docs/consumables.md`; **R-0054**, **EV-0185**, **EV-0329** = the simulator's ruling and its
  two evidence notes on stacking (`docs/rulings/R-0054-*.md`, `docs/evidence/EV-0185-*.md`, `EV-0329-*.md`).
- **LUA** = `/home/user/datastore/sync/acct-ccecbd46/WowGold.lua` (his synced data, Dec 25).
- The simulator checkout is commit f93a490 of Dec 25, 2026. Its "owner" below means the simulator project's owner, not Andrew.
- Scratch: `/home/user/gaps/work/consumables/` (`all.txt`, `compact.txt` = every consumable with its spell rows;
  `sp.py <spell id>`, `tt.py <id>` print one row or one tooltip).

What "the grouping rule" is, in one paragraph (DOC:184-236, R-0054): **the game files carry no stacking table**
(DOC:184). The rule the simulator uses was built from in-game checks: (a) an elixir's *group* is the aura type and misc
value of the first aura its spell applies, and only one elixir per group applies; (b) on top of that, across all
elixirs and scrolls **each stat counts once, at the strongest amount**; (c) the five 2% crit elixirs are one group and
only one 2% counts; (d) three class buffs overwrite the elixirs and scrolls of their stat: Arcane Intellect
(Intellect), Divine Spirit / Prayer of Spirit (Spirit), Power Word: Fortitude (Stamina); (e) everything else (flask,
food, alcohol, Blasted Lands buffs, oils, camp buffs, Mark of the Wild, Inner Fire) stacks. Parts (b), (c), (d) rest
on in-game checks by the simulator's owner and one player with screenshots, **with no combat log** (EV-0185); the
scroll part is a ruling by analogy (see row 9).

## 1. Findings table

| # | Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|---|
| 1 | Does Elixir of the Mongoose's 2% crit raise spell crit? | **Yes by the game's data.** Spell 17538 applies `A_MOD_STAT` Agility 25 and `A_MOD_CRIT_PCT` 2. Elixir of the Owl (1250940), Whale (1250981), Sages (1250941), Grizzly (1250986) apply the identical second effect. The same aura at 2 is the Camp Chair buff (1229519), whose placing spell reads "2% increased critical strike chance **with all spells and attacks**", and it is Moonkin Aura's and Leader of the Pack's aura. The simulator parses it as physical and spell crit. Nobody has logged a caster's sheet with it, so reading his sheet once would make it MEASURED | SOURCED-GAME (aura identity), SOURCED-SIM (meaning) | SP:14708-14711 (17538); TT spells.1307229 (Camp Chair text); SP:33040-33042; `parse_effects_table.go:348`; DOC:320 | README.md:77 → "Elixir of the Mongoose (13452), 46: +25 Agility, +2% crit. Same aura as the Owl's and the Camp Chair's ('all spells and attacks' in the game's text): the crit elixir from 46, about a quarter of the Owl's price." README.md:231, 288-289: drop "still worth doing"; keep as an optional 10-second confirmation. `config/consumables.yaml:81` note: see section 6 |
| 2 | The five crit elixirs share one aura | Yes: Mongoose 13452 (req 46), Grizzly 250351, Owl 250337, Sages 250338, Whale 250348 (req 55 each), DB `groupKey` "290/0". Only one 2% counts: with two up, the second's buff tooltip reads "critically hit is increased by 0%" | SOURCED-GAME (aura), SOURCED-SIM (EV-0185: in-game read, no log) | DB ids above; EV-0185 lines 17-18 | README.md:30-31 are right; add the grade |
| 3 | Elixir of Sages 250338 vs Elixir of the Sages 13447 | 250338: req 55, +25 **Spirit**, +2% crit, 1 h (group Critical Strike). 13447: req 38, +18 Intellect and +18 Spirit, 1 h, no crit (group Intellect 29/3). For him 13447 is 18 Intellect at best (its Spirit is under Divine Spirit's 33) and it blocks Greater Intellect's 25: never drink it | SOURCED-GAME | DB 250338, 13447; SP 1250941, 17535 | README.md:284 is right |
| 4 | Real elixir groups (DB `groupKey` / `groupName`) | Intellect 29/3: Greater Intellect 25 (req 37), the Sages 13447, Elixir of Intellect 10 (req 45), Lesser Intellect 6 (25), Wisdom 3. Spirit 29/4: Greater Spirit 18 (55), Spirit 10 (45), Lesser 6, Minor 3. Spell Power 13/126: Greater Arcane 35 (47), Arcane 20 (37), Lesser Arcane 15 (25), Minor Arcane 5. Shadow Spell Power 13/32: Shadow Power 40 (40). Holy 13/2: Holy Power 40 (40). Healing 135/126: Greater Cleric's 40 (55), Cleric's 30 (45), Lesser 20 (25), Minor 10 (5). Mana Regeneration 85/0: Greater Mageblood 20 (55), Lesser 6 (25), Minor 3 (5). Health 34/0: Phalanx 400 (+500 armor), Greater Fortitude 400 (55), Fortitude 200 (45), Lesser 120 (25), Minor 27. Armor 674/1: Greater Defense 450 (43), Defense 250 (29), Lesser 150, Minor 50. Health Regeneration 161/0: Wicked Regeneration (9 health + 10 mana per 5 s, req 55), Troll's Bloods. Critical Strike 290/0: the five above. All 1 hour | SOURCED-GAME | DB `consumables[*].groupKey`; `/home/user/gaps/work/consumables/compact.txt` | README.md:30 → "One elixir per group counts (the group is the first aura of its spell) and, across groups, each stat counts once at the strongest amount. Groups: ... (list above)". Add "Wicked Regeneration is in Health Regeneration; its 10 mana per 5 s loses to any Mageblood of 10 or more by the per-stat rule" |
| 5 | Each stat counts once across elixirs | Owl + Greater Intellect = 25 Intellect, not 50. Phalanx's 500 armor beats Greater Defense's 450: the two together give 500, not 950; Phalanx and a Fortitude elixir are one group | SOURCED-SIM (ruling R-0054 on the owner's in-game statement, no log) | DOC:188-204; EV-0185 lines 20-22 | README.md:103 (Phalanx row): add "beside Greater Defense only its 500 counts" |
| 6 | Class buffs that overwrite elixirs | Only three: Arcane Intellect, Divine Spirit / Prayer of Spirit, Power Word: Fortitude / Prayer. In-game table: under Arcane Intellect + Divine Spirit, Elixir of Sages' tooltip read "Your spirit is increased by 0" and Intellect stayed 262 when Elixir of Cunning (+25 Int) was added. The stronger of buff and elixir counts; they never add | SOURCED-SIM (EV-0185: a player's in-game read with screenshots, no log; Fortitude part: owner's report, "what was read is not recorded") | EV-0185 lines 31-52; `tools/database/buffmanifest/buffs.go:14-56` | README.md:31: add "Power Word: Fortitude does the same for Stamina" |
| 7 | **The ranks matter at 53** (new) | Forever's values: Arcane Intellect rank 4 = **22** Intellect (mage 42-55), rank 5 = 31 (mage 56+). Divine Spirit rank 3 = **33** (his, from 50), rank 4 = 40 (60). Power Word: Fortitude rank 5 = **56** Stamina (his, from 48), rank 6 = 70 (60). Inner Fire rank 5 = **1,170** armor (from 50), rank 6 = 1,395. So Elixir of Greater Intellect (25) is *stronger* than a level 42-55 mage's Arcane Intellect (22). What then happens in game (elixir keeps 25, i.e. +3, or is removed) is not recorded: EV-0329 only saw Arcane Intellect remove the weaker Elixir of Intellect (+10) | SOURCED-GAME (values); the +3 outcome STILL UNKNOWN | SP:6970-6975, 12308-12310, 22646, 7943-7948, 7978-7983; EV-0329 lines 31-32 | README.md:101 → "+25 Intellect, 1 h. Nothing under a level 56+ mage's Arcane Intellect (+31). A level 42-55 mage casts rank 4 (+22), so the elixir may keep its 25: unchecked." `config/consumables.yaml:75` the same |
| 8 | Mark of the Wild with elixirs and scrolls | Stacks fully (armor 324 at rank 6 / 385 at rank 7, +14 / +16 all stats) | SOURCED-SIM (EV-0185: owner's report of the in-game check) | EV-0185 line 46; DOC:211 | none held; add to README.md section 1 |
| 9 | Scrolls: elixir or beside? | **Three different answers by case.** (a) Under the class buff of its stat: Scroll of Intellect "cannot be used while Arcane Intellect is up" (owner's in-game check, Dec 20). Spirit IV under Divine Spirit and Stamina IV under Fortitude follow the same rule in the simulator, unmeasured. (b) Beside an elixir: Juju Power removed Scroll of Strength and blocked a new one (in game, Nov 23). But the only in-game read of **Scroll of Intellect beside an Intellect elixir said they stack**; the ruling R-0054 counts them as one "all the same". So "Scroll of Intellect IV adds nothing beside Greater Intellect" is a ruling against the one observation. (c) A scroll shares its DB group only with its own ranks ("scroll 29/3"), never with an elixir. Values: Intellect IV +16 (req 50), Spirit IV +15 (45), Stamina IV +16 (50), Protection IV +240 armor (45); all 30 minutes, cast on a friendly target | (a) SOURCED-SIM (in-game, no log); (b) **STILL UNKNOWN** for Intellect scroll + Intellect elixir; values SOURCED-GAME | EV-0329 lines 29-31; EV-0185 lines 44-50, 58-65; R-0054 lines 20-27; SP:9110-9112 (12176), 12175, 12177, 12178 | README.md:106 → "Scroll of Intellect IV, 50: +16 Intellect, 30 min. Cannot be used under Arcane Intellect (wowsims in-game check). Beside an Intellect elixir: the simulator rules 'strongest only', the one in-game read said they add: unchecked." `config/consumables.yaml:44` "a scroll counts as its stat's elixir" → add "(simulator ruling; one in-game read disagrees for Intellect)" |
| 10 | Scroll of Protection IV with Inner Fire / Greater Defense | Simulator rule: adds 0 beside Greater Defense (450 > 240, same stat), stacks with Inner Fire (not one of the three overwriting buffs). No in-game read exists | STILL UNKNOWN in game (SOURCED-SIM rule only) | DOC:226-230; R-0054 | notes-2026-12-25/03-consumables.md:240 keep "UNKNOWN", add the rule |
| 11 | Elixir of Fortitude under Power Word: Fortitude | It is `A_MOD_INCREASE_HEALTH` 200 ("Maximum health is increased by 200"), not Stamina. Fortitude overwrites **Stamina** only (it bids `A_MOD_STAT` misc 2), so in the simulator the 200 health stays. The only in-game Fortitude check was against Elixir of Brute Force's Stamina. Greater Fortitude: +400, req 55. Fortitude: req 45 | SOURCED-GAME (effect), SOURCED-SIM (stacking: model, not measured) | SP:34335-34337; TT spells.1250928; `buffs.go:46-56`; EV-0185 lines 54-56 | README.md:32 → "…so Power Word: Fortitude does not cancel it in the simulator's rule (Fortitude overwrites Stamina only); untested in game". Keep check 2 |
| 12 | Elixir of Greater Defense with Inner Fire: why it works | Both are the same flat-armor aura (`A_MOD_ARMOR_NO_MODS` misc 1: 450 and 1,170 at his rank), so the aura type is not what excludes. Exclusion in Forever is a server rule, and the only class buffs found to overwrite elixirs are the three stat buffs; Inner Fire is a self buff in no elixir category. His own test agrees. Req 43, 1 h | MEASURED (his test, README.md:33) + SOURCED-GAME + SOURCED-SIM | SP:8389-8391 (11348), 7978-7980 (10951); `sim/priest/inner_fire.go:9-24` (no exclusive category) | README.md:33: add "(both are flat armor; only Intellect, Spirit and Stamina buffs overwrite elixirs)" |
| 13 | Spirit elixirs vs Divine Spirit | Whale / Sages 25, Greater Spirit 18 (not 25), Elixir of the Sages 18: all below his rank 3 (33): 0. Measured for Elixir of Sages under Divine Spirit | SOURCED-SIM (in-game read) + SOURCED-GAME (values) | EV-0185 line 37; DB 250347 | none |
| 14 | Arcane Elixir + Elixir of Shadow Power together | Both count: "spell damage of every school" (13/126) and "Shadow" (13/32) are two groups and two stats in the rule. No in-game read is recorded for this pair; guides (Wowhead's table, per notes 03) agree | SOURCED-SIM (rule) + SOURCED-WEB (notes 03, one source copied by three) | DOC:203, 217-220; DB 9155, 13454, 9264 | `config/consumables.yaml:85` is right |
| 15 | Greater Arcane Elixir | Req **47**, +35 spell damage, 1 h. `A_MOD_DAMAGE_DONE` only: **no healing** ("Magical damage dealt by spells and abilities is increased by up to 35"). Arcane 20 (37), Lesser 15 (25). Useless for Holy | SOURCED-GAME | SP 17539; TT spells.17539; DB 13454 | notes 03 line "Does it add healing? UNCHECKED" → "No (damage aura only)" |
| 16 | Weapon oils | Lesser Mana Oil 20747: req 40, 10 mana per 5 s + 20 healing. Minor Mana Oil: req 20, 5 + 10. Wizard Oil 20750: req 40, +24 damage and healing. Lesser Wizard 20746: req 30, +16. Minor Wizard: req 5, +8. All: **30 minutes** (1,800 s), **5 charges** per bottle (item effect charges = 5), 3 s cast, fit one-hand, main-hand, off-hand and two-hand weapons (mask 6430720), not held-in-off-hand items. Brilliant Mana Oil (15 + 30) and Brilliant Wizard Oil (+36, +1% spell crit) exist in the files, req 45, but their formulas need Zandalar Tribe reputation and the simulator leaves them out as "Zul'Gurub and Zandalar Tribe rewards, which phase 1 does not hold" | SOURCED-GAME; availability SOURCED-SIM | DB 20744-20750 `temporaryEnchant`; TT items.20747 `e:[[0,25120,0,5]]`, spells.25117-25123; TT items.20756/20757 (`g: Zandalar Tribe`); `tools/database/overrides.go:1170-1175` | README.md:284 "No Brilliant oil exists in the data" → "Brilliant Mana Oil and Brilliant Wizard Oil are in the game files but their formulas are Zandalar Tribe rewards, not in phase 1 (simulator)". README.md:74 grade B → SOURCED-SIM |
| 17 | Oil with a permanent weapon enchant | An oil is a temporary enchant (`E_ENCHANT_ITEM_TEMPORARY`), a slot of its own beside the permanent enchant; the simulator adds both. One temporary enchant per weapon | SOURCED-GAME (effect type), SOURCED-SIM | SP 25120; `sim/core/consumes_imbues.go:40-60` | none |
| 18 | Which oils he can make at Enchanting 225 | Recipe skill: Minor Wizard 5, Minor Mana 150, **Lesser Wizard 200**, Lesser Mana **250**, Wizard 275, Brilliant 300. His recipe list holds **Lesser Wizard Oil only** (no Minor Mana, no Minor Wizard). Lesser Wizard Oil: Vision Dust, 2 Stranglethorn Seed, Leaded Vial, Runed Golden Rod (he has the rod recipe). Lesser Mana Oil needs 250: Dream Dust, Purple Lotus, Crystal Vial, Runed Truesilver Rod | SOURCED-GAME (recipes) + MEASURED (LUA `recipes.Enchanting`, Dec 25 sync) | TT spells.25124-25130 (`k` = skill); LUA line 91098 | README.md:92 "he can make it" is right (MEASURED). Add: "Lesser Mana Oil needs Enchanting 250, Wizard Oil 275" |
| 19 | Well Fed rules | Each food's eat spell triggers a Well Fed after 10 s seated; Well Fed lasts **15 minutes** (900,000 ms) and, unlike elixirs, its row carries the death-persistent flag. There are several Well Fed spells (spell damage 1249520, healing 1249927, Spirit 1249926, Intellect 1248421, Stamina 1248406, crit 1249523). The data cannot say whether two different ones replace each other; the simulator and Wowhead's table treat all as one pick | duration SOURCED-GAME; "one at a time" SOURCED-SIM (model) + SOURCED-WEB | SP:34299 (attr 3: 0x500000); TT spells.1249516, 1249925 | README.md:34: keep, grade "one Well Fed" B |
| 20 | Teas and smoothies | They are **drinks** (category 59, mana regeneration while seated) that give a Well Fed, typed Food. Sage's Tea 249870: req 45, **611 mana per 5 s for 30 s = 3,666 mana in the game files** (the repo says 3,525: recheck), Well Fed +44 healing. Sunny Tea req 35: +33; Triage req 25: +22; Root req 15: +11; Royal +7; Peace +2. Wicked Smoothie 249876: req 45, same drink, Well Fed +20 Spirit; Spicy req 35 +15; Calcified req 25 +10; Slimy +3; Venomous +1 | SOURCED-GAME | DB 249865-249876; SP 1249925 → 1137 (`A_MOD_POWER_REGEN` 611), 1249927; TT spells.1249925 "Restores 3666 mana over 30 sec" | README.md:70 and coach-2026-12-14/priest-consumables.md:45: "3,525" → "3,666 in the game files (3,525 on the older tooltip: recheck)". notes 03 rows "Peace / Royal / Root Tea ?" and the four smoothies "?" → the values here |
| 21 | Food exact effects | Lobster Stew 13933 and Baked Salmon 13935: req 45, +28 spell damage (damage only). Spotted Yellowtail 6887 and Nightfin Soup 13931: req 35, +22 spell damage. Sagefish Delight: req 30, **+7 spell damage**; Smoked Sagefish: req 10, +4 (not mana regeneration). Bat Hachee, Pulled Raptor, Soaring Pamplona: req 45, +20 Intellect. Runn Tum Tuber Surprise: req 35, +15 Intellect. Grilled Squid, Hot Smoked Bass: req 35, +1% crit (the all-crit aura). Sweetpaw Jam 267341: req 55, Well Fed "movement speed increased by 15% while in Hyjal". Dragonbreath Chili: 10 min, 5% chance on a melee hit for about 61-69 fire damage: a melee item. Alterac Manna Biscuit 19301: req 51, binds on pickup | SOURCED-GAME | DB ids; SP 1249513, 1249516, 1249507, 1249504, 1248400, 1249522, 1294007 | notes 03 "Sagefish Delight / Smoked Sagefish ?" → "+7 / +4 spell damage"; "Soaring Pamplona UNCHECKED" → "+20 Intellect, same as Bat Hachee" |
| 22 | Food with elixirs and class buffs | Food is not an elixir, so it bids in no elixir category: Wicked Smoothie's 20 Spirit adds to Divine Spirit, Intellect food adds to Arcane Intellect | SOURCED-SIM (model: `countsWithElixirs` is false for food); no in-game read recorded | `consumable_stats.go:177-185`; R-0054 "Flasks, food and the other consumables stack" | README.md:35 grade B → SOURCED-SIM |
| 23 | +5% kill XP | The aura exists: spell 1243969 "Well Fed XP Boost", "Experience gained from kills increased by 5%". It is a **separate buff** from Well Fed; the simulator's store does not carry what applies it, and the food spells' own text ("…gain 28 Spell Damage for 15 min") does not mention it. So "every Well Fed gives it", "the teas give it" and "it lasts as long" are all unshown | size SOURCED-GAME; which foods STILL UNKNOWN | TT (extra) spells.1243969 | README.md:34 → "…A separate 'Well Fed XP Boost' buff gives +5% kill XP (game text); which foods and drinks apply it is unchecked". `config/consumables.yaml:41, 62, 82, 90`: keep, mark unchecked |
| 24 | Mageblood | Greater 250341: req 55, 20 mana per 5 s, **1 hour** (3,600,000 ms). Lesser 250340: req 25, 6. Minor 250339: req 5, 3. Mageblood Elixir 20007 (req 40, 12): in the files, left out by the simulator as a Zul'Gurub reward not in phase 1. All `A_MOD_POWER_REGEN` (flat, counts while casting). Greater Mageblood stacked with Mana Spring Totem in game (195 → 215 MP5 on the sheet) | SOURCED-GAME; totem SOURCED-SIM (in-game read) | SP:34366-34368; DB 250339-250341; `overrides.go:1172`; EV-0185 lines 39-41 | README.md "Greater Mageblood duration is an open check" → closed: 1 hour |
| 25 | Cleric's | Minor 250330: req 5, +10 healing. Lesser 250331: req 25, +20. Cleric's 250332: req 45, +30. Greater 250333: req 55, +40. All 1 h, `A_MOD_HEALING_DONE` (healing only) | SOURCED-GAME | SP:34323-34333; DB | notes 03 "Lesser / Minor Cleric's ? UNCHECKED" → values here |
| 26 | Mana and healing potions | Major Mana 13444: req 49, 1,350-2,250. Superior Mana 13443: req 41, 900-1,500. Greater Mana 6149: req 31, 700-900. Combat Mana 18841: req 41, 900-1,500, binds on pickup. **Restored Mana Potion 282013: restores 20% of maximum mana**, binds on pickup, no level requirement; Restored Healing Potion 282011: 30% health (source not in the data). Major Healing 13446: req **45**, 1,313-2,188. Superior Healing 3928: req 35, 875-1,125. Major Rejuvenation 18253: req 50, 1,440-1,760 mana and 1,800-2,200 health. Major Mender's 250949: req 55, +88 healing 30 s; Superior 250948: req 45, +62; Greater req 35 +44. Major Spellblasting 250937: req 55, +47 spell damage 30 s; Superior 250936: req 45, +33; Greater req 35 +23; plain req 25 +16; Lesser req 15 +11; Minor +7. Greater Protection Potions: req 48, absorb 1,950-3,250 | SOURCED-GAME | DB ids; SP 17531, 17530, 17534, 1312702, 1251948, 1251932 | `config/consumables.yaml:117` (mage): Major Healing `from: 55` → `45`, and line 116 `to: 54` → `44`. notes 03 "Restored / Combat Mana Potion ?" → values here |
| 27 | Potion and rune cooldowns | Potions: spell category 4, **120 s shared** (mana, healing, rejuvenation, protection, Mender's, Spellblasting). No Forever change to the timer is in the data. Rune timer: item category 1153, **120 s shared**: Dark Rune, Demonic Rune, healthstones, mage mana gems, Tea with Sugar, **Night Dragon's Breath and Whipper Root Tuber** (their items name category 1153 although their spells name 4; the item's category wins, as measured for Oil of Immolation). A potion and a rune can be used in the same 2 minutes | SOURCED-GAME + SOURCED-SIM (EV-0308 for "item category wins") | DB `categoryId` / `categoryCooldownMs`; DOC:138, 150-152 | README.md:37 grade "B for the grouping" → SOURCED-GAME. notes-2026-12-25/08-raid-prep.md:45, 174 "Which cooldown group: UNKNOWN" → "the rune timer (category 1153)" |
| 28 | Runes and Felwood plants | Dark Rune 20520 and Demonic Rune 12662: 900-1,500 mana for 600-1,000 damage to himself, **no level requirement** (Demonic binds on pickup). Night Dragon's Breath 11952: req 45, 394-456 mana and **492-570 health**, binds on pickup. Whipper Root Tuber 11951: req 45, 875-1,125 health. Tea with Sugar 15723: req 50, 1,313-2,188 health and 1,050-1,750 mana, binds on pickup | SOURCED-GAME | SP:22697-22700, 13093-13096; TT spells.27869, 15701, 15700, 19199; TT items | notes-2026-12-25/08-raid-prep.md:45, 215: "394-456 mana and health" → "394-456 mana and 492-570 health" |
| 29 | Flasks | They exist, req **50** (usable now): Distilled Wisdom 13511 +2,000 mana; Supreme Power 13512 +150 spell damage (damage only); Titans +1,200 health; Chromatic Resistance +25 all. 2 hours, "one flask at a time", "persists through death" (game text and flag). Natural flasks 274273-274276: req 55, +30 Stamina and a 2% bonus (hit, crit, dodge/parry reduction, haste) only in Mount Hyjal, Hyjal Summit, the Barrow Deeps. A flask stacks with every elixir (they share only a 3 s use cooldown) | SOURCED-GAME; stack SOURCED-SIM (rule) | DB type 2; SP:14779 (attr 3: 0x100000); TT spells.17627, 17628; DOC:236, 262-270 | README.md:75 "50" is right; notes 03 "Flask of Supreme Power ? amount not read" → "+150 spell damage, req 50" |
| 30 | Camp buffs: values | One hour each (3,600,000 ms). Fish Bowl → "Boosted Stats" 1230098: **+8% to all five stats**. Mana Well: 29 mana every 5 s. Faction Banner: +32 Spirit. First Aid Kit: +56 Stamina. Incense Candle: +25 Intellect. Enchanted Lute: +308 armor, +13 all stats, +22 all resistances. Camp Chair: +2% crit, all spells and attacks. Lodestone +90 melee attack power, Sharpening Wheel +34 Strength | SOURCED-GAME | SP:33036-33080; TT spells.1307229-1307392 | README.md:206 right |
| 31 | Camp buffs: stacking | Game text: each is "mutually exclusive with" one class buff: Fish Bowl / Blessing of Kings, Mana Well / Blessing of Wisdom, Banner / Divine Spirit, First Aid Kit / Power Word: Fortitude, Incense Candle / Arcane Intellect, Lute / Mark of the Wild, Chair / Moonkin Aura. For him: Banner 32 < his Divine Spirit 33 → 0; First Aid Kit 56 = his Fortitude 56 → 0; Incense Candle 25 > a rank 4 Arcane Intellect 22. In the simulator no camp buff overwrites an elixir, so Fish Bowl, Incense Candle and elixirs all add (model, unmeasured). The Fish Bowl's 8% multiplies the total stat, elixirs and class buffs included | exclusivity SOURCED-GAME (text); with elixirs SOURCED-SIM (model) | TT as above; `docs/spell_data/buffs-and-debuffs.md:446-454` | README.md:205-206: add "camp buffs stack with elixirs (simulator rule, unmeasured)" |
| 32 | Camp buffs in raids and battlegrounds; on death | The rows carry no death-persistent flag (elixirs do not either; flasks and Well Fed do), so a camp buff is lost on death by the flag. Nothing in the files or the simulator says whether a raid door or battleground removes it | death: SOURCED-GAME (flag reading); raid/BG: **STILL UNKNOWN** | SP:33059 attr `{0: 0x80, 8: 0x1000, 15: 0x2000}`; `spelldata/consumable.go:17-19` | README.md:212 → "…survive a raid door or battleground: unknown. They are lost on death (no death-persistent flag), like elixirs." |
| 33 | The Enchanted Lute is his to place too | His Enchanting recipes include "Enchanted Lute" (+308 armor, +13 all stats, +22 resistances; nothing under Mark of the Wild). One feature an hour: the Fish Bowl's 8% beats +13 on any stat above 163 | MEASURED (recipe known) + SOURCED-GAME | LUA line 91098; SP 1230653 | README.md:201-202 already lists it |
| 34 | Blasted Lands and alcohol | Cerebral Cortex Compound 8423: +25 Intellect; Gizzard Gum 8424: +25 Spirit; 1 hour, one of the five at a time (shared 1 h category 103), bind on pickup. Kreeg's Stout Beatdown 18284: **+25 Spirit, −5 Intellect**, 15 min, binds on pickup. Rumsey Rum Black Label 21151: +15 Stamina, 15 min. None is typed an elixir, so in the simulator they add to class buffs and elixirs; no in-game read recorded | values SOURCED-GAME; stacking SOURCED-SIM (model) | DB 8423, 8424, 18284, 21151; TT spells.22790 | notes 03 rows "UNCHECKED amount" → values; README.md:35 note the −5 Intellect |
| 35 | Elixir duration and death | Every elixir row: 3,600,000 ms. No death-persistent flag: an elixir is lost on death | SOURCED-GAME | SP rows; `consumable.go:17` | README.md:38 → grade SOURCED-GAME |
| 36 | Scroll of Imbue and familiar scrolls | Every WeaponImbue scroll is class-locked: 12 mage, 12 rogue, 7 warlock; none for priests. Cat Familiar (req 25, mage): +12 Intellect, stacks with Arcane Intellect and elixirs (combat log of a level 60 mage, Dec 17) and replaces Frog and Rat | SOURCED-GAME; familiar MEASURED by wowsims (log) | DB type 13 `classAllowlist`; EV-0329 | `config/consumables.yaml:142` (mage): "untested" → "Cat Familiar (25+, +12) stacks with Arcane Intellect (wowsims log); Frog is replaced by it" |

## 2. Wrong facts found in the repo or notes

1. README.md:284 "No Brilliant oil exists in the data." They exist (items 20748, 20749; spells 25122, 25123); the
   simulator excludes them as not in phase 1.
2. README.md:70 and coach-2026-12-14/priest-consumables.md:45: Sage's Tea "3,525 mana". The game files in the
   simulator's build say 3,666 (611 per 5 s for 30 s; the same Drink spell 1137 as Morning Glory Dew 8766). One of
   the two is stale: tooltip wanted.
3. notes-2026-12-25/08-raid-prep.md:45 and :215: Night Dragon's Breath "394-456 mana and health". Health is 492-570.
   Same file :45 and :174: its cooldown group is the rune timer, not unknown.
4. `config/consumables.yaml:117`: Major Healing Potion `from: 55` on the mage kit. Required level is 45 (the priest kit
   has it right).
5. README.md:101 and `config/consumables.yaml:75`: Greater Intellect "nothing under a mage's buff / Arcane Intellect".
   True only for rank 5 (+31, a mage of 56 or more). Rank 4 is +22, below the elixir's 25.
6. notes 03 section 1 rule 7 ("Wicked Regeneration is in the Mana Regeneration group"): in the files its group is
   Health Regeneration (first aura); it loses its mana to a Mageblood by the per-stat rule, not by group. Same outcome.
7. notes 03 2c header and `config/consumables.yaml:41`: "every cooked food +5% kill XP" is held as fact; the data
   shows only that a separate 5% buff exists.
8. `config/consumables.yaml:70` "The best mana oil there is": the best obtainable in phase 1; Brilliant Mana Oil
   (15 + 30) is in the files.
9. `config/shopping.yaml:66` (and its comment at 52-53): the Whale is bought "for its 2% crit only" at about 1g 16s;
   the Mongoose carries the same aura (row 1) at about 30s (prices: notes 03, house 114, Dec 25).
10. README.md:32 grades Elixir of Fortitude's stacking "C"; README.md:35 and :37 grade B what the data now shows.

## 3. Changes to advice

1. **Crit elixir = Elixir of the Mongoose from level 46**, not Owl / Whale / Sages: same 2% all-crit aura, about 30s
   against about 1g 16s (prices from notes 03). SOURCED-GAME. In a raid under a mage's rank 5 Arcane Intellect and
   his Divine Spirit the others' second stat is 0 anyway. Without a mage, Owl (25 Int + crit in one bottle) equals
   Mongoose + Greater Intellect.
2. **He can drink a flask now** (req 50): Distilled Wisdom +2,000 mana for 2 h, survives death. Only a price question
   (about 15g, notes 03). SOURCED-GAME.
3. **At 53 without a 56+ mage, Elixir of Greater Intellect is not wasted**: a level 53 mage's Arcane Intellect is
   +22, the elixir +25. Whether he then keeps +3 or loses the elixir is unknown; alone (no mage) it is the full 25.
4. **Elixir of Fortitude (+200) and from 55 Greater Fortitude (+400) are health, not Stamina**: by the rule they add
   under his Fortitude. Cheap survival for raids; one in-game look settles it (check 2).
5. **Lesser Mana Oil cannot be made at 225** (needs 250). Lesser Wizard Oil can (he knows it, needs 200). Wizard Oil
   needs 275. SOURCED-GAME + MEASURED.
6. **Night Dragon's Breath and Whipper Root are rune-timer items**: free mana (394-456) on the Dark Rune's timer while
   leveling, not competing with a mana potion. SOURCED-GAME.
7. **Greater Arcane Elixir, Flask of Supreme Power, spell damage food: nothing for healing** (damage auras). SOURCED-GAME.
8. **Kreeg's Stout Beatdown costs 5 Intellect** for its 25 Spirit. SOURCED-GAME.
9. **Do not buy Scroll of Spirit IV or Stamina IV ever; Intellect IV only with no mage and no Intellect elixir**
   (it cannot be used under Arcane Intellect). SOURCED-SIM.
10. **Phalanx is not "both"**: beside Greater Defense only its 500 armor counts and it replaces a Fortitude elixir.
    Greater Fortitude (400) + Greater Defense (450) gives 400 health + 450 armor for less. SOURCED-SIM rule.
11. Camp: his Divine Spirit (33) and Fortitude (56) zero the Banner (32) and First Aid Kit (56); the Fish Bowl's 8%
    is the one camp buff that always adds for him. SOURCED-GAME.

## The "what stacks" tables

Assumes his own Divine Spirit, Power Word: Fortitude and Inner Fire. Grades: G = SOURCED-GAME (the number),
S = SOURCED-SIM (that it stacks, by the rule), M = MEASURED. "With a mage" means Arcane Intellect rank 5 (+31).

**Holy (dungeons at 53 and 55, raids at 60)**

| Slot | 53 | 55 | 60 raid | Grade |
|---|---|---|---|---|
| Food (Well Fed, 15 min) | Sage's Tea +44 healing | same | same | G |
| Weapon oil (30 min, 5 charges) | Lesser Mana Oil 10 mp5 + 20 healing | same | same (Brilliant not in phase 1) | G; availability S |
| Elixir, healing | Cleric's +30 | Greater Cleric's +40 | Greater Cleric's +40 | G, S |
| Elixir, mana regeneration | Lesser Mageblood 6 mp5 | Greater Mageblood 20 mp5 | Greater Mageblood 20 mp5 | G, S |
| Elixir, crit | Mongoose 2% | Mongoose 2% | Mongoose 2% | G, S |
| Elixir, Intellect | Greater Intellect +25 (no 56+ mage) | same | 0 with a mage; +25 without | G; under rank 4 unknown |
| Elixir, armor | Greater Defense +450 | same | same | G, M (with Inner Fire) |
| Elixir, health | Fortitude +200 | Greater Fortitude +400 | Greater Fortitude +400 | G; under Fortitude S, untested |
| Flask (2 h, survives death) | Distilled Wisdom +2,000 mana | same | same | G, S |
| Camp (1 h, lost on death) | Fish Bowl +8% all stats | same | same if it survives the raid door: unknown | G; raid unknown |
| Alcohol (15 min) | Kreeg's +25 Spirit, −5 Int (if farmed) | same | same | G, S |
| Blasted Lands (1 h, one) | Gizzard Gum +25 Spirit or Cerebral Cortex +25 Int | same | same | G, S |
| Potion (2 min) | Major Mana 1,350-2,250 | same | same | G |
| Rune timer (2 min) | Dark / Demonic Rune 900-1,500; Night Dragon's Breath 394-456 | same | same | G |
| Never | Spirit elixirs, Elixir of the Sages, Spirit / Stamina scrolls, Arcane elixirs, Mender's potions | | | S |
| **Sum of the always-on lines** | **+94 healing, 16 mp5, 2% crit** | **+104 healing, 30 mp5, 2% crit** | **+104 healing, 30 mp5, 2% crit** | arithmetic on G values |

**Shadow (questing at 53 and 55; raid damage at 60)**

| Slot | 53 | 55 | 60 | Grade |
|---|---|---|---|---|
| Food | Lobster Stew +28 spell damage | same | same | G |
| Weapon oil | Wizard Oil +24 (Lesser Wizard +16 is the one he can make) | same | same | G; M (recipe) |
| Elixir, spell power | Greater Arcane +35 | same | same | G, S |
| Elixir, Shadow | Shadow Power +40 Shadow | same | same | G, S (pair unmeasured) |
| Elixir, crit | Mongoose 2% | same | same | G, S |
| Elixir, Intellect | Greater Intellect +25 | same | 0 with a mage | G |
| Elixir, mana | Lesser Mageblood 6 | Greater Mageblood 20 | same | G, S |
| Elixir, armor / health | Greater Defense +450; Fortitude +200 | Greater Defense; Greater Fortitude +400 | same | G; M / S |
| Flask | Supreme Power +150 spell damage | same | same | G, S |
| Camp | Fish Bowl +8% all stats | same | same | G |
| Potion | Superior Spellblasting +33 for 30 s, or a mana potion | Major Spellblasting +47 | same | G |
| **Sum, no flask** | **+127 Shadow damage, 2% crit** | same | same | arithmetic on G values |

## 4. In-game checks only he can do (under a minute each)

1. **Fortitude elixir**: with Power Word: Fortitude on, note max health, drink Elixir of Fortitude, read max health:
   +200 or 0.
2. **Well Fed XP**: sit 10 s with a Sage's Tea, then hover the buff bar: is there a second buff "Well Fed XP Boost",
   and what time is on it? Repeat once with a Lobster Stew.
3. **Two Well Feds**: eat a Lobster Stew (10 s), then drink a Sage's Tea (10 s): one Well Fed buff or two?
4. **Scroll + elixir**: with Elixir of Greater Intellect up and no Arcane Intellect, use a Scroll of Intellect (he bought
   rank III earlier, per the auction log; any rank will do): does Intellect rise by 12, or does a buff vanish?
5. **Elixir over a weak Arcane Intellect**: next time a mage below 56 buffs him (tooltip "Intellect by 22"), drink
   Elixir of Greater Intellect and read its buff tooltip: 25, 3 or 0.
6. **Camp buff at a door**: with "Boosted Stats" up, walk into a dungeon, then (at 60) a raid and a battleground: is it
   still on the bar? Also note it after a death.
7. **Mongoose** (optional, settles row 1 as MEASURED): spell crit on the sheet before and after one bottle.
8. **Scroll of Protection** (optional): with Inner Fire and Greater Defense up, use one: armor +240 or 0.

## 5. TOOLTIPS WANTED (Wowhead Forever; blocked from this session)

- item 249870 (Sage's Tea) or spell 1249925: mana restored (3,525 or 3,666) and whether the text mentions experience.
- spell 1243969 (Well Fed XP Boost): duration, and Wowhead's "applied by" list if shown.
- item 13933 (Lobster Stew): whether the item tooltip mentions the 5% experience.
- item 282013 (Restored Mana Potion) and 282011: source and any level line.
- items 20748 / 20757 (Brilliant Mana Oil and its formula): whether Wowhead marks them available.
- item 20007 (Mageblood Elixir): whether it is obtainable now.
- spell 1230098 (Boosted Stats): any "removed on entering" note.

## 6. Config and code corrections in /home/user/wowgold (describe only)

| File, line | Field | Old | New | Grade |
|---|---|---|---|---|
| config/consumables.yaml:81 | Elixir of the Mongoose note, tier | "Test: read spell crit before and after…", tier 3 | "Both specs. +2% crit to spells and attacks for an hour (the Owl's aura), about 31s. The crit elixir from 46"; tier 2 for Holy runs | SOURCED-GAME |
| config/consumables.yaml:50-51 | comment | "one bottle to test on his character sheet" | "same aura as the Owl and the Camp Chair ('all spells and attacks'): settled from the game data" | SOURCED-GAME |
| config/consumables.yaml:75 | Greater Intellect note | "Nothing under Arcane Intellect; no other Int elixir or scroll adds" | "Nothing under a level 56+ mage's Arcane Intellect (+31); a lower mage's is +22. No other Int elixir adds" | SOURCED-GAME |
| config/consumables.yaml:70 | Lesser Mana Oil note | "The best mana oil there is" | "The best mana oil in phase 1" | SOURCED-SIM |
| config/consumables.yaml:92 | Elixir of Fortitude note | "(not tested under Fortitude)" | "It is health, not Stamina: Fortitude overwrites Stamina only (simulator rule; untested in game)" | SOURCED-SIM |
| config/consumables.yaml:41, 62, 82, 90 | "+5% kill XP" | stated as fact | add "(a separate 5% buff exists in the game text; which foods give it is unchecked)" in the comment at 41 | SOURCED-GAME / unknown |
| config/consumables.yaml:44 | comment | "a scroll counts as its stat's elixir" | add "(simulator ruling; cannot be used under Arcane Intellect)" | SOURCED-SIM |
| config/consumables.yaml:116-117 | mage healing potions | Superior `to: 54`, Major `from: 55` | `to: 44`, `from: 45` | SOURCED-GAME |
| config/consumables.yaml:142 | Frog Familiar | 16-24, "untested" | keep to 24; add a line "Scroll of Cat Familiar, from 25: +12 Intellect, stacks with Arcane Intellect" | SOURCED-GAME + wowsims log |
| config/consumables.yaml (new, optional) | Flask of Distilled Wisdom | absent from the leveling kit | tier 4 line `from: 50`: "+2,000 mana for 2 h, survives death; usable from 50" | SOURCED-GAME |
| config/shopping.yaml:66 | crit elixir | Elixir of the Whale, qty 2 | Elixir of the Mongoose, qty 2, note "its 2% crit is the Whale's aura" | SOURCED-GAME |
| config/shopping.yaml:52-53 | comment | "In: Elixir of the Whale, for its 2% crit only" | add "Dec 25: Mongoose carries the same aura" | SOURCED-GAME |
| config/shopping.yaml:79 | Brilliant Mana Oil watch | no note | note "in the files; formula is a Zandalar Tribe reward, not in phase 1 (simulator)" | SOURCED-SIM |
| config/shopping.yaml:81 | Soaring Pamplona watch | watched | remove: +20 Intellect, the same Well Fed as Bat Hachee and Pulled Raptor, which are listed | SOURCED-GAME |
| config/shopping.yaml:65 | Greater Cleric's | group extra | no change to data; +40 healing an hour is the same size as the tea's +44: consider core | arithmetic |
| research/priest/README.md | lines 30-38, 70, 74, 77, 101, 106, 212, 231-233, 284, 288-289 | as in section 1 | as in section 1 | per row |

Nothing in `src/wowgold` was found to encode a wrong consumable value; the numbers live in the two YAML files and the README.
