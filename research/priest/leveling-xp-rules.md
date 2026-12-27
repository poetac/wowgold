# Forever's leveling XP rules, measured (2026-12-25)

Owner, Dec 25: "xp dropoff for mobs is another example of something you are guessing on. fill ALL GAPS". This page
holds what was measured or sourced for leveling XP, and what is still unknown. Grades: **MEASURED** (his own records
or players' recordings), **SOURCED** (a Forever database, tooltip or named Forever page), **ESTIMATE**, **UNKNOWN**.
Nothing here is taken from Classic. The three notes in `notes-2026-12-25-leveling/` carry the evidence rows.

His own records used: Dungeon Journal's run log on his Mac (3,585 kills with their XP, 29 runs, levels 22 to 51; the
file also holds party members' names, so it is read on the Mac and never copied here), RestedXP's level tracker (the
minute of each level-up, kills and XP by zone and level), and the ledger's XP samples, quest turn-ins and loot rows.
Mob levels and quest data: Polestar's open `forever-db` (github.com/fitzforge/polestar, release 2026.12.1).

## 1. Kill XP by level gap
- **A mob below him pays (5 x mob level + 45) x (1 - gap / Z)**, where gap is his level minus the mob's and Z is 13 at
  40-44, 14 at 45-49, 15 at 50-54, 16 at 55-59. **MEASURED** for the shape, in two brackets:
  Zul'Farrak at 47 (mobs 43, 44, 45, 46 paid 33, 37, 41, 45 before rested: a constant 0.176 to 0.178 of this formula;
  the Classic form, which starts from the player's level, drifts from 0.173 to 0.165) and Maraudon at 51 (mobs 46, 47,
  48 paid 32, 36, 40: 0.175 each; the Classic form drifts 0.160 to 0.167). Polestar's route builder uses the same
  rule for Forever (its issue 30).
- What that means at his levels (share of an equal-level mob's XP, solo):

  | Mob is | at 53-54 (Z 15) | at 55-59 (Z 16) |
  |---|---|---|
  | 1 below | 92% | 92% |
  | 2 below | 84% | 85% |
  | 3 below | 77% | 78% |
  | 4 below | 69% | 71% |
  | 5 below | 61% | 63% |
  | 6 below | 54% | 56% |
  | 8 below | 40% | 43% |

- **Equal level: 5 x level + 45; above him: +5% a level, counted to 4 levels.** **SOURCED** (Polestar). His outdoor
  windows with no rested XP and no turn-in gained 1.12 to 1.35 times this formula's sum over the corpses he looted
  (6 windows; unlooted kills and his 3 to 8% buffs sit in the excess), so the scale is right and not lower. A clean
  solo per-kill reading is still missing: the addon does not log one.
- **Grey (no XP): mob level at or under his level - floor(level / 5) - 1** in the 40s and 50s: 42 at 53, 43 at 55,
  44 at 56, 47 at 59. **SOURCED** (Polestar); his 3 Deadmines kills at 51 paid 0, which fits.
- **Rested doubles a kill exactly** (Maraudon, same mobs: 111 and 124 unrested, 222 and 248 rested). **MEASURED**.
  The pool falls by the kill's whole XP, bonus included, and quest XP does not touch it (28 exact sample pairs, 21
  quest-only pairs with no drain). So a pool of X adds X / 2 XP.
- **Buffs on kills: +3% and +5% both show** (one level-46 mob at 51 paid 32, 33, 34 and 35: nothing, sleeping bag,
  Well Fed, both). **MEASURED**: the sleeping bag's 3% applies to kills as well as quests, and Well Fed is +5%.

- **Dec 27, players' solo records (EG Link, `hyjal.md` section 6)**: equal level paid (5 x level + 45) x 1.08 at 55
  to 59 (346 to 367), and below him Z fits one lower than the table above: **14 at 45-54, 15 at 55-59** (mean error
  1.5%; Z = 16 misses by 2.7%). So at 56, 3 below pays about 77% and 5 below about 62%. **MEASURED** (players).

