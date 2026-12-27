# Rested XP in Forever, measured from his own samples (Dec 14-25, 2026)

Script: `/home/user/work/out/rested.py` (read only; `python3 rested.py [accrual|drain|jumps|levelups|questratio]`).
Data: 200 XP samples for Edgarr (47 to 53) and 28 for Glas (16 to 19), 142 quest turn-ins, 15 dungeon runs, 1,088
looted corpses, Accountant's minutes online (its hours are Phoenix time). Times below are UTC (Phoenix = UTC-7).
Grades: **MEASURED** (his data), **SOURCED** (a named Forever source), **UNKNOWN**.
Places come from loot zones, quest turn-ins and Accountant's map ids; the ids are named by Classic's numbering
(1454 Orgrimmar, 1456 Thunder Bluff, 1458 Undercity, 1446 Tanaris ...), which matched the loot zones wherever both exist.

Sources used: Polestar `addon/Polestar/Alts/Snapshot.lua` lines 65-77 (rules measured from 10,253 logouts of 735
players, to Dec 7); Wowhead Forever tooltips `nether.wowhead.com/forever/tooltip/spell/1225478` (Well Rested),
`.../item/279978` (Camp Tent), `.../spell/1229451` (Boosted Rest); Blizzard,
`worldofwarcraft.blizzard.com/en-us/news/24301516/gather-around-the-campfire-in-world-of-warcraft-forever`;
Warcraft Tavern, `warcrafttavern.com/forever/guides/legacy/`.

## 1. Accrual while logged out
**Answer.** In a city or inn he gains **6.00% of the level per 8 hours** (0.75% an hour) since Dec 23, and gained
5.80% per 8 h before that. That is the base 5% per 8 h times 1.20 (five ranks of Well Rested) and times 1.16 (four
ranks). So it does differ from "5% per 8 h": for him 5% takes 6 h 40 min. **MEASURED**.

| Period | Logouts of 2 h or more, no XP between | Rate per 8 h | Multiple of 5% |
|---|---|---|---|
| Edgarr Dec 14-23 (TB, Gadgetzan, UC) | 8, from 3.4 h to 24.1 h (102 h in all) | 5.79 to 5.80% | 1.158 to 1.160 |
| Edgarr Dec 23 21:47 on (TB, UC, Azshara hub) | 4, from 3.1 h to 8.0 h | 5.96, 6.00, 6.00, 6.00% | 1.193 to 1.200 |
| Glas Dec 16-24 (UC and one unknown place) | 3: 29.2 h, 11.1 h, 95.9 h | 5.79 to 5.80% | 1.158 to 1.159 |

- The step from 1.16 to 1.20 falls between Dec 23 17:22 and 21:47 UTC; he reached level 51 at about 19:27. His
  synced perks (Dec 25) read Well Rested 5, Talented 2, 7 Legacy points spent, all in Adventure.
- **Well Rested: +4% to the rate and to the cap per rank.** MEASURED (1.16 then 1.20) and SOURCED three ways:
  Wowhead's tooltip at his rank reads "accumulates 20% faster and ... cap is increased by 20%"; Warcraft Tavern gives
  4% per rank, 5 ranks, Adventure tree; Polestar measured steps of 0.04 on 153 players.
- **Glas has the perk too.** Her sync carries no perks table (UNKNOWN from the sync), but her rate is 1.16 and her cap
  moved from 1.56 to 1.74 levels (section 3): one rank until Dec 16, four from Dec 16 22:37. Warcraft Tavern: points
  are earned by the account and spent per character. So she is not a no-perk control.
- **Outside a rest area: two logouts, and they disagree.** Glas, Dec 16 18:59 to 22:17 (3.3 h, place unknown, pool
  below her cap): +84 XP = 1.27% per 8 h = 0.255 of base, which is Polestar's quarter rate with one rank (0.26).
  Edgarr, Dec 22 23:37 to Dec 23 03:41 (4.1 h): his last loot before and first loot after are the same mob at
  Valorwind Lake in the Hinterlands, yet the pool grew at the full 5.80% (+4,356; a quarter rate gives 1,089). A tent
  cannot explain it (the pool was at 11%). **UNKNOWN** why; a test: log out in the field once lying in the Cozy
  Sleeping Bag and once standing, and compare. The quarter rate itself is **SOURCED** (Polestar: 1,294 logouts, median
  0.0125 per 8 h), n = 1 here.
