# Solo zones 53 to 56 for the priest: what is still open, and the order (2026-12-25)

Grades: **MEASURED** = his own records or players' recordings; **SOURCED** = forever-db tables or the Polestar
Horde guide; **ESTIMATE** = my arithmetic on top of those, not a fact. Classic knowledge was not used.

How the numbers were made (scripts in `/home/user/work/scripts/`: `load.py`, `an.py`, `gd.py`, `tl.py`):
- Quests: forever-db `quest.jsonl`, level 47 to 60, not repeatable, side Horde or both, race mask open to Undead,
  class mask open to Priest. "Open" = not among his 724 turned-in ids (`wowgold quests --json`, Dec 25 22:42 UTC).
  A quest in his log counts as open (its XP is not paid yet).
- Zone = the quest's `zone_area`, named from the area table in Polestar's addon (`Polestar_ItemDB/Forever.lua`).
  Winterspring includes area 1216 (the Timbermaw quests given at the tunnel and Felpaw; id named from his log zones).
- Solo = type 0 or none; group = type 1 (elite/group); dungeon and raid = types 81 and 62.
- "Routed" = the quest has an `accept` line in Polestar's Horde 50-60 guides. This is the firm figure: forever-db
  alone also holds alternates (five "Salve via ..." of which one can be done), Alliance-side copies marked "both"
  and level-60 leftovers, so "all in database" is an upper bound.
- XP is the quest's base XP at full value. A few database values already carry a player's +3% (Into the Depths
  9,836 against 9,550), so sums can run up to 3% high.

## 1. Open quests per zone (SOURCED unless marked)

| Zone | Routed solo open: quests / XP | All solo open in database: quests / XP | Routed quest levels | Open group + dungeon: quests / XP (share of open quests) | Givers (routed) | Routed XP he can accept at 53 | First XP loss at level (routed value kept at 55 / at 56) | Creature levels in the zone | Done by him: quests / XP |
|---|---|---|---|---|---|---|---|---|---|
| Un'Goro Crater | 35 / 155,625 | 42 / 180,875 | 50-56, median 53 | 3 / 20,450 (6%) | 20 | 155,625 | 56 (100% / 99%) | 49-54 | 0 / 0 |
| Western Plaguelands | 25 / 107,125 | 37 / 156,318 | 52-58, median 55 | 14 / 93,750 (27%) | 15 | 102,075 | 58 (100% / 100%) | 51-57 | 3 / 1,410 |
| Felwood | 21 / 102,400 | 27 / 111,476 | 51-59, median 55 | 1 / 6,800 (3%) | 15 | 102,400 | 57 (100% / 100%) | 48-54 | 2 / 9,300 |
| Winterspring + Timbermaw | 23 / 101,550 | 39 / 158,275 | 52-60, median 56 | 7 / 48,200 (15%) | 16 | 91,200 | 58 (100% / 100%) | 54-59 | 0 / 0 |
| Azshara (leftovers) | 24 / 88,150 | 36 / 143,550 | 48-55, median 53 | 3 / 23,900 (7%) | 13 | 88,150 | 54 (98% / 97%) | 47-54 | 16 / 57,200 |
| Eastern Plaguelands | 18 / 80,325 | 46 / 200,125 | 55-58, median 56 | 16 / 108,450 (25%) | 8 | 67,925 | 61 | 54-59 | 0 / 0 |
| Silithus | 13 / 80,050 | 27 / 153,800 | 55-60, median 58 | 20 / 124,200 (42%) | 7 | 0 (73,450 at 54) | none before 60 | 55-60 | 0 / 0 |
| Mount Hyjal (new zone) | 93 / 370,175 | 133 / 546,650 | 56-60, median 58 | 0 / 0 | 46 | 153,775 (328,125 at 54) | none before 60 | 56-60 | 0 / 0 |
| Feralas (second loop he skipped) | 9 / 40,150 | 28 / 44,850 | 47-52, median 50 | 2 / 10,600 (6%) | 4 | 40,150 | 53 (81% / 69%) | 41-51 | 4 / 14,900 |
| Blasted Lands | 6 / 28,950 | 19 / 99,650 | 50-54, median 50 | 3 / 24,450 (13%) | 2 | 28,950 | 56 (100% / 83%) | 45-54 | 3 / 2,270 |
| Burning Steppes | 6 / 26,300 | 6 / 26,300 | 50-54, median 54 | 2 / 10,400 (25%) | 5 | 26,300 | 56 (100% / 98%) | 50-56 | 0 / 0 |
| Tanaris (leftovers) | 4 / 16,700 | 37 / 217,600 (30 are level 60) | 53-54 | 6 / 37,100 (13%) | 2 | 16,700 | 59 | 42-50 | 18 / 60,700 |
| Searing Gorge (leftovers) | 4 / 6,110 | 12 / 42,360 | 50 | 3 / 17,000 (20%) | 2 | 6,110 | 56 (100% / 80%) | 45-56 | 3 / 10,090 |
| The Hinterlands | 0 / 0 | 21 / 19,600 (18 have no XP value) | - | 2 / 14,350 | 0 | 0 | - | 42-51 | 23 / 110,726 |
| Deadwind Pass | no quest carries a Deadwind area id | | | | | | | 55-60 | |
| Shen'dralas | 0 open quests at level 47+ under its area id (16651) | | | | | | | 39-60 | |
| Riverglades | 0 open quests at level 47+ (area 16591); he has its flight point | | | | | | | 36-43 | |

