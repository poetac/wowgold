# shadow-gear: Shadow gear 53-60, wands, one-set question, spell hit, PvP item facts (Dec 25, 2026)

Sources used, all local. `db` = `/home/user/sim/assets/database/db.json` (sim commit f93a490, Dec 25 2026), keyed by
item id; stat indexes from `/home/user/sim/proto/common.proto:219-278` (4 = healing, 5 = spell damage all schools,
11 = Shadow damage, 12 = Spell Piercing, 17 = hit rating, 18 = crit rating). `tt` = `tooltips.json`. His data =
`/home/user/datastore/ledger/inventory.json` (gear read 2026-12-25 23:12 UTC) and `wowgold quests --json`.
No web call was used. Scripts: `/home/user/gaps/work/shadow-gear/` (`q.py` item lookup, `an.py`/`an2.py`/`an3.py`
per-slot ranking, `sets.py` set totals, `tn.py`/`tt.py` tooltips).

**Cross-check that the db is Forever's tooltips, not Classic's (MEASURED):** his addon read the "healing up to N" line
off 13 worn items and all 13 equal the db's healing stat (Circlet 21, Eye of Mordresh 20, Rotgrip 13, Vest 18, Gloves
18, Bloodmaster's 9, Crimson Light 18, Jewel 8, Cloak 12, Dirk 116, Channeler boots 6, Channeler scepter 5, Elder rod
3). The three suffix values also fix the rounding rule: allocation x rand-prop points / 10000, rounded to nearest.

How the db writes the three kinds of line (SOURCED-GAME, 2,272 items counted): "damage and healing N" = healing N +
spell damage N (1,481 items); "healing N" items carry healing N + spell damage about N/3 (rounded; 705 items, ratio
0.29-0.38); 77 items are healing only; school lines (Shadow 11) give nothing to healing or to other schools.

---

## 1. Findings table

| # | Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|---|
| 1 | The "one third" rule: where it comes from, does it reach Shadow | Healing items carry a real second stat, spell damage of all schools, at a third of the healing. It is generic spell damage, so Shadow spells get it in full (a Shadow spell adds stat 5 + stat 11). For caster weapons and "of Healing" greens the third is exact: weapons 37,600 healing allocation and healing/3 as damage; suffix 22,000 healing / 7,333 damage | SOURCED-GAME (item stats) + SOURCED-SIM (reading of game files, EV-0112 named) | `sim/core/unit.go:271`, `sim/core/spell_result.go:293-310` (school bonus), `tools/database/dbc/item.go:255-283`, db `randomSuffixes` 12735 | 06-shadow-gear.md:136-140 ("ratio in those three examples is about one third ... Not read on a Wowhead tooltip") → "Checked in the game data: 705 healing items carry spell damage at one third of their healing, and it counts for every school, Shadow included." |
| 2 | What his worn set gives Shadow | **187 spell damage, 0 Shadow-only, 304 healing** (172 / 289 without his three Mystic Thick Armor Kits, +5 / +5 each on chest, legs, hands). Int 118, Spi 99, Sta 50, 7 hit rating, 7 crit rating, 3 Spell Piercing, 2 mp5 from gear | MEASURED gear list + SOURCED-GAME stats | inventory.json `chars.Edgarr.gear` (23:12 UTC); db ids 10041, 10769, 17732, 10021, 16696, 13008, 9936+suffix 12747, 16697, 10019, 275043, 274295, 270225, 19120, 19121, 17710, 15984+12747, 15281+12746; enchant 8489 | 06-shadow-gear.md:155-157 ("roughly 107 spell damage in Shadow if the one-third rule holds") → "His worn set is 187 spell damage in Shadow (172 before armor kits): ten pieces are 'damage and healing', five are healing pieces at a third." |
| 3 | "One set serves both specs": item by item | Damage and healing (full to both): Dreamweave Circlet 21, Rotgrip Mantle 13, Dreamweave Vest 18, Dreamweave Gloves 18, Bloodmaster's Ring 9, Jewel of the Guard Captain 8, Deep Woodlands Cloak 12, boots "of the Channeler" 6, scepter "of the Channeler" 5, rod "of the Elder" 3 = 113 (+15 kits). Healing pieces (a third to Shadow): Charstone Dirk 116 / 38, Glowing Eye of Mordresh 20 / 7, Band of Crimson Light 18 / 6, Devout Belt 11 / 4, Devout Bracers 11 / 4 = 176 / 59. No spell power: Dalewind Trousers, Rune of the Guard Captain. So 58% of his healing sits on five healing pieces, the Dirk alone 38% | SOURCED-GAME, ids as row 2 | db | README.md:120 ("Most of it is 'damage and healing'") → "Ten of his pieces are 'damage and healing' (113 + 15 from kits); five are healing pieces (176 healing, 59 damage), the Dirk alone 116 / 38." |
| 4 | Addon reads 29 healing on Devout Belt and Bracers | The item is 11 / 4. 29 = 11 + the 18 of the inactive 3-piece line. Enchant 907 on the bracers is Greater Spirit (+7 Spi), not healing. The set: 2 = +8 all resistances, 3 = +18 damage and healing, 4 = absorb proc, 5 = 5% for 200 mana, 6 = 8 mp5 | SOURCED-GAME | tt `sets.182`, spells 18679, 9346; db enchants effectId 907 | 06-shadow-gear.md:157-159 ("ledger reads 29 healing on his Devout Bracers (enchant id 907) ... worth about 4-10 damage") → "Devout Bracers are 11 healing / 4 damage; the addon's 29 adds the inactive set line; enchant 907 is +7 Spirit." config/gear.yaml:52 ("3 Devout pieces: +18 healing") → "+18 damage and healing" |
| 5 | Stats of every named Shadow item | See section 1a. All were "unchecked" in note 06 | SOURCED-GAME | db by id | 06-shadow-gear.md:55-78 "unchecked" cells → the stats in 1a |
| 6 | Wands 53-60: dps, speed, school | Section 1b (39 wands). Torch of Austen: 55-104 Fire, 1.4 s, 56.8 on the tooltip (57.07 unrounded), +10 Fire resistance, bind on equip, 3.39g on Dec 24. Glowstar Rod: 52-98 Arcane, 1.5 s, 50.0 | SOURCED-GAME | db 13004, 15281 | 06-shadow-gear.md:99 ("DPS not checked for any wand") → table 1b |
| 7 | What changes wand damage | No spell power and no attack power: Shoot is weapon damage only (effect `E_WEAPON_DAMAGE_NOSCHOOL`, no coefficient). The shot takes the wand's school. Crit = his spell crit, x1.5. First shot 0.5 s after starting; moving ends it. Wand Specialization +13% / +25% (not physical wands). Vampiric Embrace never heals off a wand (measured 0 of 304 Shadow-wand shots) | SOURCED-SIM (reading) ; VE row is a measured log | `sim/common/shared/wand_shoot.go:12-34`, `sim/core/wand.go:21`, `sim/core/spelldata/spells_auto_gen.go:2534-2536`, `sim/priest/talents_discipline.go:85-98`, EV-0242 | README.md:155 ("Guides say spell power adds nothing to wand damage (B)") → "Spell power adds nothing to wand damage (simulator's reading of the game's Shoot spell: weapon damage only)." 02-shadow-guides.md:229, 04:205 (single-source 0.5 s) → "0.5 s wind-up: simulator constant `wandWindup`" |
| 8 | Does wand school matter (Darkness, Shadowform, Shadow Weaving) | In the game files all three are school-wide Shadow effects, not limited to priest spells: Darkness = damage done +2% a rank on school mask 32; Shadowform = +10% on mask 32; Shadow Weaving's debuff = +3% a stack Shadow damage taken from him on mask 32. The sim applies them to anything of that school, so a **Shadow wand's shots get x1.21 in Shadowform with Darkness 5/5, and up to x1.39 at five Weaving stacks**; an Arcane or Fire wand gets x1.00. Shadowform's crit bonus and Shadow Focus are limited to priest spells by class flags and do not reach the wand. **Not measured in a log**: a reading | SOURCED-GAME (effect rows) + SOURCED-SIM | `spells_auto_gen.go:12742` (Darkness, `A_MOD_DAMAGE_PERCENT_DONE` Misc 32), `:12968` (Shadowform), `:12738` (Weaving, `A_MOD_SCHOOL_MASK_DAMAGE_FROM_CASTER` Misc 32), `:12746` (Shadow Focus class flags); `sim/core/spelldata/parse_effects_table.go:166-180` | 06-shadow-gear.md:258-259 ("gains from Shadow talents/Shadowform only if Forever applies them to wands (UNKNOWN)") → "Game data: Darkness, Shadowform and Shadow Weaving are Shadow-school-wide, so a Shadow wand gets x1.21 (x1.39 at 5 stacks); unmeasured, check 2." |
| 9 | His Shadow spec has Wand Specialization? | **No.** Group 2 (active): Discipline 14 = Inner Focus 1, Meditation 3, Mental Strength 5, Twin Disciplines 5; Shadow 32 incl. Shadow Focus 5, Darkness 5, Shadow Weaving 3, Blackout 1, Improved Mind Flay 2. The model's `wand_spec=1.25` is wrong for him: his wand is 50.0 dps, not 62.5 | MEASURED | `wowgold quests --json` `talents.specs[1]`, sync of Dec 25 | 04-shadow-leveling-math.md:60, 300, 308 ("Glowstar Rod 50.0 x 1.25 Wand Specialization", "wand 62.5 dps after talent") → "50.0 dps: his Shadow spec has no Wand Specialization (synced talents)." |
| 10 | Spell miss table | 4% equal level, +1% a level: 5% at +1, 6% at +2, **17% at +3 and above (capped: +4 is also 17%)**; 3 / 2 / 1 / 0% at -1 / -2 / -3 / -4. **No 1% floor in Forever.** Measured in logs for +1 (4.8-5.1% on 8 NPCs), +2 (5.9-6.1% on 11) and +3 (16.8-17.0% on 17 bosses); equal level and below are the formula | SOURCED-SIM; +1/+2/+3 are measured logs | `sim/core/target.go:551-564`, `sim/core/spell_result.go:336-345`, `docs/evidence/EV-0301...md:67-78` | 02-shadow-guides.md:139-148: "-3 or lower 1% (floor)" → "-3: 1%, -4 and lower: 0% (no floor)"; "+4 28%" → "+4: 17% (the level difference is capped at 3)". README.md:41 grade B → "sim table, measured at +1, +2, +3 (EV-0301)" |
| 11 | Shadow Focus per rank; is 5/5 capping anything | 1% a rank on his Shadow spells (flat modifier on miss chance, by class flags). At 5/5 his Shadow spells miss **0% on equal level and +1, 1% on +2, 12% on +3**. Against equal-level mobs four points already reach 0%, so one point is spare there; against +1 all five are used. The wand does not get it: wands roll the ranged weapon table, 5% miss at equal level, 5.5% +1, 6% +2, 8% +3 with wand skill at its cap | SOURCED-GAME (tooltip ranks, effect row) + SOURCED-SIM | tt spells 15260 `x`; `spells_auto_gen.go:12746`; `sim/core/target.go:579-600`; `sim/core/spell_outcome.go:70-79` | 02-shadow-guides.md:152 ("with Shadow Focus 4-5 points, mobs up to your level +1 never resist; +2 mobs miss 1-2%") → "With his 5/5: 0% on equal and +1, 1% on +2, 12% on +3." |
| 12 | Hit on gear, and the "merged" hit stat | One hit rating feeds melee, ranged and spell hit alike: 10 rating = 1% hit, 14 crit rating = 1% crit (constants; EV-0074 uses 10 = 1% for a level-30 hunter, so not level-scaled). Forever gear at 53-60 does carry it: Ban'thok Sash 10 (1%), Compound Gloves 10 (bind on equip), Robes of Dark Summons 18, Staff of Sorrow 15, Chief Architect's Monocle 10, Ring of Demonic Guile 10, Nacreous Shell Necklace 10, Star of Mystaria 13, Mastersmith's Hammer 10; his Rune of the Guard Captain has 7 (0.7%). For questing it buys only the last 1% on +2 mobs | SOURCED-SIM + SOURCED-GAME | `sim/core/base_stats_auto_gen.go:17-18`, `sim/core/unit.go:829-848`, proto comment `common.proto:247-251`; db ids 11662, 287018, 280057, 280082, 11839, 18314, 22403, 12103, 18048, 19120 | 06-shadow-gear.md:128-130 ("Pre-launch article; not re-checked"), :366 ("whether hit/crit merging shipped") → "Shipped: one rating, three percents (sim rating table); 10 = 1% hit, 14 = 1% crit." 06:231 Timesaver "Hit (17%)" → "17% is the miss on a +3 boss, so 12% from gear after Shadow Focus" |
| 13 | Spell penetration | The stat is Spell Piercing (stat 12). Resist share = R / (R + 8 x his level + 19) (fit to logs, levels 20-50). Piercing beyond a mob's resistance pays out as bonus damage only once the excess share reaches 1% (5 points at 53); his 3 (Band of Crimson Light) gives no bonus damage. On binary spells each excess point takes 1/6% off the miss (measured in raids), which Shadow Focus already covers. Mobs resist no extra for being higher level | SOURCED-SIM (EV-0091 and EV-0301 are measured logs) | `sim/core/spell_resistances.go:73-139`, EV-0091, EV-0301 | 02-shadow-guides.md:168 ("Spell Pierce 1 point = +0.185% damage at 60 vs 0 resistance, still being researched") → "Below 5 points at 53 (6 at 60) excess piercing does nothing for non-binary spells; -1/6% miss a point on binary ones (EV-0301)." |
| 14 | Shadow resistance of common 53-60 mobs | **STILL UNKNOWN.** The db's `npcs` list holds id, name and zone only; the sim's encounter targets are raid bosses. EV-0301's dungeon and raid mobs "resist none of the schools counted" | STILL UNKNOWN | db `npcs`, `encounters`; EV-0301:76 | check 6 |
| 15 | Which Blood of Morphaz reward | The quest is **in his log** (8257, Sunken Temple, priest version). Priest rewards in the db: Woestave (wand, Shadow 68-127, 1.9 s, 51.3 dps, +11 Shadow damage, 3 Sta), Blessed Prayer Beads (trinket: healing 11 / damage 4, 7 Shadow resistance, use: heal 583-713, 5 min cooldown, usable while silenced), Circle of Hope (ring: +21 Holy damage, 6 Shadow resistance). Whether he picks one or gets all: not in the db | MEASURED (quest log) + SOURCED-GAME | quests.json `questlog` id 8257; db 20082, 19990, 20006; tt spell 24354 | 06-shadow-gear.md:104-105 (Woestave "unchecked") → the stats here |
| 16 | Conviction pieces: crafted or raid? | Both, different items. Crafted, bind on equip, Tailoring 300: Mantle 273922, Treads 273923, Pants 273920 (item level 60). Raid, bind on pickup, set "Raiments of Conviction": Mantle 280923, Treads 280921, Pants 280922, Crown 280924, Garb 280919 | SOURCED-GAME | db ids; tt `sets.2105` | 06-shadow-gear.md:252-254, :345 ("Whether the crafted and token items are the same id: unresolved") → "Different ids: 27392x crafted and tradeable, 28092x raid drops." |
| 17 | Other contradictions in note 06 | Ban'thok Sash: Ok'thor the Breaker. Book of the Dead: Balnazzar. Ironbark Staff: 20069 is the Alliance item, 20220 the Horde one (both Exalted). Black Slippers: Tailoring 140. Gloves - Shadow Power: phase 2 in the db, not in phase 1 | SOURCED-GAME (drop names come from the db's AtlasLoot/Questie inputs: weaker than stats) | db 11662, 13353, 20069, 20220, 254007 (tt spell recipe `k`), enchant 2614 | 06-shadow-gear.md:339-344 rows → these answers |
| 18 | Netherpearl / Black recipe quantities | Two Forever sources disagree. Game-file tooltip in the sim: Netherpearl Cuffs = 10 Bolt of Mageweave, 3 Heavy Silken Thread, 4 Magenta Dye, 2 Cerulean Dye, 6 Black Pearl (no essence); Black Handwraps 6 bolts, 2 pearls. Blizzard's recipe table in our datastore: 18 bolts, 6 Magenta, 4 Cerulean, 10 pearls, 4 Greater Nether Essence; Handwraps 12 bolts, 4 pearls | STILL UNKNOWN which is live | tt spells 1257459, and the Black set recipe spells; `datastore/static/recipes.jsonl:1627,1653` | 06-shadow-gear.md:346 stays open; check 4 |
| 19 | Sheet spell power against gear | Shadow spec sheet read 325 (15:38 UTC) and 295 (22:12 UTC), all six schools equal, healing 400 and 384. Gear accounts for 187 / 304. The other 108-138 damage and 80-96 healing were buffs or something not on gear; the addon does not sync auras, so it cannot be split | MEASURED (sheet) vs SOURCED-GAME (gear); the gap is STILL UNKNOWN | `git show 85e0e9e5:ledger/inventory.json`, `468a1e2b:...` on the data branch (`chars.Edgarr.stats`) | PR 194 `shadow_model.py:94` `spell_power=325.0 # as worn and buffed` → keep, and add "gear alone is 187 (db)"; check 1 |
| 20 | PvP item rows (note 18, sections 2b-2e) | All 56 item rows match the db stat for stat. Set bonuses match: Champion's Investiture 2 = +44 healing / +15 damage, 4 = Psychic Scream +1 s, 6 = +20 Sta; Champion's Raiment 2 = +23 damage and healing; Warlord's sets 2 = +20 Sta, 3 = Scream, 6 = the spell power. Handwraps 272619: Flash Heal pushback effect; Satin Gloves 272569: Mind Blast pushback. Insignia of the Horde 18851: 5 min cooldown. All Premier pieces require level 55 (weapons 60) and bind on pickup | SOURCED-GAME | db ids in note 18:113-158; tt `sets.2072, 549, 2073, 390`; spells 467550, 14047, 23044, 14467 | none: rows stand; grade "B-sim" → "game data" |
| 21 | PvP reputation standings (note 18, 2e) | The standings in the note are each **one step too high**, and four "unknown" cells are known. Item's own requirement in the game files: Defiler's Talisman **Friendly**; Defiler's Cloth Girdle **Honored**; Defiler's Cloth Boots **Revered**; Mindfang and Ironbark Staff **Exalted**; Darkspear Voodoo Seal and Relentless Raider's Seal **Friendly**; Darkspear Signet, Warding Pendant, Raider's Cloak **Honored**; Darkspear Insurgent's Spellblade **Revered**; Raider Handwraps and Darkspear Shoulderpads **Exalted**. Warsong and Frostwolf items carry no reputation requirement on the item in the db (a vendor gate is still possible) | SOURCED-GAME (`ItemSparse.MinReputation`, mapped 4 = Friendly ... 7 = Exalted) | db `sources[].rep.repLevel`; `tools/database/dbc/maps.go:334-343`; `proto/ui.proto:179-189` | 18-pvp.md:177-185 Standing column → the values here |
| 22 | Priest PvP spell facts in note 18, 3b | Confirmed: Soul Warding (Shield cooldown -4 s, the whole 4 s; -60% mana); Renewed Hope (+10% crit on Weakened Soul targets, -5 s Weakened Soul); Penance 12 s cooldown, three pulses in 2 s; Devouring Plague 24 s cooldown, heals him; Shadow Word: Death backlash 30% of max health if the target lives; Fear Ward 3 min cooldown, 3 min duration; Silence 5 s (and a 3 s interrupt), 45 s cooldown; Psychic Scream 30 s, Improved -2 / -4 s (26 s); Vampiric Embrace heals the party for 10% of Shadow damage, himself double. **Blackout is 2% a rank: his 1/5 is a 2% stun chance, not 10%.** Will of the Forsaken and Cannibalize are not in the sim's data | SOURCED-GAME | tt spells 402834, 425303, 1316995, 19280, 1309636, 6346, 15487, 15392, 15286, 15326; `spells_auto_gen.go:12974, 7841, 7877` | 18-pvp.md:249 ("Blackout (10% chance of a 3 s stun)") → "Blackout 2% a rank (10% at 5/5; he has 1/5 = 2%)" |
| 23 | config/gear.yaml | 58 of 75 rows match the db on healing, required level, binding and listed stats; no healing number is wrong. Misses are unlisted secondary stats and three "where" lines (section 6) | SOURCED-GAME | script in work folder | section 6 |

### 1a. The named items (all SOURCED-GAME, db by id; "d+h" = damage and healing)
| Item (id) | Slot | Req / ilvl | Bind | Stats | Source |
|---|---|---|---|---|---|
| Umbral Crystal 13029 | off hand | 38 / 43 | equip | +17 Shadow, 5 Sta | world drop; 4.00g Dec 24 |
| Robe of Winter Night 14136 | chest | 52 / 57 | equip | +40 Shadow, +40 Frost, 12 Int | Tailoring 245; 40.95g |
| Felcloth Pants 14107 / Hood 14111 / Boots 14108 | legs / head / feet | 50 / 53 / 52 | equip | +26 Shadow 12 Int / +30 Shadow 10 Int / **+17 Fire** 12 Spi (no Shadow) | Tailoring 230 / 245 / 240 |
| Felcloth Robe 14106 / Shoulders 14112 / Gloves 18407 | chest / shoulder / hands | 56 / 57 / 57 | equip | +36 Shadow 7 Sta / +26 Shadow 5 Spi / +33 Shadow 9 Sta | Tailoring |
| Shadoweave Pants 10002, Robe 10004, Gloves 10023, Mask 10025, Shoulders 10028, Boots 10031 | | 37-44 | equip | +21 Sh 6 Sta; +21 Sh 7 Spi; +17 Sh 5 Int; +24 Sh 10 Int; +17 Sh 7 Sta; +14 Sh 10 Spi | Tailoring |
| Dreamweave Gloves 10019, Vest 10021, Circlet 10041 | | 40, 40, 45 | equip | 18 d+h 4 Int 7 Spi; 18 d+h 9 Int 14 Spi; 21 d+h 10 Int 12 Spi | Tailoring |
| Rotgrip Mantle 17732 | shoulder | 48 / 53 | pickup | 13 d+h, 18 Int | Rotgrip, Maraudon |
| Kentic Amice 11624 | shoulder | 47 / 52 | pickup | 14 d+h, 13 Int, 6 Spi, 6 Sta | High Interrogator Gerstahn, BRD |
| Burial Shawl 18681 | shoulder | 56 / 61 | pickup | 20 d+h, 16 Int, 4 Sta | six Scholomance bosses |
| Ban'thok Sash 11662 | waist | 49 / 54 | pickup | 12 d+h, 10 Int, 10 Sta, 10 hit rating (1%) | Ok'thor the Breaker, BRD |
| Robes of the Lich 10762 | chest | 38 / 43 | pickup | +14 Shadow, +14 Frost, 20 Sta | Amnennar, Razorfen Downs |
| Netherpearl Cuffs 254067 / Shoulders 254055 | wrist / shoulder | 45 / 42 | pickup | +13 Sh 7 Sta 7 Int 5 Spi / +17 Sh 8 Sta 8 Int 6 Spi | his Tailoring 205 / 195 |
| Black Waistcord 254087, Gloves 254101, Sandals 254113 | | 47, 50, 50 | pickup | +19 Sh 12 Sta 9 Int; +19 Sh 9 Sta 10 Int 8 Spi; +20 Sh 13 Sta 9 Int | Tailoring 215, 235, 235 |
| Black Slippers 254007, Handwraps 254027, Cord 254043 | | 30, 35, 40 | pickup | +13 Sh 6 Sta 7 Int 4 Spi; +14 Sh 9 Sta 7 Int; +14 Sh 8 Sta 8 Int 6 Spi | Tailoring 140, 165, 190 |
| Runecloth Cuffs 254123 | wrist | 52 | equip | 11 d+h, 10 Int | Tailoring 250 |
| Compound Gloves 287018 | hands | 47 | equip | 11 d+h, 15 Sta, 10 hit rating | Alcaz Prison |
| Grove Subjugator's Blade 287034 | one hand | 55 | equip | 68 d+h, 6 Sta, 14 crit rating (1%), -10 Spi | world drop |
| Maiden's Circle 13001 | ring | 55 | equip | 18 d+h, 7 Int, 6 Spi | world drop; 64g |
| Mantle of the Timbermaw 19050 | shoulder | 56 | equip | 17 d+h, 13 Int, 14 crit rating | Tailoring 290 |
| Belt of the Archmage 18405 / Gloves of Spell Mastery 14146 | | 57 | equip | 20 d+h 16 Int 10 Sta 1% crit / 9 d+h 10 Int 2% crit | Tailoring 295 |
| Fel Cape 279269 | back | 60 | equip | +15 Shadow, 16 Sta, 1% crit | Tailoring 300 |
| Reals vendor (Pix Xizzix), all req 60, pickup | | | | Arcanoweave Cloak 16 d+h 8 Int 1% hit; Channeler's Ring 9 d+h 14 Int 1% hit; Magician's Cord 19 d+h 24 Int 12 Sta; Weakness Analyzer 18 d+h + use | |
| Dungeon pieces | | | pickup | Robes of Dark Summons (54) 21 d+h 14 Sta 1.8% hit; Omnicast Boots (54) 20 d+h 12 Int; Crimson Felt Hat (54) 30 d+h 10 Int 10 Spi; Brewmancer Nightcap 276877 (50, Plugger Spazzring, BRD) +29 Sh 8 Int 12 Sta; Skyshroud Leggings (55) 30 d+h 12 Int; Hands of Power (55) 23 d+h; Dark Advisor's Pendant (56) +20 Sh; Leggings of Torment (58) +34 Sh 16 Int 16 Sta; Scepter of the Unholy (58) and Blade of the New Moon (57) +88 Shadow; Spellweaver's Turban (60) 33 d+h 1% hit; Obsidian Bauble (53) 15 d+h 9 Int 0.5% crit; Gloves of Shadowy Mist (53) +19 Sh 16 Sta 4 mp5 | |

### 1b. Every wand usable 53-60 (SOURCED-GAME; dps = the unrounded value, the tooltip shows it to one decimal)
Schools from `spellSchool`. BoE prices: house 114, Dec 24, `datastore/daily/114/2026-12.csv`.

| dps | Wand (id) | Req | Damage, speed, school | Stats | Bind, source |
|---|---|---|---|---|---|
| 76.7 | Torch of Light 279246 | 60 | 91-170, 1.7 s, Arcane | healing 17 / damage 6, 11 Spi | equip, Enchanting 300; 273g |
| 64.1 | Ritssyn's Wand of Bad Mojo 22408 | 58 | 58-108, 1.3 s, **Shadow** | 11 d+h, 5 Sta | pickup, Baron Rivendare |
| 64.1 | Wand of Biting Cold 19108 | quest | 67-125, 1.5 s, Frost | +16 Frost | pickup, Alterac Valley quests |
| 64.1 | Sparklance Wand 280031 | 58 | 76-142, 1.7 s, Nature | +7 Arcane, 4 Spi, 0.5% crit | pickup, The Shaper's Terrace |
| 62.7 | Oblivion's Touch 18761 | 57 | 78-147, 1.8 s, **Shadow** | 9 d+h, 7 Int | pickup, Death Knight Darkreaver, Scholomance |
| 62.7 | Bonecreeper Stylus 13938 | 57 | 83-155, 1.9 s, Arcane | 11 d+h, 5 Int | pickup, Gandling |
| 62.7 | Stormrager 16997 | quest | 57-106, 1.3 s, Nature | 8 Sta, 5 Int | pickup, quest |
| 61.3 | Mana Channeling Wand 18483 | 56 | 68-127, 1.6 s, Frost | 2 mp5 | pickup, Dire Maul Tribute |
| 59.9 | Skul's Ghastly Touch 13396 | 55 | 75-140, 1.8 s, **Shadow** | +14 Shadow, 3 Shadow res | pickup, Skul, Stratholme |
| 59.9 | Serpentine Skuller 12605 | **51** | 58-109, 1.4 s, **Shadow** | 2 Spell Piercing, 9 Shadow res | pickup, Jed Runewatcher, Blackrock Spire |
| 59.9 | Brilliant Wand 249385 | 55 | 50-93, 1.2 s, Fire | 9 d+h, 7 Int | pickup, Enchanting |
| 59.9 | Banshee Finger 13534 | 55 | 79-148, 1.9 s, Frost | 1 Spell Piercing, 1 mp5 | pickup, Baroness Anastari |
| 58.5 | Wand of Arcane Potency 18338 | 54 | 65-122, 1.6 s, Arcane | +16 Arcane | equip, Dire Maul trash; 7.00g |
| 58.5 | Satyr's Touch 287036 | 54 | 77-145, 1.9 s, **school not set in the db** (one of two wands so; unset means physical in the sim) | 9 Sta, 5 hit rating | equip, world drop; 3.71g |
| 57.1 | Torch of Austen 13004 | 53 | 55-104, 1.4 s, Fire | 10 Fire res | equip, world drop; 3.39g |
| 57.1 | Lethtendris's Wand 18301 | 53 | 67-126, 1.7 s, **Shadow** | 9 d+h | pickup, Lethtendris, Dire Maul East |
| 57.1 | Lunar Wand 15283 | 59 | 67-126, 1.7 s, Arcane | suffix | equip; 7.35g |
| 56.0 | Wand of Eternal Light 22254 | 52 | 58-109, 1.5 s, Holy | healing 9 / 3, 6 Int, 2 mp5 | pickup, BRD (Dark Coffer, Watchman Doomgrip) |
| 55.0 | Rod of Corrosion 10836 | 51 | 50-93, 1.3 s, Nature | 10 Nature res | pickup, Shade of Eranikus |
| 54.1 | Wail of Death 281600 | 56 | 68-127, 1.8 s, Fire | 6 Sta, 4 Spi | equip, Mount Hyjal; 7.00g |
| 53.4 | Dreadwhisper's Touch 284070 | 55 | 59-111, 1.6 s, **Shadow** | 11 Sta | **equip**, Dreadwhisper, Western Plaguelands; 10.00g (2 listed) |
| 53.4 | Greater Eternal Wand 249237 | 55 | 56-104, 1.5 s, Arcane | 9 d+h | equip, Enchanting; 5.00g |
| 53.4 | Dragon Finger 15282 | 55 | 52-97, 1.4 s, Fire | suffix | equip; 4.47g |
| 53.4 | Smokey's Fireshooter 16993 | quest | 70-132, 1.9 s, Fire | 8 Fire res | pickup, quest |
| 52.4 | Pyric Caduceus 11748 | 48 | 66-123, 1.8 s, Fire | +13 Fire, 3 Spi | pickup, BRD |
| 51.2 | **Woestave 20082** | quest (priest) | 68-127, 1.9 s, **Shadow** | +11 Shadow, 3 Sta | pickup, Blood of Morphaz (in his log) |
| 51.2 | Felflick's Fire Flicker 275837 | quest | 86-160, 2.4 s, Fire | 8 d+h, 1 Spell Piercing | pickup, Mount Hyjal quest |
| 51.2 | Tidesong Wand 276735 | 47 | 71-133, 2.0 s, Frost | 3 Sta, 4 Int, 0.5% crit | pickup, Alcaz Prison |
| 50.1 | **Glowstar Rod 15281 (his, "of the Elder": 5 Int, 3 Spi, 3 d+h)** | 52 | 52-98, 1.5 s, Arcane | suffix | equip; 4.49g |
| 50.1 | Noxious Shooter 17745 | 46 | 56-104, 1.6 s, Nature | 5 d+h, 5 Sta | pickup, Noxxion |
| 45.8 | Lesser Eternal Wand 249232 | 49 | 64-119, 2.0 s, Arcane | 8 d+h | equip; 2.08g |
| 44.6 / 42.3 | Wizard's Hand 15280 / Ivory Wand 15279 / Stonegaze Wand 282020 | 48 / 46 / 46 | Arcane | suffix / suffix / healing 7, 6 Sta | equip |
Raid wands at 60 (85.7 dps): Wand of Forgotten Wails 278226 (Shadow, 14 d+h), Wand of Pale Light 278305, Sorrow's
Reflection 278667.

**Which is best for him** (calc on rows 7-8; the multiplier is unmeasured). In Shadowform with Darkness 5/5 a Shadow
wand does x1.21, so effective dps: Woestave 62.0 (free, in his log), Lethtendris's 69.1, Dreadwhisper's Touch 64.6
(the only tradeable Shadow wand, 55), Skul's 72.4, Oblivion's Touch 75.9, Ritssyn's 77.5; against Torch of Austen
57.1 and Wand of Arcane Potency 58.5 with no multiplier. If check 2 confirms it, a Shadow wand of the same item level
beats every tradeable non-Shadow wand before 60. For Holy the school does not matter; wand stats do (9-11 d+h).

### 1c. Shadow questing set from the data: top 3 fixed-stat pieces per slot (by Shadow + generic damage; SOURCED-GAME)
"AH" = bind on equip (price Dec 24); D = dungeon drop; Q = quest (the db has no quest level for a reward with no
required level); C = his own Tailoring, bind on pickup; V = vendor. Number = damage in Shadow; "sh" = Shadow-only
line (zero in Holy), "d+h" = also that much healing.

| Slot | He wears (damage) | At 53 | New at 55 | New at 58 |
|---|---|---|---|---|
| Head | Dreamweave Circlet 21 d+h | Felcloth Hood 30 sh 10 Int (AH 7.5g); Brewmancer Nightcap 29 sh 8 Int 12 Sta (D, BRD); Spellpower Goggles Xtreme Plus 27 d+h (AH 4.8g, Engineering-made: check it can be worn without Engineering) | Crimson Felt Hat 30 d+h 10 Int 10 Spi 8 Sta (D, Stratholme, req 54) | - |
| Neck | Eye of Mordresh 7 | Conqueror's Pendant 13 d+h 7 Int 5 Spi 7 Sta (Q, Operation: Death to Angerforge, BRD); Jarkal's Enhancing Necklace 12 d+h (Q, Uldaman); Museum Keeper's Chain 11 d+h 10 Int 10 Sta (Q) | Blood Ruby Pendant 13 sh 10 Int 10 Sta (AH, none listed) | Dark Advisor's Pendant 20 sh 8 Int 9 Sta (D, Vectus) |
| Shoulder | Rotgrip Mantle 13 d+h 18 Int | Netherpearl Shoulders 17 sh 8 Int 6 Spi 8 Sta (C); Shadoweave Shoulders 17 sh (AH 2.0g); Kentic Amice 14 d+h 13 Int 6 Spi (D) | Ghostweave Mantle 15 d+h 12 Spi (AH 4.7g) | Felcloth Shoulders 26 sh (AH 8.3g); Burial Shawl 20 d+h 16 Int (D) |
| Back | Deep Woodlands Cloak 12 d+h | Spritecaster Cape 14 d+h 6 Int 6 Spi (D, BRD); his cloak; Runecloth Cloak 9 d+h 8 Int (AH 1.1g) | Frostwolf Advisor's Cloak 14 d+h 11 Sta (V, Alterac) | Amplifying Cloak 15 d+h 14 Spi (D, Dire Maul) |
| Chest | Dreamweave Vest 18 d+h (+5 kit) | Robe of Winter Night 40 sh 12 Int (AH 41g); Robe of the Magi 22 d+h (AH 8.3g); Shadoweave Robe 21 sh (AH 1.5g) | Robes of Dark Summons 21 d+h, 1.8% hit (D, req 54) | Felcloth Robe 36 sh (AH 14.5g); Robe of Everlasting Night 27 d+h 13 Int (D) |
| Wrist | Devout Bracers 4 | Netherpearl Cuffs 13 sh 7 Int 5 Spi 7 Sta (C); Cultist's Cuffs 284104 12 d+h 8 Spi (AH 3.6g); Runecloth Cuffs 11 d+h 10 Int (AH) | Sublime Wristguards 12 d+h 10 Int (D) | - |
| Hands | Dreamweave Gloves 18 d+h (+5 kit) | Earth Warder's Gloves 22 d+h (Q, Winterfall Activity, Blackmaw Hold); Black Gloves 19 sh 10 Int 8 Spi 9 Sta (C); Gloves of Shadowy Mist 19 sh (D, DM East) | Hands of Power 23 d+h 9 Int 8 Spi (D, LBRS) | Felcloth Gloves 33 sh (AH 60g) |
| Waist | Devout Belt 4, 20 Int | Black Waistcord 19 sh 9 Int 12 Sta (C); Valconian Sash 17 d+h (Q, A Taste of Flame, BRD); Ghostweave Cord 14 d+h 11 Spi (AH 3.0g); Ban'thok Sash 12 d+h + 1% hit (D) | Frostwolf Cloth Belt 18 d+h (V) | Belt of the Archmage 20 d+h (AH 449g) |
| Legs | Dalewind Trousers 0 (+5 kit), 25 Spi | Ghostweave Pants 26 d+h 20 Spi (AH 4.0g); Felcloth Pants 26 sh 12 Int (AH 8.2g); Shadoweave Pants 21 sh (AH 1.5g) | Skyshroud Leggings 30 d+h 12 Int (D, Omokk) | Leggings of Torment 34 sh 16 Int 16 Sta (D) |
| Feet | Abjurer's Boots of the Channeler 6 d+h | Venomspew Footpads 22 d+h 8 Spi (AH 35g); Black Sandals 20 sh 9 Int 13 Sta (C, needs 4 Pristine Leather); Shadoweave Boots 14 sh (AH 2.5g) | Omnicast Boots 20 d+h 12 Int (D, req 54); Ghostweave Boots 16 d+h 13 Spi (AH 2.6g) | - |
| Rings | Bloodmaster's 9 d+h; Crimson Light 6 | Band of the Unicorn 13 d+h (AH 2.5g); Advisor's Ring 12 d+h 4 mp5 (V, Warsong); Underworld Band 14 sh (AH 50g) | Maiden's Circle 18 d+h (AH 64g); Eye of Orgrimmar 18 d+h 7 Int 2 Piercing (Q, BRD chain) | Jereman's Bauble 15 d+h 11 Int 7 Spi (Q, Hyjal) |
| Trinkets | Jewel 8 d+h + 0.5% crit; Rune 0 | Zarla's Snack Pouch 11 d+h (D, Alcaz Prison); Infernal Lasso 8 d+h (Q, Blasted Lands) | Briarwood Reed 15 d+h (D, UBRS) | - |
| Main hand | Charstone Dirk 38 (116 healing) | Blood-Etched Blade 66 d+h 12 Sta (D, BRD Chest of the Seven); Blade of Eternal Darkness 62 d+h (D, Theradras); Darkspear Insurgent's Spellblade 60 d+h (V, Darkspear Raiders Revered) | Energetic Rod 68 d+h (D, req 54); Grove Subjugator's Blade 68 d+h (AH) | Scepter of the Unholy 88 sh (D); Hand of Edward the Odd 90 d+h (AH 675g) |
| Off hand | Opulent Scepter of the Channeler 5 d+h | Spirit of Aquementas 21 d+h (Q, Un'Goro); Umbral Crystal 17 sh (AH 4.0g); Obsidian Bauble 15 d+h 9 Int (D, DM East) | Tome of Shadow Force 31 sh (V, Alterac) | - |
| Staff (instead of both hands) | - | Staff of Sorrow 66 d+h 15 Int 21 Spi 1.5% hit (D, Mopes, Blackmaw Hold, req 52); Wisepaw Totem 274420 66 d+h 23 Int 19 Sta (V, Dala Fairmaw); Enchantresses' Spire 62 d+h 21 Int 21 Sta (AH 26g) | Hand of the Zealous 68 d+h (D) | Headmaster's Charge 90 d+h (D) |

**Random-suffix greens (another agent's area; the values, because they top every armor slot):** suffix allocations
x the item's rand-prop points: "of Shadow Wrath" 14,300 Shadow; "of Magic" 11,700 damage and healing; "of Healing"
22,000 / 7,333. At 53 the best bind-on-equip bases give Shadow Wrath 36 on head, chest, legs (Councillor's Circlet
r52, Mystical Robe r53, Councillor's Pants r53), 26-27 on shoulders, hands, waist, feet, 20 on cloak, wrist, off
hand; "of Magic" 29 / 21-22 / 16 to **both** specs. Base items list at 1.1-1.7g, but our house data has no suffix,
so the price of a given suffix is unknown (README.md:296 "up to 36" is right).

### 1d. Held items that are upgrades by raw stats
- **Devout Gloves** (bags; req 54): healing 15 / damage 5, 10 Int, 17 Spi, 8 Sta. With Belt and Bracers it turns on
  the 3-piece +18 damage and healing. Against Dreamweave Gloves (18 d+h, 4 Int, 7 Spi): **+15 healing, +5 damage,
  +6 Int, +10 Spi, +8 Sta** at level 54 (move the armor kit: one Mystic Thick Armor Kit is in his bank).
- Theka's Last Breath (bank): 6 mp5, use effect; nothing for Shadow. Nothing else he holds is wearable gear.
- Courier's Clasp (10 Int, 7 Spi, 8 d+h): the quest "Thrall Needs to Know" is done but the Clasp is not in his bags,
  bank or mail (MEASURED): he took another reward or sold it.

---

## 2. Wrong facts found
1. 06-shadow-gear.md:155: "would be worth roughly 107 spell damage in Shadow". It is 187 (172 without kits).
2. 06-shadow-gear.md:157: the 29 on Devout Bracers is put down to enchant 907. Enchant 907 is +7 Spirit; 29 is the
   addon adding the inactive set line (it does the same on the Belt, which has no enchant).
3. 04-shadow-leveling-math.md:60, 300 and `model/shadow_model.py:111` (main and PR 194): Wand Specialization x1.25.
   His synced Shadow spec has no Wand Specialization.
4. 02-shadow-guides.md:141, 148: a 1% miss floor at -3 and lower, and 28% at +4. Forever has no floor, and the level
   difference is capped at +3 (17%).
5. 18-pvp.md:177-185: battleground reputation standings are one step too high (row 21); 18-pvp.md:249: Blackout "10%"
   without saying that is 5/5 (2% a rank).
6. 06-shadow-gear.md:60: Felcloth Boots listed among Shadow pieces. The db gives them **+17 Fire damage**, 12 Spi,
   and no Shadow line.
7. 06-shadow-gear.md:252 and the 3a table: Conviction crafted and raid pieces share ids 27392x. The raid pieces are
   28092x.
8. config/gear.yaml:49-54: "3 Devout pieces: +18 healing" (it is damage and healing), and three drop locations
   disagree with the db (section 6; the db's drop names are its weakest field).
9. `shadow_model.py:164`: the wand uses the spell miss (4 / 5 / 6%). The sim rolls wands on the ranged weapon table
   (5 / 5.5 / 6 / 8%). Effect on results: under 0.1%.
10. Mental Strength in tt (spell 18551): the description says 15% but the rank list reads 2 / 4 / 6 / 8 / 10%.
    Not my area: passed on for the stats agent.

## 3. Changes to advice
1. **At 54, wear Devout Gloves**: +15 healing, +5 damage, +10 Spi, +6 Int, +8 Sta, free (in his bags). SOURCED-GAME.
   The README already says so; this is the size.
2. **Take Woestave or the Prayer Beads from Blood of Morphaz with eyes open** (if it is a choice: check 3). Woestave:
   +8 Shadow damage net over his rod, wand 51.3 Shadow (about 62 effective by the unmeasured x1.21), loses 5 Int, 3
   Spi, 3 healing. Blessed Prayer Beads replaces the Rune of the Guard Captain, which gives him nothing as a caster:
   +11 healing, +4 damage and a free 583-713 heal every 5 minutes. For a priest who heals dungeons and raids at 60
   the Beads are the larger gain; a wand is replaceable for 3-10g, a healing trinket is not. Calc on SOURCED-GAME.
3. **Do not buy Felcloth Boots for Shadow** (they are Fire). SOURCED-GAME.
4. **If he buys one wand before 60, a Shadow one**: Dreadwhisper's Touch (55, 10g, 2 listed) by the school rule
   would out-damage Torch of Austen by 13%, Satyr's Touch by 10%. Only after check 2, and the leveling model still
   says a wand is worth about 0% of kill speed when he casts to the end. Low value either way.
5. **His wand is weaker than the model assumed** (50.0, not 62.5 dps): "cast to the end, wand the last second" gets
   stronger, not weaker. MEASURED talents.
6. **One set for both specs is costing less than feared in Shadow, more than assumed in the notes' wording**: his set
   is 187 damage. A full "of Magic" auction set at 53 would be about 303 / 303; a full "of Healing" set 564 healing /
   194 damage; a full "of Shadow Wrath" set 363 Shadow damage / 67 healing, each with almost no Int or Spi (his set
   has 118 Int, 99 Spi). So per item budget a healing piece gives +88% healing and -37% damage against a "damage and
   healing" piece, and a Shadow piece +22% damage and no healing. A healing-only set costs Shadow about 110 damage
   against the both-specs set and about 170 against a Shadow set; by the leveling model (100 damage = about 2% kill XP
   an hour at his pace; model output, inputs in note 04) that is 2-3%. A Shadow set would cost Holy about 500 healing.
   **Keep one set; buy healing pieces; do not buy Shadow-only gear.** Calc on SOURCED-GAME stats; set prices unknown.
7. Spell hit is settled for questing: 0% miss on equal and +1 mobs. Do not value hit on gear before raids. SOURCED-SIM.

## 4. In-game checks only he can do (each under a minute)
1. Log in with no buffs (or right-click them off), Shadow spec, open the character sheet: read spell damage and
   bonus healing. Expected from the data: **187 and 304**. A match proves the gear table; a miss tells us what else
   adds spell power.
2. With any Shadow wand (Woestave when he has it): hover the wand, note the damage range; shoot a mob 10 times out of
   Shadowform and 10 times in it. Expected if the school rule holds: non-crit hits 68-127 out of form with Darkness
   already +10% (75-140), and 82-154 in Shadowform.
3. Open "Blood of Morphaz" in the quest log: does it say "You will be able to choose one of these rewards" (Woestave,
   Blessed Prayer Beads, Circle of Hope) or "You will receive"?
4. Tailoring window, Netherpearl Cuffs: read the reagent counts (10 bolts and 6 pearls, or 18 and 10 with 4 Greater
   Nether Essence).
5. At a Warsong Outriders or Frostwolf quartermaster, hover Advisor's Ring / Frostwolf Cloth Belt: is there a red
   "Requires ..." reputation line, and the price?
6. On one mob type he is about to grind (Felwood demons or oozes), cast Mind Blast 20 times and read the combat log
   for "(N resisted)". None in 20 = no Shadow resistance worth planning for.
7. Skills pane: Wands skill against its cap (265 at 53). Below cap, the wand misses more than 5%.
8. Hover Satyr's Touch on the auction house: the damage line's school ("Fire Damage", "Shadow Damage" or none).

## 5. TOOLTIPS WANTED (Wowhead Forever)
- item 287036 Satyr's Touch: the damage school on the damage line (db has none).
- item 20082 Woestave, 19990 Blessed Prayer Beads: confirm stats; quest 8257 reward kind if the page shows it.
- item 284070 Dreadwhisper's Touch: school and stats (Forever-new, bind on equip).
- item 14108 Felcloth Boots: confirm "+17 Fire" and no Shadow line.
- item 10021 Dreamweave Vest and 17710 Charstone Dirk: exact Equip wording of the two kinds of line.
- spell 7744 Will of the Forsaken, 20577 Cannibalize (not in the sim's data): effect and cooldown.
- spell 1257459 (Netherpearl Cuffs recipe): reagent counts.
- item 19519 Advisor's Ring, 19596 Dryad's Wrist Bindings, 19090 Frostwolf Cloth Belt: reputation line and cost.
- item 15999 Spellpower Goggles Xtreme Plus: whether it requires Engineering to wear.

## 6. Config / code corrections (describe only)
| File | Field | Old | New | Grade |
|---|---|---|---|---|
| research/priest/notes-2026-12-25-minmax/model/shadow_model.py:111 | `wand_spec` | 1.25 | 1.0 | MEASURED (synced talents) |
| same, :164 | wand miss | spell base 4 / 5 / 6% | ranged table 5 / 5.5 / 6 / 8% | SOURCED-SIM `target.go:579-600` |
| same, :94 comment | spell power | "sheet 325 as worn and buffed" | add "gear alone 187; sheet 295 at 22:12 UTC" | MEASURED + SOURCED-GAME |
| config/gear.yaml:52 comment | Devout 3-piece | "+18 healing" | "+18 damage and healing (2 pieces: +8 all resistances)" | SOURCED-GAME tt sets.182 |
| config/gear.yaml | Devout Bracers / Belt / Gloves `where` | Scholomance / Stratholme / Scholomance | db: Stratholme trash / Blackrock Spire trash / Archivist Galford, Stratholme | SOURCED-GAME, weak (drop names) |
| config/gear.yaml | Embrace of the Wind Serpent `where` | Shade of Hakkar | db: Avatar of Hakkar | SOURCED-GAME, weak |
| config/gear.yaml | missing secondary stats | - | Stormcloth Vest 8 Spi; Hand of Righteousness 8 Spi; Band of Bossman 5 Spi; Big-Belly Belt 9 Spi; Grimlok's Vestments 5 Int; Jumanza Grips 7 Int; Vinerot Sandals 9 Int; Charstone Dirk 2 mp5; Embrace of the Wind Serpent 10 Int; Whipvine Cord 9 Int; Bonecreeper Stylus 5 Int; Nethergeld Shoulders 8 Int 6 Spi; Nethergeld Cuffs 5 Spi; Gilded Waistcord 9 Int; Gilded Sandals 9 Int | SOURCED-GAME |
| addon/WowGold/Character.lua:52-58 | healing parser | sums the inactive "(3) Set:" line into an item's healing (29 on Devout pieces) | skip set-bonus lines | MEASURED (his sync). Addon code: waits for his in-game test |
| research/priest/README.md:41 | grade | B | sim table, measured at +1 / +2 / +3; add "no 1% floor; with Shadow Focus 5/5: 0 / 0 / 1 / 12%" | SOURCED-SIM |
| research/priest/README.md:146 | Satyr's Touch | "best tradeable wands before 59" | add "school not set in the data: check before buying" | STILL UNKNOWN |
| research/priest/notes-2026-12-25-minmax/18-pvp.md:177-185 | Standing | Honored / Revered / Exalted / unknown | row 21 | SOURCED-GAME |
