# Mount Hyjal in the priest's route, 56 to 60 (2026-12-27)

Why: the dungeon-led route for 56 to 60 came out at about 793,000 XP against 795,000 needed (`leveling-xp-rules.md`
section 2), so it had no slack, and Mount Hyjal was only named as the reserve. This page routes Hyjal for him: where
it goes, its quests in order, what they need and pay, and how it compares per hour with the dungeon block. It also
rechecks the prerequisites `route-53-60.md` marked unconfirmed.

Grades as in `leveling-xp-rules.md`: **MEASURED** (his records or players' recordings), **SOURCED** (a Forever
database or tooltip), **ESTIMATE**, **UNKNOWN**. Nothing is taken from Classic.

Sources, both open and read in the container (`notes-2026-12-27-hyjal/build.py` rebuilds every number):
- **Polestar** (`github.com/fitzforge/polestar`, forever-db 2026.12.1, client 1.60.1.71346): its hand-written Forever
  guide `guides/forever/50-60/mount-hyjal.guide` (order, spots, which steps need a group, from players' recordings)
  and its quest tables. Its route levels file says **7 recorded Horde players began the zone at 56.5 and finished it
  at 59.5** (median of each person's median).
- **EG Link output** (`github.com/JIVESCORP/eg-link-output-wowf`, CC BY 4.0, data from Efficient Games), every live
  build to 1.60.1.71619 (Dec 23-26): what players' turn-ins paid (XP, money, reputation), each quest's rewards as the
  server describes them, solo kill XP by character and mob level, and the prerequisites learned from the order
  players did quests in. This source is new to the project and fills several gaps below.

## 1. The answer
- **Hyjal is not a reserve: it is about 600,000 XP, three quarters of 56 to 60 on its own.** Polestar's Horde guide
  turns in 97 quests worth 366,800 base XP, 377,800 with his 3% (**SOURCED**; 95 of the 97 checked against players'
  turn-ins, which paid exactly base x 1.03, **MEASURED**). Recorded Horde players gained 56.5 to 59.5 in the zone, about
  604,000 XP, so kills and extras are about 37% (**MEASURED**, 7 players). His own kill share was 17% to 42% a level.
- **With Hyjal the route has about 285,000 XP of slack**: dungeon block (Sunken Temple, both Blackrock Depths trips,
  Dire Maul East) 476,000 + Hyjal 604,000 = 1,080,000 against 795,000 (**ESTIMATE** on the numbers above). If groups
  are slow, Hyjal plus two dungeon trips (Sunken Temple and the front of Blackrock Depths, 258,000) still reaches 60.
- **Per hour, dungeons win, Hyjal never waits.** His own whole dungeon trips paid 57,000 XP an hour, group forming
  and turn-ins included, against 29,000 for his questing (**MEASURED**, `docs/STATUS.md`, Dec 21, levels 47-50).
  Hyjal should beat his old questing rate: every quest is level 56 to 60 so it pays in full up to 60, the mobs are at
  or above his level (no falloff), and the zone has its own flight paths and inn. About 35,000 to 45,000 an hour
  (**ESTIMATE**; nobody has timed it). So: a dungeon whenever a group forms within about 20 minutes, Hyjal while none
  does, and AFK-heavy evenings in Hyjal, which he can stop at any moment.
- **Nothing is stranded by stopping at 60.** A Hyjal quest handed in at 60 pays no XP but still gives its item, its
  reputation and its money (20 recorded level-60 turn-ins paid the same money as below 60; Forever has no
  XP-to-gold swap at 60, **MEASURED**). The guide's quests carry about 59g of quest money in all (**SOURCED**).

## 2. Where it goes
1. **53 to 56: RestedXP as now** (Un'Goro at 54). Its 55-56 chapter ends in Felwood and Winterspring, next to
   Everlook, which is Hyjal's door.
2. **At 55 in Everlook: Shroud of the Winter Wilds** (92859, Evie Whirlbrew, minimum level 55, **MEASURED** by 11
   players): three Potions of Winterspring Shrouding, 10 minutes each, work mounted. Drink one at the mouth of
   Darkwhisper Gorge (about 59.5, 75). The road is lined with elites of 57 to 58 (and Frostmaul giants of 59 to 60
   in Frostwhisper Gorge); four of six players who rode in unshrouded at 55.5 to 58.4 died (Polestar). Once inside,
   the Summit of Eternity's flight to Everlook means he rides the gorge only once. He already has the Everlook and
   Moonglade flight points (his sync, Dec 27).
3. **56: Hyjal part 1** (Tainted Foothills, Felblood Scar, the Moonglade errand): 37 quests, 131,400 base XP, mobs 55
   to 58. About 215,000 with kills: 56.0 to about 57.1.
4. **About 57: part 2** (Barkskin Burrow, Elderwild, Mourning's Rest, the Cradle): 21 quests, 59,600, mobs 56 to 58.
   About 95,000 with kills.
5. **From 58: part 3** (Shrine of Aviana, Dae'gun, the Summit of Eternity): 39 quests, 175,800, mobs 58 to 60,
   quests 58 to 60. About 290,000 with kills. Polestar puts the Final Death bone pile (Scourge Reanimator 59-60) at
   58 or later.
6. **Dungeons cut in whenever a group forms**, in the order the route page gives, before their quests start to fade:
   Sunken Temple by 56 (it loses 2,000 at 56, 9,000 at 57), Blackrock Depths' front half by 57, its deep half by 58,
   Dire Maul East by 59. Each dungeon trip replaces the same XP of part 3, which is the part he would do at 60
   anyway (section 4). Lower Blackrock Spire and Blackmaw Hold stay last, as now.
7. **Hearthstone**: keep it in Orgrimmar. The dungeon trips leave from there; the way back into Hyjal is the flight
   from Everlook once he has the Summit's flight point.

Hyjal's quest log need: the guide peaks at about 17 of the game's 40 (Polestar). His log held 26 on Dec 27, 15 of them
dungeon quests he keeps.

## 3. What needs a group, or care
From the guide's own notes and its quest data (**SOURCED**; levels as Polestar's NPC table has them):
| Step | What | Do it |
|---|---|---|
| Celastrus the Bitter (91923) | elite 57; Fine Feathered Friend is offered only after it (19 of 19 recorded players) | group, or skip both |
| The Dying Ancients (92959) | Sunderbark, elite 56 | group |
| A Fitting End, then Amalgamated Marrow (96255) | the Awakened Fel Ash Slime (elite 58) rises the moment A Fitting End is handed in | be ready; group for the slime, A Revenge Now Bitter follows |
| Head Scratcher (92446) | elite 60; 8 Horde players handed it in at 57-58 | group; reward Elderwild Construction Hammer (68 healing, 68 damage, 10 Int, 8 Sta, 4 Spi) |
| Drawing Down the Malevolent (96003) | Bethra'zel and Mazzogore, elites 60 until Elaena's eye drains them | solo once drained (recordings) |
| Bait the Beast (93444) | Ghansurok, elite 61 | group at 60; Chimaera Wing Cape |
| Yashiro's Windwalk (96983) | Doomguard Xarkul, elite 61 | group at 60 |
| Ve'han's Fall (92833), then Work Well Done (93848) and Return to Jereman (99670) | inside the Blackthorne elite camp on the Summit | group at 60: Ring of Nature's Cycles and Jereman's Bauble, the two best Hyjal rings for Holy (`quest-rewards-58-60`) |
| The Tree Branch (Alliance only) | 18 recorded deaths were falls off the cliff | n/a for Horde |

## 4. Reputation and the Tailoring patterns
- **Barkskin Burrow** (faction 2747): an Undead starts at **-3,150** (a recorded Scourge turn-in of Balance Through
  Strength, +400, ended at -2,750; **MEASURED**). The guide's quests give **2,425** and the quest kills about 125 more
  (Deadwood Den Guardians, Fel-Tenders and Totemics give 5 each, **MEASURED**), so he leaves at about **-600,
  Unfriendly**. Neutral takes four hand-ins of **Beads for Brerufa** (93925, repeatable, 8 Deadwood Tribal Beads, +150,
  **MEASURED**) or about 120 Deadwood kills. Neutral opens Barkskin Beginnings and nine more quests (about 45,000 XP,
  about 3,000 reputation), among them **Deeproar Down** (95107): Staff of the Deeproar, the best Holy quest weapon in
  the zone by our scores (94 healing, 13 Int, 14 Spi, 13 Sta). Honored (the Mooncloth Reagent Bag pattern) needs about
  6,000 beyond that: a long bead farm, not a leveling job. The beads' drop rate is **UNKNOWN**.
- **Guardians of Hyjal** (2765): the solo guide gives only **150** (Paying Back the Pact). The Summit's group quests
  add 500 more (Ve'han's Fall 200, Work Well Done 150, Return to Jereman 150): **650 in all**, 700 with Challenger of
  the Gods (50) (**SOURCED**, recorded turn-ins). The Conviction, Demonheart and Manaflare patterns need Friendly (3,000) and
  the quest Friendly Advice, so the rest comes from raid kills (`config/raid_ready.yaml`). The route does not earn
  them; it starts the count.
- **Threading a Solution** (95769, Mez'dan in Elderwild, Horde, minimum 54; **SOURCED**): 6 Bolts of Runecloth for
  **Pattern: Runecloth Cuffs** (Tailoring 250, saves the 10g vendor price) and Tattered Sandals (13 Int, 21 healing).
  Not in Polestar's route; pick it up in part 2 with the bolts in bags. Its cooking twin **Now We're Cooking** (97119,
  Ortak Lomgok): 6 Savory Stag Sliders for Recipe: Steaming Stag Steak. Leather for Inclement Weather needs leather
  goods: skip (Skinning is being dropped).
- **Hyjal Postal Satchel**, an 18-slot bag: Mending Communications (93197, Sebelia at the Summit, from 56) to
  Innkeeper Vizzie in Everlook, then Top of the Post (93269) back up.

## 5. Prerequisites rechecked (EG Link, the quests every player seen accepting a quest had done first)
A quest missing from that set is proven **not** to be a prerequisite; one present in it is consistent with being one.
| Quest | Finding | Grade |
|---|---|---|
| Commander Gor'shak (3981), The Last Element (7201) | need Disharmony of Flame (3906) only: players took them without Disharmony of Fire (3907). **Settles the open question.** | MEASURED |
| Warlord's Command (4903) | Blood and Thunder (98325) done by every player seen taking it | MEASURED, consistent |
| Shards of the Felvine (5526) | A Reliquary of Purity (5527) done by all | consistent |
| The Final Tablets (4788) | The Lost Tablets of Mosh'aru (5065) and The God Hakkar done by all | consistent |
| A Taste of Flame, part 2 (4024) | needs 4023, not 4022 | MEASURED |
| Dire Maul East quests (7441, 7489) | do **not** need the Camp Mojache breadcrumb (7492) | MEASURED |
| Urok Doomhowl (4867), The Pack Mistress (4724) | do not need Mother's Milk or Warlord's Command | MEASURED |
| For The Horde! (4974) | Warlord's Command and Eitrigg's Wisdom done by all | consistent |
| Blackmaw's Twin Bears, Reclamation, A Lost Memento; Blood of Morphaz; the Angerforge chain; Deadliest Catch | not in the data yet (fewer than 2 members took them) | UNKNOWN |

## 6. Kill XP, from players' solo records (fills `leveling-xp-rules.md` section 1)
- **Equal level paid 346, 351, 356, 362 and 367 at 55 to 59** (the most common reading, every cell seen 3+ times):
  (5 x level + 45) x 1.08. The 8% is most likely common buffs (his own +3% bag and +5% Well Fed make 1.08); **UNKNOWN**
  which.
- **Below him the drop is one step steeper than our table**: (5 x mob level + 45) x 1.08 x (1 - gap / Z) fits with
  Z = 14 at 45-54 (mean error 1.3-1.6%) and **Z = 15 at 55-59** (1.5%; Z = 16 misses by 2.7%). 27 cells at 55-59.
  So at 56 a mob 3 below pays about 77%, 5 below about 62%. **MEASURED** (players). It matters for Sunken Temple
  (mobs 47-52), not for Hyjal, whose mobs are 55 to 60.
- **Above him: +5% a level**, read at +1 and +2 (368 and 387 at 56). **MEASURED**.

## 7. Winter Veil, on the way (coordinator's note from the news thread, Dec 27)
Every Winter Veil quest is level 60 (**SOURCED**, Polestar quest table), so it pays in full before 60. The event ends
Jan 2 about 7 am Phoenix. At his rates (a minute of dungeon is about 950 XP, a minute of questing about 500):
- **Treats for Great-father Winter** (1,650) and **The Reason for the Season** (650), Orgrimmar: take them on an
  Orgrimmar stop he makes anyway.
- **Metzen the Reindeer** (4,950; Kaymard Copperpinch, Orgrimmar; Metzen in Tanaris or Searing Gorge): fold it into a
  Blackrock Depths trip, which passes through Searing Gorge's side of Blackrock Mountain.
- **The Greench chain** (about 8,300 for 25 to 30 minutes, Alterac): about 17,000 to 20,000 an hour, under his
  questing rate. Skip it unless he wants it for fun.

## 8. Checks only he can make in game
- Does Mez'dan in Elderwild offer Threading a Solution at 54+? (Still on the Tailoring list.)
- His Barkskin Burrow standing on first contact (we expect -3,150, Hostile).
- How long Hyjal's first part takes him: the hour count is the one guess on this page.
- Whether Deadwood Tribal Beads drop often enough to make Neutral worth it (four hand-ins = 32 beads).
