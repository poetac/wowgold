# 05: Reputations at 60 for a Horde Holy priest, Tailor and Enchanter (Dec 25, 2026)

Grades: **measured** (his sync), **T** (Forever tooltip from nether.wowhead.com read today, or the simulator database
built from game files), **A** (Blizzard), **B** (Forever guides, number that agree is given), **C** (one site),
**unknown**. Standing words: Friendly 3,000, Honored 9,000, Revered 21,000, Exalted 42,000 above Neutral.
Guide prices in gold are from RankedBoost (RB, pages generated from game data, Dec 20-21) or ConquestCapped (CC).

## Answers

### His standings (measured: `/tmp/datastore/sync/acct-ccecbd46/WowGold.lua`, priest block, sync of Dec 25 22:42 UTC)
| Faction | Standing | Faction | Standing |
|---|---|---|---|
| Undercity | Honored 8,548/12,000 | Booty Bay | Honored 90/12,000 |
| Orgrimmar | Honored 5,023/12,000 | Gadgetzan | Honored 104/12,000 |
| Thunder Bluff | Honored 2,070/12,000 | Ratchet | Friendly 5,784/6,000 |
| Darkspear Trolls | Honored 751/12,000 | Everlook | Friendly 4,249/6,000 (1,751 short of Honored) |
| Powderfuse | Friendly 5,466/6,000 | Bolder'ok Clan | Friendly 701/6,000 |
| Earthen Ring | Neutral 1,650/3,000 | Durotar Supply and Logistics | Neutral 2,000/3,000 |
| Argent Dawn | Neutral 550/3,000 | Cenarion Circle | Neutral 300/3,000 |
| Thorium Brotherhood | Neutral 100/3,000 | **Timbermaw Hold** | **Hostile, -3,125 (125 short of Unfriendly)** |
| Bloodsail Buccaneers | Hated -23,900 | | |

No row yet (never met): The Watchers, Guardians of Hyjal, Barkskin Burrow, Frostwolf Clan, Warsong Outriders, The
Defilers, Darkspear Raiders, Shen'dralar, Windshapers, Darkmoon Faire, Ravasaur Trainers. Mage (Glas): Undercity
Honored 288, Orgrimmar and Darkspear 2,545, Thunder Bluff 1,221, Argent Dawn 650, Durotar Supply 2,000.

