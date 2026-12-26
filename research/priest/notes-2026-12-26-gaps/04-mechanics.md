# mechanics: priest spell and racial mechanics (Dec 25, 2026)

Sources used. **Game data** = the simulator's extracted store, `/home/user/sim/sim/core/spelldata/spells_auto_gen.go`
(rows by spell id; talent curves in `generatedCurves` at line 40386) and the game's tooltip text in
`/home/user/sim/assets/database/tooltips.json` / `tooltips_extra.json` (key `spells.<id>`). **Sim** = simulator Go code
or an evidence note. **His data** = `wowgold quests --json` on the datastore (talents synced Dec 25). Interface build
in `/home/user/uisrc/version.txt`: 1.60.1.71619. Scratch scripts: `/home/user/gaps/work/mechanics/` (`sd.py`, `dig.py`,
`lad.py` read the store; `tt2.py` reads tooltips).

Grades: MEASURED, SOURCED-GAME, SOURCED-SIM, SOURCED-TOOLTIP/WEB, STILL UNKNOWN (as the brief defines them).

## 0. The fifteen lines

1. **Shadowform bars exactly a list of spells, not "Holy"**: the game files mark Shadowform (form 28) as a stance, and
   bar from it only the rows that exclude it: Lesser Heal, Heal, Greater Heal, Flash Heal, Renew, Prayer of Healing,
   Prayer of Mending, Holy Nova, Desperate Prayer, Penance (SOURCED-GAME). Power Word: Shield, Dispel Magic, Cure and
   Abolish Disease, Fear Ward, Dark Sacrifice, Inner Focus, Smite, Holy Fire, Resurrection, potions, bandages and the
   wand are not barred.
2. **Cannibalize in Shadowform: STILL UNKNOWN.** Its row (20577) is not in the store; only its tooltip is. Nothing in
   the rule above bars a racial, but the row that would prove it is missing. 15-second in-game check.
3. Cannibalize's tooltip (SOURCED-GAME): "Any movement, action, or damage taken while Cannibalizing will cancel the
   effect", channeled, 2 min cooldown, humanoid or undead corpse within 5 yd. So a hit does interrupt it.
4. **Dark Sacrifice at 53 is 1,305 health for 1,305 + Spirit mana**, not 1,330 and not 1,640 (rank 4 is 258 a tick
   plus 1 a level from 50, capped at 58). 1,330 from level 58; rank 5 at 60 is 1,600. 1,640 is rank 5 at level 68.
5. Dark Sacrifice cannot be clicked off once started (the row carries the attribute the simulator names
   ATTR_NO_CANCEL), is on the global cooldown, and has no Shadowform restriction.
6. Talent values from the game's own curves, all ranks, are in section 2. Corrections: Improved Mind Flay 18 / 35%
   (not 25); Improved Inner Fire +15/30/45% armor and +4/8/12 charges; Litany 5 / 10%; Shadow Weaving is his damage
   only; Blackout stuns 3 s.
7. **His synced Shadow build has no Wand Specialization, has Meditation 3/3, and Dark Inspiration 3/5** (MEASURED).
   The shadow model assumes Wand Specialization 2/2 (+25% wand), Meditation 0 and Dark Inspiration 15%: three wrong
   inputs.
8. Meditation and Spirit Tap add (50% + 50% = full Spirit regeneration while casting for 15 s after a kill): the
   simulator adds both into one share capped at 1. The model takes the larger of the two.
9. Wands: no spell power, no attack power; the first shot comes 0.5 s after pressing Shoot **or one full wand speed
   after his last cast, whichever is later** (SOURCED-SIM, code, no evidence note). Shadowform's and Darkness's +10%
   are school-wide auras, so by the data they reach a Shadow wand's shots, and no other wand's.
10. Spell miss with Shadow Focus 5/5: 0% at +0 and +1, 1% at +2, 12% at +3 or more. No 1% floor in the simulator. A
    mob above his level resists no more for its level. Heals have no hit roll in the simulator (code reading).
11. Pushback (EV-0240, measured on druids, 13 logs): a hit delays a hardcast 1.0, 0.8, 0.6, 0.4, 0.2 s; a hit cuts a
    quarter of a channel off its end, so **each hit on an unshielded Mind Flay removes one tick, the last first**.
    Holy has Twilight Focus 3/3 (70% of hits push nothing); Shadow has none. A Shield stops it.
12. Mind Flay, Shadow Word: Pain, Devouring Plague, Renew and Holy Fire ticks can crit in Forever (row attribute);
    Inner Focus's 25% crit does not reach Shadow Word: Death, Penance's cast row, or any periodic spell.
13. Inner Focus and Power Infusion are off the global cooldown (rows carry no GCD), so the one-press macros work.
14. Camping: the one-minute timer breaks only on moving (tooltip: "as long as you do not move"), the tent needs 30 s,
    features and fires both stand 15 minutes. Raid door and battleground: STILL UNKNOWN (one hint: the world buffs
    carry a row bit the camp buffs lack).
15. Every slash command our macros use exists in Forever's client; the conditionals (`[channeling:]`, `[known:]`) and
    `!Shoot` are evaluated in the client's compiled code and cannot be confirmed from the interface source.

---

## 1. Findings table

### 1a. Shadowform and what it bars

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| What Shadowform does | +10% Shadow damage done (school aura), -15% physical damage taken, Shadow spells cost 50% less, +100% crit bonus on the listed Shadow spells; **costs 40% of base mana**, 1.5 s cooldown, on the global cooldown | SOURCED-GAME | row 15473 (five effects; `Powers: CostPct 40`); tooltips.json 15473 | README:29 is right. Add: "Entering Shadowform costs 40% of base mana (550 at level 60 on the simulator's base of 1,376; his own number at 53 is on the tooltip), so leaving the form for one Flash Heal costs that plus a global cooldown." |
| What Shadowform bars | A spell is refused in a form only if (1) its row's exclude mask names the form, (2) it names Shadowform's aura as an excluded caster aura, or (3) it lists other forms only. Shadowform is a stance in the game's form table, so the "not while shapeshifted" bit does not apply. **Excluded (mask): Lesser Heal, Heal, Greater Heal, Flash Heal, Renew, Prayer of Healing, Prayer of Mending, Holy Nova, Desperate Prayer; the Holy talents' passives (Holy Binding, Litany of Light, Inspiration, Spiritual Guidance, Spiritual Healing, Improved Healing, Improved Renew, Holy Specialization, Divine Fury, Searing Light, Spirit of Redemption). Excluded (caster aura): Penance (all 4 ranks).** | SOURCED-GAME for the masks; SOURCED-SIM for the rule | `StanceExclude: 0x8000000` on those rows; `ExcludeCasterAura: 15473` on 402174/1240720/1240721/1316995; rule `sim/core/shapeshift.go:22-34`; stance table `sim/core/dbcenums/forms_auto_gen.go:27` (`stanceForms 0x68a70002`, bit 27 set) | notes-minmax/11:278 "Unknown in Forever: whether Power Word: Shield and Renew can be cast in Shadowform" -> "Power Word: Shield can (its row lists Shadowform); Renew cannot (its row excludes it). Game data." |
| Castable in Shadowform | Rows that list Shadowform: Power Word: Shield, Dispel Magic, Cure Disease, Abolish Disease, Inner Fire, Inner Focus, Fade, Psychic Scream, Silence, Levitate, Mind Soothe, Mind Control, Mind Vision, Shackle Undead, Mana Burn, Divine Spirit, Prayer of Spirit, Fortitude (both), Shadow Protection (both), Touch of Weakness, all Shadow damage spells. Rows with no form restriction at all: **Dark Sacrifice, Vampiric Embrace, Fear Ward, Power Infusion, Smite, Holy Fire, Resurrection, Shoot (wand), First Aid bandages, healing and mana potions** | SOURCED-GAME + SOURCED-SIM rule | `StanceMask: 0x8000000` rows; rows 1277324-28, 15286, 6346, 10060, 585, 14914, 2006, 5019, 746, 439, 437 have neither mask | README section 2: add "In Shadowform he can still Shield, dispel, cure disease, Fear Ward, Dark Sacrifice, bandage and drink potions; only the heals listed drop out." |
| Spiritual Guidance in Shadowform | Its row excludes Shadowform, so by the data the 8% of Spirit as spell damage is OFF in Shadowform. The simulator leaves it on with a TODO ("unverified whether Shadowform suppresses it in game") | STILL UNKNOWN (data says off, simulator says unverified) | row 14901 `StanceExclude`; `sim/priest/talents_holy.go:257` | Matters only for a build with both; his Shadow build has no Holy points (MEASURED) |
| Cannibalize in Shadowform | **STILL UNKNOWN.** Row 20577 is not in the store (the store holds only rows the simulator reaches), so its masks cannot be read. One web read of Wowhead's spell page returned an empty page. | STILL UNKNOWN | tried: store, db.json, tooltips, WebFetch wowhead.com/forever/spell=20577 (empty) | README:238 stays open. Check: in Shadowform, stand on a humanoid corpse, press Cannibalize, see whether the channel bar starts |

