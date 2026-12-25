# 04 - Shadow solo leveling 53-60: the math (min-max pass, 2026-12-25)

Agent 04. Character: Edgarr, Undead Priest 53 (17,836 / 167,100), Shadow for questing. Builds on
`../notes-2026-12-25/02-shadow-guides.md` and `09-leveling.md`; does not repeat them.
Grades: **T** Forever tooltip read today, **A** Blizzard post, **B** Forever guide (unchecked), **C** comment or one site,
**OWN** his synced records (`/tmp/mm/WowGold.json`, Dec 25 07:35 UTC), **A?** my assumption (no Forever source).
Model: `model/shadow_model.py` (no dependencies; `python3 shadow_model.py`, about 90 s). Its full output is at the end.

**Read this first.**
1. The shared fetch budget ran out twice. 14 pages were read: 12 spell tooltips, Doublezug's priest leveling guide
   (Mobalytics, updated Dec 17), Timesaver's dungeon-or-questing article. Not read: see "Could not check".
2. **Mob health and mob damage are not from a Forever source.** No Forever table was found, so the model uses
   Classic-era values (level 53 non-elite: 3,090 health) and says so. His Spirit, Intellect, mana, health and spell
   damage are not in the sync either: they are estimates. Every conclusion below was rerun with those inputs moved
   (section 7 of the output); the ranking of rotations did not change, the XP per hour figures did.
3. The model counts **kill XP only**. In his own log kills are 28-30% of his XP at levels 50-52 (level 52: 31,092 from
   kills, 78,576 from quests; OWN), so a gain of x% in the tables is about x/3 % of a whole session.

## 1. Spell data, levels 52-60 (Wowhead Forever tooltips, `https://nether.wowhead.com/forever/tooltip/spell/<id>`)

Tooltips show the caster-level-60 view; hidden fields (`ppl52:...`) show most spells grow a few points per level after
they are learned, so his in-game numbers at 53 can be 1-3% lower. Mana in Shadowform = half for Shadow spells (T, README).

| Spell (id) | Learned | Mana (in Shadowform) | Cast | Cooldown | Effect | Coefficient (B, Icy Veins) | Grade |
|---|---|---|---|---|---|---|---|
| Mind Blast r8 (10946) | 52 | 310 (155) | 1.5 s | 8 s; a hidden field gives 5.5 s with the Improved Mind Blast talent (15273; rank needed unread) | 406-428 Shadow, high threat, 30 yd | 42.9% | T |
| Mind Blast r9 (10947) | 58 | 350 (175) | 1.5 s | 8 s | 485-511 | 42.9% | T (copy Nov 18) |
| Shadow Word: Pain r7 (10893) | 50 | 385 (192) | instant | none | 582 over 18 s (97 per 3 s) | 120% | T |
| Shadow Word: Pain r8 (10894) | 58 | 470 (235) | instant | none | 762 over 18 s (127 per 3 s) | 120% | T (copy Nov 24) |
| Mind Flay r5 (17314) | 52 | 165 (82) | 3 s channel | none | 294 over 3 s (98 a second), 50% slow, **20 yd** | 50% | T |
| Mind Flay r6 (18807) | 60 | not read | | | | | - |
| Devouring Plague r5 (19279) | 52 | 810 (405; **202 with Devouring Contagion**) | instant | 24 s (README, T; the stored tooltip copy of Oct 8 still says 1 min) | 656 over 24 s (82 per 3 s), heals him for the damage | 80% | T, stale copy |
| Shadow Word: Death r3 (1309635) | 48 | 250 (125) | instant | 18 s | 402-426; if the target lives he takes 30% of his max health | 42.9% | T |
| Shadow Word: Death r4 (1309636) | 56 | 340 (170) | instant | 18 s | 447-474; same backlash | 42.9% | T (copy Nov 28) |
| Power Word: Shield r8 (10899) | 48 | **355 (not a Shadow spell: full price)** | instant | 4 s; 15 s Weakened Soul | absorbs 700, no pushback while it holds | 10% (B) | T |
| Power Word: Shield r9 (10900) | 54 | **425** | instant | 4 s | absorbs 769 in the Nov 28 copy; 821 after the Dec 11 +7% (README) | 10% (B) | T, stale copy |
| Holy Fire r6 (15266) | 48 | 200 | **3.5 s** | none | 133-166 Holy + 50 over 10 s | 75% + 25% (B) | T (copy Oct 8) |
| Spirit Tap (15270) | talent | - | - | - | "X% chance" (by rank) on killing a target that gives XP, **or a target under his Vampiric Embrace dying**: +100% Spirit 15 s and 50% of regeneration continues while casting | - | T (copy Nov 28) |
| Vampiric Embrace (15286) | talent | not read | instant | | he is healed for 20% of his Shadow damage on the target (README) | - | T (README) |
| Cannibalize (20577) | racial | none | 10 s channel | 2 min | 7% health and 7% mana every 2 s; humanoid or undead corpse | - | T (note 09) |
| Dark Sacrifice r5 (1277328) | 60 (r4 at 50) | health | | 10 min | r5: 1,640 health over 15 s for 1,640 + Spirit mana (README). **Rank 4 numbers not read** | - | T for r5 only |

Not read (budget or site error): Darkness (15310, site error), Spirit Tap rank 5 (15338, site error), Improved Shadow
Word: Pain (15317), Twin Disciplines, Touch of Weakness r5 (19265), Renew r8/r9, Inner Fire r5 (the README ladder gives
1,170 armor at 50), Psychic Scream, Smite, Mind Flay r6, Vampiric Embrace's mana cost. **Unknown in Forever until read.**
Nothing "new to Shadow" was found beyond what the README lists (Shadow Word: Death, Improved Mind Flay, Dark
Inspiration, Devouring Contagion, Early Demise, Twin Disciplines).

**What the table says before any model** (at 160 spell damage, Shadowform, Darkness taken as +10%):

| Cast | Damage | Mana | Damage per mana | Damage per second of casting | Above the wand (60 dps) |
|---|---|---|---|---|---|
| Mind Blast r8 | 654 | 155 | 4.2 | 436 | +376 |
| Shadow Word: Pain r7 (full 18 s) | 1,042 | 192 | 5.4 | 695 per global cooldown | +635 |
| Devouring Plague r5 (full 24 s, Contagion) | 1,056 + the same as healing | 202 | 5.2 | 704 per global cooldown | +644 |
| Mind Flay r5 (Improved 2/2) | 630 | 82 | **7.6** | 210 | +150 |
| Shadow Word: Death r3 | 650 | 125 | 5.2 | 433 per global cooldown | +373 |
| Holy Fire r6 | 368 | 200 | 1.8 | 105 | +45 |
| Power Word: Shield r8 | 700 absorbed | **355** | - | - | - |
| Wand (Glowstar Rod 50.0 x 1.25 Wand Specialization, B) | 60 a second | 0 | - | - | 0 |

- **Mind Flay is his cheapest damage** (7.6 per mana) and still 3.5 times the wand. Doublezug says the same thing
  another way: "Mind Flay x2 is better than Mind Blast" (B, Mobalytics, Dec 17).
- **The Shield is his most expensive button in Shadowform**: 355 mana, more than Mind Blast + Shadow Word: Pain (347).
- **Holy Fire is not an opener for him**: 1.8 damage per mana and 3.5 s for 368 damage; Mind Blast does 654 in 1.5 s
  for 155. Doublezug lists it only for the levels before Shadowform and calls it optional (B). Whether a Holy damage
  spell can be cast in Shadowform at all in Forever is unread.
