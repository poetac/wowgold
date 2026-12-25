# 16: Talents, consumables and rotations as the Forever simulator codes them (agent 16, 2026-12-25)

**Source.** Everything here is from `github.com/wowsims/forever` at commit `81ff9b7` (Dec 24, 2026 23:26 +0100), read
through the GitHub tools and through the copy of that same commit another agent had already fetched to
`/tmp/mm/15/dl/repo` (HEAD checked: `81ff9b7f0892...`). No web page was fetched. Paths below are in that repository:
`https://github.com/wowsims/forever/blob/81ff9b7/<path>`.

**Grades.** **B-sim** = the simulator's code or its data generated from the game files (`assets/database/db.json`,
`assets/database/tooltips.json`, `sim/core/spelldata/spells_auto_gen.go`). The generated tooltips and spell rows are a
dump of the client's own files at the simulator's last regeneration, so they are closer to a tooltip than a guide is,
but I did not read them in the game or on Wowhead: they stay B-sim. **B-measured** = an evidence note (`docs/evidence/EV-*.md`)
with a stated measurement. **B-ruling** = a rule the simulator's owner set (`docs/rulings/R-*.md`), usually after an
in-game check without a log. **calc** = my arithmetic. **OWN** = his snapshot (`/tmp/mm/snapshot.md`).

Files read: `proto/priest.proto`; `ui/sim/talents/trees/priest.json`; `sim/priest/talents_discipline.go`,
`talents_holy.go`, `talents_shadow.go`, `priest.go`, `spell_data_auto_gen.go`, `mind_flay.go`, `renewed_hope.go`,
`dark_sacrifice.go`, `shadow_word_death.go`, `devouring_plague.go`, `prayer_of_mending.go`, `penance.go` (comments),
`healer/healer.go`, `healer/healer_test.go`, `healer/TestHealerPriest.results`, `TestShadowPriest.results`;
`ui/specs/priest/dps/presets.ts`, `dps/defaults.siml`, `healer/presets.ts`, `healer/spec.ts`,
`healer/builds/holy_testing.build.json`, `disc_testing.build.json`; `sim/core/mana.go`; `docs/consumables.md`;
`docs/rulings/R-0015, R-0025, R-0026, R-0036, R-0053, R-0054`; `docs/evidence/EV-0185, EV-0242 (head), EV-0243 (head),
EV-0253, EV-0329 (head)`; the consumables, tooltips and spell rows in the three data files. Scratch: `/tmp/mm/16/`
(`talents.txt` = every talent's per-rank text; `consumables.txt` = all 360 non-explosive consumables with stats and
groups; `tree.py` = the tree and a build checker).

---

## 1. The definitive talent tree (52 talents: Discipline 18, Holy 17, Shadow 17)

Layout from `ui/sim/talents/trees/priest.json` (rows and columns are 1-based here); the field order of
`proto/priest.proto` is the same order. A row opens at 5 x (row - 1) points in the tree. **Each talent is one spell id
with a rank curve** (the store has `Talent(id, ranks)`, not a spell per rank); Blackout is the one exception (five
spells 15268, 15323, 15324, 15325, 15326). Values are the per-rank tooltip text in `tooltips.json` and the rank curves
in `spells_auto_gen.go`; where the code applies them differently it says so. All **B-sim**.

"vs 02" column: **=** the same as note 02's table; **new** = note 02 had no value; **differs** = corrected here.

