# 18: PvP for a priest in Forever (agent 18, 2026-12-25)

> **Corrected Dec 25 (second pass):** `research/endgame/README.md` lists what in this note was wrong or guessed. Where they differ, that page wins.

Owner, Dec 25: his goal at 60 is "regular raiding + pvp (as it becomes more fixed in updates)". Nothing in the README or
notes 01-12 covered PvP; this note is the first pass.

**Grades.** **T** = Forever tooltip I read (`nether.wowhead.com/forever/tooltip/item/<id>`). **A** = Blizzard post.
**B** = a Forever guide, unchecked. **C** = one site, a forum report, a comment. **B-sim** = the item and spell data of
`github.com/wowsims/forever` (`assets/database/db.json`, `tooltips.json`, commit 81ff9b7), generated from the game
files. **B-measured** = a simulator evidence note with a stated measurement. **OWN** = his records. **calc** = my
arithmetic on the graded inputs beside it.

**How much is checked.** The shared fetch budget refused 16 of my 39 calls. I read 23 pages, three of them tooltips.
The one set piece I read as a tooltip (Premier Silken Handwraps, with the whole set bonus block) matches the simulator's
data in every number, so I use B-sim for the other item stats. **What nobody publishes: how much Honor a battleground
win or loss pays.** Four guides say so in words (ConquestCapped Dec 24: "depends on Honor per battleground, which
Blizzard doesn't publish"). Every "hours to a set" figure below therefore rests on an assumption that I state.

Sources (S-numbers used below; "copy" = date of the stored copy the fetch tool returned):
- S1 Blizzard, "How PvP Progression in World of Warcraft: Forever Works", Oct 7 (2026), copy Dec 25:
  https://worldofwarcraft.blizzard.com/en-us/news/24303316/how-pvp-progression-in-world-of-warcraft-forever-works
- S2 Warcraft Tavern PvP overview, no date, copy Dec 24: https://www.warcrafttavern.com/forever/guides/pvp/
- S3 Warcraft Tavern ranks and honor, no date, copy Dec 24: https://www.warcrafttavern.com/forever/guides/pvp-ranks-honor/
- S4 RankedBoost honor vendor, updated Dec 23, prices checked Dec 7, copy Dec 24 (the last sixth of the page not read):
  https://rankedboost.com/world-of-warcraft/forever/honor-vendor/
- S5 RankedBoost PvP buffs and consumables, updated Dec 12, copy Dec 24: https://rankedboost.com/world-of-warcraft/forever/buffs/pvp/
- S6 Icy Veins PvP overview, Sep 19-20 (before launch; old numbers), copy Dec 24: https://www.icy-veins.com/wow-forever/pvp-overview
- S7 epiccarry battlegrounds, updated Dec 19, copy Dec 24: https://epiccarry.com/blogs/wow-forever-battlegrounds/
- S8 foreverchanges.pro PvP ranks, updated Oct 7, copy Dec 24: https://foreverchanges.pro/pvp-ranks
- S9 lfcarry honor farming, updated Nov 21, copy Dec 24: https://lfcarry.com/guides/wow-forever-honor-farming
- S10 ConquestCapped honor farming, updated Dec 24: https://conquestcapped.com/guides/wow-forever/wow-forever-honor-farming/
- S11 leprestore battleground queues, Dec 21 (data to Dec 18), copy Dec 24:
  https://leprestore.com/guides/world-of-warcraft-forever/wow-forever-battleground-queue/
- S12 MassivelyOP, Nov 27 (Alterac Valley hotfix): https://massivelyop.com/2026/11/27/world-of-warcraft-forever-beefs-up-alterac-valleys-security-detail-and-buffs-balance-druids/
- S13 MassivelyOP, Oct 16 (PvP plans): https://massivelyop.com/2026/10/16/world-of-warcraft-forever-shares-plans-for-its-pvp-experiences-and-a-slow-roll-of-gear-upgrades/
- S14 Warcraft Tavern, patch 1.60.2 on the PTR, Dec 16, copy Dec 25:
  https://www.warcrafttavern.com/forever/news/wow-forever-patch-1-60-2-is-on-the-ptr-includes-skyborne-sd-models/
- S15 Mobalytics, Hydramist's Disc PvP guide, Nov 6: https://mobalytics.gg/wow-forever/classes/priest-pvp-guide
- S16 ConquestCapped Discipline PvP talents, Dec 8, copy Dec 24: https://conquestcapped.com/guides/wow-forever/discipline-priest-pvp-talents/
- S17 Timesaver Discipline PvP, updated Dec 16, "verified after hotfixes on 23 Dec 2026, patch 1.60.1", copy Dec 24:
  https://timesaver.gg/guides/wow-forever/priest/discipline/pvp
- S18 Skill Capped Shadow PvP, updated Dec 1, copy Dec 24: https://www.skill-capped.com/wowarticles/forever/guides/shadow-priest-pvp-guide/
- S19 ConquestCapped Holy priest PvP gear, updated Dec 16, copy Dec 24: https://conquestcapped.com/guides/wow-forever/holy-priest-pvp-gear/
- S20 simulator evidence note EV-0332 (Dec 14-21 logs): `docs/evidence/EV-0332-original-rank-gear-nobody-wears.md`
- Tooltips read (T): item 272619 Premier Silken Handwraps; items 18851 and 209621 Insignia of the Horde (priest).
- Local: README; notes 02 (talent tree), 06, 09, 12 of this folder; `/tmp/mm/snapshot.md`.
- Found but not read (budget): Mobalytics priest PvP gear (`/wow-forever/classes/priest-pvp-gear`), Hydra's Shadow PvP
  guide, Skill Capped's talent and gear pages, Blizzard's Darkspear Islands post (news 24307308), kami-labs queue pages,
  rankedboost `/pvp-ranks/`, the last 20,000 characters of S4.

---

## 1. The state of PvP in Forever (Dec 25, 2026)

### 1a. What exists
| Fact | Grade |
|---|---|
| Four battlegrounds: Warsong Gulch (10 a side, from level 10), Arathi Basin (15, from 20, first to 2,000), **Darkspear Islands** (new; 15, from 30; four bases and a flag, first to 2,000; sharks in the water), Alterac Valley (40, the 1.12 version) | S2, S7 (B); S1 (A) for Darkspear |
| Brackets: 10-19, 20-29, 30-39, 40-49, **50-59**, and 60 alone. Alterac Valley is one bracket, **51-60** (S7; S2 says "min level 50") | B |
| Queue at a battlemaster in a capital or in the open world; he can keep questing while queued and is not pulled back afterwards | S2 (B) |
| Two currencies. **Honor Points** buy gear and never affect rank. **Rank Points** move him up the 14 old ranks (High Warlord at 14) | S1 (A) |
| Honor cap **25,000 held** (15,000 before Oct 1, when most prices rose about 50%). Honor earned at the cap is lost. This matches his sheet (23 / 25,000) | S3, S4, S8, S9 (B); OWN |
| Marks of Honor: **3 for a win, 1 for a loss**, one kind per battleground, stack to 30 | S7, S9, S10 (B) |
| Rank Points: **100 a win, 25 a loss**; no decay. Per-rank cost 750, 900, 1050, 1200, 1350, 1500, 1650, 1800, 1950, 2100, 2350, 2500, 2650, 3000 = 24,750 for rank 14 | S2, S3, S6 (B) |
| Weekly rank ceiling: week 1 rank 3, week 2 rank 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 11, 8: 12, 9: 13, week 10 on: 14. It rises with the Tuesday reset. **Which week it is now: unknown** (no source dates week 1; if it ran from launch, Nov 4, the ceiling is already 12-13) | S6, S8, S10 (B) |
| Level gates players report: rank stops at **3 until level 40 and at 7 until level 60**; whether intended is not known | S7 (C) |
| **Field of Honor**: a weekly quest at level 60 from Wizzik Dustfizz, Gadgetzan: 300 Honor + 500 Rank Points (weeks 1-3), 750 (weeks 4-7). Tasks: week 1 ten duels; 2 three Warsong games; 3 25 kills in Warsong; 4-5 Arathi; 6-7 Darkspear; 8 Gurubashi Arena; 9 Alterac; 10 Gadgetzan. Weeks 4, 7, 10 give a Legacy point each | S3, S6, S8, S10 (B) |
| Seasons: Blizzard describes a "weekly journey" per season; the roadmap has a "PvP season refresh" in **spring 2027** and another in summer 2027. Whether rank resets is not said by Blizzard (Icy Veins, before launch, says ranks reset and Legacy progress stays) | S1 (A), S8, S6 (B) |
| No resilience or other PvP-only stat: the game's item data has no such stat. **Spell Piercing** is the game's name for spell penetration and appears on a few PvP items (the rank 14 staff 10, Don Rodrigo's Band 5, Rune of Perfection 3) | B-sim (stat list, items) |
| Arenas or rated play: **no source mentions any**. The Gurubashi Arena chest gives Rank Points | S2 (B) |
| World PvP: on his Normal realm only when flagged; kills in his level range give Honor, grey targets none. World objectives beyond Gurubashi: none found, **unknown in Forever** | S2 (B) |
| No RP-PvP realms planned | S13 (B) |

### 1b. What a mark is worth below 60 (this is the "XP from battlegrounds")
"Below level 60, three marks of one battleground turn in for experience and reputation with that battleground's
faction" (S7, C: one site quoting Wowhead quest pages). XP per turn-in in his bracket: **Warsong, Arathi and Darkspear
50-59: 6,400 (a lesser version 3,200); Alterac Valley from 51: 8,300 (lesser 3,300)**. Honor from these quests is small
(Warsong 10, Darkspear 30 rising to 100 at 60, Alterac none). Quartermasters sell nothing for marks before level 55.
Kill XP inside a battleground: no source says there is any.

### 1c. Dated changes and the problems he means by "as it becomes more fixed"
| Date | What | Grade |
|---|---|---|
| Oct 1 | Honor cap 15,000 to 25,000, prices up about 50% | S8 (B) |
| Oct 15-16 | Blizzard: Alterac Valley honor down, the other battlegrounds up, so "every battleground now gives about the same Honor for your time". A podcast that day is paraphrased as promising premades meet only premades (unverified) | S13, S8, S11 (B / C) |
| Nov 5-16 | Known Issues: "PvP Vendors remain temporarily unavailable in Orgrimmar, Stormwind, and Dalaran". Prices were being read off them by Dec 7 (S4), so they are open now | S9 (B) |
| Nov 17 | The Alterac Valley quests need level 58 | S11 (B) |
| Nov 19 | Wowhead reports EU queue and honor-gain problems | S11 (C) |
| Nov 25-26 | Alterac Valley: honor and reputation for killing the General "significantly reduced", objectives up, guards and the General sturdier, reputation per match up. Blizzard: "players ... were frequently completing the battleground without capturing the objectives" | S12, S10, S11 (B) |
| Dec 10 | A Warsong flag capture pays **180 Honor** (was 80) | S11 (B) |
| mid-Dec | Seven players report Alterac Valley **wins paying no marks or reputation** (losses pay); still happening mid-December | S7 (C) |
| Dec 16-18 | **Horde solo queues for Arathi Basin and Darkspear Islands: 1 to 3+ hours**; Warsong and Alterac "pop reasonably fast" or instantly for Horde. EU threads; US data not found. Players blame guild premades and, on US forums, queue-sync addons. One poster claims about 80% Alliance wins in Warsong. Blizzard has announced no fix | S11 (C) |
| Dec 16 | Patch **1.60.2** opened on the PTR "with no information yet given about what it contains"; only the Skyborne models are visible. Nothing about PvP is known | S14 (B) |

So "not fixed" today means: unpublished and still-moving honor values, lopsided queues for two of the four maps on his
side, solo players meeting premades, an Alterac reward bug, and a rank system whose season dates are not public.

---

## 2. What Honor buys a priest

### 2a. The "Premier" gear is the only rank gear in Forever
The quartermasters sell reissued items whose names start with "Premier"; the original Warlord's and Marshal's items are
not sold. In 100,572 raid and dungeon logs of Dec 14-21, 538 Premier items were worn 442,096 times and the 276
originals never (S20, B-measured). **People raid in this gear.** Horde vendors, Hall of Legends, Orgrimmar: Lady
Palanseer and Captain Dirgehammer (armor), Brave Stonehide (accessories, 36.5, 65.9), Sergeant Thunderhorn (weapons,
36.7, 67.3) (S4, B).

A priest has **two** sets on each tier: a healer set ("Investiture", Silken) and a damage set ("Raiment", Satin).

### 2b. Rare set, level 55, **no rank needed** (S3, S4, S6, S19: B; level 55 is T on the gloves)
Costs: S4 (B, checked Dec 7). Stats: B-sim; the gloves row and the set bonuses are T (item 272619).

| Slot | Honor | Marks | Healer: Premier Silken ... (Champion's Investiture) | Damage: Premier Satin ... (Champion's Raiment) |
|---|---|---|---|---|
| Head | 9,000 | 15 Alterac | Hood 272649: 25 Sta, 10 Int, 10 Spi, healing 20 / damage 7 | Cowl 272562: 25 Sta, 15 Int, 11 damage and healing |
| Shoulder | 6,350 | 10 Arathi | Mantle 272650: 19 Sta, 8 Int, 8 Spi, 15 / 5 | Shoulderpads 272565: 19 Sta, 12 Int, 11 |
| Chest | 9,350 | 15 Arathi | Tunic 272634: 25 Sta, 10 Int, 6 Spi, 26 / 9 | Vestments 272564: 26 Sta, 11 Int, 14 |
| Hands | 7,500 | 10 Warsong | Handwraps 272619: 20 Sta, 9 Int, 18 / 6; 50% chance not to lose Flash Heal cast time when hit (**T**) | Gloves 272569: 19 Sta, 12 Int, 8; the same for Mind Blast |
| Legs | 9,000 | 15 Warsong | Legguards 272663: 25 Sta, 14 Int, 24 / 8 | Trousers 272563: 25 Sta, 13 Int, 14 |
| Feet | 7,500 | 10 Darkspear | Walkers 272611: 19 Sta, 10 Int, 10 Spi, 15 / 5 | Boots 272568: 18 Sta, 11 Int, 14 |
| **Six pieces** | **48,700** | 15 AV, 25 AB, 25 WSG, 10 DI | 133 Sta, 61 Int, 34 Spi, healing 118 / damage 40 | 132 Sta, 74 Int, 72 damage and healing |
| Set bonuses | | | **2: +44 healing / +15 damage. 4: Psychic Scream lasts 1 s longer. 6: +20 Stamina** (T) | 2: +23 damage and healing. 4: Scream +1 s. 6: +20 Stamina (B-sim) |
| Wrist (not set) | 4,500 | 10 Warsong | Silken Cuffs 273450: 14 Sta, 9 Int, 11 / 4 | Satin Cuffs 272567: 15 Sta, 6 Int, 7 |
| Waist (not set) | 6,000 | 10 Arathi | Silken Sash 275437: 19 Sta, 8 Int, 8 Spi, 18 / 6 | Satin Sash 272566: 19 Sta, 13 Int, 7 |

The cap is 25,000, so the set is bought in at least two rounds.

### 2c. Epic set: the rare piece plus an Emboldened Seal (S1 A; S4 B). Stats B-sim, level 60
| Slot | Seal: Honor, rank | Healer (Warlord's Investiture) | Damage (Warlord's Raiment) |
|---|---|---|---|
| Wrist (not set) | 1,200, rank 8 | Legionnaire's Silken Bracers: 21 Sta, 12 Int, 19 / 6 | Satin Bracers: 21 Sta, 10 Int, 12 |
| Waist (not set) | 1,500, rank 8 | Legionnaire's Silken Cinch: 27 Sta, 12 Int, 11 Spi, 23 / 7 | Satin Cinch: 27 Sta, 17 Int, 11 |
| Feet | 1,500, rank 9 | Centurion's Silken Boots: 27 Sta, 12 Int, 11 Spi, 23 / 7 | Satin Boots: 27 Sta, 13 Int, 20 |
| Hands | 2,250, rank 10 | Champion's Silken Gloves: 29 Sta, 13 Int, 27 / 9, Flash Heal pushback | Satin Gloves: 27 Sta, 15 Int, 14, Mind Blast pushback |
| Shoulder | 2,250, rank 12 | General's Silken Mantle: 27 Sta, 10 Int, 10 Spi, 27 / 9 | Satin Mantle: 27 Sta, 14 Int, 16 |
| Legs | 2,650, rank 12 | General's Silken Leggings: 35 Sta, 18 Int, 8 Spi, 34 / 11 | Satin Leggings: 35 Sta, 19 Int, 19, 7 crit rating |
| Head | 2,650, rank 13 | Warlord's Silken Cowl: 35 Sta, 14 Int, 13 Spi, 34 / 11 | Satin Cowl: 35 Sta, 17 Int, 19, 7 crit rating |
| Chest | 2,650, rank 13 | Warlord's Silken Robes: 35 Sta, 15 Int, 9 Spi, 42 / 14 | Satin Robes: 35 Sta, 17 Int, 22, 42 armor |
| Six set pieces | 13,950 more | 188 Sta, 82 Int, 51 Spi, healing 187 | 186 Sta, 95 Int, 110 |
| Bonuses | | **2: +20 Stamina. 3: Scream +1 s. 6: +44 healing / +15 damage** | 2: +20 Stamina. 3: Scream +1 s. 6: +23 |

Note the order flips: the rare set gives its +44 healing at **two** pieces, the epic set at **six**. Upgrading a rare
piece removes it from the rare set, so a mixed set loses the rare 2-piece bonus once only one rare piece is left.

### 2d. Rank rewards outside the sets (S2, S4: B; stats B-sim unless T)
| Reward | Rank | Cost | What it is |
|---|---|---|---|
| Tabard | 1 | 1g | - |
| **Insignia of the Horde** (priest) | 2 | 5,250 Honor + 1g 50s | Use: "Dispels all Fear, Polymorph and Stun effects", **5 min cooldown**, unique, no stats (**T**, items 18851 and 209621; Wowhead marks 209621 "may not be in Forever", so the live id is probably 18851) |
| Premier Sergeant's Cape 272589 | 3 | 4,500 + 10 Arathi | 16 Sta, 43 armor + 67 armor; level 55. Premier Sergeant's Cloak 272578: 8 to every stat |
| Premier Senior Sergeant's Insignia 274968 (neck) | 4 | 7,500 + 10 Darkspear | 16 Sta, 7 Spi; level 55 |
| Combat Healing / Mana Potion | 5 | 10s each | 875-1,125 health; 900-1,500 mana (S5, B; "Blizzard lists Combat Potions at Rank 5 but has not named them") |
| Battle Standard | 7 | 5g | +15% max health to the party within 45 yards for 2 min; 10 min cooldown; battlegrounds only |
| Black War mount | 11 | 100g | - |
| Premier High Warlord's Battle Mace 272681 | 14 | 12,000 + 10 Darkspear | **healing 180 / damage 60**, 14 Sta, 7 Int, 4 mp5 |
| Premier High Warlord's Tome of Mending 272686 (off hand) | 14 | 10,500 + 10 Darkspear | healing 18 / 6, 12 Sta, 12 Int, 12 Spi |
| Premier High Warlord's Spellblade 272683 | 14 | 12,000 + 10 Darkspear | 96 damage and healing, 14 Sta, 11 Int, 7 crit rating |
| Premier High Warlord's Tome of Destruction 272685 | 14 | 10,500 + 10 Darkspear | 15 damage and healing, 19 Sta, 12 Int |
| Premier High Warlord's War Staff 272603 | 14 | 22,500 + 20 Alterac | 96 damage and healing, 37 Sta, 18 Int, 10 Spell Piercing |

### 2e. Battleground quartermasters (reputation; bought with gold in the old game: **the Forever price and standing are
unknown where the cell says so**). Stats B-sim; the simulator lists who sells each item, and a standing only for the
Defilers and the Darkspear Raiders.
| Item (id) | Level | Stats | Sold by | Standing |
|---|---|---|---|---|
| Advisor's Ring 19519 / 19518 | 48 / 58 | 6 Sta, 12 damage and healing, 4 mp5 / 8 Sta, 14, 4 mp5 | Warsong Outriders (Kelm Hargunth) | unknown |
| Battle Healer's Cloak 19527 / 19526 | 48 / 58 | 9 Sta, 6 Spi, healing 22 / 7 // 11 Sta, 8 Spi, 26 / 9 | Warsong | unknown |
| Dryad's Wrist Bindings 19596 / 19595 (epic) | 50 / 60 | 7 Sta, 6 Int, 6 Spi, 20 damage and healing // 8, 8, 7, **22** | Warsong | unknown (Method's wrist pick; note 06 says "Exalted", B) |
| Outrider's Silk Leggings 22747 (epic) | 60 | 23 Sta, 19 Int, 10 Spi, 28 damage and healing | Warsong | unknown |
| Advisor's Gnarled Staff 19567 / 19566 | 48 / 58 | 18 Sta, 11 Int, 7 mp5 // 21, 13, 8 mp5 | Warsong | unknown |
| Frostwolf Cloth Belt 19090 | 55 | 11 Sta, 10 Int, 18 damage and healing | Frostwolf (Alterac) | unknown |
| Frostwolf Advisor's Cloak 19085 / Pendant 19096 | 55 | 11 Sta, 14 damage and healing // 10 Sta, 10 Int, 4 mp5 | Frostwolf | unknown |
| Lei of the Lifegiver 19312 (epic off hand) | 55 | 11 Sta, healing 37 / 12, 5 mp5 | Frostwolf | unknown ("Exalted", ConquestCapped via note 09, B) |
| Therazane's Touch 19315; Tome of Shadow Force 19309 (epic off hands) | 55 | 29 damage and healing; 31 Shadow, 7 Sta | Frostwolf | unknown |
| Don Rodrigo's Band 21563 (epic ring) | 60 | 6 Sta, 14 crit rating, 5 Spell Piercing | Frostwolf | unknown |
| Whiteout Staff 19101 | 60 | 25 Sta, 25 Int, 74 damage and healing | Frostwolf | unknown |
| Defiler's Talisman 21115 / 20072 (trinket) | 48 / 58 | 10 / 12 Sta; use: absorbs 568-692 / 693-847 physical damage, 15 s | Defilers (Arathi) | Honored |
| Defiler's Cloth Girdle 20163; Boots 20159 | 58 | 7 Sta, 6 Int, 14 d/h, 14 crit // 16 Sta, 8 Int, 12 d/h, run speed | Defilers | Revered; Exalted |
| Mindfang 20214 (dagger); Ironbark Staff 20220 (epics) | 55 | 88 damage and healing, 8 Sta, 14 crit // 88, 18 Sta, 15 Int, 28 crit | Defilers | unknown |
| **Darkspear Voodoo Seal** 272061 (trinket) | 48 | 10 Sta, **5 mp5** | Darkspear Raiders (Creeg Bothunk) | Honored |
| Relentless Raider's Seal 272060 (trinket) | 48 | 10 Sta, 4 all resistances | Darkspear Raiders | Honored |
| Darkspear Signet 272069 / 272068; Warding Pendant 272073 / 272072; Raider's Cloak 272076 / 272063 | 48 / 58 | 14 Sta, 3 mp5 // 16, 4 mp5; 13 Sta, 9 Int // 15, 10; 7 Sta, 14 Int, 5 Spi // 8, 16, 6 | Darkspear Raiders | Revered |
| Raider Handwraps 272098 / 272097 (epic) | 50 / 60 | 12 Sta, **23 Int**, healing 22 / 7 // 15 Sta, **27 Int**, 24 / 8 | Darkspear Raiders | unknown |
| Darkspear Shoulderpads 272103 (epic) | 60 | 15 Sta, 27 Int, 12 damage and healing | Darkspear Raiders | unknown |
| Darkspear Insurgent's Spellblade 272084 / 272083 | 48 / 58 | 60 / 72 damage and healing, 10 / 11 Int | Darkspear Raiders | Exalted |