- **Regeneration** (formula B: 12.5 + Spirit/4 per 2 s): at 215 Spirit, 33 mana a second outside the five-second rule,
  0 inside it without Meditation. Under Spirit Tap: 60 a second outside, 30 a second while casting. A whole Tap spent
  walking to the next mob is **900 mana**, more than a full rotation without Shield costs (about 830).

## 2. The kill model and what it finds

Inputs: the table above; mob 3,090 health at 53 (A?), hitting him for 36 dps after 1,770 armor and Shadowform (A?);
his numbers 160 spell damage, 215 Spirit, 4,400 mana, 3,300 health (A?: not synced); kill XP 45 + 5 x mob level,
+5% per level above, minus 1/15 per level below (Classic's formula, B; his three Burning Steppes kills at 53 averaged
290, which fits a level 52 mob, OWN); Well Fed +5%. Two paces: **"his pace" = 30 s of looting and walking per kill**,
which reproduces the 53.5 s median between loots in his log at level 52 (102 gaps; OWN), and a **"dense camp" = 12 s**.

| Rotation (level 53 against a level 53 mob) | His pace: fight s / kills per h / kill XP per h | Dense camp: kills per h / kill XP per h | Sitting |
|---|---|---|---|
| (b) Heavy wand: Shadow Word: Pain, Vampiric Embrace, wand | 37.7 / 47.5 / 15,453 | 62.3 / 20,265 | 11-14% |
| (b) Heavy wand: Shield, Shadow Word: Pain, wand | 37.7 / 50.5 / 16,424 | 67.5 / 21,957 | 5-7% |
| (a) Shield, Mind Blast, Pain, wand | 28.3 / 60.9 / 19,816 | 87.5 / 28,484 | 1-2% |
| (a) Shield, Mind Blast, Pain, 1 Mind Flay, wand (what the README taught) | 21.8 / 69.4 / 22,604 | 106.4 / 34,626 | 0 |
| (a) Shield, Mind Blast, Pain, 2 Mind Flay, wand | 17.1 / 76.4 / 24,855 | 123.5 / 40,204 | 0 |
| (a) Shield, Mind Blast, Pain, then Mind Flay (Mind Blast when ready) to the end | 14.1 / 81.6 / 26,557 | 126.9 / 41,293 | 0 |
| (c) Shield, Mind Blast, Pain, Devouring Plague, Flay to the end | 13.2 / 83.4 / 27,152 | 124.9 / 40,670 | 0 |
| **(c) No Shield: Mind Blast, Pain, Devouring Plague, Flay to the end** | **12.8 / 84.1 / 27,380** | **144.3 / 46,969** | 0 |
| No Shield: Mind Blast, Pain, Vampiric Embrace, Flay to the end | 14.4 / 81.1 / 26,410 | 136.5 / 44,439 | 0 |
| (d) Holy Fire, Shield, Mind Blast, Pain, Flay to the end | 16.2 / 77.9 / 25,360 | 117.5 / 38,233 | 0 |
| (d) Holy Fire, Pain, Vampiric Embrace, wand | 35.0 / 50.4 / 16,398 | 67.3 / 21,919 | 9-12% |
| Shadow Word: Death in the opener too (990 health each pull) | 13.3 / 73.6 / 23,951 | 116.3 / 37,869 | 12-18% |
| (e) 2 mobs: Shield, Pain on the second, Mind Blast + Pain + Plague on the first, Flay to the end | 11.8 per mob / 86.2 / 28,066 | 145.6 / 47,383 | 0 |
| (e) 3 mobs, same idea | 11.9 per mob / 86.0 / 27,997 | 150.9 / 49,122 | 0 |
| (e) 2-3 mobs, DoTs and wand only | 67.6 / 22,006 (2); deaths (3) | 102.1 / 33,243 (2); deaths (3) | up to 16% |

**Findings (model; each needs the in-game check in the last section).**
1. **Mana is not his limit; time is.** With Spirit Tap, the walk to the next mob pays for the whole rotation. In the
   model no cast-heavy rotation ever sits down, at either pace, even with a mana pool of 3,500 or Spirit 180. So the
   guides' "finish with the wand to save mana" costs him kills: casting to the end is **+21% kill XP per hour over
   the one-Flay rotation at his pace** (27,380 against 22,604) and +36% in a dense camp.
   If Spirit regeneration is half the guide formula (the formula is B), dense-camp casting drops from 46,969 to 40,086
   and still beats every wand-heavy line; at his pace nothing changes (26,673).
2. **Wand-heavy play is the slowest**: 15-16k against 27k at his pace. Without a Shield it also sits to eat 11-14% of
   the time, because the fight lasts 38 s.
3. **Devouring Plague belongs in every pull** now that it costs 202 mana on a 24 s cooldown: it replaces the Shield's
   job (it heals him for up to 1,056) and adds damage. In a dense camp "no Shield, Plague" beats "Shield, no Plague"
   by 14% (46,969 against 41,293) because the Shield's 355 mana is 4 Mind Flays. At his pace the Shield is nearly
   free (26,557 with, 26,410 without), so **cast the Shield whenever he had to walk; drop it first when pulls are
   back to back**. Caveat: the no-Shield lines assume a Mind Flay loses a third and Mind Blast 1 s to pushback (A?).
4. **Vampiric Embrace on every mob is a small loss** when Plague is up (a global cooldown for healing he does not
   need): 26,529 against 27,380. Use it when the Plague is on cooldown or the mob hits hard.
5. **Shadow Word: Death only as the killing blow**: +2.5% at his pace, +5.3% dense (it saves the last seconds of
   wanding and the global cooldown overlaps the walk). Safe threshold at his gear: target at or under about **570
   health (18% of a 3,090 mob)**, the lowest non-crit hit. In the opener it costs 990 health a pull and loses 12-19%.
6. **Multi-mob pulls with Devouring Contagion are worth +2.5% at his pace and 1-5% dense**, in the model, and only
   when he keeps casting. Their real gain is shared walking, which the model does not credit. DoT-and-wand on three
   mobs kills him in the model. Two at a time, Shield up, is the cap.
7. **Mob level (he is 53)**, best rotation, kill XP per hour, Shadow Word: Death finisher on:

   | Mob level | 50 | 51 | 52 | 53 | 54 | 55 |
   |---|---|---|---|---|---|---|
   | XP per kill (Well Fed) | 248 | 273 | 299 | 326 | 347 | 370 |
   | His pace | 22,064 | 23,998 | 25,997 | 28,057 | 29,779 | 31,296 |
   | Dense camp | 40,032 | 43,319 | 46,334 | 49,470 | 51,512 | 52,040 |

   Each level of mob above him is +5 to 6%; each level below is -7 to 8%. The rotation does not change with mob level:
   more health just means more Mind Flays. Miss chance at +2 is 6% less Shadow Focus (B), so +1 and +2 mobs are fine;
   beyond +2 the resist table (B) turns against him.
8. **By his level**, same gear (output section 5): kill XP per hour is flat from 53 to 59 (28.1k to 29.6k at his
   pace), because mob health and XP per kill rise together. The level-58 ranks (Mind Blast 9, Shadow Word: Pain 8;
   5g 40s, B price) add 2.9% at his pace, 3.6% dense. Shadow Word: Death r4 (56; 2g 60s) adds 0.5% or less.

**Check against his log (OWN).** 15-minute XP samples at level 52: median 20,376 XP per hour, mean 23,587 (16
samples, quests included); at 50 and above 48 samples, mean 24,632. The model's 22-27k kill XP per hour at his pace is
for time spent killing, so his real mix (28% kills) means he fights about a third of the time he plays.

## 3. What each thing is worth

