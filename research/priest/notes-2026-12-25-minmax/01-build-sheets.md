# 01. Dubble Zug's build sheets and other Forever priest theorycraft tools (Dec 25, 2026)

Research agent 01. Grades as in the brief: **T** Forever tooltip read by me (none in this note: the fetch budget ran out),
**A** Blizzard, **B** Forever guide or tool, unchecked by us, **C** one site or comment, **OWN** his records.
A new kind of B appears here and is marked **B-sim**: the open-source WoW Forever simulator, whose numbers come from the
game's own data files and from combat logs with the method written down. It is the strongest non-tooltip source found so
far, but nothing in it was checked against a tooltip by me.

**What I could not do.** WebFetch's shared budget ran out after 20 calls. Not read: DoubleZug's Mobalytics profile and
build list (the site refused the fetch three times), his two Wowhead gear sets (the page needs JavaScript), the Mobalytics
Shadow guide and Shadow BiS list, timesaver.gg's sim, ConquestCapped's "DPS sims" page, and the two small GitHub priest
simulators. No tooltip was read. Everything from the simulator was read through GitHub, file by file.

## 1. Who "Dubble Zug" is, and what was found

| Thing | What it is | Forever? | Date | Grade |
|---|---|---|---|---|
| **DoubleZug** on Mobalytics, `https://mobalytics.gg/wow-forever/profile/doublezug/classes` | Author profile: class guides and tier lists (a "Healer Tier List" exists at `.../profile/doublezug/tier-lists/healer-tier-list`) | Yes (URL) | not readable | found by search, page not opened |
| **Priest Leveling Guide (Level 1-60)**, `https://mobalytics.gg/wow-forever/classes/priest-leveling-guide-1-60` | DoubleZug's guide; read twice | Yes | updated **Dec 4, 2026** (before the Dec 15 tuning; that tuning changed nothing in Shadow, see 3.6) | B |
| **Double Zugg**, level 60 Undead Priest, US PvP realm, `https://outof.games/realms/forever/character/us/double-zugg/` | Almost certainly the author's own character: gear, talents and stats as of Dec 3-4 | Yes | Dec 4, 2026 | C (one armory site) |
| Wowhead gear sets **"DoubleZug Attainable"** `https://www.wowhead.com/forever/gear-set/doublezug-attainable-217206` and **"double zug pre"** `https://www.wowhead.com/forever/gear-set/double-zug-pre-216405` | Very likely the "build sheets": a pre-raid set and an "attainable" set. Wowhead says both are current for patch 1.60.1. The item lists load by script and I could not read them | Yes (URL) | unknown | **not read** |
| Google Sheet `1lv1vWuN91ZpYY_76arZmkZRMUt_-GumJ1bCkpLQPUFI` | "Holy Sh*t !!!" by Arcaneanus: a hybrid Smite priest sheet for **private vanilla servers** | **No** | undated, old | discard |
| Google Sheet `1QKe-7yM075MW4gxrNqUjUQ1ZwPRzW626bIkfqEl-0vI` | A **Project Ascension** build planner, "last updated 05/01/2020" | **No** | 2020 | discard |
| **wowsims/forever**, `https://github.com/wowsims/forever`, live at `https://wowsims.com/forever` | The open-source simulator for WoW Forever. Has a Shadow priest sim (gear presets, stat weights, rotation) and a healer priest sim (Holy and Disc test builds) | Yes | last priest commit **Dec 23-24, 2026**; took the Dec 15/16 tuning from the game files on Dec 15 | B-sim |
| Mobalytics Holy and Discipline guides by "FF" (`.../classes/holy-priest-guide`, `.../classes/discipline-priest-guide`) | Beta-era stubs, level 30 builds, "BiS later" | Yes | **Sep 16-17, 2026 (beta)** | stale, ignore |
| `github.com/Nomax89/vanilla-priest-simulator` ("Vanilla WoW Forever Priest Simulator", one HTML file, Dec 16) and `github.com/bryan970/guildsim` ("Priest stat planning", Nov 24) | Two hobby tools, no stars | says so | Dec 16 / Nov 24 | not read |
| Not opened: `timesaver.gg/tools/wow-forever/sim`, `conquestcapped.com/guides/wow-forever/dps-sims/`, CurseForge addons "Holy Math", "SpellCoda Forever", "Healing Efficiency Lab" | Leads for a later pass | unknown | unknown | not read |

**How sure.** That DoubleZug = "dubble zug": high (Mobalytics author, a character of that name, two Wowhead sets with
the name). That the two Wowhead sets are the "build sheets" he meant: medium; the Mobalytics profile may also hold build
pages I could not open. The main session's built-in browser can open both gear sets and the profile in a minute.

## 2. DoubleZug's material

