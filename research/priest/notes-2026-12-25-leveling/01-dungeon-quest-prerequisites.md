# Dungeon quest prerequisites, 53 to 60: checked against Forever data (2026-12-25)

Sources and what the grades mean:
- **MEASURED**: players' recordings (Polestar `forever-db/corrections/quests.json` entries of kind `recording`,
  `data/recorded/seen.json`, `data/codex/recorded.json`) or his own data (`quests.txt`, `ledger/quests/2026-12.jsonl`,
  `ledger/progress`).
- **SOURCED**: a row of `forever-db/data/*.jsonl` (release 2026.12.1, client build 1.60.1.71346) with no recording
  behind it, or one named Forever page (foreverdb.net, read Dec 25).
- **UNKNOWN**: nothing in Forever data.
- "fdb" = Polestar's `forever-db`. "FDBnet" = foreverdb.net. "seen N" = counted recorders who were offered or accepted
  the quest (`seen.json`, 739 counted players, through Dec 14).
- Caveat on every SOURCED prerequisite: fdb's links for old quests come from QuestieDB and the emulator database
  (ForeverTDB rows are `"sniffed": false`); FDBnet labels the same links "QuestieDB; no ForeverDB player has
  confirmed it". Recordings only learn prerequisites for Forever-new quests, so for old quests "no contradiction"
  is not "confirmed".

## 1. Gor'shak verdict
**Both Forever databases say Disharmony of Flame (3906) is the only prerequisite of Commander Gor'shak (3981).
Nothing in Forever data names Disharmony of Fire (3907). Grade: SOURCED, not MEASURED.**