Kill XP per hour gained, base "no Shield, Mind Blast, Pain, Plague, Flay to the end" (output section 6). Cost per hour
from the README's Dec 25 prices. "Per silver" uses his pace.

| Thing | His pace | Dense camp | Cost | Kill XP per silver |
|---|---|---|---|---|
| Rested | +100% | +100% | free | log out in an inn; he has 72 rested XP now (OWN) |
| **Well Fed, any cooked food** | **+1,304 (+4.8%)** | +2,237 | 4s an hour (Yellowtail 1s, 15 min; he holds 35) | **about 330** |
| 2 s less walking or looting per kill | +1,342 (+4.9%) | +2,971 (+6.3%) | free | route and mob density |
| Mobs one level higher | +1,554 (+5.7%) | +1,996 | free | - |
| Shadow Word: Death as the killing blow | +676 (+2.5%) | +2,501 (+5.3%) | free (rank 3 is trained at 48) | - |
| +22 spell damage (Spotted Yellowtail's stat) | +138 (0.5%) | +475 | in the 4s above | 35 |
| +28 (Lobster Stew) instead of +22 | +33 more | +51 more | +16s an hour | 2 |
| +16 Lesser Wizard Oil | +93 (0.3%) | +363 (0.8%) | 4.4s an hour, or his own craft | 21 |
| +24 Wizard Oil | +151 | +490 | 22s an hour | 7 |
| +15 Lesser Arcane Elixir | +85 (0.3%) | +344 (0.7%) | 6s an hour | 14 |
| +20 Arcane Elixir | +125 | +427 | 29s an hour | 4 |
| +35 Greater Arcane Elixir | +209 | +645 | 82s an hour | 2.5 |
| +40 Shadow, Elixir of Shadow Power | +223 (0.8%) | +706 (1.5%) | 45s an hour | 5 |
| Whole kit (oil 16, Lesser Arcane, Shadow Power, food 22) | +503 (1.8%) | +1,749 (3.7%) | about 60s an hour | 8 |
| +100 spell damage (the slope) | +544 (2.0%) | +1,870 (4.0%) | - | - |
| +25 Spirit | 0 | +195 (0.4%) | - | - |
| +25 Intellect (Elixir of Greater Intellect) | +24 | +52 | 26s an hour | 1 |
| +1% spell crit | +50 | +213 | - | - |
| +450 armor (Elixir of Greater Defense) | 0 | 0 | 7s an hour | 0 (it is safety, not speed) |
| Meditation 3/3 | 0 | +195 | talent points | - |
| Torch of Austen, 56.8 dps wand | **+14 (0.05%)** | +52 | 3.4g | see below |
| Satyr's Touch, 58.4 dps | +18 | +41 | 3.7g | - |
| Umbral Crystal (+12 Shadow net) | +75 (0.3%) | +339 | 3g | - |
| Earthenweave Leggings (+13 damage; +34 healing for Holy) | +79 (0.3%) | +339 | 3.0g | - |
| Felcloth Pants (+26 Shadow) | +155 (0.6%) | +504 | 6-8g | - |
| Grove Subjugator's Blade (+30, 1% crit, -10 Spirit) | +218 (0.8%) | +613 | 6.5-14g | - |

- **Spell damage is worth little while leveling**: 100 spell damage is 2% at his pace, because 30 of his 43 s per
  kill are walking and looting. A wand upgrade is worth nothing if he casts to the end (the wand fires for a second or
  two), and 2.6-5.7% only if he keeps wanding most of the fight (a1/a0 rows: +588 to +1,127 at his pace).
- **What a gear buy returns over the rest of the leveling.** He needs about 1,299,000 XP to 60 (curve B; his level 53
  bar of 167,100 matches, OWN). At 28-30% from kills that is about 380,000 kill XP, or 14-17 hours of killing. A +0.3%
  item returns about 1,200 XP in total: three minutes of play for 3g. **No gear purchase under 6g pays for itself in
  leveling speed.** Buy gear for the level-60 healing set instead (the README's Holy list).
- **The three purchases under 6g that raise XP per hour most, in order:**
  1. **Nothing to buy: stay Well Fed every minute he is killing** (+4.8%; Spotted Yellowtail, which he cooks and holds
     35 of; the 7 Lobster Stews are not worth rebuying). This is worth more than 240 spell damage.
  2. **Lesser Arcane Elixir, 20 for about 1g 20s** (+0.3% at his pace, +0.7% dense; 14 kill XP per silver), and
     **Lesser Wizard Oil from his own Enchanting** (+0.3 / 0.8%; 21 per silver). The best paid items there are.
  3. **Earthenweave Leggings, 3.0g**, only because the same piece is +34 healing for his dungeon set (README) and
     +0.3% for Shadow. As a Shadow buy alone it does not pay.
  The 7 Elixirs of Shadow Power he already holds: drink them for dense camps or rested sessions (+1.5%), do not rebuy
  (5 kill XP per silver). Do not buy a wand, the Umbral Crystal or Felcloth Pants for leveling.
- **Training** (prices B, note 09): Power Word: Shield r9 at 54 serves both specs. Mind Blast r9 and Shadow Word: Pain
  r8 at 58 (5g 40s) return about 3,500 kill XP over levels 58-59 (2.9% of about 120,000): eight minutes. Skip them if
  he heals at 60. Shadow Word: Death r4 at 56: skip (0.5%).

## 4. Forever-specific tricks for an Undead Shadow priest

| Trick | What the numbers say | Grade |
|---|---|---|
| Cast to the end; the wand is for the last second | +21% kill XP per hour over one Flay then wand; mana holds because Spirit Tap pays 900 mana per walk | model on T and B inputs; test 1 |
| Spirit Tap chaining | In a dense camp Tap is up nearly all the time (15 s of a 25 s cycle is the walk plus the next opener): 30 mana a second while casting, 60 between pulls. Pull the next mob before Tap ends rather than drinking | T tooltip, B formula |
| Spirit Tap from a Vampiric Embrace target | A mob dying under his Vampiric Embrace gives Tap even when someone else kills it: in a group or beside another player, put Embrace on what is about to die | T |
| Cannibalize | 35% health and mana per use, 2 min cooldown: 1,540 mana + 1,155 health at his pool, about 13 mana a second averaged. In the model it adds nothing at base (he never runs dry) and +5% in a dense camp if regeneration is half the formula; it rescues every bad pull. Use it on cooldown after a kill on a humanoid or undead corpse when under about 60% | T (note 09); model |
| Dark Sacrifice | Rank 5: 1,640 health for 1,640 + Spirit mana, 10 min. If "+ Spirit" reads his Spirit at cast, casting it under Spirit Tap adds about 215 mana: test. Follow it with Cannibalize or a Plague | T (r5), rank 4 unread |
| Devouring Plague before the first target dies | With Contagion it jumps to 2 enemies within 10 yd and costs 202. Tag the second mob with Shadow Word: Pain, put a fresh Plague on the first, kill it (Doublezug, Timesaver; B). Model: +2.5% | T mechanic, B play |
| Shadow Word: Death under about 570 health | +2.5 to 5.3%; Early Demise adds 30% crit under 20% (README, T). No backlash on a miss (A, note 07). Doublezug links the addon "Does It Die" (curseforge.com/wow/addons/does-it-die) | T, B |
| Mind Flay inside 20 yd, never clipped | Range 20 yd (T): step in after Mind Blast at 30. Improved Mind Flay's last tick is the biggest (A: +18/25% per later tick) | T, A |
| Wand needs half a second standing still | one guide (wow.gg); it matters less once he stops wanding | B |
| Fear juggling | No Forever source gives numbers; four guides say Psychic Scream only in emergencies. Not modelled | B |
| Mob choice | Humanoid or undead for Cannibalize; at his level +1 or +2 (+5-6% per level); low-health casters (10% less health: +1.8% his pace, +3.5% dense). His current spot fits: Dreadmaul ogres, Burning Steppes (OWN) | T, model |
| AoE | Holy Nova appears in no Forever leveling guide read (Doublezug: not mentioned) and Holy spells are outside Shadowform. Devouring Contagion is the only priest multi-target tool with a source. Holy Nova AoE leveling: **unknown in Forever** | B |
| Stat order while leveling | Doublezug: Spirit > spell power > Intellect (B). Icy Veins: spell power first (B). Model: at his pace neither moves kills (+25 Spirit 0%, +25 damage 0.5%); in a dense camp spell power leads | model |
| Doublezug's talent order (Mobalytics, Dec 17) | Spirit Tap 5, Improved Pain 2, Shadow Focus 3, Mind Flay, Improved Flay 2, Focus 5, Embrace, Weaving 3, Inspiration, Silence, Contagion 2, Inspiration, Darkness 5, Shadowform at 40, Twilight Focus 3 (41-43), Wand Specialization 2 (44-45), Twin Disciplines 5 (46-50), Mental Strength 3 (51-53), **Meditation 3 (54-56)**, Inner Focus 57, Mental Agility 3 (58-60). The page's text and table disagree in places | B |

## 5. Dungeons as Holy instead?

- **No Forever source gives XP per hour for dungeons at 50-60.** Timesaver's article (updated Nov 15): "no one has
  published post-buff XP-per-hour numbers yet"; its figures are one player's Deadmines measurements (trash about 45% of
  Classic after the Nov 8 +50%, its own arithmetic). C.
- **His own runs (OWN), kill XP per hour inside the instance, rested bonus removed where the log shows it:**
  Zul'Farrak at 47-48: 52,203 and 45,539 with rested (about 30,500 and 22,800 without); Maraudon at 50: 19,453 (about
  16,800 without rested); Alcaz Prison at 51: 23,289, plus 30,333 quest XP in the same 29 minutes (a first run with
  quests: about 86,000 an hour); The Drowned City 22,188 and 23,810; Krol'dok 13,238. Group forming and travel are
  not in those figures.
