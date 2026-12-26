# healer-gear: Holy gear facts for Edgarr, 53 to raid-ready (checked Dec 25, 2026)

Sources used. **GAME** = `/home/user/sim/assets/database/db.json` (items: stats, required level, item level, binding, set,
sources), `tooltips.json` / `tooltips_extra.json` (binding, unique count, required reputation `g`, required skill `k`,
sell price, set bonuses, recipe reagents; keys documented in `/home/user/sim/tools/database/tooltips.go:53-88`),
`/home/user/sim/assets/db_inputs/{questie,allthethings,atlasloot}_db.json` (who drops or sells a recipe), sim commit
f93a490 of Dec 25. Stat numbers: 4 = healing, 5 = spell damage, 3 Int, 13 Spi, 31 mp5, 18 crit rating (14 = 1%)
(`/home/user/sim/proto/common.proto:221-287`). **CLIENT** = `/home/user/datastore/static/client/items.jsonl` (the project's own
ItemSparse copy, builds 70790-71619: BuyPrice `p`, Stackable `st`). **MEASURED** = `/home/user/datastore/ledger/inventory.json`
(addon 0.11.1; gear read Dec 25 23:12 UTC, bags 22:42, bank 22:22, quest log 22:42). **WEB** = 6 calls, listed where used.
Not in any local source: drop chances, vendor prices in Reals or honor, PvP rank needs, quest minimum levels.
Scratch: `/home/user/gaps/work/healer-gear/` (`lib.py` lookups, `chk_tables.py` + `t05.txt` / `t06.txt` = every table row of
notes 05 and 06 against the database, `named2.txt` = full records of 100 named items, `bis.py` / `bis.txt`).

Coverage: all 84 item rows of note 05 and all 94 of note 06 were compared field by field by script; gear.yaml's 77 items and
the README gear section by hand against the same records; `healer_items.csv` (1,154 non-suffix rows) matches db.json with
0 differences. Random-suffix greens and enchants were left to their agents.

## 1. Findings table

