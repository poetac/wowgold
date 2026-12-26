# 06: the level 55-60 dungeons at 60, for a Holy priest gearing for raids

Research agent 06, 2026-12-25. Scope: keys, access, lockouts, loot, dungeon quest chains at 60. No XP or route work.
Scratch: `/tmp/a06/rank.py` (re-ranks the healer CSV). Grades: **measured** (his sync or our house data), **T** (Forever tooltip read today, or the simulator
database built from game files), **A** (Blizzard), **B** (Forever guide; count given), **C** (one site), **unknown**.

Warning: Warcraft Tavern's pages for Blackrock Spire, Stratholme, Scholomance and Dire Maul each say they are
"currently based on WoW Classic". They are not Forever evidence. Its pages for the new dungeons are.

## Answers

### 1. The dungeons (level ranges are the in-game Group Finder's, per Tavern, B; new ones also Blizzard, A)

| Dungeon | Where | Levels | Size | Bosses | Grade and source |
|---|---|---|---|---|---|
| Sunken Temple | Swamp of Sorrows | 50-60 | 5 | 6 Real-dropping encounters | B Tavern; T db zone 1477 |
| Blackrock Depths | Blackrock Mountain | 52-60 | 5 | 29 loot sources in the db | B; T db 1584 |
| Dire Maul East | Feralas | 54-60 | 5 | 5 + Isalien (summoned) | B; T db 2557 |
| Lower Blackrock Spire | Blackrock Mountain | 55-60 | 5 | 9 + 7 rares + Mor Grayhoof | B; T db 1583 |
| **Blackmaw Hold (new)** | Azshara tunnel 38.7, 33.4 | 55-60 | 5 (A: "nine new five-player dungeons") | 7 + 4 to 6 rares | A news/24301455; B Tavern, Method; T db 16554 |
| Dire Maul West, North | Feralas | 56-60 | 5 | West 5 (+ Hel'nurath); North 6 | B; T db |
| **The Shaper's Terrace (new)** | Un'Goro 48.1, 6.1 | 58-60 (quests open at 55) | 5 (A) | 10; bosses level 61-62 | A; B x3 (Tavern, Method, ConquestCapped); T db 16667 |
| Stratholme Main Gate (Live), Service Gate (Undead) | Eastern Plaguelands | 58-60 | still unknown in Forever (Classic: 5) | Live about 9, Undead 6 | B; T db 2017. One instance, one lockout (C: ConquestCapped) |
| Scholomance | Western Plaguelands | 58-60 | still unknown (Classic: 5) | 13 Real bosses | B; T db 2057 |
| Upper Blackrock Spire | Blackrock Mountain | 59-60 | **10: B, weak.** Tavern says "10-man" (Classic-based page); ConquestCapped key page says "groups of ten players" but its dungeon page says "up to 10 in Classic; no different cap announced for Forever" | 6 + Jed (rare) + Valthalak (quest) | B x2, both leaning on Classic; in-game check 1 |

Not 55-60: **Alcaz Prison** is 48-53 (A) / 48-55 (B); its loot is item level 52-55 (T db). **Ruins of Lordaeron** is
15-20 (A). The other new ones are lower still (Hall of Thanes 13, Excavation Site 24, City of Dalaran 28, Drowned City
35, Krol'dok 40). Two more dungeons are datamined (Manor Mistmantle, Half-Pint Tavern) and 2+2 are on the roadmap for
spring and summer (B Tavern). **No heroic or challenge mode exists**: "Every dungeon has only one difficulty" (B
Tavern). The simulator db has no difficulty other than 1 for dungeons (T).

### 2. Keys and access

| Key | Still in Forever? | How | Cost | He has it? |
|---|---|---|---|---|
| Shadowforge Key (11000), BRD shortcut doors | Yes: item and quests 3801, 3802 have Forever tooltips (T) | Dark Iron Legacy: die, speak to Franclorn's ghost, kill Fineous Darkvire in BRD, place Ironfel. Open from level 48 (B x1 ConquestCapped) | free; one BRD run | **No** (measured: 3801/3802 not in his 724 done quests; not in bags or bank) |
| Crescent Key (18249), Dire Maul West and North doors | Yes (T) | Drops from Pusillin, Dire Maul East, **76.2%** (T); one holder opens for the group (B x2) | free; one East run | No (measured) |
| Key to the City (12382), Stratholme Service Gate | Yes (T) | Drops from Magistrate Barthilas, **91.8%** (T). **Not needed to do either side**: enter by the Main Gate and walk through (B x2) | free | No (measured) |
| The Scarlet Key (7146), Scarlet Bastion doors in Stratholme Live | Item exists (T); the Stratholme use is from a Classic-based page (B weak) | Scarlet Monastery Library | - | **Yes, in his bank** (measured). Carry it to Stratholme |
| Skeleton Key (13704), Scholomance gate | Yes: all 8 Horde quests have Forever tooltips (T) | Bulwark chain: Scarlet Diversions 5096, All Along the Watchtowers 5098 (level 56 quest), Scholomance 838, Skeletal Fragments 964 (15), Mold Rhymes With... 5514, Fire Plume Forged 5802, Araj's Scarab 5804 (level 60 quest), The Key to Scholomance 5511. Final quest needs level 55 (C). A rogue or a Seaforium charge also opens the gate (B x2) | **15g** to Krinkle Goodsteel (T, quest 5514) + 2 Thorium Bars | No (measured). Not needed if anyone in the group has it |
| Seal of Ascension (12344), door to Upper Spire | Yes: ring, item level 61, binds on pickup (T). Method and ConquestCapped's key page (both Forever-specific: the giver now shows as "Scarshield Infiltrator") say the door needs it, **one holder per group**. ConquestCapped's older attunements page says the item "is missing from the game data": out of date, the tooltip exists | Unadorned Seal (trash drop) + three gems from Omokk, Voone, Wyrmthalak (quest 4742), then Emberstrife in Dustwallow (4743). Quests need **level 57** (B x2). Gems about 1 kill in 3 each, one copy per kill, so about **5 Lower Spire runs** on average (C, from Wowhead drop counts). Emberstrife: 3 players with a healer (Method) | free; time | No (measured) |
| Blackmaw Hold | No key, no attunement (B x3). Two of its quests need Neutral with Timbermaw Hold (C Method): he is Hostile (-3125, measured) | - | - | - |
| The Shaper's Terrace | "No attunement, no key and no quest that opens the door" (B x2). A full clear uses **15 each of red, blue, green, yellow Power Crystals** from Un'Goro to call four bosses (B x3) | - | 60 crystals, free | check his bank for crystals |
| Dire Maul North inner door | Gordok Inner Door Key from Guard Mol'dar 16.3% (T), or a rogue, Seaforium, Truesilver key (Classic-based page) | - | - | - |

Keys go on a keyring and take no bag slot (C ConquestCapped). The addon does not sync a keyring, so "he has none" rests
on bags, bank and completed quests (measured, sync of Dec 25).

### 3. Lockouts and limits

| Question | Answer | Grade |
|---|---|---|
| Entries an hour | "Players can now reset and enter **each dungeon** a maximum of 5 times per hour (was 10)" (Nov 20 hotfix, Blizzard text copied by Tavern) | A (copy) |
| Per dungeon or pooled; per character or per account | Blizzard has not said. Read literally it is per dungeon | unknown (Timesaver, Nov 21, lists all three as unconfirmed) |
| Daily cap on entries | None announced | unknown |
| Saved lockouts for dungeons | None seen: his synced lockout list is empty after an Alcaz clear on Dec 24 | measured |
| Reals | Each boss drops its Real once a day (Method: "daily lockout"; ConquestCapped: "once per day per character", "players report"). Every player loots their own | B x2 |
| Real cap | **Conflict: 165 (Method) against 250 (ConquestCapped).** Method's is the number in our files | B x1 each; in-game check 2 |
| Real quest | "Show Me the Money!" from Pix Xizzix needs level 55; Reals looted before taking it are said not to count | C |

Reals per full clear (Method, page updated since our Dec 25 note; "confirmed" rows only): Scholomance 13, Lower Spire
10, Shaper's Terrace 10, Stratholme Live 8, Stratholme Undead 7, Blackmaw Hold 7, **Upper Spire 6** (Drakkisath 3),
Sunken Temple 6, Dire Maul East 5, West 5, North 3 (King Gordok only). Blackrock Depths: 11 confirmed so far (Fineous,
Incendius, Bael'Gar, Angerforge, Argelmach, Hurley, Phalanx, Flamelash, Magmus 1 each, Emperor 2; the Seven unconfirmed;
the early bosses and Moira 0). Rares give none.

### 4. Healer loot, ranked

Weights: healing 1, Spirit 1.34, Int 0.84, mp5 2.7, 1% spell crit 5.4, Stamina 0. Stats and sources: simulator db via
the CSV (T). Drop chances: Forever Wowhead tooltips read today (T; they are Wowhead's kill counts). "(new)" = not in
`06-preraid-gear.md`, `config/gear.yaml` or the Dec 21 pre-BiS file as a ranked pick.

| Slot | Best from dungeons (score; stats; source; chance) | Next | For scale (not a dungeon drop) |
|---|---|---|---|
| Head | Devout Crown 60 (20h, 24 Int, 15 Spi; Gandling 9.3%) | Crown of Caer Darrow 54 (new; quest The Lich, Ras Frostwhisper 5466); Slime-Resistant Shroud 45 (new; Shaper's quest 97049) | Bad Hat 74 (quest) |
| Neck | Animated Chain Necklace 42 (33h, 7 Spi; Ramstein 10.9%) | Heart of the Fiend 35 (new; Kirtonos 19.1%); Tooth of Gnarr 32 (Drakkisath 23.2%) | - |
| Shoulder | Mantle of the Scarlet Crusade 46 (Willey 16.6%) = Mantle of Lost Hope 46 (Roccor, BRD, 22.2%) | Devout Mantle 41 (Solakar, Upper Spire, 19.0%) | - |
| Back | Archivist Cape **of Healing** 44 (33h, 4 mp5; Galford 18.8% for the cape, suffix chance unknown) | Soulwoven Drape 36 (new; Vectus **3.3%**); Amplifying Cloak 34 (Kalendris 18.1%); Cloak of the Cosmos 32 (Immol'thar 19.6%) | Drape of Recovery 42 (75 Reals) |
| Chest | Embrace of the Wind Serpent 82 (epic; Sunken Temple, **1.9%**; db says Avatar of Hakkar, tooltip says Shade of Hakkar) | **Robes of the Exalted 80** (Baron 14.1%); Devout Robe 60 (Drakkisath 9.9%); Mindsurge Robe 58 (new; tribute chest: 20h, 13 Int, 10 mp5) | Truefaith 94 |
| Wrist | **Wyrmthalak's Shackles 40** (new to the ranked list; 20h, 15 Spi; reward of **Warlord's Command 4903**, the first Onyxia chain step) | Verek's Loyal Wraps 39 (BRD 29.7%); Tearfall Bracers of Healing 34 (new; The Unforgiven 16.9%, suffix) | - |
| Hands | Hands of the Exalted Herald 58 (Moira 22.1%) | Devout Gloves 46 (owned); Freewind Gloves 44 (new; quest 4983, Lower Spire) | - |
| Waist | Whipvine Cord 53 (Alzzin 16.8%) | Grimgore Noose 40 (new; Timmy 17.9%) = Devout Belt 40 (worn) | Penitent's Cinch 55 (100 Reals) |
| Legs | Padre's Trousers 73 (Illyanna 21.2%) | Devout Skirt 67 (new; Baron 9.4%) = Senior Designer's Pantaloons 67 (Fineous 21.4%); Wolfshear Leggings 60 (new; Gizrul 23.6%) | - |
| Feet | Ogreseer Tower Boots 54 (rare spawn Lord Magus 29.6%) | Boots of the Full Moon 51 (new; Kromcrush 23.5%, so not on a tribute run); Faith Healer's Boots 50 (Rend 16.1%) | - |
| Ring | Band of Mending 45 (db: Balnazzar, and Sothos and Jarien's Heirlooms; tooltip shows no drop line today) | Rosewine Circle 40 (Urok 23.7%); Emperor's Seal **of Healing** 37 (new; Emperor 18.2%, suffix); Royal Seal of Alexis 33 (new; quest Ramstein 6163) | Fordring's Seal 42; Blessed Band 42 |
| Trinket | **Royal Seal of Eldre'Thalas: 22 anywhere, 43 in Cavernous areas** (22h + 16 Spi; T x2) | Burst of Knowledge 22 (8 mp5; Flamelash 23.9%; use: spells cost 150 less for 10 s); Mindtap Talisman 16 (6 mp5; Kalendris 18.6%); Second Wind 15 (Argelmach 22.0%; doubled in Mountainous areas) | Serenity Field 21 + use |
| Main hand | Gift of the Elven Magi 153 (135h; tooltip: **Grand Crusader Dathrohan 17.2%**, db: Balnazzar; same fight) | Hammer of Revitalization 144 (Isalien 18.6%) = Lorespinner 144 (quest 7489); Masterwork Crimson Hammer 140 (Hammersmith 33.3%) | - |
| Off hand | Penelope's Rose 45 (quest Kirtonos the Herald 5384) | Tome of Divine Right 42 (Mor Grayhoof 19.7%); Thaurissan's Royal Scepter 40 (Emperor 17.6%) | - |
| Staff | **Redemption 179** (new; 131h, 12 Spi, 12 mp5; Willey 17.2%) | Staff of Metanoia 177 (Jandice 12.4%); Quel'dorai Channeling Rod 171 (new; Lethtendris, Dire Maul East, 23.6%, wearable at 53); Guiding Stave of Wisdom 157 (new; Emperor 17.8%) | Argent Crusader 174; Brightwood 187 |
| Wand | Wand of Eternal Light 19 (BRD Secret Safe or Watchman Doomgrip) | Bonecreeper Stylus 15 (Gandling 12.4%) = Oblivion's Touch 15 (Darkreaver) | - |

Dagger plus off hand still beats every staff: Gift 153 + Rose 45 = 198 against Redemption 179.
**Blackmaw Hold and The Shaper's Terrace have almost nothing for a healer** (T db): Blackmaw's best is a Spirit trinket
with Strength; Terrace has Deeproar Cord (no healing, 34), Shaper's Robe 51 and Naturopathy Footpads 45 (both bind on
equip trash drops, so they can be bought) and the quest hood Slime-Resistant Shroud 45. Alcaz: nothing above 39.

### 5. Quest chains at 60

| Item | Answer | Grade |
|---|---|---|
| Tier turn-ins (Loren Ravenlock, Mount Hyjal 68.6, 47.6) | **The token comes first.** He gives the quest only with the raid token in your bags; quests are not shareable; the token is used up at the end and the Holy or Shadow piece is chosen then (ConquestCapped tier-tokens page). So nothing can be collected ahead of the token | C for the order; T for the lists below |
| Head 98974 The Eyes of the Spire | Corrupted Helm of the Sentinel + Eye of Blackhand + Eye of Drakkisath (one Upper Spire run) | T (quest tooltip) |
| Shoulders 98979 The Weight of the World | Token + Mantle of the Grand Crusader + Shattered Pauldron of Rivendare (both sides of Stratholme) | T |
| Chest 99025 Heart of Flesh, Heart of Stone | Token + Direhorn Matriarch's Heart + Stone Heart of the Watcher (Shaper's Terrace) | T |
| Hands 99010 Blood Pact | Token + Blood of Immol'thar (Dire Maul West) | T |
| Legs 99030 A Kingly Tribute | Token + Crown Jewels of Eldre'Thalas "from the Gordok Tribute Chest": a tribute run is required | T |
| Feet 99039 The Path of Frost | Token + Everfrost Sample + Gandling's Signet Ring (Scholomance; Ras is the frost boss by the earlier note) | T |
| Token group | Sentinel = Paladin, Rogue, Priest | C |
| Priest class book | **Exists.** Item 18362 "Holy Bologna: What the Light Won't Tell You": unique, priest only, **requires level 54**, starts quest 7504 (level 60), no bind line so it can be bought. Drops at random in Dire Maul (C). On our house Dec 24: lowest **37.5g**, median low 46g, about 18 listed | T; price measured |
| Royal Seal of Eldre'Thalas (18469) | Trinket, item level 62, binds on pickup, unique, priest: +15 Nature resistance, healing 22 / damage 7, **+16 Spirit in Cavernous or Underground areas** (tooltip and db agree). ConquestCapped prints "9 mana per 5 sec in Haunted areas" instead: the tooltip is better supported. The db marks **The Barrow Deeps and Onyxia's Lair Cavernous**; Hyjal Summit is not; also Blackrock Depths and Spire, Blackmaw Hold, Alcaz | T x2; C conflict |
| Tribute run | Kill only King Gordok; every guard left alive adds a buff and loot to the chest; needs the Gordok Ogre Suit (4 Bolt of Runecloth, 8 Rugged Leather, 2 Rune Thread, 1 Ogre Tannin) and a way past the inner door; Slip'kik's trap takes a Thorium Widget and Frost Oil (quest 1193, T). Buffs last 2 hours, end on death, and **"do nothing inside a raid"** | C (ConquestCapped); the Tavern page is Classic-based |
| Tier 0.5 chain | Starts at 58 with the bracers. **Cost conflict: about 220g (Tavern) against 600-700g and 12-20 hours (Method).** Awards a Legacy Point ("Lord Valthalak Laid to Rest", Method) | B x1 each |
| Master Spelunker | Clearing the 17 endgame dungeons once gives a Legacy Point, account-wide | B x2 (Tavern, ConquestCapped) |
| "The Dungeon Journal" | In this project it is his addon (ForeverDungeonJournal), whose run log is synced to `ledger/runs`. It shows **no run of any 55+ dungeon yet**; highest is Alcaz Prison, Dec 24. Whether the Forever client has Blizzard's own Adventure Guide was not settled | measured; unknown |

### 6. What to run, by value for a healer

1. **Stratholme Live** (58+): Gift of the Elven Magi 17%, Redemption 17% and Mantle of the Scarlet Crusade 17% (both
   Willey), Archivist Cape and Devout Gloves (Galford), Band of Mending, Masterwork Crimson Hammer. 8 Reals. Doubles
   with the tier shoulder quest, Argent Dawn reputation, the Key to the City.
2. **Stratholme Undead**: Robes of the Exalted 14% and Devout Skirt 9% (Baron), Animated Chain Necklace 11% plus the
   quest ring Royal Seal of Alexis (Ramstein), Devout Sandals. 7 Reals. Same instance as Live: one evening does both.
3. **Dire Maul East then West** (54+ / 56+): Crescent Key, Lorespinner quest, Whipvine Cord, Channeling Rod; West:
   Padre's Trousers 21%, Mindtap Talisman and Amplifying Cloak (Kalendris), the class book hand-in, tier gloves. 10 Reals.
4. **Lower Blackrock Spire** (55+): **Warlord's Command gives Wyrmthalak's Shackles and is the Onyxia chain's first
   step and kills the three gem bosses**, so one run does four jobs. Rosewine Circle, Wolfshear Leggings. 10 Reals.
5. **Scholomance**: 13 Reals (the most), Penelope's Rose and Crown of Caer Darrow quests, Staff of Metanoia, Devout
   Crown, tier boots. Needs someone's Skeleton Key.
6. **Blackrock Depths** (now): Senior Designer's Pantaloons, Mantle of Lost Hope, Herald gloves, Burst of Knowledge,
   Second Wind, Wand of Eternal Light, Shadowforge Key; 11+ Reals from the later bosses.
7. **Upper Blackrock Spire**: Faith Healer's Boots, Devout Mantle and Robe; Onyxia chain; tier helm. 6 Reals.
8. **The Shaper's Terrace, Blackmaw Hold**: Reals (10 and 7), three quests each, tier chest; no healer drops.
9. **Dire Maul North**: tribute for the tier legs and Mindsurge Robe; 3 Reals.

## What this does for his priest (and mage)

- **He needs to earn only two things himself before raid week: the Crescent Key and the Key to the City**, and both
  simply drop on a first run (76% and 92%). The Skeleton Key (15g) and the Seal of Ascension (about five Lower Spire
  runs) open for the whole group from one holder: join groups that have them and keep the 15g.
- **Do Dark Iron Legacy on the next Blackrock Depths run** (he is 53; it opens at 48): free key, no extra time.
- **Take The Scarlet Key out of the bank** before Stratholme Live.
- **Royal Seal of Eldre'Thalas is his best trinket for The Barrow Deeps** (43 on these weights against Serenity Field's
  21 plus a short use), and the book costs about 37-46g on our house or nothing if it drops. With 6g on hand: do not
  buy it now; roll on it in Dire Maul, and price it again after a Mooncloth sale. It gives only 22 in Hyjal Summit.
- **Warlord's Command is the best single quest at 55**: bracers that beat everything else free, plus the Onyxia chain.
- **Reals**: a day of Stratholme both sides + Scholomance + Lower Spire is 38 Reals; Drape of Recovery (75) is two
  days. Take "Show Me the Money!" from Pix Xizzix in Booty Bay at 55 before the first Real boss (C). Sunken Temple (6)
  and the later Blackrock Depths bosses (11+) are reachable now, if a character below 60 can loot Reals (unknown).
- The tier quests cannot be prepared early: each needs its raid token first, then one dungeon run. The legs need a
  tribute run, so know one group that does them.
- Tribute buffs may not work in raids (C): do not plan raid consumable spending around them until checked.
- The mage (19): none of this applies. Master Spelunker is account-wide, so the priest's clears count.

## Corrections

1. `research/priest/notes-2026-12-25-minmax/06-preraid-gear.md` section 3: "Blackrock Spire and Dire Maul wings drop
   them (counts not given); Blackrock Depths 'unconfirmed'". Now: Lower Spire 10, Upper Spire 6, Dire Maul East 5, West
   5, North 3, Blackrock Depths at least 11 from named bosses (Method, updated). Add: cap 165 or 250 is disputed.
2. Same file, trinket table: "Royal Seal ... (b) 22 ... which raids count is an in-game check". The simulator db flags
   The Barrow Deeps and Onyxia's Lair Cavernous: +16 Spirit applies there (T), not in Hyjal. And "book price unknown":
   37.5g lowest on Dec 24 (measured).
3. Same file, ring table: "Band of Mending ... Strat Live, Dathrohan 2.0%". The db lists Balnazzar and the Tier 0.5
   heirloom chest; today's tooltip shows no drop line. Treat the chance as unknown.
4. Same file, staff table: omits **Redemption** (179, the best free staff) and Quel'dorai Channeling Rod (171, level
   53); "Staff of Metanoia ... B (CC)" is now T (db) with Jandice 12.4%. Wrist table omits **Wyrmthalak's Shackles**.
   Back table omits Archivist Cape of Healing, Soulwoven Drape, Amplifying Cloak. Head omits Devout Crown and Crown of
   Caer Darrow. Legs omits Devout Skirt.
5. `/mnt/project-files/analysis/healer-prebis-2026-12-21.md`: "Archivist Cape (random suffix, usually skip)". The "of
   Healing" roll (33 healing, 4 mp5) is the best dungeon cloak; keep that suffix.
6. `research/priest/notes-2026-12-25-minmax/07-raids.md`: "Whether Forever's Upper Spire needs the Seal of Ascension:
   the tier-helm quest lists it as the key". Two Forever-specific guides say the door needs it, one holder per group;
   the item has a Forever tooltip. Still worth one look in game.
7. Same file: "Keys for the tier turn-ins ... Crescent Key (Dire Maul; gloves and legs), Skeleton Key (Scholomance;
   boots), Key to the City (Stratholme; shoulders), Seal of Ascension (helm). Working on the Scholomance and Dire Maul
   keys while leveling 57-60 saves a week later." Should say: the Key to the City is not needed for either side; the
   Crescent Key drops on the first East run; the Skeleton Key and the Seal open for the group from one holder. Only the
   Crescent Key is worth getting himself early.