Notes on the columns:
- "First XP loss at level" applies the recorded rule (MEASURED, players' recordings: 100% up to 5 levels over the
  quest, 80% at +6, 60% at +7, 50% from +8) to the lowest routed quest level. The percentages are the share of the
  zone's routed XP still paid at 55 and at 56.
- "Creature levels" are Polestar's zone ranges (SOURCED: 10th to 90th percentile of normal creatures by spawn count,
  `addon/Polestar/Maps/ZoneLevels.lua`). At 55 a zone whose creatures are 49-54 pays less per kill (MEASURED rule
  from the task brief: a creature 4 levels under pays about 70%).
- Every routed quest of Un'Goro, Felwood and Azshara has a minimum level of 53 or less: nothing there waits for a
  level. Winterspring keeps 10,350 XP behind level 55, the Western Plaguelands 5,050 behind 55, the Eastern
  Plaguelands 12,400 behind 54.
- Mount Hyjal is the largest pool in the game for him (93 routed quests, 370,175 XP, no group quests in the data)
  but its quests are level 56-60 among creatures 56-60: it is the 57-59 zone, not a 53-56 one.

## 2. What he has done and what he is carrying (MEASURED: his synced log, Dec 25 22:42 UTC)

- **Done, level 47+ quests by zone** (last column above): Hinterlands 23, Tanaris 18, Azshara 16 (57,200 XP),
  Feralas 4, Searing Gorge 3, Blasted Lands 3, Western Plaguelands 3, Felwood 2. Nothing in Un'Goro, Winterspring,
  Eastern Plaguelands, Burning Steppes, Silithus or Mount Hyjal.
- **Ready to turn in, 9 quests, about 50,900 base XP** (52,400 with his +3%): Felwood 5 quests 20,350 (A Husband's
  Last Battle 4,900; Collection of the Corrupt Water 3,800; Well of Corruption 5,450; A Strange Red Key 5,650;
  Speak to Nafien 550), Sunken Temple 2 quests 21,450 (handed in in Tanaris), Delivery to Andron Gant 2,550
  (Azshara), In Defense of Frostwolf 6,600 (Alterac Valley). He needs 53,100 for 54 (ESTIMATE from "about 68%"),
  so the hand-ins alone bring him to the edge of 54.
- **In progress, solo**: Felwood 3 (Cleansing Felwood, A Sampling of Putrescence 1/8, Wild Guardians: 17,100);
  Azshara 6 (28,150; two are level 48 and drop to 80% at 54); Un'Goro errands held from other zones 4 (Bungle in
  the Jungle 5,250; Super Sticky 5,450; Un'Goro Soil 4,700; Bone-Bladed Weapons 5,100 = 20,500); Burning Steppes 2
  (7,450); Searing Gorge 1 (4,700).
