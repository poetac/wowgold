# 01 Raid entry in WoW: Forever (Horde): every requirement, checked

Researched Dec 25, 2026 (agent 01). Grades: **measured**, **T** (tooltip or client data read today), **A** (Blizzard
post read today), **B** (Forever guides; count given), **C** (one site or player report), **unknown**.
ForeverDB marks each field "seen in WoW Forever" (its addon users saw it in game) or "Classic data"; its "seen in
Forever" fields are graded **B+**. Nothing below is filled in from Classic.

## Answers

| # | Question | Answer | Grade | Source |
|---|---|---|---|---|
| 1a | Onyxia attunement, Horde: length | **15 quests, not 14.** It opens with **Blood and Thunder (98325)**, new in Forever, at Warlord Goretooth, Kargath: accept, click through all his dialogue, hand in; he puts the letter Warlord Goretooth's Command in your bags, and using it starts Warlord's Command. Then the 14 already in `raid_ready.yaml` | A (Blizzard lists it first) + B (2 guides) | news.blizzard.com/en-us/article/24320506 (earlier note); conquestcapped onyxia-attunement (Dec 8); foreverdb.net/guide/onyxia-attunement (Nov 22) |
| 1b | Minimum level to accept | **55 for every quest of the chain** (4903, 4941, 4974, 6566, 6567, 6568, 6569, 6570, 6582, 6583, 6584, 6585, 6601, 6602: each "Minimum level 55, seen in WoW Forever"). Quest level 60. Blood and Thunder 55 (guide) | B+ | foreverdb.net/quest/<id> for each, read today |
| 1d | Is Upper Blackrock Spire locked | **Yes. The Seal of Ascension (12344) opens the door; one holder opens it for the whole group.** He does not need his own | B (4 guides: warcrafttavern, conquestcapped x2 pages, lfcarry) + C (forum players Dec 18 call it the "passive check for UBRS") | conquestcapped wow-forever-ubrs-key (Nov 16); lfcarry (Dec 3); us.forums.blizzard.com/en/wow/t/2454836 |
| 1e | How the Seal is got | Loot an **Unadorned Seal of Ascension** (12219; no bind line on its tooltip, T) from Lower Spire trash (4% to 24% a corpse by mob, measured by ForeverDB users), show it to Vaelan (the Scarshield Infiltrator, in Lower Spire) for **Seal of Ascension (4742), minimum level 57**; get one gemstone from each of Omokk, Voone, Wyrmthalak; then **4743** (min 57): beat Emberstrife (level 61 elite, Dustwallow 56.6, 87.6) to about 10%, place the seal, use the orb, press his flame; return to Vaelan | B+ / B | foreverdb.net/quest/4742 and 4743; conquestcapped ubrs-key |
| 1f | Gemstone drop chances | Two measurements. ForeverDB (45 to 49 looted corpses each): Omokk 24%, Voone 29%, Wyrmthalak 33%. Wowhead via conquestcapped (56 to 91 kills, Nov 16): 32%, 41%, 32%.  Wowhead tooltips today: 31.6%, 31.9%, 37.3% (T). One gem per kill, to one player, binds. **My arithmetic: 5 to 6 full Lower Spire runs on average for all three (4.9 at Wowhead's rates, 6.1 at ForeverDB's); 3 runs give 25% to 37%, 8 runs 80% to 90%** | T + B+ | nether.wowhead.com/forever/tooltip/item/12335, 12336, 12337 |
| 1g | UBRS group size | **Conflict.** Three guides say Upper Spire takes **up to 10** (warcrafttavern: "10-man instance"; lfcarry Dec 3: "up to 10 players at levels 58 to 60", attunement quests complete in 10-player groups; conquestcapped). ForeverDB says the Forever client's group finder row for Blackrock Spire (one instance for both halves) reads **5 players**. Better supported: 10 | B (3) vs T at second hand | lfcarry.com/guides/wow-forever-upper-blackrock-spire; foreverdb.net/dungeon/229-blackrock-spire; forum 2403040 post 12 |
| 1h | Drops that gate it | Important Blackrock Documents: a ground object near one of the three bosses or Urok's pile (Classic data, unchecked). Head of Rend and the drake skulls drop for everyone on the quest (B). **Black Dragonspawn Eye, conflict:** ForeverDB measured 100% from Rage Talon Dragonspawn over 118 looted corpses; conquestcapped (Wowhead, Dec 8) says one kill in eleven. Wowhead counts kills by players without the quest, so ForeverDB's figure is the better one; 20 eyes still takes most of a full clear. **Blood of the Black Dragon Champion: 97% from Drakkisath** (31 corpses, ForeverDB; Wowhead's 6.4% is the same dilution) | B+ / B | foreverdb.net/quest/6569, 6602; nether tooltip item 16663 |
| 1i | What can be done before 60 | Every quest can be accepted at 55. Lower Spire (on his route at 55 to 57): Blood and Thunder, Warlord's Command, and loot the Unadorned Seal. At 57: Seal of Ascension. The UBRS steps need a UBRS group (guides: 58 to 60; ForeverDB: 59 or above). The four drakes are level 60 to 62 elites for 3 to 5 players with a tank and healer | B | as above |
| 1j | Time | **Estimate: 12 to 16 hours played over at least four dungeon evenings** (working in the next section). No gold cost; the quests pay about 20.8g (sum of the rewards ForeverDB players recorded) | estimate | foreverdb quest pages |
| 2 | Onyxia lockout | **Weekly, with the other two raids.** Blizzard's live "Raids Now Live" post: "All raids in each region reset at the same time weekly." Blizzard Oct 20: "all raids currently planned to reset each week". Kaivax (Dec 16) treated Onyxia as part of the Tuesday reset. Method's "(5-day reset)" is one parenthesis on its Holy priest gear page with nothing behind it; the first lockout (Dec 9 to Dec 15) happened to be 5 days 16 hours long in the Americas, which may be where it came from. Players report both an early clear (Dec 11) and lockouts that did not clear (to Dec 24): weekly by rule, with a live bug | A | news.blizzard.com/en-us/article/24320506; worldofwarcraft.blizzard.com/en-us/news/24303009; us.forums.blizzard.com/en/wow/t/2452040 post 25; t/2446821 |
| 3a | Brooch of the Wardens (277136) | Tooltip: binds when picked up, unique, "Grants access to the Vord'anaar Prison within Barrow Deeps." **One player's Brooch opens the door for the whole raid** (Icy Veins news Dec 16; conquestcapped Dec 24). No Blizzard statement on that point was found | T (item) + B (2) | nether tooltip item 277136; icy-veins.com/wow-forever/news/only-one-raider-needs-the-key-to-open-all-of-barrow-deeps-in-wow-forever/ |
| 3b | How it is made | By one player: (1) all five boss shards (Chillhowl, Tangleclaw, Khalith, Well of Sorrow, Amethrax; they bind, so one player must loot all five), combined into a Corrupted Gemstone that starts **Secret of the Barrow Deeps** at Thera Duskwhisper (Watchers camp, Winterspring 52.8, 40.4); (2) **Honored with The Watchers** (9,000 from zero: trash 5 to 40 a kill up to Friendly only, then bosses and Unsullied Owl Statuettes at 1,500 each); (3) buy **Intricate Filigree, 200g**, from Nelanna Keeneye at Honored; (4) hand Thera the Filigree, **2 Arcanite Bars and 1 Greater Eternal Essence**. Total about **251 to 257g**. It goes on the keyring | B (3: conquestcapped, Icy Veins, skycoach per the earlier note) | conquestcapped the-watchers-reputation, wow-forever-barrow-deeps-guide (Dec 24) |
| 3c | Should he make one | **No.** One per group is enough; about 255g against his 6g, and Honored takes weeks of kills | reasoning | |
| 3d | What is behind the door | Ravus and Darlissa, Del'lynar Songwood, Sonya Darkhallow, then hidden Umbrinoth. Blizzard counts 8 bosses; guides count 9 with Umbrinoth | A / B | Blizzard post; conquestcapped |
| 3e | Entrances | Winterspring 49.8, 47.2 (Ruins of Kel'Theril; nearest to Everlook, which he has); Mount Hyjal 69.0, 62.3 (green portal at 70.6, 62.1; two level 61 elites at the door; Well of Sorrow first); **a portal behind Varrox Bleakhoof, last boss of Blackmaw Hold** (Azshara). All three reach all open bosses. You must be in a raid group. Dead players appear in Winterspring; since Dec 17 a ghostly Fallen Warden there moves the spirit to the Hyjal door | A (three entrances; Fallen Warden hotfix) + B (2: coordinates) | Blizzard post; forum 2403040 post 28; conquestcapped barrow guide; warcrafttavern barrow-deeps |
| 4a | Hyjal Summit requirement | **Level 60 and a raid group. No attunement, key, quest or reputation** | A (Blizzard names an attunement only for Onyxia) + B (3) | Blizzard post; warcrafttavern hyjal-summit; conquestcapped |
| 4b | Reaching Mount Hyjal | Ground only the first time: from Everlook south through Darkwhisper Gorge (level 59 to 61 elite demons) to a tunnel at Winterspring 51, 84. Evie Whirlbrew in Everlook (60.8, 37.8) gives **Shroud of the Winter Wilds from level 55** (5 Chillwind Chimaera Fur + 5 Winterspring Owl Feather) for 3 potions that hide you in the gorge for 10 minutes. Two flight paths, both factions: **Bluebell, Tainted Foothills 55.0, 82.8** (to Everlook) and **Fayran Elthas, Summit of Eternity 68.6, 44.0** (to the Foothills only; a long ground ride the first time). Inn: Sebelia, 70.8, 51.4 | B (conquestcapped in full; Icy Veins and skycoach agree on Winterspring per the earlier note); the Summit flight point is A (Dec 14 hotfix) | conquestcapped how-to-get-to-mount-hyjal (Dec 24); forum 2403040 post 25 |
| 4c | At what level | **Mount Hyjal's quests can be accepted from level 54** (five sampled, incl. Horde 96830 Farsight Guided, 94782 The Western Post, 95248 To the Summit of Eternity: "Minimum level 54, seen in WoW Forever"). The zone holds **160 quests of level 56 to 60 worth 611,288 XP as recorded** | B+ | foreverdb.net/quests/mount-hyjal; quest pages |
| 4d | Tier token quests | Giver for all six: **Loren Ravenlock, Mount Hyjal 68.5, 47.8** (seen by 2 ForeverDB players). Ids: 98974 The Eyes of the Spire (head, UBRS: Rend and Drakkisath), 98979 The Weight of the World (shoulders, Stratholme: Dathrohan and Rivendare), 99025 Heart of Flesh, Heart of Stone (chest, Shaper's Terrace), 99010 Blood Pact (hands, Dire Maul: Immol'thar), 99030 A Kingly Tribute (legs, Dire Maul tribute chest), 99039 The Path of Frost (feet, Scholomance: Ras and Gandling). **Each quest lists the Corrupted token itself as a requirement (T), and Loren offers it only when the token is in your bags (B). So none can be picked up before he owns a token, hence not before 60.** Minimum level: not recorded anywhere | T + B (1) | nether tooltip quest 98974 etc.; conquestcapped tier-tokens (Dec 23) |
| 4e | Hyjal quests that matter for raids | None gates a raid. At 59 to 60 the Guardians of Hyjal chain from The Staff of the Mountain (90647, min 54) gives 650 reputation and an item level 61 reward; The Gods of the Summit inside the raid gives 200. That is 850 of the 3,000 Friendly needs | B (1) | conquestcapped guardians-of-hyjal (Dec 23) |
| 5a | Weekly reset, US; sizes | **Tuesday 7:00 am PST = 15:00 UTC = 8:00 am in Phoenix.** Jan 12, 2027 is a Tuesday. Barrow Deeps 10, Hyjal Summit 20, Onyxia 40 | A | Blizzard "Raids Now Live" table |
| 5c | Entering at 58 or 59 | Blizzard lists "Level: 60" for all three. Whether the portal refuses a 58 is not stated anywhere | A for the level; enforcement unknown | same |
| 5d | Lockout per character | Yes: "each boss can be killed once a week per character" (ForeverDB). The attunement and the Seal are per character too (conquestcapped) | B (1 each) | foreverdb.net/raids/prep |
| 6a | World buffs at the raid door | **Blizzard's own text, Nov 23 hotfix: "Fixed an issue where World Buffs would fall off when changing areas. They will still fall off when entering raid instances."** And the buff tooltips read **"No effect while in a raid instance."** on Warchief's Blessing, Rallying Cry, the three Dire Maul buffs, Sayge's fortune and Songflower | A + T | us.forums.blizzard.com/en/wow/t/2403040 post 15; nether tooltip spell 16609, 22888, 22817, 22818, 22820, 23768, 15366 |
| 6b | Other things barred in raids | Natural flasks give their 2% only on Mount Hyjal, in Hyjal Summit and the Barrow Deeps. One flask plus elixirs, one elixir per stat. GDKP runs are banned. No other consumable ban is in the hotfix thread | B / A | conquestcapped raid-consumables (Dec 24); forum 2403040 |
| 7 | Changes since Dec 16 | **Dec 17:** a ghostly Fallen Warden moves dead players' spirits to the Hyjal door; Minderel starts when Ala'ro is healed; Council and Anara reset on leaving their rooms; **the Wild King cut was 40%, the "60%" was Blizzard's typo**; herbs per node doubled. **Dec 18:** Cache of the Wardens (leg tokens) no longer spawns locked. **Dec 16 (Kaivax):** stale lockout marks in the Group Finder are a display bug. **Dec 19 (letter):** changes of this size "will not be the norm going forward". **PTR 1.60.2:** Blizzard's notes mention only Hardcore. The thread's last entry is Dec 18. Nothing changes entry rules | A | forum 2403040 posts 28, 29; t/2452040; t/2455660; t/2453136 |
| 8 | Taldramir (266153) | Tooltip: legendary, item level 72, binds on pickup, 188 healing / 62 damage, 40 Int, 16 Spi, 11 Sta; Priest, Shaman, Druid; a wisp heals 720 over 18 s. The chain is live and starts with **Twisted Bough of the World Tree (266151)**, an epic staff (176 / 58, 38 Int, 15 Spi; "Use: Commune with slumbering druids within the Stormrage Barrow Dens") that drops from **Nythus the Dreambound** (boss 12 of 13). Known steps (Method): Noruu at the Summit (the Seed of the World Tree, underwater), Moonglade (Elaren Stargrove, Zavirax, five Slumbering Druids, The Book Thief), then **25 Undying Leaves** (a chance from each Hyjal Summit boss) and **six ritual items, one per crafting profession at 300**, each with a dungeon-drop reagent and 12 of a costly material (Tailoring: Shroud of Stars = Hexxed Cloth from Sunken Temple + **12 Mooncloth** + 32 Bolts of Runecloth; Enchanting: Wisplight Lantern = Scholomance Ritual Candle + 12 Nexus Crystal + 8 Greater Eternal Essence). Later steps (a solo Archimonde fight, the Wild King) are datamined only | T (items; drop npc 250078 in the simulator db) + B (1) | nether tooltip items 266153, 266151; method.gg/wow-forever/how-to-get-taldramir-the-whispering-wood-legendary-healing-staff-in-wow-forever |

## The Horde chain, step by step (all minimum level 55; "seen" = ForeverDB players in Forever)

| # | Quest (id) | Get it from | Do | Hand in | Needs |
|---|---|---|---|---|---|
| 0 | Blood and Thunder (98325) | Warlord Goretooth, top of the Kargath tower, Badlands 5.8, 47.5 | exhaust his dialogue | Goretooth | solo |
| 1 | Warlord's Command (4903) | the letter in your bags | Lower Spire: Omokk, Voone, Wyrmthalak + Important Blackrock Documents | Goretooth (1g 80s, 15,350 XP) | 5-player dungeon |
| 2 | Eitrigg's Wisdom (4941) | Goretooth | talk to Eitrigg, then Thrall, Orgrimmar 32.0, 37.8 | Thrall (1g 98s) | solo |
| 3 | For The Horde! (4974) | Thrall | Upper Spire: Head of Rend Blackhand | Thrall (2g 70s, 26,600 XP) | UBRS run 1 |
| 4 | What the Wind Carries (6566) | Thrall | listen to the end | Thrall | solo |
| 5 | The Champion of the Horde (6567) | Thrall | find Rexxar walking the Desolace road (seen at 49.0, 75.8 and 55.9, 55.5) | Rexxar | solo |
| 6 | The Testament of Rexxar (6568) | Rexxar | carry it | Myranda the Hag, Western Plaguelands 50.8, 77.8 | solo |
| 7 | Oculus Illusions (6569) | Myranda | 20 Black Dragonspawn Eyes, Upper Spire dragonkin | Myranda (1g 98s) | UBRS run 2 |
| 8 | Emberstrife (6570) | Myranda | wear and use the Amulet of Draconic Subversion inside the den | Emberstrife, Dustwallow 56.7, 87.6 | solo |
| 9-11 | Test of Skulls: Chronalis (6584), Scryer (6582), Somnus (6583) | Emberstrife | Chronalis 61 elite, Caverns of Time, Tanaris 64.5, 50.4; Scryer 60 elite, Mazthoril cave, Winterspring 53.2, 55.6; Somnus 62 elite, patrols east of the Sunken Temple 80.6, 60.4 | Emberstrife (1g 98s each) | 3 to 5 players; quests can be shared, skulls drop for all |
| 12 | Test of Skulls, Axtroz (6585) | Emberstrife, after the three | Axtroz 62 elite, Grim Batol gate, Wetlands 83.0, 48.6 (the hardest) | Emberstrife | full group |
| 13 | Ascension... (6601) | Emberstrife | take the Dull Drakefire Amulet | Rexxar | solo |
| 14 | Blood of the Black Dragon Champion (6602) | Rexxar | Upper Spire: General Drakkisath | Rexxar: **Drakefire Amulet (16309)** | UBRS run 3 (a full clear) |

**Time estimate (mine, not a source):** Lower Spire 1.5 to 2 h (on his route); three UBRS runs, 5 to 7 h with group
finding; four drakes with one group, 3 to 4 h with flights (he has Gadgetzan, Everlook, Stonard, Hammerfall); errands
(Kargath, Orgrimmar twice, Rexxar three times, Myranda twice, Emberstrife three times) 2.5 to 3 h. Total 12 to 16 h. The
quest order forces three separate UBRS visits.

## What this does for his priest (and mage)

His records (measured, `wowgold quests`, Dec 25): level 53, none of the 15 quests taken; flight points at Kargath,
Flame Crest, Everlook, Brackenwall, Shadowprey, Gadgetzan, Stonard; none on Mount Hyjal or in the Plaguelands.

**For the raid week of Jan 12 only level 60 stands between him and two of the three raids.** Hyjal Summit and the
first five Barrow Deeps bosses need no quest, key or reputation. Only Onyxia needs work, and it can start at 55.

Ordered to-do list:

**At 54 to 55 (now-ish), cost 0g**
1. Kargath: take **Blood and Thunder**, click through Goretooth's dialogue, use the letter for **Warlord's Command**.
2. On every Lower Spire run (route, 55 to 57): kill all three generals, find the documents, and **keep an Unadorned Seal
   of Ascension** if one drops.
3. Hand in at Kargath, then Eitrigg and Thrall, so **For The Horde!** is in his log before his first UBRS.
4. In Everlook take **Shroud of the Winter Wilds** (from 55) for the three shrouding potions, ride the Darkwhisper Gorge
   tunnel once, and take the **Bluebell** flight path. Mount Hyjal's 160 quests open at 54 (611,288 XP recorded):
   a questing zone for 56 to 60 that his route file does not mention.

**At 57 to 58, cost 0g**
5. With an Unadorned Seal, take **Seal of Ascension (4742)** from Vaelan and keep every gemstone. Expect 5 to 6 Lower
   Spire runs for all three; do not farm for it. Finish it only if his groups keep lacking a key holder; any one
   member's key does the job.
6. Join UBRS groups as they form (10 players, 58 to 60): run 1 Rend, hand in to Thrall, do the Rexxar and Myranda
   errands, run 2 for the eyes.
7. Ride to the **Summit of Eternity** once and take Fayran Elthas's flight path and the inn (Sebelia), **before** raid
   night. Guides call that ride long.

**At 60, before Jan 12**
8. The four drakes with a group (ask in guild; all four quests can be shared), then Ascension..., then a **full-clear**
   UBRS for Drakkisath (groups that stop after Rend do not help). Keep the amulet **in his bags, not the bank**.
9. Do the Guardians of Hyjal chain at the summit (two elite quests; an item level 61 reward).
10. On raid day type `/raidinfo`: the Group Finder has shown stale lockouts since Dec 15.
11. Do not farm world buffs for a raid; they fall off at the door. They work in dungeons.

**Costs.** Attunement: 0g out, about 20.8g in from quest rewards, plus repairs. Seal of Ascension: 0g. Brooch: about
255g and Honored, **not his to make**. Watchers ring: see Corrections. Tier tokens: one dungeon run each, no gold.

**Taldramir is not realistic for him now.** No step starts without the Twisted Bough from the twelfth of thirteen Hyjal
bosses (drop chance not published), shared by three healer classes, and the rest is a guild project.
**What it does do for him as a tailor:** the Tailoring ritual item needs 12 Mooncloth, which is 12 of his 95-hour
cooldowns (47.5 days) or about 456g at 38g each, plus a Letter of Recommendation: Tailoring that the staff's bearer
hands to a tailor they trust. A guild chasing the staff will want Mooncloth and a 300 tailor. The Enchanting
item needs 12 Nexus Crystals and 8 Greater Eternal Essence.

**Mage (Glas):** stops at 35; none of this applies (attunement, Seal and lockouts are per character).

## Corrections

1. `config/raid_ready.yaml`, "a 14-quest chain from level 55" and the `chain:` list: it is **15 quests**; add
   `{q: 98325, name: "Blood and Thunder", where: "Warlord Goretooth, Kargath (Badlands)", do: "accept, exhaust his dialogue; the letter he gives starts Warlord's Command"}`
   first. Quest 6601's name is "Ascension..." and it is picked up from Emberstrife, handed in to Rexxar.
   `research/priest/route-53-60.md` line 73 already has 98325.
2. `config/raid_ready.yaml`, "Initiate's Signet of Resolve at Friendly (5g, +22 healing)": one guide (conquestcapped,
   Dec 24) says the first ring comes from the quest **A Ring of Gems** at Friendly for **8 Enchanted Thorium Bars**, and
   more rings are bought only at Honored after First One's Free (the client condition text ForeverDB quotes agrees on
   the second half). The 5g figure has no source I could find today. Mark the price unchecked.
3. `config/raid_ready.yaml`, onyxia `gate`: add that UBRS needs one Seal of Ascension holder in the group.
4. `config/calendar.yaml` line 269, "bosses -10 to -60% health (Wild King -60%)": Blizzard corrected itself on Dec 17:
   "This was a typo and the reduction of 40% was what was intended."
5. `research/priest/notes-2026-12-25-minmax/07-raids.md`, Onyxia lockout "**Conflict:** ... Unresolved": resolved as
   weekly (Blizzard, two posts). Same file, "Turn-in needs (take the quest first; the items do not drop without it)":
   the order is token first; Loren Ravenlock gives the quest only with the token in bags, then the dungeon items drop.
6. `research/priest/notes-2026-12-25/08-raid-prep.md` line 61 and `research/priest/README.md` line 40, world buffs
   "B (four guides quote it)": now **A + T** (Blizzard's Nov 23 text and the buff tooltips, both read today).
   Line 141, "NA raid reset Tuesdays 7 AM PST | warcrafttavern | B": now A; in Phoenix that is 8:00 am.
7. `08-raid-prep.md` line 140 (the Brooch): add Honored, Filigree 200g, 2 Arcanite Bars, 1 Greater Eternal Essence.
8. `docs/FOREVER-SYSTEMS.md` and `research/priest/route-53-60.md` do not say Mount Hyjal is a level 56 to 60
   questing zone open from 54 with two flight paths, or that UBRS is key-locked.

## Still unknown

- **UBRS size, 5 or 10.** Settled by one look at the group in game, or a Blizzard statement.
- **Whether a level 58 or 59 can zone into a raid.** Settled by anyone trying it.
- **Minimum level of the six token quests and of Blood and Thunder** (guide says 55). ForeverDB shows "?" for 98974.
- **Black Dragonspawn Eye rate per mob** beyond Rage Talon Dragonspawn, and how many drop per corpse.
- **A Blizzard statement that one Brooch serves the group** (two guides say so).
- **The Watchers numbers** (770 a boss in our file; conquestcapped says only "on every kill") and the first ring's cost.
- **Guardians of Hyjal past 850 reputation.** Only 850 of the 3,000 for Friendly is accounted for by quests.
- **Twisted Bough drop chance; Taldramir steps after the six ritual items.** Method marks them work in progress.
- **Whether the reset stays at 15:00 UTC in summer** (if it follows Pacific time: 7:00 am Phoenix).
- Not read: Wowhead's full pages (bot wall), Icy Veins and skycoach in the browser (challenge pages; two pages went
  through WebFetch instead).

## In-game checks

1. At the top of the Kargath tower, talk to Warlord Goretooth: report whether he offers "Blood and Thunder" at your level.
2. Next time you are in a Lower Blackrock Spire group, open the raid or party frame: report how many players the group
   was allowed (5, or more) and whether the left-hand door upstairs was locked.
3. At 60, type `/raidinfo`: report what it lists and each "resets in" time (this also confirms the Tuesday 8 am reset).
4. At the Watchers camp (Winterspring 52.8, 40.4), mouse over Nelanna Keeneye's goods: report the first ring's price
   or quest, and the Intricate Filigree's price and standing.
5. When a tier token drops, talk to Loren Ravenlock (Hyjal 68.5, 47.8): report the quest's level requirement.

## Sources read

| Source | Date | Grade |
|---|---|---|
| news.blizzard.com/en-us/article/24320506 "Raids Now Live!" | Dec 3, updated | A |
| worldofwarcraft.blizzard.com/en-us/news/24303009 "Raid Overview" | Oct 20 | A |
| us.forums.blizzard.com/en/wow/t/2403040 (.json, all 29 posts, hotfixes Nov 6 to Dec 18) | to Dec 19 | A |
| Forum t/2452040 (Kaivax on lockouts), t/2455660 (letter), t/2453136, t/2452142 (PTR), t/2446821, t/2454836, t/2433666 (players) | Dec 11 to 24 | A (staff), C (players) |
| nether.wowhead.com/forever/tooltip: 20 quests, 12 items, 7 spells, 2 npcs (ids in the tables above) | read Dec 25 | T |
| /tmp/src/wowsims-forever db.json (items, zones); /tmp/src/wow-ui-source (nothing on lockouts or entry) | about Dec 22 | T |
| foreverdb.net: 28 quest pages, /quests/mount-hyjal, /raids/prep and the three raid pages, /raid-launch, /guide/onyxia-attunement, /dungeon/229-blackrock-spire, two reputation pages, two articles | Nov 22 to Dec 24 | B+ where "seen in Forever", else B |
| conquestcapped.com/guides/wow-forever/: 14 pages (onyxia-attunement Dec 8, ubrs-key Nov 16, attunements, the-watchers-reputation, barrow-deeps-guide, how-to-get-to-mount-hyjal, upper-blackrock-spire-guide, raid-consumables Dec 24, tier-tokens, guardians-of-hyjal Dec 23, onyxias-lair-guide, raids-overview, taldramir, world-buffs) | Nov 16 to Dec 24 | B |
| warcrafttavern.com/forever/guides/: onyxias-lair-attunement-horde, lower-blackrock-spire-quests (says "based on WoW Classic"), upper-blackrock-spire, raids, onyxias-lair, hyjal-summit, barrow-deeps | undated | B (the LBRS page C) |
| method.gg: Taldramir guide; Holy priest gear page ("5-day reset") | after Dec 9; Dec 16 | B / C |
| icy-veins.com "only one raider needs the key" (WebFetch) | Dec 16 | B |
| lfcarry.com wow-forever-upper-blackrock-spire (WebFetch, stored copy) | Dec 3 | C |
| His records: `wowgold quests` on /tmp/datastore | Dec 25 | measured |
