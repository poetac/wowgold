# 02: Forever priest talents and the builds for Edgarr (agent 02, 2026-12-25)

Grades: **T** = Forever tooltip read by me; **A** = Blizzard post; **B** = Forever guide or database, unchecked; **C** = one
site, a comment, a search-result title; **OWN** = his records; **calc** = my arithmetic on the graded inputs beside it.

**Read this first: how much of this is checked.** The shared fetch budget ran out after 13 pages (the proxy refused
most later calls through five waits). So the tree below is **B**, not T: it comes from two independent dumps of the client's talent
data, one dated Nov 8 (before the December tuning) and one "checked 23 December 2026", which agree on every talent that
no hotfix touched and differ only where a dated hotfix explains it. I read one talent tooltip myself and it turned out to
be an **old stored copy** (see "Corrections", item 1). His own talent pane is the only primary source left: section 7
lists what to read there.

Sources (each opened Dec 25; "copy" = the date of the stored copy the fetch tool returned):
- S1 Timesaver talent calculator, "trees checked 23 December 2026, read from the game client data", copy Dec 24:
  https://timesaver.gg/tools/wow-forever/talent-calculator/priest
- S2 allthings.how, all three trees with max-rank values, updated Nov 8 2026, copy Dec 24:
  https://allthings.how/wow-forever-priest-talents-what-all-three-trees-and-their-gold-medals-do/
- S3 warcraft.wiki.gg tree layout (tiers, ranks, prerequisites, trainer spell levels), copy Dec 24:
  https://warcraft.wiki.gg/wiki/Priest_abilities_(Forever)
- S4 Method Holy talents, updated Dec 16 2026, patch 1.60.1: https://www.method.gg/wow-forever/class-guides/holy-priest/talents
- S5 ConquestCapped Holy talents, updated Dec 1 2026, copy Dec 24:
  https://conquestcapped.com/guides/wow-forever/wow-forever-holy-priest-talents/
- S6 theforeverguides respec page, updated Dec 8 2026, copy Dec 24: https://theforeverguides.com/classes/respec/
- S7 Wowhead Forever tooltip, spell 1225139 (Improved Mind Flay), **copy Nov 15 2026**:
  https://nether.wowhead.com/forever/tooltip/spell/1225139
- S9 talentsforever.com Holy builds, data to Dec 24 2026 (its own planner counts; logs dated Dec 21):
  https://talentsforever.com/priest/builds/holy
- S10 talentsforever.com healer tier list, parses read Dec 21 2026 (forevermeta.gg, from Warcraft Logs), copy Dec 24:
  https://talentsforever.com/tier-list/healer
- S8 Wowhead Forever talent calculator: the page is a JavaScript shell, no data reached me:
  https://www.wowhead.com/forever/talent-calc/priest
- Local: `notes-2026-12-25/01-holy-guides.md`, `02-shadow-guides.md`, `07-mechanics.md` (hotfix timeline),
  `research/coach-2026-12-14/priest-talents.md`.

---

## 1. The full tree (52 talents: Discipline 18, Holy 17, Shadow 17)

A row opens when 5 x (row - 1) points are spent in that tree (S2, S3). Values are at max rank (neither dump gives
per-rank text); "per rank" is the max divided by the ranks and is my inference unless a source states it. Grade column:
B2 = both dumps agree; B1 = S1 only, or the dumps differ and a dated hotfix explains it (S1, the newer, is shown).

### Discipline
| Row | Talent | Max | Effect at max rank | Needs | Grade |
|---|---|---|---|---|---|
| 1 | Power in Light | 5 | Smite and Penance do 10% more damage to targets under his Holy Fire or Shadow Word: Pain | | B2 |
| 1 | Wand Specialization | 2 | Wand damage +25% | | B2 |
| 1 | Twin Disciplines | 5 | Instant spells do 5% more damage and healing | | B2 |
| 2 | Silent Resolve | 3 | Spell threat -30%; stun, fear and silence on him 15% shorter | | B2 |
| 2 | Holy Precision | 3 | Holy spell hit +18% (6% a rank: A, Blizzard deep dive per note 07) | | B2 |
| 2 | Mental Strength | 5 | Total Intellect +10% | | B2 |
| 2 | Martyrdom | 2 | After a melee or ranged crit on him: 6 s of no cast-time loss when hit, +20% interrupt resistance (100% chance at 2/2) | | B2 |
| 3 | Mental Agility | 3 | Smite, Holy Fire and instant spells cost 10% less | | B2 |
| 3 | Inner Focus | 1 | Next spell free; +25% crit if it can crit. Cooldown not in either dump (Icy Veins: 3 min, B) | | B2 |
| 3 | Improved Power Word: Shield | 3 | Shield absorbs 20% more | | B2 |
| 3 | Meditation | 3 | 50% of mana regeneration continues while casting | | B2 |
| 4 | Improved Inner Fire | 3 | Inner Fire armor +45%, +12 charges | | B2 |
| 4 | Improved Mana Burn | 2 | Mana Burn cast time -1.0 s | | B2 |
| 4 | Soul Warding | 1 | Shield cooldown -4 s (so none), Shield mana cost **-60%** (15% on Nov 8; Dec 15 tuning, A local) | Imp. Shield | B1 |
| 5 | Penance | 1 | 2 s channel: **268 healing** to an ally or 45 Holy damage to an enemy at once and each second (3 bolts). Probably the talent's rank 1 (the dumps show rank 1 of the other talent spells: Holy Nova 26-30, Mind Flay 63), though note 01's calculator called the pre-doubling 134 a "level 60 reference": which rank 268 is stays open; Nov 8: 126 / 42. Top rank at 60: S10 says "850, three times in 2 seconds" (C; per bolt or in all is not clear). Cooldown 12 s (A local). Trainer ranks 3-4 (B) | | B1 |
| 5 | Renewed Hope | 5 | Flash Heal, Lesser Heal, Heal, Greater Heal, Penance: +10% crit on targets with Weakened Soul, and each cuts that debuff by 5 s | Soul Warding | B2 |
| 6 | Divine Aegis | 3 | A non-periodic crit heal shields the target for 15% of the heal, 12 s, cap 20 x level (1,200 at 60) | | B2 |
| 7 | Power Infusion | 1 | Target +20% spell damage and healing for 15 s; **he gets it too** (Dec 15, A local). Cooldown and cost: unknown in Forever | Penance | B1 |