### 1b. Cannibalize, Will of the Forsaken, Dark Sacrifice

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Cannibalize numbers | 7% of total health and 7% of total mana every 2 s for 10 s; instant, starts a channel (20578); 2 min cooldown; 5 yd; humanoid or undead corpses only | SOURCED-GAME | tooltips_extra.json 20577, 20578 | README:46 right. notes/07:114 grade B -> game data |
| Does damage or moving cancel it | Yes: "Any movement, action, or damage taken while Cannibalizing will cancel the effect." | SOURCED-GAME | tooltips_extra.json 20577 | notes-minmax/11:288 "Unknown ... whether damage interrupts the channel" -> "Damage, movement or any action cancels it (tooltip)." |
| Cannibalize with eating or drinking | "Any action" cancels the channel, so starting food after Cannibalize should end it. The other order (sit and eat, then Cannibalize) is not answerable: food auras break on standing ("Must remain seated", aura interrupt flags 0x40080 on row 1294006), and whether Cannibalize's kneel stands him up is not in the data | STILL UNKNOWN | tooltips; row 1294006 | Any "Cannibalize + drink macro" line: mark "unconfirmed; the tooltip says any action cancels Cannibalize". Check: sit, start drinking, press Cannibalize: do both bars keep ticking? |
| Looting first removes the corpse? | not in any local source | STILL UNKNOWN | - | Check: loot a humanoid fully, then press Cannibalize |
| Will of the Forsaken | "Instantly removes all Charm, Fear and Sleep effects." 2 min cooldown. No aura text, so nothing lingers | SOURCED-GAME | tooltips_extra.json 7744 | notes/07:115 "B, unchecked" -> game tooltip text. README:49 right |
| Dark Sacrifice ranks | see table 2a. 5 ticks, one every 3 s for 15 s; each tick spends N health and gives N mana; Spirit is added once (tooltip formula total + Spirit; the simulator spreads it over the ticks). 10 min cooldown, on the global cooldown, Shadow school, dispellable as Magic, cannot be cancelled | SOURCED-GAME | rows 1277324-1277328; tooltips.json same ids; `sim/priest/dark_sacrifice.go:10-27` | README:47-48 -> "**Dark Sacrifice**: rank 4 at 53 spends 1,305 health over 15 s (261 every 3 s) for 1,305 + Spirit mana; it grows 5 a level to 1,330 at 58. Rank 5 (trainer, 60) is 1,600. 10-minute cooldown; cannot be cancelled once cast; works in Shadowform (game data)." |
| "1,640" | Rank 5 at level 68 (320 + 8 a tick). Not reachable at 60 | SOURCED-GAME | row 1277328 `BasePoints 320, PPL 1, MaxLevel 68` | notes-minmax/11:291 and :355 "1,640 health" -> "1,305 at 53 (1,600 at 60)" |
| Which rank he has | Rank 4 (learned at 50) now; rank 5 at 60 from the trainer (not a book: the book list has only Greater Heal 5, Prayer of Healing 5, Renew 10 for priests) | SOURCED-GAME (levels); which ranks he has trained is not synced | rows' `SpellLevel`; `sim/core/spelldata/book_ranks.go` | - |
| Dark Sacrifice + food in one key | The drain is a periodic dummy that spends health, not a damage event, and food is off the global cooldown; whether the drain breaks eating is not in the data | STILL UNKNOWN | row 1277327 effect 1 `A_PERIODIC_DUMMY` | Check: press the macro out of combat, watch whether the food buff stays for 10 s |
| Who gets which priest racial spell | Undead: Touch of Weakness and Dark Sacrifice. Troll: Hex of Weakness, Shadowguard. Night Elf: Starshards, Elune's Grace. Dwarf: Chastise, Desperate Prayer. Human: Divine Grace. Gnome: Confounding Flash, Contingency Plan. Devouring Plague is every priest's | SOURCED-SIM (code) | `sim/priest/priest.go:60-73`, `divine_grace.go`, `confounding_flash.go` | So Desperate Prayer, Elune's Grace, Hex of Weakness and Feedback are not his. Feedback's race is not stated anywhere local |