### Discipline
| R | C | Talent (spell id) | Max | Per rank, as the data states it | Needs | vs 02 |
|---|---|---|---|---|---|---|
| 1 | 1 | Power in Light (1309969) | 5 | Smite and Penance +2/4/6/8/10% damage on targets with his Holy Fire or Shadow Word: Pain | | = |
| 1 | 2 | Wand Specialization (14524) | 2 | wand damage +13% / +25% (not physical wands) | | new step |
| 1 | 3 | Twin Disciplines (1225132) | 5 | +1% a rank to damage and healing of instants. **Which spells: section 2.5** | | = , scope new |
| 2 | 1 | Silent Resolve (14523) | 3 | threat of his spells -10/20/30%; Stun, Fear, Silence on him 5/10/15% shorter | | = |
| 2 | 2 | Holy Precision (1309957) | 3 | Holy hit +6/12/18% | | = |
| 2 | 3 | Mental Strength (18551) | 5 | total Intellect +2/4/6/8/10% (the code's "+3% per rank" comment is stale; the curve is 2%) | | = |
| 2 | 4 | Martyrdom (14531) | 2 | 50% / 100% chance of Focused Casting for 6 s after a melee or ranged crit on him (no pushback, +20% interrupt resistance). Not modelled | | = |
| 3 | 1 | Mental Agility (14520) | 3 | cost of Smite, Holy Fire and instants -3/7/10% | | new step |
| 3 | 2 | Inner Focus (14751) | 1 | next spell free, +25% crit if it can crit. **3 min cooldown**, which starts when the buff is used or runs out (R-0015) | | cooldown new |
| 3 | 3 | Improved Power Word: Shield (14748) | 3 | absorb +7/14/20% | | new step |
| 3 | 4 | Meditation (14521) | 3 | 17/33/50% of mana regeneration while casting | | new step |
| 4 | 1 | Improved Inner Fire (14747) | 3 | armor +15/30/45%, charges +4/8/12 | | new step |
| 4 | 2 | Improved Mana Burn (14750) | 2 | cast time -0.5 / -1.0 s | | = |
| 4 | 3 | Soul Warding (402000) | 1 | Shield cooldown -4 s (4 s base, so none), Shield cost -60% | Imp. Shield 3/3 | = |
| 5 | 2 | Penance (402174) | 1 | grants Penance, 4 ranks (2.3) | | ranks new |
| 5 | 3 | Renewed Hope (425280) | 5 | Flash Heal, Lesser Heal, Heal, Greater Heal, Penance: +2/4/6/8/10% crit on a target with Weakened Soul, and each cast cuts Weakened Soul by 1/2/3/4/5 s | Soul Warding | = |
| 6 | 3 | Divine Aegis (431622) | 3 | non-periodic crit heal shields for 5/10/15% of the heal, 12 s, cap 20 x his level; stacks up to the cap | | = |
| 7 | 2 | Power Infusion (10060) | 1 | +20% spell damage and healing for 15 s on the target **and on him**. **3 min cooldown, 20% of base mana, 30 yd** | Penance | cooldown, cost new |

### Holy
| R | C | Talent (spell id) | Max | Per rank | Needs | vs 02 |
|---|---|---|---|---|---|---|
| 1 | 1 | Twilight Focus (14913) | 3 | 23/47/70% chance to lose no cast time when hit | | new step |
| 1 | 2 | Improved Renew (14908) | 3 | Renew +5/10/15% | | = |
| 1 | 3 | Holy Specialization (14889) | 5 | Holy crit +1% a rank | | = |
| 2 | 2 | Spell Warding (27900) | 5 | spell damage taken -2% a rank | | = |
| 2 | 3 | Divine Fury (18530) | 5 | Smite, Holy Fire, Heal, Greater Heal cast -0.1 s a rank | | = |
| 3 | 1 | Holy Nova (15237) | 1 | grants Holy Nova (6 ranks: 20, 28, 36, 44, 52, 60) | | = |
| 3 | 2 | Blessed Recovery (27811) | 3 | after a crit on him or a hit over 30% of his health: heals 8/17/25% of it over 6 s; a refresh carries the rest over. Not modelled | | new step |
| 3 | 4 | Inspiration (14892) | 3 | non-periodic crit heal: target armor +8/17/25% for 15 s | | new step |
| 4 | 1 | Holy Reach (27789) | 2 | Smite and Holy Fire range, Prayer of Healing and Holy Nova radius +10/20% | | = |
| 4 | 2 | Improved Healing (14912) | 3 | Lesser Heal, Heal, Greater Heal, Penance, Prayer of Mending cost -5/10/15% (not Flash Heal) | | = |
| 4 | 3 | Searing Light (14909) | 2 | Holy damage +2% / +5%; each Holy Fire tick 5/10% chance of a free Holy Nova | Divine Fury 5/5 | first rank new |
| 4 | 4 | Holy Binding (1328569) | 1 | Flash Heal on someone else heals him for 50% of it (the share already carries his healing bonuses), no threat | | = |
| 5 | 1 | **Litany of Light** (1317006) | 2 | **5% / 10%** of the spell's base cost back when the previous heal was a different spell (2.1) | | settled |
| 5 | 2 | Spirit of Redemption (20711) | 1 | 15 s of free heals after death | | = |
| 5 | 3 | Spiritual Guidance (14901) | 5 | healing +5/10/15/20/25% of Spirit; spell damage +1/3/5/6/8% of Spirit | | damage steps new |
| 6 | 3 | Spiritual Healing (14898) | 3 | healing +3/7/10% | | new step |
| 7 | 2 | Prayer of Mending (401859) | 1 | grants Prayer of Mending, 3 ranks (2.4) | Spirit of Redemption | ranks new |

### Shadow
| R | C | Talent (spell id) | Max | Per rank | Needs | vs 02 |
|---|---|---|---|---|---|---|
| 1 | 1 | Shadow Focus (15260) | 5 | Shadow hit +1% a rank | | = |
| 1 | 2 | Blackout (15326 at 5/5) | 5 | Shadow damage spells 2% a rank to stun 3 s. Not modelled | | = |
| 1 | 3 | Spirit Tap (15270) | 5 | 20/40/60/80/100% chance, after a kill that gives XP, of +100% Spirit for 15 s and 50% regeneration while casting. A mob that dies under his Vampiric Embrace always gives it | | = |
| 2 | 1 | Improved Mind Blast (15273) | 5 | Mind Blast cooldown (8 s) -0.5 s a rank | | = |
| 2 | 3 | Improved Shadow Word: Pain (15275) | 2 | +3 / +6 s (18 s base) | | = |
| 2 | 4 | Shadow Reach (17322) | 2 | range of offensive Shadow spells +10/20% (Mind Flay 20 to 24 yd, the rest 30 to 36 yd) | | = |
| 3 | 2 | Improved Psychic Scream (15392) | 2 | Psychic Scream cooldown -2 / -4 s | Blackout 5/5 | = |
| 3 | 3 | Mind Flay (15407) | 1 | grants Mind Flay (6 ranks: 20, 28, 36, 44, 52, 60) | | = |
| 3 | 4 | **Improved Mind Flay** (1225139) | 2 | each tick does **18% / 35%** more than the one before (2.2) | Mind Flay | settled: 35% |
| 4 | 1 | Dark Inspiration (1326159) | 5 | Mind Blast landing, or Mind Flay's last tick: +3/6/9/12/15% Spirit for 10 s to him and his party | | = |
| 4 | 2 | Vampiric Embrace (15286) | 1 | 30 s on the target: party healed for 10% of his Shadow damage, he for 20%. 40 mana, 30 s cooldown | | cost, cooldown new |
| 4 | 3 | Shadow Weaving (15257) | 3 | 33/67/100% chance per Shadow damage spell: +3% Shadow damage the target takes from him, 15 s, 5 stacks | | = |
| 5 | 1 | Silence (15487) | 1 | silences 5 s, interrupts and locks 3 s. **45 s cooldown, 225 mana, 20 yd** | | cooldown new |
| 5 | 3 | Devouring Contagion (1309950) | 2 | Devouring Plague cost -25/50%; on the target's death it jumps to 2 enemies within 5 / 10 yd for the time left | | first rank new |
| 6 | 1 | Early Demise (1310076) | 2 | Shadow Word: Death +15/30% crit on targets at or below 20% health | | = |
| 6 | 3 | Darkness (15259) | 5 | Shadow damage +2% a rank | | = |
| 7 | 2 | Shadowform (15473) | 1 | Shadow damage +10%, Shadow spells cost 50% less, Shadow crits +100% bonus, physical damage taken -15%, no healing spells. 40% of base mana | Vampiric Embrace | = |

**Where the simulator disagrees with note 02's table: nowhere on a max-rank value.** The two "B1, disputed" rows are
settled the way note 02's newer dump read them (Improved Mind Flay 35%, Shadow Weaving 3%, Soul Warding 60%, Vampiric
Embrace 10% / 20%). What is new is every uneven per-rank step, every cooldown and cost note 02 listed as "not known",
the ranks of Penance and Prayer of Mending, and the three mechanics in section 2.

Three places where the simulator's own code and data disagree with each other (all stale comments, the data wins):
`TalentTreeSizes = {18, 17, 18}` in `priest.go` although Shadow has 17; the comment "+3% Intellect per rank" on Mental
Strength; the tier comments in `talents_discipline.go` (they put Improved Shield in tier 2 and Mental Strength in tier 4).

---

## 2. The disputed questions, settled from the code

### 2.1 Litany of Light: 5% at 1/2, 10% at 2/2 (B-sim)
- The spell's own row reads "20%" (its base points); the talent's rank curve is `{5, 10}` and the code uses the curve
  (`spellData.LitanyOfLight.EffectAt(1).FractionAt(rank)`). The per-rank tooltips read 5% and 10%. The 20% is the
  unranked text and is never what a player has. `sim/priest/talents_holy.go`, `spells_auto_gen.go` line 40732.
- **What counts as a heal** (`priestLitanyOfLightHeals`): Flash Heal, Lesser Heal, Heal, Greater Heal, Renew, Penance,
  Prayer of Healing, Prayer of Mending. **Power Word: Shield is not a heal** ("absorbs rather than heals"): it neither
  earns a refund nor changes what "the previous heal" was. Holy Nova is not on the list either.
- **Every rank of a spell is the same spell** ("one mask per spell, so every rank of a heal is the same previous heal").
  Heal rank 4 after Greater Heal rank 3 refunds; Greater Heal rank 1 after Greater Heal rank 3 does not.
- The refund is on cast completion, of the spell's **base** cost (before Improved Healing or Mental Agility), and the
  first heal of a fight earns nothing.
- This list is the simulator author's reading of the talent's proc flags (heal casts), not a log measurement: B-sim.
- calc: a priest who never casts the same heal twice in a row gets 10% of base cost back on every cast. With Improved
  Healing 3/3 a Greater Heal then costs 75% of base. Greater Heal, Shield, Greater Heal earns nothing; Greater Heal,
  Renew, Greater Heal earns twice.

### 2.2 Improved Mind Flay: 18% at 1/2, 35% at 2/2 (B-sim)
- Rank curve `{18, 35}` (`spells_auto_gen.go` line 40704); per-rank tooltips say 18% and 35%. The "20%" in the Nov 15
  Wowhead tooltip copy is again the spell's base points, not a rank.
- `mind_flay.go`: tick n is multiplied by ramp^(n-1). At 2/2: 1 : 1.35 : 1.8225 = 4.1725 against 3, **+39.1% Mind Flay
  damage**; the third tick is 43.7% of the channel. At 1/2: 1 : 1.18 : 1.392 = 3.572, +19.1%.
- Mind Flay per tick: rank 4 (44) 75, rank 5 (52) 98, rank 6 (60) 130, each + 16.7% of Shadow spell damage; 3 ticks in
  3 s; cost 135 / 165 / 205 (half in Shadowform). A tick takes the full Spell Piercing bonus (EV-0142 in the code).