### Holy
| Row | Talent | Max | Effect at max rank | Needs | Grade |
|---|---|---|---|---|---|
| 1 | Twilight Focus | 3 | 70% chance to lose no cast time when hit | | B2 |
| 1 | Improved Renew | 3 | Renew +15% | | B2 |
| 1 | Holy Specialization | 5 | Holy spell crit +5% | | B2 |
| 2 | Spell Warding | 5 | Spell damage taken -10% | | B2 |
| 2 | Divine Fury | 5 | Smite, Holy Fire, Heal, Greater Heal cast time -0.5 s | | B2 |
| 3 | Holy Nova | 1 | Rank 1: 26-30 damage, 50-57 healing to the party within 10 yards, no threat | | B2 |
| 3 | Blessed Recovery | 3 | After a crit or a hit over 30% of his health: heals 25% of it over 6 s | | B2 |
| 3 | Inspiration | 3 | A non-periodic crit heal gives the target +25% armor for 15 s | | B2 |
| 4 | Holy Reach | 2 | Smite and Holy Fire range +20%; Prayer of Healing and Holy Nova radius +20% | | B2 |
| 4 | Improved Healing | 3 | Lesser Heal, Heal, Greater Heal, Penance, Prayer of Mending cost 15% less (Flash Heal is not on the list) | | B2 |
| 4 | Searing Light | 2 | Holy damage +5%; each Holy Fire tick 10% chance of a free Holy Nova | Divine Fury | B2 |
| 4 | Holy Binding | 1 | Passive: Flash Heal on someone else heals him for 50% of it, no threat | | B2 |
| 5 | Litany of Light | 2 | A heal cast after a different heal returns 10% of its base cost (5% a rank: S5) | | B2 |
| 5 | Spirit of Redemption | 1 | On death: 15 s as a spirit casting free heals | | B2 |
| 5 | Spiritual Guidance | 5 | Healing +25% of Spirit, spell damage +8% of Spirit (README: T, spell 14901) | | B2 |
| 6 | Spiritual Healing | 3 | Healing +10% | | B2 |
| 7 | Prayer of Mending | 1 | Heal of 172 (rank 1; top-rank base unknown) + 42.9% of healing power on the target's next damage or direct heal; jumps up to 5 times within 20 yards; 30 s per jump; 10 s cooldown (A local). Trainer ranks 2-3 (B) | Spirit of Redemption | B1 |

### Shadow
| Row | Talent | Max | Effect at max rank | Needs | Grade |
|---|---|---|---|---|---|
| 1 | Shadow Focus | 5 | Shadow hit +5% (1% a rank) | | B2 |
| 1 | Blackout | 5 | Shadow damage spells: 10% chance of a 3 s stun | | B2 |
| 1 | Spirit Tap | 5 | After a kill that gives XP, or when a target under his Vampiric Embrace dies: **100% chance** (so 20% a rank) of +100% Spirit for 15 s and 50% regeneration while casting | | B2 |
| 2 | Improved Mind Blast | 5 | Mind Blast cooldown -2.5 s (0.5 s a rank) | | B2 |
| 2 | Improved Shadow Word: Pain | 2 | Shadow Word: Pain lasts 6 s longer | | B2 |
| 2 | Shadow Reach | 2 | Range of offensive Shadow spells +20% | | B2 |
| 3 | Improved Psychic Scream | 2 | Psychic Scream cooldown -4 s | Blackout | B2 |
| 3 | Mind Flay | 1 | Rank 1: 63 damage over 3 s, target slowed 50% | | B2 |
| 3 | Improved Mind Flay | 2 | Each tick does **35%** more than the one before (S1, Dec 23). 20% on Nov 8 (S2) and in the Nov 15 tooltip copy (S7, T but old). Blizzard's Dec 4 post said 18% / 25% (A via TweakTown, note 07). **25% or 35%: open** | Mind Flay | B1, disputed |
| 4 | Dark Inspiration | 5 | Mind Blast and a full Mind Flay channel: +15% Spirit to him and the party for 10 s | | B2 |
| 4 | Vampiric Embrace | 1 | 30 s: the target's party is healed for 10% of his Shadow damage, he for double (20% for all on Nov 8; Nov 16-17 hotfix) | | B1 |
| 4 | Shadow Weaving | 3 | Shadow damage spells: 100% chance to add **3%** Shadow damage taken from him, 15 s, 5 stacks = 15% (2% a stack on Nov 8; Dec 4-7 tuning) | | B1 |
| 5 | Silence | 1 | Silences 5 s, locks an interrupted school 3 s. Cooldown: unknown in Forever | | B2 |
| 5 | Devouring Contagion | 2 | Devouring Plague costs 50% less; if the target dies it jumps to 2 enemies within 10 yards for the time left | | B2 |
| 6 | Early Demise | 2 | Shadow Word: Death +30% crit on targets at or below 20% health | | B2 |
| 6 | Darkness | 5 | Shadow damage +10% | | B2 |
| 7 | Shadowform | 1 | Shadow damage +10%, Shadow spells cost 50% less, Shadow crits +100% bonus, physical damage taken -15%, no healing spells | Vampiric Embrace | B2 |