8. `research/priest/README.md` lines 159-160 and `docs/FOREVER-SYSTEMS.md` row 53: Tier 0.5 "about 220g" is Tavern's
   figure; Method says 600-700g. Show both.
9. `research/priest/notes-2026-12-25/08-raid-prep.md` line 244 lists Dire Maul tribute buffs among raid buffs.
   ConquestCapped says they "do nothing inside a raid". Mark unchecked.
10. `docs/FOREVER-SYSTEMS.md` row 51 "reset cap 5 an hour": Blizzard's words are "each dungeon ... 5 times per hour";
    per character or account, pooling and a daily cap are not stated. Row 32 "Reals from which dungeon level": bosses of
    about level 55+, including Sunken Temple (6) and the later Blackrock Depths bosses.
11. `config/gear.yaml` has none of: Redemption, Wyrmthalak's Shackles, Crown of Caer Darrow, Archivist Cape, Devout
    Skirt, Royal Seal of Alexis (name search only; I did not edit it).

## Still unknown

- Group size caps in Forever for Upper Spire, Stratholme, Scholomance, Dire Maul, Lower Spire (in-game check 1).
- Whether the 5 an hour is per dungeon, per character or per account, and whether a daily cap exists (a blue post).
- Real cap 165 or 250; whether the weekly "In Demand" satchel can hold Reals (Method yes, ConquestCapped no); whether a
  character below 60 loots Reals.