- So a repeat run is 17-30k kill XP per hour in the instance; solo killing in the model is 22-27k at his pace before
  quest XP, and his measured sessions average 24.6k all in. **Repeat dungeon runs are not faster than questing; a first
  run with every quest is three times faster.** The older notes' 23-26k and 29k hold. Run each of Blackrock Depths,
  Sunken Temple, Blackmaw Hold (55), Dire Maul East and Shaper's Terrace (58) once with all quests, as Holy.

## Corrections to the README

1. **"Wand to finish" (README section 6, Shadow questing) costs him about a fifth of his kill speed.** With Spirit Tap
   the walk between mobs regenerates more than a rotation costs. Cast Mind Flay (Mind Blast when ready) until the mob
   is nearly dead; wand only the last second or finish with Shadow Word: Death. Model result on B inputs: confirm with
   test 1 before it becomes the README's line.
2. **"Devouring Plague on a tough mob"**: on every mob when it is off cooldown (202 mana with Contagion, heals him).
3. **Power Word: Shield is full price in Shadowform**: r8 355, r9 425 mana (T). It is the first cast to drop when
   pulls are back to back, not a free opener.
4. **Torch of Austen / Satyr's Touch (README section 4)**: "+14% wand damage" is right and worth about 0.05% kill XP
   per hour once he casts to the end. Take them off the leveling buy list.
5. **Shadow Word: Death ranks**: r3 at 48 (250 mana, 402-426), r4 at 56 (340 mana, 447-474) (T). The safe finishing
   threshold at his gear is about 570 health.
6. **Holy Fire r6**: 200 mana, 3.5 s, 133-166 + 50 (T, Oct 8 copy). Never an opener after Shadowform.
7. **Mind Flay's range is 20 yd** (T); Mind Blast drops to a 5.5 s cooldown with Improved Mind Blast (T, hidden field; rank needed unread).
8. **Spirit Tap's tooltip says "X% chance"** by rank (T): 5/5 is presumably 100%, unread (the rank-5 page errored).
9. **Stat order**: Doublezug (Dec 17) puts Spirit first for leveling; the README lists only Icy Veins' order. Neither
   matters much at his pace by the model.
10. Lobster Stew over Spotted Yellowtail is worth 33 kill XP per hour for 16s an hour: the README's verdict stands.

## Open in-game checks (what only his client can settle)

1. **Ten kills each way on the same mobs**: (A) Shield, Mind Blast, Pain, one Flay, wand; (B) Mind Blast, Pain,
   Plague, Flay to the end, Shadow Word: Death under 18%. Note start and end mana and the clock. This settles finding 1.
2. Character sheet in Shadowform: Shadow spell damage, Spirit, Intellect, mana, health, spell crit. Put them in
   `ASSUME` and rerun (the model guesses 160 / 215 / 220 / 4,400 / 3,300 / 5%).
3. Target a level 53 mob: its health number, and what it hits him for with Inner Fire up (model: 3,090 and about 36
   a second after armor).
4. Mana per 2 s tick with Spirit Tap up, standing still, then while casting (formula: (12.5 + Spirit/2) per tick, half
   while casting).
5. Mind Flay without a Shield while being hit: does the channel lose ticks?
6. Tooltips: Darkness, Improved Shadow Word: Pain, Twin Disciplines, Vampiric Embrace (mana), Dark Sacrifice rank 4,
   Touch of Weakness; and his own talent list (it does not sync).
7. Dark Sacrifice under Spirit Tap: is the mana 215 higher?
8. Can Holy Fire or Holy Nova be cast in Shadowform? Does Cannibalize work in Shadowform (README check 6)?
9. Shadow Word: Death that kills: confirm no backlash; note the damage range at his gear.

## Recommendations for Edgarr (by value per hour or per silver)

1. Stop wanding. Mind Blast, Shadow Word: Pain, Devouring Plague, then Mind Flay until the mob is nearly dead, Mind
   Blast again when it is ready. Model: +21% kills per hour at his pace. Free. Run check 1 first.
2. Shield when he had to walk to the mob or it hits hard; skip it when the next mob is already in range.
3. Shadow Word: Death as the last hit only, under about 18% health: +2.5 to 5%. Free.
4. Stay Well Fed with Spotted Yellowtail at all times: +4.8%, about 4s an hour, already in his bags.
5. Pick mobs one or two levels above him and close together: +5-6% per level, +5% per 2 s of walking saved.
6. Humanoid or undead mobs: Cannibalize on cooldown, Dark Sacrifice every 10 minutes just before it.
7. Two-mob pulls with Pain on the second and Plague on the first, Shield up; never three with a wand.
8. Buy 20 Lesser Arcane Elixirs (about 1g 20s) and make Lesser Wizard Oil; use the Shadow Power elixirs he has on
   dense or rested sessions. Buy no Shadow gear and no wand for leveling; put gold into the Holy set and training.
9. At 58 skip Mind Blast r9 and Shadow Word: Pain r8 (5g 40s for about eight minutes saved) if he will heal at 60.
10. Dungeons: once each with every quest, as Holy; no repeat runs for XP.

## Could not check (budget ran out; open these next)

