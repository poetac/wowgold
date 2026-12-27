# Raid thin spots, second look (Dec 27, 2026)

Follows `notes-2026-12-25/02-raid-bosses.md`. Scope: the five thin spots it left (Kathris's mind control, Shackle Undead
on a Fragmented Soul, Will of the Forsaken on the Ravus and Darlissa charm, Sonya stack or spread, an Onyxia fire
resistance number) and any boss change after Dec 22. The project document "Raid healing playbook: Holy priest" had its
boss cards rewritten the same night to match the Dec 25 corrections and these findings.

Grades as in the Dec 25 note: **T** = Forever tooltip or spell data, **A** = Blizzard post, **B** = Forever guides
(count given), **C** = one site, **U** = unknown.

## Answers

| Question | Answer | Grade | Source |
|---|---|---|---|
| What is Kathris's mind control? | Most likely **Cause Insanity (1289434)**: aura "Charmed. Attack speed increased by 50%. Movement speed increased by 80%", lasts until cancelled. Effects: Apply Aura Charm, melee speed, run speed. **Dispel type n/a, mechanic n/a.** Matched to Kathris by its id (next to Tortured Mind 1289435) and the same icon, and by the guides' "after 12 s the player is mind-controlled"; no combat log ties them | T for the spell; the link to Kathris is my inference | nether.wowhead.com/forever/tooltip/spell/1289434; www.wowhead.com/forever/spell=1289434 (stored copy Dec 12); simulator `tooltips_extra.json` |
| Can a priest end it? | **Dispel Magic: no** (no dispel type). **Will of the Forsaken: probably not.** WotF's effects are "Immunity - Mechanic (Charmed / Fleeing / Asleep)"; Cause Insanity carries no mechanic. The fix is a mage or druid decursing Tortured Mind (Curse, 5 players, every 65 s, C) within 12 s | T data, my reading of the engine | spell=7744 Spell Details (stored copy Dec 19) |
| Will of the Forsaken on Primal Attraction (Ravus and Darlissa)? | **Probably not.** Primal Attraction (1292375) is "Apply Aura: Mind Control (AoE only?)" plus heal to full, a 50 absorb, -30% run speed and +40% size; mechanic n/a, dispel n/a. Same reasoning as above. A pulled player is freed only at about half health; **Heartbreak kills them about 10 yd short of the boss**; free them in the first 5 s | T data; B (Method Dec 17, Umbral Market Dec 22) | spell=1292375 Spell Details (stored copy Dec 19); umbralmarket.com/forever/guides/barrow-deeps/ravus-and-darlissa |
| Heal a pulled player? | No: they must drop to half health. Top them the moment they are free | B (Umbral Market: "top up whoever comes free") | same |
| Shackle Undead on a Fragmented Soul? | **Still unknown.** The soul (npc 256819) is Undead; Wowhead lists no immunities. Stuns work, slows do not (2 guides). After the -20% and -80% health cuts they die in seconds, so a shackle is a test, not a plan. Shackle Undead is Magic, 30 s (rank 1) / 50 s (rank 3, level 60) | T type; B stuns; U shackle | tooltip spell 9484, 10955; method.gg; umbralmarket kathris page |
| Kathris's Shriek | Tooltip (1269546): 2 s cast, "interrupting any spells being cast for 6 sec" (an interrupt and lockout). Umbral Market calls it a 6 s silence of the raid, about every 21 s, 2,800 Shadow | T vs C | tooltip 1269546 |
| Kathris's Aura of Fear | Only during Soul Tether, within 8 yd, 3 s, 650 Shadow a second (C); no dispel type (T) | T, C | tooltip 1294620 |
| Sonya: stack or spread in the dark phases? | **Stack** at a marker on the outer ring and move along it after each blink: Method, Forever Tactics (~Dec 22), Umbral Market (Dec 22: "both work; stacking is easier to call"), ConquestCapped (Dec 22: most raids stack; spread also works). | B, 4 agree | method.gg sonya-darkhallow; forevertactics.com/barrow-deeps/sonya; umbralmarket sonya page |
| Sonya: tank swap | **Every Shadow Strike** (Method, Forever Tactics, Umbral Market agree; armor debuff 13-14 s) | B, 3 | same |
| Sonya: Avatar timing | About 30 s after the third darkness begins, whatever her health (Umbral Market); "near the start of phase 4" (Method); "about 20%, about 3:15" (ConquestCapped). Berserk 6:30 (C) | B | same |
| Sonya: Shadow Sphere | Tooltip 548-576 Shadow (1292604). Two fan sites report a 25% cut (wowhandbook "Dec 22-23", Umbral Market "Dec 21"). **Not in Blizzard's hotfix list**, whose last entry is Dec 18. Nothing says spheres interrupt casts | T; C x2 | tooltip; wowhandbook.com Dec 23 digest |
| Onyxia fire resistance number | **None from any Forever source.** Warcraft Maps and Coach Carry print healer 45 / tank 75 / others 30, both built on Classic ("nobody has fought her in Forever yet", Dec 7 page). Blizzard asks for fire resistance, no number | U (B pages are Classic-based) | warcraftmaps.com/raids/onyxia/fire-resistance; coachcarry.com blog |
| Free fire resistance for him | Drakefire Amulet +15 (worn; he carries it to enter), Juju Ember +15 for 10 min (BoP), Enchant Cloak - Fire Resistance +12 (trainer, Enchanting 175, 30s; Forever's value, not Classic's 7). Total 42 before a shaman totem | T | tooltips item 16309, 12455; spell 13657; `config/professions/enchanting.yaml` |
| Greater Fire Protection Potion | Absorbs 1,950-3,250 Fire, 2 min, 2 min cooldown | T | tooltip item 13457 |
| Onyxia timings | Bellowing Roar 1.5 s cast, 35 yd, 4 s fear, every 21 s from 40%. Fireball 3 s cast every 3 s, 3,350 Fire, 8 yd splash, 4-10 in a row then ~9 s quiet. Deep Breath 5 s cast, 6,700 Fire. Lava at the start of each fear. From 26 kills and 14 wipes after the last hotfix | C (one site) | umbralmarket.com/forever/guides/onyxias-lair/onyxia |
| Will of the Forsaken on Bellowing Roar | **Yes by data**: the roar is a fear by mechanic (client table, Dec 25 note) and WotF grants immunity to Fleeing | T | as above |
| Powerful Anti-Venom (Khalith) | Cures poisons up to level 65, 1 min cooldown, **needs First Aid 300** | T | tooltip item 19440 |