- **In progress, group or dungeon**: Verifying the Corruption (Felwood elite, 6,800), Summoning Shadra, WANTED:
  Overseer Maltorius, and 11 dungeon quests (Blackrock Depths 5, Blackmaw Hold 2, Blackrock Mountain 1, Sunken
  Temple 1, Blood of Morphaz).
- His RestedXP position: chapter "53-54 Felwood", step 25. Flight points he lacks for this plan: Marshal's Refuge
  (Un'Goro); he has Gadgetzan, Bloodvenom Post, Everlook, Valormok, Flame Crest, Thorium Point, Kargath, Undercity.

## 3. Polestar's Horde order next to RestedXP's chapters

Polestar (SOURCED: guide headers in `guides/forever/horde/50-60/`, `guides/forever/50-60/mount-hyjal.guide`,
levels from `data/route-levels.json`; "recorded" = MEASURED, median of players who ran the guide):

| # | Polestar guide (what it really covers) | Model levels | Recorded levels (players) | Open to him: quests / XP |
|---|---|---|---|---|
| 1 | Un'Goro Crater, Gadgetzan | 50.4 - 51.6 | 51.95 - 53.75 (16) | 28 / 123,575 |
| 2 | Azshara in one pass, Felwood I (Emerald Sanctuary to Timbermaw), Everlook yetis | 51.5 - 53.3 | 53.69 - 55.21 (12) | 43 / 166,050 |
| 3 | Felpaw and owlbeasts, Felwood north to south, Feralas, Thunder Bluff | 53.1 - 53.7 | 54.79 - 55.66 (7) | 7 / 18,570 |
| 4 | Kalimdor 54+ loop (Valormok, Felwood, Timbermaw, Moonglade, Frostfire), Searing Gorge II, Burning Steppes, Swamp, Blasted Lands, Felstone Field | 53.6 - 55.1 | 54.23 - 55.47 (5) | 49 / 207,495 |
| 5 | Western then Eastern Plaguelands in one sweep, Shadow Hold in Felwood, Everlook | 55.0 - 56.9 | none | 49 / 223,325 |
| 6 | Mount Hyjal | 56.8 - 59.1 | 56.49 - 59.53 (7) | 118 / 434,875 |
| 7 | Winterspring and northern Felwood | 59.0 - 59.5 | none | 13 / 67,850 |
| 8 | Tanaris, Silithus, Un'Goro leftovers | 59.4 - 60.4 | none | 30 / 167,350 |

RestedXP chapters on his disk (names only, text not readable): 52-53 Azshara; 53-54 Felwood; 54-55 Un'Goro Crater;
55-56 Felwood/Winterspring; 56-58 Western PL/Eastern PL; 58-59 Winterspring/Silithus I; 59-60 Winterspring/Silithus II.

Where they differ:
- **Un'Goro**: Polestar runs it first (50-52 by its model; its players really ran it at 52-53.75). RestedXP runs
  it at 54-55. Both keep it before the Plaguelands. For him it is untouched, which is the single largest fact here.
- **Azshara**: both put it at 52-53. He left it part done (16 done, 24 routed open).
- **Plaguelands**: Polestar starts the Western Plaguelands at 54-55 and sweeps both at 55-57; RestedXP waits to 56.
- **Mount Hyjal**: on Polestar's route at 57-59; no RestedXP chapter is named for it (whether its Winterspring/
  Silithus chapters go there is unknown).
- **Blasted Lands, Burning Steppes, Searing Gorge**: one Eastern Kingdoms pass at 54-55 in Polestar; not named in
  RestedXP's chapter titles.

## 4. Recommended order 53 to 56