### 2.3 Penance (B-sim; EV-0243 measured its +healing share)
| Rank | Level | Mana | Heal per bolt | Damage per bolt |
|---|---|---|---|---|
| 1 | 30 | 150 | 260 | 45 |
| 2 | 40 | 220 | 409 | 53 |
| 3 | 50 | 270 | 547 | 72 |
| 4 | 60 | 385 | 850 | 92 |
Three bolts (at once, at 1 s, at 2 s), each + **19% of healing power** (so 57% for the cast), 12 s cooldown, 40 yd on a
friend. So talentsforever's "850, three times" is **per bolt** at rank 4: 2,550 base before talents. At 53 he would
have rank 3: 1,641 base for 270 mana (230 with Improved Healing). Penance takes Spiritual Healing and Twin Disciplines
**added** together (EV-0243). Each bolt can crit and proc Divine Aegis and Inspiration; Renewed Hope's crit applies to
each bolt, and only the cast shortens Weakened Soul.

### 2.4 Prayer of Mending (B-sim; EV-0242 measured)
| Rank | Level | Mana | Heal |
|---|---|---|---|
| 1 | 40 | 210 | 172 |
| 2 | 50 | 305 | 298 |
| 3 | 60 | 390 | 413 |
Each + 42.9% of healing power; 10 s cooldown; 30 s on each holder. The aura has **5 charges and the simulator heals 5
times in all** (first target plus 4 jumps), not 6. Measured delays: 0.87 s from cast to first heal, 1.55 s between
heals when the raid is taking damage. A recast cancels the running chain (EV-0242). The heal takes Twin Disciplines
**and** Spiritual Healing (multiplied; EV-0242). Its cost takes both Improved Healing and Mental Agility.
calc at 53 with rank 2, 400 healing, Spiritual Healing 3/3, Twin 5/5: (298 + 172) x 1.10 x 1.05 = 543 a heal, 2,714 for
5 heals, for 305 mana (229 with Improved Healing 3/3 and Mental Agility 3/3).

### 2.5 Twin Disciplines: what "instant" means in the data (B-sim)
The tooltip formulas in `tooltips.json` name the talents that change each spell. Twin Disciplines is named on:
**Mind Flay, Shadow Word: Pain, Shadow Word: Death, Touch of Weakness, Renew, Holy Nova (both halves), Penance, Prayer
of Mending.** It is **not** named on Devouring Plague, Mind Blast, Power Word: Shield, Flash Heal, Heal, Greater Heal,
Prayer of Healing, Smite or Holy Fire. So:
- Shadow: +5% on Mind Flay, Pain and Death, which is most of his damage. Note 02 priced Twin at "+0.3% a point"
  assuming Mind Flay was excluded; with Mind Flay in, it is about **+0.7% damage a point** (calc: Mind Flay and Pain are
  roughly 70% of damage).
- Healing: +5% on Renew, Mending, Penance, Holy Nova. Nothing on Shield's absorb.
- Mental Agility is named on Shadow Word: Pain, Devouring Plague, Shield, Renew, Holy Nova, Prayer of Mending, Vampiric
  Embrace, Silence, Psychic Scream, Inner Fire, Fade, Dispel Magic, Smite, Holy Fire, Touch of Weakness, and the mana
  cost of Power Infusion and Shadowform. Not on Shadow Word: Death, Mind Flay or Penance.