- Corrects `2026-12-25-lost-time.md` ("about 5% of a level per 7 h logged out in a city"): right at four ranks
  (6.9 h), now 6.7 h; and the rate is the same online (section 2).

## 2. Accrual while online
**Answer.** Standing in a city online fills the pool at the same rate as being logged out there: 6.0% per 8 h, about
21 XP a minute at level 53. Outside a rest area it does not move. **MEASURED**.
- In a city, online by Accountant's minutes, no XP gained: Dec 24 04:36-04:58 Thunder Bluff x1.199; Dec 24 05:03-05:53
  Thunder Bluff to Undercity x1.197; Dec 25 03:14-03:36 Orgrimmar, 3 pairs x1.19 to x1.21; Dec 25 22:12-22:36
  Orgrimmar, 2 pairs x1.19. n = 7 pairs, 1.9 hours.
- Not resting: Dec 24 02:38-02:52 at the Deadmines +0 in 14 min; Dec 24 15:22-15:45 +0 in 23 min; Dec 20 16:38-16:44
  +0. Pairs with a flight or a town visit inside read in between (x0.4 to x0.8), as expected.

## 3. The cap
**Answer.** 1.5 levels times (1 + 0.04 x Well Rested rank): **1.80 levels for Edgarr**. Seen held on Glas only.
Edgarr's highest was 0.840 of a level (108,440 of 129,100, Dec 20 05:07), so his own cap was never reached.
- Glas, Dec 16 05:05 to 18:43: 24,960 = exactly 1.560 x 16,000, flat over 13.6 h and 3 samples. **MEASURED**.
- Glas, Dec 18 03:48 to Dec 19 17:54: 27,840 = exactly 1.740 x 16,000, flat over 38 h and 5 samples, two logouts
  inside. **MEASURED**. Accrual visibly stops there.
- 1.56 and 1.74 are 1.5 x 1.04 and 1.5 x 1.16. Polestar: caps held at 1.56 to 1.80 on 18 players. 1.80 for five
  ranks is **SOURCED** (tooltip, Polestar), not seen.
- Two login readings above the cap, trimmed at the next sample with no XP gained: Glas Dec 16 04:58 read 32,744
  (2.046 levels) and 24,960 seven minutes later; Dec 18 03:48 read 27,860, then 27,840. Why the first was so far
  over: **UNKNOWN**.
- Corrects `src/wowgold/xp.py` `REST_CAP = 1.5` ("Classic's rule"): 1.5 is the base; his is 1.80 and the mage's 1.74.

## 4. Drain
**Answer.** The pool falls by **1.000 x the XP gained from kills, bonus included, and by 0 x quest XP**. **MEASURED**.
- 87 sample pairs with rest above zero at both ends and XP gained. In **28 the drop equals the non-quest XP to the
  point** (25 Edgarr, 3 Glas); 13 of those are inside dungeon runs. Least squares over all 87: drop = 0.878 x kill + 0.007 x quest.
- Kill-only pairs (48): sum of drops / sum of XP = 0.941. The shortfall sits in pairs that hold XP which is neither a
  kill nor in the quest ledger (Dec 24 15:03: 2,530 XP gained in Winterspring, drop 0) or a town visit that refilled
  a little. That XP is probably exploration; **UNKNOWN**.
- Quest-only pairs (21): 282,376 quest XP, pool change +2,328 (it rose from town accrual). No drain.
- Cleanest examples. Kills only: Zul'Farrak Dec 20, every pair of both runs: 13,714 = 13,714, 9,136 = 9,136, 15,388,
  13,026, 3,810, then 12,312, 12,022, 10,706, 7,248. Mixed, where the drop is exactly the gain less the turn-ins:
  Dec 21 20:06 (8,906 gained, 4,532 quest, drop 4,374), Dec 25 00:20 (13,180; 9,064; 4,116), Dec 25 15:38 (12,040;
  10,506; 1,534), Dec 25 22:03 (14,557; 9,579; 4,978).