| Evidence | Row |
|---|---|
| fdb `quest_prereq.jsonl` line 1541 | `{"mode":"any","pre":3906,"quest":3981}` (the only row with `quest` 3981) |
| fdb `quest_prereq.jsonl` line 1527 | `{"mode":"any","pre":3906,"quest":3907}`: 3907 is a sibling of 3981, not a step before it |
| fdb `quest_start.jsonl` line 2078 | `{"id":9081,"kind":"npc","quest":3981}`: Galamav the Marksman, Kargath (Badlands map 6,48) |
| ForeverTDB extract (`rust/tests/fixtures/.../forever-tdb/extract.json`) | 3981: `"prev": 3906, "next": 3982`; 3907: `"prev": 3906`; 7201: `"prev": 3906` (unsniffed) |
| Polestar `data/dungeon-runs.json`, Blackrock Depths Horde `leftOut` | "3906 Disharmony of Flame ... 3907, 3981 and 7201 come after it" |
| FDBnet `/quest/3981` | "Complete first: Disharmony of Flame (3906)"; source QuestieDB, unconfirmed; XP 9,734 seen by 11 players |
| `seen.json` | 3906 seen 70; 3907 seen 45; 3981 seen 41; 7201 seen 42; 3982 (Gor'shak inside) seen 33 |
| `data/recorded/quests.json` | no `pre` / `notPre` entry for 3981 or 3907: recordings neither confirm nor contradict |
| fdb `corrections/quests.json` | no correction touches 3981's prerequisites |

Reading of the counts (inference, not proof): 3907, 3981 and 7201 were offered to almost the same number of
recorders (45, 41, 42), which fits three quests opening together when 3906 is handed in. If 3981 needed 3907 done
(a boss deep inside), 41 of the 45 people offered 3907 would have had to finish it.
The two sources that said 3907 are not Forever sources I could find; Wowhead's Forever page for 3981 has an empty
"Requires" box and only 2005-2007 comments (not evidence).
**His state**: 3906 is in his log, 0/1 Overmaster Pyron. The cheap test is his own hand-in: after turning 3906 in
at Thunderheart, Galamav (a few steps away) either shows 3981 or not. That one visit makes it MEASURED.

## 2. Per dungeon
Columns: min / quest level from fdb `quest.jsonl`; XP fdb vs the route document (doc). "=" means equal. Status from
`quests.txt` (log of Dec 25 22:42 UTC, 724 done ids).

### Sunken Temple (recorded entry level: 25th percentile 52.2, 90th 54.6, 27 people; MEASURED)
| Id | Title | Min/lvl | XP fdb / doc | Prerequisite chain and where it starts | His status | Grade |
|---|---|---|---|---|---|---|
| 1445 | The Temple of Atal'Hakkar | 38/50 | 10,600 = | 1424 Pool of Tears (Fel'zerul, Stonard; 4,450) -> 1429 The Atal'ai Exile (Fel'zerul; ends at the Atal'ai Exile, Hinterlands 34,75; 3,750) -> 1444 Return to Fel'Zerul (3,750) -> 1445 | none of the four taken | SOURCED |
| 3446 | Into the Depths | 46/51 | 9,836 / 9,550 | 3444 The Stone Circle (Marvon Rivetseeker, Tanaris 53,46) | in log, ready; 3444 done | XP MEASURED (3 recorders got 9,836 = 9,550 x 1.03) |
| 3447 | Secret of the Circle | 46/51 | 12,257 / 11,900 | 3444 | in log, ready | XP MEASURED (3 recorders, 12,257) |
| 4146 | Zapper Fuel | 47/52 | 9,200 = | 4145 Larion and Muigin (Larion, Un'Goro 46,9; 5,100) -> 4147 Marvon's Workshop (Larion; ends Liv Rizzlefix, Ratchet; 2,550) -> 4146 (Liv; ends at Larion) | none taken | SOURCED |
| 1446 | Jammal'an the Prophet | 38/53 | 12,750 = | none in fdb; starts at the Atal'ai Exile, Hinterlands | not taken | SOURCED |
| 3528 | The God Hakkar | 40/53 | 15,400 = | 3520 -> 3527 -> 4787 The Ancient Egg (Yeh'kinya, Tanaris 67,22) | in log; 4787, 3527, 3520 done | SOURCED |
| 3373 | The Essence of Eranikus | 48/55 | 5,613 / 5,450 | none; starts from the item Essence of Eranikus (10454); ends at the Essence Font | not taken | XP MEASURED (3 recorders, 5,613) |
| 8257 | Blood of Morphaz (priest) | 50/52 | 12,400 = | 8254 Cenarion Aid -> 8255 -> 8256 (Ogtinc, Azshara 42,43); ends at Greta Mosshoof (Felwood 51,82) | in log; 8254, 8255, 8256 done | SOURCED |

- 3446, 3447, 3373: fdb holds the amount recorders were paid, which already includes the 3%; the doc's values are the
  base. No real difference.
- Blood of Morphaz rewards: fdb `quest_reward` has the three items as `choice`; `data/codex/recorded.json` rewards
  for 8257 has one recorder who was given all three as fixed items (`items: [19990, 20082, 20006], choices: []`,
  1 voter, not trusted). MEASURED by one player: all three. Still thin.
- At 56 the Stonard chain is old: 1424 is level 43 and 1429 / 1444 level 44 (12 under him), 1445 level 50.

### Blackrock Depths (recorded entry level: 25th percentile 54.65, 90th 56.87, 10 people; MEASURED)
| Id | Title | Min/lvl | XP fdb / doc | Prerequisite chain and where it starts | His status | Grade |
|---|---|---|---|---|---|---|
| 3906 | Disharmony of Flame | 48/52 | 5,100 = | none; Thunderheart, Kargath | in log, 0/1 | SOURCED |
| 3907 | Disharmony of Fire | 48/56 | 13,500 = | 3906 | not offered yet | SOURCED |
| 3981 | Commander Gor'shak | 48/52 | 9,450 = | 3906 (section 1); Galamav, Kargath; ends at Gor'shak inside | not offered yet | SOURCED; XP MEASURED (FDBnet, 11 players, 9,734 with the 3%) |
| 3982, 4001 | What Is Going On? | 48/54 | 10,100, 12,600 = | 3981 -> 3982 -> 4001 (ends at Thrall) | no | SOURCED |
| 4002 | The Eastern Kingdom | 48/54 | 550 = | 4001; Thrall | no | SOURCED |
| 4003 | The Royal Rescue | 48/59 | 16,100 = | 4002; ends at Princess Moira inside | no | SOURCED |
| 4004 | The Princess Saved? | 48/60 | **9,950 / 19,900** | 4003; starts at Moira inside, ends at Thrall | no | doc is right: FDBnet 20,497 seen at 58 by 1 player (= 19,900 x 1.03); fdb has the old value |
| 7201 | The Last Element | 48/54 | 10,100 = | **3906** (fdb line `{"mode":"any","pre":3906,"quest":7201}`; the doc lists no prerequisite); Vivian Lagrave, Kargath | not offered yet | SOURCED |
| 4081 | KILL ON SIGHT: Dark Iron Dwarves | 48/52 | 9,950 = | none; WANTED poster, Kargath; ends at Warlord Goretooth | in log, 0/30 | SOURCED |
| 4082 | KILL ON SIGHT: High Ranking... | 50/54 | 10,650 = | 4081 handed in; second poster | no | SOURCED (seen 33 vs 73 for 4081) |
| 4134 | Lost Thunderbrew Recipe | 50/55 | 11,300 = | breadcrumb 4133 Vivian Lagrave (Apothecary Zinge, Undercity; 550 XP), not required | in log without 4133 | MEASURED (his log shows the breadcrumb is optional) |
| 4061, 4062, 4063 | The Rise of the Machines | 52/54, 52/54, 52/58 | 5,450, 1,350, 12,400 = | 4061 (Theodora, Kargath) -> 4062 (Theodora; ends Lotwil Veriatus, Badlands 26,45) -> 4063 (Lotwil) | none taken | SOURCED |
| 4122 | Grark Lorkrub | 52/58 | 6,200 = | 4082; Lexlort, Kargath; ends at Grark (Burning Steppes 40,34) | no | SOURCED |
| 4121 | Precarious Predicament | 52/58 | 7,750 = | 4122; starts at Grark, ends at Lexlort | no | SOURCED (seen 12) |
| 4132 | Operation: Death to Angerforge | 52/58 | **7,750 / 15,050** | 4121; Warlord Goretooth | no | FDBnet 15,500 seen at 55 by 1 player; base is 15,050 only if that player had the 3% (unknown); fdb has the old value |
| 3801, 3802 | Dark Iron Legacy | 48/52 | 500, 9,450 = | 3801 -> 3802; Franclorn Forgewright (Burning Steppes map 29,29 = Blackrock Mountain) | no | SOURCED |
| 4123 | The Heart of the Mountain | 50/55 | 10,450 = | none; Maxwort Uberglint, Flame Crest | in log | SOURCED |
| 4136 | Ribbly Screwspigot | 48/53 | 5,550 = | breadcrumb 4324 (Yorba, Tanaris) | in log; 4324 done | SOURCED |
| 4023 | A Taste of Flame | 52/54 | 5,450 = | none; Cyrus Therepentous (Burning Steppes 95,32); needs 1 Black Dragonflight Molt | no | SOURCED |
| 4024 | A Taste of Flame | 52/58 | 11,450 = | any one of 4023 or 4022. 4022 sits behind the Searing Gorge chain 3441 -> 3442 -> 3443 -> 3452 -> 3453 -> 3454 -> 3462 -> 3463 -> 3481; he has done only 3441, so 4023 is his way in | no | SOURCED |
| 97197 | Fragment of the Firelands (new) | 46/55 | 14,800 = | none; Alaana Stormwalker, Thunder Bluff | in log | SOURCED (seen 55) |
| 4201 | The Love Potion | 50/54 | 10,900 = | none; Mistress Nagmara inside | no | SOURCED (seen 84) |

### Blackmaw Hold (recorded entry level: 25th percentile 55.15, 90th 58.28, 4 people; MEASURED)
| Id | Title | Min/lvl | XP fdb / doc | Prerequisite chain and where it starts | His status | Grade |
|---|---|---|---|---|---|---|
| 92343 | Get to the Roots of It | 45/55 | 11,300 = | any of 92345 (Alliance) / 92346 Beneath Nordrassil (Jediga, Azshara); Nara Wildmane, Thunder Bluff | in log; 92346 done | SOURCED |
| 97198 | Blackmaw Magic | 52/59 | 16,100 = | none; Muln Earthfury, Thunder Bluff | not taken | SOURCED (seen 48) |
| 92069 | Claws That Rend, Tusks that Gore | none in fdb / 58 | 12,400 = | none; Ogtinc, Azshara | in log | SOURCED; min level 45 is the doc's only |
| 97327 | Blackmaw Pouches | 55/60 | 13,200 = | none; Ekkal, Azshara 42,39 | not taken (he is 53) | SOURCED (seen 77) |
| 92066 | The Twin Bears | 47/55 | none / 11,300 | none, but **Neutral with Timbermaw Hold** (`data/codex/repgates.json`: offered to 7 recorders, all Neutral or better; a Hostile reporter was refused); Lorekeeper Nok, Ursolan (Azshara 41,20) | not taken; **he is Hostile** (ledger rep line Dec 25: -3,490; sheet -3,125) | gate MEASURED; XP not in fdb |
| 92070 | A Lost Memento | 47/55 | none / 11,300 | starts from the item Feathered Charm Necklace (249698); ends at Unele, Ursolan | not taken | SOURCED; whether Unele also needs Neutral is UNKNOWN |
| 92065 | Blackmaw Reclamation | 47/60 | none / 13,200 | Neutral with Timbermaw, and the whole Ursolan chain: 86746 The Legashi Threat (Ekkal) -> 86752 Report to Rageroar (needs Neutral) -> 86791 -> 86777 and 86792 (both, Korsa) -> 86797 -> 86798 -> 87346 Chieftain Bloodmaw (Gorn One Eye, Felwood 65,3) -> 86814 Blackmaw Counter-Offensive -> 92065 (Gatekeeper Rageroar) | 86746 in log 0/15; nothing after it | MEASURED (each link is a `recording` correction, 1 to 2 recorders; #4883, #5737) |

### Dire Maul (1 recorder entered; no entry level)
| Id | Title | Min/lvl | XP fdb / doc | Prerequisite chain and where it starts | His status | Grade |
|---|---|---|---|---|---|---|
| 7441 | Pusillin and the Elder Azj'Tordin | 54/58 | **7,750 / 20,750** | none; Azj'Tordin, Feralas 77,37 | no | doc is right: FDBnet 20,750 seen by 7 players, confirmed (21,372 at 55 = with the 3%) |
| 7489 | Lethtendris's Web | 54/57 | 20,200 = | breadcrumb 7492 Camp Mojache (1,500 XP; heralds in Undercity, Orgrimmar, Thunder Bluff), optional; Talo Thornhoof, Camp Mojache | no | SOURCED |
| 5526 | Shards of the Felvine | 56/60 | **8,300 / 22,200** | **5527 A Reliquary of Purity** (56/60, 6,600 in fdb; Rabine Saturna, Moonglade 52,45): not in the doc | no | SOURCED; XP unchecked by me (fdb value looks like the old one) |

### Lower Blackrock Spire (Blackrock Spire recorded entry level: 25th percentile 55.67, 6 people; MEASURED)
| Id | Title | Min/lvl | XP fdb / doc | Prerequisite chain and where it starts | His status | Grade |
|---|---|---|---|---|---|---|
| 98325 | Blood and Thunder (new) | 55/60 | 650 = | none; Warlord Goretooth, Kargath | no | SOURCED; min level 55 seen by 1 recorder |
| 4903 | Warlord's Command | 55/60 | 15,350 = | **98325** (correction, kind `recording`: 5 people at 55-57 refused it until Blood and Thunder was handed in; all 4 who took it took it after) | no | MEASURED |
| 4981 | Operative Bijou | 55/59 | 11,850 = | none; Lexlort, Kargath; ends at Bijou inside | no | SOURCED |
| 4982 | Bijou's Belongings | 55/59 | **6,400 / 11,850** | 4981; Bijou inside | no | doc is right: FDBnet 12,206 seen by 2 players (= 11,850 x 1.03) |
| 4983 | Bijou's Reconnaissance Report | 55/59 | **6,400 / 11,850** | 4982; ends at Lexlort | no | SOURCED; XP unchecked by me |
| 4724 | The Pack Mistress | 55/59 | 11,850 = | none; Galamav, Kargath | no | SOURCED |
| 4729, 4862 | Kibler's Exotic Pets, En-Ay-Es-Tee-Why | 55/59 | 12,500 each = | none; Kibler, Flame Crest | no | SOURCED |
| 4866 | Mother's Milk | 55/60 | 18,900 = | none; Ragged John, Flame Crest; the line "Milked" ticks only when he returns poisoned (8 recorders) | no | MEASURED (objective) |
| 4867 | Urok Doomhowl | 55/60 | 18,900 = | none; Warosh inside | no | SOURCED |
| 4941 | Eitrigg's Wisdom | 55/60 | 6,600 = | 4903; Goretooth; ends at Thrall | no | SOURCED |
| 4974 | For The Horde! | 55/60 | **9,950 / 26,600** | 4941; Thrall. fdb type code 62, not the 81 the other dungeon quests carry (same code as The Darkstone Tablet and Egg Freezing) | no | FDBnet 26,600 seen at 59 by 1 player |

### Shaper's Terrace (in the doc's table, not in this block)
95928 (Mayena Earthseeker, Thunder Bluff), 97049 (Chemist Fuely, Undercity), 95926 (Master Apothecary Faranell,
Undercity): 55/60, no prerequisite rows, **no XP in fdb**; the doc's 17,650 each is FDBnet's. SOURCED for givers.

## 3. Quests the document misses
For his block (Horde, priest, takes them at 53 to 60). All from fdb rows; "area" = `quest.zone_area` of the dungeon.
| Id | Title | Min/lvl | XP fdb | Start | Prerequisites | Why it matters | Grade |
|---|---|---|---|---|---|---|---|
| 5527 | A Reliquary of Purity | 56/60 | 6,600 | Rabine Saturna, Moonglade | none | required before 5526 Shards of the Felvine | SOURCED (seen 59) |
| 4788 | The Final Tablets | 40/58 | 7,750 | Prospector Ironboot, Tanaris 67,24 | 5065 The Lost Tablets of Mosh'aru (40/58, 7,750, same NPC) <- **3528 The God Hakkar** (in his log) | area Blackrock Spire: Fifth and Sixth Mosh'aru Tablets. Opens when the Sunken Temple quest is handed in | SOURCED (seen 28; 5065 seen 66) |
| 96246 | Blackmaw Pouches (second) | 55/60 | none | Ekkal, Azshara | 97327 | 5 more Blackmaw Pouches handed in at one talk, never enters the log (EG Link, build 71427) | SOURCED (seen 39) |
| 7492 | Camp Mojache | 54/57 | 1,500 | heralds in Undercity, Orgrimmar, Thunder Bluff | none | breadcrumb to 7489; 1,500 XP if taken before 7489 | SOURCED (seen 56) |
| 4083 | The Spectral Chalice | 40/55 | 550 | Spectral Chalice, object inside Blackrock Depths | none | inside pick-up; no recorder was offered it | SOURCED, unseen |
| 4295 | Rocknot's Ale | 42/1 | none | Private Rocknot, inside | none | repeatable, inside | SOURCED, unseen |
| 82062 | Ever After (new) | 48/56 | none | no start row; ends at Rugged Traveler (Burning Steppes map 36,19) | none | area Blackrock Depths; Forever-new; 10 recorders saw it | start, XP and objective UNKNOWN |
| 4742, 4743 | Seal of Ascension | 57/60 | 8,300, 9,950 | Scarshield Infiltrator, inside Blackrock Spire | 4742 -> 4743 | area Blackrock Spire; gemstones from the spire (seen 33) | SOURCED |
| 4768 | The Darkstone Tablet | 57/60 | 8,300 | Vivian Lagrave, Kargath | breadcrumb 4769 (Apothecary Zinge, Undercity, 650) | area Blackrock Spire, type code 62 | SOURCED (seen 44) |
| 4734, 4735 | Egg Freezing, Egg Collection | 57/60 | 8,300, 9,950 | Tinkee Steamboil, Flame Crest | 4810 (and breadcrumb 4907) -> 4734 -> 4735 | area Blackrock Spire, type code 62 | SOURCED |
| 5160 | The Matron Protectorate | 57/60 | 6,600 | Awbee, inside | none | area Blackrock Spire (seen 15) | SOURCED |
| 6569, 6602 | Oculus Illusions; Blood of the Black Dragon Champion | 55/60 | 6,600, 9,950 | Myranda the Hag; Rexxar | 6568; 6601 | area Blackrock Spire, type code 62 (a longer chain) | SOURCED |
| 7504 | Holy Bologna: What the Light Won't Tell You | 54/60 | 6,600 | item 18362 (a book) | none | priest-only (`classes` 16), area Dire Maul; ends at Lorekeeper Javon inside | SOURCED, unseen |
| 7481, 7461, 7877, 5518, 5525, 7703, 1193 | other Dire Maul area quests | 54-57/60 | 8,300; 9,950; 650; 6,600; 6,600; 8,300; none | Sage Korolusk (Camp Mojache); inside NPCs | 7877 after 7461 | fdb does not say which wing; not shown to be East | SOURCED |
| 84158 | An Earnest Proposition (new, priest) | 58/60 | 6,600 | Mokvar (no spawn row) | none | priest-only; wants Devout Bracers; 2 recorders | SOURCED, thin |
| 96075, 96088 | In Demand (Pix Xizzix weekly) | 60/60 | none | Pix Xizzix, Booty Bay | level 60 (MEASURED: refused at 59) | items from Wyrmthalak, Drakkisath, Thaurissan; Shade of Eranikus, Blackmaw Hold, Shaper's Terrace | after 60 only |

Not for him (checked and dropped): 3380 The Sunken Temple (done), 4133 (breadcrumb he skipped), class quests of other
classes in the Sunken Temple (8413, 8418, 8422, 8425), 7761 Blackhand's Command (Polestar #6148: its dropper does
not spawn), Thorium Brotherhood hand-ins (6642-6646, 7604: level 60).

## 4. Findings that change the route document
1. **7201 The Last Element needs 3906 handed in** (fdb): three Kargath quests wait on Overmaster Pyron, not two.
2. **5526 needs 5527** from the same NPC in Moonglade first; **4903 needs 98325** (measured by recordings).
3. **4788 The Final Tablets** continues his God Hakkar quest into Blackrock Spire (via 5065); the doc has neither.
4. **Timbermaw**: The Twin Bears and Blackmaw Reclamation need Neutral; he is Hostile (about 3,100 to 3,500 short
   of Neutral). Blackmaw Reclamation also needs nine outdoor quests first. Three of the doc's seven Blackmaw quests
   are therefore not available to him today.
5. **Polestar's fdb XP is stale for some dungeon quests**: Forever raised dungeon quest XP (corrections note for
   3446: "the merged data had 4,900, the Classic value"). Where fdb is far below the doc (4004, 4132, 7441, 5526,
   4982, 4983, 4974), FDBnet's seen values back the doc in the five I read. Do not use fdb XP alone for totals.
6. **The doc's 4132 value depends on the 3% question**: FDBnet shows 15,500 from one player; the doc wrote 15,050.
7. **XP for old quests, measured from his own turn-ins** (`ledger/quests/2026-12.jsonl` against fdb, 122 turn-ins):
   113 paid 1.00 to 1.03 times fdb. Quests 7 levels under him paid 0.62 (4449 at 52: 2,420 of 3,900; 95327 at 47:
   1,957 of 3,150); quests 10 and 12 under paid 0.50 to 0.53 (1183: 370 of 700; 1186: 144 of 290; 1106: 695 of
   1,350). With the 3% taken out: 60% at 7 under, about 50% at 10 and at 12 under. No sample at 6, 8 or 9 under.

## 5. What stays unknown
- Gor'shak: no Forever recording of Galamav's window. Settled by his own hand-in of 3906 (section 1).
- Every SOURCED prerequisite of an old quest (the Stonard chain, 4082 after 4081, 4122 after 4082, 4132 after 4121,
  4024's either-or, 5526 after 5527, the Bijou chain, 4941 and 4974): QuestieDB or emulator links that no Forever
  recording has confirmed or contradicted.
- XP of 5526, 4983, 92066, 92070, 92065 and the three Shaper's Terrace quests: not in fdb or stale there; the doc's
  numbers are FDBnet's and I did not re-read those pages. Polestar's `dungeon-runs.json` says of Blackmaw Hold "its
  quests give no experience", which conflicts with fdb's own 11,300 to 16,100 rows for four of them: unresolved.
- Minimum level of 92069 (absent in fdb); whether A Lost Memento (92070) needs Timbermaw Neutral; where the
  Feathered Charm Necklace drops.
- 82062 Ever After: giver, objective, XP. 92067 Feeding Time!: an empty row with the Blackmaw Hold area.
- Whether 4133 and 7492 (breadcrumbs) can still be taken once the quest they lead to is in the log or done.
- Which Dire Maul quests belong to the East wing: fdb has one area for all wings and no spawn rows for any dungeon
  map (its `spawn` table holds maps 0, 1, 30, 489, 529 and 2991 only), so "inside which dungeon" rests on
  `zone_area` and Polestar's `data/codex/journal-quests.json`, not on spawn points.
- What type code 62 means on Forever for 4974, 4768, 4734 (it differs from the dungeon code 81); not looked up.
- Blood of Morphaz's three rewards: one recorder only.
- His exact Timbermaw number: two readings on Dec 25 (-3,490 in the progress line, -3,125 on the sheet).
