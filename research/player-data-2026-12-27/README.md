# Guesses checked against recorded player data (Dec 27, 2026)

Andrew, Dec 27 1:41 am: "spend the rest of the night working to improve all of our research and fill gaps in our
knowledge base", and at 3:23 am "Keep going". This page takes the figures our notes still guess at and checks each
against what players have recorded: EG Link's output (every live Forever build summed; CC BY 4.0, data from Efficient
Games, https://efficient.games), Polestar's player recordings (`data/route-levels.json`), and his own records on the
data branch (quest turn-ins, Goblin Ledger's dungeon run log). `build.py` rebuilds every number; `drop-rates.csv` is
the whole drop table. Grades as elsewhere: **measured** (recorded data), **estimate** (a model on measured parts).

## The answers

| question | answer | grade |
|---|---|---|
| Do dungeon bosses drop Undermine Reals below level 60? | **Very likely yes.** Every Sunken Temple boss window players recorded held a Real (31 of 31), and every Blackmaw Hold one (49 of 49). The only Sunken Temple quests turned in on those builds were by characters of level 49 to 54, and Blackmaw's by level 57. The data never ties a loot window to the looter's level, so his first Sunken Temple boss is still the proof. Plan on about one Real per boss per day from Sunken Temple on. | measured, indirect |
| Which bosses give Reals, and how many | Our list holds and grows: Sunken Temple 6, Blackmaw Hold 7, BRD 10 seen (Gerstahn and Roccor 0 in 13 windows, as Method's table says), Dire Maul 11 seen, LBRS and UBRS 12, Stratholme 14, Scholomance 13, and **The Shaper's Terrace 10** (our note had 4, from the Dec 15 hotfix). **Last bosses pay more**: Drakkisath 3, Wyrmthalak 3, King Gordok 3, Baron Rivendare 2, Thaurissan 2 a kill. The Undermine Satchel held no Real in 6 opened. | measured |
| Devout and other dungeon drop rates | **Wowhead's rates hold.** On the 12 items of his list with a Wowhead rate and 9 or more recorded kills, players saw 30 drops where Wowhead's rates expect 30.1. Devout Crown 2 in 22 Gandling kills (Wowhead 9.3%), Skirt 3 in 27 (9.4%), Gloves 1 in 9 (18.2%), Robe 2 in 16 (9.9%), Sandals 5 in 28 (16.8%), Mantle 4 in 11 (19.0%). Samples are small (68% ranges in the csv); keep using Wowhead's figures, which come from far more kills. | measured |
| XP per hour in Mount Hyjal | **No recorded source times a zone.** EG Link dates to the day, Polestar's timed recordings are not published. What is recorded: Horde players gain **604k XP in Hyjal** (56.5 to 59.5, 7 players), which confirms the 600k of PR 211. Scaled from his own questing stretches (31-48k an hour at 49-53), with Hyjal quests paying 3,895 XP each against his 4,614 and kills about 13% more at 57: **about 38k an hour (29-46k)**. The 35-45k guess stands, now with its parts measured. Dungeon trips, 57k an hour, still win. | estimate on measured parts |
| XP per hour in Un'Goro | Same: untimed. Horde players gain **293k XP in Un'Goro** following Polestar's guide (52.0 to 53.8, 16 players), about twice the 155k of quest XP alone. Quests pay 4,848 each at 52-56 (33 recorded), mobs sit 1 to 5 levels under him at 54: **about 39k an hour (30-47k)**. | estimate on measured parts |
| Runs per hour: Zul'Farrak, Maraudon, Dire Maul East at 60 | **Not in any recorded data.** EG Link counts runs and pulls but not minutes. His own group clears while leveling: Zul'Farrak 63 and 56 minutes (340 and 282 kills), Maraudon 99. A level-60 farm route is a different run; the 9-20 minute figures stay guide-only (PR 212), and the 5-entries-an-hour cap bounds it. One timed farm hour at 60 settles it. | measured (his clears), farm unknown |
| Deadwood Tribal Beads (Barkskin Burrow) | 8 beads in 21 Deadwood corpses looted (38%, 28-49%): about 21 kills for one Beads for Brerufa hand-in (8 beads) and **about 84 kills (65-115) for the four that reach Neutral** (32 beads; PR 211 had the rate as unknown). Those kills also pay Barkskin rep and XP, so it is a side job on part 3, not a farm. | measured, small sample |

## What changes in the notes

- `research/endgame` and `docs/FOREVER-SYSTEMS.md` say Reals below 60 are unknown. They are very likely paid; his
  first Sunken Temple boss confirms it. If so, bank them from Sunken Temple on (our Dec 26 note estimated about 60 by
  level 60 in that case). This is advice about his gold goals only in the sense that Reals buy gear; nothing in
  settings changes here.
- The Real counts per run go up: a Lower Blackrock Spire run ending at Wyrmthalak pays 3 there, an Upper run 3 at
  Drakkisath, Dire Maul North 3 at Gordok, Stratholme 2 at the Baron, BRD 2 at the Emperor.
- The Shaper's Terrace (bosses 61-62) is a 10-Real dungeon at 60, not 4.
- The note "loot.json has no Undermine Real" (Dec 27 consistency pass) was wrong: the Real is a currency
  (`currencies["3469"]` in a loot window), not an item.
- Hyjal and Un'Goro per hour stay estimates, now with their parts measured; the route's order does not change.

## How to read the data (for the next session)

- `loot.json`: `sources["npc:<id>|group"]` is what the recording player saw in a group corpse (an item another member
  looted first is missing); `rolls["encounter:<id>|threshold:<q>"]` counts every item that went to need/greed, the
  better drop rate in groups. `encounters.json` maps an encounter to its boss ids. Currencies sit in
  `currencies[<id>]` beside `items`.
- Neither EG Link nor Polestar records a looter's or a quester's level on a loot window, or any time finer than a
  day: per-hour figures need his own logs.
- Polestar's `data/route-levels.json` `recorded` block is the only published player measure of a whole zone's XP.
- The Hyjal quest file (`research/priest/notes-2026-12-27-hyjal/hyjal-horde-route.csv`) lands with PR 211;
  `build.py` skips section 3 until it is there, or takes `--hyjal-csv`.