- Confirms note 10 ("drains by the whole XP of a kill"), with 28 exact pairs where it had 17.
- **Not measured: how big the bonus is.** The ledger has no XP per kill, so "+100% while rested" is an assumption
  here, and "a pool pays half its size as bonus" rests on it. XP per looted corpse is too noisy to tell (different
  mobs). The combat log line names the rested bonus per kill; logging it would settle this. **UNKNOWN**.

## 5. Sudden jumps (tents)
**Answer.** Three sampled jumps and two probable ones. A tent **sets the pool to 5.03% of the level; it does not add
5%**. None is shown to be inside a dungeon. The closest two are 4.4 hours apart, so the 1-hour rule was never tested.

| # | When (UTC; Phoenix) | Pool | After, % of level | Where | Since previous |
|---|---|---|---|---|---|
| A | Dec 23 about 05:26 (Dec 22 10:26 pm), not sampled | 334 before logout; 18,522 at login 10.5 h later | accrual gives 11.6k, so +6.9k | Gadgetzan, just before logging out | - |
| B | Dec 24 02:33-02:38 (Dec 23 7:38 pm) | 134 to 7,746, no XP gained | **5.033%** of 153,900 | at the Deadmines | 21 h |
| C | Dec 25 01:21-01:39 (Dec 24 6:39 pm) | 0 to 7,806, kills in the pair | 4.87% left after kills | Jintha'Alor, Hinterlands (open world) | 23.0 h |
| D | Dec 25 05:47-06:06 (Dec 24 11:06 pm) | 384 to 8,072 | **5.032%** of 160,400 | between Undercity and Searing Gorge | 4.4 h |
| E | Dec 25 19:52-21:31 (12:52-2:31 pm), probable | 0 to 9,476 in 100 min online, 757 XP gained | 5.67%; accrual explains at most 2,090 | Felwood, between Jaedenar and Deadwood Village | 15.4 h |

- **Set, not add**: B and D end at 5.033% and 5.032% from different starting pools (134 and 384). Adding 5% would
  give 7,829 and 8,404; B read 7,746 with no XP gained, which adding cannot produce. A fits too: 5.03% at 05:26 plus
  625 minutes at the city rate is 18,560; the login read 18,522. **MEASURED** (2 clean, 2 consistent).
- **SOURCED**: the tent's tooltip (Wowhead, summarised by the fetch tool): raises Rested experience to 5% of a level,
  no effect if it already exceeds that. Blizzard's article words it "increase Rested experience by 5% of a level. No
  effect if Rested experience already exceeds that value." Boosted Rest tooltip: "Recently rested in a Camp Tent,
  unable to benefit again for 1 hour": the hour is on the player who sat, whatever tent it is.
- The extra 0.03% (about 51 XP) over 5.00% both times: **UNKNOWN** (it equals 2.7 minutes of city-rate accrual, so
  sitting at the camp may count as resting).
- **Corrects note 10**: "his own bar jumped inside the Deadmines" is not shown. The pool already read 7,746 at
  02:38:07; the run record starts at 02:38:36. So the tent was at the entrance or just inside; the samples cannot say.
  Whether tents work in dungeons stays on the guides (B grade there).
- Confirms note 10's three jumps and their times; corrects their size ("4.8-5.0%" is the rise; the rule is a pool of
  5.03%) and adds A and E.
- **What follows**: a tent is worth 5.03% of a level less the pool he already has. After 6.7 hours logged out in a
  city his pool is already above 5%, so a tent does nothing until kills take it back under. It is worth the most when
  the pool is empty: 8.4k of pool at 53. If the rested bonus is +100% (section 4, unmeasured) that pays 4.2k XP.

## 6. The pool at a level-up
**Answer.** It is carried over as an amount of XP. It is not re-scaled to the new level and not reset. **MEASURED**.
- Dec 20 06:25, 47 to 48 on quest XP alone: 53,366 before and after (re-scaling would give 55,846).
- Dec 25 00:50, 51 to 52 on kills: 10,318 XP gained across the level-up, pool down 10,318 (16,890 to 6,572).
- Glas Dec 19 18:23, 16 to 17 in a dungeon: 12,400 gained, pool down 12,400 (17,702 to 5,302).
- Dec 22 23:37, 49 to 50: 4,606 gained, pool down 4,472. n = 4 level-ups with a pool; 2 more had none.
- As a share of a level the same pool is therefore a little smaller after the level-up; the cap is in levels.