What the two dumps show changed between Nov 8 and Dec 23, and only this: Soul Warding 15% to 60%, Penance 126 to 268
healing (42 to 45 damage), Power Infusion also on the priest, Vampiric Embrace 20% to 10% (double on him), Shadow
Weaving 2% to 3% a stack, Improved Mind Flay 20% to 35%. Every one matches a dated hotfix in note 07 except the size of
the Improved Mind Flay change.

**Not known in Forever** (no source read gives it): per-rank steps where the max does not divide evenly (Meditation,
Twilight Focus, Improved Inner Fire); cooldowns of Inner Focus, Power Infusion, Silence; mana costs of Penance, Prayer
of Mending, Power Infusion; Penance's healing-power coefficient; whether Meditation and Spirit Tap add (50% + 50%) or
overlap; whether Twin Disciplines counts Mind Flay (channeled) or Power Word: Shield (an absorb).

---

## 2. What each talent is worth, in numbers

Inputs, all B unless marked: mana regeneration per 2 s = 12.5 + Spirit/4 (note 07, "weakly"); Shadowform, Darkness and
Shadow Weaving multiply. I do not have Forever's spell damage or mana cost at level 53 (the dumps give rank 1 only), so
shares of damage are stated as assumptions and each line shows the formula. His Spirit and Intellect are not in the
snapshot; I use 200 Spirit and 250 Intellect as round examples: scale linearly.

### Shadow, solo (per point)
| Talent | Working | Per point |
|---|---|---|
| Improved Mind Flay 2 | ticks 1 : 1.35 : 1.82 = 4.17 against 3.00, so Mind Flay +39% (at 25%: +27%; at 20%: +21%). If Mind Flay is 40% of his damage: +11% to +16% in all | **+5% to +8%**, the best in the tree. The last tick is 44% of the channel at 35%: never clip |
| Shadowform 1 | x1.10 damage, half mana on every Shadow spell, double crit bonus | +10% and about -45% mana per kill |
| Shadow Weaving 3 | 3% a stack, 5 stacks; a kill of 6+ Shadow hits averages about +9-10% | **+3%** |
| Darkness 5 | +10% | **+2%** |
| Spirit Tap 5 | 15 s after each kill: Spirit x2 and half of regeneration while casting. At 200 Spirit: (12.5 + 100) x 0.5 / 2 = 28 mana a second for 15 s = **about 420 mana a kill** | the downtime talent; 84 mana a kill per point |
| Meditation 3 | at 200 Spirit: (12.5 + 50) x 0.5 / 2 = 15.6 mana a second while casting (78 mana per 5 s). If it only fills the seconds Spirit Tap is not up (say 8 s of a 23 s cycle): 125 mana a kill. If it adds to Spirit Tap: up to 550 | 42 to 180 mana a kill; **the stacking question decides it** |
| Wand Specialization 2 | Glowstar Rod 50.0 dps to 62.5 (T for the wand); costs no mana | +6 dps a point whenever he wands |
| Shadow Focus 5 | miss on an equal-level mob 4%, +1 level 5%, +2 levels 6% (B). Each point is +1% damage until the miss chance runs out | +1% (4 points against equal level, 5 against higher) |
| Devouring Contagion 2 | Devouring Plague at half cost (a quarter in Shadowform) and it jumps to 2 mobs | makes Plague an every-cooldown spell; real gain on packs |
| Improved Shadow Word: Pain 2 | +6 s on (assumed) 18 s. Worth nothing on a mob dead in 18 s; +33% Pain damage on one that lives 24 s | 0 to +3% |
| Improved Mind Blast 5 | cooldown 8 s (assumed base) to 5.5 s: about one more Mind Blast per 18 s kill, replacing half a Mind Flay, at more mana | about +1%, costs mana |
| Twin Disciplines 5 | +1% a point on instants (Pain, Plague, Death): about a third of his damage | **+0.3%**: filler to open Discipline row 2 |
| Mental Strength 5 | +2% Intellect: at 250 Intellect, 5 Intellect = 75 mana | filler to open row 3 |
| Mental Agility 3 | instants 3.3% cheaper a point (Shield, Pain, Plague, Death, Renew) | about -2% mana per kill a point |
| Dark Inspiration 5 | +3% Spirit a point: at 200 Spirit, 6 Spirit = 0.4 mana a second while Spirit Tap is up | **almost nothing solo**; it is a party talent |
| Early Demise 2 | crit on a finisher that already kills | nothing solo |
| Blackout 5 | 2% a point stun chance per Shadow hit, 3 s | damage avoided, not kill speed |
| Vampiric Embrace 1 | he heals for 20% of his Shadow damage; a mob dying under it triggers Spirit Tap | the no-bandage talent |