### 2f. Against PvE healing gear (calc; weights (a) healing 1, Spirit 0.25 and (b) Spirit 2.0, Intellect 1.6, mp5 5.7 from the README)
Pre-raid pieces from note 06, stats checked in the simulator data (B-sim): Bad Hat 37 healing / 17 Int / 17 Spi;
Earthenweave Mantle 26 / 12 Spi; Robes of the Exalted 40 / 8 Int / 25 Spi; Hands of the Exalted Herald 31 / 13 Int /
12 Spi; Padre's Trousers 37 / 20 Int / 7 mp5; Swarmtender's Footpads 43.

| Six body slots | Healing | Stamina | Int | Spi | mp5 |
|---|---|---|---|---|---|
| What he wears tonight (README; gloves and boots stats not all read) | 76 | 0 | 46+ | 51+ | 0 |
| Pre-raid dungeon and quest set | 214 | 0 | 58 | 66 | 7 |
| Rare Investiture, 6 pieces | 162 (118 + 44) | 153 | 61 | 34 | 0 |
| Epic Investiture, 6 pieces | 231 (187 + 44) | 208 | 82 | 51 | 0 |

- **The full rare set is not a PvE healing set**: 52 healing and 32 Spirit behind the free dungeon pieces. It is 1,530
  health ahead, which is the point of it.