## 7. Sleeping bag and Well Fed on quest turn-ins
**Answer.** Edgarr's turn-ins pay **base x 1.03 in 116 of 118** (rounded down), 1.00 in the other two; Glas's 15 pay
1.00. No turn-in needs any other multiplier, so no perk or event bonus shows on quest XP. **MEASURED**.
- Method: Forever's quest XP after the level rule is a round number (a multiple of 50 from 1,000 up, of 5 or 10
  below), so the paid figure names the multiplier without a database: 12,978 = 12,600 x 1.03; 2,420 = floor(2,350 x
  1.03). 89 of the 118 fit 1.03 and nothing else in {1.00 ... 1.10}; 27 fit 1.03 and one other value by coincidence
  of rounding (never the same other value throughout); 2 fit only 1.00: Legends of the Tidesages (390, Dec 20 21:36)
  and Betrayed (3,950, Dec 25 05:11), the bag's buff being off.
- Never 1.01 or 1.02 alone: he has all three stacks or none. Tooltip (note 10): 1% per stack, 3 stacks, 2 hours.
- The pool does not matter: by the database reading 41 turn-ins paid 1.03 with over 1,000 in the pool and 7 with none.
  Quest XP gets no rested bonus and does not drain the pool (section 4).
- **forever-db is off by 3% on 12 dungeon quests**: its XP for Gahz'rilla (14,626), Divino-matic Rod (12,978), The
  Scepter of Celebras (11,433) and nine more equals what he was paid, and each is floor(round x 1.03). They were
  recorded with the buff on. Against the database those 12 look like "1.00"; they are 1.03. Any tool that takes base
  XP from forever-db should divide those by 1.03 (test: value / 1.03 is a multiple of 50).
- The level rule (100% to 5 levels over, 80%, 60%, 50%) fits every turn-in that has a database value. Small ones
  round to 5 or 10 (Goblin Sponsorship 370 = floor(360 x 1.03), database 700 x 0.5 = 350).
- **Well Fed (+5% kill XP): UNKNOWN.** Nothing in the sync records buffs or XP per kill. It does not touch quest XP
  (1.05 and 1.08 are never needed). Whether the bag's 3% also applies to kills is likewise unmeasured.
- Confirms note 10 ("92 of 107 turn-ins paid exactly base x 1.03"), now 116 of 118 through Dec 25.

## Talented (asked with the perks)
**SOURCED** only: Warcraft Tavern: talent points start one level earlier per rank (level 9 at one rank, 5 at five),
never more than 51 in all; Polestar `Talents/Talents.lua` says the same in passing. At two ranks that reads as points from
level 8 (our inference from the wording). It has nothing to do with XP, and nothing in his samples can test it.

## Corrections to earlier claims, in one place
| Claim | Verdict |
|---|---|
| xp.py: cap 1.5 levels, "Classic's rule" | Base only. 1.5 x (1 + 0.04 x rank): 1.80 for Edgarr, 1.74 for Glas |
| lost-time: 5% per 7 h logged out in a city | 6.0% per 8 h since Dec 23 (5% per 6.7 h); same rate online in a city |
| note 10: tent = 5% of a level | Sets the pool to 5.03%; worth 5.03% less what he already holds |
| note 10: pool drains by a kill's whole XP | Confirmed, 28 exact pairs; quest XP drains nothing |
| note 10: so a tent is worth 2.5% of a level | Only if the rested bonus is +100%, which his data cannot show |
| note 10: three jumps of +7.6k to 7.8k | Confirmed; two more probable (Dec 23 05:26 Gadgetzan, Dec 25 about 20:30 Felwood) |
| note 10: the bar jumped inside the Deadmines | Not shown: the pool was full 29 s before the run record starts |
| "Glas may lack the perk" | She has it: one rank to Dec 16, four since |