| # | Gap | Answer | Grade | Evidence | Old text → replacement |
|---|---|---|---|---|---|
| 1 | Reals cap: 165 or 250? | **250.** The Real is an item (226404), bind on pickup, "Unique (250)", item level 60, required level 1 | SOURCED-GAME (two extracts agree) | `tooltips_extra.json` items["226404"]: `"u": 250` (ItemSparse MaxCount); CLIENT row id 226404 `"st": 250` | README.md:311 and route-53-60.md:109 "the cap (165 or 250)" → "The cap is 250 (the Real's own item row: Unique 250). Method's 165 is not in the game data." note 09 §3b "plan on 165" → "plan on 250" |
| 2 | Reals below 60 | The unlock quest **Show Me the Money! (83934) is quest level 60, required level 55**, and its objective is "Bring a Tarnished Undermine Real to Pix Xizzix": so a Real must be lootable before the quest, at 55 at the latest. Whether one drops for a level 53-54 character: STILL UNKNOWN | SOURCED-WEB (one site, stored copy dated Dec 7; weak) | https://outof.games/realms/forever/quest/83934-show-me-the-money/ | gear.yaml:103 "(one per level 55+ dungeon boss a day, after Show Me the Money!)" → "(Show Me the Money! needs level 55 and asks for one Real, so the first Real drops before the quest; per-boss and per-day rules are guide claims, unchecked)" |
| 3 | "1 per boss per day, bosses 55+" | STILL UNKNOWN. Not in db.json, tooltips, the interface source or his records (he holds 0 Reals: bags and bank, MEASURED). Tried: grep of sim, uisrc, datastore; Wowhead quest tooltip; outof.games vendor and quest pages | STILL UNKNOWN | - | Keep "Method, Dec 16, unchecked" on every line that states it. In-game check 1 |
| 4 | "Items need 60" | True for every piece of gear Pix Xizzix sells that a priest can wear (all `reqLvl` 60, bind on pickup). The one exception on the vendor is a paladin libram (228175, level 55) | SOURCED-GAME | db.json items with `soldBy.npcId` 227853 (37 gear rows); vendor list of 46 also on https://outof.games/realms/forever/npc/227853-pix-xizzix/ (build 1.60.1.70959) | no change |
| 5 | Priest list on the Reals vendor | Healing: **Drape of Recovery** 272413 (back, rare il65: 31/10, 4 mp5, 8 Sta), **Blessed Band of Light** 272407 (ring, rare il65, unique: 31/10, 8 Spi, 10 Sta), **Penitent's Cinch** 272394 (waist, epic il60, priest only: 23/8, 24 Spi, 14 Sta), **Serenity Field** 272439 (trinket, rare il65: 21/7, use +72 Spi 15 s, 6 min; Undermine trinket family, 1 worn). Damage side: Magician's Cord 272393 (19/19, 24 Int, 12 Sta; priest, mage, warlock), Channeler's Ring 272406 (9/9, 14 Int, 1% hit), Arcanoweave Cloak 272411 (16/16, 8 Int, 1% hit), Weakness Analyzer 272438 (18/18). Also sold: 3 Damaged Undermine Supply Crates, 4 emblems, Gift of Gob, **Pattern: Leather-Reinforced Runecloth Bag (228121, Tailoring 300)** | SOURCED-GAME for stats; the non-gear rows SOURCED-WEB (outof.games) | db.json ids above; `named2.txt` | note 09 §3b "Vendor has only belts, cloaks, rings, trinkets, relics" → add "plus supply crates, four emblems, a key and a Tailoring 300 bag pattern" |
| 6 | Reals prices (75/75/100/125 = 375) | STILL UNKNOWN in game data (ItemSparse BuyPrice of the Cinch is 25g, which is not what the vendor charges). The four numbers stay "Method + ConquestCapped, two guides agree, unchecked" | STILL UNKNOWN | CLIENT id 272394 `p: 250000` | In-game check 2 |
| 7 | Devout set: pieces, levels, bonuses | Vestments of the Devout (set 182), 8 pieces, all rare: Bracers 16697 (req 52, **BoE**; 11/4, 8 Int, 10 Spi, 7 Sta; Stratholme trash), Belt 16696 (53, **BoE**; 11/4, 20 Int, 9 Spi, 4 Sta; **Blackrock Spire trash**), Gloves 16692 (54, **BoE**; 15/5, 10 Int, 17 Spi, 8 Sta; **Archivist Galford, Stratholme**), Sandals 16691 (54, BoP; 11/4, 10 Int, 17 Spi, 9 Sta; Maleki), Mantle 16695 (55, BoP; 11/4, 21 Int, 9 Spi, 4 Sta; Solakar Flamewreath, UBRS), Skirt 16694 (56, BoP; 24/8, 15 Int, 23 Spi, 12 Sta; Baron Rivendare), Crown 16693 (57, BoP; 20/7, 24 Int, 15 Spi, 13 Sta; Gandling), Robe 16690 (58, BoP; 20/7, 24 Int, 15 Spi, 13 Sta; Drakkisath). Bonuses: **2 = +8 all resistances; 3 = +18 damage and healing; 4 = 2% when struck: 488 absorb, once a minute; 5 = 5% on cast: 200 mana; 6 = 8 mp5**. No 8-piece line | SOURCED-GAME | db.json ids 16690-16697; tooltips.json sets["182"] (spells 18679, 9346, 27778, 450576, 18378) | note 05:500-502 "The 2/4/6/8-piece lines are UNKNOWN" → the list above. gear.yaml:51-53 sources (see §6) |
| 8 | "The addon over-reads Devout" | Confirmed. The sync shows `healing: 29` on Devout Belt and on Devout Bracers; each item has 11. 29 = 11 + the 18 of the 3-piece line, which is **not active** (he wears 2 Devout pieces; the Gloves are in his bags and need 54). Worn healing from items = 275 base + 6 + 5 + 3 on the three suffix greens = **289**; the addon total is 322 | MEASURED + SOURCED-GAME | inventory.json chars.Edgarr.gear slots 6 and 9; db.json 16696, 16697 | README.md:290 is right. Fix `gear.py`'s reader (see §6) |
| 9 | T0.5 gate and cost | Step 1 (An Earnest Proposition): **quest level 60, required level 58, 15 Silithus Venom Samples + 20 gold + the Tier 0 bracers, no reputation requirement listed** (read on the Horde paladin 97411 and warlock 8919 variants, build 1.60.1; the priest variant was not read). **Argent Dawn Honored is needed later, to buy the Hallowed Brazier (22014)**: required reputation Argent Dawn Honored, ItemSparse BuyPrice **133g 33s 33c** before any reputation discount ("120g" in the guide would be that price less 10%). The "about 220g total" and the 40g + 40g steps are not in any source I could reach | step 1: SOURCED-WEB (one site, weak); Brazier: SOURCED-GAME; total: STILL UNKNOWN | https://outof.games/realms/forever/quest/97411-an-earnest-proposition/ and .../8919-an-earnest-proposition/; tooltips_extra items["22014"] `g: {Argent Dawn, r:5}`; CLIENT id 22014 `p: 1333333` | README.md:159 and :298 "T0.5: level 58, Argent Dawn Honored, about 220g" → "T0.5: starts at 58 with 20g and 15 Silithus Venom Samples (no reputation listed for step 1); Argent Dawn Honored is needed for the Hallowed Brazier (133g base) late in the chain; the 220g total is Warcraft Tavern's, unchecked". He is Argent Dawn Neutral 550/3000 (MEASURED) |
| 10 | Virtuous pieces | All eight healer pieces confirmed as note 06 has them (Crown 33/11 17 Int 16 Spi 16 Sta 1% crit epic il60; Robe 37/12 16/15/16 1% crit epic il60; Skirt 31/10 16/18/15 rare il66; Mantle 22/7 13/12/12 rare il65; Bracers 18/6 9/11/8 rare il65; Mitts 24/8 11/18/10 epic il55; Belt 20/7 13/12/12 + 2 mp5 rare il65; Sandals 20/7 13/20/11 + 2 mp5 epic il60). None has a required level. Set 1675 bonuses: 2 = +8 resistances, 3 = 8 mp5, 4 = 5% 200 mana, 5 = 488 shield, 6 = +23 damage and healing. Source in data: "sold by Mokvar, Orgrimmar" | SOURCED-GAME | db.json 226945-226952; tooltips.json sets["1675"] | no change |
| 11 | Theka's Last Breath | 274641, trinket, rare il47, **required level 42**, BoP, unique-equipped, **6 mp5**; use: enemies within 10 yd become scarabs, 45% slow 10 s, 7 min cooldown. Drops from Theka the Martyr, Zul'Farrak. **In his bank** (bank read Dec 25 22:22 UTC) | SOURCED-GAME + MEASURED | db.json 274641; inventory.json bank.items["274641"] = 1 | README.md:291 is right |
| 12 | Bad Hat | 260212, head, rare il56, BoP, **no required level**: 37/12, 17 Int, 17 Spi, no Stamina. Quest Deadliest Catch (Horde 91611), Azshara: "Bring a Mammoth Shark Steak to Kurll at Valormok"; **quest level 56**; required level not shown. **He is already carrying two level-48 quests with the neighbouring ids, Gettin' Buzzed (91608) and Winter Frontier Fishery (91610)** (quest log, Dec 25 22:42 UTC), and has not done 91611. The level at which Deadliest Catch can be accepted is STILL UNKNOWN | SOURCED-GAME; quest level SOURCED-TOOLTIP; MEASURED | db.json 260212; https://nether.wowhead.com/forever/tooltip/quest/91611 ; inventory.json questlog | gear.yaml:86 `use_at: 56` and README.md:138 "Bad Hat (56 quest)" → "Bad Hat: no required level; the quest is level 56 and its minimum level is unchecked; he already holds two quests of that Azshara fishing chain". In-game check 3 |
| 13 | Champion's Investiture "rare, level 55, no rank, +44 at 2" | Set 2072, six **Premier Silken** pieces, all rare il60, **required level 55**, BoP, priest only, Horde: Hood 272649 (20/7, 10 Int, 10 Spi, 25 Sta), Mantle 272650 (15/5, 8/8/19), Tunic 272634 (26/9, 10 Int, 6 Spi, 25 Sta), Handwraps 272619 (18/6, 9 Int, 20 Sta; 50% Flash Heal pushback resistance), Legguards 272663 (24/8, 14 Int, 25 Sta), Walkers 272611 (15/5, 10/10/19). Outside the set: Sash 275437 (18/6, 8/8/19), Cuffs 273450 (11/4, 9 Int, 14 Sta). Bonuses: **2 = +44 healing / +15 damage**, 4 = Psychic Scream +1 s, 6 = +20 Sta. **"No rank" is not in the data**: the source is only marked "PvP rank gear"; rank and price STILL UNKNOWN. ItemSparse BuyPrice is 0, so it is not bought with gold | SOURCED-GAME; rank STILL UNKNOWN | db.json ids above; tooltips.json sets["2072"] | README.md:303 "(rare, level 55, no rank)" → "(rare, level 55; the rank or honor it needs is unchecked)". In-game check 4 |
| 14 | Earthenweave line | All uncommon, BoE, no Int, no Sta: Cord 254077 (req 47; 26/9, 11 Spi; Tailoring 215), Gloves 254075 (47; 26/9, 11 Spi; 215), Boots 254093 (49; 26/9, 11 Spi; 225), Mantle 254119 (52; 26/9, 12 Spi; 240), Leggings 254125 (53; 37/13, 16 Spi; 245), Vest 254121 (54; 40/14, 17 Spi; 250), Cuffs 254131 (55; 22/8, 10 Spi; 255), Crown 254137 (56; 40/14, 18 Spi; 260). **Each pattern is a tradeable world-mob drop**: Cord: Vilebranch Soothsayer (Hinterlands); Gloves: Inferno Elemental (Searing Gorge); Boots: Elder Rage Scar (Feralas); Mantle: Skeletal Terror (WPL); Leggings: Irontree Stomper (Felwood); Vest: Suffering Highborne (Winterspring); Cuffs: Tortured Druid (Silithus); Crown: Searing Ghoul (WPL) | SOURCED-GAME | db.json ids; tooltips spells 1257463-1257494 `k`; questie_db.json recipe items 254076-254138 | note 05:469-478 "source unknown in our table" → the mobs above; note 05 "Earthenweave Crown / Gloves / Boots stats UNKNOWN" → the stats above |
| 15 | Senior Designer's Pantaloons | 11841, legs, rare il55, req 50, BoP: 37/12, 7 Int, 18 Spi, 8 Sta. Drops: **Fineous Darkvire and General Angerforge**, BRD (Angerforge is in the AtlasLoot input only) | SOURCED-GAME | db.json 11841 | no change to stats; add the second boss |
| 16 | Soot Encrusted Footwear | 22245, feet, rare il56, req 51, BoP: 20/7, 9 Int, 14 Spi, 8 Sta. Panzor the Invincible, BRD | SOURCED-GAME | db.json 22245 | no change |
| 17 | Mantle of Lost Hope | 22234, shoulder, rare il53, req 48, BoP: 26/9, 11 Int, 4 mp5, 5 Sta. Lord Roccor, BRD | SOURCED-GAME | db.json 22234 | no change |
| 18 | Burst of Knowledge | 11832, trinket, rare il58, **req 53**, BoP, unique-equipped: **8 mp5**; use: all spells cost 150 less mana for 10 s, **6 min cooldown**. Ambassador Flamelash, BRD | SOURCED-GAME | db.json 11832 (buff 15646, cooldownMs 360000) | note 05:300 "B unchecked" → checked |
| 19 | Wand of Eternal Light | 22254, wand, rare il57, req 52, BoP: 9/3, 6 Int, 2 mp5. Sources: "Dark Coffer" / Secret Safe and Watchman Doomgrip, BRD | SOURCED-GAME | db.json 22254 | no change |
| 20 | Verek's Loyal Wraps | 276884, wrist, rare il56, req 51, BoP: 20/7, 14 Spi, nothing else. Verek, BRD | SOURCED-GAME | db.json 276884 | no change |
| 21 | Fordring's Seal | 16058, ring, rare il63, BoP, **no required level**: 37/12, 6 Int, 5 Sta. Quest In Dreams (5944), Western Plaguelands | SOURCED-GAME | db.json 16058 | gear.yaml:100 `use_at: 60` is the quest's level, not a requirement: say so |
| 22 | Ring of Nature's Cycles | 275740, ring, rare il61, BoP, no required level: 20/7, 14 Spi, **9 health per 5 s**. Quest Work Well Done (93848), Mount Hyjal | SOURCED-GAME | db.json 275740 | gear.yaml:96 add hp5; `use_at: 60` unchecked |
| 23 | Jereman's Bauble | 275738, ring, rare il61, BoP, no required level: 15/15, 11 Int, 7 Spi. Quest Return to Jereman (99670), Mount Hyjal | SOURCED-GAME | db.json 275738 | no change |
| 24 | Staff of the Deeproar | 275291, **two-hand staff, uncommon** il58, BoP, no required level: 94/31, 12 Int, 14 Spi, 13 Sta. Quest Deeproar Down (95107), Mount Hyjal | SOURCED-GAME | db.json 275291 | no change to stats |
| 25 | Resurgence Rod | 17743, **two-hand staff** (not a main hand), rare il53, BoP, no required level: 112/37, 11 mp5, 11 hp5. Quest Corruption of Earth and Seed (Horde 7064). **He has done 7064 and the Rod is in neither bags nor bank** | SOURCED-GAME + MEASURED | db.json 17743; inventory.json done.ids has 7064 | note 05:256 and note 06:189 list it under main hand → staff. note 06 open check 4 "is it in the bank?" → no |
| 26 | Penelope's Rose | 15805, held off hand, rare il61, BoP, no required level: 22/7, 11 Int, 10 Spi. Quest Kirtonos the Herald (5384), Scholomance | SOURCED-GAME | db.json 15805 | gear.yaml `use_at: 55` is not a requirement on the item |
| 27 | Lorespinner | 18491, main-hand dagger, rare il57, BoP, no required level: 124/41, 6 Int, 5 Spi, 3 mp5, 5 Sta. Quest Lethtendris's Web (Horde 7489), Dire Maul | SOURCED-GAME | db.json 18491 | no change |
| 28 | Brooch of the Wardens "one per group" | 277136: BoP, unique, "Grants access to the Vord'anaar Prison within Barrow Deeps", use spell "Opening" (5 yd, 5 s cast). Its part **Intricate Filigree (277153) needs The Watchers Honored and has BuyPrice 200g**. Whether one holder opens the door for the whole raid is not in the data | item: SOURCED-GAME; "one per group": STILL UNKNOWN (guide) | tooltips_extra items["277136"], ["277153"]; CLIENT id 277153 `p: 2000000` | 07-raids.md:23 keep "(B)" on "one player's Brooch opens it" |
| 29 | Hide of the Wild | 18510, cloak, epic il62, req 57, BoE: 42/14, 10 Int, 8 Sta. Leatherworking 300: 30 Rugged Leather, 12 Living Essence, 10 Essence of Water, 8 Larval Acid, 3 Cured Rugged Hide, 8 Rune Thread. Pattern 18518: Knot Thimblejack's Cache, Dire Maul | SOURCED-GAME | db.json 18510; spell 22927 | note 05:171 "Leatherworking (Tribal)": a specialization is not shown in the data (skill 300 only): mark "(Tribal)" unchecked |
| 30 | Truefaith Vestments | 14154, chest, epic il62, req 57, BoP, priest only, **requires Tailoring to wear**: 73/25, 16 Spi, 14 Sta; equip: Fade cooldown -2 s. Tailoring 295: 12 Bolt of Runecloth, 8 Mooncloth, 2 Righteous Orb, 2 Golden Pearl, 8 Ghost Dye, 2 Rune Thread, 10 Viridian Dye. Pattern 14512 drops from Balnazzar (Stratholme), tradeable | SOURCED-GAME | db.json 14154 (`requiredProfession: 11`); spell 18456 | README.md:158 add "needs Tailoring to wear; -2 s Fade" |
| 31 | Mooncloth pieces | Circlet 14140 (req 57; 51/17, 15 Spi, 13 Sta; Tailoring 280), Shoulders 14139 (56; 37/13, 11 Spi, 9 Sta; 275), Gloves 18409 (57; 33/11, 16 Int, 9 Sta; 280; pattern BoP, Dire Maul), Leggings 14137 (53; 31/11, 21 Spi, 12 Sta; 245), Vest 14138 (55; 26/9, 20 Int, 19 Spi; 270), Robe 18486 (56; 26/9, 25 Int, 12 Sta; 275; pattern from the Shen'dralar Provisioner), Boots 15802 (51; 24/8, 14 Int, 13 Spi; skill and pattern not in the data). All rare, BoE | SOURCED-GAME | db.json ids | note 05:304, :481, :484 "UNKNOWN" → these |
| 32 | Jeweled Amulet of Cainwyn | 1443, neck, epic il60, req 55, BoE: 18/6, 18 Int, 10 Spi. World drop | SOURCED-GAME | db.json 1443 | no change |
| 33 | Glowing Brightwood Staff | 812, staff, epic il54, **req 49**, BoE: 150/50, 29 Int, 9 Spi, 15 Sta, 15 nature resistance. World drop | SOURCED-GAME | db.json 812 | no change |
| 34 | Crafted Conviction: "one piece at a time" | The crafted pieces (2739xx, epic il60, req 60, BoE, name line "Crafted") carry a unique-equipped family of **2**, not 1: two crafted tier pieces can be worn. They count toward the same set as the raid pieces (set 2104 lists them as variants). Crafted stats: Pauldrons 273926 32/11, 11 Int, 13 Spi, 15 Sta; Handguards 273925 20/6, 12 Int, 11 Spi, 5 mp5, 14 Sta; Leggings 273924 33/11, 16 Int, 20 Spi, 19 Sta; Boots 273927 24/8, 21 Int, 14 Sta. Each: Tailoring 300, 3 Malleable Essence of Nature (5 for legs), 2 Mooncloth (3), 16 Bolt of Runecloth (22), 8 Rune Thread; patterns BoP from Aisarra Nightmeadow, Mount Hyjal (price and standing not in data) | SOURCED-GAME | db.json 273924-273927 `limitCategory: 708, limitQuantity: 2`; tooltips.json sets["2104"].v | 07-raids.md:150 "Only one crafted tier piece can be worn" → "Up to two crafted tier pieces can be worn (the item rows say 2); hover one to confirm". note 05:159, :199 and note 06:76, :120 carry the raid pieces' stats on the crafted ids → the crafted stats above |
| 35 | Royal Seal of Eldre'Thalas | 18469, priest only, il62, BoP, unique, no required level: 22/7, 15 nature resistance, +16 Spirit only in cavernous areas (area type 8). Quest Holy Bologna (7504), Dire Maul | SOURCED-GAME | db.json 18469 `areaTypes: [8]` | no change |
| 36 | Second Wind, Mindtap Talisman | Second Wind 11819 (req 54): 15/5; use 63 mana a second for 10 s, doubled in mountainous areas, **15 min cooldown**. Mindtap Talisman 18371 (req 56): 6 mp5; use 1,250 mana over 10 s, -60 Int for 2 min, 7 min cooldown. Both unique-equipped | SOURCED-GAME | db.json 11819, 18371 | no change |
| 37 | Darkmoon Card: Blue Dragon | 19288, req 60: **2% on cast: +150 Spirit for 15 s**, unique, bind on pickup; source in data: quest Darkmoon Beast Deck (7907) | SOURCED-GAME | db.json 19288, buff 23684 | add to notes that name it |
| 38 | Blood of Morphaz rewards (he carries quest 8257) | Blessed Prayer Beads 19990: trinket il52, 11/4, 7 shadow resistance, use: heal 583-713, 5 min. Circle of Hope 20006: ring, +21 Holy damage. Woestave 20082: wand, +11 Shadow, 3 Sta. None has a required level | SOURCED-GAME | db.json 19990, 20006, 20082 | note 09 §4 "tooltips not read: unknown" → these |
| 39 | Reputation patterns | **Wisdom of the Timbermaw** pattern 19215: Timbermaw **Honored**, Tailoring 255, BoP, Meilosh (Felwood). Mantle of the Timbermaw 19218: Revered, 290. **Swarmtender's** patterns (Mishta, Silithus): Gloves 275583 Cenarion Circle **Friendly** (285), Cord 275584 **Honored** (290), Footpads 275585 **Honored** (295). Swarmtender's Gloves 275607: 16/5, 20 Spi; Cord 275608: 16/5, 21 Sta. Argent Dawn: Pattern: Argent Boots Honored, Argent Shoulders Revered, Formula: Enchant Bracer - Mana Regeneration Honored, Formula: Enchant Bracer - Healing Power **Revered** | SOURCED-GAME | tooltips items 19215, 19218, 275583-275585, 19446, 19447 `g` | note 05:479 "standing not in our table" → Honored; note 09 §2b Timbermaw "unknown" → Honored / Revered. **He is Timbermaw Unfriendly, -3125** (MEASURED; note 09 says "not on his sheet") |
| 40 | Watchers signets | Signet of Resolve, all req 60, BoP, one signet worn: Initiate's 275970 **Friendly** 22/7, 10 Spi, 10 Sta; Tracker's 275974 **Honored** 26/9, 11 Spi; Watcher's 275979 **Revered** 33/11, 13 Spi; Warden's 275983 **Exalted** 39/13, 15 Spi. Upgraded with Nelanna's Enchanted Jewel (277519, Honored, BuyPrice 10g: "empower a Watcher's Signet to its next rank") | SOURCED-GAME | tooltips items 275970-275983 `g`; spell 1302223 | no change |
| 41 | Battleground vendors | Kelm Hargunth (Warsong, the Barrens): Battle Healer's Cloak req 48 (19527: 22/7, 6 Spi, 9 Sta) and req 58 (19526: 26/9, 8 Spi, 11 Sta); Dryad's Wrist Bindings req 50 (19596: 20/20, 6 Int, 6 Spi, 7 Sta) and req 60 (19595: 22/22, 8/7/8); Advisor's Ring req 58 (14/14, 4 mp5). Alterac Valley (Grunnda Wolfheart, Jekyll Flandring): Lei of the Lifegiver 19312 (req 55, epic: 37/12, 5 mp5, 11 Sta; BuyPrice 50g), Therazane's Touch (29/29). Darkspear Raiders (Creeg Bothunk): Raider Handwraps Exalted (req 50: 22/7, 23 Int; req 60: 24/8, 27 Int), Darkspear Voodoo Seal Friendly (req 48 trinket: 5 mp5, 10 Sta). The item rows of the Warsong and Alterac pieces carry **no reputation requirement**; the standing each vendor asks is not in the data | stats SOURCED-GAME; standings STILL UNKNOWN | db.json ids; `named2.txt` | note 09 §2b "Lei of the Lifegiver at Exalted" → "standing unchecked (not on the item row)" |
| 42 | Epic PvP set at 60 | Warlord's Investiture (set 2073, Premier Warlord's Silken, epic, req 60): 2 = +20 Sta, 3 = Psychic Scream +1 s, 6 = +44 healing / 15 damage. Cowl 34/11, 14/13/35; Robes 42/14, 15/9/35; Leggings 34/11, 18/8/35; Mantle 27/9; Gloves 27/9; Boots 23/7. Premier High Warlord's Battle Mace 272681: 180/60, 7 Int, 4 mp5, 14 Sta. Rank needs not in data | SOURCED-GAME; rank STILL UNKNOWN | db.json 273429-273436, 272681 | - |
| 43 | Barkskin Baubles | 274417, held off hand, rare il58, **req 53**, BoP: 22/7, 10 Spi, 10 Sta. Sold by Dala Fairmaw, Mount Hyjal; same vendor sells Wisepaw Totem (staff, req 53: 66/66, 23 Int, 19 Sta). No reputation on the item row; "Revered" is the repository's own B claim | stats SOURCED-GAME; standing STILL UNKNOWN | db.json 274417, 274420 | note 09 §2b keep "(B)" on Revered |
| 44 | Devout Gloves "in bank" | They are in his **bags** (1), not the bank, at the Dec 25 22:42 UTC read | MEASURED | inventory.json bags.items["16692"] | note 06:124 "(in his bank)" → "(in his bags)" |
| 45 | "He wears the Devout Belt" | Yes: waist slot = Devout Belt 16696 at the Dec 25 23:12 UTC gear read | MEASURED | inventory.json gear["6"] | - |
| 46 | Stormcloth Vest pattern | Vest 10020 confirmed (uncommon il45, req 40, BoE: 58/10, 8 Spi, 8 Sta; Tailoring 190: 5 Bolt of Mageweave, 3 Globe of Water, 2 Heavy Silken Thread). Pattern 254683 is tradeable and has **no source in any of the three input tables**. Its siblings are world-mob drops (Pants: Maraudine Stormer, Desolace; Headband: Firemane Flamecaller, Dustwallow; Shoulders: Glassweb Spider, Searing Gorge; Boots: Hatecrest Serpent Guard, Feralas) and the Gloves pattern is sold by Gorhak / Molkar in Desolace | SOURCED-GAME; Vest pattern source STILL UNKNOWN | db.json 10020; questie_db recipe items 254681-254686 | README.md:295 "source unknown" stays; add the siblings as where to look |
| 47 | Horde twin of Lost Researcher's Hood | Lost Researcher's Hood 279931 is the **Alliance** reward. The Horde one is **Slime-Resistant Shroud 279932** (quest Essence of Seeping Slimes 97049, The Shaper's Terrace): head, rare il62, 29/10, 19 Int, 16 Sta, 11 nature resistance | SOURCED-GAME | db.json 279931 (faction 1), 279932 (faction 2) | note 05:312 "Lost Researcher's Hood (quest Digestible Research)" → the Horde item |

## 2. Wrong facts found in the repository or notes

| # | Where | It says | The data says | Grade |
|---|---|---|---|---|
| 1 | config/gear.yaml:51 | Devout Bracers: "Scholomance drop" | Stratholme trash (five Stratholme mobs in the Questie input) | SOURCED-GAME |
| 2 | config/gear.yaml:52 | Devout Belt: "Stratholme drop" | Blackrock Spire trash | SOURCED-GAME |
| 3 | config/gear.yaml:53 | Devout Gloves: "Scholomance drop" | Archivist Galford, Stratholme | SOURCED-GAME |
| 4 | notes 05:159, 05:199, 06:76, 06:120 | Crafted Pauldrons of Conviction 273926 = 37 healing, 13 Int, 15 Spi; crafted Handguards 273925 = 26 healing, 14 Int, 13 Spi, 5 mp5 | Those are the raid pieces 280917 / 280913. Crafted: 32/11, 11 Int, 13 Spi, 15 Sta and 20/6, 12 Int, 11 Spi, 5 mp5, 14 Sta (note 15 §8 row 2 already says so) | SOURCED-GAME |
| 5 | notes-minmax/07-raids.md:150; note 05:102-103 | "Only one crafted tier piece can be worn" | The crafted pieces' unique-equipped family allows 2 (`limitQuantity: 2`) | SOURCED-GAME; tooltip wanted |
| 6 | notes 05:256, 06:189; gear.yaml:84 context | Resurgence Rod as a main hand | Two-hand staff; and he no longer has it | SOURCED-GAME + MEASURED |
| 7 | gear.yaml:64; notes 05:182 | Embrace of the Wind Serpent: 33 healing, 30 Spi; "Shade of Hakkar" | Also **10 Int** and 10 nature resistance; the data names the boss **Avatar of Hakkar** | SOURCED-GAME |
| 8 | gear.yaml:111-114; notes 05:193, :214, :236 | Nethergeld Cuffs 20 healing, 7 Int; Gilded Waistcord 29 healing only; Gilded Sandals 31 healing only | Cuffs also 5 Spi, 7 Sta; Waistcord also **9 Int**, 12 Sta; Sandals also **9 Int**, 13 Sta | SOURCED-GAME |
| 9 | note 05:470-473 (recipes) | Gilded Gloves: 8 Bolt of Runecloth, 4 Heavy Silken Thread, 4 Magenta Dye, 4 Cerulean Dye, 4 Gold Bar. Gilded Sandals: 10 Bolt, 4 Thread, 10 Magenta, 6 Cerulean, 14 Gold Bar, 4 Pristine Leather. Gilded Waistcord: 8 Bolt, 4 Thread, 8 Magenta, 5 Cerulean, 12 Gold Bar. Nethergeld Cuffs: 18 Bolt of Mageweave, 3 Thread, 6 Magenta, 4 Cerulean, 10 Gold Bar, 4 Greater Nether Essence | Gloves: 8 Bolt, 4 Thread, **2 Magenta, 2 Cerulean, 2 Gold Bar**. Sandals: **6 Bolt**, 4 Thread, **6 Magenta, 4 Cerulean, 6 Gold Bar**, 4 Pristine Leather. Waistcord: **4 Bolt**, 4 Thread, **4 Magenta, 4 Cerulean, 6 Gold Bar**. Cuffs: **10 Bolt of Mageweave**, 3 Thread, **4 Magenta, 2 Cerulean, 6 Gold Bar**, no essence. (Recipe spells 1257473, 1257479, 1257466, 1257456 in the Dec 25 database; the note's numbers may be an earlier patch: `config/professions/tailoring.yaml` should be re-checked by its owner) | SOURCED-GAME |
| 10 | gear.yaml:63; note 05:261 | Charstone Dirk: 116 healing, 11 Int | also 2 mp5 (README has it) | SOURCED-GAME |
| 11 | notes-minmax/09 §2b | Timbermaw Hold "not on his sheet" | He is **Unfriendly, -3125** (12,125 short of Honored, where the belt pattern is) | MEASURED (inventory.json reps["576"]) |
| 12 | note 06:124, note 15 §7, README.md:291 context | Devout Gloves "in the bank" | In his bags | MEASURED |
| 13 | note 06:90, :171 and "Notes on the tables" | Wisdom of Ursol and Malefactor's End "item level / req 47" | Wisdom of Ursol 279892: required level 1, item level 57, BoP, 14/5, 10 Int, 4 mp5 only in forest/grassland. Malefactor's End 260218: no required level, item level 62, BoP, unique-equipped, 14 Int, 4 mp5, 6 Sta | SOURCED-GAME |
| 14 | note 05:312 | Lost Researcher's Hood for him | Alliance-only reward; Horde gets Slime-Resistant Shroud (same stats) | SOURCED-GAME |
| 15 | note 05:234 | Naturopathy Footpads "unknown source" | Bind-on-equip drop from The Shaper's Terrace trash (Ravasaur Hunter, Ironhide Ravasaur, Ravasaur Juvenile); also 18 health per 5 s | SOURCED-GAME |
| 16 | note 05:503-505 | Binding of Devout Sandals, Crown, Skirt, Mantle, Robe "not checked"; Mantle source blank | All five bind on pickup; Mantle: Solakar Flamewreath, Blackrock Spire | SOURCED-GAME |
| 17 | README.md:311, route-53-60.md:109, notes 05/06/09 | Reals cap 165 (or disputed) | 250 | SOURCED-GAME |
| 18 | README.md:159, :298; note 06 §2 gate row | T0.5 gate "level 58, Argent Dawn Honored" for step 1 | Step 1: level 58, no reputation listed (two Horde variants); Honored is on the Hallowed Brazier | SOURCED-WEB (weak) + SOURCED-GAME |
| 19 | gear.yaml:86-101 (`use_at` on quest rewards) | Bad Hat 56, Penelope's Rose 55, Lorespinner 57, Fordring's Seal 60, the Hyjal rewards 58-60, Royal Seal 60, Argent Crusader 60, Spirit of Aquementas 56 | None of these items has a required level. The number is the quest's level (Bad Hat: 56, read) or a guess; the level at which each quest can be taken is not in any local source | SOURCED-GAME |
| 20 | gear.yaml:89 | Eye of Orgrimmar from "The Royal Rescue" | Reward of quest **The Princess Saved? (4004)**, Blackrock Depths; 18/18, 7 Int, **2 spell piercing**, no required level | SOURCED-GAME |
| 21 | note 05:249 | Maiden's Circle "18 heal" | 18 damage **and** healing, 7 Int, 6 Spi, item level 61 | SOURCED-GAME |

Not wrong, now confirmed to the number (so the "A-prior" and "B unchecked" marks can go): every other row of notes 05 and 06
(list in `t05.txt` / `t06.txt`), including Rosewine Circle (req 55: 24/8, 6 mp5), Ogreseer Tower Boots (req 54: 26/9, 13 Int,
13 Spi), Boots of the Full Moon (req 57), Band of Mending (req 57; Balnazzar and the Sothos and Jarien chest), Tome of Divine
Right (req 56: 26/9, 6 Int, 4 mp5; Mor Grayhoof), Thaurissan's Royal Scepter (req 55: 22/7, 6 Int, 10 Spi), Masterwork Crimson
Hammer (req 55, BoP: 127/42, 10 Spi, 10 Sta), The Hammer of Grace (req 52: 124/41), Staff of Metanoia (req 57: 135/45, 15 Int,
22 Spi), Torch of Light (req 60, BoE: 17/6, 11 Spi; Enchanting 300; formula drops in The Barrow Deeps), Brilliant Wand (req 55,
BoP: 9/9, 7 Int; Enchanting 275), Greater Eternal Wand (req 55, BoE: 9/9; 275), Dormant Heart of the Mountain (req 50 trinket:
proc +40 healing / 13 damage for 15 s; Enchanting 265; formula from Mother Smolderweb), Wyrmthalak's Shackles (no req: 20/7,
15 Spi; quest Warlord's Command 4903), Funeral Cuffs (req 54: 18/6, 14 Int), Heart of the Fiend, Cloak of the Cosmos, Amplifying
Cloak, Soulwoven Drape, Tooth of Gnarr, Emerald Flame Ring, High Clerist's Seal, Gordok's Handwraps, Crown of Caer Darrow,
Gemburst Circlet, Spiritshroud Leggings, Hand of Edward the Odd (req 57 one-hand mace: 90/90, 13 Int, 10 Spi), Oblivion's Touch.

## 3. Changes to advice

1. **Bad Hat may be reachable now, not at 56.** It has no required level and he already carries two level-48 quests of the
   Azshara fishing chain. Finish them and see whether Kurll offers Deadliest Catch. Gain over Dreamweave Circlet: +16
   healing, +7 Int, +5 Spi (and -9 spell damage: keep the Circlet for Shadow). Item SOURCED-GAME; chain order and
   minimum level STILL UNKNOWN.
2. **Bank Reals to 250, not 165.** 250 buys Drape + Blessed Band + Cinch on the day he reaches 60. Cap SOURCED-GAME;
   prices unchecked. Start at 55 with Show Me the Money! (SOURCED-WEB).
3. **Tonight: Theka's Last Breath from the bank for Rune of the Guard Captain when healing**: +6 mp5 for nothing
   (SOURCED-GAME + MEASURED). Unchanged advice, now checked.
4. **At 54 put on the Devout Gloves (bags, not bank)**: -3 healing on the piece, +18 from the 3-piece line = +15 healing,
   +5 spell damage, +6 Int, +10 Spi, +8 Sta against Dreamweave Gloves (SOURCED-GAME).
5. **For the auction-goal thread: the crafted Conviction pieces are weaker than our notes say** (shoulders 32 healing,
   not 37; gloves 20, not 26) **and two can be worn, not one** (SOURCED-GAME; hover to confirm the "(2)").
6. **Gilded Gloves cost a quarter of the dyes and half the gold the note lists** (2 Magenta, 2 Cerulean, 2 Gold Bar) and
   the pattern is a tradeable world drop: search the house for "Pattern: Gilded Gloves" (SOURCED-GAME). Still breaks the
   Devout trio, so it is a Shadow-swap or a pre-54 piece only.
7. **Do not plan on Wisdom of the Timbermaw as his own craft**: the pattern needs Timbermaw Honored and he is Unfriendly
   (-3125). Swarmtender's Gloves needs only Cenarion Circle Friendly (he is 300/3000); the Footpads need Honored.
8. **T0.5**: Argent Dawn Honored is not needed to start, but it is needed to finish (Hallowed Brazier, 133g base). The
   earlier conclusion stands: step 1 alone loses the Devout 3-piece line (-11 healing for 20g).
9. **Blood of Morphaz reward** (he carries the quest): Blessed Prayer Beads is 11 healing plus a 583-713 heal every
   5 min; it would replace the Jewel of the Guard Captain (8) only outside forest and grassland. Small either way.
10. **Do not look for the Resurgence Rod**: he does not have it.

## 4. In-game checks only he can do

1. Reals: after any level 55+ dungeon boss at 55, look in the bags for a Tarnished Undermine Real; hover it and read
   "Unique (250)". At 53-54, note whether one ever drops (Sunken Temple, Blackmaw Hold).
2. At Pix Xizzix (Booty Bay): hover Drape of Recovery, Blessed Band of Light, Penitent's Cinch, Serenity Field and read
   the price line of each.
3. Azshara, Valormok: turn in Gettin' Buzzed and Winter Frontier Fishery; does Kurll then offer Deadliest Catch at 53?
4. Any Horde battleground quartermaster: hover Premier Silken Hood; read the "Requires" line (rank or standing) and the price.
5. Kelm Hargunth (the Barrens, Warsong vendor): hover Battle Healer's Cloak (level 48) and Dryad's Wrist Bindings
   (level 50); read the "Requires" line and the price.
6. Mokvar (Grommash Hold) at 58: read An Earnest Proposition's requirements; is any reputation named?
7. Tailoring window: open Gilded Gloves (if known) or hover Pattern: Gilded Gloves; read the reagents (2 or 4 of each dye and Gold Bar?).
8. Auction house: hover a crafted "Pauldrons of Conviction"; read the "Unique-Equipped: ... (N)" line.
9. Dala Fairmaw (Mount Hyjal, at 55+): hover Barkskin Baubles; read the standing it needs.

## 5. TOOLTIPS WANTED (Wowhead Forever)

- item 226404 Tarnished Undermine Real: the "Unique (N)" line (data says 250).
- item 273926 Pauldrons of Conviction (crafted): the unique-equipped line and its number (data says 2); stats 32/11, 11 Int, 13 Spi.
- item 272649 Premier Silken Hood and item 273434 Premier Warlord's Silken Cowl: any "Requires rank" line; "Sold by" cost.
- items 19312 Lei of the Lifegiver, 19595 / 19596 Dryad's Wrist Bindings, 19526 / 19527 Battle Healer's Cloak, 274417 Barkskin Baubles: required standing and cost.
- items 272394, 272407, 272413, 272439: the cost in Reals (the "Sold by" tab of Pix Xizzix, npc 227853).
- item 254683 Pattern: Stormcloth Vest and item 15802 Mooncloth Boots: "Dropped by / Sold by" and the recipe's skill.
- quest 91611 Deadliest Catch: the "Requires level" and "Series" boxes of the full quest page (the tooltip shows only level 56).
- quest An Earnest Proposition, Horde priest variant (the id is one of the Forever variants beside 97411 and 8919): required level and reputation.
- item 20717 Desert Bloom Gloves (51 healing, quest Armaments of War 8379, Silithus): is that quest available in Forever now?
- item 22014 Hallowed Brazier: price at Honored.

## 6. Config and code corrections (describe only)

| File | Field | Old | New | Grade |
|---|---|---|---|---|
| config/gear.yaml:51 | Devout Bracers `where` | "Scholomance drop, ..." | "Stratholme trash drop, ..." | SOURCED-GAME |
| config/gear.yaml:52 | Devout Belt `where` | "Stratholme drop, ..." | "Blackrock Spire trash drop, ..." | SOURCED-GAME |
| config/gear.yaml:53 | Devout Gloves `where` | "Scholomance drop, ..." | "Stratholme, Archivist Galford, ..." | SOURCED-GAME |
| config/gear.yaml:49-50 | comment | "the chain starts at 58 with Mokvar, Orgrimmar, 20g + 80g for those two steps). 3 Devout pieces: +18 healing" | "the chain starts at 58 with Mokvar: 20g and 15 Silithus Venom Samples for step 1 (outof.games, unchecked for the priest variant); later costs unchecked). 3 Devout pieces: +18 damage and healing" | WEB (weak) / GAME |
| config/gear.yaml:63 | Charstone Dirk | `int: 11` | add `mp5: 2` | SOURCED-GAME |
| config/gear.yaml:64 | Embrace of the Wind Serpent | `spi: 30`, "Shade of Hakkar" | add `int: 10`; boss "Avatar of Hakkar" | SOURCED-GAME |
| config/gear.yaml:84 | Resurgence Rod | `slot: weapon` with no note | add `extra: "two-hand staff; 11 hp5"` | SOURCED-GAME |
| config/gear.yaml:86 | Bad Hat `use_at` | 56 | keep 56 only as "quest level 56 (tooltip); the item has no required level" in `extra`; add 12 spell damage | GAME / TOOLTIP |
| config/gear.yaml:89 | Eye of Orgrimmar `where` | "The Royal Rescue ..." | "The Princess Saved? (quest 4004), the end of Thrall's chain in Blackrock Depths" | SOURCED-GAME |
| config/gear.yaml:95 | Elderwild Construction Hammer | `healing: 68`, `use_at: 60` | 68 damage and healing, 10 Int, 4 Spi, 8 Sta; item required level 1 (item level 60) | SOURCED-GAME |
| config/gear.yaml:96 | Ring of Nature's Cycles | `spi: 14` | add `extra: "9 hp5"` | SOURCED-GAME |
| config/gear.yaml:103 | comment | "(one per level 55+ dungeon boss a day, after Show Me the Money!)" | "(carry cap 250; Show Me the Money! needs level 55 and one Real; drop rules are guide claims)" | GAME / WEB |
| config/gear.yaml:111 | Nethergeld Cuffs | `int: 7` | add `spi: 5` | SOURCED-GAME |
| config/gear.yaml:112 | Gilded Waistcord | no stats | add `int: 9` | SOURCED-GAME |
| config/gear.yaml:113 | Gilded Gloves `where` | "pattern drops (sells for about 0.4g)" | "pattern is a tradeable world drop" | SOURCED-GAME |
| config/gear.yaml:114 | Gilded Sandals | no stats | add `int: 9` | SOURCED-GAME |
| config/gear.yaml (Bracer - Healing Power, line 133) | `formula` | "vendor, Argent Dawn" | "vendor, Argent Dawn Revered" | SOURCED-GAME (tooltips items["19447"].g) |
| config/gear.yaml (new rows worth having) | - | - | Burst of Knowledge (trinket, req 53, 8 mp5, BRD Flamelash); Wand of Eternal Light (wand, req 52, 9 healing, 6 Int, 2 mp5, BRD); Soot Encrusted Footwear (feet, req 51, 20 healing, 9 Int, 14 Spi, BRD Panzor); Earthenweave Boots (feet, req 49, 26 healing, 11 Spi, ah); Earthenweave Gloves (hands, req 47, 26, 11 Spi, ah); Earthenweave Crown (head, req 56, 40, 18 Spi, ah); Mindtap Talisman (trinket, req 56, 6 mp5, DM West Kalendris); Rosewine Circle (ring, req 55, 24 healing, 6 mp5, LBRS Urok); Ogreseer Tower Boots (feet, req 54, 26, 13 Int, 13 Spi, LBRS Magus); Heart of the Fiend (neck, req 56, 22, 10 Spi, Scholomance Kirtonos); Quel'dorai Channeling Rod (staff, req 53, 124, 18 Int, 8 Spi, 8 mp5, DM East Lethtendris) | SOURCED-GAME |
| config/professions/tailoring.yaml:294, :338 (and the Gilded Sandals / Waistcord rows) | reagents | :294 Nethergeld Cuffs {Bolt of Mageweave: 18, Magenta Dye: 6, Cerulean Dye: 4, Gold Bar: 10, Greater Nether Essence: 4}; :338 Gilded Gloves {Magenta Dye: 4, Cerulean Dye: 4, Gold Bar: 4} | as in §2 row 9 (Dec 25 sim database; the file's numbers may be from an earlier build, so one in-game look at the recipe settles it) | SOURCED-GAME |
| src/wowgold/gear.py + addon reader | per-item `healing` from the tooltip | adds set-bonus lines that are not active (Devout pieces read 29) | count only the item's own equip line; add the set line once, and only when the tooltip marks it active | MEASURED + SOURCED-GAME |
| research/priest/README.md:159, :298, :303, :311 | see §1 rows 1, 9, 13 | | | |
| research/priest/route-53-60.md:109 | "The Reals cap: 165 (Method) or 250 (ConquestCapped)" | | "The Reals cap is 250 (the item's own row)" | SOURCED-GAME |

## 7. His synced gear (task 6)

Worn at Dec 25 23:12 UTC (MEASURED), with the database's numbers: Dreamweave Circlet 21/21, 10 Int, 12 Spi · Glowing Eye of
Mordresh 20/7, 8 Int · Rotgrip Mantle 13/13, 18 Int · Deep Woodlands Cloak 12/12, 9 Int, 6 Sta · Dreamweave Vest 18/18, 9 Int,
14 Spi · Devout Bracers 11/4, 8 Int, 10 Spi · Dreamweave Gloves 18/18, 4 Int, 7 Spi · Devout Belt 11/4, 20 Int, 9 Spi ·
Dalewind Trousers 9 Int, 25 Spi · Abjurer's Boots of the Channeler (addon: 6) · Bloodmaster's Ring 9/9, 6 Int, 7 Sta · Band of
Crimson Light 18/6, 3 spell piercing · Jewel of the Guard Captain 8/8, 0.5% crit (tripled in forest and grassland) · Rune of the
Guard Captain 14 attack power, 0.7% hit · Charstone Dirk 116/38, 11 Int, 2 mp5 · Opulent Scepter of the Channeler (addon: 5) ·
Glowstar Rod of the Elder (addon: 3). Item healing 289; two Devout pieces, so no set line.

Held items that beat a worn one for healing, by the data:
- **Theka's Last Breath (bank)**, level 42: 6 mp5 against Rune of the Guard Captain (nothing for healing). Wearable now.
- **Devout Gloves (bags)**, level 54: see §3 item 4. Not wearable at 53.
- Nothing else he holds is wearable gear for a healer (the bank's other equippables are Carrot on a Stick and a fishing pole).
He holds no Reals. Reputations that matter here: Argent Dawn Neutral 550, Cenarion Circle Neutral 300, Thorium Brotherhood
Neutral 100, Timbermaw Hold Unfriendly -3125; honor 23 of a 25,000 cap.

## 8. Best before raids, per slot, at 55, 58 and 60 (stats only; no weighting)

How to read it. Pool: every phase-1 item in db.json a Horde priest can wear with healing or mp5, no random suffix, not from a
raid zone (The Barrow Deeps, Hyjal Summit, Onyxia's Lair), not PvP rank gear, not Revered or Exalted reputation gear (those
are in §1 rows 40-43). "top by healing" = the three largest healing numbers he could wear at that level. "also" = up to four
more that no other item in the pool matches or beats on all of healing, Int, Spi, mp5 and crit at once (so the Int, Spirit and
mp5 choices are visible without a weight). An item with no required level is listed from the level where its item level is
within 5; Virtuous pieces from 58 (the chain's start). Use effects, set lines and area bonuses are not in the numbers.
All rows SOURCED-GAME. **No row in the table lacks a source**; the only healer items with no source in the data are the two
staves Bough of the World Tree (266152) and Taldramir, the Whispering Wood (266153, legendary), left out as STILL UNKNOWN
source, and Orb of the Darkmoon (quest zone missing). Flags: **Desert Bloom Gloves** (quest Armaments of War, Silithus) and
the level-1 epic **Cauterizing Band** (288930, world drop) are in the data as obtainable now; neither is confirmed by any
other source: unchecked. Mooncloth Boots: recipe skill not in data. Battleground vendor pieces (Kelm Hargunth, Alterac
Valley) are in the pool because the item rows carry no standing; the vendor may ask for one.

### head, level 55
- [top by healing] Cassandra's Grace (13102) req 42 il47 rare BoE | heal 44/dmg 15 Int 0 Spi 9 mp5 0 crit 0% Sta 7 | world drop (BoE: auction house)
- [top by healing] Bad Hat (260212) req none il56 rare BoP | heal 37/dmg 12 Int 17 Spi 17 mp5 0 crit 0% Sta 0 | quest: Deadliest Catch (91611), Azshara
- [top by healing] Holy Shroud (2721) req 27 il32 rare BoE | heal 33/dmg 11 Int 0 Spi 6 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)

### head, level 58
- [top by healing] Mooncloth Circlet (14140) req 57 il62 rare BoE | heal 51/dmg 17 Int 0 Spi 15 mp5 0 crit 0% Sta 13 | crafted: Tailoring 280
- [top by healing] Cassandra's Grace (13102) req 42 il47 rare BoE | heal 44/dmg 15 Int 0 Spi 9 mp5 0 crit 0% Sta 7 | world drop (BoE: auction house)
- [top by healing] Earthenweave Crown (254137) req 56 il61 unco BoE | heal 40/dmg 14 Int 0 Spi 18 mp5 0 crit 0% Sta 0 | crafted: Tailoring 260
- [also (not beaten on every stat)] Bad Hat (260212) req none il56 rare BoP | heal 37/dmg 12 Int 17 Spi 17 mp5 0 crit 0% Sta 0 | quest: Deadliest Catch (91611), Azshara
- [also (not beaten on every stat)] Virtuous Crown (226947) req none il60 epic BoP | heal 33/dmg 11 Int 17 Spi 16 mp5 0 crit 1% Sta 16 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Slime-Resistant Shroud (279932) req 1 il62 rare BoP | heal 29/dmg 10 Int 19 Spi 0 mp5 0 crit 0% Sta 16 natR11 | quest: Essence of Seeping Slimes (97049), The Shaper's Terrace

### head, level 60
- [top by healing] Mooncloth Circlet (14140) req 57 il62 rare BoE | heal 51/dmg 17 Int 0 Spi 15 mp5 0 crit 0% Sta 13 | crafted: Tailoring 280
- [top by healing] Cassandra's Grace (13102) req 42 il47 rare BoE | heal 44/dmg 15 Int 0 Spi 9 mp5 0 crit 0% Sta 7 | world drop (BoE: auction house)
- [top by healing] Earthenweave Crown (254137) req 56 il61 unco BoE | heal 40/dmg 14 Int 0 Spi 18 mp5 0 crit 0% Sta 0 | crafted: Tailoring 260
- [also (not beaten on every stat)] Bad Hat (260212) req none il56 rare BoP | heal 37/dmg 12 Int 17 Spi 17 mp5 0 crit 0% Sta 0 | quest: Deadliest Catch (91611), Azshara
- [also (not beaten on every stat)] Virtuous Crown (226947) req none il60 epic BoP | heal 33/dmg 11 Int 17 Spi 16 mp5 0 crit 1% Sta 16 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Slime-Resistant Shroud (279932) req 1 il62 rare BoP | heal 29/dmg 10 Int 19 Spi 0 mp5 0 crit 0% Sta 16 natR11 | quest: Essence of Seeping Slimes (97049), The Shaper's Terrace

### neck, level 55
- [top by healing] Glowing Eye of Mordresh (10769) req 36 il41 rare BoP | heal 20/dmg 7 Int 8 Spi 0 mp5 0 crit 0% Sta 0 | drop: Mordresh Fire Eye, Razorfen Downs
- [top by healing] Jeweled Amulet of Cainwyn (1443) req 55 il60 epic BoE | heal 18/dmg 6 Int 18 Spi 10 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [top by healing] Gemshard Heart (17707) req 49 il54 rare BoP | heal 15/dmg 5 Int 9 Spi 0 mp5 0 crit 0% Sta 10 | drop: Princess Theradras, Maraudon
- [also (not beaten on every stat)] Dragon's Eye (10829) req 51 il56 rare BoP | heal 13/dmg 4 Int 0 Spi 15 mp5 0 crit 0% Sta 0 | drop: Shade of Eranikus, The Temple of Atal'Hakkar

### neck, level 58
- [top by healing] Animated Chain Necklace (18723) req 57 il62 rare BoP | heal 33/dmg 11 Int 0 Spi 7 mp5 0 crit 0% Sta 8 | drop: Ramstein the Gorger, Stratholme
- [top by healing] Heart of the Fiend (13960) req 56 il61 rare BoP | heal 22/dmg 7 Int 0 Spi 10 mp5 0 crit 0% Sta 10 | drop: Kirtonos the Herald, Scholomance
- [top by healing] Glowing Eye of Mordresh (10769) req 36 il41 rare BoP | heal 20/dmg 7 Int 8 Spi 0 mp5 0 crit 0% Sta 0 | drop: Mordresh Fire Eye, Razorfen Downs

### neck, level 60
- [top by healing] Animated Chain Necklace (18723) req 57 il62 rare BoP | heal 33/dmg 11 Int 0 Spi 7 mp5 0 crit 0% Sta 8 | drop: Ramstein the Gorger, Stratholme
- [top by healing] Heart of the Fiend (13960) req 56 il61 rare BoP | heal 22/dmg 7 Int 0 Spi 10 mp5 0 crit 0% Sta 10 | drop: Kirtonos the Herald, Scholomance
- [top by healing] Orb of the Darkmoon (19426) req 60 il65 epic BoP | heal 22/dmg 22 Int 0 Spi 8 mp5 0 crit 0% Sta 11 | quest: 1200 Tickets - Orb of the Darkmoon (7940), zone not in data
- [also (not beaten on every stat)] Glowing Eye of Mordresh (10769) req 36 il41 rare BoP | heal 20/dmg 7 Int 8 Spi 0 mp5 0 crit 0% Sta 0 | drop: Mordresh Fire Eye, Razorfen Downs

### shoulder, level 55
- [top by healing] Mantle of Lost Hope (22234) req 48 il53 rare BoP | heal 26/dmg 9 Int 11 Spi 0 mp5 4 crit 0% Sta 5 | drop: Lord Roccor, Blackrock Depths
- [top by healing] Nethergeld Shoulders (254049) req 42 il47 rare BoP | heal 26/dmg 9 Int 8 Spi 6 mp5 0 crit 0% Sta 8 | crafted: Tailoring 195
- [top by healing] Earthenweave Mantle (254119) req 52 il57 unco BoE | heal 26/dmg 9 Int 0 Spi 12 mp5 0 crit 0% Sta 0 | crafted: Tailoring 240
- [also (not beaten on every stat)] Inquisitor's Shawl (19507) req 37 il42 rare BoP | heal 22/dmg 7 Int 13 Spi 0 mp5 0 crit 0% Sta 0 | drop: High Inquisitor Fairbanks, Scarlet Monastery

### shoulder, level 58
- [top by healing] Mooncloth Shoulders (14139) req 56 il61 rare BoE | heal 37/dmg 13 Int 0 Spi 11 mp5 0 crit 0% Sta 9 | crafted: Tailoring 275
- [top by healing] Mantle of Lost Hope (22234) req 48 il53 rare BoP | heal 26/dmg 9 Int 11 Spi 0 mp5 4 crit 0% Sta 5 | drop: Lord Roccor, Blackrock Depths
- [top by healing] Nethergeld Shoulders (254049) req 42 il47 rare BoP | heal 26/dmg 9 Int 8 Spi 6 mp5 0 crit 0% Sta 8 | crafted: Tailoring 195
- [also (not beaten on every stat)] Virtuous Mantle (226951) req none il65 rare BoP | heal 22/dmg 7 Int 13 Spi 12 mp5 0 crit 0% Sta 12 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Earthenweave Mantle (254119) req 52 il57 unco BoE | heal 26/dmg 9 Int 0 Spi 12 mp5 0 crit 0% Sta 0 | crafted: Tailoring 240

### shoulder, level 60
- [top by healing] Mooncloth Shoulders (14139) req 56 il61 rare BoE | heal 37/dmg 13 Int 0 Spi 11 mp5 0 crit 0% Sta 9 | crafted: Tailoring 275
- [top by healing] Pauldrons of Conviction (273926) req 60 il60 epic BoE | heal 32/dmg 11 Int 11 Spi 13 mp5 0 crit 0% Sta 15 natR7 | crafted: Tailoring 300 | set Vestments of Conviction | unique-equipped family 708 (max 2)
- [top by healing] Mantle of Lost Hope (22234) req 48 il53 rare BoP | heal 26/dmg 9 Int 11 Spi 0 mp5 4 crit 0% Sta 5 | drop: Lord Roccor, Blackrock Depths
- [also (not beaten on every stat)] Virtuous Mantle (226951) req none il65 rare BoP | heal 22/dmg 7 Int 13 Spi 12 mp5 0 crit 0% Sta 12 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous

### back, level 55
- [top by healing] Battle Healer's Cloak (19527) req 48 il53 rare BoP | heal 22/dmg 7 Int 0 Spi 6 mp5 0 crit 0% Sta 9 | vendor: Kelm Hargunth, The Barrens
- [top by healing] Battle Healer's Cloak (19528) req 38 il43 rare BoP | heal 18/dmg 6 Int 0 Spi 5 mp5 0 crit 0% Sta 8 | vendor: Kelm Hargunth, The Barrens
- [top by healing] Raincaster Drape (12110) req none il58 unco BoP | heal 16/dmg 5 Int 0 Spi 7 mp5 0 crit 0.5% Sta 0 | quest: The Rise of the Machines (4063), Blackrock Depths
- [also (not beaten on every stat)] Spritecaster Cape (11623) req 47 il52 rare BoP | heal 14/dmg 14 Int 6 Spi 6 mp5 0 crit 0% Sta 5 | drop: Houndmaster Grebmar, Blackrock Depths
- [also (not beaten on every stat)] Wisdom of Ursol (279892) req 1 il57 unco BoP | heal 14/dmg 5 Int 10 Spi 0 mp5 0 crit 0% Sta 0 | quest: The Twin Bears (92066), Blackmaw Hold

### back, level 58
- [top by healing] Hide of the Wild (18510) req 57 il62 epic BoE | heal 42/dmg 14 Int 10 Spi 0 mp5 0 crit 0% Sta 8 | crafted: Leatherworking 300
- [top by healing] Battle Healer's Cloak (19526) req 58 il63 rare BoP | heal 26/dmg 9 Int 0 Spi 8 mp5 0 crit 0% Sta 11 | vendor: Kelm Hargunth, The Barrens
- [top by healing] Battle Healer's Cloak (19527) req 48 il53 rare BoP | heal 22/dmg 7 Int 0 Spi 6 mp5 0 crit 0% Sta 9 | vendor: Kelm Hargunth, The Barrens

### back, level 60
- [top by healing] Hide of the Wild (18510) req 57 il62 epic BoE | heal 42/dmg 14 Int 10 Spi 0 mp5 0 crit 0% Sta 8 | crafted: Leatherworking 300
- [top by healing] Drape of Recovery (272413) req 60 il65 rare BoP | heal 31/dmg 10 Int 0 Spi 0 mp5 4 crit 0% Sta 8 | vendor: Pix Xizzix, Stranglethorn Vale
- [top by healing] Battle Healer's Cloak (19526) req 58 il63 rare BoP | heal 26/dmg 9 Int 0 Spi 8 mp5 0 crit 0% Sta 11 | vendor: Kelm Hargunth, The Barrens

### chest, level 55
- [top by healing] Stormcloth Vest (10020) req 40 il45 unco BoE | heal 58/dmg 10 Int 0 Spi 8 mp5 0 crit 0% Sta 8 | crafted: Tailoring 190 | set Stormcloth Regalia
- [top by healing] Earthenweave Vest (254121) req 54 il59 unco BoE | heal 40/dmg 14 Int 0 Spi 17 mp5 0 crit 0% Sta 0 | crafted: Tailoring 250
- [top by healing] Embrace of the Wind Serpent (12462) req 50 il55 epic BoP | heal 33/dmg 11 Int 10 Spi 30 mp5 0 crit 0% Sta 0 natR10 | drop: Avatar of Hakkar, The Temple of Atal'Hakkar
- [also (not beaten on every stat)] Robes of Insight (940) req 42 il47 epic BoE | heal 33/dmg 11 Int 24 Spi 0 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)

### chest, level 58
- [top by healing] Truefaith Vestments (14154) req 57 il62 epic BoP | heal 73/dmg 25 Int 0 Spi 16 mp5 0 crit 0% Sta 14 | crafted: Tailoring 295
- [top by healing] Stormcloth Vest (10020) req 40 il45 unco BoE | heal 58/dmg 10 Int 0 Spi 8 mp5 0 crit 0% Sta 8 | crafted: Tailoring 190 | set Stormcloth Regalia
- [top by healing] Robes of the Exalted (13346) req 58 il63 rare BoP | heal 40/dmg 13 Int 8 Spi 25 mp5 0 crit 0% Sta 0 | drop: Baron Rivendare, Stratholme

### chest, level 60
- [top by healing] Truefaith Vestments (14154) req 57 il62 epic BoP | heal 73/dmg 25 Int 0 Spi 16 mp5 0 crit 0% Sta 14 | crafted: Tailoring 295
- [top by healing] Stormcloth Vest (10020) req 40 il45 unco BoE | heal 58/dmg 10 Int 0 Spi 8 mp5 0 crit 0% Sta 8 | crafted: Tailoring 190 | set Stormcloth Regalia
- [top by healing] Robes of the Exalted (13346) req 58 il63 rare BoP | heal 40/dmg 13 Int 8 Spi 25 mp5 0 crit 0% Sta 0 | drop: Baron Rivendare, Stratholme

### wrist, level 55
- [top by healing] Earthenweave Cuffs (254131) req 55 il60 unco BoE | heal 22/dmg 8 Int 0 Spi 10 mp5 0 crit 0% Sta 0 | crafted: Tailoring 255
- [top by healing] Wyrmthalak's Shackles (13958) req none il60 rare BoP | heal 20/dmg 7 Int 0 Spi 15 mp5 0 crit 0% Sta 0 | quest: Warlord's Command (4903), Blackrock Spire
- [top by healing] Verek's Loyal Wraps (276884) req 51 il56 rare BoP | heal 20/dmg 7 Int 0 Spi 14 mp5 0 crit 0% Sta 0 | drop: Verek, Blackrock Depths
- [also (not beaten on every stat)] Funeral Cuffs (12626) req 54 il59 rare BoP | heal 18/dmg 6 Int 14 Spi 0 mp5 0 crit 0% Sta 0 shaR7 | drop: Shadow Hunter Vosh'gajin, Blackrock Spire
- [also (not beaten on every stat)] Dryad's Wrist Bindings (19596) req 50 il55 epic BoP | heal 20/dmg 20 Int 6 Spi 6 mp5 0 crit 0% Sta 7 | vendor: Kelm Hargunth, The Barrens
- [also (not beaten on every stat)] Nethergeld Cuffs (254061) req 45 il50 rare BoP | heal 20/dmg 7 Int 7 Spi 5 mp5 0 crit 0% Sta 7 | crafted: Tailoring 205

### wrist, level 58
- [top by healing] Earthenweave Cuffs (254131) req 55 il60 unco BoE | heal 22/dmg 8 Int 0 Spi 10 mp5 0 crit 0% Sta 0 | crafted: Tailoring 255
- [top by healing] Wyrmthalak's Shackles (13958) req none il60 rare BoP | heal 20/dmg 7 Int 0 Spi 15 mp5 0 crit 0% Sta 0 | quest: Warlord's Command (4903), Blackrock Spire
- [top by healing] Verek's Loyal Wraps (276884) req 51 il56 rare BoP | heal 20/dmg 7 Int 0 Spi 14 mp5 0 crit 0% Sta 0 | drop: Verek, Blackrock Depths
- [also (not beaten on every stat)] Virtuous Bracers (226949) req none il65 rare BoP | heal 18/dmg 6 Int 9 Spi 11 mp5 0 crit 0% Sta 8 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Funeral Cuffs (12626) req 54 il59 rare BoP | heal 18/dmg 6 Int 14 Spi 0 mp5 0 crit 0% Sta 0 shaR7 | drop: Shadow Hunter Vosh'gajin, Blackrock Spire
- [also (not beaten on every stat)] Dryad's Wrist Bindings (19596) req 50 il55 epic BoP | heal 20/dmg 20 Int 6 Spi 6 mp5 0 crit 0% Sta 7 | vendor: Kelm Hargunth, The Barrens
- [also (not beaten on every stat)] Nethergeld Cuffs (254061) req 45 il50 rare BoP | heal 20/dmg 7 Int 7 Spi 5 mp5 0 crit 0% Sta 7 | crafted: Tailoring 205

### wrist, level 60
- [top by healing] Dryad's Wrist Bindings (19595) req 60 il65 epic BoP | heal 22/dmg 22 Int 8 Spi 7 mp5 0 crit 0% Sta 8 | vendor: Kelm Hargunth, The Barrens
- [top by healing] Earthenweave Cuffs (254131) req 55 il60 unco BoE | heal 22/dmg 8 Int 0 Spi 10 mp5 0 crit 0% Sta 0 | crafted: Tailoring 255
- [top by healing] Wyrmthalak's Shackles (13958) req none il60 rare BoP | heal 20/dmg 7 Int 0 Spi 15 mp5 0 crit 0% Sta 0 | quest: Warlord's Command (4903), Blackrock Spire
- [also (not beaten on every stat)] Virtuous Bracers (226949) req none il65 rare BoP | heal 18/dmg 6 Int 9 Spi 11 mp5 0 crit 0% Sta 8 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Funeral Cuffs (12626) req 54 il59 rare BoP | heal 18/dmg 6 Int 14 Spi 0 mp5 0 crit 0% Sta 0 shaR7 | drop: Shadow Hunter Vosh'gajin, Blackrock Spire

### hands, level 55
- [top by healing] Hands of the Exalted Herald (12554) req 54 il59 rare BoP | heal 31/dmg 10 Int 13 Spi 12 mp5 0 crit 0% Sta 0 | drop: Princess Moira Bronzebeard , Blackrock Depths
- [top by healing] Gilded Gloves (254095) req 50 il55 rare BoP | heal 29/dmg 10 Int 10 Spi 8 mp5 0 crit 0% Sta 9 | crafted: Tailoring 235
- [top by healing] Earthenweave Gloves (254075) req 47 il52 unco BoE | heal 26/dmg 9 Int 0 Spi 11 mp5 0 crit 0% Sta 0 | crafted: Tailoring 215
- [also (not beaten on every stat)] Freewind Gloves (15858) req none il59 unco BoP | heal 20/dmg 7 Int 0 Spi 14 mp5 2 crit 0% Sta 0 | quest: Bijou's Reconnaissance Report (4983), Blackrock Spire
- [also (not beaten on every stat)] Jumanza Grips (18083) req 43 il48 rare BoP | heal 18/dmg 6 Int 7 Spi 0 mp5 4 crit 0% Sta 10 | drop: Witch Doctor Zum'rah, Zul'Farrak
- [also (not beaten on every stat)] Gordok's Handwraps (18369) req none il60 rare BoP | heal 20/dmg 7 Int 0 Spi 10 mp5 0 crit 1% Sta 10 | quest: Unfinished Gordok Business (1318), Dire Maul; quest: Unfinished Gordok Business (7703), Dire Maul

### hands, level 58
- [top by healing] Desert Bloom Gloves (20717) req none il63 rare BoP | heal 51/dmg 17 Int 5 Spi 5 mp5 0 crit 0% Sta 5 | quest: Armaments of War (8379), Silithus
- [top by healing] Mooncloth Gloves (18409) req 57 il62 rare BoE | heal 33/dmg 11 Int 16 Spi 0 mp5 0 crit 0% Sta 9 | crafted: Tailoring 280
- [top by healing] Hands of the Exalted Herald (12554) req 54 il59 rare BoP | heal 31/dmg 10 Int 13 Spi 12 mp5 0 crit 0% Sta 0 | drop: Princess Moira Bronzebeard , Blackrock Depths

### hands, level 60
- [top by healing] Desert Bloom Gloves (20717) req none il63 rare BoP | heal 51/dmg 17 Int 5 Spi 5 mp5 0 crit 0% Sta 5 | quest: Armaments of War (8379), Silithus
- [top by healing] Mooncloth Gloves (18409) req 57 il62 rare BoE | heal 33/dmg 11 Int 16 Spi 0 mp5 0 crit 0% Sta 9 | crafted: Tailoring 280
- [top by healing] Hands of the Exalted Herald (12554) req 54 il59 rare BoP | heal 31/dmg 10 Int 13 Spi 12 mp5 0 crit 0% Sta 0 | drop: Princess Moira Bronzebeard , Blackrock Depths

### waist, level 55
- [top by healing] Wisdom of the Timbermaw (19047) req 53 il58 rare BoE | heal 31/dmg 11 Int 14 Spi 9 mp5 0 crit 0% Sta 0 | crafted: Tailoring 255
- [top by healing] Whipvine Cord (18327) req 54 il59 rare BoP | heal 29/dmg 10 Int 9 Spi 0 mp5 6 crit 0% Sta 0 | drop: Alzzin the Wildshaper, Dire Maul
- [top by healing] Gilded Waistcord (254081) req 47 il52 rare BoP | heal 29/dmg 10 Int 9 Spi 0 mp5 0 crit 0% Sta 12 | crafted: Tailoring 215
- [also (not beaten on every stat)] Dawnspire Cord (12466) req 48 il53 rare BoP | heal 18/dmg 6 Int 19 Spi 0 mp5 0 crit 0% Sta 0 | drop: Dreamscythe, The Temple of Atal'Hakkar; drop: Weaver, The Temple of Atal'Hakkar; drop: Hazzas, The Temple of Atal'Hakkar; drop: Morphaz, The Temple of Atal'Hakkar
- [also (not beaten on every stat)] Earthenweave Cord (254077) req 47 il52 unco BoE | heal 26/dmg 9 Int 0 Spi 11 mp5 0 crit 0% Sta 0 | crafted: Tailoring 215

### waist, level 58
- [top by healing] Wisdom of the Timbermaw (19047) req 53 il58 rare BoE | heal 31/dmg 11 Int 14 Spi 9 mp5 0 crit 0% Sta 0 | crafted: Tailoring 255
- [top by healing] Whipvine Cord (18327) req 54 il59 rare BoP | heal 29/dmg 10 Int 9 Spi 0 mp5 6 crit 0% Sta 0 | drop: Alzzin the Wildshaper, Dire Maul
- [top by healing] Gilded Waistcord (254081) req 47 il52 rare BoP | heal 29/dmg 10 Int 9 Spi 0 mp5 0 crit 0% Sta 12 | crafted: Tailoring 215
- [also (not beaten on every stat)] Virtuous Belt (226948) req none il65 rare BoP | heal 20/dmg 7 Int 13 Spi 12 mp5 2 crit 0% Sta 12 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Dawnspire Cord (12466) req 48 il53 rare BoP | heal 18/dmg 6 Int 19 Spi 0 mp5 0 crit 0% Sta 0 | drop: Dreamscythe, The Temple of Atal'Hakkar; drop: Weaver, The Temple of Atal'Hakkar; drop: Hazzas, The Temple of Atal'Hakkar; drop: Morphaz, The Temple of Atal'Hakkar
- [also (not beaten on every stat)] Belt of the Archmage (18405) req 57 il62 epic BoE | heal 20/dmg 20 Int 16 Spi 0 mp5 0 crit 1% Sta 10 | crafted: Tailoring 295
- [also (not beaten on every stat)] Earthenweave Cord (254077) req 47 il52 unco BoE | heal 26/dmg 9 Int 0 Spi 11 mp5 0 crit 0% Sta 0 | crafted: Tailoring 215

### waist, level 60
- [top by healing] Wisdom of the Timbermaw (19047) req 53 il58 rare BoE | heal 31/dmg 11 Int 14 Spi 9 mp5 0 crit 0% Sta 0 | crafted: Tailoring 255
- [top by healing] Whipvine Cord (18327) req 54 il59 rare BoP | heal 29/dmg 10 Int 9 Spi 0 mp5 6 crit 0% Sta 0 | drop: Alzzin the Wildshaper, Dire Maul
- [top by healing] Gilded Waistcord (254081) req 47 il52 rare BoP | heal 29/dmg 10 Int 9 Spi 0 mp5 0 crit 0% Sta 12 | crafted: Tailoring 215
- [also (not beaten on every stat)] Virtuous Belt (226948) req none il65 rare BoP | heal 20/dmg 7 Int 13 Spi 12 mp5 2 crit 0% Sta 12 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Penitent's Cinch (272394) req 60 il60 epic BoP | heal 23/dmg 8 Int 0 Spi 24 mp5 0 crit 0% Sta 14 | vendor: Pix Xizzix, Stranglethorn Vale
- [also (not beaten on every stat)] Magician's Cord (272393) req 60 il60 epic BoP | heal 19/dmg 19 Int 24 Spi 0 mp5 0 crit 0% Sta 12 | vendor: Pix Xizzix, Stranglethorn Vale
- [also (not beaten on every stat)] Belt of the Archmage (18405) req 57 il62 epic BoE | heal 20/dmg 20 Int 16 Spi 0 mp5 0 crit 1% Sta 10 | crafted: Tailoring 295

### legs, level 55
- [top by healing] Senior Designer's Pantaloons (11841) req 50 il55 rare BoP | heal 37/dmg 12 Int 7 Spi 18 mp5 0 crit 0% Sta 8 | drop: Fineous Darkvire, Blackrock Depths; drop: General Angerforge, Blackrock Depths
- [top by healing] Earthenweave Leggings (254125) req 53 il58 unco BoE | heal 37/dmg 13 Int 0 Spi 16 mp5 0 crit 0% Sta 0 | crafted: Tailoring 245
- [top by healing] Mooncloth Leggings (14137) req 53 il58 rare BoE | heal 31/dmg 11 Int 0 Spi 21 mp5 0 crit 0% Sta 12 | crafted: Tailoring 245
- [also (not beaten on every stat)] Hippogryph Down Leggings (284847) req 45 il50 unco BoE | heal 23/dmg 7 Int 16 Spi 0 mp5 0 crit 0% Sta 0 | drop: Antilus the Soarer, Feralas
- [also (not beaten on every stat)] Skyshroud Leggings (13170) req 55 il60 rare BoP | heal 30/dmg 30 Int 12 Spi 0 mp5 0 crit 0% Sta 11 | drop: Highlord Omokk, Blackrock Spire

### legs, level 58
- [top by healing] Padre's Trousers (18386) req 56 il61 rare BoP | heal 37/dmg 12 Int 20 Spi 0 mp5 7 crit 0% Sta 0 | drop: Illyanna Ravenoak, Dire Maul
- [top by healing] Senior Designer's Pantaloons (11841) req 50 il55 rare BoP | heal 37/dmg 12 Int 7 Spi 18 mp5 0 crit 0% Sta 8 | drop: Fineous Darkvire, Blackrock Depths; drop: General Angerforge, Blackrock Depths
- [top by healing] Earthenweave Leggings (254125) req 53 il58 unco BoE | heal 37/dmg 13 Int 0 Spi 16 mp5 0 crit 0% Sta 0 | crafted: Tailoring 245
- [also (not beaten on every stat)] Devout Skirt (16694) req 56 il61 rare BoP | heal 24/dmg 8 Int 15 Spi 23 mp5 0 crit 0% Sta 12 | drop: Baron Rivendare, Stratholme | set Vestments of the Devout
- [also (not beaten on every stat)] Virtuous Skirt (226946) req none il66 rare BoP | heal 31/dmg 10 Int 16 Spi 18 mp5 0 crit 0% Sta 15 | vendor: Mokvar, Orgrimmar | set Vestments of the Virtuous
- [also (not beaten on every stat)] Wolfshear Leggings (13206) req 56 il61 rare BoP | heal 26/dmg 9 Int 0 Spi 25 mp5 0 crit 0% Sta 10 natR10 | drop: Gizrul the Slavener, Blackrock Spire
- [also (not beaten on every stat)] Mooncloth Leggings (14137) req 53 il58 rare BoE | heal 31/dmg 11 Int 0 Spi 21 mp5 0 crit 0% Sta 12 | crafted: Tailoring 245

### legs, level 60
- [top by healing] Padre's Trousers (18386) req 56 il61 rare BoP | heal 37/dmg 12 Int 20 Spi 0 mp5 7 crit 0% Sta 0 | drop: Illyanna Ravenoak, Dire Maul
- [top by healing] Senior Designer's Pantaloons (11841) req 50 il55 rare BoP | heal 37/dmg 12 Int 7 Spi 18 mp5 0 crit 0% Sta 8 | drop: Fineous Darkvire, Blackrock Depths; drop: General Angerforge, Blackrock Depths
- [top by healing] Earthenweave Leggings (254125) req 53 il58 unco BoE | heal 37/dmg 13 Int 0 Spi 16 mp5 0 crit 0% Sta 0 | crafted: Tailoring 245
- [also (not beaten on every stat)] Devout Skirt (16694) req 56 il61 rare BoP | heal 24/dmg 8 Int 15 Spi 23 mp5 0 crit 0% Sta 12 | drop: Baron Rivendare, Stratholme | set Vestments of the Devout
- [also (not beaten on every stat)] Leggings of Conviction (273924) req 60 il60 epic BoE | heal 33/dmg 11 Int 16 Spi 20 mp5 0 crit 0% Sta 19 natR9 | crafted: Tailoring 300 | set Vestments of Conviction | unique-equipped family 708 (max 2)
- [also (not beaten on every stat)] Wolfshear Leggings (13206) req 56 il61 rare BoP | heal 26/dmg 9 Int 0 Spi 25 mp5 0 crit 0% Sta 10 natR10 | drop: Gizrul the Slavener, Blackrock Spire
- [also (not beaten on every stat)] Mooncloth Leggings (14137) req 53 il58 rare BoE | heal 31/dmg 11 Int 0 Spi 21 mp5 0 crit 0% Sta 12 | crafted: Tailoring 245

### feet, level 55
- [top by healing] Swarmtender's Footpads (275609) req 53 il58 rare BoE | heal 43/dmg 14 Int 0 Spi 0 mp5 0 crit 0% Sta 10 natR4 | crafted: Tailoring 295
- [top by healing] Gilded Sandals (254107) req 50 il55 rare BoP | heal 31/dmg 11 Int 9 Spi 0 mp5 0 crit 0% Sta 13 | crafted: Tailoring 235
- [top by healing] Ogreseer Tower Boots (13282) req 54 il59 rare BoP | heal 26/dmg 9 Int 13 Spi 13 mp5 0 crit 0% Sta 0 | drop: Spirestone Lord Magus, Blackrock Spire
- [also (not beaten on every stat)] Mooncloth Boots (15802) req 51 il56 rare BoE | heal 24/dmg 8 Int 14 Spi 13 mp5 0 crit 0% Sta 0 | crafted: Tailoring ?

### feet, level 58
- [top by healing] Swarmtender's Footpads (275609) req 53 il58 rare BoE | heal 43/dmg 14 Int 0 Spi 0 mp5 0 crit 0% Sta 10 natR4 | crafted: Tailoring 295
- [top by healing] Gilded Sandals (254107) req 50 il55 rare BoP | heal 31/dmg 11 Int 9 Spi 0 mp5 0 crit 0% Sta 13 | crafted: Tailoring 235
- [top by healing] Ogreseer Tower Boots (13282) req 54 il59 rare BoP | heal 26/dmg 9 Int 13 Spi 13 mp5 0 crit 0% Sta 0 | drop: Spirestone Lord Magus, Blackrock Spire
- [also (not beaten on every stat)] Mooncloth Boots (15802) req 51 il56 rare BoE | heal 24/dmg 8 Int 14 Spi 13 mp5 0 crit 0% Sta 0 | crafted: Tailoring ?

### feet, level 60
- [top by healing] Swarmtender's Footpads (275609) req 53 il58 rare BoE | heal 43/dmg 14 Int 0 Spi 0 mp5 0 crit 0% Sta 10 natR4 | crafted: Tailoring 295
- [top by healing] Gilded Sandals (254107) req 50 il55 rare BoP | heal 31/dmg 11 Int 9 Spi 0 mp5 0 crit 0% Sta 13 | crafted: Tailoring 235
- [top by healing] Ogreseer Tower Boots (13282) req 54 il59 rare BoP | heal 26/dmg 9 Int 13 Spi 13 mp5 0 crit 0% Sta 0 | drop: Spirestone Lord Magus, Blackrock Spire
- [also (not beaten on every stat)] Mooncloth Boots (15802) req 51 il56 rare BoE | heal 24/dmg 8 Int 14 Spi 13 mp5 0 crit 0% Sta 0 | crafted: Tailoring ?
- [also (not beaten on every stat)] Boots of Conviction (273927) req 60 il60 epic BoE | heal 24/dmg 8 Int 21 Spi 0 mp5 0 crit 0% Sta 14 natR7 | crafted: Tailoring 300 | set Vestments of Conviction | unique-equipped family 708 (max 2)

### ring, level 55
- [top by healing] Rosewine Circle (13178) req 55 il60 rare BoP | heal 24/dmg 8 Int 0 Spi 0 mp5 6 crit 0% Sta 0 | drop: Urok Doomhowl, Blackrock Spire
- [top by healing] Band of Bossman (286428) req 40 il45 rare BoP | heal 22/dmg 7 Int 0 Spi 5 mp5 0 crit 0% Sta 6 | drop: Bossman Toof, Krol'dok Stronghold
- [top by healing] Cauterizing Band (288930) req 1 il30 epic BoE | heal 21/dmg 7 Int 5 Spi 0 mp5 0 crit 0% Sta 4 | world drop (BoE: auction house)
- [also (not beaten on every stat)] Bloodclot Band (22257) req 52 il57 rare BoP | heal 15/dmg 5 Int 8 Spi 6 mp5 0 crit 0% Sta 8 | drop: Gorosh the Dervish, Blackrock Depths
- [also (not beaten on every stat)] Maiden's Circle (13001) req 55 il61 rare BoE | heal 18/dmg 18 Int 7 Spi 6 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [also (not beaten on every stat)] Calm Air Band (286597) req 55 il60 unco BoE | heal 19/dmg 6 Int 0 Spi 11 mp5 0 crit 0% Sta 0 | drop: Huricanian, Silithus

### ring, level 58
- [top by healing] Fordring's Seal (16058) req none il63 rare BoP | heal 37/dmg 12 Int 6 Spi 0 mp5 0 crit 0% Sta 5 | quest: In Dreams (5944), Western Plaguelands
- [top by healing] Band of Mending (22334) req 57 il62 rare BoP | heal 31/dmg 10 Int 7 Spi 6 mp5 0 crit 0% Sta 7 | drop: Balnazzar, Stratholme; drop: Sothos and Jarien's Heirlooms, Stratholme
- [top by healing] Rosewine Circle (13178) req 55 il60 rare BoP | heal 24/dmg 8 Int 0 Spi 0 mp5 6 crit 0% Sta 0 | drop: Urok Doomhowl, Blackrock Spire
- [also (not beaten on every stat)] Royal Seal of Alexis (18022) req none il62 rare BoP | heal 22/dmg 7 Int 0 Spi 8 mp5 0 crit 0% Sta 10 | quest: Ramstein (6163), Stratholme

### ring, level 60
- [top by healing] Fordring's Seal (16058) req none il63 rare BoP | heal 37/dmg 12 Int 6 Spi 0 mp5 0 crit 0% Sta 5 | quest: In Dreams (5944), Western Plaguelands
- [top by healing] Band of Mending (22334) req 57 il62 rare BoP | heal 31/dmg 10 Int 7 Spi 6 mp5 0 crit 0% Sta 7 | drop: Balnazzar, Stratholme; drop: Sothos and Jarien's Heirlooms, Stratholme
- [top by healing] Blessed Band of Light (272407) req 60 il65 rare BoP | heal 31/dmg 10 Int 0 Spi 8 mp5 0 crit 0% Sta 10 | vendor: Pix Xizzix, Stranglethorn Vale
- [also (not beaten on every stat)] Rosewine Circle (13178) req 55 il60 rare BoP | heal 24/dmg 8 Int 0 Spi 0 mp5 6 crit 0% Sta 0 | drop: Urok Doomhowl, Blackrock Spire
- [also (not beaten on every stat)] Tracker's Signet of Resolve (275974) req 60 il68 rare BoP | heal 26/dmg 9 Int 0 Spi 11 mp5 0 crit 0% Sta 10 | reputation: The Watchers Honored | unique-equipped family 710 (max 1)

### trinket, level 55
- [top by healing] Uther's Strength (11302) req 47 il52 rare BoE | heal 18/dmg 6 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [top by healing] Second Wind (11819) req 54 il59 rare BoP | heal 15/dmg 5 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | drop: Golem Lord Argelmach, Blackrock Depths
- [top by healing] Briarwood Reed (12930) req 55 il60 rare BoP | heal 15/dmg 15 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | drop: Jed Runewatcher, Blackrock Spire
- [also (not beaten on every stat)] Burst of Knowledge (11832) req 53 il58 rare BoP | heal 0/dmg 0 Int 0 Spi 0 mp5 8 crit 0% Sta 0 | drop: Ambassador Flamelash, Blackrock Depths
- [also (not beaten on every stat)] Jewel of the Guard Captain (270225) req none il51 unco BoP | heal 8/dmg 8 Int 0 Spi 0 mp5 0 crit 0.5% Sta 0 | quest: Job Opening: Guard Captain of Revantusk Village (7862), The Hinterlands

### trinket, level 58
- [top by healing] Royal Seal of Eldre'Thalas (18469) req none il62 rare BoP | heal 22/dmg 7 Int 0 Spi 0 mp5 0 crit 0% Sta 0 natR15 | quest: Holy Bologna: What the Light Won't Tell You (7504), Dire Maul
- [top by healing] Uther's Strength (11302) req 47 il52 rare BoE | heal 18/dmg 6 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [top by healing] Second Wind (11819) req 54 il59 rare BoP | heal 15/dmg 5 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | drop: Golem Lord Argelmach, Blackrock Depths
- [also (not beaten on every stat)] Burst of Knowledge (11832) req 53 il58 rare BoP | heal 0/dmg 0 Int 0 Spi 0 mp5 8 crit 0% Sta 0 | drop: Ambassador Flamelash, Blackrock Depths
- [also (not beaten on every stat)] Jewel of the Guard Captain (270225) req none il51 unco BoP | heal 8/dmg 8 Int 0 Spi 0 mp5 0 crit 0.5% Sta 0 | quest: Job Opening: Guard Captain of Revantusk Village (7862), The Hinterlands

### trinket, level 60
- [top by healing] Royal Seal of Eldre'Thalas (18469) req none il62 rare BoP | heal 22/dmg 7 Int 0 Spi 0 mp5 0 crit 0% Sta 0 natR15 | quest: Holy Bologna: What the Light Won't Tell You (7504), Dire Maul
- [top by healing] Serenity Field (272439) req 60 il65 rare BoP | heal 21/dmg 7 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | vendor: Pix Xizzix, Stranglethorn Vale | unique-equipped family 707 (max 1)
- [top by healing] Uther's Strength (11302) req 47 il52 rare BoE | heal 18/dmg 6 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [also (not beaten on every stat)] Burst of Knowledge (11832) req 53 il58 rare BoP | heal 0/dmg 0 Int 0 Spi 0 mp5 8 crit 0% Sta 0 | drop: Ambassador Flamelash, Blackrock Depths
- [also (not beaten on every stat)] Jewel of the Guard Captain (270225) req none il51 unco BoP | heal 8/dmg 8 Int 0 Spi 0 mp5 0 crit 0.5% Sta 0 | quest: Job Opening: Guard Captain of Revantusk Village (7862), The Hinterlands

### mainhand, level 55
- [top by healing] Masterwork Crimson Hammer (276404) req 55 il60 rare BoP | heal 127/dmg 42 Int 0 Spi 10 mp5 0 crit 0% Sta 10 | drop: Crimson Hammersmith, Stratholme
- [top by healing] Lorespinner (18491) req none il57 rare BoP | heal 124/dmg 41 Int 6 Spi 5 mp5 3 crit 0% Sta 5 | quest: Lethtendris's Web (7489), Dire Maul
- [top by healing] The Hammer of Grace (11923) req 52 il57 rare BoP | heal 124/dmg 41 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | drop: Dark Coffer, Blackrock Depths; drop: Chest of The Seven, Blackrock Depths
- [also (not beaten on every stat)] Charstone Dirk (17710) req 49 il54 rare BoP | heal 116/dmg 38 Int 11 Spi 0 mp5 2 crit 0% Sta 0 | drop: Princess Theradras, Maraudon

### mainhand, level 58
- [top by healing] Gift of the Elven Magi (13360) req 58 il63 rare BoP | heal 135/dmg 45 Int 10 Spi 7 mp5 0 crit 0% Sta 6 | drop: Balnazzar, Stratholme
- [top by healing] Hammer of Revitalization (22315) req 56 il61 rare BoP | heal 131/dmg 43 Int 0 Spi 0 mp5 5 crit 0% Sta 5 | drop: Isalien, Dire Maul
- [top by healing] Masterwork Crimson Hammer (276404) req 55 il60 rare BoP | heal 127/dmg 42 Int 0 Spi 10 mp5 0 crit 0% Sta 10 | drop: Crimson Hammersmith, Stratholme
- [also (not beaten on every stat)] Hand of Edward the Odd (2243) req 57 il62 epic BoE | heal 90/dmg 90 Int 13 Spi 10 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [also (not beaten on every stat)] Lorespinner (18491) req none il57 rare BoP | heal 124/dmg 41 Int 6 Spi 5 mp5 3 crit 0% Sta 5 | quest: Lethtendris's Web (7489), Dire Maul
- [also (not beaten on every stat)] Charstone Dirk (17710) req 49 il54 rare BoP | heal 116/dmg 38 Int 11 Spi 0 mp5 2 crit 0% Sta 0 | drop: Princess Theradras, Maraudon

### mainhand, level 60
- [top by healing] Gift of the Elven Magi (13360) req 58 il63 rare BoP | heal 135/dmg 45 Int 10 Spi 7 mp5 0 crit 0% Sta 6 | drop: Balnazzar, Stratholme
- [top by healing] Hammer of Revitalization (22315) req 56 il61 rare BoP | heal 131/dmg 43 Int 0 Spi 0 mp5 5 crit 0% Sta 5 | drop: Isalien, Dire Maul
- [top by healing] Masterwork Crimson Hammer (276404) req 55 il60 rare BoP | heal 127/dmg 42 Int 0 Spi 10 mp5 0 crit 0% Sta 10 | drop: Crimson Hammersmith, Stratholme
- [also (not beaten on every stat)] Hand of Edward the Odd (2243) req 57 il62 epic BoE | heal 90/dmg 90 Int 13 Spi 10 mp5 0 crit 0% Sta 0 | world drop (BoE: auction house)
- [also (not beaten on every stat)] Lorespinner (18491) req none il57 rare BoP | heal 124/dmg 41 Int 6 Spi 5 mp5 3 crit 0% Sta 5 | quest: Lethtendris's Web (7489), Dire Maul
- [also (not beaten on every stat)] Charstone Dirk (17710) req 49 il54 rare BoP | heal 116/dmg 38 Int 11 Spi 0 mp5 2 crit 0% Sta 0 | drop: Princess Theradras, Maraudon

### offhand, level 55
- [top by healing] Lei of the Lifegiver (19312) req 55 il60 epic BoP | heal 37/dmg 12 Int 0 Spi 0 mp5 5 crit 0% Sta 11 | vendor: Grunnda Wolfheart, Alterac Valley; vendor: Jekyll Flandring, Alterac Mountains
- [top by healing] Therazane's Touch (19315) req 55 il60 epic BoP | heal 29/dmg 29 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | vendor: Grunnda Wolfheart, Alterac Valley; vendor: Jekyll Flandring, Alterac Mountains
- [top by healing] Thaurissan's Royal Scepter (11928) req 55 il60 rare BoP | heal 22/dmg 7 Int 6 Spi 10 mp5 0 crit 0% Sta 7 | drop: Emperor Dagran Thaurissan, Blackrock Depths

### offhand, level 58
- [top by healing] Lei of the Lifegiver (19312) req 55 il60 epic BoP | heal 37/dmg 12 Int 0 Spi 0 mp5 5 crit 0% Sta 11 | vendor: Grunnda Wolfheart, Alterac Valley; vendor: Jekyll Flandring, Alterac Mountains
- [top by healing] Brightly Glowing Stone (18523) req 58 il63 rare BoP | heal 29/dmg 10 Int 0 Spi 0 mp5 0 crit 0% Sta 14 | drop: King Gordok, Dire Maul
- [top by healing] Therazane's Touch (19315) req 55 il60 epic BoP | heal 29/dmg 29 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | vendor: Grunnda Wolfheart, Alterac Valley; vendor: Jekyll Flandring, Alterac Mountains
- [also (not beaten on every stat)] Penelope's Rose (15805) req none il61 rare BoP | heal 22/dmg 7 Int 11 Spi 10 mp5 0 crit 0% Sta 0 | quest: Kirtonos the Herald (5384), Scholomance
- [also (not beaten on every stat)] Tome of Divine Right (22319) req 56 il61 rare BoP | heal 26/dmg 9 Int 6 Spi 0 mp5 4 crit 0% Sta 6 | drop: Mor Grayhoof, Blackrock Spire

### offhand, level 60
- [top by healing] Lei of the Lifegiver (19312) req 55 il60 epic BoP | heal 37/dmg 12 Int 0 Spi 0 mp5 5 crit 0% Sta 11 | vendor: Grunnda Wolfheart, Alterac Valley; vendor: Jekyll Flandring, Alterac Mountains
- [top by healing] Brightly Glowing Stone (18523) req 58 il63 rare BoP | heal 29/dmg 10 Int 0 Spi 0 mp5 0 crit 0% Sta 14 | drop: King Gordok, Dire Maul
- [top by healing] Therazane's Touch (19315) req 55 il60 epic BoP | heal 29/dmg 29 Int 0 Spi 0 mp5 0 crit 0% Sta 0 | vendor: Grunnda Wolfheart, Alterac Valley; vendor: Jekyll Flandring, Alterac Mountains
- [also (not beaten on every stat)] Penelope's Rose (15805) req none il61 rare BoP | heal 22/dmg 7 Int 11 Spi 10 mp5 0 crit 0% Sta 0 | quest: Kirtonos the Herald (5384), Scholomance
- [also (not beaten on every stat)] Tome of Divine Right (22319) req 56 il61 rare BoP | heal 26/dmg 9 Int 6 Spi 0 mp5 4 crit 0% Sta 6 | drop: Mor Grayhoof, Blackrock Spire

### staff, level 55
- [top by healing] Glowing Brightwood Staff (812) req 49 il54 epic BoE | heal 150/dmg 50 Int 29 Spi 9 mp5 0 crit 0% Sta 15 natR15 | world drop (BoE: auction house)
- [top by healing] Guiding Stave of Wisdom (11932) req 54 il59 rare BoP | heal 127/dmg 42 Int 0 Spi 10 mp5 6 crit 0% Sta 11 froR20 | drop: Emperor Dagran Thaurissan, Blackrock Depths
- [top by healing] Quel'dorai Channeling Rod (18311) req 53 il58 rare BoP | heal 124/dmg 41 Int 18 Spi 8 mp5 8 crit 0% Sta 8 | drop: Lethtendris, Dire Maul
- [also (not beaten on every stat)] Resurgence Rod (17743) req none il53 rare BoP | heal 112/dmg 37 Int 0 Spi 0 mp5 11 crit 0% Sta 0 hp511 | quest: Corruption of Earth and Seed (7064), Maraudon
- [also (not beaten on every stat)] Staff of the Deeproar (275291) req none il58 unco BoP | heal 94/dmg 31 Int 12 Spi 14 mp5 0 crit 0% Sta 13 | quest: Deeproar Down (95107), Mount Hyjal
- [also (not beaten on every stat)] Dreamstaff (249454) req 45 il50 rare BoP | heal 105/dmg 35 Int 0 Spi 19 mp5 0 crit 0% Sta 19 | crafted: Enchanting 220

### staff, level 58
- [top by healing] Glowing Brightwood Staff (812) req 49 il54 epic BoE | heal 150/dmg 50 Int 29 Spi 9 mp5 0 crit 0% Sta 15 natR15 | world drop (BoE: auction house)
- [top by healing] Argent Crusader (13249) req none il62 rare BoP | heal 135/dmg 45 Int 30 Spi 10 mp5 0 crit 0% Sta 6 | quest: The Argent Hold (5265), Eastern Plaguelands
- [top by healing] Staff of Metanoia (22394) req 57 il62 rare BoP | heal 135/dmg 45 Int 15 Spi 22 mp5 0 crit 0% Sta 15 | drop: Jandice Barov, Scholomance
- [also (not beaten on every stat)] Quel'dorai Channeling Rod (18311) req 53 il58 rare BoP | heal 124/dmg 41 Int 18 Spi 8 mp5 8 crit 0% Sta 8 | drop: Lethtendris, Dire Maul
- [also (not beaten on every stat)] Redemption (22406) req 56 il61 rare BoP | heal 131/dmg 43 Int 0 Spi 12 mp5 12 crit 0% Sta 0 | drop: Cannon Master Willey, Stratholme

### staff, level 60
- [top by healing] Glowing Brightwood Staff (812) req 49 il54 epic BoE | heal 150/dmg 50 Int 29 Spi 9 mp5 0 crit 0% Sta 15 natR15 | world drop (BoE: auction house)
- [top by healing] Argent Crusader (13249) req none il62 rare BoP | heal 135/dmg 45 Int 30 Spi 10 mp5 0 crit 0% Sta 6 | quest: The Argent Hold (5265), Eastern Plaguelands
- [top by healing] Staff of Metanoia (22394) req 57 il62 rare BoP | heal 135/dmg 45 Int 15 Spi 22 mp5 0 crit 0% Sta 15 | drop: Jandice Barov, Scholomance
- [also (not beaten on every stat)] Quel'dorai Channeling Rod (18311) req 53 il58 rare BoP | heal 124/dmg 41 Int 18 Spi 8 mp5 8 crit 0% Sta 8 | drop: Lethtendris, Dire Maul
- [also (not beaten on every stat)] Redemption (22406) req 56 il61 rare BoP | heal 131/dmg 43 Int 0 Spi 12 mp5 12 crit 0% Sta 0 | drop: Cannon Master Willey, Stratholme

### wand, level 55
- [top by healing] Wand of Eternal Light (22254) req 52 il57 rare BoP | heal 9/dmg 3 Int 6 Spi 0 mp5 2 crit 0% Sta 0 | drop: Dark Coffer, Blackrock Depths; drop: Watchman Doomgrip, Blackrock Depths
- [top by healing] Brilliant Wand (249385) req 55 il60 rare BoP | heal 9/dmg 9 Int 7 Spi 0 mp5 0 crit 0% Sta 0 | crafted: Enchanting 275
- [top by healing] Necrotic Wand (7708) req 30 il35 rare BoP | heal 9/dmg 3 Int 0 Spi 0 mp5 0 crit 0% Sta 0 shaR4 | drop: Azshir the Sleepless, Scarlet Monastery

### wand, level 58
- [top by healing] Bonecreeper Stylus (13938) req 57 il62 rare BoP | heal 11/dmg 11 Int 5 Spi 0 mp5 0 crit 0% Sta 0 | drop: Darkmaster Gandling, Scholomance
- [top by healing] Ritssyn's Wand of Bad Mojo (22408) req 58 il63 rare BoP | heal 11/dmg 11 Int 0 Spi 0 mp5 0 crit 0% Sta 5 | drop: Baron Rivendare, Stratholme
- [top by healing] Wand of Eternal Light (22254) req 52 il57 rare BoP | heal 9/dmg 3 Int 6 Spi 0 mp5 2 crit 0% Sta 0 | drop: Dark Coffer, Blackrock Depths; drop: Watchman Doomgrip, Blackrock Depths
- [also (not beaten on every stat)] Oblivion's Touch (18761) req 57 il62 rare BoP | heal 9/dmg 9 Int 7 Spi 0 mp5 0 crit 0% Sta 0 | drop: Death Knight Darkreaver, Scholomance
- [also (not beaten on every stat)] Brilliant Wand (249385) req 55 il60 rare BoP | heal 9/dmg 9 Int 7 Spi 0 mp5 0 crit 0% Sta 0 | crafted: Enchanting 275

### wand, level 60
- [top by healing] Torch of Light (279246) req 60 il65 epic BoE | heal 17/dmg 6 Int 0 Spi 11 mp5 0 crit 0% Sta 0 | crafted: Enchanting 300
- [top by healing] Bonecreeper Stylus (13938) req 57 il62 rare BoP | heal 11/dmg 11 Int 5 Spi 0 mp5 0 crit 0% Sta 0 | drop: Darkmaster Gandling, Scholomance
- [top by healing] Ritssyn's Wand of Bad Mojo (22408) req 58 il63 rare BoP | heal 11/dmg 11 Int 0 Spi 0 mp5 0 crit 0% Sta 5 | drop: Baron Rivendare, Stratholme