### Healing (per point)
| Talent | Working | Per point |
|---|---|---|
| Meditation 3 | at 250 Spirit: (12.5 + 62.5) x 0.5 / 2 x 5 = **94 mana per 5 s while casting** | 31 mp5: by far the best mana talent |
| Divine Fury 5 | Greater Heal 3.0 s to 2.5 s | +4% Greater Heal healing per second |
| Spiritual Healing 3 | +10% | +3.3% healing |
| Improved Healing 3 | Greater Heal, Heal, Penance, Mending 15% cheaper | +5.9% healing per mana on those |
| Litany of Light 2 | 10% of base cost back on every heal that differs from the last | up to +5% mana, only if he alternates |
| Spiritual Guidance 5 | 25% of Spirit: 250 Spirit = 62 healing (12.5 a point) | about +1% on a Greater Heal |
| Holy Specialization 5 | +1% crit: +0.5% healing, more Inspiration | +0.5% |
| Mental Strength 5 | 5 Intellect = 75 mana and 0.08% crit at 250 Intellect | small |
| Twin Disciplines 5 | +1% Renew, Mending, Holy Nova | small; row filler |
| Prayer of Mending 1 | (base + 0.429 x healing) per heal; with rank 1's base of 172 and 400 healing that is 344, up to 6 heals (first target and 5 jumps; "6" is my reading) = about 2,000 for one global cooldown every 10 s if every charge is used; more at the top rank | the best single point in a group |
| Penance 1 | rank 1: 804 base in 2 s every 12 s; top rank and coefficient unknown (S10's "850" is C), first bolt instant; whether it can be channeled while moving is not confirmed | burst, not throughput |
| Soul Warding 1 (+3 Imp. Shield) | Shield with no cooldown at 40% cost, +20% absorb | 4 points; changes how he heals; Method skips it in raids because a shielded tank makes less rage |
| Inspiration 3 | +25% armor on the tank after a crit heal | tank damage down in dungeons |
| Silent Resolve 3 | -30% threat | safety on pulls |

---

## 3. Builds

Every build below was checked against the tree in section 1: row gates and prerequisites pass, points sum.

### 3a. Shadow, solo questing, 53 to 60

**The target at 60: 17/0/34** (Timesaver's leveling build, S1, Dec 23; its order is the only published one):
Discipline 17: Wand Specialization 2, Twin Disciplines 5, Mental Strength 3, Mental Agility 3, Inner Focus 1,
Meditation 3. Shadow 34: Shadow Focus 4, Spirit Tap 5, Improved Shadow Word: Pain 2, Shadow Reach 2, Mind Flay 1,
Improved Mind Flay 2, Dark Inspiration 5, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2,
Darkness 5, Shadowform 1.

Timesaver's order (B): 10-12 Shadow Focus, 13-17 Spirit Tap, 18-19 Imp. Pain, 20 Mind Flay, 21-22 Imp. Mind Flay,
23-24 Shadow Reach, 25 Vampiric Embrace, 26-28 Shadow Weaving, 29-30 Dark Inspiration, 31-32 Devouring Contagion, 33
Dark Inspiration, 34 Silence, 35-39 Darkness, 40 Shadowform, 41-42 Wand Specialization, 43-47 Twin Disciplines, 48-50
Mental Strength, 51 Inner Focus, 52-54 Meditation, 55-57 Mental Agility, 58-59 Dark Inspiration, 60 Shadow Focus.
On that order he has, at 53 (44 points): Shadow 31 + Wand 2 + Twin 5 + Mental Strength 3 + Inner Focus 1 + Meditation 2.

**The 7 points still to come, in the order I would spend them (calc from section 2):**
| Level | Point | Why |
|---|---|---|
| 54 | Meditation 3/3 | the last sixth of regeneration while casting: about 5 mana a second at 200 Spirit |
| 55 | Shadow Focus (4th) | +1% damage on equal-level and higher mobs; Felwood, Winterspring and the Plaguelands mobs are at or above him |
| 56-58 | Mental Agility 3 | Shield, Pain, Plague and Death 10% cheaper |
| 59 | Shadow Focus (5th) | only if he fights mobs above his level; else Dark Inspiration |
| 60 | whatever is left | at 60 this spec is reset or re-purposed anyway (3d) |
Timesaver ends on Dark Inspiration 5/5 and Shadow Focus 4/5; on the numbers above Dark Inspiration's last two points
are worth about 0.3 mana a second solo, so I put Shadow Focus ahead of them. This is a small difference: **all 7 points
together are worth roughly +2% damage and 8-10% less mana per kill**. Nothing left to buy changes his kill speed much;
the big talents are all behind him at 44 points if he followed any guide.

**A slightly better solo 51 than Timesaver's, if he ever respecs anyway** (calc, mine, unpublished): take Dark
Inspiration at 1/5 instead of 5/5 (one point is needed to open row 6) and put the 4 points into Shadow Focus 5/5 and
Mental Strength 5/5 or Improved Mind Blast. Gain: about +1% damage. **Not worth a respec on its own.**

**Is a respec worth it now?** Only if a core talent is missing. The first reset costs 1g (B/C, S6), a sixth of his gold.
- Respec if he lacks any of: Spirit Tap 5/5, Mind Flay + Improved Mind Flay 2/2, Shadow Weaving 3/3, Darkness 5/5,
  Shadowform, Vampiric Embrace, Wand Specialization 2/2. Each of those is +5% or more, or his mana engine; 1g buys it
  back within an hour of questing.
- Do not respec for: Improved Mind Blast vs none, Blackout vs Shadow Focus, Dark Inspiration ranks, Early Demise,
  Silence, Improved Psychic Scream, Twin Disciplines vs Mental Strength. Each is 1-2%; fix them with the 7 points.
- If he has points in Holy in the Shadow spec (Twilight Focus 3, a raid-build habit): leave them; move nothing.
- If he has no Meditation and no Disc points at all (a 13/0/38-style or deeper Shadow build): the next 7 cannot reach
  Meditation (it needs 10 Discipline points first, 13 for 3/3). Then spend them: Wand Specialization 2 first, then
  Shadow Focus to 5, then Improved Mind Blast. Do not respec for Meditation unless the in-game check in section 7
  shows it adds to Spirit Tap.

**Zero downtime, what the talents say:** Spirit Tap is up for 15 s after every kill, so the cheapest mana is the mana
spent in those 15 s: pull the next mob at once and front-load the expensive spells (Shield, Mind Blast, Pain, Plague)
inside the window; Mind Flay to the last tick; wand from about 25% health (the wand costs nothing and Spirit Tap keeps
ticking). Vampiric Embrace on every mob that lives more than a few seconds: it heals him for 20% of his Shadow damage
and its death is also a Spirit Tap trigger (so a mob finished by a party member, a pet or a DoT tick still counts).

### 3b. Holy for 5-player dungeons, 53 to 60

**Recommended at 53: 13/31/0, growing into 17/34/0 at 60 with no respec** (calc, mine; the 60 end point is the
RankedBoost / Timesaver raid split, B):
- Discipline 13: Twin Disciplines 5, Mental Strength 5, Meditation 3.
- Holy 31: Holy Specialization 5, Improved Renew 3, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1,
  Spirit of Redemption 1, Litany of Light 2, Spiritual Guidance 5, Spiritual Healing 2, Prayer of Mending 1.
- 54: Spiritual Healing 3/3. 55: Inner Focus. 56-58: Silent Resolve 3. 59-60: Holy Reach 2. Ends 17/34/0.
- Method's 16/35/0 is the same build with Mental Strength 4/5 and one more Holy point (a flex point: Twilight Focus,
  Holy Nova or Blessed Recovery). On fights with heavy raid damage Method moves 2 Mental Strength into Twilight Focus.

Why this over a Penance build while leveling: it keeps every passive that scales (Spiritual Healing +10%, Divine Fury,
Improved Healing, Meditation's 94 mp5 at 250 Spirit) and adds Prayer of Mending; and the Holy slot never needs a reset.

**The other choice at 53: 21/23/0 Penance** (toward Method's 21/30/0): Discipline 21 = Wand Specialization 2, Twin
Disciplines 5, Mental Strength 5, Inner Focus 1, Meditation 3, Improved Shield 3, Soul Warding 1, Penance 1; Holy 23 =
Holy Specialization 5, Improved Renew 3, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1, Holy Reach 2,
Holy Nova 1 (Holy row 5 opens only at 20 Holy points, so Litany and Spiritual Guidance cannot be reached before 54 on
this split). That is why I rank it second before 60: at 53 it has no Spiritual Guidance, no Spiritual Healing and no
Litany, and the 3 filler points are weak.

**If he followed Timesaver's Holy leveling build (14/32/5)**: at 53 that is Wand 2, Spirit Tap 5, Twilight Focus 3,
Improved Renew 3, Twin Disciplines 3, Mental Strength 5, Meditation 3, Divine Fury 5, Holy Nova 1, Inspiration 1, Holy
Specialization 2, Searing Light 2, Improved Healing 3, Spirit of Redemption 1, Litany 2, Spiritual Guidance 2,
Spiritual Healing 1 (order: S1). That build is written for a priest with one spec who also quests in it. With dual
spec, the 5 Spirit Tap, 2 Wand and 2 Searing Light points do nothing in a dungeon (9 points). A 1g reset to 13/31/0
moves them into Spiritual Guidance 5/5, Spiritual Healing, Holy Specialization and Prayer of Mending: about +8% healing
(Spiritual Healing one more rank +3.3%, Spiritual Guidance 3 more ranks = 15% of Spirit, about +37 healing at 250 Spirit
or +3% on a 1,000-point heal, +3% crit = +1.5%) and Mending five levels early; it gives up Twilight Focus and Holy Nova. **That reset is worth 1g if he will heal more than two or three dungeons before 60.**

### 3c. At 60: the two healing builds, checked talent by talent

Method's two builds (S4, Dec 16) both fit the real tree. Method does not itemise them; these are the only ways the
named talents and the row gates add up:

**Deep Holy raid, 16/35/0**: Discipline: Twin Disciplines 5, Silent Resolve 3, Mental Strength 4, Inner Focus 1,
Meditation 3 (row 3 opens at 10: 5 + 3 + 4 = 12, passes). Holy: Holy Specialization 5, Improved Renew 3, Divine Fury 5,
Inspiration 3, Holy Reach 2, Improved Healing 3, Holy Binding 1, Litany 2, Spirit of Redemption 1, Spiritual Guidance 5,
Spiritual Healing 3, Prayer of Mending 1 = 34, plus 1 flex (Twilight Focus 1, Blessed Recovery 1 or Holy Nova).
Skipped on purpose: Improved Shield and Soul Warding (tank rage), Mental Agility (raid mana goes to cast-time heals).

**Penance hybrid, 21/30/0**: Discipline: Wand Specialization 2 (S5 names it; Silent Resolve 2 fits as well), Twin
Disciplines 5, Mental Strength 5, Inner Focus 1, Meditation 3, Improved Shield 3, Soul Warding 1, Penance 1 = 21
(Penance's row opens at 20: passes exactly; **there is no room for Renewed Hope, Divine Aegis or Power Infusion**).
Holy: Holy Specialization 5, Improved Renew 3, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1, Litany
2, Spiritual Guidance 5, Spiritual Healing 3 = 30. No Prayer of Mending (needs 31 Holy), no Spirit of Redemption.

**What the logs say (S10, B: one site reading Warcraft Logs through forevermeta.gg; parses read Dec 21, so six days
after the Dec 15 tuning):** median healing per second of the top 50 parses per boss, 23 bosses, 55,603 parses:
Restoration Druid 1,009; **Holy Priest 922** (Barrow Deeps 952, Hyjal 935), build shown 18/33/0; Shaman 730; Paladin
681; **Discipline Priest 676** (Barrow Deeps 723, Hyjal 669), build shown 31/20/0. The page notes Discipline priests
are often parked on tanks, so the gap overstates the difference. Still: **after the tuning, top Holy priests heal 36%
more than top Discipline priests (922 / 676), and nothing supports moving the raid slot to deep Discipline.** The site
does not split out the 21/30 hybrid (it would be counted as Holy).

**What players plan (S9, B: 11,450 Holy-led builds made in that site's planner, not what is played):** most-saved Holy
builds 18/33/0 and 19/32/0. Share of Holy builds taking each talent: Spiritual Guidance 96%, Holy Specialization 90%,
Divine Fury 89%, Meditation 89%, Twin Disciplines 87%, Improved Healing 84%, Spiritual Healing 80%, Improved Renew 79%,
Mental Strength 75%, Inspiration 72%, Spirit of Redemption 71%, Holy Nova 70%, Twilight Focus 68%, Inner Focus 67%,
Holy Binding 65%, Litany 61%, **Improved Shield 60%, Prayer of Mending 57%, Soul Warding 49%**, Mental Agility 48%,
Searing Light 35%, Silent Resolve 34%, Holy Reach 31%, **Penance 31%**, Wand Specialization 23%. So half the planned
Holy builds take Soul Warding (the shield build) and a third take Penance; Method's "no shields in raid" is not what
most planners do. 18/33/0 is the 16/35/0 archetype with 2 more Discipline points (most likely Improved Shield or Mental
Agility; the page did not itemise the Discipline side).

**What else is published** (all B or C):
| Split | Who | Note |
|---|---|---|
| 16/35/0 raid | Method Dec 16; ConquestCapped Dec 1 | the same build and the same two swaps, word for word |
| 17/34/0 raid | Timesaver calculator (Dec 23 page), RankedBoost Dec 19 | same archetype |
| 18/33/0 raid | talentsforever.com (S9, S10: its most-saved Holy build and the one on its tier list); Warcraft Tavern (pre-launch image) | same archetype |
| 21/30/0 dungeon | Method, ConquestCapped, Timesaver | agreed |
| 31/20/0 Discipline raid, 33/18/0 Discipline dungeon | Timesaver calculator | listed as Discipline builds, no verdict against Holy |
| "Holy Raid Build 36/15" | raiddex.com (search title only, C) | not opened; cannot say which tree is which |

**What nobody has shown since Dec 15:** whether deep Discipline (31/20: Power Infusion on himself and a target, +20%
healing for 15 s; Divine Aegis; Renewed Hope's +10% crit) now beats 21/30 or 16/35. Method's Dec 16 page mentions
Soul Warding's 60% but not Power Infusion and gives no 31-point build. The logs above (Dec 21) are the only evidence:
Holy 922 against Discipline 676. No source compares 21/30 with 16/35 in numbers.

**My order at 60:** (1) the raid slot: 16/35/0 or the 17/34/0 he already has from 3b: do not pay to move one point.
(2) The second slot: 21/30/0 if his dungeon and 10-player nights are frequent; see 3d before giving up Shadow.

### 3d. Is there a reason to keep Shadow at 60?

Yes, one, and it is gold. In numbers:
- He has 6g. Ahead of him: Artisan Enchanting 5g, level-60 spell ranks about 2g 80s plus the books (note 09), the epic
  mount, raid consumables every week. Every source of that gold at 60 is solo: quests, farming, cloth, fishing.
- Shadow's solo multipliers have no Holy equivalent: Shadowform x1.10 and half mana, Darkness x1.10, Weaving up to
  x1.15 (together x1.39), Improved Mind Flay +39% on the filler, Spirit Tap's doubled Spirit. Both healing builds
  have none of them and Spiritual Guidance gives only 8% of Spirit as damage. I have no Forever measurement of Holy
  solo kill speed; on the multipliers alone Shadow kills at least 40% faster and drinks far less.
- What the second healing spec buys: Penance, Soul Warding and Improved Shield in 5-player dungeons and Barrow Deeps
  (Method, B). 17/34/0 heals those too; the hybrid is a refinement, not a requirement.
- The swap is cheap in both directions (reset 1g, then 5g, 10g; one step back per week without a reset: C, S6).
**Recommendation:** keep Shadow in the second slot at 60 until the gold list above is paid (rework it to a farming
build: drop Dark Inspiration to 1, Shadow Focus 5/5). Move the slot to 21/30/0 when his raid actually asks him to heal
Barrow Deeps or movement fights in a way 17/34/0 struggles with, or when Shadow is no longer earning. One reset a week
at most keeps the price at 1g (if the decay is as reported).
A third option nobody has written up: Forever's Discipline tree has a Smite kit (Power in Light, Holy Precision,
Searing Light). Whether a healing build with those farms acceptably is unknown in Forever; not recommended blind.

---

## 4. Respec and dual spec rules (S6 unless marked; nothing here is from Blizzard except where it says so)

| Rule | Grade |
|---|---|
| Dual spec: level 40 (A, class deep dive), bought once at a class trainer in a capital for 50g (C, player reports). He has it | A / C |
| Swapping between the two specs: free, out of combat and outside battlegrounds (C, one site). Cast time, cooldown, whether it needs a city or rest area: unknown in Forever | C |
| Talent reset: 1g the first time, 5g the second, 10g the third, "climbing toward a 50g cap"; nobody has reported a step above 10g | C |
| The price falls one step for each week without a reset (S6 attributes it to Blizzard via TechRadar via Destructoid: third hand) | C |
| A reset clears only the spec that is active when he confirms. **Check which spec is active before clicking** | C |
| Whether the two specs share one price counter: sources disagree (one site: separate; a forum player: resetting one raised the other) | unknown |
| Legacy talent reset: 10g (C, one report) | C |
| Beta only (A, Oct 26 notes): 1 silver, back to 1 silver after an hour. Not live | A |
| Dec 7 hotfix "refunds points spent on some early-development Priest and Hunter talents" (S6; ConquestCapped has the same line, note 07 called it noise). Two sources now. **He may have unspent points if he had one of those talents** | B |
| Nov 13 hotfix: the second spec no longer clears action bars on logout (S6) | B |
Icy Veins has a news item "Will Blizzard change the respec cost before 2026 is over?"
(https://www.icy-veins.com/wow-forever/news/will-blizzard-change-the-respec-cost-before-2026-is-over/): not opened.

---

## 5. Corrections to the README

1. **"T" on a talent is not always today's game.** The fetch tool serves stored copies of Wowhead's tooltip endpoint and
   prints the copy date. Improved Mind Flay (spell 1225139) came back as a **Nov 15** copy saying 20%, which is what the
   README's section 2 states as T ("each tick 20% stronger"). Since the Dec 4-7 tuning it is 25% (Blizzard's post, per
   note 07) or 35% (Timesaver's Dec 23 client read). The README line should read "25% or 35%, check in game". Every
   other talent or spell marked T there should carry its copy date; the ones touched by December hotfixes need a
   re-read: Shadow Weaving, Vampiric Embrace, Penance, Soul Warding, Power Infusion, Shield ranks.
2. Icy Veins' "the final tick is worth 44% more" (note 02) is the 20% value (1.2 x 1.2 = 1.44) and so pre-tuning. At 35%
   the last tick is 82% bigger than the first and 44% of the whole channel.
3. Shadow Weaving is 3% a stack, 15% at 5 (B, two sources, Dec 4-7); the README does not state it.
4. Spirit Tap's chance (README in-game check 4): 100% at 5/5 in both dumps (B). The open question is now different:
   does its "50% regeneration while casting" add to Meditation's?
5. "Dec 7: Priest and Hunter talents removed, with points refunded" is in two sources now (S6 and ConquestCapped), not
   one: stop calling it noise; ask him whether he has unspent points.
6. README section 6 says Method's hybrid has Penance + Soul Warding "21/30/0": confirmed against the tree, with the
   detail that 21 Discipline points leave **no** room for Renewed Hope, Divine Aegis or Power Infusion, and 30 Holy
   leave no Prayer of Mending or Spirit of Redemption.
7. Litany of Light: 5% a rank, 10% at 2/2 (S5); S5 notes "some guides quote 20%". Both dumps say 10%.
8. Improved Healing covers Lesser Heal, Heal, Greater Heal, Penance and Prayer of Mending: **not Flash Heal**, not
   Prayer of Healing (B2). Worth knowing for the "alternate heals" habit: Flash Heal stays full price.
9. Respec ladder: the README's note 09 line "1g, 5g, 10g ... toward 50g, decays weekly" is right as far as anyone
   knows, but every part of it is C; no Blizzard source for live prices exists in what I read.

## 6. What I could not verify (budget ran out; a later session should open these first)

- https://talentsforever.com/priest/raid/course/raid-builds ("18/33/0" itemised) and forevermeta.gg itself (the log
  reader behind S10): the per-talent raid build and any split of the Penance hybrid.
- https://mobalytics.gg/wow-forever/priest-guides : Mobalytics hosts the guides signed "DoubleZug" (a search shows
  .../classes/restoration-druid-guide-doublezug). **I found no DoubleZug priest sheet by search and could not open the
  index.** Priest pages there: /classes/holy-priest-guide, /classes/discipline-priest-guide,
  /classes/discipline-priest-guide-progress, /classes/priest-leveling-guide-1-60, /classes/priest-leveling-guide-yumytv,
  /classes/priest-pvp-guide (Hydra), /classes/hydra-s-shadow-pvp-guide.
- https://timesaver.gg/guides/wow-forever/priest/shadow/talents and .../holy/talents (reasoning per talent).
- https://foreverchanges.pro/builds/priest (a build planner with change history).
- Wowhead's Forever talent calculator needs a real browser (JavaScript); the built-in browser can read it and give
  per-rank spell ids, which is the route to true T grades for all 52 talents.
- Spell ids for most talents (only these are known: Improved Mind Flay 1225139, Dark Inspiration 1326159, Devouring
  Contagion 1309950, Early Demise 1310076, Holy Precision 1309957, and Classic-range ids that may or may not be reused).

## 7. Open in-game checks and the questions to ask him

**Questions (his talents do not sync):**
1. Shadow spec: points in each tree (x/y/z) and the rank of: Spirit Tap, Shadow Focus, Blackout, Improved Mind Blast,
   Improved Shadow Word: Pain, Shadow Reach, Improved Mind Flay, Dark Inspiration, Shadow Weaving, Devouring Contagion,
   Silence, Early Demise, Darkness, Shadowform, Wand Specialization, Twin Disciplines, Mental Strength, Meditation,
   Inner Focus, Mental Agility, and anything in Holy.
2. Holy spec: x/y/z and whether it has Spirit Tap, Wand Specialization, Searing Light, Holy Nova, Twilight Focus;
   ranks of Spiritual Guidance, Spiritual Healing, Litany, Improved Healing, Divine Fury, Holy Specialization,
   Inspiration; whether he has Prayer of Mending or Penance.
3. Any unspent talent points in either spec (the Dec 7 refund)?
4. What the trainer quotes for a talent reset today (in each spec, if the quote differs), and whether he has ever reset.
5. At 60: how many nights a week raiding against dungeons, and whether his raid has asked him for a role.

**Checks only his client can settle (each takes under a minute):**
1. Improved Mind Flay tooltip at 2/2: 20, 25 or 35%? (Decides whether Mind Flay's last tick is 40%, 41% or 44% of it.)
2. Meditation with Spirit Tap up: read the mana regeneration line on the character sheet (or watch 5 s of ticks) while
   casting, with Spirit Tap up, in the spec that has Meditation, and compare with out-of-combat regeneration. 50% of
   the doubled-Spirit number means they overlap; 100% means they add (then Meditation is the best 3 points at 54).
3. Shadow Weaving tooltip (2% or 3% a stack) and whether each Mind Flay tick adds a stack (watch the debuff count).
4. Penance, Prayer of Mending, Power Infusion and Silence tooltips in the talent preview: mana cost, cooldown, and
   whether Penance can be channeled while moving.
5. Swapping specs: where it can be done, the cast time, and whether he keeps his mana.
6. Twin Disciplines: does a Mind Flay tick or a Shield absorb rise by 5%?

## 8. Recommendations for Edgarr, by value per silver or hour

1. **Free, 2 minutes:** tell a session his two builds (questions 1-3). Every other line here depends on it.
2. **Free:** spend the next Shadow points as in 3a (Meditation 3/3 at 54, then Shadow Focus, then Mental Agility).
3. **Free, habit:** never cut Mind Flay's last tick (40-44% of the channel); pull the next mob inside Spirit Tap's
   15 s and spend the expensive spells there; Vampiric Embrace on anything that lives 10 s.
4. **1g, only if true:** reset the **Holy** spec to 13/31/0 if it still carries Spirit Tap, Wand Specialization or
   Searing Light (about +8% healing and Prayer of Mending now). Make sure Holy is the active spec when confirming.
5. **1g, only if true:** reset **Shadow** if a core talent in 3a's list is missing. Otherwise never.
6. **At 60, 0g:** the Holy slot is already the raid build (17/34/0). Keep Shadow as the gold-making slot until
   Artisan Enchanting, the 60 ranks and the mount are paid; move it to 21/30/0 when raiding asks for it (1g).
7. **Do not** reset twice in one week: the second costs 5g, most of what he owns.