### 2.6 Meditation with Spirit Tap: they add, capped at 100% (B-sim)
Both are the same aura type (`A_MOD_MANA_REGEN_INTERRUPT`, 50 each). The simulator adds every source into one share and
caps it at 1 (`mana.go`: `min(SpiritRegenRateCasting, 1)`, comment "the shares of spirit regen that continue while
casting add up to at most all of it"). So **Meditation 3/3 during Spirit Tap = full Spirit regeneration while casting**.
This is how the game engine sums this aura in every version the simulator team has modelled; it is not a Forever log
measurement. Spirit regeneration itself is measured (EV-0253, Blizzard's own character API, 12 characters):
**Spirit/4 a second up to 50 Spirit, 6.25 + Spirit/8 a second above 50.**
- calc, 200 Spirit, Spirit Tap up (400 Spirit): 56.25 mana a second. Spirit Tap alone lets 28.1 a second through while
  casting (422 in 15 s). With Meditation 3/3: 56.25 a second (**844 in 15 s**). Outside Spirit Tap, Meditation gives
  15.6 a second while casting.
- So note 02's open question ("42 to 180 mana a kill; the stacking question decides it") resolves to the upper end:
  Meditation is worth about 280 mana per Spirit Tap window per rank at 200 Spirit. **It is the best mana talent for
  Shadow questing as well as for Holy.**
- R-0036 (measured, EV-0107): mana comes in 100 ms ticks, and a paid channel (Mind Flay) holds "not casting" regen off
  until max(start + 5 s, end of channel).

### 2.7 The rest of the list
| Question | Answer (B-sim unless marked) |
|---|---|
| Shadow Weaving | 3% a stack, 5 stacks, 15 s; chance 33/67/100%; procs from Devouring Plague, Death, Pain, Mind Flay, Mind Blast landing (also from procs) |
| Spirit Tap | 20% a rank; +100% Spirit and 50% casting regen for 15 s; a target dying with his Vampiric Embrace on it always grants it, whoever lands the kill |
| Holy Binding | 50% of a Flash Heal cast on someone else, to him; only Flash Heal |
| Soul Warding | Shield cooldown 4 s to 0; cost -60% (rank 8, level 48: 355 to 142; rank 9, level 54: 425 to 170; rank 10: 500 to 200). Weakened Soul 15 s stays |
| Power Infusion | 3 min cooldown, 15 s, +20% damage and healing on target and priest, 20% of base mana |
| Inner Focus | 3 min cooldown from when the buff is spent (R-0015). In the Shadow rotation the simulator pairs it with Mind Flay (5.2) |
| Renewed Hope | 2% crit and 1 s off Weakened Soul per rank; needs Soul Warding |
| Divine Aegis | 5/10/15% of a non-periodic crit heal; cap 20 x level (1,060 at 53, 1,200 at 60); Penance bolts count; item heals do not |
| Early Demise | 15/30% crit for Death at or below 20% target health |
| Dark Inspiration | 3% Spirit a rank for 10 s, party-wide, from Mind Blast landing or the last Mind Flay tick (a cut channel gives nothing). Only the strongest copy applies on a player |
| Devouring Contagion | Plague cost -25/50%; jump to 2 enemies within 5/10 yd. Plague itself: **24 s cooldown, 24 s, 8 ticks, 10% of spell damage a tick**, heals him for the damage; rank 5 (52) 82 a tick for 810 mana, rank 6 (60) 106 for 985. Twin Disciplines does not apply to it |
| Shadow Word: Death | ranks at 32, 40, 48, **56**: 402-426 (rank 3, 250 mana) and 444-472 (rank 4, 340 mana), + 42.9% of spell damage, 18 s cooldown. Backlash 30% of his max health if the target lives |
| Dark Sacrifice (Undead) | ranks at 20/30/40/**50**/60: 440, 720, 1,020, **1,330**, 1,600 health over 15 s (5 ticks) for the same mana **plus his Spirit**; 10 min cooldown. (README says 1,640 at 60 from a tooltip; the simulator's data says 1,600: recheck in the client at 60) |
| Touch of Weakness (Undead) | rank 5 (50): 145 mana; rank 6 (60): 56 damage + 10.7%, attacker's attack power -204 for 2 min; 10 min buff |
| Divine Spirit | trained, not a talent: ranks at 30, 40, **50 (+33 Spirit)**, 60 (+40). Prayer of Spirit at 60 (+40) |
| Heal crit | 1.5 x the normal heal (EV-0243, median of 54 groups) |
| Downranking (EV-0243, B-measured, 727 points) | a heal rank keeps its +healing coefficient x clamp((32 + rank's max level - his level) / 20, 0.1, 1). Rank "max level" = its level + 5 for most heals. At 60: Heal 4 (max 39) keeps 55%, Flash Heal 5 (max 49) and Greater Heal 1 (max 45) keep 100% / 85%. At 53 everything from the last 21 levels is at full value |

Coefficients in the data (share of healing or spell damage): Flash Heal 42.9%, Heal and Greater Heal 85.7%, Lesser Heal
71.4%, Renew 20% a tick (5 ticks), Prayer of Healing 28.6%, Holy Nova 10.7%, Mind Blast 42.9%, Shadow Word: Pain 20% a
tick (6 ticks), Mind Flay 16.7% a tick. Ranks he gets from 54 to 60: Shield 9 (54), Smite 8 and Holy Fire 7 (54), Flash
Heal 7, Renew 9 and Death 4 (56), Greater Heal 4, Mind Blast 9 and Pain 8 (58), and at 60 Greater Heal 5, Renew 10,
Prayer of Healing 4 and 5, Mind Flay 6, Plague 6, Shield 10, Penance 4, Mending 3, Inner Fire 6, Holy Nova 6.

Spell rows that exist in the data but are **not** in the simulator's priest spellbook: "Binding Heal" (401937 and
1240772, a Season of Discovery leftover; the Holy test rotation still names it), Shadowfiend, Lightwell. Treat all three
as not available to players until his trainer shows them.

---

## 3. Builds

### 3.1 The simulator's presets, decoded (talent strings read in tree order; all pass the row gates)
| Preset | String | Points |
|---|---|---|
| **Holy** (healer default) | `00500502103-33505003030121531` | **16/35/0**. Disc: Twin Disciplines 5, Mental Strength 5, Mental Agility 2, Inner Focus 1, Meditation 3. Holy: Twilight Focus 3, Improved Renew 3, Holy Specialization 5, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1, Litany of Light 2, Spirit of Redemption 1, Spiritual Guidance 5, Spiritual Healing 3, Prayer of Mending 1 |
| **Disc** | `005005031330011531-335020030301` | **31/20/0**. Disc: Twin 5, Mental Strength 5, Mental Agility 3, Inner Focus 1, Improved Shield 3, Meditation 3, Soul Warding 1, Penance 1, Renewed Hope 5, Divine Aegis 3, Power Infusion 1. Holy: Twilight Focus 3, Improved Renew 3, Holy Specialization 5, Divine Fury 2, Inspiration 3, Improved Healing 3, Holy Binding 1 |
| **Shadow "Standard"** | `00530200103-3-50042201251312051` | **14/3/34**. Disc: Twin 5, Silent Resolve 3, Mental Strength 2, Inner Focus 1, Meditation 3. Holy: Twilight Focus 3. Shadow: Shadow Focus 5, Improved Mind Blast 4, Improved Pain 2, Shadow Reach 2, Mind Flay 1, Improved Mind Flay 2, Dark Inspiration 5, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2, Darkness 5, Shadowform 1 |
Note 01's decode of the Shadow string was right (the tree order equals the proto order). The healer builds are named
"Testing" and their gear set is developer-only. Test results at this commit, 10-player raid healing, pre-raid gear:
**Holy 700.3 HPS, Disc 283.9 HPS** (`TestHealerPriest.results`; note 01 read 445 for Holy from an older commit). The two
rotations are test scripts, not tuned play (5.1), so read the gap as "deep Holy is far ahead on the simulator's own
fight", not as a ratio.

### 3.2 The published builds against the tree (each checked with `/tmp/mm/16/tree.py`: row gates, prerequisites, maxima)
| Build | Points | Valid | Remarks |
|---|---|---|---|
| Method Holy **16/35/0** (note 02's reading) | Disc: Twin 5, Silent Resolve 3, Mental Strength 4, Inner Focus 1, Meditation 3. Holy: Holy Spec 5, Imp. Renew 3, Divine Fury 5, Inspiration 3, Holy Reach 2, Imp. Healing 3, Holy Binding 1, Litany 2, Spirit of Redemption 1, Spiritual Guidance 5, Spiritual Healing 3, Mending 1, +1 flex | yes | Differs from the simulator's 16/35/0 in 6 points: Method has Silent Resolve 3, Holy Reach 2, 1 flex; the simulator has Twilight Focus 3, Mental Agility 2, Mental Strength 5/5 |
| Logs' **17/34/0** | the Method list with Mental Strength 5 and no flex point | yes | |
| Logs' **18/33/0** | 17/34 with one Holy point (Holy Reach 2 to 1, or no flex) moved to Mental Agility 1 | yes | the source did not itemise it; this is one way it adds up |
| Penance hybrid **21/30/0** | Disc: Wand 2, Twin 5, Mental Strength 5, Inner Focus 1, Meditation 3, Imp. Shield 3, Soul Warding 1, Penance 1. Holy: Holy Spec 5, Imp. Renew 3, Divine Fury 5, Inspiration 3, Imp. Healing 3, Holy Binding 1, Litany 2, Spiritual Guidance 5, Spiritual Healing 3 | yes | Penance's row opens at exactly 20. No room for Renewed Hope, Aegis, Infusion, Mending or Spirit of Redemption. Wand 2 can be Silent Resolve 2 or Mental Agility 2 |
| Discipline **31/20/0** | the simulator's Disc preset above | yes | |
| DoubleZug Shadow **14/3/34** (his character) | Disc: Wand 2, Twin 5, Mental Strength 3, Inner Focus 1, Meditation 3. Holy: Twilight Focus 3. Shadow: Shadow Focus 5, Spirit Tap 5, Imp. Pain 2, Mind Flay 1, Imp. Mind Flay 2, Dark Inspiration 4, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2, Early Demise 2, Darkness 5, Shadowform 1 | yes | a questing and farming build (Spirit Tap, Wand) |
| Timesaver leveling **17/0/34** | Disc: Wand 2, Twin 5, Mental Strength 3, Mental Agility 3, Inner Focus 1, Meditation 3. Shadow: Shadow Focus 4, Spirit Tap 5, Imp. Pain 2, Shadow Reach 2, Mind Flay 1, Imp. Mind Flay 2, Dark Inspiration 5, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2, Darkness 5, Shadowform 1 | yes | |
| Timesaver raid **15/3/33** | as reconstructed in `notes-2026-12-25/02-shadow-guides.md`: Disc: Twin 5, Mental Strength 4, Meditation 3, Silent Resolve 3. Holy: Twilight Focus 3. Shadow: the simulator's 34 without Silence | yes | one point from the simulator's raid build |

### 3.3 What he most likely has at 53 (44 points in each spec), and the next 7 points
The addon cannot read talents, so these are the two most likely states for each spec. **He should read his two panes
once and tell a session** (open check 1); the advice below is written so it works for either state.

**Shadow ("standard deep shadow with points in Discipline for mana regen").**
- Most likely A, **10/3/31**, DoubleZug's order (the "zug" guide he names): Shadowform at 40, then Twilight Focus 3
  (41-43), Wand 2 (44-45), Twin 5 (46-50), Mental Strength 3 (51-53). No Meditation yet.
- Most likely B, **13/0/31**, Timesaver's order: Wand 2, Twin 5, Mental Strength 3, Inner Focus 1, Meditation 2.

| Level | State A (10/3/31) | State B (13/0/31) | Why (calc from section 2) |
|---|---|---|---|
| 54 | Meditation 1 | Meditation 3/3 | each rank = 17% of Spirit regen while casting, in and out of Spirit Tap (2.6): about 280 mana per Spirit Tap window at 200 Spirit |
| 55 | Meditation 2 | Mental Agility 1 | |
| 56 | Meditation 3 | Mental Agility 2 | at 56 also train Shadow Word: Death rank 4 |
| 57 | Inner Focus | Mental Agility 3 | a free Mind Blast (310-350 mana) every 3 minutes |
| 58 | Dark Inspiration +1 | Dark Inspiration +1 | 3% Spirit a rank, up nearly always: about 1.5 mana a second per rank at 400 Spirit under Spirit Tap with Meditation |
| 59 | Dark Inspiration +1 | Dark Inspiration +1 | |
| 60 | Mental Agility 1 (3%) or Shadow Focus 5/5 | Shadow Focus 5/5 | at 60 this spec is rebuilt anyway |
Dark Inspiration against Mental Agility is close (calc: about 30 against 23 mana a kill per point at 200 Spirit); Dark
Inspiration also buffs a dungeon party's Spirit, so it goes first. If his build has no Spirit Tap 5/5, Improved Mind
Flay 2/2, Shadow Weaving 3/3, Darkness 5/5 or Shadowform, note 02's respec rule still stands.

**Holy ("the standard deep holy for raid healing").**
- Most likely A, **13/31/0**: Twin 5, Mental Strength 5, Meditation 3; Holy 31 with Prayer of Mending (the only way to
  have both Meditation and Mending at 44 points).
- Most likely B, **16/28/0** or **11/33/0**: he took Inner Focus early, or skipped Meditation so far.

| Level | Point | Why |
|---|---|---|
| 54 | **Meditation** to 3/3 first if it is short; else Spiritual Healing to 3/3 | Meditation 3/3 at 250 Spirit = 18.75 mana a second while casting (94 per 5 s); the third rank of Spiritual Healing is +3% healing |
| 55 | Inner Focus | a free Greater Heal (545 at rank 3, 655 at rank 4) with +25% crit every 3 minutes = about 16 mana per 5 s |
| 56-58 | Twilight Focus 3 (dungeons) **or** Silent Resolve 3 (raids) | 70% pushback resistance is the dungeon talent; -30% threat the raid one. Method's raid build takes Silent Resolve, the simulator's takes Twilight Focus |
| 59-60 | Mental Agility 2 (simulator) or Holy Reach 2 (Method) | Mental Agility: Renew, Mending, Shield, Holy Nova 7% cheaper. Holy Reach: Prayer of Healing radius +20% |
Ends at 16/35/0 (either flavour) or 17/34/0. **Do not pay to move between the Method and simulator flavours**: the six
points that differ are utility.

### 3.4 A healing build aimed at PvP (at 60)
What the tree has for PvP, and what it does not:
| Talent | Tree, row | Effect | Reachable by a healer? |
|---|---|---|---|
| Silent Resolve 3 | Disc 2 | Stun, Fear and Silence on him 15% shorter | yes, cheap |
| Martyrdom 2 | Disc 2 | no pushback for 6 s after being crit, +20% interrupt resistance | yes |
| Improved Mana Burn 2 | Disc 4 | Mana Burn cast -1 s | yes |
| Improved Shield 3 + Soul Warding | Disc 3-4 | Shield +20%, no cooldown, 60% cheaper | yes: the core of PvP healing |
| Penance, Renewed Hope, Divine Aegis, Power Infusion | Disc 5-7 | instant-start burst heal, crit on shielded targets, absorbs, +20% | yes |
| Improved Inner Fire 3 | Disc 4 | Inner Fire armor +45% | yes |
| Twilight Focus 3 | Holy 1 | 70% pushback resistance | yes |
| Spell Warding 5 | Holy 2 | spell damage taken -10% | yes, 5 points |
| Blessed Recovery 3 | Holy 3 | heals 25% of a crit or big hit over 6 s | yes |
| Blackout 5, Improved Psychic Scream 2 | Shadow 1, 3 | 10% stun; Scream cooldown -4 s (needs Blackout 5/5) | 7 Shadow points: too dear for a healer |
| Silence | Shadow 5 | 5 s silence, 45 s cooldown, 20 yd | needs 20 Shadow points: a Shadow talent only |
| Unbreakable Will, Pain Suppression, Lightwell, Force of Will | | **not in Forever's tree** (the store has a leftover "Force of Will" spell row and a Lightwell row, neither is a talent) | no |

Two builds that pass the tree check (mine, calc, **unpublished: no Forever PvP guide was read; PvP is not simulated**):
- **Discipline PvP 33/18/0**: Twin 5, Silent Resolve 3, Martyrdom 2, Mental Agility 3, Inner Focus 1, Improved Shield
  3, Meditation 3, Improved Mana Burn 2, Soul Warding 1, Penance 1, Renewed Hope 5, Divine Aegis 3, Power Infusion 1 |
  Twilight Focus 3, Holy Specialization 5, Improved Renew 2, Divine Fury 5, Blessed Recovery 3.
- **Hybrid PvP 21/30/0** (keeps Spiritual Guidance for raids on the same spec): Twin 5, Silent Resolve 3, Martyrdom 2,
  Inner Focus 1, Improved Shield 3, Meditation 3, Mental Agility 2, Soul Warding 1, Penance 1 | Twilight Focus 3, Holy
  Specialization 5, Improved Renew 2, Divine Fury 5, Blessed Recovery 3, Inspiration 3, Improved Healing 3, Holy Binding
  1, Spiritual Guidance 5.
What changes from the raid build: Mental Strength, Litany, Spiritual Healing, Mending and Holy Reach go; Soul Warding
shields, Penance, Silent Resolve, Martyrdom, Blessed Recovery and Twilight Focus come in. With dual spec the natural
split at 60 is **raid Holy 16/35/0 in one slot and the Discipline PvP build in the other**; that Discipline build also
heals 5-player dungeons and the Barrow Deeps (Method's Penance case). It costs him Shadow for farming (note 02, 3d).

---

## 4. Consumables

### 4.1 The stacking rules as coded (`docs/consumables.md`, R-0054, EV-0185)
1. **One consumable per exclusive group; different groups stack.** An elixir's group is the first aura its spell
   applies (Intellect, Spirit, Agility, Strength, Spell Power, one school's spell power, Healing, Mana Regeneration,
   Health, Armor, Health Regeneration...). B-sim.
2. **Across groups, each stat counts only the strongest elixir or scroll.** (B-ruling R-0054; the simulator's owner
   checked in game on Nov 23: with two crit elixirs up the second reads "critically hit increased by 0%"; Elixir of
   Ferocity's Agility is overwritten by Mongoose's.)
3. **The five 2% crit elixirs are one group**: Mongoose (13452), Grizzly (250351), Owl (250337), Sages (250338), Whale
   (250348). Only one applies. In Forever's files all five carry the same aura, `A_MOD_CRIT_PCT` 2, which the simulator
   applies to melee, ranged **and spell** crit. **Mongoose's crit works for spells** (B-sim, from the spell row
   17538; in Classic its aura was weapon crit only). That settles README check 1 without the 30-silver test, at the
   B-sim grade; reading his character sheet once would make it OWN.
4. **Arcane Intellect, Divine Spirit / Prayer of Spirit and Power Word: Fortitude overwrite the elixirs and scrolls of
   their stat**: the stronger one counts, they do not add. (B-ruling with an in-game table: under Arcane Intellect and
   Divine Spirit, Elixir of Sages 250338 reads "Your spirit is increased by 0"; Intellect stayed 262 with Elixir of
   Cunning added.) Every elixir and scroll in the database gives less than the class buff of its stat, so under the buff
   it gives nothing. The crit of a crit elixir still counts, also beside Moonkin Aura and Leader of the Pack (in-game
   check Nov 24). Mark of the Wild, totems and blessings stack with everything.
5. **Scrolls count with the elixirs, strongest only** (R-0054, ruled Nov 23 after Juju Power removed Scroll of
   Strength's buff in game). The same note records that an earlier in-game check read Scroll of Intellect as stacking
   with the elixirs, and the owner ruled against it by analogy. So "Scroll of Intellect IV adds nothing beside Elixir of
   Greater Intellect" is the simulator's rule but **still disputed for the Intellect scroll**: README check 3 stays open.
6. **Flask**: one at a time; stacks with every elixir; survives death; 2 h. **Food**: one Well Fed; stacks with all.
   Rums (Rumsey Rum, Gordok Green Grog, Kreeg's Stout Beatdown) are their own group and stack with food. The five
   Blasted Lands buffs (R.O.I.D.S., Lung Juice, Scorpok Assay, **Cerebral Cortex Compound**, **Gizzard Gum**) are one
   group ("Zanza"), 1 h, one at a time; they are not typed as elixirs, so in the simulator they stack with elixirs and
   class buffs (its Shadow raid set drinks Cerebral Cortex Compound beside Elixir of the Owl). B-sim.
7. Potions (category 4) share one 2-minute cooldown, including the Spellblasting and Mender's potions; Dark Rune,
   Demonic Rune, Tea with Sugar, healthstones, Whipper Root and Night Dragon's Breath share the other (category 1153,
   2 minutes). B-sim (agrees with the README).

### 4.2 Elixir of the Sages (13447) against Elixir of Sages (250338) against Elixir of Greater Intellect (9179)
| Item | Level | Gives | Group | For him |
|---|---|---|---|---|
| Elixir of the Sages (13447) | 38 | +18 Intellect, +18 Spirit | **Intellect** | shares the Intellect group with Greater Intellect: only one applies. Its Spirit (18) is below his own Divine Spirit (33 at rank 3, 40 at 60), so it adds 0. Net: 18 Intellect, 7 less than the Greater. **Never worth drinking.** |
| Elixir of Greater Intellect (9179) | 37 | +25 Intellect | Intellect | the Intellect elixir. Adds nothing under a mage's Arcane Intellect (31) |
| Elixir of Intellect (250354) | 45 | +10 Intellect | Intellect | same group, weaker: nothing |
| Elixir of Sages (250338) | 55 | +25 Spirit, +2% crit | **Critical Strike** | Spirit 25 is below Divine Spirit: 0. Only the 2% crit counts, which Mongoose gives at level 46 |
| Elixir of the Whale (250348) | 55 | +25 Spirit, +2% crit (same text as Sages) | Critical Strike | the same |
| Elixir of the Owl (250337) | 55 | +25 Intellect, +2% crit | Critical Strike | Intellect and crit in one bottle; its Intellect does not add to Greater Intellect's (same stat, strongest only) |
| Elixir of the Mongoose (13452) | 46 | +25 Agility, +2% crit | Critical Strike | **usable now**: the 2% spell crit, Agility wasted |
| Elixir of Cunning (250328) | 55 | +25 Agility, +25 Intellect | Agility | Intellect counts once with the others |
| Any Spirit elixir (Greater Spirit 250347 +18, Spirit +10) | | | Spirit | 0 under his own Divine Spirit |
**Third check on "does Sages stack in any useful way": no.** Three independent reasons, each enough: (a) 13447 and
Greater Intellect are the same group, so the two cannot both apply; (b) across groups a stat counts once, so its 18
Intellect could not add to another elixir's 25 anyway; (c) its Spirit is overwritten by his own Divine Spirit. The only
case where 13447 beats nothing: no Greater Intellect in the bag and no Divine Spirit up. He has 11 (OWN): sell them.

### 4.3 What each kind gives (B-sim, `db.json` and the on-use spell tooltips)
| Kind | Item (level to use) | Effect |
|---|---|---|
| Food, healing | **Sage's Tea** 249870 (45) | Well Fed +44 Healing Power, 15 min; drink 3,666 mana over 30 s. Lower teas: Sunny 33 (35), Triage 22 (25), Root 11 (15) |
| Food, damage | **Lobster Stew** 13933, **Baked Salmon** 13935 (45) | Well Fed +28 Spell Damage (**damage only, no healing**). Spotted Yellowtail, Nightfin Soup (35): +22 |
| Food, other | Wicked Smoothie +20 Spirit; Bat Hachee / Pulled Raptor / Soaring Pamplona +20 Intellect (45); Runn Tum Tuber +15 Int (35) | Spirit and Intellect from food are not elixirs: they stack with class buffs |
| Oil | **Wizard Oil** 20750 (40) | +24 spell damage and +24 healing, 30 min |
| Oil | **Lesser Mana Oil** 20747 (40) | +20 healing and 10 mana per 5 s |
| Oil | Lesser Wizard Oil 20746 (30) +16 / +16; Minor Mana Oil (20) +10 healing, 5 mp5 | **No Brilliant oil is in the database** |
| Elixir, healing | Cleric's 250332 (45) +30; **Greater Cleric's** 250333 (55) +40 | Healing group |
| Elixir, spell power | Arcane Elixir 9155 (37) +20; **Greater Arcane** 13454 (47) +35, every school | Spell Power group |
| Elixir, school | **Shadow Power** 9264 (40) +40 Shadow; Holy Power 21546 (40) +40 Holy | a school and "all schools" are two stats: **Shadow Power stacks with Greater Arcane** |
| Elixir, mana | Lesser Mageblood 250340 (25) 6 mp5; **Greater Mageblood** 250341 (55) 20 mp5. No middle rank. Stacks with Mana Spring Totem (EV-0185) | Mana Regeneration group |
| Elixir, health | Fortitude 250334 (45) +200 health; Greater Fortitude 250335 (55) +400; Phalanx 250329 (55) +400 and 500 armor | Health group |
| Elixir, armor | **Greater Defense** 13445 (43) +450 armor | Armor group; Scroll of Protection IV (240) is the same stat: 0 beside it |
| Scrolls | Intellect IV +16 (50), Spirit IV +15 (45), Stamina IV +16 (50), Protection IV +240 armor (45) | all below his elixir or his own buff of that stat: **0 each** by the simulator's rule (rule 5 caveat for Intellect) |
| Flask | Distilled Wisdom 13511 (50) +2,000 mana; Supreme Power 13512 (50) +150 spell damage (damage only); Titans +1,200 health | |
| Flask, Forever | Natural Aggression 274274 (55): +30 Stamina, and **+2% crit in Mount Hyjal, Hyjal Summit and the Barrow Deeps** (coded as 28 crit rating in those zones). Natural Accuracy: hit; Precision: expertise; Swiftness: haste, same zones | one flask at a time |
| Mana potion | Superior 13443 (41) 900-1,500; **Major** 13444 (49) 1,350-2,250 | 2 min |
| Rune | Demonic Rune 12662, Dark Rune 20520 | 900-1,500 mana for 600-1,000 health; own 2 min timer. Tea with Sugar (50): 1,050-1,750 mana and health, same timer |
| Potion, Forever | Superior Spellblasting 250936 (45) +33 spell damage 30 s; Major (55) +47. Superior Mender's 250948 (45) +62 healing 30 s; Major (55) +88. Potion of Elemental Purging (40) +105 spell damage against elementals, 5 min | all on the potion timer |
| Blasted Lands | Cerebral Cortex Compound 8423 +25 Intellect 1 h; Gizzard Gum 8424 +25 Spirit 1 h | one of the five; stacks with elixirs and class buffs in the simulator. Whether the turn-in quests exist in Forever: not checked |
| Rum | Kreeg's Stout Beatdown 18284: +25 Spirit, -5 Intellect, 15 min | in the database; source (Dire Maul in Classic) not checked for Forever |

### 4.4 The simulator's default sets
- **Healer** (`healer/presets.ts`): Sage's Tea; Lesser Mana Oil; Major Mana Potion; Demonic Rune; elixirs Grizzly,
  Cunning, Greater Mageblood, Greater Cleric's. No flask. (The two test builds add Owl and Sages, which do nothing
  beside Grizzly.) Under raid Arcane Intellect, Cunning's Intellect is 0 too, so the set really is: +44 and +40 and
  +20 healing, 30 mp5, 2% crit. It is a test default, not a tuned list.
- **Shadow** (`dps/defaults.siml`): Flask of Supreme Power; Baked Salmon; Wizard Oil; Demonic Rune; elixirs Shadow
  Power, Greater Arcane, Greater Mageblood, Owl, Greater Fortitude; Major Mana Potion; Major Spellblasting Potion;
  Cerebral Cortex Compound.

### 4.5 Best in each group for him (calc on the rules above; prices from the README where it has them)
| Group | Holy at 53 | Holy at 60 | Shadow at 53 | Shadow at 60 |
|---|---|---|---|---|
| Food | Sage's Tea (+44 healing) | same | Lobster Stew or Baked Salmon (+28) | same |
| Oil | Lesser Mana Oil (20 healing + 10 mp5; Wizard Oil's 24 healing is 4 more and no mana, at four times the price) | same | Wizard Oil (+24) | same |
| Healing / spell power elixir | Cleric's (+30); Greater Cleric's from 55 | Greater Cleric's (+40) | Greater Arcane (+35; he holds 3 Arcane Elixirs at +20: use, then buy the Greater) **and** Shadow Power (+40) | same two |
| Intellect elixir | Greater Intellect (+25), solo and in dungeons without a mage | none in a raid (Arcane Intellect) | Greater Intellect | none in a raid |
| Crit elixir | Mongoose (+2% crit) when a run matters | the cheapest of the five (all give only the crit under raid buffs): Mongoose | Mongoose; crit is weak while questing, skip it solo | Mongoose, or Owl when no mage |
| Mana elixir | Lesser Mageblood (6 mp5); Greater from 55 (20 mp5) | Greater Mageblood | Lesser, then Greater at 55 for dungeons; not needed solo with Spirit Tap | Greater Mageblood |
| Spirit elixir, any scroll | none (0 under his own buffs) | none | none | none |
| Armor / health | Greater Defense (+450), Fortitude (+200), when he is being hit | Greater Fortitude / Phalanx for progression | Greater Defense solo | Greater Fortitude (the simulator's pick) |
| Flask | none (15g) | Distilled Wisdom, or Natural Aggression in Hyjal and the Barrow Deeps (+2% crit, +30 Stamina): price decides | none | Supreme Power |
| Potion | Major Mana from 49 (he holds 2; Superior 10, Greater 18: drink the small ones first, stop buying them) | Major Mana | same | Major Mana; Major Spellblasting only on bosses |
| Rune | Dark Rune only for raids | Dark / Demonic Rune | none | Demonic Rune |
His shadow and holy sets share: Greater Intellect, Mongoose, Mageblood, Greater Defense, mana potions. They differ in
food, oil and the power elixir(s). That is the smallest two-spec kit: **9 kinds** (Sage's Tea, Lobster Stew, Lesser
Mana Oil, Wizard Oil, Cleric's, Greater Arcane, Shadow Power, Greater Intellect, one mana potion) plus Mongoose,
Mageblood and Greater Defense when wanted.

**From his bags and bank (OWN), by these rules:** sell or stop carrying Elixir of the Sages x11 (4.2), Elixir of
Intellect x9 (+10, same group as the Greater he has 7 of), Lesser Wizard Oil x2 (he has 3 Wizard Oil), Spotted
Yellowtail x35 once Lobster Stew is the Shadow food (he asked for the best he can use; 22 against 28 is 0.2% of
damage, so eat the Yellowtail solo first if he prefers not to waste them). Keep: Cleric's x3, Greater Intellect x7,
Shadow Power x7, Arcane Elixir x3, Lesser Mageblood x5, Greater Defense x8, Sage's Tea x15, Lobster Stew x7, Lesser
Mana Oil x5, Wizard Oil x3, all mana potions.

---

## 5. Rotations and stat weights in the simulator

### 5.1 Healing (test scripts in `healer/builds/*.build.json`; 10-player raid, 180 s, full raid buffs)
**Holy test rotation**, in priority order:
1. Major Mana Potion at or below 50% mana; Dark Rune (if chosen) and Demonic Rune at or below 50%.
2. Renew **rank 8** (the level 50 rank, not the top) on a random friend without it.
3. Prayer of Mending rank 3 whenever it can be cast (10 s cooldown).
4. A fixed loop named "Litany": **Flash Heal rank 5, then Heal rank 4, then "Binding Heal" rank 4**, repeat. Three
   different spells in a row so that every cast earns the Litany refund. (Binding Heal is not in the simulator's priest
   spellbook, 2.7: the working loop is Flash Heal and Heal alternating.)
So the simulator's Holy healer never casts the same heal twice running, uses Mending on cooldown, and downranks: Heal
4 and Flash Heal 5 instead of Greater Heal. No Inner Focus, Greater Heal or Prayer of Healing in the script.

**Disc test rotation**: Power Word: Shield rank 8 on a friend without Weakened Soul; Renew rank 8; Penance rank 4 on
cooldown; Heal rank 3 on targets **with** Weakened Soul (Renewed Hope's +10% crit and its 5 s cut).

Result: Holy 700.3 HPS, Disc 283.9 HPS (3.1). No measured stat weights ship for healing; the four presets are hand-set
(healing power = 1):
| Preset | Crit rating | Haste rating | Intellect | Spirit | mp5 |
|---|---|---|---|---|---|
| Holy raid healing | 0.23 | 0.48 | 0.30 | 0.25 | 0.60 |
| Holy single target | 0.30 | 0.50 | 0.35 | 0.30 | 0.60 |
| Disc raid healing | 0.48 | 0.10 | 0.20 | 0.10 | 0.19 |
| Disc single target | 0.70 | 0.15 | 0.20 | 0.15 | 0.40 |
The healer page can compute weights for Intellect, Spirit, healing power, crit, haste, mp5 and mana on his own gear.

### 5.2 Shadow (`dps/defaults.siml`; level 63 boss, 180 s, full buffs, 25,000 iterations)
Before the pull: Shadowform at -60 s; Potion of Elemental Purging at -120 s against elementals; Mind Blast started 1.5 s
before the pull. Then, in priority order:
1. Cooldowns group: **Dark Sacrifice when mana is at or below 2,000**; trinkets; **Major Mana Potion at or below 25%
   mana on one target, 50% on two or more**; Elemental Purging against elementals (re-used when it has run out and 15 s
   remain); Major Spellblasting Potion on cooldown (against elementals only while Purging has 60 s left and the fight
   30 s); every other cooldown (Demonic Rune, Power Infusion if talented) automatically.
2. Shadow Word: Pain if it is not on the target.
3. Devouring Plague if it is not on the target (so every 24 s).
4. Shadow Word: Pain on up to 5 targets, never overlapping.
5. Mind Blast on cooldown.
6. **Shadow Word: Death on cooldown** (a raid has healers for the 30% backlash; solo it stays a finisher).
7. (Night Elf only: Starshards.)
8. **Inner Focus, then Mind Flay**, as a strict pair, when nothing above is ready. A rule for holding Inner Focus
   (`not Mind Blast ready and time >= 4.5 s`) is defined but not used.
9. **Mind Flay channelled until its third tick** (`channel mind_flay until $MF3`): never cut. A two-tick variable is
   defined and unused. Channel clip delay 100-250 ms, reaction time 150-350 ms.
Vampiric Embrace is commented out. Result on the default (Phase 1 best) gear: 1,023 DPS full buffs, 588 unbuffed, Undead.

**Stat weights the simulator ships for Shadow** ("measured with the sim's stat weights on the defaults build in the
Pre-Raid BiS gear"; spell damage = 1): Shadow damage 1.00, **Spell Piercing 2.49**, hit rating 1.20, crit rating 0.99,
Intellect 0.26, mp5 0.01, **haste rating -0.09**, Spirit not listed. Smite build: Holy damage 0.81, Shadow 0.19,
Intellect 0.58, Spirit 0.57, hit 0.37, crit 0.32, haste 0.43, mp5 1.46. These are raid-boss weights: no kills, so no
Spirit Tap, and a 180 s mana pool.

**What transfers to his play (calc, mine):**
- Mind Flay to the third tick, always (43.7% of the channel is the last tick). If a mob will die before the third tick,
  wand or Shadow Word: Death instead of starting a channel.
- Devouring Plague every cooldown is right in Forever (24 s cooldown; with Contagion 2/2 in Shadowform rank 5 costs
  203 mana for 656 damage and 656 healing to him).
- Inner Focus: the simulator spends it on a 205-mana Mind Flay only because it fires when nothing else is ready. For
  him the better pairing is the dearest spell that can crit: Mind Blast (310 at rank 8, 155 in Shadowform) or, when
  healing, Greater Heal or Prayer of Healing (770 at rank 3).
- Dark Sacrifice at 53: 1,330 health for 1,330 + Spirit mana over 15 s, every 10 minutes: use it at the start of a
  Spirit Tap window with Vampiric Embrace or Devouring Plague up to refill the health; it is not a combat emergency
  button (it is a 15 s trickle).

---

## Corrections to the README
1. **Improved Mind Flay is 18% / 35% per tick, not 20%** (README "Improved Mind Flay: each tick 20% stronger"). At 2/2
   Mind Flay does +39.1%. B-sim (rank curve), agrees with Timesaver's Dec 23 dump.
2. **Litany of Light**: 5% at 1/2, 10% at 2/2 (README has 2/2 = 10%: right). Add: Shield is not a heal for it, ranks of
   one spell are one spell, refund is on base cost. B-sim.
3. **Elixir of the Mongoose's 2% crit applies to spells** in the simulator's data (same aura as Owl). README lists this
   as an open 30-silver test; it can be marked B-sim settled, OWN once he reads his sheet.
4. **Scrolls**: README says "guides disagree ... untested". The simulator's rule (R-0054): a scroll counts with the
   elixirs, strongest per stat, and is overwritten by the class buff of its stat. For a priest that makes Intellect IV,
   Spirit IV, Stamina IV and Protection IV all worth 0 beside Greater Intellect, Divine Spirit, Fortitude and Greater
   Defense. The Intellect scroll case is disputed inside the simulator's own notes.
5. **"Across groups each stat counts once"** is missing from the README's elixir rule: Owl + Greater Intellect = 25
   Intellect, not 50; Cunning + Greater Intellect the same.
6. **Meditation and Spirit Tap add to 100%** casting regeneration (README lists both without saying how they combine).
7. **Dark Sacrifice at 60**: README 1,640; simulator data 1,600 (and 1,330 at rank 4, level 50). One of the two is a
   stale copy: reread in the client.
8. **Twin Disciplines covers Mind Flay, Pain, Death, Renew, Mending, Penance, Holy Nova; not Plague, Mind Blast or
   Shield.** New.
9. **Penance and Prayer of Mending ranks** (2.3, 2.4), **Inner Focus and Power Infusion 3 min, Silence 45 s**: new.
10. **Flask of Natural Aggression** (and three siblings): a Forever flask at 55 with +2% crit in Hyjal and the Barrow
    Deeps. Not in the README's flask rows.
11. **Blasted Lands buffs** (Cerebral Cortex Compound +25 Intellect, Gizzard Gum +25 Spirit) stack with elixirs and
    class buffs in the simulator. Not in the README. Availability in Forever unchecked.
12. Holy raid result in the simulator is now 700 HPS against Disc 284 (note 01 had 445 from an older commit).

## Open in-game checks (only his client can settle)
1. **His two talent panes**: the exact points in each spec (the addon cannot read them). Everything in 3.3 branches on it.
2. Mongoose: drink one, read spell crit on the sheet before and after (expected +2.00%).
3. Scroll of Intellect IV with Elixir of Greater Intellect up and no mage buff: does Intellect rise by 16? (simulator
   rule says no; its own earlier check said yes.)
4. With Divine Spirit up, drink an Elixir of the Sages (13447): the buff tooltip should read Spirit +0 (the simulator
   owner's table shows this for 250338). He has 11 to test with before selling.
5. Meditation + Spirit Tap: after a kill with both, watch mana per tick while chain-casting; with Meditation 3/3 it
   should equal the out-of-combat tick.
6. Litany: cast Greater Heal, Shield, Greater Heal and watch for a mana refund (expected none); then Greater Heal,
   Renew, Greater Heal (expected two refunds of 10% of base).
7. Dark Sacrifice's tooltip number at his rank (1,330 expected at 53).
8. Whether Blasted Lands still sells Gizzard Gum and Cerebral Cortex Compound for the Classic turn-ins.
9. Prayer of Mending: count the heals of one cast in a dungeon log (simulator: 5).

## Recommendations for Edgarr (by value per silver, then per hour)
1. **Free: sell Elixir of the Sages x11 and Elixir of Intellect x9.** Neither can add anything beside Greater Intellect
   and his own Divine Spirit (4.2). Run check 4 with one bottle first if he wants it proven on his own client.
2. **Free: next talent points.** Shadow: Meditation to 3/3 first (it adds to Spirit Tap: full regeneration while
   casting for 15 s after every kill), then Inner Focus, then Dark Inspiration. Holy: Meditation 3/3, Inner Focus, then
   Twilight Focus for dungeons (3.3).
3. **Free: play changes.** Holy: never cast the same heal twice running (Renew, Mending or Flash Heal between Greater
   Heals; a Shield in between does not count). Shadow: Mind Flay always to the third tick; Plague on every cooldown;
   Inner Focus on Mind Blast.
4. **Buy no scrolls and no Spirit elixirs, ever** (0 under his own buffs by the simulator's rule). Saves a bag slot each.
5. **Mongoose (about 30s) is his crit elixir now and in raids**, instead of Owl / Sages / Whale at 1g+ (same 2% crit;
   their Intellect or Spirit is lost under raid buffs). One of the five at a time.
6. **Shadow kit**: Lobster Stew, Wizard Oil, Shadow Power + Greater Arcane (they stack), Greater Intellect.
   **Holy kit**: Sage's Tea, Lesser Mana Oil, Cleric's (Greater at 55), Greater Intellect, Mageblood (Greater at 55).
7. **At 55**: Greater Cleric's (+40), Greater Mageblood (20 mp5). **At 56**: Shadow Word: Death rank 4, Flash Heal 7,
   Renew 9. **At 58**: Greater Heal 4, Mind Blast 9, Pain 8.
8. **At 60, PvP**: a Discipline build (33/18/0 in 3.4) in the second slot gives Soul Warding shields, Penance, Power
   Infusion, Silent Resolve, Martyrdom and Blessed Recovery; Silence and Improved Psychic Scream are Shadow-only. No
   Forever PvP guide stands behind it yet.
9. **At 60, raids**: price Flask of Natural Aggression against Distilled Wisdom before buying either (the +2% crit works
   only in Hyjal and the Barrow Deeps, which are exactly his raids).

## What I could not verify
- Nothing here was read on Wowhead or in the client; the simulator's data is one regeneration old at most (commit Dec
  24) but is still a third party's dump.
- The Litany heal list and the Meditation + Spirit Tap sum are the simulator's modelling, without a Forever log behind
  them. The elixir and scroll rules rest on the simulator owner's in-game checks "without a log".
- `tools/database/overrides.go` (the exclusive-group table) was read only as quoted in `docs/consumables.md`.
- His actual talents; the "zug zug" Holy guide itself (not opened by any agent); Timesaver's raid 15/3/33 point list
  (taken from the first wave's reconstruction); any PvP source.
- Rating conversions (how much crit or hit rating is 1%) were not read.