## 2. Dungeon and group kill XP
- **In a five-player group inside a dungeon each player gets 0.175 of a solo kill for a normal mob and about 0.52
  for an elite** (three times a normal mob), before rested and buffs. **MEASURED** at 47 to 51 (Zul'Farrak twice,
  Maraudon). Earlier runs at 22 to 36 show elites at 0.43 to 0.49; party sizes changed inside some of those runs and
  forever-db's mob levels may be off by one there, so the 0.52 is good to about a tenth.
- How that splits into a group rule and a dungeon rule is **UNKNOWN** from his data (every run had five). One guide
  (Warcraft Tavern) gives 1.4 / 5 = 0.28 for five players; with it, dungeon normals pay 0.625 and elites 1.875 of an
  open-world normal mob. That agrees with the repo's "dungeon kill XP about 60% since Nov 9" line.
- **A higher-level party member does not lower anyone's share: each player's kill XP is figured from his own
  level** (**SOURCED**, Blizzard's Forever beta development notes of Oct 8, 2026: "We've reverted the calculation to
  the Classic Era behavior, where only the individual's level matters"; the same notes fixed a bug that cut XP for
  players grouped with higher-level players). **The exception: when a mob is far below the party's highest member,
  nobody gets XP for it; inside an instance the line is "more than 12 levels"** below him (**SOURCED**, Kaivax,
  "Player-Level Dungeon XP Adjustment", Blizzard forums, Nov 15, 2026, replacing the Nov 13 hotfix's "trivial to anyone
  in the party"). Outside instances Blizzard gives no number; at most it is that member's grey level.
- Two players outside a dungeon split a kill's XP, by level in Classic Era (UNCHECKED in Forever: guide sites only;
  no Forever source changes it). Quest XP is never split (same grade).
- **The dungeon block's kill XP: about 215,000, range 170,000 to 260,000 (ESTIMATE on measured inputs)**, against
  the 265,000 the route page carried. Per clear without rested: Sunken Temple about 29,000 at 56 (its mobs are 6
  below him by then; about 45,000 at 53), Blackrock Depths about 35,000 and 45,000 for the two trips, Blackmaw Hold
  about 35,000, Dire Maul East about 30,000, Lower Blackrock Spire about 41,000. The kill counts are his own (280 to
  340 a clear in Zul'Farrak, 306 in Maraudon); the new dungeons' counts are not known. With the 614,000 of quests the block
  gives about 830,000 at the middle figure and 785,000 at the low one, against 795,000 from 56 to 60. Without the
  Timbermaw-gated Blackmaw quests (section 5) the quests are about 578,000 and the middle figure is 793,000: the block
  about reaches 60 with no slack, so Mount Hyjal (section 6) is the reserve.

## 3. Quest XP
- **Full up to 5 levels over the quest's level, 80% at +6, 60% at +7, 50% from +8 on.** **MEASURED** (55,838 recorded
  turn-ins in Polestar; his own: 60% at 7 under twice, 50% at 10 and 12 under three times).