- **Two rare pieces are a small PvE gain and a large PvP one.** Take the two slots where the dungeon piece leads least:
  shoulder (Earthenweave 26 + 12 Spi against 15 + 8 Spi) and hands (Herald 31 + 12 Spi against 18). On (a) the swap
  loses 12 + 16 = 28 and the bonus gives 44: **+16 healing, +39 Stamina, for 13,850 Honor, 10 Arathi and 10 Warsong
  marks.** On (b) the swap loses about 50 (mostly the Herald gloves' Intellect and Spirit) and the bonus returns 44: a wash
  for long raid fights.
- **At level 55 against tonight's gear** the rare set would be +86 healing and +153 Stamina in six slots. No dungeon
  piece does that at 55. The cost is the problem (section 5).
- **The epic set with all six** beats the pre-raid six on healing (+17) with 208 Stamina, and loses Spirit and mp5.
  Against raid tier pieces: not compared (note 07 has no tooltips for most raid drops).
- **Is any PvP reward the best PvE healing item in its slot?** Candidates, none confirmed: the rank 14 **Battle Mace**
  (180 healing; Lorespinner, the free quest mace, is 124; the raid weapons' numbers are not in our notes); **Dryad's
  Wrist Bindings** (Method's best wrist, B; 22 damage and healing + 8 Int + 7 Spi against Devout Bracers 11 healing);
  **Darkspear Voodoo Seal** (5 mp5 = 28 on weight (b), wearable at 48, against his Jewel of the Guard Captain's 8
  healing and a Rune that does nothing for him); **Lei of the Lifegiver** (37 healing + 5 mp5 against Barkskin Baubles'
  22). Every one sits behind a battleground reputation or rank 14, so none is a January item.

---

## 3. Priest PvP specs in Forever

### 3a. Builds the guides give
| Build | Source | Talents |
|---|---|---|
| **Discipline 31/20/0** ("Power Infusion") | S17 Timesaver (Dec 16, verified Dec 23), full list; S16 ConquestCapped (Dec 8) names the same split | Disc: Twin Disciplines 5, Mental Strength 5, Mental Agility 3, Inner Focus 1, Improved Power Word: Shield 3, Meditation 3, Soul Warding 1, Penance 1, Renewed Hope 5, Divine Aegis 3, Power Infusion 1. Holy: Improved Renew 3, Holy Specialization 5, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1 |
| The same split, tankier | S16 (points, no tiers) | swaps toward Spell Warding 5, Blessed Recovery 3, Martyrdom 2 (taking them from Improved Mana Burn / Holy Precision per its swap note) |
| **26/25/0** Disc / Holy | S17, no list | "For healing a team in battlegrounds: Holy Nova and Spirit of Redemption" |
| **25/3/23** Disc / Shadow ("Shadow Control") | S16, S17; Hydra's 25/3/22 (S15, Nov 6) for solo world PvP and duels | Disc to Penance with Meditation 3 and Silent Resolve 3; Shadow: Blackout 5, Improved Psychic Scream, Mind Flay, Vampiric Embrace, Silence. Hydra: option to move Shadow Weaving points into Dark Inspiration |
| Deep Shadow PvP | S18 names the tools (Silence, Blackout, Vampiric Embrace) but its talent page was not read | **no talent list found** |

Timesaver's changelog claims the top 25 Discipline priests win 61-63% of battlegrounds (its two figures disagree; C).

### 3b. What Forever's changes do to PvP (my reading of T and B facts; the judgments are mine)
- **Soul Warding** (Shield: no cooldown, 60% cheaper; B, Dec 15 tuning) with **Renewed Hope** (each direct heal cuts
  Weakened Soul by 5 s, +10% crit on shielded targets) and **Divine Aegis** makes Discipline a shield-and-Penance healer
  that works while moving. That is why every PvP guide is Discipline-first.
- **Penance** (2 s channel, three heals, 12 s cooldown) is the top priority heal (Hydra: "strong, safe, and efficient").
- **Devouring Plague** is baseline and heals him (24 s cooldown, T in README): pressure plus self-healing for any spec;
  Hydra lists it as a high-value thing for enemies to dispel.
- **Shadow Word: Death**: if the target lives he takes 30% of his max health (T). A finisher only. One trick (S17, B):
  "Cast it just before an incoming Polymorph lands and the backlash breaks it."
- **Fear Ward** for every priest: "keep it on yourself or on your flag carrier against Warlocks" (S17).
- **Will of the Forsaken** removes charm, fear and sleep with no immunity after (T): press it after the fear lands. With
  Fear Ward and the Insignia (fear, polymorph, stun; 5 min) he has three answers to fear, so **save the Insignia for
  stuns and Polymorph**.
- **Dark Sacrifice** "was nerfed to no longer break CC" (S15, B): it is only a mana button, and it costs 1,640 health,
  so not under fire.
- **Cannibalize** (7% of health and mana every 2 s for 10 s, T): if player corpses count, it is a free drink after
  every fight. Whether they do in Forever: open check.
- **Blackout** (10% chance of a 3 s stun), **Silence** (5 s; 45 s cooldown per S16), Improved Psychic Scream (26 s) are
  the control tools; the 4-piece set bonus adds 1 s to Scream. Shadow's stated weaknesses: hard casts, low mobility,
  never the flag carrier (S18).
- Undead is rated only "decent" for priest PvP by Hydra (S15).

### 3c. His two spec slots
- Dual spec swaps are "free, out of combat and outside battlegrounds" (note 02, C): he picks the spec before the gates.
- **One slot for raids, one for PvP works**: slot 1 deep Holy 16/35/0 for raids; slot 2 Discipline 31/20/0. The 31/20/0
  list above is also a real PvE healer: it keeps Meditation, Improved Healing, Inspiration, Holy Specialization, Divine
  Fury and Holy Binding. Against the Penance hybrid 21/30/0 the README names for dungeons and the Barrow Deeps, it
  gives up Spiritual Guidance (25% of Spirit as healing), Spiritual Healing's row and Litany of Light, and gains Renewed
  Hope, Divine Aegis and Power Infusion. **So slot 2 can be one build for dungeons, the 10-player raid and
  battlegrounds**, at a healing-power cost I cannot put a number on without the Forever coefficients. No guide tests
  31/20/0 in raids (the README's "no guide recommends 31-point Discipline for raids" still stands).
- **Is the raid Holy build serviceable in battlegrounds?** Judgment, not a source: yes for Alterac Valley and for
  healing a group in Arathi Basin (Prayer of Mending, Holy Nova, Spirit of Redemption, Holy Binding self-heals; this is
  what Timesaver's 26/25/0 line is built around), poor when he is the target (no free Shield, no Penance, nothing
  shortening stuns). Fine for first games; not what the guides play.

---

## 4. Battleground gear and consumables

- **Consumables work** (S5, B, checked Dec 7; it warns "Blizzard has not said whether every stacking rule here holds"):
  flasks (one), elixirs, one Well Fed, potions on the shared 2 min cooldown, healthstones / runes / Battle Standard on
  a second 2 min cooldown, protection potions. Battleground-only Major and Superior Healing and Mana Draughts exist;
  Darkspear Islands has its own rations and bandages. World buffs: "work in world PvP"; inside battlegrounds unknown.
- **Legacy perks that switch off inside**: Thrill of Adventure, Field Medicine, High Alert (S5, B; agrees with note 09).
- For him, from what he owns or can buy for silver (README prices): Elixir of Greater Defense (+450 armor, 7s; he has
  8), Elixir of Fortitude (+200 health, 16s; he has 1) or Greater (+400, 27s, level 55), Major Healing Potion (22s),
  Greater Shadow / Frost / Fire Protection (80s / 25s / 43s) by opponent, Limited Invulnerability Potion (73s, against
  rogues and warriors), Whipper Root Tuber (free, on the rune timer), his usual food. S5 also lists Savory Turtle Stew
  (+20 Stamina, level 45; unchecked) and Major Rejuvenation Potion.
- **Stamina targets: no guide gives one** (Hydra: "prioritize Stamina and Intellect" early, healing and Spirit later;
  BiS "currently unknown"). The numbers that exist: the rare set is +1,530 health over cloth with no Stamina, the epic
  +2,080.
- **The PvP trinket**: Insignia of the Horde, rank 2 (1,650 Rank Points = 17 wins, or 27 games at half wins), 5,250
  Honor + 1g 50s (S2, S4, B). Effect T (section 2d).
- **The cheapest sensible set at fresh 60**, built on what he will own anyway:
  1. His raid healing gear as it is (about 509-554 healing, note 06).
  2. Insignia of the Horde: 5,250 Honor at rank 2.
  3. Premier Silken Handwraps + Mantle: 13,850 Honor, 10 Warsong + 10 Arathi marks: +44 healing bonus, +39 Stamina,
     and a net PvE gain (section 2f). Handwraps + Walkers (15,000, 10 Warsong + 10 Darkspear) is the alternative if
     Arathi queues stay dead; it avoids Arathi marks entirely and costs him Swarmtender's 43 only in PvP.
  4. Then legs (9,000, 15 Warsong) and chest (9,350, 15 Arathi) for the Scream bonus, head last (Alterac marks).
  5. Elixir of Greater Defense + Greater Fortitude each game: 34s an hour.
  Total for 1-3: **19,100 Honor**, under the cap, no rank past 2.

---

## 5. Honor while leveling (53-59): the numbers

Inputs: his rate is 26,000 XP an hour over 33.7 active hours (OWN, note 12). A level at 53 is 167,100 XP (OWN).
A 50-59 mark turn-in is 6,400 XP for 3 marks (S7, C). Marks: 3 a win, 1 a loss (B).

- **XP**: at half wins he averages 2 marks a game, so 6,400 x 2/3 = **4,270 XP a game**, 2.6% of a level. He can quest
  while queued (S2), so the cost is the time inside. A 20-minute game (my assumption; no source gives lengths) is
  8,700 XP of questing forgone: **each game costs about 4,400 XP, ten minutes of questing**, and at pure game time
  battlegrounds are about 12,800 XP an hour, half his questing rate. An Alterac turn-in is 8,300 but its games are the
  longest, its quests need 58, he would be 53 among 60s, and wins are reported not to pay marks.
- **Honor banking**: allowed (the cap is 25,000 at any level) and the rare set is wearable at 55. But Honor per game
  is unpublished. The one hard number is 180 per Warsong flag capture (Dec 10). **If** a game averaged 400 Honor, the
  two-piece buy (13,850) is 35 games = about 12 hours inside, and the six-piece set (48,700) is 122 games = about 40
  hours. That is an assumption, not a finding: his first game will give the real figure (his sheet shows Honor, and
  the addon syncs it).
- **Bracket position**: at 53-54 he is at the bottom of 50-59 against level 59 characters, many in the level 55 PvP
  rares. At 58-59 he would be at the top. There is no breakpoint that helps a 53.
- **Rank**: capped at 7 until 60 (C). Rank 2 for the Insignia is 17 wins; there is no use for the Insignia before 60.
- **Reputation**: mark turn-ins below 60 also pay battleground reputation (amount not stated). The level 48 rewards
  (Darkspear Voodoo Seal 5 mp5 at Honored; Advisor's Ring; Battle Healer's Cloak 22 healing) are real upgrades to what
  he wears, but Honored is 9,000 reputation from Neutral and the per-turn-in number is unknown.
- **Verdict**: no reason to queue for XP. His time budget is not the constraint (18 days at 3-9 hours is 54-162 hours
  against roughly 50 hours of questing left: my estimate, about 1.3 million XP at 26,000 an hour), so battlegrounds before 60 are affordable as play, not as progress:
  if he wants them, Warsong at 58-59 while questing, to learn the Honor per game and start on rank 2.

---

## 6. Corrections to the README and earlier notes
1. README has no PvP section. Add: the two currencies, the 25,000 cap, Premier gear and its level 55 rare tier, the
   Insignia, the consumable rule, and that Honor per game is unpublished.
2. README section 2, Dark Sacrifice: add "no longer breaks crowd control" (S15, B).
3. README section 2, Shadow Word: Death "a finisher only": add the Polymorph break (S17, B).
4. README section 1 should list **Spell Piercing** (note 01 already asks for this): it is on PvP items, not only raid gear.
5. Note 09, section 3c ("Rank requirements, honor prices, queue availability: unknown in Forever"): now known, sections
   1 and 2 here. Note 09's "Rank 3 is the cheapest PvP Legacy point": 2,700 Rank Points = 27 wins (B).
6. Note 06, line 250: Lei of the Lifegiver is healing 37 / damage 12, 5 mp5, 11 Sta; Dryad's Wrist Bindings (60) is 22
   damage and healing, 8 Int, 7 Spi, 8 Sta; Warden's Signet of Resolve is healing 39 / 13, 15 Spi, 10 Sta (all B-sim,
   agreeing with the guides quoted there). The standing each needs is still unread.
7. Note 06 said "Whether Forever has an honor-point vendor with healer gear below [60]" was open: yes, the rare
   Investiture at 55, no rank.
8. Icy Veins' PvP overview still says the cap is 15,000: it predates launch (Sep 19-20). Do not use its numbers.

## 7. Open in-game checks
1. **Honor per game**: play one Warsong Gulch game and read Honor before and after (win or loss, flag captures). This
   one number turns every estimate in section 5 into a fact. Note the queue time and game length too.
2. Hall of Legends, Orgrimmar: hover the rare Silken pieces (price in Honor and marks, "Requires level 55", any rank
   line) and the Insignia. Confirms S4's prices and whether a 55 can buy.
3. The PvP tab: his rank, Rank Points, and the week's rank ceiling (tells us which season week it is).
4. Kelm Hargunth (Warsong Outriders, Ashenvale / Barrens entrance), Creeg Bothunk (Darkspear Raiders), the Defilers'
   and Frostwolf quartermasters: the standing and price of Advisor's Ring, Battle Healer's Cloak, Dryad's Wrist
   Bindings, Darkspear Voodoo Seal, Raider Handwraps, Lei of the Lifegiver.
5. The 50-59 mark turn-in: XP and reputation it shows in the quest text at his level.
6. Cannibalize on a player corpse in a battleground: does it work?
7. Whether an Alterac Valley win pays his marks (the reported bug).
8. Dual spec: can he swap inside a battleground before the gates open?

## 8. Recommendations for Edgarr (best value per hour first)
1. **Before 60: do not queue for XP or gear.** A game returns about half the XP of the questing it replaces, Honor per
   game is unknown, and at 53 he is at the bottom of the bracket. Free: nothing lost by waiting.
2. **One Warsong game at 58-59, as a measurement** (check 1): twenty minutes that price the whole PvP plan. Warsong and
   Alterac are the queues that pop for Horde; solo Arathi and Darkspear queues are reported at 1-3 hours.
3. **At 60, the first 19,100 Honor**: Insignia of the Horde (rank 2, 5,250), then Premier Silken Handwraps and Mantle
   (13,850; or Handwraps and Walkers if Arathi stays dead). The two rare pieces carry +44 healing and +39 Stamina, so
   they also go into his dungeon healing set. Spend before 25,000: Honor over the cap is lost.
4. **Pick up the Field of Honor weekly** in Gadgetzan at 60 (300 Honor and 500-750 Rank Points for a few games; three
   of its weeks are Legacy points).
5. **Spec slots at 60**: raids on deep Holy; make the second slot Discipline 31/20/0 (Timesaver's list, section 3a) if
   he wants one build for dungeons and battlegrounds. If he would rather keep the 21/30/0 Penance hybrid for PvE, it is
   still the better battleground spec of his two.
6. **Carry for battlegrounds what he already owns**: Elixir of Greater Defense, Elixir of Fortitude, healing potions,
   Whipper Root Tubers. Do not buy flasks for battlegrounds.
7. **Reputation rewards are the long game, not January**: Dryad's Wrist Bindings and the Advisor's Ring (Warsong), the
   Darkspear Voodoo Seal and Raider Handwraps (Darkspear Islands), Lei of the Lifegiver (Alterac). Read their standings
   (check 4) before planning any of them.
8. **Rank 14 weapons** (Battle Mace, 180 healing) need 24,750 Rank Points: about 300 games at half wins, after the weekly quests' share.
   Decide after a month of raiding whether the raid drops make it pointless.

**What to watch in patch notes**: the contents of 1.60.2 (nothing is public); any published Honor per win or loss;
premade and solo queue separation; a fix for Horde Arathi and Darkspear queues (cross-faction or mercenary queues are
player proposals only); the Alterac Valley mark bug; the season end date and whether rank resets (spring 2027 "PvP
season refresh"); new Premier tiers or price changes; changes to Soul Warding, Penance, Shadow Word: Death or the
Insignia; whether rank is still capped at 7 below 60.

## 9. Could not verify
- Honor per win, loss and kill; game lengths; US queue times; the season's start date and current week.
- The standing and price of every battleground-reputation item marked "unknown" in 2e.
- A deep Shadow PvP talent list; any Stamina target; arenas or rated play (no source mentions them).
- Whether the PvP consumable rules in S5 hold (the page itself says Blizzard has not confirmed them).
- The rare set's prices come from one site (S4); the rank and level requirements from four.