### The questions
| Question | Answer | Grade | Source |
|---|---|---|---|
| What is Warcraft Tavern's "council-of-thorns" guide? | A boss guide, not a system or a faction: Council of Thorns is boss 11 of Hyjal Summit (four druids, shared health). For a priest: dispel Rejuvenation off the bosses, dispel Moonfire from tanks (it leaves a puddle, the target must step out), healing is reduced within 20 yards of Elder Sendariel, at least four healers. Cloth drops: Footwraps of Serenity, Gloves of Flourishing Grace | B, 1 guide; agrees with README section 9 | warcrafttavern.com/forever/guides/council-of-thorns/ (no date shown) |
| Mishta's Silithus patterns | **Swarmtender's Gloves 275583: Cenarion Circle Friendly, Tailoring 285. Swarmtender's Cord 275584: Honored, 290. Swarmtender's Footpads 275585: Honored, 295. Venomspew Gloves / Cord / Footpads 275580-82: Friendly 285 / Honored 290 / Honored 295.** All bind on pickup (the pattern); the crafts bind on equip, need level 53. About 7.5g each (vendor sell price 1g 87s 50c in the tooltip; RB lists the leather twins at 7g 50s) | T; price C | tooltips 275580-275585 |
| What the crafts are | Swarmtender's Footpads 275609: 43 healing / 14 damage, 10 Sta. Gloves 275607: 16 healing, 20 Spi. Cord 275608: 16 healing, 21 Sta. Venomspew Footpads: 22 damage and healing, 8 Spi. All carry 4-8 Nature resistance | T | simulator db |
| Pattern: Runecloth Cuffs (254124) | Tailoring 250, **no reputation needed** (tooltip has no faction line), sells back for 2g 50s so 10g to buy, which matches `config/professions/tailoring.yaml` (Pexmit, Mount Hyjal, 10g). Cuffs: 10 Int, 11 damage and healing | T; vendor name from the repo | tooltip 254124 |
| Conviction patterns (273988-273995) | Tailoring 300. Leg patterns (Leggings, Pants): "Become Friendly with Guardians of Hyjal and complete the quest Friendly Advice". Gloves, shoulders, boots: "Further progress your reputation with Guardians of Hyjal and **choose to specialize** in Gloves / Shoulders / Boots". Sold by Aisarra Nightmeadow (71.0, 51.2) for Malleable Essence of Nature: legs 8, the others 6 each (CC). The standing for the second step and whether only one slot can be chosen are not in any source | T for the wording; C for prices | tooltips; conquestcapped Guardians guide (Dec 23) |
| Rousing Seed Pod (274379) | Guardians of Hyjal **Revered**, level 60, 10g, unique: raises the limit of Artisan's Tier pieces worn from 1 to 2 | T; price B (2) | tooltip; RB; CC |
| Where Watchers reputation comes from | Only the Barrow Deeps: trash 5 to 40 a kill until Friendly; bosses 770 each for the first five (door bosses: not published), weekly; **Unsullied Owl Statuette 275985** (binds on pickup, starts a quest, level 60): 1,500 each. CC and Method read it as repeatable (CC: about 1 trash kill in 9, plus 45 silver); RB lists it as a one-time quest. Two against one for repeatable | B (3 guides; they disagree on the statuette) | method.gg Watchers guide; conquestcapped (Dec 24); rankedboost (Dec 21) |
| How long to Revered and Exalted | Estimate, bosses only, first-five clear each week (3,850): week 1 ends about 6,850 (Friendly), **Honored in week 2, Revered in week 5, Exalted in week 11**. From Jan 12 that is about Feb 9 and Mar 23. Each statuette saves 0.4 week; Diplomat 5/5 saves about 1 week at the end; door bosses would shorten it by an unknown amount | estimate | working: 3,000 trash + 3,850 a week |
| Watchers rewards for him | Resolve ring, unique-equipped, one worn: Initiate's 275970 Friendly 22 healing 10 Spi 10 Sta; Tracker's 275974 Honored 26 / 11; **Watcher's 275979 Revered 33 / 13**; **Warden's 275983 Exalted 39 / 15**. First ring from the quest A Ring of Gems at Friendly: CC says it costs **8 Enchanted Thorium Bars**; RB prices the rings 5g / 8g / 12g / 20g. Nelanna's Enchanted Jewel 277519 (Honored, 10g) "empowers a Watcher's Signet to its next rank". Intricate Filigree 277153 Honored, 200g (only for a Brooch of his own) | T stats and standings; C costs | tooltips; CC; RB |
| Timbermaw tunnel | Still gated: furbolgs attack in the tunnel until Unfriendly (CC). He is 125 points short: **25 Deadwood kills** at 5 each (Felpaw Village, level 53-56, is at the tunnel mouth). He did Timbermaw Ally on Dec 25 | measured + C | CC Timbermaw guide (Nov 16) |
| Is Timbermaw useful | Honored: Pattern: Wisdom of the Timbermaw 19215 (Tailoring 255), Formula: Enchant Weapon - Agility (290). Revered: Pattern: Mantle of the Timbermaw 19218 (290; not a healer piece). Recipes 1.6g to 4.2g. Exalted trinket is a pet. New in Forever: the Azshara Blackmaw chain (about 2,300, needs Neutral) and **Blackmaw Hold counts (5 a furbolg, 100 a boss, until Friendly)**; Severed Legashi Horns and Blackmaw Pouches 5 for 100 | T standings; C the rest | tooltips 19215, 19218; CC |
| Thorium Brotherhood | Exists (he has 100). 31 recipes at Lokhtos in Blackrock Depths. Friendly needs about 116 scale hand-ins, Honored 960 Dark Iron Residue; past Honored four of five hand-ins need Molten Core materials, which do not exist in Forever today. For him: Formula: Enchant Weapon - Mighty Spirit 19448 (Honored, Enchanting 300, +22 Spirit), Flarecore patterns (Tailoring 300, need core materials) | T + C | tooltip 19448; CC Thorium guide (Nov 14) |
| Zandalar Tribe, Hydraxian Waterlords, Brood of Nozdormu | The factions, their items and enchants are in the client data and in Wowhead's Forever tooltips, and RB auto-generates pages for them, but their raids (Zul'Gurub, Molten Core, Ahn'Qiraj) are not open and neither hand-written guide hub (CC, Tavern) lists them. **Nobody can earn them now.** RB shows Battle.net player percentages for Argent Dawn, Timbermaw and Barkskin and none for these three | T (data exists) + B (not reachable) | simulator tooltips; RB pages; CC hub (Nov 26) |
| Healer head, leg, shoulder enchants | **Head and legs: Arcanum of Focus 18330, +8 healing and damage** (T), from Lorekeeper Lydros in Dire Maul: Libram of Focus (West wing drop, tradeable) + 1 Pristine Black Diamond + 4 Large Brilliant Shard + 2 Skin of Shadow (binds on pickup, Scholomance); 26-53g for one by CC's auction scan; each turn-in also gives 200 Shen'dralar. Lesser Arcanum of Voracity (+8 Spirit) 67-115g including a 30g fee. **Shoulders: nothing for a healer.** Argent Dawn mantles are resistance only (5 one school at Revered 11g 25s after 10 Valor Tokens; Chromatic at Exalted). Zandalar Signet of Serenity (+33 healing) and Prophetic Aura (24 healing, 4 mp5, 10 Sta, priest) exist as data only | T effects; B recipe (2: RB, CC); C prices | tooltips 18330, 18182, 19789, 20078; CC librams guide (Dec 24) |
| Frostwolf Clan (Alterac Valley, level 51+) | Honored: Frostwolf Advisor's Pendant 19096 (10 Sta, 10 Int, 4 mp5; 7g 16s), Cloth Belt 19090 (11 Sta, 10 Int, 18 damage and healing; 5g 14s), Advisor's Cloak 19085 (11 Sta, 14; 7g 58s), all level 55. Revered: Whiteout Staff. **Exalted: Lei of the Lifegiver 19312 (37 healing / 12, 5 mp5, 11 Sta, level 55; 50g)**. A match pays about 700-1,200, a loss pays too; Exalted 40-60 matches, 15-20 hours (players' readings, CC) | T items; C prices and rates | tooltips; RB; CC Alterac guide (Dec 24) |
| Warsong Outriders | Honored: Advisor's Ring 19518 (14 damage and healing, 4 mp5, 8 Sta, level 58; 7g 50s), Battle Healer's Cloak 19526 (26 healing / 9, 11 Sta, 8 Spi; about 9g). Exalted: Dryad's Wrist Bindings 19595 (22), Outrider's Silk Leggings 22747 (28). 35 a flag capture, about 393 games to Exalted (RB); CC's hub says two daily quests in Ashenvale pay 1,000 each (not checked) | T standings; C rates | tooltips; RB; CC hub |
| The Defilers (Arathi Basin) | Honored girdle 20163 (14, 1% crit), Revered boots 20159 (12), Exalted Epaulets 20176 (12, 17 Int, 4 mp5). About 412 games. Weak for a healer | T; C | tooltips; RB |
| Darkspear Raiders (Darkspear Islands, new) | Friendly: Darkspear Voodoo Seal 272061 (trinket, level 48, 10 Sta, 5 mp5 "and 10 more in Forest and Grassland areas"). Honored: Signet 272068 (16 Sta, 4 mp5), Cloak 272063 (16 Int, 6 Spi). Revered: Insurgent's Spellblade 272083 (main hand, 72 damage and healing, level 58). Exalted: Raider Handwraps 272097 (24 healing, 27 Int), Shoulderpads. Rate per game not read; Horde queues 1-3 hours (note 18) | T | tooltips |
| Everlook | Honored: **Parachute-Priest Pager 274761** (trinket, level 50, +20 Shadow resistance, use: a Parachute-Priest heals allies for 15 s, 5 min cooldown; 7g 60s). He is 1,751 short; 21 one-time quests are worth 4,275 (RB). How much the summoned priest heals: unknown | T; C | tooltip 274761; RB |
| Guardians of Hyjal | Quests 850 (CC, six quests) or 1,050 (RB, seven); then Hyjal Summit trash 10-50 a kill to Friendly, bosses 250 each to Exalted (RB only). Friendly opens the leg pattern and, for an Enchanter, the quest **Dust to Dust: one formula of four**, among them Enchant Off-Hand - Excellent Spirit (+12 Spi) and Superior Intellect (+9 Int) (CC). Revered = 72 boss kills past Friendly = about 6 full clears | B / C | CC (Dec 23); RB (Dec 20) |
| Barkskin Burrow | On **Mount Hyjal** (21, 79), not Felwood; level 54; starts Hostile -3,400. Quests 5,250-5,600 (to about 2,000 into Neutral); then 8 Deadwood Tribal Beads = 150, to Exalted; beads drop from about half of Deadwood Den kills (level 56-57) and are also the vendor's currency. Honored: Barkskin Satchel 262801 (18 slots, 15 beads), Pattern: Mooncloth Reagent Bag 254134 (Tailoring 255, 10 beads), Formula: Enchant Gloves - Lotus Claw (295). Revered: Barkskin Baubles 274417 (off hand, 22 healing / 7, 10 Spi, 10 Sta, level 53; 10 beads) | T standings; C numbers | tooltips; CC (Nov 14); RB |
| Argent Dawn | Friendly: Enriched Manna Biscuit. Honored: Formula: Enchant Bracer - Mana Regeneration 19446 (Enchanting 290, 3g), Pattern: Argent Boots (255). Revered: **Formula: Enchant Bracer - Healing 19447 (Enchanting 300, +24 healing)**, Blessed Sunfruit Juice 13813 (mana and +10 Spirit for 10 min), Pattern: Argent Shoulders 19217 (290). Commission quest at level 50 (Bulwark); trash 5 a kill to Honored, bosses 25-50 to Exalted, a Stratholme or Scholomance run is 450-475 from bosses; Horde one-time quests 9,385 (RB) | T; C | tooltips; CC (Nov 14); RB |
| Cenarion Circle gains | About 5,500 from Silithus quests (level 54-60), cultists 1 a kill to Honored, Silithyst 100 each, Abyssal Crests 3 for 50. The Encrypted Twilight Text hand-in is gone in Forever | C | CC (Nov 27) |
| Earthen Ring | Friendly sells only level 30 Cloudy patterns (Cowl 9 Sta 9 Int; Epaulets 7 Sta 7 Spi; 9-10g): nothing for him. More Unstable Magic: 5 motes = 150 rep + 65 silver, stops at Honored. Motes drop only under the Elemental Attractor's 2-hour buff, from casters and elites of level 50+, 20-42% in Blackmaw Hold, Scholomance, Stratholme, Blackrock Spire. His log has no Unstable Magic and no Attractor | T patterns; C; measured | tooltips 277046-47; CC (Dec 12); sync |

## What this does for his priest (and mage)

Ranked for the weeks from 53 to the first raid week. Hours are my estimates, labelled.

1. **Timbermaw: 25 kills, 5 minutes, when he reaches Felpaw Village.** That makes the tunnel to Winterspring safe.
   Nothing more on purpose: Blackmaw Hold runs and the Felwood and Azshara quests carry it for free.
2. **Argent Dawn: take the Commission now (level 50, the Bulwark) and wear it in the Plaguelands, Stratholme and
   Scholomance.** The Plaguelands quests are also his XP at 55+. Honored arrives with questing; Revered needs about
   12 more dungeon runs and gives the +24 healing bracer formula (for himself and to sell casts once Enchanting is
   300) and a +10 Spirit drink. No grind before Jan 12.
3. **Earthen Ring for silver, not for standing.** One trip to Skywatcher Plateau (north-west Mulgore) for the quest
   Unstable Magic gives the Elemental Attractor. Used before each dungeon, every 5 motes is 65 silver until Honored
   (49 hand-ins, about 32g in all). Costs nothing but the trip.
4. **Everlook Honored while questing in Winterspring (1,751 to go, quests alone cover it):** the Parachute-Priest
   Pager for 7.6g. Read its healing before buying; his trinket slots are weak today.
5. **The Watchers: no preparation possible; it is the raid.** Budget 8 Enchanted Thorium Bars (or 5g) for the first
   ring in week 1 and 10g a step after. The ring is worth it: 22 healing in week 1, 33 at Revered about Feb 9.
6. **Guardians of Hyjal: the summit quests at 59-60 (850).** Friendly needs Hyjal Summit trash. At Friendly take
   Dust to Dust (Excellent Spirit for an off hand) and the leg pattern when he has 8 Essence and Tailoring 300.
   The Seed Pod is six full clears away: late February at best.
7. **Cenarion Circle: Silithus quests as XP at 55+, then stop.** Honored (for the Footpads pattern, 7.5g) is only
   worth finishing once Tailoring is 295; the Footpads are tradeable, so compare the auction price first.
8. **Barkskin Burrow: the quests at 57-58 for XP only.** Honored is about 47 hand-ins (about 750 kills, 6-8 hours)
   for an 18-slot bag and a reagent bag pattern; Revered another 80 hand-ins (11-13 hours) for an off hand that is
   3 healing better than the Twisting Essence Jar he can make. Not before raiding; maybe never.
9. **Frostwolf: optional, and the only battleground worth a healer's time.** Alterac Valley opens at 51 and queues
   are short for Horde. Honored (about 7 matches, 3 hours) sells a 4 mp5 neck and an 18 belt for 5-7g each.
   Exalted (15-20 hours, 50g) gives Lei of the Lifegiver. It fits AFK-friendly evenings better than a grind does.
10. **Head and legs: one Arcanum of Focus (+8) costs 26-53g and two Skin of Shadow he must loot himself.** His
    legs carry +5 from a kit, so the head is the slot that pays; do it when the raid kit is paid for.

**Never (as things stand):** Thorium Brotherhood, Zandalar Tribe, Hydraxian Waterlords, Brood of Nozdormu, The
Defilers, Powderfuse, Bolder'ok, goblin towns past Everlook, Shen'dralar on purpose, Timbermaw past what comes free.
**The mage** (stops at 35): none of this applies; she needs no reputation.

## Corrections
| File | Says | Should say |
|---|---|---|
| `research/priest/notes-2026-12-25-minmax/09-reputation-legacy.md` 2b | "Timbermaw Hold: not on his sheet"; "Standing for each: unknown in Forever" | Hostile -3,125 on Dec 25. Wisdom of the Timbermaw Honored, Mantle Revered (T) |
| same, and `research/coach-2026-12-14/reputation-plan.md` line 82 | Barkskin Burrow "Felwood furbolgs"; "do its quests on the Felwood pass at 54+" | The Burrow, its quests and vendor are on Mount Hyjal; currency is Deadwood Tribal Beads |
| same | Watchers rings "26 / 33 / 37-39" | 22 / 26 / 33 / 39 healing (T) |
| same | Guardians "650 rep from five summit quests"; "lists only tabard and seed pod" | 850-1,050 from quests; bosses 250 (C); leg pattern and Dust to Dust at Friendly |
| same | "Thorium Brotherhood: Blacksmithing plans only" | 31 recipes, Tailoring and Enchanting among them; still skip |
| same | "Frostwolf Clan: Neutral 0/3000"; goblin towns Friendly 5940 / 5709 / 4174 | No Frostwolf row in the Dec 25 sync. Booty Bay and Gadgetzan are Honored, Ratchet 5,784, Everlook 4,249 |
| same | "Booty Bay, Ratchet, Everlook, Gadgetzan: nothing found for a priest" | Everlook Honored sells a healing-pet trinket (274761) |
| `config/raid_ready.yaml` line 23 | "Guardians of Hyjal (650 rep from five summit quests) gates the Tier 1 crafted patterns" | Friendly (3,000) plus the quest Friendly Advice gates the leg pattern; quests alone do not reach Friendly |
| `07-raids.md` lines 149-151 | "first leg pattern free, the others 6-8 Essence" | CC: legs 8 Essence at Friendly, others 6 each after choosing a slot. Unresolved; read the vendor |
| `18-pvp.md` lines 166-169 | standing "unknown" | Advisor's Ring and Battle Healer's Cloak: Warsong Honored; Dryad's and Outrider's Silk Leggings: Exalted (T) |
| `08-enchants-professions.md` line 132 | "Libram of Focus turn-in costs: not read" | 1 Pristine Black Diamond, 4 Large Brilliant Shard, 2 Skin of Shadow (B, 2) |
| `docs/FOREVER-SYSTEMS.md` line 58 | council-of-thorns listed among unread system guides | It is a Hyjal Summit boss guide |

## Still unknown
- Unsullied Owl Statuette: repeatable or once (two guides against one). His first statuette settles it.
- Reputation from the Barrow Deeps door bosses; Darkspear Raiders reputation per game; battleground item costs in
  honor or marks on top of gold.
- The standing for the glove, shoulder and boot Conviction patterns and whether only one slot can be chosen.
- The Enchanting skill Dust to Dust's off-hand formulas need (the shield twins need 300, T).
- What the Parachute-Priest heals for, and whether the Voodoo Seal's "Forest" bonus counts on Hyjal.
- Whether A Ring of Gems costs 8 Enchanted Thorium Bars or 5g.

## In-game checks
1. At Nelanna Keeneye (Winterspring 52.8, 40.4), after Jan 12: read the quest A Ring of Gems and report what it asks for.
2. At Aisarra Nightmeadow (Mount Hyjal 71.0, 51.2): hover a glove or boot pattern and report the red requirement line and price.
3. At Zippie Fizzbolt in Everlook: hover Parachute-Priest Pager and report the full Use line.
4. After his first Unsullied Owl Statuette hand-in: does a second statuette start the quest again?
5. Open the reputation pane after one Alterac Valley match and report the Frostwolf gain.

## Sources read
| Source | Date | Grade |
|---|---|---|
| `/tmp/datastore/sync/acct-ccecbd46/WowGold.lua` (reps of both characters, quest log) | Dec 25 | measured |
| `/tmp/src/wowsims-forever/assets/database/db.json`, `tooltips.json`, `tooltips_extra.json` (reputation lines of 500+ items) | repo clone | T |
| nether.wowhead.com/forever/tooltip/item/<id>: 83 items, ids in the table above | Dec 25 | T |
| warcrafttavern.com/forever/guides/council-of-thorns/, /pvp-vendors/, /tailoring-patterns/ | undated | B |
| method.gg/wow-forever/the-watchers-reputation-guide-and-all-reputation-rewards-in-wow-forever | undated | B |
| conquestcapped.com/guides/wow-forever/: the-watchers-reputation (Dec 24), guardians-of-hyjal (Dec 23), barkskin-burrow (Nov 14), timbermaw-hold (Nov 16), cenarion-circle (Nov 27), argent-dawn (Nov 14), thorium-brotherhood (Nov 14), earthen-ring (Dec 12), alterac-valley-reputation (Dec 24), librams-and-arcanums (Dec 24), reputations hub (Nov 26) | as given | C each, B where RB agrees |
| rankedboost.com/world-of-warcraft/forever/reputation/ and 20 faction pages (generated from game data; Battle.net player shares) | Dec 20-21 | C |
| icy-veins.com/wow-forever/reputations-overview | not read: bot check | - |
| `/tmp/src/wow-ui-source`: searched, holds no faction data | Dec 22 | - |