- **His turn-ins pay base x 1.03** (116 of 118; the mage's 15 pay 1.00). **MEASURED**: the Cozy Sleeping Bag.
- **Dungeon quest XP in forever-db is stale for some quests** (it holds values from before Forever raised them);
  foreverdb.net's player records match the route page. Use the route page's numbers for totals.

## 4. Rested XP, the tent, Well Rested
- **In a city or inn he gains 6.0% of the level per 8 hours** (5% every 6 h 40 min), logged out or standing there
  online. **MEASURED** (12 logouts). Base is 5% per 8 h; **Well Rested adds 4% a rank to the rate and the cap**
  (tooltip, Warcraft Tavern, Polestar's 153 players; his rate stepped from 1.16 to 1.20 on Dec 23). With 5 ranks his
  cap is 1.8 levels (**SOURCED**; the mage sat flat at exactly 1.56 and 1.74 levels, **MEASURED**).
- **Out in the world: a quarter of that** (**SOURCED**, Polestar, 1,294 logouts; one of his own agrees, one does not:
  a logout at Valorwind Lake filled at the full rate, cause unknown).
- **A Camp Tent sets the pool to 5.03% of the level; it does not add 5%.** **MEASURED** (two clean readings from
  different starting pools, three more likely). It does nothing while the pool is already above 5%. The tooltip gives
  one use an hour for the player who sat; his closest two were 4.4 hours apart, so the hour is **SOURCED** only.
  None of his tent readings was inside a dungeon (the earlier note said one was: the pool was full before the run).
- **So a tent is worth up to 2.5% of a level** (4,200 XP at 53, 4,900 at 59), and only when his pool is near empty.
- **The pool carries over a level-up unchanged** (4 level-ups). **MEASURED**.
- **Talented** (his other perk) moves talent points a level earlier per rank; it is not an XP perk. **SOURCED**.

## 5. Dungeon quest prerequisites (note 01)
- **Commander Gor'shak (3981) needs only Disharmony of Flame (3906)**; Disharmony of Fire is a sibling. **MEASURED**
  Dec 27: players accepted it without 3907 (EG Link's recorded prerequisites, `hyjal.md` section 5).
- **The Last Element (7201) also waits on 3906.** **SOURCED**.
- **Warlord's Command (4903) needs Blood and Thunder (98325) handed in.** **MEASURED** (5 recorded players refused).
- **Shards of the Felvine (5526) needs A Reliquary of Purity (5527)**, same NPC, Moonglade. **SOURCED**.
- **Missing from the route page**: The Final Tablets (4788; Blackrock Spire; opens through The Lost Tablets of
  Mosh'aru 5065 after The God Hakkar), a second Blackmaw Pouches (96246), the Camp Mojache breadcrumb (7492).
- **Blackmaw Hold: The Twin Bears and Blackmaw Reclamation need Timbermaw Neutral** (**MEASURED** in recordings); he
  is Hostile (about -3,300 on Dec 25). Blackmaw Reclamation also sits behind a nine-quest chain from The Legashi
  Threat (in his log). A Lost Memento's gate is unknown. So four of the seven Blackmaw quests are known to be open to him today: about
  53,000 XP, not 89,000.
- **Lost Thunderbrew Recipe needs no breadcrumb** (he holds it without one). **MEASURED**.
- Every prerequisite of an old (pre-Forever) quest is a database link with no recording behind it.

## 6. Zone order 53 to 56 (note 02)
- **RestedXP ships a Forever route to 60**: its chapters on his Mac are 53-54 Felwood, 54-55 Un'Goro Crater, 55-56
  Felwood/Winterspring, 56-58 Western and Eastern Plaguelands, 58-60 Winterspring/Silithus. **MEASURED** (his files).
- **That order holds up**: Felwood now (62,800 quest XP open), Un'Goro at 54 (untouched: 35 solo quests, 155,600 XP;
  its mobs are 49 to 54, so by the table above it should not slip past 55), then Felwood's tail and Winterspring's
  quests up to level 56 (94,750). About 333,000 quest XP with his 3% against 407,800 needed; kills cover the rest
  (**ESTIMATE**). Quest XP is **SOURCED** (forever-db, quests on Polestar's Horde route).
- **Mount Hyjal is a questing zone at 56 to 60 in Forever**: 97 Horde quests, 377,800 quest XP, about 600,000 with
  kills (recorded players 56.5 to 59.5). Routed Dec 27 in `hyjal.md`; it gives the route about 285,000 of slack.
  RestedXP has no chapter for it.
- Azshara's leftovers paid him 20,000 XP an hour (**MEASURED**): leave them for the Blackmaw Hold trip.

## 7. Still unknown
- Cannibalize while drinking or eating, and in Shadowform: no Forever source; an in-game test.
- A clean solo XP reading for one kill (the scale in section 1 is bounded, not read).
- The group rule apart from the dungeon rule (the open-world duo split); groups of more than five.
- Mob counts and levels in Blackmaw Hold, Dire Maul East and Shaper's Terrace.
- Why one field logout filled rested XP at the city rate.