### 1c. Shadow spells (per-rank tables in section 2)

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Devouring Plague | Every priest, level 20. 24 s cooldown, 24 s, 8 ticks every 3 s, 30 yd, a Disease. Coefficient 10% a tick (80%). Heals the caster for the damage. Ticks can crit. Ticks meet full resistance | SOURCED-GAME; resistance SOURCED-SIM (EV-0142 logs) | rows 2944-19280; `sim/priest/devouring_plague.go:15` | README:51 right |
| Shadow Word: Death | Ranks at 32/40/48/56. 18 s cooldown, instant, 30 yd, coefficient 42.9%. "If your target is not killed by Shadow Word: Death, you take backlash damage equal to 30% of your maximum health." The backlash is effect 3 = 30. Effect 2 is a script effect of 150 nobody uses | SOURCED-GAME; effect 2 STILL UNKNOWN | rows 1309595/1309633/1309635/1309636; tooltips.json same | README:50 right. notes-minmax/13:342 stays "unknown". Inner Focus's crit does not cover it (class mask) |
| Vampiric Embrace | 40 mana (20 in Shadowform), 30 yd, lasts 30 s, 30 s cooldown. Party healed for 10% of his Shadow spell damage on that target; "You receive 100% increased healing on yourself from this effect" (20%). Heals off every Shadow spell, racials and item procs included; **never off a wand, a Shadow wand included** | SOURCED-GAME; wand and racials SOURCED-SIM (EV-0242, Warcraft Logs, 810 reports) | row 15286; tooltips.json 15286; EV-0242 | README:55 add "lasts 30 s, 30 s cooldown: recast on each target that lives that long" |
| Mind Flay | 3 ticks, one a second; 20 yd (24 with Shadow Reach 2/2); 50% slow; 16.7% a tick; ticks can crit; binary (all or nothing on resist, it carries the slow). With Improved Mind Flay 2/2 the ticks are 1 : 1.35 : 1.8225, so the third is 43.7% of the channel | SOURCED-GAME; binary SOURCED-SIM (EV-0142) | rows 15407-18807; curve 1225139 `{18, 35}`; `sim/priest/mind_flay.go` | README:52-53 right ("44%") |
| Being hit during Mind Flay | Each hit that lands cuts a quarter of the channel's full length (0.75 s) off its end and the ticks past the new end: one hit loses the third tick, two lose the third and second. Periodic damage and avoided attacks push nothing. Mind Flay's row carries the channel-pushback flag (0x4000 in `ChannelInterrupt 0x7c0c`) | SOURCED-SIM (EV-0240: measured on druid casts and channels, 13 combat logs Nov 24-30, three builds); flag SOURCED-GAME | `docs/evidence/EV-0240-...md:3-6,21-22`; row 18807 | README:262 right. Not measured on Mind Flay itself |
| Mind Blast | 1.5 s cast, **8 s cooldown** (Improved Mind Blast -0.5 s a rank to 5.5 s; he has 0/5, MEASURED), 30 yd, coefficient 42.9% | SOURCED-GAME | rows 8092-10947 `CategoryCooldownMs 8000`; curve 15273 | - |
| Mind Blast threat | Tooltip: "causes a high amount of threat". No priest row carries a flat threat value or a threat effect, and the simulator gives Mind Blast plain damage threat. Whether the server multiplies it is not in the files | STILL UNKNOWN | no `FlatThreat` on any family-6 row; `sim/priest/mind_blast.go` | Check needs a threat meter: one Mind Blast and one equal-damage Mind Flay on a tanked mob |
| Blackout | 2/4/6/8/10% for Shadow damage spells to stun **3 s**. He has 1/5 (2%) | SOURCED-GAME; his rank MEASURED | tooltips.json 15268-15326; row 15269 `DurationMs 3000` | - |
| Silence | 225 mana, 20 yd, 45 s cooldown, silences 5 s and locks the interrupted school 3 s | SOURCED-GAME | row 15487; tooltips.json 15487 | - |
| Shadow Weaving | 33/67/100% chance on Shadow damage spells; the target takes +3% Shadow damage **from him only**, 15 s, 5 stacks (15%) | SOURCED-GAME | curve 15257; row 15258 `A_MOD_SCHOOL_MASK_DAMAGE_FROM_CASTER` | Any line calling it a raid debuff is wrong for Forever |
| Spirit Tap | 20/40/60/80/100% chance, +100% Spirit for 15 s, and 50% of mana regeneration continues while casting for those 15 s; on killing a non-trivial target, or when an enemy with his Vampiric Embrace dies. He has 5/5 | SOURCED-GAME; rank MEASURED | tooltips.json 15270; rows 15270/15271 | notes/07:22 "B unchecked" -> game data. notes/09:66 ("restores mana on a killing blow") is wrong: no mana is given |
| Spirit Tap with Meditation | Both are the same aura type and the simulator adds them (0.5 + 0.5, capped at 1): full Spirit regeneration while casting during Spirit Tap | SOURCED-SIM (code) | `sim/core/spelldata/parse_effects_table.go:436-441`; `sim/core/mana.go:197` | README:260 right; the model is wrong (section 6) |
| Darkness | +2/4/6/8/10% Shadow damage done, a school-wide aura | SOURCED-GAME | row 15259 `A_MOD_DAMAGE_PERCENT_DONE Misc 32`; curve | - |
| Shadow Focus | +1/2/3/4/5% hit with Shadow spells | SOURCED-GAME | curve 15260 | notes/07 contradictions row "5% in all" confirmed |
| Devouring Contagion | -25/-50% Devouring Plague mana; on the target's death it jumps to 2 enemies within 5/10 yd for the remaining time | SOURCED-GAME | curve 1309950 `{-25,-50},{5,10}`; effect 3 = 2 | README:51 right |
| Dark Inspiration | Mind Blast, or a fully channeled Mind Flay, gives him and his party +3/6/9/12/15% Spirit for 10 s. **He has 3/5: 9%** | SOURCED-GAME; rank MEASURED | curve 1326159; talents sync | README:53 "+15%" -> "+9% at his 3/5 (15% at 5/5)" |
| Early Demise | +15/30% Shadow Word: Death crit on targets at or below 20% health | SOURCED-GAME | curve 1310076 | - |
| Improved Shadow Word: Pain | +3/6 s (he has 2/2: 24 s, 8 ticks) | SOURCED-GAME | tooltips.json 15275 | - |
| Periodic crits | Shadow Word: Pain, Mind Flay, Devouring Plague, Holy Fire and Renew rows carry the "periodic can crit" bit; Mind Blast and Death crit as hits | SOURCED-GAME | `Attr[8] & 0x200` on 10894, 18807, 19279, 15261, 25315 | - |