- Whether tribute buffs work in raids; whether the tribute chest drops the Crown Jewels for every quest holder.
- Whether Araj the Summoner and Emberstrife can be done by a priest alone in Forever.
- The chance of the "of Healing" suffix on Archivist Cape, Tearfall Bracers, Emperor's Seal; Band of Mending's source.
- Whether Scarlet Bastion doors in Stratholme still need The Scarlet Key.

## In-game checks

1. Open the Group Finder, pick Upper Blackrock Spire, then Stratholme and Scholomance: report the player count each
   listing shows (5 or 10).
2. At Pix Xizzix in Booty Bay (or in the currency tab once he has one Real), hover Tarnished Undermine Real: report
   the maximum (165 or 250), and whether "Show Me the Money!" is offered at 53.
3. Open the keyring (key icon by the bags): report every key in it.
4. Hover the priest book "Holy Bologna" on the auction house: report whether it shows "Requires Level 54" and any bind line.
5. Search the bank for Power Crystals (red, blue, green, yellow): report the counts.
6. After the next dungeon, press the raid info button on the social panel: report whether any dungeon lockout is listed.

## Sources read

| Source | Date | Grade |
|---|---|---|
| `/tmp/src/wowsims-forever/assets/database/db.json` (zones, npcs, item sources, area types), `proto/common.proto` | clone, build 1.60.1 | T |
| `/mnt/project-files/analysis/priest-minmax/healer_items.csv` | Dec 25 | T (from the db) |
| nether.wowhead.com/forever/tooltip/item and /quest: 12 key items, 77 loot items, about 45 quests | read Dec 25 | T |
| `/tmp/datastore/ledger/inventory.json`, `ledger/runs`, `daily/114/2026-12.csv` | sync Dec 25 | measured |
| worldofwarcraft.blizzard.com/en-us/news/24301455 (new dungeons) | undated, pre-launch | A |
| warcrafttavern.com/forever/news/more-groups-visible-in-lfg-wow-forever-hotfixes-for-november-20/ | Nov 20 | A (copy) |
| warcrafttavern.com/forever/guides/ dungeons, blackmaw-hold(-quests), shapers-terrace(-quests), alcaz-island-prison | undated | B |
| warcrafttavern.com/forever/guides/ blackrock-spire, upper-, lower-, stratholme(-living, -undead), scholomance, dire-maul(-north, -west) | undated; Classic-based by their own note | not Forever evidence |
| method.gg/wow-forever/ how-to-get-the-seal-of-ascension..., tarnished-undermine-reals..., dungeon-tier-sets..., dungeons/shapers-terrace, dungeons/blackmaw-hold, wow-forever-dungeon-xp-explained... | undated (Reals page marked work in progress) | B |
| conquestcapped.com/guides/wow-forever/ wow-forever-attunements (Dec 24), wow-forever-ubrs-key, wow-forever-upper-blackrock-spire-guide, wow-forever-dire-maul-guide, wow-forever-scholomance-guide, wow-forever-stratholme-guide, wow-forever-dungeons-overview, wow-forever-tarnished-undermine-real, wow-forever-shapers-terrace-guide, tier-tokens | Dec 2026 | B / C |
| timesaver.gg/blog/wow-forever-instance-limit-5-per-hour | Nov 21 | C |
