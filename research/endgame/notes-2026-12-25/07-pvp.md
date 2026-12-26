# 07: PvP at 60 for the priest (endgame agent 7, 2026-12-25)

Grades: **measured** (his synced data), **T** (Forever tooltip, client source or simulator database read today),
**A** (Blizzard post), **B** (Forever guides; number that agree is given), **C** (one site or forum players),
**unknown**. "EP" = healing 1, Spirit 1.34, Intellect 0.84, mp5 2.7, 1% crit 5.4. Source keys (S1...) are in the last section.

## Answers

| Question | Answer | Grade | Source |
|---|---|---|---|
| How rank is earned | Two separate counters. **Honor** buys gear. **Rank Points** fill a 14-rank bar: 750, 900, 1050, 1200, 1350, 1500, 1650, 1800, 1950, 2100, 2350, 2500, 2650, 3000 (24,750 in all). An ordinary battleground pays **100 a win, 25 a loss**; the featured ("Call to Arms") map pays **150 / 35** | A for the two counters; B (3 guides) for 100/25 and the thresholds; C (players, November) for 150/35 | S1, S4, S5, S9, S12 |
| Decay, reset | No decay inside a season. **Rank and Rank Points reset when the season ends**; Legacy points and bought items stay; Honor balance: no reset stated | B (2 guides); Blizzard says only "each season" | S5, S9, S1 |
| Weekly cap | The highest rank rises with the Tuesday reset: week 1 rank 3, then 5, 6, 7, 8, 9, 11, 12, 13, week 10 rank 14. The client reads it from the game (`currentWeekProgressiveMaxLevel`, a season number and a "season ends in" timer on the PvP tab) | T for the mechanism; B for the table; C confirms week 8 = 19,100 points | S2, S5, S14 |
| **Which week it is** | **Season 1, week 8** (US week of Dec 22). Field of Honor: Week 8 is the live quest; players report the cap rose 2,500 this week with 5,650 left to rank 14. **Week 10 (rank 14 allowed) starts Tuesday Jan 5, 2027.** He reaches 60 in week 9 | C (four US forum threads Dec 22-25, one dated guide) | S14, S10 |
| Season end | Not announced. Blizzard's roadmap: "PvP Season Refresh" in Spring 2027 and again Summer 2027. Kris Zierhut (IGN, via Icy Veins): "four months between seasons", so about early March 2027 **(estimate)**. His PvP tab shows the countdown if the client knows it | A (roadmap line, read on Icy Veins' copy); C for the 4 months | S6, S7 |
| What each rank unlocks | 1 tabard, **2 PvP trinket**, 3 cloaks, 4 necklace, 5 combat potions, 6 tabard, 7 Battle Standard, 8 epic wrist and belt seals, 9 boots, 10 gloves, 11 mounts, 12 legs and shoulders, 13 chest and helm, 14 weapons | A | S1 |
| Field of Honor | Weekly chain at 60 from Wizzik Dustfizz, Gadgetzan (51.8, 27.2). **Must be done in order; missed weeks stay available**, also in later seasons. W1 win 10 duels; W2 finish 3 Warsong games; W3 25 kills in Warsong; W4 finish 3 Arathi games; W5 Arathi; W6-7 Darkspear; **W8 kill 25 players in Gurubashi Arena**; W9 Alterac; W10 Gadgetzan. Pay: 300 Honor each; Rank Points 500 (W1-3), 750 (W4-7), 1,000 (W8); W9-10 unread. W4, W7, W10 each give a Legacy point | A (catch-up, Legacy); B (2-3 guides) for tasks and pay; C for "in order" and W8; **measured**: his Legacy list has "Field of Honor: Week 4 / 7 / 10" | S1, S4, S9, S10, S12, S14, his sync file |
| Honor held | Cap 25,000 (his sheet: 23 / 25,000). Excess is lost | measured; B | sync file; S4 |
| Honor per game | **Blizzard publishes none.** Hard numbers: Warsong flag capture 180 (Dec 10 hotfix); Alterac General's honor cut Nov 25. Player reports at 60: wins about 600, losses about 300, **3,000 Honor in 4 hours at half wins** (Dec 2); a fresh 60 losing 31 of 32 games had 4,513 Honor (about 140 a lost game, Dec 18). A level 36 banked 22,500 in three days of Arathi holiday week | A for 180 and the cut; C for the rest | S13, S14 |
| Marks | 3 a win, 1 a loss, one kind per map, stack to 30 (tooltip: "Unique (30)"). Spare marks turn in for reputation (100 per 3 Arathi marks) and, below 60, XP; also for Honor at the Warbringers | T (stack); B (3 guides); C (100 reputation) | T1, S4, S9, S14 |
| Holiday week | Featured map pays more Honor and Rank Points all week; rotation Darkspear, Arathi, Warsong (not Alterac). Calendar and size of the Honor bonus unpublished | A (that it exists); C (rotation) | S1, S9 |
| Legacy points from PvP | 12: ranks 3, 7, 10, 13, 14; Field of Honor weeks 4, 7, 10; Exalted with each of the four battleground factions (42,000 each) | measured (his achievement list, `lp = 1`) | sync file |
| PvP trinket | **Greater Insignia of the Horde (274444)**, any class, rank 2, 5,250 Honor from Brave Stonehide: "Removes all movement impairing effects and all effects which cause loss of control", 5 min cooldown. The old priest Insignia (18851: fear, polymorph, stun only) is not what guides list | T (tooltip, rank line); B (price, 2 guides) | T1, S9 |
| Rare healer set (Champion's Investiture) | Level 55, **no rank line on any piece**. See the gear table | T (all six, cuffs, sash) | T1 |
| Epic healer set (Warlord's Investiture) | Level 60; rare piece + Emboldened Seal (rank 8 to 13; 16,650 Honor for all eight seals, no marks) | T stats; A mechanism; B prices | T1, S1, S9 |
| Is any PvP piece a PvE upgrade? | **Nothing beats raid drops; nothing is cheap.** Only two cases: the rare **2-piece bonus** (+44 healing) with Mantle + Walkers is +28 EP over his pre-raid shoulders and boots, for 13,850 Honor (18 to 33 hours, estimate); and the **Darkspear Voodoo Seal** (Friendly reputation) | calc on T stats | below |
| Battlegrounds and brackets | Warsong 10v10 from 10; Arathi 15v15 from 20; Darkspear Islands 15v15, levels 30-60; Alterac 40v40, 51-60 (1.12 version). Brackets 10-19 ... 50-59, 60 alone; Alterac one bracket | A (Darkspear); B (2-3 guides) | S3, S4, S9 |
| Queues, US Horde at 60 | Solo Arathi and Darkspear: 12-25 min, up to 50-90 min; Warsong about 1-6 min; Alterac about 9 min. **Queuing with one partner drops it to under 5 min.** Queues are shared across rulesets. 50-59 bracket: "3-4 minutes for everything except AV, about 11" (one poster) | C (US forum, Dec 16-23) | S14 |
| Premades | Blizzard's podcast (Oct 15) is paraphrased as "premades only meet premades"; players report queue-sync groups farming solo players, and Horde solo players losing most Warsong games. No blue reply | C | S14, S11 |
| Darkspear Islands | New map off Dustwallow: four bases plus a central flag, first to 2,000; water kills (sharks). Horde base and quartermaster Creeg Bothunk at the Merchant Coast, Barrens (65.1, 34.5). Reputation Darkspear Raiders: vendor at each standing, tabard quest at Exalted | A | S3 |
| World PvP | Only Gurubashi Arena gives Rank Points (chest every 3 hours). Kills give Honor when flagged; no other objectives | B (2 guides) | S4, S9 |
| Arena | **No Blizzard statement, no roadmap line, no arena UI in the 1.60.1 client** (`Blizzard_PVPUI` is excluded for Forever; code comment "CompactArenaFrame doesn't exist"). One guide says the game files list an arena map and a Battle for Gilneas map, "could be placeholder data". Format and gear: unknown | T (client); A (roadmap); C (datamine remark) | S2, S6, S9 |
| Stamina in PvP | Since Dec 1 each Stamina point above 20 gives **15 health** (was 10); bandages, food and healing potions +25% | A | S13 |
| Alterac quests | "The Battle for Alterac Valley quests now require level 58 to accept" (Nov 17 hotfix) | A | S13 |

### Priest PvP gear (T: every row read as a tooltip today; prices B, ConquestCapped Dec 25, agreeing with the earlier RankedBoost read)

| Slot | Rare, level 55, no rank (id) | Honor + marks | EP | Epic, level 60 (id), seal Honor / rank | EP | Pre-raid piece (EP) | Best raid drop (EP) |
|---|---|---|---|---|---|---|---|
| Head | Premier Silken Hood 272649: 25 Sta, 10 Int, 10 Spi, 20 healing | 9,000 + 15 Alterac | 42 | Warlord's Silken Cowl 273434: 35 Sta, 14 Int, 13 Spi, 34 / 2,650, r13 | 63 | Bad Hat (74) | Circlet of Preserved Moments (108) |
| Shoulder | Silken Mantle 272650: 19 Sta, 8 Int, 8 Spi, 15 | 6,350 + 10 Arathi | 32 | General's Silken Mantle 273433: 27, 10, 10, 27 / 2,250, r12 | 49 | Earthenweave Mantle (42) | Shoulders of the First Priestess (76) |
| Chest | Silken Tunic 272634: 25 Sta, 10 Int, 6 Spi, 26 | 9,350 + 15 Arathi | 42 | Warlord's Silken Robes 273435: 35, 15, 9, 42 / 2,650, r13 | 67 | Robes of the Exalted (80) | Robe of Unseen Whispers (92) |
| Hands | Silken Handwraps 272619: 20 Sta, 9 Int, 18; 50% no pushback on Flash Heal | 7,500 + 10 Warsong | 26 | Champion's Silken Gloves 273431: 29, 13, 27, same effect / 2,250, r10 | 38 | Hands of the Exalted Herald (58) | Handguards of Conviction (69) |
| Legs | Silken Legguards 272663: 25 Sta, 14 Int, 24 | 9,000 + 15 Warsong | 36 | General's Silken Leggings 273436: 35, 18, 8 Spi, 34 / 2,650, r12 | 60 | Padre's Trousers (73) | Lucid Slumber Leggings (105) |
| Feet | Silken Walkers 272611: 19 Sta, 10 Int, 10 Spi, 15 | 7,500 + 10 Darkspear | 37 | Centurion's Silken Boots 273429: 27, 12, 11, 23 / 1,500, r9 | 48 | Swarmtender's Footpads (43), Ogreseer (54) | Sayaadstep Sandals (73) |
| Wrist (no set) | Silken Cuffs 273450: 14 Sta, 9 Int, 11 | 4,500 + 10 Warsong | 19 | Legionnaire's Silken Bracers 273430: 21, 12, 19 / 1,200, r8 | 29 | Earthenweave Cuffs (35) | Shackles of Lost Sisters (59) |
| Waist (no set) | Silken Sash 275437: 19 Sta, 8 Int, 8 Spi, 18 | 6,000 + 10 Arathi | 35 | Legionnaire's Silken Cinch 273432: 27, 12, 11, 23 / 1,500, r8 | 48 | Whipvine Cord (53) | Belt of Restorative Gales (92) |

- Set bonuses (T). Rare: **2: +44 healing / +15 damage**; 4: Psychic Scream +1 s; 6: +20 Stamina. Epic: 2: +20 Stamina; 3: Scream +1 s; **6: +44 healing**. They are two sets; pieces of one do not count for the other.
- Totals: six rare set pieces 48,700 Honor and 75 marks; with wrist and belt 59,200; with the rank 3 cloak 63,700 and 105 marks.
- Damage set (Champion's / Warlord's Raiment, "Satin"): same prices; 2-piece +23 damage and healing; gloves protect Mind Blast.
- Others (T): Premier Sergeant's Cloak 272578 (rank 3, 8 to all stats); Premier Senior Sergeant's Insignia 274968 (rank 4, 16 Sta, 7 Spi); Combat Healing / Mana Potion (rank 5; 875-1,125 health; 900-1,500 mana; 2 min; 5 held); Horde Battle Standard (rank 7; +15% health to the party within 45 yd, 2 min, battlegrounds only); Premier High Warlord's Battle Mace 272681 (rank 14; 180 healing, 14 Sta, 7 Int, 4 mp5; EP 197 against raid weapons at 203-228) and Tome of Mending 272686 (rank 14; EP 44).

### Battleground reputation rewards for a healer (T: tooltips)

| Item (id) | Level | Standing | Stats | EP |
|---|---|---|---|---|
| **Darkspear Voodoo Seal** 272061 (trinket) | 48 | **Darkspear Raiders, Friendly** | 10 Sta, 5 mp5, **+10 mp5 more in Forest and Grassland areas** | 13.5, or 40.5 in those biomes |
| Defiler's Talisman 20072 (trinket) | 58 | Defilers, Friendly | 12 Sta; use: absorb 693-847 physical, 3 min | PvP only |
| Major Healing / Mana Draught | 45 | Honored with any battleground faction | 1,225-1,575 health; 980-1,260 mana; battlegrounds only | - |
| Battle Healer's Cloak 19526 | 58 | Warsong Outriders, Honored | 11 Sta, 8 Spi, 26 healing | 37 |
| Advisor's Ring 19518 | 58 | Warsong, Honored | 8 Sta, 4 mp5, 14 damage and healing | 25 |
| Frostwolf Advisor's Pendant 19096; Cloth Belt 19090 | 55 | Frostwolf Clan, Honored | 10 Sta, 10 Int, 4 mp5; 11 Sta, 10 Int, 18 | 19; 26 |
| Darkspear Signet 272068; Raider's Cloak 272063 | 58 | Darkspear, Honored | 16 Sta, 4 mp5; 8 Sta, 16 Int, 6 Spi | 11; 21 |
| Advisor's Gnarled Staff 19566; Whiteout Staff 19101 | 58; 60 | Warsong Revered; Frostwolf Revered | 21 Sta, 13 Int, 8 mp5; 25 Sta, 25 Int, 74 | 33; 95 |
| **Lei of the Lifegiver** 19312 (off hand) | 55 | Frostwolf, Exalted | 11 Sta, 37 healing, 5 mp5 | 50 |
| Dryad's Wrist Bindings 19595; Outrider's Silk Leggings 22747 | 60 | Warsong, Exalted | 8 Sta, 8 Int, 7 Spi, 22; 23 Sta, 19 Int, 10 Spi, 28 | 38; 57 |
| Raider Handwraps 272097; Darkspear Shoulderpads 272103 | 60 | Darkspear, Exalted | 15 Sta, 27 Int, 24 healing; 15 Sta, 27 Int, 12 | 47; 35 |
| Defiler's Cloth Girdle / Boots / Epaulets | 58 / 58 / 60 | Defilers Honored / Revered / Exalted | 3-piece: +1% spell crit | 19 to 37 |

- Prices are gold, not Honor: about 4g (Friendly trinket), 6-8g (Honored neck, ring, cloak), 27-33g (Revered weapons), 71g (Exalted ring), read for the Alliance twins (C, S9).
- Games to a standing **(estimate)**: Arathi pays 100 reputation per 3 marks plus about 1 per 20 resources (C, S14), so a win is about 200 and a loss about 83: at half wins 142 a game, **Friendly 21 games, Honored 64, Revered 148, Exalted 296**. Warsong: one player needed "about 300 games" for Exalted (C). Darkspear and Alterac per game: unknown (Alterac reputation moved to towers, graveyards and mines on Nov 25, A).

## What this does for his priest (and mage)

**Before 60 (he is 53): nothing is worth an hour.** Battlegrounds return about half the XP of questing (note 18, C), and the 50-59 bracket puts a 53 against 59s. Honor does bank at any level and the rare set is wearable at 55, but its pieces lose to his dungeon gear in every slot except through the 2-piece bonus.

**"In Defense of Frostwolf" (7241)**: his log shows it ready to turn in (measured). It is only a "go and speak to" quest: Warmaster Laggrond stands outside the Alterac Valley tunnel, Alterac Mountains, south of Strahnbrad near 62.8, 59.6, north of Tarren Mill (he has that flight path). The tooltip shows no reward (T). The quests behind it need level 58 (A) and a match in the 51-60 bracket. **Hand it in only if he is passing Tarren Mill; do not make the trip, and drop it if the log is full.**

**At 60, PvP pays him three things, in this order of value:**
1. **Four Legacy points from about 12 to 20 hours of games (estimate)**: Field of Honor weeks 4, 7 and 10, and rank 3. Legacy points are account-wide, so the mage gets them too. The chain alone is worth 5,500 Rank Points through week 8, which with the roughly 15 to 20 games it forces is rank 6 or 7 (rank 7 is a fifth point at 8,400).
2. **The Greater Insignia** (rank 2, 5,250 Honor). Rank 2 needs 1,650 points: weeks 1 to 3 give 1,500 and their six or so Warsong games the rest. The chain's 2,400 Honor plus those games is about half the price.
3. **Health for battlegrounds**: the six rare pieces carry 133 Stamina (+20 at six), about 2,300 health at 15 a point, for 48,700 Honor: 65 to 115 hours at the reported 420 to 750 Honor an hour **(estimate)**. That is a spring project, not a January one.

**For raids, buy no PvP gear early.** Rare pieces are 6 to 38 EP behind his pre-raid items slot by slot and epic pieces 5 to 44 EP behind raid drops. The one honest exception is the 2-piece bonus: Silken Mantle + Walkers cost him 16 EP of stats and return 44 (net +28, or +17 if he wears Ogreseer Tower Boots), plus 38 Stamina, for 13,850 Honor, 10 Arathi and 10 Darkspear marks. It is gone as soon as raid shoulders or boots drop. Worth taking only as a by-product of honor he earns for the Insignia and the chain.

**The cheap PvE item is a reputation trinket**: Darkspear Voodoo Seal at Friendly (3,000 reputation, about 4g, about 21 games if Darkspear pays like Arathi: estimate). 5 mp5 always (13.5 EP against the 8 of his Jewel) and 15 mp5 where the area counts as Forest or Grassland. Field of Honor weeks 6 and 7 are Darkspear games anyway, so look at the reputation bar after them.

**Queue with one partner.** US Horde solo queues for Arathi and Darkspear run 12 minutes to over an hour; a duo gets in within 5 (C). He can quest while queued.

**Spec (guides, B: ConquestCapped Dec 25, Timesaver Dec 16).** For healing a battleground group they play **Holy 20/31/0 with Prayer of Mending** (rated S for battlegrounds); **Discipline 31/20/0** (Penance, Soul Warding, Renewed Hope, Power Infusion) is for guarding one player or duels; 21/30/0 is the Penance variant of Holy. His 16/35/0 raid build works if he moves four points (2 Holy Reach, 1 Holy Specialization, 1 Spiritual Guidance) into Improved Power Word: Shield 3/3 and Soul Warding, then three more into Twilight Focus. Tooltips (T): Soul Warding removes the shield's 4 s cooldown and cuts its cost 60%; Renewed Hope gives +10% crit on Weakened Soul targets and cuts Weakened Soul 5 s per heal; Power Infusion now buffs "the Priest and their target" 20% for 15 s; Twilight Focus 70% pushback protection; Silent Resolve shortens stuns, fears and silences on him 15%; Holy Binding heals him for 50% of each Flash Heal on others. Dec 15 (A): Penance base healing doubled, Power Word: Shield benefits from Power Infusion.

**Racial and kit.** Will of the Forsaken: "Instantly removes all Charm, Fear and Sleep effects", 2 min (T). With Fear Ward (3 min, any priest) he has two fear answers, so the Greater Insignia goes on stuns (Kidney Shot, Hammer of Justice) and Polymorph. Touch of the Grave: 20% chance, 15 s cooldown, not on targets under breakable control since Dec 1 (T, A). Consumables the guides name: Free Action Potion against warriors and rogues, Major Mana Potion, Restorative Potion against hunters; from rank 5 the Combat potions; at Honored the battleground Draughts. He already owns Elixirs of Greater Defense and Fortitude.

**Arena**: plan nothing. There is no statement and no client support yet.

### Order of operations from 60 (hours are estimates: 20-minute games, three an hour with a partner, 420-750 Honor an hour)

| Step | What | Rank Points | Honor | Hours |
|---|---|---|---|---|
| 1 | Gadgetzan: Field of Honor W1 (10 duels with a guildmate) | 500 | 300 | 0.5 |
| 2 | W2 + W3: about 6 Warsong games. **Rank 2** on turn-in | 1,000 + about 375 | 600 + about 2,000 | 2.5 |
| 3 | W4 + W5 in Arathi (6 or more games): **Legacy point (W4), rank 3 Legacy point** | 1,500 + about 375 | 600 + about 2,500 | 3-4 |
| 4 | Buy the **Greater Insignia** (5,250) | - | spent | - |
| 5 | W6 + W7 in Darkspear: **Legacy point (W7)**; check Darkspear reputation for the Voodoo Seal | 1,500 + about 375 | 600 + about 2,500 | 3-4 |
| 6 | W8 Gurubashi (25 kills; go at a chest time or with friends), W9 Alterac, W10: **Legacy point (W10)** | 1,000 + unread | 300 + unread | 2-6 |
| 7 | Total after the chain | about 7,500 to 8,500: rank 6 or 7 | about 10,000 to 12,000 earned | 12-20 |
| 8 | Optional: Silken Mantle + Walkers (13,850; marks from steps 3 and 5) | - | 13,850 | about 10 more |
| 9 | Optional, spring: four more rare pieces (34,850), then seals as rank allows; rank 14 needs about 16,000 more Rank Points, 175 to 260 games | - | - | 60-90 |

Spend before 25,000. Rank resets at the season's end (about March, estimate), so ranks past 7 only matter if he will finish them this season.

## Corrections

1. `research/priest/notes-2026-12-25-minmax/18-pvp.md` 2d, "**Insignia of the Horde** (priest) ... items 18851 and 209621": the rank 2 trinket is **Greater Insignia of the Horde 274444**, any class, removing all movement-impairing and loss-of-control effects (T). Section 3b's "save the Insignia for stuns and Polymorph" still holds.
2. Same file, 1a, "**Which week it is now: unknown**": week 8; week 10 starts Jan 5 (C).
3. Same file, 1a, Field of Honor "750 (weeks 4-7) ... 8 Gurubashi Arena": week 8 pays 1,000 Rank Points and asks for 25 kills; **the quests are a chain done in order** (C).
4. Same file, 2e standings are one step too high. Tooltips: Defiler's Talisman **Friendly**, Girdle **Honored**, Boots **Revered**; Darkspear Voodoo Seal **Friendly** (and it has the biome line); Signet, Warding Pendant, Raider's Cloak **Honored**. The "unknown" cells: Advisor's Ring, Battle Healer's Cloak, Frostwolf Belt, Cloak, Pendant = Honored; Gnarled Staff, Whiteout Staff = Revered; Lei, Therazane's Touch, Don Rodrigo's Band, Dryad's, Outrider's Leggings, Raider Handwraps, Darkspear Shoulderpads = Exalted.
5. Same file, 2f and 4, "Handwraps + Mantle ... +16 healing": by his weights the Handwraps lose 32 EP; the cheapest PvE-positive pair is **Mantle + Walkers** (+28 EP).
6. Same file, 2f, "1,530 health ahead": Stamina is 15 health a point since Dec 1 (A): about 2,300.
7. Same file, 5, "If a game averaged 400 Honor": player reports are about 600 a win, 300 a loss, 750 an hour at half wins (C).
8. Same file, 1a, "Arenas ... no source mentions any": one guide mentions an arena map in the files (C); the client has no arena UI (T).
9. Same file, 3: the guides' battleground-healing pick is Holy 20/31/0, not Discipline first; 31/20/0 is the one-target build (B, ConquestCapped Dec 25).
10. Same file, 1c, "Nov 17: The Alterac Valley quests need level 58 (B)": it is a Blizzard hotfix line (A).
11. `docs/FOREVER-SYSTEMS.md` PvP row: "about 59,000 honor for eight" is right (59,200); add: season 1 week 8 on Dec 22, rank resets at season end, Field of Honor is an ordered chain worth three Legacy points, the trinket is the Greater Insignia, and "Lady Palanseer's vendor list (PvP armor stats)" is now read (table above). "nothing to do before 60" stands.

## Still unknown

- Honor per win, loss and kill on each map as published numbers; the holiday calendar. Settled by his first three games (Honor before and after).
- Field of Honor W5, W6, W7, W9, W10 exact tasks and W9-10 pay: the quest text at Wizzik.
- The season's end date: the PvP tab timer.
- Reputation per Darkspear, Warsong and Alterac game; Horde gold prices of the reputation items.
- Whether Alterac Valley pays Rank Points (one guide says "No (currently)", C).
- Whether rank is capped below 60 (3 until 40, 7 until 60: players only).
- Which areas count as Forest or Grassland for the Voodoo Seal, and whether any raid does.
- XP and reputation of the 50-59 mark turn-in; what 7241 pays on turn-in.
- Arena: everything.

## In-game checks

1. Press C, open the Player vs. Player tab: report the season number, the "season ends in" time, and the rank cap line.
2. At 60, at Wizzik Dustfizz in Gadgetzan: report the quest he offers and its Honor and Rank Point reward.
3. After his first battleground: report Honor before and after, win or loss, and the minutes in queue and in the game.
4. Hall of Legends, Orgrimmar, Brave Stonehide: hover the Greater Insignia of the Horde and report its price and rank line.
5. Lady Palanseer: hover Premier Silken Mantle and Walkers and report Honor, marks and any rank line.
6. Hover quest 7241 in the log and report the reward it shows.
7. Creeg Bothunk, Merchant Coast (Barrens 65.1, 34.5): report the gold price of the Darkspear Voodoo Seal.

## Sources read

- T1: Forever tooltips, `nether.wowhead.com/forever/tooltip/item|spell|quest/<id>`, about 70 ids read Dec 25 (T).
- T2: `/tmp/src/wowsims-forever/assets/database/db.json`, `tooltips.json` (item stats, set bonuses 2072/2073, talents) (T).
- S2: `/tmp/src/wow-ui-source` 1.60.1.71619 (Dec 22): `Blizzard_UIPanels_Game/Camelot/PVPRankFrame.lua`, `Blizzard_PVPUI.toc`, `Blizzard_EditMode/Camelot` (T).
- Sync file: `/tmp/datastore/sync/acct-*/WowGold.lua` (quest log, currencies, reputations, Legacy list) (measured).
- S1: Blizzard, "How PvP Progression in World of Warcraft: Forever Works", Oct 7, 2026: https://worldofwarcraft.blizzard.com/en-us/news/24303316/how-pvp-progression-in-world-of-warcraft-forever-works (A).
- S3: Blizzard, "Battle for the Darkspear Islands", Oct 7: https://worldofwarcraft.blizzard.com/en-us/news/24307308 (A).
- S13: Blizzard hotfix thread (Kaivax), through Dec 18: https://us.forums.blizzard.com/en/wow/t/2403040 ; Alterac adjustments Nov 25: /t/2429074 (A).
- S14: US forum threads (C): /t/2458643 (week 8, cap), /t/2448683, /t/2455743 (chain order), /t/2460504, /t/2436121 (Honor per game), /t/2452497, /t/2453098 and /t/2458293 (queues), /t/2423993 (Arathi reputation), /t/2442136.
- S4: Warcraft Tavern PvP overview, ranks and honor, vendors (undated): https://www.warcrafttavern.com/forever/guides/pvp-ranks-honor/ (B).
- S5: Icy Veins PvP rank system, Nov 28 (prices in it are beta): https://www.icy-veins.com/wow-forever/pvp-rank-system (B).
- S6: Icy Veins roadmap, Nov 4: https://www.icy-veins.com/wow-forever/roadmap (copy of Blizzard's roadmap).
- S7: Icy Veins news on the IGN interview and on Blizzard's Nov 18 video: https://www.icy-veins.com/wow-forever/news/three-new-raid-tiers-and-pvp-seasons-planned-for-2027/ (C).
- S9: ConquestCapped, Dec 25: honor farming, gear costs, ranks, overview, trinkets, Legacy points, Darkspear, Holy and Discipline priest PvP, Holy talents and gear: https://conquestcapped.com/guides/wow-forever/wow-forever-pvp-gear-costs/ (B).
- S10: kami-labs, Dec 25 weekly quests; rank 14 timing; what Blizzard confirms: https://kami-labs.fr/en/wow-forever/wow-forever-jcj-rang-14-semaine-8/ (C).
- S11: MassivelyOP Oct 16 and Nov 20 (C).
- S12: leprestore weekly quests, rank 14 (Dec 1), queue guide: https://leprestore.com/guides/world-of-warcraft-forever/wow-forever-rank-14-fast/ (C).
- Not read: Wowhead's own pages (refused with 403 today); Blizzard's Nov 18 video itself; Timesaver and Mobalytics priest pages (taken from note 18).