### 1d. Holy and Discipline

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Litany of Light | "When you cast a healing spell, gain Mana equal to 5 / 10% of the base cost of the spell if your previous heal was a different spell." | SOURCED-GAME | tooltips.json 1317006; curve `{5, 10}` (the row's own 20 and the simulator's comment "20%" are the uncurved base) | README:179 right |
| Litany: what counts | In the simulator: Flash Heal, Lesser Heal, Heal, Greater Heal, Renew, Penance, Prayer of Healing, Prayer of Mending. Shield is not a heal. Ranks of one spell are the same spell. It fires on a completed cast, on base cost (before talent discounts) | SOURCED-SIM (a reading of the files, not a log) | `sim/priest/talents_holy.go:211-246` | notes-minmax/11:351 -> "Simulator's reading: Renew and Prayer of Mending count as different heals, Shield does not count, a different rank does not count, a cancelled cast does not count. Not measured." |
| Holy Binding | A Flash Heal on someone else heals him for 50% as much; no threat; off in Shadowform | SOURCED-GAME | tooltips.json 1328569; row `BasePoints 50` | - |
| Prayer of Mending | Ranks at 40/50/60. 10 s cooldown, instant, 40 yd. Heals the next time the target takes damage or a non-periodic heal, then jumps to a party or raid member within 20 yd; 5 charges (five heals), 30 s after each jump; one per caster. Coefficient 42.9% a heal; Twin Disciplines and Spiritual Healing apply; it can crit. **A recast pulls the old chain** (measured). First heal a median 0.87 s after the cast, each later one 1.55 s | SOURCED-GAME; recast and timing SOURCED-SIM (EV-0242 logs) | rows 401859/1240826/1240827, 401877, 401880; EV-0242 | notes-minmax/11:361 "Unknown: whether a second cast replaces the first" -> "It does (EV-0242, Warcraft Logs)." |
| Penance | Ranks at 30/40/50/60. 12 s cooldown, three bolts (at once, +1 s, +2 s), 19% a bolt, 36 yd on an enemy, 40 on a friend; not in Shadowform. He does not have it (Discipline 13, MEASURED) | SOURCED-GAME | rows 402174, 1240720, 1240721, 1316995 and their bolt rows | - |
| Inner Focus | Next spell costs no mana and gets +25% crit if it is non-periodic and can crit. 3 min cooldown, which starts when the buff is used. Off the global cooldown. Cost covers every priest spell with a mana cost, Renew included. Crit does NOT cover: Renew, Shield, Shadow Word: Pain, Devouring Plague, Shadow Word: Death, Penance's cast, Fade, Inner Fire, Psychic Scream, the Fortitude and Shadow Protection buffs | SOURCED-GAME | row 14751 (two class masks, no GCD); mask comparison in `/home/user/gaps/work/mechanics` | notes-minmax/11:70 and :378 "cooldown unknown ... off the global cooldown unknown" -> "3 minutes; off the global cooldown (game data)." "No longer helps HoTs": it still makes a Renew free; it adds no crit to it |
| Inspiration | Non-periodic critical heals give the target +8/17/25% armor for 15 s | SOURCED-GAME | curve 14892; tooltips.json | notes/07:89 "B unchecked" -> game data |
| Spirit of Redemption | 15 s; cannot move, attack or be targeted; any healing spell is free; then he dies | SOURCED-GAME | tooltips.json 20711 | - |
| Twilight Focus | 23/47/70% chance not to lose casting time to damage (he has 3/3 in Holy) | SOURCED-GAME; rank MEASURED | curve 14913 | notes/07:207 "pushback-resist talent ... not checked" -> this is it |
| Divine Fury | -0.1 s a rank (to -0.5 s) on Smite, Holy Fire, Heal, Greater Heal | SOURCED-GAME | tooltips.json 18530 | - |
| Holy Specialization | +1% crit a rank on Holy spells (to 5%) | SOURCED-GAME | curve 14889 | - |
| Improved Healing | -5/10/15% mana on Lesser Heal, Heal, Greater Heal, Penance, Prayer of Mending (not Flash Heal, not Renew) | SOURCED-GAME | curve 14912; tooltips.json | - |
| Spiritual Healing | +3/7/10% healing | SOURCED-GAME | curve 14898 | - |
| Spiritual Guidance | healing 5/10/15/20/25% of Spirit; damage 1/3/5/6/8% | SOURCED-GAME | curve 14901 | README:27 right |
| Meditation | 17/33/50% | SOURCED-GAME | curve 14521 | notes/07 contradictions row settled |
| Mental Agility | -3/7/10% mana on Smite, Holy Fire and instant spells | SOURCED-GAME | curve 14520 | - |
| Twin Disciplines | +1% a rank damage and healing of instant spells | SOURCED-GAME | curve 1225132 | - |
| Improved Inner Fire | +15/30/45% Inner Fire armor and +4/8/12 charges | SOURCED-GAME | curve 14747 `{15,30,45},{4,8,12}` | notes/07:87 -> "+15% armor and +4 charges a rank, three ranks (45%, 32 charges)" |
| Soul Warding | removes Shield's 4 s cooldown and cuts its mana 60% (one point, needs Improved Shield 3/3) | SOURCED-GAME | tooltips.json 402000 | - |
| Martyrdom | 50/100% chance of Focused Casting for 6 s after a melee or ranged crit on him: no pushback, +20% interrupt resistance | SOURCED-GAME | tooltips.json 14531, 27828 | - |
| Silent Resolve | -10/20/30% threat from his spells; -5/10/15% Stun, Fear, Silence duration on him | SOURCED-GAME | tooltips.json 14523 | - |
| Desperate Prayer | Dwarf only in the simulator; excluded from Shadowform; 10 min cooldown, free, ranks to 7 | SOURCED-SIM (race), SOURCED-GAME (row) | `priest.go:70-72`; rows 13908-19243 | Not his |
| Fear Ward | Level 20, 100 mana, 30 yd, 3 min cooldown, lasts 3 min, one charge; on the global cooldown; castable in Shadowform | SOURCED-GAME | row 6346 | README:57 right |
| Power Word: Shield | 4 s cooldown, 30 s, 40 yd, Weakened Soul 15 s, coefficient 10%. "While the shield holds, spellcasting will not be interrupted by damage." Table 2c | SOURCED-GAME | rows 17-10901, 6788 | - |
| Shield threat | It makes threat on cast (measured, aggro switches); the amount is not measured, the simulator uses half the rank's base absorb | SOURCED-SIM (EV-0244) | EV-0244 | - |
| Divine Spirit | Baseline at 30: ranks 30/40/50/60 give 17/23/33/40 Spirit for 1 hour; Prayer of Spirit 40 | SOURCED-GAME | rows 14752, 14818, 14819, 27841, 27681 | - |
| Inner Fire | Armor 315/495/720/945/1,170/1,395 at 12/20/30/40/50/60; 20 charges; 10 min; one effect only (armor): no spell power | SOURCED-GAME | rows 588, 7128, 602, 1006, 10951, 10952 | README:56 right. notes/07 "learn level 12" confirmed |
| Touch of Weakness (his) | Table 2e. 10-minute self buff; the next melee hit on him deals Shadow damage (10.7% coefficient) and cuts the attacker's attack power for 2 min. Shadow school, so half price in Shadowform; Vampiric Embrace heals off it | SOURCED-GAME; Embrace SOURCED-SIM (EV-0242 "racials included") | rows 2652-19266, 2943-19254 | README has no line for it: add one |
| Elune's Grace, Hex of Weakness, Feedback | Elune's Grace: -50% chance to be hit by melee and ranged for 15 s or 3 misses, 5 min cooldown (Night Elf). Hex of Weakness: -43..204 attack power and -20% healing, 2 min (Troll). Feedback: 15 s, 3 min cooldown, burns 18/35/54/77/105 mana per spell that hits him | SOURCED-GAME | tooltips.json 2651, 9035-19285, 13896-19275 | Not his |
| Mana Burn | 3 s cast (Improved: -0.5/-1.0 s), 30 yd; drains 199-211 ... 746-788; 0.5 Shadow damage per mana | SOURCED-GAME | rows 8129-10876 | - |
| Shackle Undead | 1.5 s cast, 30/40/50 s at 20/40/60 | SOURCED-GAME | rows 9484, 9485, 10955 | - |
| Mind Control | 3 s cast, 1 min, 20 yd, humanoids to level 44/59/64 (ranks at 30/44/58), -25% attack speed | SOURCED-GAME | rows 605, 10911, 10912 | - |
| Mind Soothe | instant, 40 yd, 15 s, -10 yd aggro range, humanoids to level 40/55/70 (ranks at 20/36/52) | SOURCED-GAME | rows 453, 8192, 10953 | - |
| Levitate | Level 34, 100 mana, a Light Feather, 2 min; mounting or any damage ends it | SOURCED-GAME | row 1706; tooltip | - |
| Fade | 30 s cooldown, 10 s; threat -275/-775/-1,425/-2,200/-3,100/-4,100 at 8/20/30/40/50/60, 3 more a level | SOURCED-GAME | rows 586-10942 | - |
| Psychic Scream | 30 s cooldown (-2/-4 s talent), 8 yd, 8 s; 2/3/4/5 targets at 14/28/42/56 | SOURCED-GAME | rows 8122-10890 | - |