He needs **407,800 XP** to reach 56.0 (521,800 from 53.0, MEASURED level table, less the roughly 114,000 he has;
the 114,000 is the brief's figure). The order is his RestedXP order, which the numbers support:

| Leg | Where | Routed solo quest XP (SOURCED, base) | With his +3% | Plus kills at 25% to 50% of quest XP (ESTIMATE) | Level at the end (ESTIMATE) |
|---|---|---|---|---|---|
| 1 | **Felwood, finish the chapter he is in** | 62,800 | 64,700 | 80,400 - 96,100 | 54.16 - 54.25 |
| 2 | **Un'Goro Crater**, by Gadgetzan | 165,525 | 170,500 | 211,900 - 253,300 | 55.36 - 55.68 |
| 3 | **Felwood's tail and Winterspring** (Shadow Hold, Timbermaw, Everlook) | 94,750 | 97,600 | 121,300 - 145,000 | 56.03 - 56.48 |
| | **Total** | **323,075** | **332,800** | **413,600 - 494,400** | 56.0 needs 407,800 |

What each leg holds:
1. **Felwood, 62,800**: the five ready hand-ins (20,350); the three in progress (17,100); their follow-ups Seeking
   Spiritual Aid, Cleansed Water Returns to Felwood, Corrupted Sabers, Speak to Salfa, Deadwood Ritual Totem, Stag
   Lord's Bauble (19,700); Deadwood of the North at Felpaw (5,650). Verifying the Corruption (elite, 6,800) is not
   counted. Do it first: he is already carrying it, and Felwood's creatures (48-54) are worth least later.
2. **Un'Goro, 165,525**: the 28 quests of Polestar's Un'Goro guide (123,575), the four Un'Goro errands in his log
   (20,500, handed in at Gadgetzan, Thunder Bluff and Orgrimmar) and the two Sunken Temple hand-ins in Tanaris
   (21,450; the database's own figures say 22,093). Not counted: seven more routed quests (32,050: the Linken's
   Sword chain that leaves the zone, The Mighty U'cha, The Bait for Lar'korwi), 2 group quests and 1 dungeon quest.
   Twenty givers, mostly at one camp; quests level 50-56, so all of it pays 100% through 55 and 99% at 56, but the
   creatures are 49-54: it is worth most at 54 and should not slip past 55. This is the leg that decides the plan:
   it is 40% of the XP he needs and he has done none of it.
3. **Felwood tail and Winterspring, 94,750**: Felwood's later links (Dousing the Flames of Protection, Rescue From
   Jaedenar, Retribution of the Light, The Remains of Trey Lightforge, A Final Blow, Wild Guardians part 2: 38,850,
   quest levels 55-58) and Winterspring's routed quests of level 56 or less (55,900 after Deadwood of the North is
   taken out: Everlook Report, Duke Nicholas, Chillwind Horns, Runecloth, Timbermaw Reinforcements, Are We There
   Yeti, Strange Sources, the Winterfall chain to Toxic Horrors, Winterfall Ritual Totem). Winterspring's creatures
   are 54-59, so this leg fits 55 and not earlier. Left for 58-59, as both guides do: 40,000 of routed Winterspring
   quests at level 57-60.

Even at the low kill figure the three legs reach 56 (413,600 against 407,800); at his measured overall mix (quest
XP was 59% of all his XP Dec 19-25, MEASURED, dungeons included, which would be kills at about 69% of quest XP)
he reaches 56 about halfway through leg 3. Legs 1 to 3 are three regions and two long moves (Felwood to Tanaris,
Tanaris to Everlook), which matters because flights were 17% of his online time (MEASURED).

**If he is short of 56 after leg 3, or wants out of Kalimdor**: the Western Plaguelands opener is the next best
pool (routed quests of level 56 or less: 21 quests, 87,325 XP; creatures 51-57; one walk from Undercity) and it
sits on the way to the Blackrock dungeons. It is the alternative to leg 3, not an addition before it.