## Boss changes since Dec 22
- Blizzard's Forever hotfix post (worldofwarcraft.blizzard.com/en-us/news/24315281, read Dec 27) ends at Dec 18. Its
  last raid lines: Sonya's room no longer sticks players in combat, and her Cache of the Wardens is lootable (Dec 18).
- Dec 22 mage tuning (Blizzard forum) touches no boss. Fan digests (MaxDPS, wowhandbook) list hidden changes of Dec
  22-23: the only raid boss item is Sonya's Shadow Sphere -25% in the last darkness (C, not in Blizzard's list).
- 1.60.2 is on the PTR with no raid content found.

## What changes for his priest
- Kathris: nothing of his to remove on the marked players, and nothing he can do once a player is mind-controlled.
  His jobs there are Fear Ward on the tank, staying out of 8 yd during Soul Tether, and not being mid-cast when an
  uninterrupted Shriek lands.
- Ravus and Darlissa: stand near the middle; if pulled anyway, press Will of the Forsaken once to settle the test.
- Onyxia: wear the Drakefire Amulet, eat a Juju Ember if he has one, and put Enchant Cloak - Fire Resistance on a
  cloak (he can cast it if he learned it; trainer, 30s). Save Will of the Forsaken for a roar near a crack.
- Sonya: stack, heal the taunting tank, save Inner Focus and a mana potion for the Avatar.

## In-game checks only he can do
1. Ravus and Darlissa, if pulled: press Will of the Forsaken. Report "freed" or "nothing".
2. Kathris: target a Fragmented Soul and cast Shackle Undead once. Report "shackled" or "immune".
3. Kathris, if a raid member is mind-controlled: read the debuff's name on them (Cause Insanity?).
4. Kathris: when Shriek goes off uninterrupted, was he silenced, or locked out only because he was casting?
5. Onyxia phase 3: press Will of the Forsaken during a roar (expected: freed).
6. His Enchanting book: is Enchant Cloak - Fire Resistance learned?