### 1e. Wands, hit, pushback, threat

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Wand damage and spell power | A shot rolls the wand's own damage in the wand's school: no attack power, no spell power. It crits on spell crit for x1.5, misses on the ranged weapon table (wand skill, not spell hit, not Shadow Focus), cannot be dodged, parried, blocked or partially resisted | SOURCED-SIM (code) | `sim/common/shared/wand_shoot.go:12-15` | notes/07:36 "A (copy), unchecked directly" -> simulator code agrees. README:155 right |
| "Needs 0.5 s standing still" | The simulator's constant is a 0.5 s wind-up, and the first shot comes at the later of that and **one wand speed after the wand's timer last restarted (his last cast, another channel's end, or a shot)**. Moving ends wanding with no shot. No evidence note backs either number | SOURCED-SIM (code only) | `sim/core/wand.go:21, 69-74, 77-88` | README:189 "Wands need half a second standing still (one guide)" -> "The simulator: first shot 0.5 s after pressing Shoot, or one wand speed after the last cast, whichever is later; moving stops it. Unmeasured." |
| Shadowform / Darkness on a wand | Both are school-wide "Shadow damage done" auras, so by the data they multiply a Shadow wand's shots and nothing on a Fire, Frost, Nature, Arcane or Holy wand. Shadow Weaving's debuff is school-wide too (his Shadow damage on that target). Wand Specialization +13/25% covers the magic schools. Twin Disciplines does not (class-mask talent) | SOURCED-GAME (aura types); applied to wands: SOURCED-SIM reading, not measured | rows 15473 effect 2, 15259, 15258, 14524 | Buying note: at equal dps a Shadow wand is worth +21% in Shadowform with Darkness 5/5, more with Weaving stacks. Check: hover the wand's damage line, shoot a mob in and out of Shadowform |
| Wand and the global cooldown | Shoot has no global cooldown of its own (row has none) | SOURCED-GAME | row 5019 | - |
| Spell miss by level | 4% at equal level, +1 a level: 5% at +1, 6% at +2, **17% at +3 or more**; 0 at -4. Hit subtracts; no 1% floor | SOURCED-SIM (code; the "no floor" comment cites no note) | `sim/core/target.go:557-564`; `spell_result.go:336-345` | notes/07:182 "Does 1% always miss? Unknown" -> "The simulator models no floor; unmeasured." README:35 right |
| His Shadow miss | Shadow Focus 5/5: 0% at +0 and +1, 1% at +2, 12% at +3. Holy spells (Smite) get nothing from it | SOURCED-GAME + SOURCED-SIM; rank MEASURED | curve 15260; talents sync | The "+1 level costs 6.1% XP/h" in the model cannot come from spell miss (0% either way); it is mob health and damage, and wand miss |
| Resistance by level | "A target above the caster's level resists no more for its level." Average resist = R / (R + 8L + 19), a fit to logs; mobs in the logs so far show no resistance | SOURCED-SIM (EV-0091 fit; EV-0142 logs) | `sim/core/spell_resistances.go:74-83` | notes/07:71 partial-resist table: superseded by EV-0142 |
| Binary Shadow spells | A spell is all-or-nothing when its damage row also carries a non-damage aura, interrupt, dummy, script effect or energize: Mind Flay (slow), **Shadow Word: Death (script + dummy)**, Touch of Weakness. Mind Blast, Pain and Plague take partial resists (Plague's ticks at full resistance, Pain's at a tenth) | SOURCED-SIM (EV-0142, 213 logs) | EV-0142 claim | - |
| Hardcast pushback | First hit +1.0 s, then 0.8, 0.6, 0.4, 0.2, each capped at the time already cast. Periodic damage and avoided attacks push nothing | SOURCED-SIM (EV-0240, measured: 177 of 299 one-hit casts fit 1.0 s only, none 0.5 s only) | EV-0240:3-6, 27-37 | notes/07:206 "no figures" -> these |
| Heals miss or resist | The simulator's heal outcome has no hit roll at all; no evidence note counts a missed heal | SOURCED-SIM (code reading) | `sim/core/spell_outcome.go:150-161` | - |
| Threat from healing | 0.5 threat per point actually healed, split between the enemies in combat; paladin Holy Light and Flash of Light measured at 0.25, "half the rate of other heals" (in-game test, no counts recorded). Holy Binding's heal makes none (tooltip). Silent Resolve -30% | SOURCED-SIM (constant; weak: EV-0057/0058 have no counts) | `sim/core/health.go:11-12`; EV-0057 | notes/07:209 "Healing threat ... unknown" -> this, marked weak |
| Global cooldown | 1.5 s on every priest row except Inner Focus, Power Infusion and Shoot | SOURCED-GAME | `GCDMs` per row | - |

### 1f. Dispels and the raid debuff table

| Gap | Answer | Grade | Evidence |
|---|---|---|---|
| What a priest removes | Dispel Magic rank 1 (level 18): 1 effect; rank 2 (36): 2 effects; friend's harmful or enemy's helpful; 18% of base mana. Cure Disease (14): 1 disease, 15% of base mana. Abolish Disease (32): 1 now and 1 every 5 s for 20 s, 15% of base mana. All castable in Shadowform. No curse or poison removal exists in the priest's ladder list | SOURCED-GAME | rows 527, 988, 528, 552; `sim/priest/spell_data_auto_gen.go` |
| README section 10, the rows marked B | **Not answerable locally**: boss spells are not in the store (it has "Mark of Chaos" 440925 and "Bloom" 1328621 only, neither the raid's). The tooltip text on disk supports four of the B types by wording: Ruination 1272973 "a powerful curse"; Enfeeble 1288558 "a deadly curse"; Bloom 1288559 "a poison"; Mark of Doom 1295704 "the curse". It gives no type for Umbral Mark, Mycosis, Fel Kindling, Arcane Bloom, Curse of the Mountain, Poison Spear, Tortured Mind, Wither, Mass Insect Swarm, Dreadful Screech, Malignancy | STILL UNKNOWN for the dispel type; wording SOURCED-GAME | tooltips_extra.json ids in section 5 |
| One correction to that table | tooltips_extra.json 1271352 "Umbral Mark": **Shadow** damage every 3 s, and removal forms "a black hole" that pulls players in. 1294874 is a second "Umbral Mark" row carrying Lunar Mark's text | SOURCED-GAME | tooltips_extra.json 1271352, 1294874 |

### 1g. Camping

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Sitting at a camp | Aura "Welcoming Campfire" (60 s): "Grants various camp benefits after 1 min spent sitting near the campfire. You may also craft using tradeskills, as long as you do not move." Its row breaks on one interrupt flag only (0x8). So the condition the data shows is **not moving for a minute within 20 yd**, not a sit animation | SOURCED-GAME (text); what flag 0x8 is called is my reading, so the sleeping bag case is not proven | tooltips_extra.json 1289723; row 1229739 `AuraInterrupt 0x8`, radius 20 | notes/10:88 check 2 stays, with: "the game's text says not moving is the condition" |
| Camp Tent | "Increases Rested Experience after **30 sec** spent resting near the tent. You may only gain this benefit once per hour." Lockout aura "Boosted Rest", 1 hour | SOURCED-GAME | tooltips_extra.json 1229487, 1229451 | README:207 add "30 seconds at the tent is enough" |
| How long a camp stands | Every feature and all three campfires: 15 minutes (`DurationMs 900000`). Campfire 5 min cooldown, features share a 1-hour cooldown | SOURCED-GAME | rows 1307223-1307259 | notes/10:21 "fire about 30 min, feature about 15 (U)" -> "both 15 minutes (game data)" |
| The buffs | "Boosted Stats" etc., 1 hour each (Fish Bowl 1230098 = +8% all stats); the wrapper "Camp Benefits" 1229741 cannot be cancelled | SOURCED-GAME | rows 1230098, 1230124, 1229718, 1230653, 1230587, 1229519, 1229513 | - |
| Raid door, battleground | **STILL UNKNOWN.** No evidence note or log mentions a camp buff inside a raid. Two hints only: the simulator offers the camp buffs as raid settings, and the world buffs that do fall off (Fengus' Ferocity 22817, Songflower 15366) carry a bit (`Attr[6] 0x800`) that no camp buff row has | STILL UNKNOWN | `sim/core/buffs/buffs_auto_gen.go:841-857`; rows above | README:212 stays. Check: sit at a camp, walk into the raid portal, look at the buff bar |
| Arcane Salvager | "enables more efficient disenchanting, and provides all the benefits of an Enchanted Lute"; may replace a Lute. No number in the tooltip or the row (effects are a game object and an area trigger) | STILL UNKNOWN (number) | tooltips.json 1307223; row 1307223 | notes/10 check 4 stays |
| Fishing Hut / Rack | Hut: "grants the ability to catch rare fish for 1 hour, provides Fishing Skill lures", plus the Fish Bowl's buff; Rack: "uncommon fish". A "Camper's Lure" row exists (1331725, a temporary enchant, 5 s cast). Which fish: not in the data | STILL UNKNOWN (which fish) | tooltips.json 1307246, 1307247; row 1331725 | notes/10 check 5 stays |
| Cozy Sleeping Bag | Item 211527 -> "Unroll Bag" (429961): 15 s cast, 1 hour cooldown. "Resting inside for at least one minute will provide a bonus to experience earned, stacking up to 3 times." The buff "Well-Rested" (429959) reads "Experience gains increased by N%" with N per stack not on disk | SOURCED-GAME | tooltips_extra.json 211527, 429961, 429959 | notes/09:80 confirmed for "3 stacks"; the 1% a stack is his own 3% measurement |
| Mistletoe | Item 21519 -> spell 26004 "Season's Greetings! Increase Spirit by 20!" (no duration on disk; row not in the store) | SOURCED-GAME (text); stacking with Divine Spirit STILL UNKNOWN | tooltips_extra.json 26004 | notes/09:87 |
| Sweetpaw Jam | Item 267341, requires level 55: restores 2,688 health over 30 s; Well Fed = +15% movement speed **in Hyjal** for 15 min. The text has no XP line | SOURCED-GAME | tooltips.json 1294006, 1294007 | notes/09:119 "stays unchecked" -> this. README:34 "Every Well Fed food gives +5% kill XP" is not shown by this food's text |

### 1h. Macros and interface (note 11)

| Gap | Answer | Grade | Evidence |
|---|---|---|---|
| Commands exist in Forever's client | `/cast`, `/use`, `/stopcasting`, `/cancelaura`, `/cancelform`, `/focus`, `/clearfocus`, `/stopmacro`, `/startattack`, `/castsequence`, `/castrandom`, `/click`, `/equip`, `/cancelqueuedspell`, `/target`, `/assist` are all registered | SOURCED-GAME | `/home/user/uisrc/Interface/AddOns/Blizzard_ChatFrameBase/Shared/SlashCommands.lua:13-70`; `CastSequenceManager.lua` |
| Cooldown Manager | The addon loads on Forever (`AllowLoadGameType: standard, camelot`) and its slash command is registered | SOURCED-GAME | `Blizzard_CooldownViewer/Blizzard_CooldownViewer.toc`; `SlashCommands.lua:170` |
| Self-cast key, target of target, mouseover cast | Self-cast and target-of-target settings are in the shared Combat panel. Mouseover cast is shown only if the client answers `IsMouseoverCastSupported()` and has the setting: decided in compiled code | SOURCED-GAME for the first two; STILL UNKNOWN for mouseover cast | `Blizzard_SettingsDefinitions_Frame/Combat.lua:31, 47-48, 116` |
| Spell queue window, cast on key down | No settings-panel entry for either loads on Forever (`AdvancedOptions.lua` is mainline only and no settings file names `SpellQueueWindow`). `ActionButtonUseKeyDown` is read by the action button code, so the setting may exist as a console variable | STILL UNKNOWN whether the variables exist; "no panel option" SOURCED-GAME | `Blizzard_SettingsDefinitions_Frame/*.toc:35`; grep of the folder |
| Conditionals: `[@mouseover,help,nodead]`, `[mod:shift]`, `[nomod]`, `[harm]`, `[exists]`, `[@focus]`, `[channeling:Mind Flay]`, `[known:]`, and the `!Shoot` prefix | Parsed in the client's compiled code; the interface source holds no list. Cannot be confirmed or refuted locally | STILL UNKNOWN | no conditional list in `Interface/` |
| Inner Focus + heal in one press | Works by the data: Inner Focus has no global cooldown. Same for Power Infusion + cast | SOURCED-GAME | rows 14751, 10060 |
| Macros in our notes that would not work | None is refuted by the data. Three depend on unconfirmed client behaviour: `/cast !Shoot` (notes-minmax/11:228), `/stopmacro [channeling:Mind Flay]` (:257), and the Dark Sacrifice + food rider (:295-297). One is misleading as written: `/cancelaura Shadowform` + Flash Heal (:273-275) costs 40% of base mana and a global cooldown to undo, and a Shield, a bandage or a potion needs no form change | mixed, as above | - |
| A fixed lower rank in a macro | not answerable locally | STILL UNKNOWN | - |

---

## 2. Per-rank tables (game data; "at L" = caster level; values grow by the per-level amount from the learn level to the cap shown)

### 2a. Dark Sacrifice (Undead priest; 5 ticks every 3 s; mana returned = health spent + Spirit; 10 min cooldown)

| Rank | Id | Learned | Health a tick at learn level | Per level | Capped at | Total at learn level | Total at cap |
|---|---|---|---|---|---|---|---|
| 1 | 1277324 | 20 | 80 | +1 | 28 | 400 | 440 |
| 2 | 1277325 | 30 | 136 | +1 | 38 | 680 | 720 |
| 3 | 1277326 | 40 | 196 | +1 | 48 | 980 | 1,020 |
| 4 | 1277327 | 50 | 258 | +1 | 58 | 1,290 | 1,330 |
| 5 | 1277328 | 60 | 320 | +1 | 68 | 1,600 | 1,640 (level 68) |

Rank 4 by his level: 53: 1,305; 54: 1,310; 55: 1,315; 56: 1,320; 57: 1,325; 58-59: 1,330. Rank 5 at 60: 1,600.
(The three figures in our notes, 400/680/980/1,290/1,600, "1,330" and "1,640", are the learn-level column, rank 4's
cap and rank 5's level-68 cap.)

### 2b. Shadow damage spells (mana before Shadowform's 50% and talents)

**Mind Blast** (1.5 s cast, 8 s cooldown, 30 yd, 42.9%)

| Rank | Id | Level | Mana | Average at learn level | Per level (to) | Range at the cap (the tooltip) |
|---|---|---|---|---|---|---|
| 1 | 8092 | 10 | 50 | 39 | 0.6 (15) | 40-44 |
| 2 | 8102 | 16 | 80 | 68 | 0.9 (21) | 70-75 |
| 3 | 8103 | 22 | 110 | 101 | 1.1 (27) | 103-110 |
| 4 | 8104 | 28 | 150 | 151 | 1.4 (33) | 154-162 |
| 5 | 8105 | 34 | 185 | 196 | 1.6 (39) | 198-210 |
| 6 | 8106 | 40 | 225 | 258 | 1.9 (45) | 259-276 |
| 7 | 10945 | 46 | 265 | 324 | 2.1 (51) | 325-344 |
| 8 | 10946 | 52 | 310 | 405 | 2.4 (57) | 406-428 |
| 9 | 10947 | 58 | 350 | 485 | 2.6 (63) | 477-503 at 60 |

(The row's base is the average; the roll spreads half the row's variance either side. Rank 8 at 53 averages 407:
about 396-419.)

**Shadow Word: Death** (instant, 18 s cooldown, 30 yd, 42.9%; backlash 30% of his maximum health if the target lives)

| Rank | Id | Level | Mana | Average at learn level | Per level (to) | Range at the cap (the tooltip) |
|---|---|---|---|---|---|---|
| 1 | 1309595 | 32 | 175 | 295 | 1.5 (37) | 294-311 |
| 2 | 1309633 | 40 | 205 | 370 | 1.9 (45) | 368-391 |
| 3 | 1309635 | 48 | 250 | 403 | 2.2 (53) | 402-426 (his, at 53) |
| 4 | 1309636 | 56 | 340 | 448 | 2.5 (61) | 444-472 at 60 |

**Mind Flay** (channel 3 s, 3 ticks, 20 yd, 50% slow, 16.7% a tick; ticks 1 : 1.35 : 1.82 with Improved Mind Flay 2/2)

| Rank | Id | Level | Mana | A tick | 3 ticks plain | 3 ticks at 2/2 |
|---|---|---|---|---|---|---|
| 1 | 15407 | 20 | 45 | 21 | 63 | 88 |
| 2 | 17311 | 28 | 70 | 34 | 102 | 142 |
| 3 | 17312 | 36 | 100 | 51 | 153 | 213 |
| 4 | 17313 | 44 | 135 | 75 | 225 | 313 |
| 5 | 17314 | 52 | 165 | 98 | 294 | 409 |
| 6 | 18807 | 60 | 205 | 130 | 390 | 543 |

**Devouring Plague** (instant, 24 s cooldown, 24 s, 8 ticks, 30 yd, 10% a tick, heals him)

| Rank | Id | Level | Mana | A tick | Total |
|---|---|---|---|---|---|
| 1 | 2944 | 20 | 215 | 16 | 128 |
| 2 | 19276 | 28 | 350 | 29 | 232 |
| 3 | 19277 | 36 | 495 | 43 | 344 |
| 4 | 19278 | 44 | 645 | 61 | 488 |
| 5 | 19279 | 52 | 810 | 82 | 656 |
| 6 | 19280 | 60 | 985 | 106 | 848 |

How Shadowform's -50% and Devouring Contagion's -50% combine (to 25% or to 0) is two different aura types; the
simulator multiplies them. Not measured.

### 2c. Power Word: Shield (instant, 4 s cooldown, 30 s, Weakened Soul 15 s, 10% coefficient)

| Rank | Id | Level | Mana | Absorb at learn level | Per level (to) | At cap |
|---|---|---|---|---|---|---|
| 1 | 17 | 6 | 45 | 57 | 1.0 (11) | 62 |
| 2 | 592 | 12 | 80 | 112 | 1.6 (17) | 120 |
| 3 | 600 | 18 | 130 | 200 | 2.1 (23) | 211 |
| 4 | 3747 | 24 | 175 | 294 | 2.6 (29) | 307 |
| 5 | 6065 | 30 | 210 | 378 | 3.0 (35) | 393 |
| 6 | 6066 | 36 | 250 | 478 | 3.4 (41) | 495 |
| 7 | 10898 | 42 | 300 | 564 | 3.6 (47) | 582 |
| 8 | 10899 | 48 | 355 | 680 | 3.9 (53) | 700 |
| 9 | 10900 | 54 | 425 | 801 | 4.2 (59) | 822 |
| 10 | 10901 | 60 | 500 | 928 | 4.3 (65) | 928 at 60 |

At 53 his rank 8 absorbs 700.

### 2d. Prayer of Mending, Penance, Divine Spirit, Inner Fire

| Spell | Rank: level, mana, value |
|---|---|
| Prayer of Mending (10 s cooldown, 5 heals, 42.9% each) | 1 (401859): 40, 210, 172 a heal. 2 (1240826): 50, 305, 298. 3 (1240827): 60, 390, 413 |
| Penance (12 s cooldown, 3 bolts, 19% each) | 1 (402174): 30, 150, 260 heal / 45 damage a bolt. 2 (1240720): 40, 220, 409 / 53. 3 (1240721): 50, 270, 547 / 72. 4 (1316995): 60, 385, 850 / 92 |
| Divine Spirit (1 hour) | 1 (14752): 30, 285, +17. 2 (14818): 40, 420, +23. 3 (14819): 50, 785, +33. 4 (27841): 60, 970, +40. Prayer of Spirit (27681): 1,940, +40, Sacred Candle |
| Inner Fire (10 min, 20 charges) | 1 (588): 12, 30, 315 armor. 2 (7128): 20, 65, 495. 3 (602): 30, 105, 720. 4 (1006): 40, 165, 945. 5 (10951): 50, 235, 1,170. 6 (10952): 60, 315, 1,395 |
| Fade (30 s cooldown, 10 s) | 8: 40 mana; 20: 75; 30: 125; 40: 175; 50: 225; 60: 275 |

### 2e. Touch of Weakness (his racial; 10-minute buff, one charge; 10.7% coefficient; the debuff lasts 2 min)

| Rank | Id | Level | Mana | Shadow damage | Attacker's attack power |
|---|---|---|---|---|---|
| 1 | 2652 | 10 | 25 | 8 | -43 |
| 2 | 19261 | 20 | 45 | 12 | -57 |
| 3 | 19262 | 30 | 75 | 18 | -85 |
| 4 | 19264 | 40 | 105 | 28 | -106 |
| 5 | 19265 | 50 | 145 | 40 | -155 |
| 6 | 19266 | 60 | 195 | 56 | -204 |

### 2f. Talents, every rank (game curves)

| Talent | Ranks |
|---|---|
| Shadow Focus | +1 / 2 / 3 / 4 / 5% Shadow hit |
| Blackout | 2 / 4 / 6 / 8 / 10% to stun 3 s |
| Spirit Tap | 20 / 40 / 60 / 80 / 100% chance; +100% Spirit and 50% regeneration while casting, 15 s |
| Improved Mind Blast | -0.5 / 1 / 1.5 / 2 / 2.5 s cooldown |
| Improved Shadow Word: Pain | +3 / 6 s |
| Shadow Reach | +10 / 20% range of offensive Shadow spells |
| Improved Psychic Scream | -2 / 4 s cooldown |
| Improved Mind Flay | each tick +18 / 35% over the one before |
| Dark Inspiration | +3 / 6 / 9 / 12 / 15% Spirit, he and his party, 10 s |
| Shadow Weaving | 33 / 67 / 100% chance; +3% his Shadow damage on the target, 5 stacks, 15 s |
| Devouring Contagion | -25 / 50% Plague mana; jumps to 2 enemies within 5 / 10 yd |
| Early Demise | +15 / 30% Death crit at or under 20% health |
| Darkness | +2 / 4 / 6 / 8 / 10% Shadow damage |
| Twilight Focus | 23 / 47 / 70% no pushback |
| Improved Renew | +5 / 10 / 15% |
| Holy Specialization | +1 / 2 / 3 / 4 / 5% Holy crit |
| Spell Warding | -2 / 4 / 6 / 8 / 10% spell damage taken |
| Divine Fury | -0.1 / 0.2 / 0.3 / 0.4 / 0.5 s |
| Blessed Recovery | heals 8 / 17 / 25% of a crit or a hit over 30% of his health, over 6 s |
| Inspiration | +8 / 17 / 25% armor, 15 s |
| Holy Reach | +10 / 20% |
| Improved Healing | -5 / 10 / 15% mana |
| Searing Light | +2 / 5% Holy damage; 5 / 10% a Holy Fire tick for a free Holy Nova |
| Holy Binding | 50% |
| Litany of Light | 5 / 10% of base cost |
| Spiritual Guidance | healing 5 / 10 / 15 / 20 / 25%, damage 1 / 3 / 5 / 6 / 8% of Spirit |
| Spiritual Healing | +3 / 7 / 10% |
| Power in Light | +2 / 4 / 6 / 8 / 10% Smite and Penance damage on a target with his Holy Fire or Pain |
| Wand Specialization | +13 / 25% |
| Twin Disciplines | +1 / 2 / 3 / 4 / 5% instant spells |
| Silent Resolve | -10 / 20 / 30% threat; -5 / 10 / 15% Stun, Fear, Silence duration |
| Holy Precision | +6 / 12 / 18% Holy hit |
| Mental Strength | +2 / 4 / 6 / 8 / 10% Intellect |
| Martyrdom | 50 / 100% |
| Mental Agility | -3 / 7 / 10% |
| Improved Power Word: Shield | +7 / 14 / 20% |
| Meditation | 17 / 33 / 50% |
| Improved Inner Fire | +15 / 30 / 45% armor, +4 / 8 / 12 charges |
| Improved Mana Burn | -0.5 / 1.0 s |
| Renewed Hope | +2..10% crit on a target with Weakened Soul, and -1..5 s of it |
| Divine Aegis | 5 / 10 / 15% of a critical heal as a shield, cap 20 x level, 12 s |

His synced builds (MEASURED, `wowgold quests --json`, talents field, Dec 25): Holy group: Meditation 3, Mental
Strength 5, Twin Disciplines 5; Divine Fury 5, Holy Binding 1, Holy Nova 1, Holy Specialization 1, Improved Healing 3,
Improved Renew 3, Inspiration 3, Litany of Light 2, Prayer of Mending 1, Spirit of Redemption 1, Spiritual Guidance 5,
Spiritual Healing 3, Twilight Focus 3; one point free. Shadow group (active): Inner Focus 1, Meditation 3, Mental
Strength 5, Twin Disciplines 5; Blackout 1, Dark Inspiration 3, Darkness 5, Devouring Contagion 2, Improved Mind
Flay 2, Improved Shadow Word: Pain 2, Mind Flay 1, Shadow Focus 5, Shadow Weaving 3, Shadowform 1, Silence 1, Spirit
Tap 5, Vampiric Embrace 1.

---

## 3. Wrong facts found

1. **Dark Sacrifice "1,640 health ... (T)"** (notes-minmax/11:291, :355): 1,640 is rank 5 at level 68. He spends
   1,305 at 53. README:47's "1,330" is true only from 58.
2. **shadow_model.py assumes Wand Specialization 2/2** (`wand_spec=1.25`, line 111; "Wand (Glowstar Rod, Wand Spec)
   60.0 / 62.5 dps" in notes-minmax/04:60, :308 and 13:996): his synced Shadow build has no point in it. Wand dps is
   overstated by 25% everywhere the model compares a wand with a cast.
3. **shadow_model.py `meditation=0.0`** (line 112): his Shadow build has Meditation 3/3. And line 259 takes
   `max(Spirit Tap, Meditation)` where the simulator adds them.
4. **shadow_model.py Dark Inspiration `spi *= 1.15`** (line 256): he has 3/5, so 1.09. README:53 says "+15%" too.
5. **Improved Mind Flay "Blizzard's 18/25%" judged better supported** (notes/07 contradictions): the game curve is
   18 / 35.
6. **Improved Inner Fire "+15% armor and 4 charges"** (notes/07:87): that is one rank of three.
7. **"Spirit Tap restores mana on a killing blow"** (notes/09:66, a guide's wording): it gives no mana.
8. **Camp "fire stands about 30 min"** (notes/10:21): 15 minutes, like the features.
9. **notes-minmax/11:278**: Shield in Shadowform is not unknown; it is allowed, and Renew is not.
10. **Sweetpaw Jam** (repo line quoted in notes/09:119, "Well Fed, +5% kill XP"): its own text gives health and Hyjal
    run speed only.
11. **The simulator's own comment** on Litany of Light says 20% (`talents_holy.go:211`); the game curve is 5 / 10%.
    Our README is right; do not copy the comment.
12. **Shadowform's price was missing from the play advice**: it costs 40% of base mana to re-enter.

## 4. Changes to advice

1. **Rerun the Shadow model with his real talents** (no Wand Specialization, Meditation 3/3 added to Spirit Tap, Dark
   Inspiration 9%). Direction: wand worth 20% less, casting sustained longer, so "cast to the kill" gains further over
   wand-heavy play. Size: unknown until rerun (model output).
2. **Shield before Mind Flay whenever a mob is on him**: every landed hit removes a tick, the 44% tick first
   (SOURCED-SIM, measured on druids; README already says so, keep it at the top of the rotation).
3. **Do not leave Shadowform to heal while questing**: Shield, a bandage, a potion, Dark Sacrifice and (if it works)
   Cannibalize all work in form; re-entering costs 40% of base mana and a global cooldown (SOURCED-GAME).
4. **Dark Sacrifice is 1,305 + Spirit mana at 53**, cannot be cancelled, and is a Magic effect: use it at the start of
   a rest with over 1,400 health, not in a fight he might lose (SOURCED-GAME).
5. **A third point for his free Holy point**: nothing here changes the reference's order; note that Inner Focus's
   crit does not reach Renew or Shield, and Improved Healing does not cut Flash Heal.
6. **Wand choice in Shadowform**: by the data only a Shadow wand gets Shadowform's and Darkness's +10% each (+21%),
   so at equal dps prefer the Shadow one; unmeasured, check before paying more for it.
7. **After a cast the next wand shot is a full wand speed away** (simulator), so a single wand shot between casts is
   worth less than its dps suggests; wand in runs, not single shots (SOURCED-SIM, code only).
8. **Touch of Weakness (rank 5: 145 mana, about 72 in Shadowform)** is his and no note uses it: 10 minutes, one
   charge, 40 + 10.7% of spell power to the first mob that hits him and -155 attack power on it for 2 minutes.
   Worth it only on long fights (elites, dungeon pulls he tanks by accident); size unmeasured.
9. **Vampiric Embrace lasts 30 s with a 30 s cooldown and costs 20 in Shadowform**: on a questing mob that dies in
   15 s it also guarantees Spirit Tap even when someone else lands the kill (SOURCED-GAME).
10. **Camp**: 30 seconds at a tent is enough; a minute without moving for the rest; a camp is gone after 15 minutes,
    so sit at once when he sees one.

## 5. In-game checks only he can do (each under a minute)

1. **Cannibalize in Shadowform**: in Shadowform, kill a humanoid, press Cannibalize. Does the channel start?
2. **Cannibalize with food**: sit, start eating, press Cannibalize. Do both keep ticking? Then the other order.
3. **Loot then Cannibalize**: loot a corpse empty, press Cannibalize.
4. **Wand timing**: cast Mind Blast, press Shoot the moment it lands, count to the first shot (half a second, or the
   wand's speed on its tooltip?).
5. **Shadow wand in Shadowform** (only with a Shadow wand): shoot the same mob five times in and out of form and read
   the hits.
6. **`/cast !Shoot`**: press the macro twice while wanding. Does the wand keep firing?
7. **`/stopmacro [channeling:Mind Flay]`**: press the Mind Flay macro mid-channel. Does the channel restart?
8. **Dark Sacrifice + food macro**: out of combat at full health, press it. Does the food buff survive the first tick?
9. **Shadowform's tooltip**: hover Shadowform and read the mana cost (this is 40% of his base mana at 53).
10. **Litany of Light**: cast Greater Heal, then Renew, and read the blue "+N mana" in the combat text; then Flash
    Heal rank 7 after rank 6.
11. **Camp buff at a raid door or battleground gate**: look at the buff bar before and after zoning in.
12. **Sleeping bag by a fire**: unroll the bag within 20 yd of a campfire with a feature, lie in it a minute, check
    for both buffs.

## 6. TOOLTIPS WANTED (for the lead; what to read)

- 20577 Cannibalize: nothing more to read on a tooltip; the spell page's flags would answer Shadowform, and Wowhead's
  spell pages are blocked. The in-game check is quicker.
- Spell pages ("Dispel type" row) for README section 10's B rows: 1271352 Umbral Mark, 1258971 Mycosis, 1290729 and
  1313151 Fel Kindling, 1291142 Arcane Bloom, 1313153 Curse of the Mountain, 1294189 Poison Spear, 1289435 Tortured
  Mind, 1288560 Wither, 1288559 Bloom, 1288558 Enfeeble, 1289133 Mass Insect Swarm, 1269585 Dreadful Screech,
  1269624 Malignancy, 1272973 Ruination.
- 429959 Well-Rested: the percent per stack. 26004 Mistletoe: the duration.
- 15290 Vampiric Embrace's heal and 401863 Prayer of Mending's heal (the simulator lacks both rows): read whether
  either says "generates no threat".

## 7. Config and code corrections in /home/user/wowgold (describe only)

| File | Field / line | Old | New | Grade |
|---|---|---|---|---|
| `research/priest/notes-2026-12-25-minmax/model/shadow_model.py` | `wand_spec` (line 111) | 1.25 | 1.0 (no Wand Specialization in his synced Shadow build) | MEASURED |
| same | `meditation` (line 112) | 0.0 | 0.5 | MEASURED + SOURCED-GAME |
| same | line 259 `rate *= max(0.5 if tap else 0.0, c["meditation"])` | larger of the two | `min(1.0, (0.5 if tap else 0.0) + c["meditation"])` | SOURCED-SIM (code) |
| same | line 256 `spi *= 1.15` | 15% | 1.09 (Dark Inspiration 3/5) | MEASURED + SOURCED-GAME |
| same | line 448 `self.step(0.5)` before wanding | 0.5 s | `max(0.5, wand speed since the last cast)`; needs the wand's speed as an input | SOURCED-SIM (code only) |
| same | Dark Sacrifice, if modelled | 1,330 or 1,640 | 1,305 at 53, +5 a level to 1,330 at 58, 1,600 at 60 | SOURCED-GAME |
| `research/priest/README.md` | :47-48 Dark Sacrifice | "1,330 ... 1,600 in the simulator's data and 1,640 on an older tooltip copy" | the sentence in table 1b | SOURCED-GAME |
| same | :53 Dark Inspiration | "+15% Spirit" | "+9% at his 3/5 (15% at 5/5)" | MEASURED |
| same | :189 wands | "half a second standing still (one guide)" | the sentence in table 1e | SOURCED-SIM |
| same | :238 check 6, :239 check 7 | open | stay open; add checks 2-8 of section 5 | - |
| same | section 2 | no Touch of Weakness line; no "what works in Shadowform" line | add both (tables 1a, 2e) | SOURCED-GAME |
| `research/priest/notes-2026-12-25/10-camping.md` | :21 | "fire about 30 min ... (U)" | "fires and features both stand 15 minutes (game data)" | SOURCED-GAME |
| `research/priest/notes-2026-12-25-minmax/11-macros-addons-play.md` | :278, :288, :291, :351, :361, :70, :378 | unknowns | the answers in tables 1a-1d, 1h | as graded |

Not mine to fix but seen while reading the sync: `sync/acct-*/WowGold.lua` holds repeated `uiErrors` entries,
"WowGold.lua:776: attempt to index local 'msg' (a secret string value, while execution tainted by 'WowGold')" on
`CHAT_MSG_SYSTEM`. The addon's system-message handler is failing in his client.