| Page | Would settle |
|---|---|
| `nether.wowhead.com/forever/tooltip/spell/15310`, `/15338` (both returned a site error), `/15317`, `/15286`, `/1277328`, `/19265`, `/18807` | Darkness, Spirit Tap 5/5, Improved Shadow Word: Pain, Vampiric Embrace cost, Dark Sacrifice, Touch of Weakness, Mind Flay r6 |
| A Forever NPC page for any level 52-58 quest mob (Wowhead Forever) | mob health and damage: the model's weakest input |
| https://mobalytics.gg/wow-forever/profile/kargoz/classes/1-60-shadow-priest-leveling-guide-wands-talents-rotation-tips-and-tricks | a second leveling rotation and wand list |
| https://mobalytics.gg/wow-forever/bis-lists/shadow-priest ; https://www.youtube.com/@doublezug | Doublezug's build sheets: the leveling guide links a BiS list and a talent calculator, no spreadsheet was found on the page |
| https://www.method.gg/wow-forever/wow-forever-dungeon-xp-explained-and-all-dungeons-by-level | dungeon XP by level |

## Model output (`python3 model/shadow_model.py`, 2026-12-25)

Columns: fight = seconds from first cast to death; cycle = seconds per kill with looting, walking and rests; mana =
spent per kill; rest% = share of time sitting; kills/h includes rests; no-rest = kills per hour if rests took no time.