### 2.1 His character at 60 (outof.games, Dec 4; C)
Talents **14 / 3 / 34**:
- Discipline 14: Wand Specialization 2, Twin Disciplines 5, Mental Strength 3, Inner Focus 1, Meditation 3.
- Holy 3: Twilight Focus 3.
- Shadow 34: Shadow Focus 5, Spirit Tap 5, Improved Shadow Word: Pain 2, Mind Flay 1, Improved Mind Flay 2, Dark
  Inspiration 4, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2, Early Demise 2, Darkness 5,
  Shadowform 1.

Gear (fresh 60, mostly dungeon and quest): Brewmancer Nightcap, Courier's Clasp, Thuzadin Mantle, Deep Woodlands Cloak,
Robes of the Royal Crown, Virtuous Bracers, Magister's Gloves, Thuzadin Sash, Skyshroud Leggings, The Postmaster's
Treads, Eye of Orgrimmar, Jereman's Bauble, Smokey's Lighter, Jewel of the Guard Captain, Scepter of the Unholy
Revelation, Faintly Glowing Orb, **Woestave** (wand). Edgarr already wears two of these (Deep Woodlands Cloak, Jewel of
the Guard Captain); Woestave is the Sunken Temple quest wand our README lists (51.3 dps, +11 Shadow).

Sheet stats: health 3,697, mana 5,146, spell power 169, healing 181, spell crit 5.84%, Spirit 204, Intellect 270,
Stamina 172, "mana regen 158". **That last number checks the regen formula in 3.4**: 5 x (6.25 + 204/8) = 158.75.