**Not recommended as a solo leg now**:
- **Azshara leftovers** (88,150 routed): his measured rate there was 20,000 XP an hour over 77 minutes (MEASURED,
  Dec 24), against 36,000 in Searing Gorge and 43,000-48,000 in the Hinterlands. Its creatures are 47-54 and two of
  his held quests fall to 80% at 54. Do it only on the trip to Blackmaw Hold, whose entrance is in Azshara
  (SOURCED: players' recordings, Azshara map 35.0, 23.5). Why Azshara was slow for him is not known.
- **Burning Steppes** (26,300), **Searing Gorge leftovers** (6,110 routed): too small for a leg. They sit beside
  Blackrock Depths and Blackrock Spire, so they belong to the dungeon block's trips.
- **Blasted Lands** (28,950 routed): five level-50 collection quests whose drops come off creatures 45-53; it
  loses 17% at 56 and is a detour from everything else.
- **Feralas second loop** (40,150 routed, level 47-52): already at 81% at 55. Worth it only on a Dire Maul trip.
- **Eastern Plaguelands, Silithus, Mount Hyjal**: creatures 54-60 and quests 55-60; these are the 56-60 pools
  (80,325 + 80,050 + 370,175 routed) and nothing is lost by waiting.

**Pick up for the dungeon block while there** (SOURCED for where the quest is; the dungeon list is the route page's):
- Felwood and Winterspring: the Timbermaw quests (Deadwood of the North, Deadwood Ritual Totem, Winterfall Ritual
  Totem, Runecloth). The route page says three Blackmaw Hold quests (The Twin Bears, A Lost Memento, Blackmaw
  Reclamation: 35,800 XP) need Timbermaw at Neutral; that is a guide's claim, unchecked, and forever-db holds no
  reputation reward for these quests, so how much standing they give is unknown.
- Gadgetzan and Un'Goro (leg 2): The God Hakkar (15,400) is still open in his log; Larion and Muigin (5,100) and
  Marvon's Workshop (2,550) are in the Un'Goro set and lead to Zapper Fuel (Sunken Temple, route page). The route
  page also lists an Un'Goro vial for The Love Potion (Blackrock Depths).
- Burning Steppes, on the first Blackrock Depths trip: A Taste of Flame (5,450, leads to the dungeon part, 11,450)
  and The Rise of the Machines (5,450, leads to 12,400); Tablet of the Seven and Broodling Essence are already in
  his log.
- Western Plaguelands, if he goes: Scholomance (838) and Skeletal Fragments (964) start at the Bulwark at 55.

## 5. What is unknown

- **XP an hour in Felwood, Un'Goro and Winterspring for him**: never measured. The only measured field rates are
  Azshara 20k, Searing Gorge 36k, Tanaris 31k, Hinterlands 43-48k. The kill share (25% to 50% of quest XP) is an
  estimate; his overall 59% quest share includes dungeons and rested XP.
- **His exact XP into 53**: "about 68%" (114,000) is the brief's figure, not read from a sync here.
- **Whether every database quest exists in the live game**: forever-db's prerequisite links are partly Classic's
  (route page). The routed figures are safer because Polestar's guides are run by players, but only guides 1 to 4
  and Mount Hyjal have recorded runs; guide 5 (Plaguelands) and 7 (Winterspring) have none.
- **Group or elite flags**: only the quest's type field. A solo-typed quest can still target elites (Cleansing
  Felwood's droppers include one; the Blasted Lands droppers are flagged elite in the npc table), so "solo" means
  "not marked group".
- **Quests with no XP value in the database**: 4 of Winterspring's open solo quests, 3 of Felwood's (the Salve
  alternates), 4 of the Eastern Plaguelands', 18 of the Hinterlands'. They count as 0 here.
- **Quests with no zone**: 198 open solo quests carry no area id (142 of them no XP): class, profession, event and
  city quests. They are in no zone row.
- **Deadwind Pass, Shen'dralas**: Polestar gives them creature ranges (55-60, 39-60) but forever-db has no open
  level 47+ quest under either area. Whether they have quests the database lacks was not checked on the web
  (no web call was used; the local data settled the order).
- **Darkspear Islands** (area 16606, new): 8 open quests, 35,210 XP, levels 49 and 59-60, titles "Conflict at /
  Battle for Darkspear Islands". What they are (battleground, event or zone) is unchecked.
- **RestedXP's actual steps**: only chapter names were readable, so the comparison is by chapter title.
- **Timbermaw standing**: his current standing and the standing each quest gives are not in the data read here.