```
Shadow kill model.  Kill XP only (Well Fed +5% in, rested out unless stated).  fight = seconds from first
cast to death; cycle = seconds per kill with looting, walking and rests; mana = spent per kill; rest% =
share of time sitting to drink or eat; kills/h includes rests, no-rest = kills/h if rests took no time.
Inputs and their grades: see the docstring.  Mob health varies +-15% from pull to pull.

Level 53: mana pool 4400, spell power 160, Spirit 215, wand 62.5 dps after talent
Damage and mana per cast in Shadowform at that spell power (expected, with crit and miss):
  Mind Blast r8                             654 dmg    155 mana   4.22 dmg/mana     436 dmg per cast-second     376 over the wand
  SW:Pain r7 (18 s)                        1042 dmg    192 mana   5.41 dmg/mana     695 dmg per cast-second     635 over the wand
  Mind Flay r5 (3 s, improved)              630 dmg     82 mana   7.63 dmg/mana     210 dmg per cast-second     150 over the wand
  Devouring Plague r5 (24 s, Contagion)    1056 dmg    202 mana   5.21 dmg/mana     704 dmg per cast-second     644 over the wand
  SW:Death r3                               650 dmg    125 mana   5.20 dmg/mana     433 dmg per cast-second     373 over the wand
  Holy Fire r6                              368 dmg    200 mana   1.84 dmg/mana     105 dmg per cast-second      45 over the wand
  Wand (Glowstar Rod, Wand Spec)           60.0 dps, free
  PW:Shield r8                              700 absorbed for 355 mana (not a Shadow spell: full price)
Regeneration: 33.1 mana/s outside the five-second rule; with Spirit Tap 60.0/s outside and 30.0/s while casting; a full 15 s Tap outside the rule = 900 mana
Mob at level 53: 3090 health (assumed), hits him for 36 dps after armor and Shadowform (assumed); kill XP 310

### 1. Rotations, level 53 vs level 53 mob, his pace (30 s between kills), no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   59.1   702   1.4%   60.9    61.8   19816
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   51.8   785   0.0%   69.4    69.4   22604
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   47.1   868   0.0%   76.4    76.4   24855
a9  Shield, MB, SWP, Flay/MB to the end                 14.1   44.1   995   0.0%   81.6    81.6   26557
a9v Shield, MB, SWP, VE, Flay/MB to the end             14.3   44.3  1061   0.0%   81.3    81.3   26460
n0  no Shield: MB, SWP, VE, wand                        28.3   63.3   362   7.9%   56.9    61.8   18522
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   53.6   445   3.9%   67.2    69.9   21872
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   49.2   528   1.3%   73.2    74.2   23821
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.4   44.4   723   0.0%   81.1    81.1   26410
b1  heavy wand: SWP, VE, wand                           37.7   75.8   208  10.8%   47.5    53.2   15453
b2  heavy wand: Shield, SWP, wand                       37.7   71.3   548   5.2%   50.5    53.2   16424
b3  heavy wand: Shield, MB, wand                        44.2   79.4   510   6.4%   45.4    48.5   14766
c1  Shield, MB, SWP, DP, Flay/MB to end                 13.2   43.2  1170   0.0%   83.4    83.4   27152
c2  no Shield: MB, SWP, DP, Flay/MB to end              12.8   42.8   846   0.0%   84.1    84.1   27380
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.2   44.2   854   0.0%   81.5    81.5   26529
c3  no Shield: MB, SWP, DP, wand                        18.4   48.4   550   0.0%   74.3    74.3   24188
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   48.9  1193  11.5%   73.6    83.1   23951  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 16.2   46.2  1130   0.0%   77.9    77.9   25360
d2  Holy Fire, SWP, VE, wand                            35.0   71.5   408   9.0%   50.4    55.4   16398

### 1. Rotations, level 53 vs level 53 mob, dense camp (12 s between kills), no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   41.1   702   2.1%   87.5    89.4   28484
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   33.8   785   0.0%  106.4   106.4   34626
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   29.1   868   0.0%  123.5   123.5   40204
a9  Shield, MB, SWP, Flay/MB to the end                 16.4   28.4   928   0.0%  126.9   126.9   41293
a9v Shield, MB, SWP, VE, Flay/MB to the end             18.3   30.3   954   0.0%  118.8   118.8   38661
n0  no Shield: MB, SWP, VE, wand                        28.3   45.2   362  10.9%   79.6    89.4   25912
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   35.6   445   5.8%  101.2   107.5   32944
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   31.2   528   2.1%  115.4   117.9   37574
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.4   26.4   723   0.0%  136.5   136.5   44439
b1  heavy wand: SWP, VE, wand                           37.7   57.8   208  14.1%   62.3    72.5   20265
b2  heavy wand: Shield, SWP, wand                       37.7   53.4   548   6.9%   67.5    72.5   21957
b3  heavy wand: Shield, MB, wand                        44.2   61.4   510   8.5%   58.6    64.0   19073
c1  Shield, MB, SWP, DP, Flay/MB to end                 16.8   28.8  1004   0.0%  124.9   124.9   40670
c2  no Shield: MB, SWP, DP, Flay/MB to end              12.9   24.9   820   0.0%  144.3   144.3   46969
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.2   26.2   826   0.0%  137.5   137.5   44752
c3  no Shield: MB, SWP, DP, wand                        18.4   30.4   550   0.0%  118.2   118.2   38488
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   30.9  1193  18.2%  116.3   142.2   37869  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 18.6   30.6  1062   0.0%  117.5   117.5   38233
d2  Holy Fire, SWP, VE, wand                            35.0   53.5   408  12.0%   67.3    76.5   21919

### 2. Dense camp, humanoid or undead corpses (Cannibalize on cooldown)
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   41.2   702   0.0%   87.3    87.3   28428
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   33.8   785   0.0%  106.4   106.4   34626
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   29.1   868   0.0%  123.5   123.5   40204
a9  Shield, MB, SWP, Flay/MB to the end                 14.1   28.0   995   0.0%  128.6   128.6   41852
a9v Shield, MB, SWP, VE, Flay/MB to the end             14.3   28.3  1061   0.0%  127.3   127.3   41428
n0  no Shield: MB, SWP, VE, wand                        28.3   45.5   362   5.8%   79.2    84.0   25769
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   35.7   445   0.0%  100.9   100.9   32834
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   31.2   528   0.0%  115.6   115.6   37612
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.4   26.4   723   0.0%  136.5   136.5   44439
b1  heavy wand: SWP, VE, wand                           37.7   58.2   208   9.0%   61.9    68.0   20150
b2  heavy wand: Shield, SWP, wand                       37.7   53.6   548   2.1%   67.2    68.7   21875
b3  heavy wand: Shield, MB, wand                        44.2   61.6   510   3.8%   58.4    60.7   19015
c1  Shield, MB, SWP, DP, Flay/MB to end                 13.4   27.4  1146   0.0%  131.2   131.2   42702
c2  no Shield: MB, SWP, DP, Flay/MB to end              12.8   25.2   831   0.0%  142.7   142.7   46463
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.0   26.4   838   0.0%  136.3   136.3   44369
c3  no Shield: MB, SWP, DP, wand                        18.4   30.4   550   0.0%  118.2   118.2   38488
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   31.1  1193  12.5%  115.8   132.4   37694  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 16.2   30.2  1130   0.0%  119.2   119.2   38793
d2  Holy Fire, SWP, VE, wand                            35.0   53.6   408   7.0%   67.1    72.1   21845

### 2b. Dense camp, mobs hit 60% harder, no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   44.4   702   9.3%   81.1    89.4   26387
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   35.2   785   3.8%  102.3   106.4   33310
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   29.1   868   0.0%  123.5   123.5   40204
a9  Shield, MB, SWP, Flay/MB to the end                 15.9   28.2   937   1.0%  127.7   129.0   41564
a9v Shield, MB, SWP, VE, Flay/MB to the end             18.3   30.3   954   0.0%  118.8   118.8   38661
n0  no Shield: MB, SWP, VE, wand                        28.3   49.1   362  18.0%   73.3    89.4   23866
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   38.3   445  12.5%   94.0   107.5   30610
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   33.4   528   8.7%  107.7   117.9   35059
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.4   26.4   723   0.0%  136.5   136.5   44439
b1  heavy wand: SWP, VE, wand                           66.0   91.7   246  36.7%   39.3    62.0   12785  deaths 27
b2  heavy wand: Shield, SWP, wand                       38.7   59.8   551  16.5%   60.2    72.0   19584  deaths 1
b3  heavy wand: Shield, MB, wand                        54.6   77.9   540  23.7%   46.2    60.6   15050  deaths 11
c1  Shield, MB, SWP, DP, Flay/MB to end                 16.8   28.8  1004   0.0%  124.9   124.9   40670
c2  no Shield: MB, SWP, DP, Flay/MB to end              12.9   24.9   820   0.0%  144.3   144.3   46969
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.2   26.2   826   0.0%  137.5   137.5   44752
c3  no Shield: MB, SWP, DP, wand                        18.4   30.9   550   1.3%  116.7   118.2   37981
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   30.9  1193  18.2%  116.3   142.2   37869  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 18.2   30.6  1078   1.6%  117.5   119.4   38239
d2  Holy Fire, SWP, VE, wand                            39.9   63.0   421  23.1%   57.1    74.3   18599  deaths 5

### 2c. Dense camp, mobs hit 60% harder, Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   44.6   702   4.5%   80.7    84.5   26265
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   35.2   785   0.0%  102.2   102.2   33274
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   29.2   868   0.0%  123.3   123.3   40118
a9  Shield, MB, SWP, Flay/MB to the end                 14.1   28.0   995   0.0%  128.6   128.6   41852
a9v Shield, MB, SWP, VE, Flay/MB to the end             14.3   28.3  1061   0.0%  127.3   127.3   41428
n0  no Shield: MB, SWP, VE, wand                        29.0   49.9   362  13.1%   72.1    83.0   23463  deaths 1
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   38.5   445   7.2%   93.5   100.7   30421
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   33.5   528   3.3%  107.4   111.1   34974
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.4   26.4   723   0.0%  136.5   136.5   44439
b1  heavy wand: SWP, VE, wand                           48.9   75.1   223  24.1%   47.9    63.2   15601  deaths 12
b2  heavy wand: Shield, SWP, wand                       37.7   59.2   548  10.2%   60.8    67.8   19805
b3  heavy wand: Shield, MB, wand                        50.5   74.3   530  15.7%   48.4    57.5   15766  deaths 7
c1  Shield, MB, SWP, DP, Flay/MB to end                 13.4   27.4  1146   0.0%  131.2   131.2   42702
c2  no Shield: MB, SWP, DP, Flay/MB to end              12.8   25.2   831   0.0%  142.7   142.7   46463
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.0   26.4   838   0.0%  136.3   136.3   44369
c3  no Shield: MB, SWP, DP, wand                        18.4   30.9   550   0.0%  116.6   116.6   37943
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   31.1  1193  12.5%  115.8   132.4   37694  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 16.2   30.2  1130   0.0%  119.2   119.2   38793
d2  Holy Fire, SWP, VE, wand                            39.0   62.3   418  17.1%   57.7    69.6   18794  deaths 4

### 2d. Dense camp, Spirit regeneration half of the guide formula, no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   41.1   702   2.1%   87.5    89.4   28484
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   35.1   785   3.6%  102.5   106.4   33375
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   31.8   868   8.5%  113.0   123.5   36796
a9  Shield, MB, SWP, Flay/MB to the end                 25.3   37.9   760   1.7%   95.0    96.6   30908
a9v Shield, MB, SWP, VE, Flay/MB to the end             28.8   40.8   729   0.0%   88.1    88.1   28689
n0  no Shield: MB, SWP, VE, wand                        28.3   45.2   362  10.9%   79.6    89.4   25912
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   35.6   445   5.8%  101.2   107.5   32944
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   31.2   528   2.1%  115.4   117.9   37574
n9  no Shield: MB, SWP, VE, Flay/MB to end              17.6   30.5   613   2.9%  118.2   121.7   38464
b1  heavy wand: SWP, VE, wand                           37.7   57.8   208  14.1%   62.3    72.5   20265
b2  heavy wand: Shield, SWP, wand                       37.7   53.4   548   6.9%   67.5    72.5   21957
b3  heavy wand: Shield, MB, wand                        44.2   61.4   510   8.5%   58.6    64.0   19073
c1  Shield, MB, SWP, DP, Flay/MB to end                 16.5   32.7  1035  13.0%  110.0   126.4   35805
c2  no Shield: MB, SWP, DP, Flay/MB to end              17.2   29.2   584   0.0%  123.2   123.2   40086
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 18.6   30.6   582   0.0%  117.7   117.7   38301
c3  no Shield: MB, SWP, DP, wand                        18.4   30.4   550   0.0%  118.2   118.2   38488
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   31.6  1193  19.8%  114.0   142.2   37105  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 21.7   36.8  1002   8.3%   97.8   106.7   31838
d2  Holy Fire, SWP, VE, wand                            35.0   53.5   408  12.0%   67.3    76.5   21919

### 2e. Dense camp, Spirit regeneration half of the guide formula, Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               28.3   41.2   702   0.0%   87.3    87.3   28428
a1  Shield, MB, SWP, 1 Flay, wand                       21.8   35.0   785   0.0%  103.0   103.0   33512
a2  Shield, MB, SWP, 2 Flay, wand                       17.1   31.4   868   0.5%  114.8   115.4   37368
a9  Shield, MB, SWP, Flay/MB to the end                 19.1   33.3   890   0.0%  108.1   108.1   35183
a9v Shield, MB, SWP, VE, Flay/MB to the end             20.1   34.4   923   0.0%  104.5   104.5   34015
n0  no Shield: MB, SWP, VE, wand                        28.3   45.5   362   5.8%   79.2    84.0   25769
n1  no Shield: MB, SWP, VE, 1 Flay, wand                21.5   35.7   445   0.0%  100.9   100.9   32834
n2  no Shield: MB, SWP, VE, 2 Flay, wand                18.5   31.2   528   0.0%  115.6   115.6   37612
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.4   28.4   723   0.0%  126.9   126.9   41306
b1  heavy wand: SWP, VE, wand                           37.7   58.2   208   9.0%   61.9    68.0   20150
b2  heavy wand: Shield, SWP, wand                       37.7   53.6   548   2.1%   67.2    68.7   21875
b3  heavy wand: Shield, MB, wand                        44.2   61.6   510   3.8%   58.4    60.7   19015
c1  Shield, MB, SWP, DP, Flay/MB to end                 16.4   32.1  1040   5.7%  112.0   118.9   36466
c2  no Shield: MB, SWP, DP, Flay/MB to end              13.8   27.8   779   0.0%  129.4   129.4   42123
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 15.1   29.1   783   0.0%  123.7   123.7   40268
c3  no Shield: MB, SWP, DP, wand                        18.4   30.4   550   0.0%  118.2   118.2   38488
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.3   31.1  1193  12.5%  115.8   132.4   37694  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 21.4   35.9  1015   0.0%  100.4   100.4   32682
d2  Holy Fire, SWP, VE, wand                            35.0   53.6   408   7.0%   67.1    72.1   21845

### 3. Multi-mob pulls, his pace (30 s per mob between pulls)
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB   11.8   41.8   833   0.0%   86.2    86.2   28066
e2  2 mobs: no Shield, same                             12.9   43.3   715   1.0%   83.1    84.0   27062
e3  2 mobs: Shield, SWP both, DP 1st, wand only         23.0   53.3   471   0.4%   67.6    67.9   22006
e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB        11.9   41.9   733   0.0%   86.0    86.0   27997
e5  3 mobs: Shield, SWP all, DP 1st, wand only          27.2   60.4   417  10.6%   59.6    66.7   19409  deaths 24

### 3b. Multi-mob pulls, dense camp
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB   12.7   24.7   803   0.0%  145.6   145.6   47383
e2  2 mobs: no Shield, same                             12.9   25.3   715   1.6%  142.5   144.8   46372
e3  2 mobs: Shield, SWP both, DP 1st, wand only         23.0   35.3   471   0.7%  102.1   102.8   33243
e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB        11.9   23.9   733   0.0%  150.9   150.9   49122
e5  3 mobs: Shield, SWP all, DP 1st, wand only          27.2   40.5   417  15.7%   88.9   105.5   28932  deaths 24

### 3c. Multi-mob pulls, dense camp, mobs hit 60% harder, Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB   12.8   26.3   861   0.0%  136.7   136.7   44480
e2  2 mobs: no Shield, same                             12.9   27.9   715   6.4%  129.0   137.9   41994
e3  2 mobs: Shield, SWP both, DP 1st, wand only         26.8   42.6   485  11.1%   84.5    95.1   27512  deaths 9
e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB        12.2   26.8   743   4.2%  134.5   140.4   43779
e5  3 mobs: Shield, SWP all, DP 1st, wand only          49.9   71.5   566  39.0%   50.4    82.6   16391  deaths 78

### 4. Best rotation by mob level (he is 53), with SW:Death as the killing blow
 mob  XP/kill  his pace: best                                 XP/h  kills/h  dense camp: best                               XP/h  kills/h
  50      248  c2  no Shield: MB, SWP, DP, Flay/MB to end    22064     89.0  c2  no Shield: MB, SWP, DP, Flay/MB to end    40032    161.5
  51      273  c2  no Shield: MB, SWP, DP, Flay/MB to end    23998     87.9  c2  no Shield: MB, SWP, DP, Flay/MB to end    43319    158.7
  52      299  c2  no Shield: MB, SWP, DP, Flay/MB to end    25997     87.0  c2  no Shield: MB, SWP, DP, Flay/MB to end    46334    155.0
  53      326  c2  no Shield: MB, SWP, DP, Flay/MB to end    28057     86.2  c2  no Shield: MB, SWP, DP, Flay/MB to end    49470    152.0
  54      347  c2  no Shield: MB, SWP, DP, Flay/MB to end    29779     85.7  c2  no Shield: MB, SWP, DP, Flay/MB to end    51512    148.3
  55      370  c2  no Shield: MB, SWP, DP, Flay/MB to end    31296     84.7  c2  no Shield: MB, SWP, DP, Flay/MB to end    52040    140.8

### 5. By his level (mob at his level; ranks as trained: Shield r9 at 54, SW:Death r4 at 56, Mind Blast r9
    and SW:Pain r8 at 58), same gear, SW:Death finisher on
  53:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28057 XP/h  86.2 kills/h  c2  no Shield: MB, SWP, DP, Flay/MB to end    49470 XP/h 152.0 kills/h
  54:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28382 XP/h  85.8 kills/h  c2  no Shield: MB, SWP, DP, Flay/MB to end    49598 XP/h 150.0 kills/h
  55:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28524 XP/h  84.9 kills/h  c2  no Shield: MB, SWP, DP, Flay/MB to end    47777 XP/h 142.2 kills/h
  56:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28895 XP/h  84.7 kills/h (SW:Death r3 28762)  c2  no Shield: MB, SWP, DP, Flay/MB to end    47226 XP/h 138.4 kills/h (SW:Death r3 47506)
  57:  c2  no Shield: MB, SWP, DP, Flay/MB to end    29003 XP/h  83.7 kills/h (SW:Death r3 28794)  c2  no Shield: MB, SWP, DP, Flay/MB to end    46900 XP/h 135.4 kills/h (SW:Death r3 47293)
  58:  c2  no Shield: MB, SWP, DP, Flay/MB to end    29621 XP/h  84.2 kills/h (old ranks 28771) (SW:Death r3 29477)  c2  no Shield: MB, SWP, DP, Flay/MB to end    47216 XP/h 134.2 kills/h (old ranks 45578) (SW:Death r3 47459)
  59:  c2  no Shield: MB, SWP, DP, Flay/MB to end    29604 XP/h  82.9 kills/h (old ranks 28942) (SW:Death r3 29541)  c2  no Shield: MB, SWP, DP, Flay/MB to end    46910 XP/h 131.4 kills/h (old ranks 45194) (SW:Death r3 47125)

### 6. What each thing is worth (level 53, mob 53; the base rotation is held fixed)

  his pace (30 s between kills). Base: c2  no Shield: MB, SWP, DP, Flay/MB to end: 27380 XP/h, 84.1 kills/h, cycle 42.8 s, rest 0.0%
    +16 spell damage (Lesser Wizard Oil)                             +93 XP/h ( +0.3%)  rest 0%
    +24 spell damage, +0% crit (Wizard Oil)                         +151 XP/h ( +0.6%)  rest 0%
    +15 spell damage (Lesser Arcane Elixir)                          +85 XP/h ( +0.3%)  rest 0%
    +20 spell damage (Arcane Elixir)                                +125 XP/h ( +0.5%)  rest 0%
    +35 spell damage (Greater Arcane Elixir)                        +209 XP/h ( +0.8%)  rest 0%
    +40 Shadow damage (Elixir of Shadow Power)                      +223 XP/h ( +0.8%)  rest 0%
    +22 spell damage (Spotted Yellowtail)                           +138 XP/h ( +0.5%)  rest 0%
    +28 spell damage (Lobster Stew)                                 +171 XP/h ( +0.6%)  rest 0%
    +12 Shadow net (Umbral Crystal for his scepter)                  +75 XP/h ( +0.3%)  rest 0%
    +13 damage (Earthenweave Leggings)                               +79 XP/h ( +0.3%)  rest 0%
    +26 Shadow (Felcloth Pants)                                     +155 XP/h ( +0.6%)  rest 0%
    +30 damage, +1% crit, -10 Spirit (Grove Subjugator's Blade)     +218 XP/h ( +0.8%)  rest 0%
    kit: oil 16 + Lesser Arcane 15 + Shadow Power 40 + food 22      +503 XP/h ( +1.8%)  rest 0%
    +100 spell damage (for the slope)                               +544 XP/h ( +2.0%)  rest 0%
    Wand 56.8 dps (Torch of Austen)                                  +14 XP/h ( +0.0%)  rest 0%
    Wand 58.4 dps (Satyr's Touch)                                    +18 XP/h ( +0.1%)  rest 0%
    Wand 59.6 dps (Brilliant Wand, level 55)                         +19 XP/h ( +0.1%)  rest 0%
    +25 Spirit                                                        +0 XP/h ( +0.0%)  rest 0%
    +25 Intellect (Elixir of Greater Intellect)                      +24 XP/h ( +0.1%)  rest 0%
    +1% spell crit                                                   +50 XP/h ( +0.2%)  rest 0%
    +450 armor (Elixir of Greater Defense)                            +0 XP/h ( +0.0%)  rest 0%
    Meditation 3/3                                                    +0 XP/h ( +0.0%)  rest 0%
    No Well Fed (lose the 5% kill XP)                              -1304 XP/h ( -4.8%)  rest 0%
    Rested (kill XP doubled)                                      +27380 XP/h (+100.0%)  rest 0%
    2 s less walking or looting per kill                           +1342 XP/h ( +4.9%)  rest 0%
    Mobs with 10% less health                                       +502 XP/h ( +1.8%)  rest 0%
    Mobs one level higher (54)                                     +1554 XP/h ( +5.7%)  rest 0%
    Mobs one level lower (52)                                      -2074 XP/h ( -7.6%)  rest 0%
    SW:Death r3 as the killing blow                                 +676 XP/h ( +2.5%)  backlashes 0
    SW:Death in the opener as well (f1; 990 health each pull)      -3429 XP/h (-12.5%)  rest 11%  deaths 0

  dense camp (12 s between kills). Base: c2  no Shield: MB, SWP, DP, Flay/MB to end: 46969 XP/h, 144.3 kills/h, cycle 24.9 s, rest 0.0%
    +16 spell damage (Lesser Wizard Oil)                            +363 XP/h ( +0.8%)  rest 0%
    +24 spell damage, +0% crit (Wizard Oil)                         +490 XP/h ( +1.0%)  rest 0%
    +15 spell damage (Lesser Arcane Elixir)                         +344 XP/h ( +0.7%)  rest 0%
    +20 spell damage (Arcane Elixir)                                +427 XP/h ( +0.9%)  rest 0%
    +35 spell damage (Greater Arcane Elixir)                        +645 XP/h ( +1.4%)  rest 0%
    +40 Shadow damage (Elixir of Shadow Power)                      +706 XP/h ( +1.5%)  rest 0%
    +22 spell damage (Spotted Yellowtail)                           +475 XP/h ( +1.0%)  rest 0%
    +28 spell damage (Lobster Stew)                                 +526 XP/h ( +1.1%)  rest 0%
    +12 Shadow net (Umbral Crystal for his scepter)                 +339 XP/h ( +0.7%)  rest 0%
    +13 damage (Earthenweave Leggings)                              +339 XP/h ( +0.7%)  rest 0%
    +26 Shadow (Felcloth Pants)                                     +504 XP/h ( +1.1%)  rest 0%
    +30 damage, +1% crit, -10 Spirit (Grove Subjugator's Blade)     +613 XP/h ( +1.3%)  rest 0%
    kit: oil 16 + Lesser Arcane 15 + Shadow Power 40 + food 22     +1749 XP/h ( +3.7%)  rest 0%
    +100 spell damage (for the slope)                              +1870 XP/h ( +4.0%)  rest 0%
    Wand 56.8 dps (Torch of Austen)                                  +52 XP/h ( +0.1%)  rest 0%
    Wand 58.4 dps (Satyr's Touch)                                    +41 XP/h ( +0.1%)  rest 0%
    Wand 59.6 dps (Brilliant Wand, level 55)                         +29 XP/h ( +0.1%)  rest 0%
    +25 Spirit                                                      +195 XP/h ( +0.4%)  rest 0%
    +25 Intellect (Elixir of Greater Intellect)                      +52 XP/h ( +0.1%)  rest 0%
    +1% spell crit                                                  +213 XP/h ( +0.5%)  rest 0%
    +450 armor (Elixir of Greater Defense)                            +0 XP/h ( +0.0%)  rest 0%
    Meditation 3/3                                                  +195 XP/h ( +0.4%)  rest 0%
    No Well Fed (lose the 5% kill XP)                              -2237 XP/h ( -4.8%)  rest 0%
    Rested (kill XP doubled)                                      +46969 XP/h (+100.0%)  rest 0%
    2 s less walking or looting per kill                           +2971 XP/h ( +6.3%)  rest 1%
    Mobs with 10% less health                                      +1652 XP/h ( +3.5%)  rest 0%
    Mobs one level higher (54)                                     +1996 XP/h ( +4.2%)  rest 0%
    Mobs one level lower (52)                                      -3329 XP/h ( -7.1%)  rest 0%
    SW:Death r3 as the killing blow                                +2501 XP/h ( +5.3%)  backlashes 0
    SW:Death in the opener as well (f1; 990 health each pull)      -9100 XP/h (-19.4%)  rest 18%  deaths 0

### 7. Does the answer hold if an assumed input is wrong? (best rotation and XP/h; SW:Death finisher off)
  base                                                       c2  no Shield: MB, SWP, DP, Flay/MB to e  27380 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  46969 rest  0% |
  spell power 200 (neck, rings, cloak are damage-and-healing) c2  no Shield: MB, SWP, DP, Flay/MB to e  27603 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  47675 rest  0% |
  spell power 130                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  27151 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  46029 rest  0% |
  Spirit 180                                                 c2  no Shield: MB, SWP, DP, Flay/MB to e  27380 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45481 rest  0% |
  Spirit 260                                                 c2  no Shield: MB, SWP, DP, Flay/MB to e  27380 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  47164 rest  0% |
  Spirit regeneration half the formula                       c2  no Shield: MB, SWP, DP, Flay/MB to e  26673 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  40086 rest  0% |
  mob health +20%                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  26195 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  43012 rest  0% |
  mob health -20%                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  28649 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  51586 rest  0% |
  mobs hit 60% harder                                        c2  no Shield: MB, SWP, DP, Flay/MB to e  27380 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  46969 rest  0% |
  no pushback penalty                                        c2  no Shield: MB, SWP, DP, Flay/MB to e  28130 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  48739 rest  0% |
  Darkness and Shadow Weaving absent                         c2  no Shield: MB, SWP, DP, Flay/MB to e  26374 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  43706 rest  0% |
  mana pool 3,500                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  27380 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  46901 rest  0% |
  Meditation 3/3                                             c2  no Shield: MB, SWP, DP, Flay/MB to e  27380 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  47164 rest  0% |

### 8. Check against his own log
  Level 52, 12 s between kills: a1 32.5 s per kill, a0 38.9 s per kill
  Level 52, 20 s between kills: a1 40.5 s per kill, a0 46.9 s per kill
  Level 52, 30 s between kills: a1 50.5 s per kill, a0 56.9 s per kill
  Level 52, 40 s between kills: a1 60.5 s per kill, a0 66.9 s per kill
  His loot log at 52 (Azshara, Hinterlands, Searing Gorge): median 53.5 s, mean 71 s between loots (102 gaps
  under 4 minutes). 30 s between kills reproduces the median with a one-Flay rotation.
```