### 2.2 His leveling guide (Mobalytics, Dec 4; B, no working shown)
- **Order to 40**: Spirit Tap 5, Improved Shadow Word: Pain 2 (10-16); Shadow Focus, Mind Flay, Vampiric Embrace,
  Shadow Weaving 3, Silence, Devouring Contagion, Darkness (17-39). Shadowform at 40 by a respec ("or wait until 42 to
  save gold for the mount").
- **Order 41-60** (the only 40-60 point order any guide has given us): **Twilight Focus 3 (41-43), Wand Specialization
  2 (44-45), Twin Disciplines 5 (46-50), Mental Strength 3 (51-53), Meditation 3 (54-56), Inner Focus (57), Mental
  Agility 3 (58-60)**. The guide's level ranges do not add up exactly (the fetch noted it), and his own level 60
  character has no Mental Agility and has Early Demise and Dark Inspiration instead, so treat the tail as loose.
- **Rotation after 40**: Shadowform before the pull; Mind Blast first; Shadow Word: Pain; Devouring Plague on a target;
  Mind Flay twice, then Mind Blast again; Shield; wand. Before 40: shield, put the DoTs on several mobs, wand, chain
  Spirit Tap.
- **Stat order**: Spirit, spell power, Intellect, crit / mp5, Stamina, hit, haste last ("haste does not speed up DoTs
  or HoTs in Forever"). "1 mp5 is about as valuable as 1 Spirit." No math behind either.
- **Consumables named** are low-level (Minor Wizard Oil, Minor Arcane Elixir, Elixir of Wisdom, armor kits). Nothing
  for 50-60. "Minor Wizard Oil was nerfed but is still very strong."
- **Claims about Forever**: Fear Ward and Devouring Plague are baseline; Shadow Word: Pain and Renew can crit;
  wand-walking is weaker; "weapon spell power matters more in Forever" (unclear, unchecked); Wand Specialization is
  "by far the most impactful talent for the early game".
- No gear list on the page ("see Shadow Priest gear by slot at 60", a page I could not open).

## 3. The WoW Forever simulator (wowsims/forever): what it says about priests

Everything here is **B-sim**. Paths are in the repository at commit `81ff9b7` (Dec 24). The spell numbers themselves
(base values, coefficients) are generated from the game files into a database I did not open; the code and its
comments give the rules.

### 3.1 Shadow: build, stat weights, hit cap (`ui/specs/priest/dps/`)
**Talent string** `00530200103-3-50042201251312051`, decoded with the field order of `proto/priest.proto`: **14/3/34**
- Discipline: Twin Disciplines 5, Silent Resolve 3, Mental Strength 2, Inner Focus 1, Meditation 3. (Decoded by field
  order; if the calculator's order differs, positions 4 and 6 could be other talents. DoubleZug's character has Wand
  Specialization 2 and Mental Strength 3 in their place.)
- Holy: Twilight Focus 3.
- Shadow: Shadow Focus 5, **Spirit Tap 0**, Blackout 0, **Improved Mind Blast 4**, Improved Shadow Word: Pain 2,
  **Shadow Reach 2**, Mind Flay, Improved Mind Flay 2, **Dark Inspiration 5**, Vampiric Embrace, Shadow Weaving 3,
  Silence, Devouring Contagion 2, **Early Demise 0**, Darkness 5, Shadowform.
- So the raid build is the leveling build with Spirit Tap's 5 points moved to Improved Mind Blast and Shadow Reach.
  It agrees with Timesaver's raid 15/3/33 to within a point.

**Stat weights** (`presets.ts`; "Measured with the sim's stat weights on the defaults build in the Pre-Raid BiS gear";
180 s raid boss, level 63, full raid buffs, flask and elixirs). Spell damage = 1.00:

| Stat | Shadow | Smite build |
|---|---|---|
| Spell damage | 1.00 | 1.00 |
| Shadow damage | 1.00 | 0.19 |
| Holy damage | - | 0.81 |
| Intellect | 0.26 | 0.58 |
| Spirit | not listed (0) | 0.57 |
| Hit rating | 1.20 | 0.37 |
| Crit rating | 0.99 | 0.32 |
| Haste rating | **-0.09** ("haste rating loses damage on it") | 0.43 |
| mp5 | 0.01 | 1.46 |
| **Spell Piercing** | **2.49** | - |

- Hit cap in the sim: **17% Shadow hit** against a level 63 boss, Shadow Focus's 5% counted in it. Same number as our
  README's "17% on a boss".
- **Spell Piercing** is a Forever stat our README does not mention. Commit notes of Dec 14-15: each point beyond the
  target's resistance takes **1/6 of a percent** off a binary spell's miss (measured 0.165 per point, [0.160, 0.177],
  on raid logs and on level 63 dungeon mobs), and a Mind Flay tick takes its piercing bonus in full. At 2.49 per point
  it is the best stat per point on the Shadow list. Which items carry it, and whether any is in his reach: unknown
  (not searched).
- These weights are for a raid boss with every buff and no kills. **They are not leveling weights**: Spirit is worth
  nothing there because Spirit Tap never procs and mana lasts 180 s. While questing, hit is still worth nothing
  (README) and Spirit still matters.
- "Hit rating" and "crit rating": the sim names them as ratings. How many rating points make 1% at 60 in Forever was
  not read. Treat the two weights as "per whatever unit the item shows" until checked.

**Rotation the sim runs** (`defaults.siml`, updated Dec 23):
1. Before the pull: Shadowform; Mind Blast timed to land at the pull (cast starts 1.5 s before).
2. Shadow Word: Pain if it is not on the target. On packs: keep it on up to 5 targets.
3. Devouring Plague whenever it is not on the target (so on cooldown).
4. Mind Blast on cooldown.
5. **Shadow Word: Death on cooldown** (in a raid, with healers; our README's "finisher only" is the solo rule).
6. Inner Focus, then Mind Flay.
7. Mind Flay, **channelled to its third tick, never cut** (Improved Mind Flay ramps each tick, 3.3).
- Undead: **Dark Sacrifice when mana is at or below 2,000**. Mana potion at 25% mana on one target, at 50% on packs.
- Vampiric Embrace is commented out of the damage rotation.
- Against elementals: Potion of Elemental Purging two minutes before the pull, Spellblasting potion only otherwise.

**Consumables in the sim's Shadow raid build**: Flask of Supreme Power, **Baked Salmon**, Demonic Rune, **Wizard Oil**
(not Brilliant: agrees with "Brilliant is not available yet"), five elixirs at once: **Elixir of Shadow Power, Greater
Arcane Elixir, Greater Mageblood Elixir, Elixir of the Owl, Elixir of Greater Fortitude**; Major Mana Potion, Major
Spellblasting Potion, **Cerebral Cortex Compound** (Blasted Lands). The five elixirs confirm the "one per kind, kinds
are separate" rule of our README from a second, independent source.

**Enchants in the sim's Shadow sets**: Arcanum of Focus (head and legs), Necklace Spell Power, Bracer Greater
Spellpower, **Mystic Rugged Armor Kit** on chest, hands and feet (the tier above his Mystic Thick kits), "2H Weapon
Spellblasting" on a staff, Cloak Lesser Shadow Resistance. Tooltips not read.

**Pre-Raid BiS, Shadow** (`gear_sets/pre_raid.gear.siml`; names only, no tooltips read, sources unknown):
| Slot | Item | Slot | Item |
|---|---|---|---|
| Head | Spellweaver's Turban | Waist | Belt of the Archmage |
| Neck | Nacreous Shell Necklace | Legs | Master's Leggings of Shadow Wrath |
| Shoulder | Virtuous Epaulets | Feet | Master's Boots of Shadow Wrath |
| Back | Arcanoweave Cloak | Rings | Songstone of Ironforge, Don Rodrigo's Band |
| Chest | **Robe of Winter Night** | Trinkets | Weakness Analyzer, Eye of the Beast |
| Wrist | Tearfall Bracers of Shadow Wrath | Weapon | Headmaster's Charge (staff) |
| Hands | Gloves of Spell Mastery | Wand | Skul's Ghastly Touch |

**Phase 1 BiS, Shadow** (`defaults.siml`, Dec 23): Crown of the Hollow Queen, Shockseed Amulet, Deepburn Mantle,
Decayer's Drape, Vest of Unshackled Beasts, Bracers of the Unmade King, Gloves of Distant Self, Belt of the Archmage,
Leggings of Overwhelming Power, Shriekstep Slippers, Signet of Darkhallow, Brilliant Watcher's Signet, Weakness
Analyzer, Prism of Duality, Soulrip Staff, Wand of Forgotten Wails.

What this tells us: the sim's pre-raid Shadow list leans on **"of Shadow Wrath" random greens** in three slots and on
Robe of Winter Night (41g on our house, README). "of Shadow Wrath" is one of the suffixes README check 5 asks him to
hover; it matters at 60.

### 3.2 Healing: builds, weights, consumables (`ui/specs/priest/healer/`)
Both builds are named "Testing" and the gear set is marked developer-only. Read them as the sim team's working
defaults, not as a tuned recommendation.

- **Holy** `00500502103-33505003030121531` = **16/35/0**: Twin Disciplines 5, Mental Strength 5, Mental Agility 2,
  Inner Focus, Meditation 3 | Twilight Focus 3, Improved Renew 3, Holy Specialization 5, Divine Fury 5, Inspiration 3,
  Improved Healing 3, Holy Binding, Litany of Light 2, Spirit of Redemption, Spiritual Guidance 5, Spiritual Healing 3,
  Prayer of Mending. **Same 16/35/0 as Method's deep Holy raid build** in our README.
- **Disc** `005005031330011531-335020030301` = **31/20/0**: Twin Disciplines 5, Mental Strength 5, Mental Agility 3,
  Inner Focus, Improved Power Word: Shield 3, Meditation 3, Soul Warding, Penance, Renewed Hope 5, Divine Aegis 3,
  Power Infusion | Twilight Focus 3, Improved Renew 3, Holy Specialization 5, Divine Fury 2, Inspiration 3, Improved
  Healing 3, Holy Binding.
- **Results after the Dec 16 tuning** (commit of Dec 15): Holy, 10-player raid healing **445.0 HPS** (was 357.9);
  Disc **283.9** (was 239.2). On the sim's own test fight, deep Holy out-heals 31-point Disc by more than half. This
  supports "no guide recommends 31-point Discipline for raids" with a number.

**Healer stat weights** (healing power = 1.00; the file gives no comment on how they were measured, so they may be set
by hand):
| Stat | Holy, raid | Holy, single target | Disc, raid | Disc, single target |
|---|---|---|---|---|
| Healing power | 1.00 | 1.00 | 1.00 | 1.00 |
| Intellect | 0.30 | 0.35 | 0.20 | 0.20 |
| Spirit | 0.25 | 0.30 | 0.10 | 0.15 |
| mp5 | 0.60 | 0.60 | 0.19 | 0.40 |
| Crit rating | 0.23 | 0.30 | 0.48 | 0.70 |
| Haste rating | 0.48 | 0.50 | 0.10 | 0.15 |

Against ours (`priest-stat-weights.py`, two profiles): the sim's Holy numbers sit on our **"mana lasts the fight"**
profile (healing 1, Spirit 0.25, which is just Spiritual Guidance) with a modest value on Intellect and mp5. Our
**"mana runs out"** profile (Spirit 2.0, Intellect 1.6, mp5 5.7) is five to ten times higher on regen stats. The sim's
180 s fight with potions and runes does not run a Holy priest dry; a long raid fight without them would. Both are
defensible; the profile to use depends on fight length, and his own dungeon logs can say which he is in.

**Healer consumables the sim picks by default**: **Sage's Tea**, **Lesser Mana Oil**, Major Mana Potion, Demonic Rune,
elixirs: Greater Mageblood, Greater Cleric's, **Elixir of the Grizzly** and **Elixir of Cunning**. The Holy test build
adds Elixir of the Owl and Elixir of Sages and uses food id 249869 (one below Sage's Tea's 249870; name not read).
This matches our Holy kit line for line (Sage's Tea, Lesser Mana Oil, Greater Mageblood, Greater Cleric's).

**The Holy test rotation** (shows what the sim team thinks is worth modelling): mana potion and rune at 50% mana; Renew
(rank 8) on a target without it; Prayer of Mending (rank 3) whenever it can be cast; then a three-heal cycle named
"Litany": **Flash Heal rank 5, Heal rank 4, and a third heal (spell 1240772, rank 4, name not read)**, repeated. The
cycle exists to trigger Litany of Light on every cast. Prayer of Mending in the sim: first heal 0.87 s after the cast,
1.55 s between jumps, 5 jumps (measured, EV-0242, not read).

**Healer pre-raid set** (developer-only, item ids, names not read; slot order is the sim's usual head, neck, shoulder,
back, chest, wrist, hands, waist, legs, feet, ring, ring, trinket, trinket, main hand, off hand, ranged): 14140, 22149,
14139, 19527, 10020, 254061, 254095, 19047, 14137, 275609, 275740, 275738, 10659, 272439, 249454, (none), 249385.
A later pass can read these 16 tooltips.

### 3.3 Talent and spell mechanics as the sim implements them (from the game files; comments quote the tooltips)
| Talent or spell | What the sim does | Against our README |
|---|---|---|
| **Low heal ranks** | +healing coefficient x **clamp((32 + MaxLevel - level) / 20, 0.1, 1)**; MaxLevel is the rank's own (the level before the next rank is learned). The base heal is not reduced. Measured on 727 points from raid logs (3.5) | Replaces the README's C-grade "17 levels then 5% a level" with a measured rule; same answers at 60 |
| Low ranks of **damage** spells | No penalty at level 60 (EV-0246; measured on shaman and druid spells, not priest) | New |
| **Spirit regeneration** | Spirit/4 mana a second up to 50 Spirit; **6.25 + Spirit/8 a second above 50** (3.4) | New, and it matches DoubleZug's sheet |
| **Meditation** | adds its fraction to "Spirit regen while casting" | Agrees (50% at 3/3) |
| **Spiritual Guidance** | two separate effects: % of Spirit to healing, % of Spirit to spell damage. Code note: "14901 excludes Shadowform; **unverified whether Shadowform suppresses it** in game" | Agrees on two numbers; new doubt for a hybrid |
| **Spirit Tap** | X% chance on a killing blow; **a target that dies with his Vampiric Embrace on it always grants it**, whoever gets the kill | Agrees; adds "always" |
| **Improved Mind Flay** | tick n does ramp^(n-1) times the first. At 20%: 1.00, 1.20, 1.44; a full channel averages **1.213** of an unimproved tick, two ticks only 1.10 | Agrees; gives the size of the loss from clipping |
| **Dark Inspiration** | 5 ranks. Mind Blast landing, or Mind Flay's last tick, gives the party X% Spirit for 10 s | README says +15%; rank count is new (DoubleZug stopped at 4/5) |
| **Shadow Weaving** | "X% chance to increase the Shadow damage **you** deal by 3% for 15 s, stacking 5 times": the sim applies it for the casting priest only | New: it is a personal 15%, not a raid debuff |
| **Early Demise** | crit bonus for Shadow Word: Death at or below 20% target health | Agrees |
| **Devouring Contagion** | 25/50% off Devouring Plague's cost; jumps within 5/10 yards | Agrees (2/2) |
| **Twin Disciplines** | damage **and healing** of instant spells, 5 ranks (measured at 5% on Holy Nova's heal at 5/5). Renew and Penance take it | New for healing |
| **Wand Specialization** | +13% / +25% wand damage | New number |
| **Mental Strength** | "% of total Intellect" per rank, 5 ranks (a code comment says 3% a rank; value is read from the game row) | New |
| **Mental Agility** | cost of Smite, Holy Fire and instant spells | New |
| **Improved Healing** | cost of Lesser Heal, Heal, Greater Heal, **Penance and Prayer of Mending** | New |
| **Litany of Light** | code comment: "gain Mana equal to **20%** of the base cost ... if your previous heal was a different spell"; counted per spell, so two ranks of one heal are the same heal. Heals that count: Flash, Lesser, Heal, Greater, Renew, Penance, Prayer of Healing, Prayer of Mending. **Power Word: Shield does not count** | README says 10% at 2/2. One of the two is a per-rank number; his tooltip settles it (already check 4) |
| **Holy Binding** | Flash Heal on someone else heals the priest for X% as much, no threat | Agrees with the name on our list; effect is new |
| **Inner Focus** | next spell free and +25% crit; cooldown starts when the buff is used | New number |
| **Divine Aegis** | crit heals shield for X%; cap 20 x level (1,200 at 60), 12 s | New |
| **Inspiration** | armor on the target after a non-periodic crit heal | - |
| **Power Infusion** (after Dec 16) | +20% damage and healing for 15 s, **on the priest as well as the target** | Agrees |
| **Soul Warding** (after Dec 16) | Power Word: Shield costs 60% less, shorter cooldown | New number |
| **Penance** (after Dec 16) | base heal doubled | - |
| Crit heals | 1.501 x a normal heal (54 groups) | New |
| Undead in the Shadow sim | Touch of Weakness and Dark Sacrifice are modelled; Devouring Plague is baseline | Agrees |
| "Renew 1289450" | a second Renew row, 35 a tick, no coefficient, nothing teaches it | curiosity |

### 3.4 Formulas to re-implement
```
heal_coefficient_share(level, rank_max_level) = 1                                   if rank_max_level == 0
                                              = clamp((32 + rank_max_level - level) / 20, 0.1, 1)
spell_level_share(level, spell_level)         = clamp((spell_level + 32 - level) / 20, 0, 1)   # proc chances of low ranks
spirit_regen_per_second(spirit)               = spirit / 4            if spirit <= 50
                                              = 6.25 + spirit / 8     if spirit  > 50
regen_while_casting                           = spirit_regen x (Meditation fraction [+ Spirit Tap's 50%]) + mp5/5
mind_flay_tick(n)                             = base_tick x ramp^(n-1)      # ramp = 1.20 at Improved Mind Flay 2/2
binary_spell_miss                             = level_miss - piercing_beyond_resistance / 6   (percent points)
shadow_hit_cap_vs_level_63                    = 17%  (Shadow Focus counts)
gear_score_shadow_raid = 1.00*SP + 1.00*ShadowDmg + 0.26*Int + 1.20*HitRating + 0.99*CritRating - 0.09*Haste + 2.49*Piercing
gear_score_holy_raid   = 1.00*Heal + 0.30*Int + 0.25*Spi + 0.60*mp5 + 0.23*CritRating + 0.48*HasteRating
```
What the regen formula gives him: above 50 Spirit, **1 Spirit = 0.625 mp5 out of casting, 0.3125 mp5 while casting**
with Meditation 3/3. Check on our own "mana runs out" weights: 0.3125 x 5.7 (our mp5 weight) + 0.25 (Spiritual
Guidance) = 2.03, and our Spirit weight is 2.0. So `priest-stat-weights.py` already uses a regen slope equal to the
sim's measured one. DoubleZug's "1 mp5 is about 1 Spirit" is wrong by a factor of about three for a priest with
Meditation (1 mp5 = 3.2 Spirit while casting, 1.6 out of casting); under Spirit Tap (double Spirit and 50% while
casting) it is closer to his number.

### 3.5 The low-rank table (EV-0243; raid logs Nov 11-30, 727 points; B-sim, measured)
Share of the +healing coefficient a rank keeps **at level 60**, measured / formula:
Lesser Heal 3 0.09/0.10; Heal 1 0.10/0.10; Heal 2 0.10/0.10; Heal 3 0.21/0.25; **Heal 4 0.555/0.55** (77 groups);
Flash Heal 1 0.10/0.10; 2 0.16/0.15; 3 0.45/0.45; **4 0.76/0.75; 5 1.06/1.00**; **Greater Heal 1 0.87/0.85; 2
1.04/1.00**; Renew 5 0.51/0.45; 6 0.74/0.75; 7 0.99/1.00; Prayer of Healing 1 0.64/0.55; 2 1.01/1.00; 3 1.04/1.00;
Penance 3 0.95/1.00. Holy Nova's heal does not follow the rule at rank 1.

MaxLevel by rank, as the table gives it: Heal 4 = 39; Flash Heal 3/4/5 = 37/43/49; Greater Heal 1/2 = 45/51; Renew
5/6/7 = 37/43/49; Prayer of Healing 1/2/3 = 39/49/59.

Heal 4 by player level (measured / formula): 47-51 about 1.00; **53: 0.94 / 0.90**; 54: 0.84 / 0.85; 55: 0.82 / 0.80;
56: 0.78 / 0.75; 57: 0.71 / 0.70; 58: 0.63 / 0.65; 59: 0.61 / 0.60; 60: 0.555 / 0.55.

For Edgarr at 53: every rank with MaxLevel 41 or more is whole (Flash Heal 4 and up, Greater Heal 1 and up, Renew 6
and up). Heal 4 keeps 90% now and loses 5 points a level. At 60 the whole ranks are those with MaxLevel 48 or more:
Flash Heal 5 and up, Greater Heal 2 and up, Renew 7 and up, Prayer of Healing 2 and up. This confirms the README line
("Flash Heal ranks from 44 and Greater Heal ranks from 46 are whole at 60") and upgrades it from C to measured.

### 3.6 Elixir, scroll and buff stacking as the sim rules it (`docs/consumables.md`, ruling R-0054, evidence EV-0185 and EV-0329 not read)
- **Each stat counts only its strongest elixir or scroll.** Two elixirs that give the same stat do not add. An elixir's
  group is its first effect, so Arcane Elixir (all schools) and Elixir of Shadow Power or Fire Power (one school) are
  two groups and stack. Agrees with README correction 6.
- **Arcane Intellect, Prayer of Spirit (Divine Spirit) and Power Word: Fortitude count in the same per-stat contest.**
  Under them an elixir or scroll that gives no more of that stat adds nothing: "under Arcane Intellect, Elixir of
  Cunning adds its Agility alone and **Scroll of Intellect IV nothing**". Agrees with the README rule and **answers
  README check 3 (scroll beside elixir): the scroll does not add** on the sim's reading.
- Every other raid buff (Mark of the Wild, auras) stacks with elixirs and scrolls.
- **The 2% crit elixirs are one group: Mongoose, Grizzly, Owl, Sages (250338), Whale. Only one applies.** The group is
  keyed on the game's "crit chance %" aura, the same aura for all five, and the sim's healer default drinks **Elixir of
  the Grizzly** (a Strength elixir) for that crit. So the sim's reading of the game files is that **Mongoose's and
  Grizzly's 2% is the same all-crit effect as the Owl's**. This is the strongest evidence yet for README check 1; his
  character sheet still decides it.
- A flask stacks with every elixir. The Blasted Lands buffs (Cerebral Cortex Compound and the other four) are one at a
  time and stack with elixirs. Rums stack with food but not with each other.
- Scroll of Cat Familiar stacks with elixirs and Arcane Intellect (measured, EV-0329), but README says familiar
  scrolls are mage-only.

The Dec 15/16 tuning as the sim took it from hotfix push 115073 (build 1.60.1.71427): priest changes are **Soul
Warding (60% off Power Word: Shield), Penance's heal doubled, Power Infusion also on the priest, Power Word: Shield
takes Power Infusion's bonus**. Nothing in Shadow changed, so DoubleZug's Dec 4 leveling guide is not out of date for
Shadow. The same push raised 287 raid items from item level 65 to 68-72.

## 4. Where the sources agree, differ, or add

**Agree with our README**: one elixir per kind and kinds are separate; Arcane + Shadow Power stack; class buffs cancel
the same stat on an elixir; Sage's Tea and Lesser Mana Oil for Holy; Wizard Oil (not Brilliant) at 60; Baked Salmon /
+spell damage food for Shadow; 17% hit on a boss; deep Holy 16/35/0 for raids; never cut Mind Flay; Spiritual Guidance
has two different numbers; Power Infusion on both; Woestave as a real level-60 choice.

**Differ**:
1. Shadow Word: Death: on cooldown in the raid rotation; our README says finisher only (true while solo).
2. Litany of Light: sim comment 20%, README 10%.
3. DoubleZug ranks Spirit first and says 1 mp5 = 1 Spirit; the sim's raid weights give Spirit 0 for Shadow, and the
   regen formula makes 1 mp5 = 3.2 Spirit while casting. For leveling, Spirit's value is Spirit Tap and less
   drinking, which no source has put a number on.
4. Haste: negative for Shadow in the sim, last on DoubleZug's list, but 0.48 for Holy in the sim.
5. The sim's Shadow raid build drops Spirit Tap and Early Demise, which DoubleZug's own character keeps.

**Add**: the measured low-rank formula and table; the Spirit regen formula; Spell Piercing and its weight; the Shadow
EP weights and the 14/3/34 raid build; pre-raid and Phase 1 Shadow lists; Holy 445 against Disc 284 HPS; crit elixirs
as one group that includes Mongoose and Grizzly; scrolls do not add to elixirs; Shadow Weaving is personal; Twin
Disciplines helps Renew and Holy Nova's heal; Power Word: Shield does not feed Litany of Light; Dark Sacrifice at
2,000 mana; a 41-60 talent order.

## 5. Corrections to the README
1. **Low ranks** (section 1): replace the C-grade community curve with the measured rule, clamp((32 + MaxLevel -
   level) / 20, 0.1, 1) on the coefficient only, B-sim, 727 log points. Add: Heal 4 is at 90% at level 53 and 55% at 60.
2. **Scroll of Intellect IV** (section 3 "both specs" and check 3): the sim rules that a scroll counts in the same
   per-stat contest as elixirs and class buffs, so it adds nothing beside Elixir of Greater Intellect or Arcane
   Intellect. Grade B-sim; the in-game check stays open but the expected answer is now "no".
3. **Elixir of the Mongoose** (section 3 and check 1): the sim puts Mongoose, Grizzly, Owl, Sages and Whale in one
   crit group on one aura; expected answer is now "yes, it moves spell crit", and only one of the five counts.
4. **Elixir of Intellect / Elixir of the Sages beside Elixir of Greater Intellect**: README says "not worth drinking
   beside the Greater"; make it firm: the Intellect does not add at all (strongest only).
5. **Litany of Light**: mark 10% as unconfirmed (the sim's comment says 20%); add that Power Word: Shield does not
   count as a heal for it and that two ranks of one spell count as the same spell.
6. **Shadow Word: Death**: "a finisher only" is for solo play; raid rotation casts it on cooldown.
7. **Add Spell Piercing** to section 1 as a stat that exists, with the 1/6% per point rule.
8. **Add the regen formula** to section 6 beside the stat weights; it confirms the script's slope.
9. **Shadow builds** (section 6): add the sim's 14/3/34 raid build and DoubleZug's 41-60 order, so "no guide gives a
   point order for 40-60" is no longer true.
10. **Spiritual Guidance in Shadowform**: add as an open question (the game row excludes Shadowform).

## 6. Open in-game checks (his client only)
1. Mongoose (or the cheaper of Mongoose and Grizzly): spell crit on the sheet before and after. Expected: +2%.
2. Litany of Light tooltip at his rank: 10% or 20%?
3. Spiritual Guidance in Shadowform: note spell damage on the sheet, enter Shadowform, read it again (only matters if
   he ever takes it in a Shadow or hybrid build).
4. His out-of-combat mana regen on the sheet against 5 x (6.25 + Spirit/8); and while casting with Meditation.
5. Heal 4 against Flash Heal 4 on a target dummy or himself at 53: does Heal 4's bonus look about 10% short?
6. Hover any item with "Spell Piercing" on the auction house: which slots and levels carry it?
7. His two talent builds (still needed; the addon cannot read them), to compare with DoubleZug's order.
8. Open the two Wowhead gear sets in his browser (or the built-in browser) and paste or screenshot the item lists.

## 7. Recommendations for Edgarr, by value per silver or per hour
1. **Free, now: stop stacking Intellect elixirs.** His bags hold 9 Elixir of Intellect, 11 Elixir of the Sages and 7
   Elixir of Greater Intellect. Only the strongest Intellect counts (Greater, +25). Sell the Elixir of Intellect; an
   Elixir of the Sages is worth drinking only when he has neither a Greater Intellect elixir nor Divine Spirit up. Do
   not buy Scrolls of Intellect. (B-sim)
2. **Free: heal-rank habits.** At 53 all of Flash Heal 4+, Greater Heal 1+ and Renew 6+ carry his full healing power.
   Heal 4 is at 90% and falls 5 points a level; stop leaning on it from about 56. At 60: Flash Heal 5+, Greater Heal
   2+, Renew 7+, Prayer of Healing 2+. (B-sim, measured)
3. **Free: Mind Flay to the third tick, every time.** Two ticks give 1.10 of a plain tick each, three give 1.21, and
   only the full channel triggers Dark Inspiration. (B-sim)
4. **Free: put Vampiric Embrace on a mob that will die soon** when he needs Spirit Tap: a mob dying with it always
   gives Spirit Tap. (B-sim, and the tooltip in README)
5. **30 silver, once: the Mongoose test** (check 1). If it works, his raid crit elixir is the cheapest of Mongoose /
   Grizzly rather than the Owl at 1g 16s or more. Never drink two of the five.
6. **Free at 60: use the simulator** (`wowsims.com/forever`, Shadow priest). It takes his real gear and gives stat
   weights for it; that is the "min-maxing math" DoubleZug's sheets were wanted for, and it is kept current (last
   update Dec 24). A healer priest page exists too but is marked as testing.
7. **Talents, no cost now**: for the last seven levels DoubleZug's order is Mental Strength (51-53), Meditation
   (54-56), Inner Focus (57), then Mental Agility; his own 60 has Early Demise 2 and Dark Inspiration 4 in place of
   Mental Agility. At 60, a raid Shadow build moves Spirit Tap's five points to Improved Mind Blast 4 and Shadow Reach
   2 (one respec, cost unknown here). Ask him for his current points before advising.
8. **At 60, Shadow gear search**: "of Shadow Wrath" greens for wrist, legs and feet are in the sim's pre-raid list;
   they are auction-house items and may be cheap. Needs the suffix tooltip (README check 5) and our house prices.
9. **Holy kit: no change.** The sim's default healer consumables are exactly his: Sage's Tea, Lesser Mana Oil, Greater
   Mageblood, Greater Cleric's from 55.
10. **Not now**: Robe of Winter Night (41g) is the sim's pre-raid Shadow chest; it stays out of reach at 6g.

## 8. What should be remembered (for the main session to decide)
- The Forever simulator is `github.com/wowsims/forever` (live `wowsims.com/forever`); its `docs/evidence/EV-*.md`
  files are measured mechanics with method, and `docs/rulings/R-*.md` are its stacking rulings. About 40 evidence files
  mention priests; I read two (EV-0243, EV-0253). Worth a full pass: EV-0242 (Prayer of Mending, Vampiric Embrace,
  Prayer of Healing), EV-0244 (shield threat), EV-0246, EV-0301 and EV-0092 (piercing), EV-0185 and EV-0329 (elixirs),
  EV-0297 (Soulrip Staff), EV-0162 (Weakness Analyzer). GitHub reads do not use the WebFetch budget.
- "Dubble Zug" is DoubleZug: Mobalytics author, character Double Zugg (US PvP), two Wowhead gear sets (ids 217206,
  216405) still unread.
