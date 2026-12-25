# 10. New sources for the Forever priest (research pass of 2026-12-25)

Task: find places the first nine notes did not use, and mine them. Already used (so not repeated here): Method, Icy
Veins, Warcraft Tavern guides, Timesaver, RankedBoost, ConquestCapped's class and patch pages, Wowhead, wow.gg,
wowcalc, leprestore, Blizzard's deep dive and the hotfix thread to Dec 18.

Grades as in the brief: **T** Forever tooltip, **A** Blizzard post, **B** Forever guide or project, unchecked,
**C** one site / comment / video, **OWN** his records. One more label is used here: **B-measured** = a number a
third party measured from Forever combat logs or Blizzard's API and published with its method and sample. It is
stronger than a guide's claim and weaker than a tooltip, because we did not rerun it.

Limits of this pass: the shared page-fetch budget ran out three times, so 13 pages were read in all (plus about 20 files of the simulator's repository through GitHub). Warcraft Logs
itself (`forever.warcraftlogs.com`) refuses the fetcher (client error), so every log number below is second hand.
What was found but not read is listed in section 8.

---

## 1. The best new source: the open-source Forever simulator (wowsims/forever)

- **What**: `https://github.com/wowsims/forever` (live at `https://wowsims.com/forever`), the wowsims team's
  simulator for Forever. It has a **healing priest sim** (`sim/priest/healer`, `ui/specs/priest/healer`) and a Shadow
  sim, built from the game's own spell files, plus a folder of written evidence (`docs/evidence/EV-xxxx-*.md`, more
  than 300 notes) and rulings (`docs/rulings/R-xxxx-*.md`). Each evidence note names its logs, build numbers, dates
  and method. Read at commit `81ff9b7` on Dec 25 through GitHub (no page-fetch budget needed: **future sessions can
  read this repository freely with the GitHub tools**).
- **Reliability**: high for what it measured (hundreds of reports, stated intervals); its presets and stat weights are
  marked "testing" and are a developer's defaults, not tuned advice.
- **Why it matters**: it answers five things the README lists as unknown or untested.

### 1a. Low ranks: the real formula (README rule "Low ranks", graded C there)

Source: `docs/evidence/EV-0243-priest-heal-downranking.md` (727 data points, 28 ranks, levels 16 to 60, Warcraft
Logs Nov 11-30). **B-measured.**

> A priest heal rank keeps `clamp((32 + MaxLevel - level) / 20, 0.1, 1)` of its +healing coefficient. MaxLevel is the
> rank's last level before the next rank (the next rank's level minus 1). The rank's base amount is not reduced.

So a rank is whole while the caster is at most 12 levels past the rank's MaxLevel, then loses 5% of its coefficient
per level, down to a floor of 10%. Measured against the formula at level 60:

| Rank | MaxLevel | Measured share | Formula |
|---|---|---|---|
| Heal 4 | 39 | 0.555 (77 groups, 55 priests) | 0.55 |
| Heal 3 | 33 | 0.208 | 0.25 |
| Flash Heal 3 / 4 / 5 | 37 / 43 / 49 | 0.451 / 0.763 / 1.059 | 0.45 / 0.75 / 1.00 |
| Greater Heal 1 / 2 | 45 / 51 | 0.874 / 1.042 | 0.85 / 1.00 |
| Renew 5 / 6 / 7 | 37 / 43 / 49 | 0.510 / 0.737 / 0.987 | 0.45 / 0.75 / 1.00 |
| Prayer of Healing 1 / 2 / 3 | 39 / 49 / 59 | 0.638 / 1.008 / 1.036 | 0.55 / 1.00 / 1.00 |
| Lesser Heal 3, Heal 1-2, Flash Heal 1 | 15-27 | 0.09-0.10 | 0.10 |

What follows by arithmetic:
- **At 60**: whole are ranks with MaxLevel 48 or more: Flash Heal 5+, Greater Heal 2+, Renew 7+, Prayer of Healing
  2+. This agrees with the README's community curve, and replaces its grade C with a measurement.
- **At 53 (now)**: whole are ranks with MaxLevel 41 or more: Flash Heal 4+, Greater Heal 1+, Renew 6+. Heal 4 keeps
  90% at 53, 85% at 54, 80% at 55 ... 55% at 60. Heal 3 keeps 60% at 53.
- Crit heals are **1.501** times a normal heal (median of 54 groups).
- **Damage spells are different**: a level 60 caster's low ranks of damage spells keep their whole coefficient
  (`EV-0246`, measured on shaman and druid spells; priest damage spells were not in that note, so for Mind Blast
  ranks it is "probably", grade C).

### 1b. Spirit regeneration, measured (README section 7 of note 07 lists it as open)

Source: `docs/evidence/EV-0253-spirit-mana-regen-below-and-above-50-spirit.md` (Blizzard's Forever profile API,
twelve characters, late November). **B-measured.**

- Up to 50 Spirit: Spirit / 4 mana a second. **Above 50 Spirit: 6.25 + Spirit / 8 mana a second**, the same for every
  class read (priest, mage, druid, hunter, warlock).
- Per 5 seconds, not casting: **31.25 + 0.625 x Spirit**. With Meditation 3/3 (50% while casting): **0.3125 mana per 5
  s per point of Spirit** while casting.
- So while he is casting, 1 mp5 on gear = 3.2 Spirit of regeneration; outside the five-second rule 1 mp5 = 1.6 Spirit.
- Check against our own weights: Spirit while casting = 0.3125 mp5 x 5.7 (our value of 1 mp5) + 0.25 (Spiritual
  Guidance) = 2.03. The README's "Spirit 2.0 when mana runs out" stands.
- Worked examples: Wicked Smoothie's +20 Spirit = +5 healing and +6.25 mp5 while casting; Lesser Mageblood's 6 mp5
  (3.5s) is worth 19 Spirit while casting; under Spirit Tap (Spirit doubled) 200 Spirit gives 78 mp5 while casting.

### 1c. Elixirs, scrolls and class buffs (README items "untested")

Source: `docs/rulings/R-0054-elixir-and-scroll-stats-strongest-only.md` and
`docs/evidence/EV-0185-elixir-stats-count-only-the-strongest-elixir.md` (in-game checks by the sim's lead on Nov
23-24, no log; build 1.60.1.71037). **B** (another player's in-game test; ours is still worth doing once).

| Rule | Effect on his kit |
|---|---|
| Each stat counts only the **strongest** elixir **or scroll** that gives it | **Scroll of Intellect IV adds nothing beside Elixir of Greater Intellect** (16 is less than 25). The sim's lead ruled this after seeing Juju Power remove a Scroll of Strength buff; an earlier check of theirs had read Scroll of Intellect as stacking, so one in-game look is still due |
| Only one elixir's 2% crit counts. The five crit elixirs (Mongoose, Grizzly, Owl, Sages, Whale) share one crit group | Never drink two of them. The sim's healing-priest default takes **Elixir of the Grizzly** purely for the crit, which says its authors count that 2% for heals. That supports the README's Mongoose idea (30s instead of 1g 16s+); the character-sheet test is still the proof |
| Arcane Intellect overwrites elixir and scroll Intellect; Divine Spirit / Prayer of Spirit overwrites Spirit; Power Word: Fortitude overwrites **Stamina** | Confirms the README. Scroll of Intellect also does not stack with Arcane Brilliance (stated in EV-0185) |
| A crit elixir's 2% still counts under those buffs, and beside Moonkin Aura / Leader of the Pack | Elixir of the Sages in a group with a mage and his own Divine Spirit = the 2% crit only |
| Mark of the Wild, totems and Battle Shout stack with elixirs. Greater Mageblood stacks with Mana Spring Totem | Mageblood is never wasted |
| Flasks, food and "the other consumables" stack with elixirs and scrolls | as the README has it |

His bags hold 11 Elixir of the Sages and 3 Cleric's Elixir: the Sages give only their crit when a mage and his own
Divine Spirit are up; alone while questing they give all three stats.

### 1d. What the logs say his spells do

Source: `docs/evidence/EV-0242-priest-prayer-of-mending-vampiric-embrace-and-prayer-of-healing.md` (832 priest log
streams, 810 reports, to Nov 30). **B-measured.**

- **Vampiric Embrace**: the priest's self-heal is 0.20 of the damage on every Shadow spell (Mind Flay, Shadow Word:
  Pain, Devouring Plague, Mind Blast, Shadow Word: Death, Shadowguard, Touch of Weakness, Mana Burn, and the undead
  racial proc **Touch of the Grave**). **A wand never triggers it: 0 of 304 shots from a Shadow wand**, 0 of 775
  in all. Starshards (Arcane) does not either. (The README's 10% party / double for him: confirmed at 0.20.)
  Note these logs end before the Dec 4/7 Shadow tuning; the 0.20 is the Nov 17 value and no later hotfix names it.
- **Prayer of Mending**: coefficient **0.429** of healing power per bounce, 5 charges; it takes both Spiritual Healing
  and **Twin Disciplines** (the instant-spell talent). Casts in a fight are never less than 9.9 s apart (a 10 s
  cooldown). **Recasting it removes the old chain**: in 6,144 casts the earlier Mending vanished unused. Only 49% of
  chains (10,681 of 21,803) spent all five charges; 5% healed nothing. Median 0.87 s to the first heal, 1.55 s between
  bounces. Use: cast it on someone who is being hit, and do not recast while charges remain on a target taking damage.
- **Prayer of Healing** heals party pets as well, beyond five targets (925 casts hit 6, 117 hit 7).
- **Twin Disciplines** (+1-5% damage and healing of instant spells) reaches Renew, Prayer of Mending, Holy Nova and
  Penance (`EV-0243` text).
- **Power Word: Shield makes threat when cast**, before it absorbs (`EV-0244`: 3 of 83 shields pulled a mob to the
  priest against 0 of 5,930 idle windows). Amount unmeasured. Practical: do not pre-shield a tank at the pull.
- **Dark and Demonic Runes can crit against him for double** at his base spell crit (about 1.3% measured, `EV-0324`):
  very rarely a rune costs 1,200-2,000 health instead of 600-1,000. Do not rune at low health.

### 1e. The simulator's own healer defaults (grade C: developer "testing" presets, `ui/specs/priest/healer/presets.ts`)

- Talents: Holy preset `00500502103-33505003030121531` = **16/35/0**; Discipline preset = 31/20/0.
- Consumables it loads for a healing priest: **Sage's Tea, Lesser Mana Oil, Major Mana Potion, Demonic Rune, Greater
  Mageblood, Greater Cleric's, Elixir of Cunning (Intellect) and one crit elixir**. Same picks as the README's raid
  kit; nothing we missed.
- The test rotation keeps Renew rolling, Prayer of Mending on cooldown, then **cycles three different heals in a row
  (Flash Heal, Heal, a third)** so every cast triggers Litany of Light.
- Its starting stat weights (per point of healing power = 1): Holy raid healing Intellect 0.30, Spirit 0.25, mp5 0.6,
  crit 0.23; Holy single target Intellect 0.35, Spirit 0.30, mp5 0.6, crit 0.3. These match our "mana lasts"
  profile (Spirit 0.25) and are far below our "mana runs out" profile; they are unexplained defaults, not a result.
- Litany of Light: a code comment in `sim/priest/talents_holy.go` reads "20% of the base cost"; kami-labs' talent
  page reads 5% / 10%; the README has 10%. The sim reads the value from game data, so the comment may be stale.
  **Open: read spell 1317006's tooltip.**

### 1f. Spell ids for tooltip checks (from `sim/priest/spell_data_auto_gen.go`; use with nether.wowhead.com/forever/tooltip/spell/<id>)

Prayer of Mending 401859, 1240826, 1240827 (three ranks) - Penance 402174, 1240720, 1240721, 1316995 (four ranks) -
Litany of Light 1317006 - Holy Binding 1328569 - Twin Disciplines 1225132 - Holy Precision 1309957 - Power in Light
1309969 - Renewed Hope 425280 - Divine Aegis 431622 - Soul Warding 402000 - Dark Sacrifice 1277324-1277328 - Shadow
Word: Death 1309595, 1309633, 1309635, 1309636 - Devouring Contagion 1309950 - Early Demise 1310076 - Dark
Inspiration 1326159 - Improved Mind Flay 1225139 - Chastise 1277331-1277335 - Divine Grace 1277370 and up -
Contingency Plan 1277462 - Confounding Flash 1277455. (The file also lists Lightwell and Shadowfiend rows; being in
the game files does not mean a priest can learn them.)

---

## 2. Combat log rankings (second hand)

Warcraft Logs has a Forever site, `https://forever.warcraftlogs.com/`; raid zone 3002 is Hyjal Summit; statistics
page `.../zone/statistics/3002?metric=hps`. It could not be fetched. Three write-ups of it were read.

### 2a. Healer output (kami-labs.fr, a French theorycraft site that republishes Warcraft Logs numbers with its method)

| Snapshot | Scope | Resto Druid | **Holy Priest** | Resto Shaman | Holy Paladin | Disc Priest |
|---|---|---|---|---|---|---|
| Dec 10 (first day), median of each spec's top 100, median over 13 Hyjal bosses | HPS | 679 | **596** | 429 | 393 | 377 (8 bosses) |
| same, two single bosses | HPS | 1,090 / 1,042 | **943 / 866** | 612 / 544 | 530 / 469 | 415 / 458 |
| share of the merged top 100 healers per boss | % | 56.6 | **35.7** | 5.9 | 1.8 | - |
| Dec 9-14, all three raids, 18 bosses | HPS (% of best) | 920 (100%) | **837 (91%)** | 570 (62%) | 524 (57%) | 423 (46%, thin data) |

Sources: `https://kami-labs.fr/en/wow-forever/soigneurs-en-raid-wow-forever/` (Dec 11) and
`https://kami-labs.fr/en/wow-forever/logs-wow-forever-premiere-semaine-raids/` (Dec 15). Grade **B** (their reading
of public rankings; top-100 parses are not average players; gear not normalised, average item level about 60-62).
- **Holy Priest is the second-best raid healer and within 9% of the best.** Discipline was last by a wide margin
  before Dec 15; Penance's base healing was doubled that day, and no ranking after it was found.
- Shadow Priest: about 759 dps, 11th of 20 damage specs, 79% of the top spec (Subtlety Rogue 961).
- One streamer clip cited there: "the top priest casts only instant heals, Renew included" (grade C). It fits Twin
  Disciplines + Improved Renew + Prayer of Mending being in the most played build (below).

### 2b. The build top-logged priests play (kami-labs build pages, collected Dec 24)

- **Holy, most played among the top 100 (18.3% of them): 17/34/0**, link code `t00500503103-23505003030121531`
  (`https://kami-labs.fr/en/wow-forever/build-pretre-sacre-wow-forever/`). Holy half, decoded against the page's own
  talent order and checked against each talent's maximum: Twilight Focus 2, **Improved Renew 3**, Holy Specialization
  5, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1, Litany of Light 2, Spirit of Redemption 1,
  Spiritual Guidance 5, Spiritual Healing 3, Prayer of Mending 1. **Not taken**: Spell Warding, Holy Nova, Blessed
  Recovery, Holy Reach, Searing Light. Discipline half: 17 points (digits 0,0,5,0,0,5,0,3,1,0,3); it
  could not be decoded with confidence (a 5 sits where both talent lists put a 3-point talent): open the link.
- The simulator's Holy preset is 16/35/0 with the same Holy half plus the third point of Twilight Focus. Method's
  16/35/0 (in the README) is therefore the same family; **the difference is one point**.
- **Discipline, most played among top-100 Discipline priests (35.4%): 31/20/0**
  (`.../build-pretre-discipline-wow-forever/`), with Renewed Hope 5, Divine Aegis 3, Power Infusion, and in Holy:
  Improved Renew 3, Holy Specialization 5, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding. Talent
  numbers from that page (B): Twin Disciplines +1-5%; Holy Precision +6/12/18% Holy hit; Improved Power Word: Shield
  +7/14/20%; Mental Agility -3/7/10%; Meditation 17/33/50%; Mental Strength +2-10% Intellect; Divine Aegis 5/10/15%
  of a crit heal, cap 1,200; Renewed Hope +2-10% crit on Weakened Soul targets. (Its Soul Warding line still shows
  -15%; Blizzard's Dec 15 post made it 60%.)

### 2c. Raid make-up

- World-first Hyjal Summit (20 players, 4 h 23 min after opening): **4-5 healers: 2 Holy Priests, 1-2 Resto Druids,
  1 Holy Paladin (a Resto Shaman on one fight); 2 Shadow Priests among the damage dealers; no Discipline.** Source:
  `https://www.warcrafttavern.com/forever/news/what-specs-were-used-for-world-first-raids-in-wow-forever/` (Dec 11).
  Grade B.
- Blizzard's podcast of Dec 3 (through `https://kami-labs.fr/en/wow-forever/composition-de-raid-wow-forever-10-20/`):
  Barrow Deeps 1-2 tanks and **2-3 healers**; Hyjal 1-2 tanks and **4-5 healers**; 10-player groups want a slow, a
  decurse and a poison cleanse. **All three raids share one weekly lockout.** Grade A (copy).
- So a priest is 2 of about 5 healing seats in the fastest 20-player group, and Shadow gets raid seats too.

---

## 3. Blizzard primary sources: what was added to the README's hotfix table

The README's table (note 07, section 10) already covers launch to Dec 22. Read again or newly:

| Date | Line | Source | Grade |
|---|---|---|---|
| Dec 15 | "Soul Warding: The Mana discount to Power Word: Shield from this talent has been increased to 60% (was 15%)." "Penance: Base points of healing from this spell have been increased by 100%." "Power Infusion: This talent now also always applies its effect to the Priest as well as the Priest's target." | `https://us.forums.blizzard.com/en/wow/t/2403040/26` | A (read) |
| Dec 15 | Barrow Deeps: "All non-encounter enemies' health reduced by 15%." Shaper's Terrace bosses drop Tarnished Undermine Reals. Hyjal quest "The Wild King Must Die" now has a reward | same | A |
| Dec 19 (post 29, the last post visible) | Camp "Mana Well buff will be set to 0mp5 until the Blessing of Wisdom is removed." Maraudon: "Shadowshard Fragments now drop for all members of a group." Barrow Deeps: two fixes on Sonya Darkhallow (stuck in combat; "Cache of the Wardens should no longer be locked upon spawning"). **No priest, healing, consumable or XP line** | `https://us.forums.blizzard.com/en/wow/t/2403040/29` | A (read) |
| Nov 19 (podcast 8) | Designers on spell power: original spell gear was "kind of bolted on"; "I probably added a little bit less of it than we should"; **more spell power gear for levels 15-40 is promised**, no date; solo play for healers is "under consideration" | `https://kami-labs.fr/en/wow-forever/penurie-de-soigneurs-wow-forever-pouvoir-des-sorts/` | A (copy) |
| Dec 10 (podcast 10) | Possible future changes to Druid and Shaman healing mentioned, no date | kami-labs healer article | A (copy) |

Not found: any hotfix post dated after Dec 19 in the thread; the contents of PTR 1.60.2; a dated January roadmap
item. Searches for these returned nothing new. The patch watch session should keep reading
`https://us.forums.blizzard.com/en/wow/t/2403040` and `https://patchbot.io/games/world-of-warcraft-forever`
(a hotfix mirror with one page per date, found but not read).

---

## 4. Databases and data-mining sites found

| Site | What it is | Read? | Use |
|---|---|---|---|
| `https://github.com/wowsims/forever` | simulator + evidence notes + generated spell data | yes | section 1; the generated files give every spell id |
| `https://www.curseforge.com/wow/addons/spellcoeffsforever` | an addon that claims to show Forever spell coefficients in tooltips | no | if real, **installing it puts every coefficient in his own client** (then graded OWN). Check its date and author first |
| `https://metaforge.app/wow-forever/database/spells?sub=Priest+-+Holy` | a Forever spell database | no | second tooltip source if Wowhead is down |
| CurseForge "Holy Math", "Healing Efficiency Lab", "HealerSim", "PriestPlan", "PriestSuite" | healer addons that surfaced in a Forever search | no | unverified that they support Forever (interface 16001) |
| `https://timesaver.gg/tools/wow-forever/sim`, `https://conquestcapped.com/guides/wow-forever/dps-sims/`, `https://mythicsim.com/wow-forever/tier-list` | simulators / sim tier lists | no | Shadow dps comparisons |
| `https://github.com/qsull/forever-gold-paths` | "money paths from TSM data, updated every 30 minutes" | no | a reference only (our rule: outside prices are never data) |
| `https://us.forums.blizzard.com/en/wow/t/are-u-trash-a-data-driven-story-all-20-dps-specs-ranked-by-4-days-of-raid-logs/2448369` | a player's ranking from 928,933 dps parses | no | Shadow's place among dps |

---

## 5. Gold and the healer economy

| Claim | Source | Grade |
|---|---|---|
| **Solo Maraudon as Shadow at 60**: Tinkerer Gizlock, Rotgrip, Princess Theradras in 10-12 minutes; build 13/0/38; "leveling gear with a few dungeon blues" (about 3,300 health, 5,100 mana); needs the Scepter of Celebras; 5 instance entries an hour; a reset needs a party leader outside. Page's estimate: about 9g a run, **about 45g an hour**, "players report 50-70g" | `https://conquestcapped.com/guides/wow-forever/priest-gold-farm/` (updated Dec 4) | C: the site sells gold, the figures are its own. The boss drops bind on pickup and are sold to a vendor, so the floor is checkable from vendor prices |
| Same page: Felwood satyrs at 55-60 for Felcloth and Runecloth; Dire Maul East "60-90g an hour"; Mooncloth "40-60g per cooldown (player reports)" | same | C. He has the Mooncloth cooldown: our own house price decides it |
| Zul'Mashar trolls (north-east Eastern Plaguelands, levels 57-59): 50g an hour at first, "up to 150" with an epic drop; Runecloth, Powerful Mojo, greens | `https://mein-mmo.de/en/up-to-150-gold-per-hour-in-wow-forever-classic-pro-finds-currently-the-best-gold-farm,1598935/` (Dec 4, from a video) | C, and doubtful: the article mentions "world buffs from a Naxxramas run", which Forever does not have |
| **Healers were asking 10g a dungeon run** on Nov 23; one group paid 5g and waited 15 minutes; others report 1g. Posters quote Blizzard support (Nov 13): the group finder "is not made to advertise services"; and a developer (Sep 17): no GDKP in Forever | `https://us.forums.blizzard.com/en/wow/t/2427121` (WoW: Forever general forum) | C for the prices; the support quote is second hand |
| The healer shortage is acknowledged on Blizzard's podcast (the host: "It does seem to very much so be real") | kami-labs, section 3 | A (copy) |

Reading: a healing priest is the scarce seat. That is worth instant groups (time), not a dependable income, and
advertising paid runs in the group finder is a rule risk. Take tips, do not sell.

---

## 6. Corrections to the README

1. **Low ranks** (section 1 rule, graded C): replace "full spell power for 17 levels after a rank is learned, then 5%
   less per level" with the measured form `clamp((32 + MaxLevel - level) / 20, 0.1, 1)` (MaxLevel = next rank's level
   minus 1), grade B-measured, source EV-0243. Same result for most ranks; it differs for Prayer of Healing (rank 1
   keeps 55% at 60, rank 2 is whole) and it adds the 10% floor. Add: the base amount of a low rank is not reduced.
2. **Scroll of Intellect** (section 3, "untested"): now "adds nothing beside an Intellect elixir or Arcane Intellect
   (B, another player's in-game check, R-0054 / EV-0185); one look in his client still due".
3. **Elixir of Fortitude under Power Word: Fortitude** (rule table, "untested"): EV-0185 has Fortitude overwriting the
   elixirs' *Stamina*. Elixir of Fortitude gives max health, not Stamina, so the README's reasoning still holds, but
   it remains untested; do not present it as settled.
4. **Spirit formula**: add the measured regeneration (31.25 + 0.625 x Spirit per 5 s; x0.5 while casting with
   Meditation 3/3). Note 07 listed it as open.
5. **Vampiric Embrace**: add "wand shots never trigger it, even a Shadow wand" (B-measured). Wanding a mob down gives
   no Vampiric healing.
6. **Section 6, "No guide recommends 31-point Discipline for raids"**: true of guides, but logs show a 31/20/0
   Discipline build is what Discipline priests in the top 100 play (35.4%), collected Dec 24, after the Penance buff.
   Discipline's output after Dec 15 is unmeasured here.
7. **Section 6, raid Holy build**: the most played top-100 build is 17/34/0, one point off Method's 16/35/0; both take
   **Improved Renew 3/3** and skip Holy Nova, Holy Reach, Searing Light, Blessed Recovery and Spell Warding.
8. **Litany of Light "10%"**: three sources give 5/10%, 10% and 20%. Mark as unread until the tooltip is.
9. **Prayer of Mending**: add coefficient 0.429 per bounce, 10 s cooldown, one chain at a time (a recast deletes the
   old one), Twin Disciplines applies.
10. **Raids**: add "one shared weekly lockout for all three raids" (A copy).

---

## 7. Open in-game checks (only his client settles these)

1. Elixir of the Mongoose or Grizzly: does spell crit on the character sheet rise by 2%? (README item 1; now also
   suggested by the simulator's healer default.)
2. Scroll of Intellect IV with Elixir of Greater Intellect up: does Intellect move? (Expected: no.)
3. Litany of Light's tooltip at 1 and 2 points (5/10%, 10% or 20%).
4. His Renew: do ticks ever crit? (The simulator rolls a crit on Renew ticks; nobody states it.)
5. Mind Blast rank below his top rank: same damage bonus as the top rank? (Damage ranks keep their coefficient per
   EV-0246, measured on other classes.)
6. After 60: one Prayer of Mending on a tank, count the bounces before recasting.
7. If he installs a coefficient addon (section 4), read Flash Heal, Greater Heal, Renew, Mind Flay, Mind Blast.

---

## 8. Found but not read (budget ran out); worth a later pass

- `https://forever.warcraftlogs.com/zone/statistics/3002?metric=hps` (and zones 3000-3006): needs the built-in
  browser; the statistics page gives HPS by percentile and the talent/gear panels of ranked priests.
- `https://kami-labs.fr/en/wow-forever/build-pretre-ombre-shadow-magic-wow-forever/` (the most played top-100 Shadow
  build) and `.../build-pretre-sacre-leveling-wow-forever/`; kami-labs' "XP in dungeons: zero grey enemies" and
  "level 60 survival guide" articles.
- wowsims evidence notes not opened: EV-0245 (Stamina and health), EV-0258 (Season of Discovery items worn in
  Forever), EV-0301 (spell piercing and binary spells), EV-0142 (binary spells and tick shares), EV-0267, EV-0251
  (leech heals), `docs/consumables.md` (45 KB: the full consumable grouping), `sim/priest/talents_shadow.go`,
  `mind_flay.go`, `vampiric_embrace.go`, `dark_sacrifice.go`, and the pre-raid gear set
  `ui/specs/priest/healer/gear_sets/preraid.gear.json`.
- `https://conquestcapped.com/guides/wow-forever/solo-dungeon-farming/`, `.../dire-maul-east-farm/`,
  `https://rankedboost.com/world-of-warcraft/forever/gold-farming/level-60/`.
- `https://gamingcy.com/blog/wow-forever-roadmap`, `https://mobalytics.gg/wow-forever/guides/wow-forever-roadmap`
  (2027 roadmap copies), `https://www.pcgames.de/World-of-Warcraft-Spiel-42971/Tipps/Zauberheilung-fuer-Heiler-Classic-Vergleich-1554926/`
  (how much healing power healers need in Forever against Classic).
- The Blizzard class forum for priests has no Forever section in search results; the Forever general forum is where
  priest threads live.

---

## 9. Recommendations for Edgarr (by value per silver or per hour)

1. **Free, now**: stop carrying Scroll of Intellect for use beside Elixir of Greater Intellect or a mage's buff; it
   adds nothing (B). Never drink two crit elixirs.
2. **Free, now (Holy in dungeons at 53)**: his whole ranks are Flash Heal 4+, Greater Heal 1+, Renew 6+. Heal 4 is
   still 90% and drops 5% a level: retire it by about 56. Prayer of Healing rank 1 is whole until 51 and is 90% at 53.
3. **Free, Shadow**: wanding heals nothing through Vampiric Embrace. When he needs health back, end fights with
   Mind Flay or a DoT ticking, not the wand; when health is fine, the wand is still the mana-free finisher.
4. **Free, at 60**: the raid Holy build is 16-17 / 34-35 / 0 with Improved Renew 3/3, Twin Disciplines 5 and Prayer
   of Mending; play Renew + Prayer of Mending first and rotate two or three different heals for Litany of Light.
   Prayer of Mending: one cast per 10 s, on someone being hit, never over a live chain.
5. **30 silver test**: one Elixir of the Mongoose, read the spell crit line. If it moves, the raid crit elixir costs
   30s instead of 1g 16s-1g 37s.
6. **Spirit against mp5 when buying**: while casting, 1 mp5 = 3.2 Spirit of regeneration; Spirit also gives 0.25
   healing a point. So an item with 4 mp5 beats one with 10 Spirit on regeneration (4.0 against 3.1 mp5) but loses
   2.5 healing; price them on that.
7. **Gold at 60 (unverified leads to test for one hour each and log with the addon)**: solo Maraudon as Shadow (claim
   45g an hour, vendor loot, 5 runs an hour) and Felwood satyrs for Felcloth at 55+. Measure, then decide.
8. **Role**: Holy Priest is the second-best raid healer (91% of the best) and half of a world-first healer line-up;
   the "two healing specs at 60" plan is sound. Shadow is mid-table (79%) but raids bring two for the debuff.
9. **Keep reading**: the simulator repository (new evidence notes appear weekly), kami-labs' log articles, the hotfix
   thread, and Warcraft Logs' Hyjal statistics through the built-in browser.

---

## 10. The 15 most valuable new facts, ranked

1. Low-rank heals: `clamp((32 + MaxLevel - level)/20, 0.1, 1)` of the coefficient, base amount untouched
   (B-measured, EV-0243).
2. Spirit regeneration above 50 Spirit: 31.25 + 0.625 x Spirit per 5 s; half while casting with Meditation
   (B-measured, EV-0253).
3. A scroll counts as an elixir of its stat: only the strongest counts; Arcane Intellect, Divine Spirit and
   Fortitude overwrite them (B, R-0054).
4. The five crit elixirs share one group, and the healer sim takes the cheap one for heals (B / C).
5. Holy Priest: 837 HPS median of top 100 across 18 bosses, 91% of Resto Druid; 35.7% of top-100 healer slots (B).
6. Most played top-100 Holy build: 17/34/0 with Improved Renew 3/3, no Holy Nova (B, collected Dec 24).
7. Prayer of Mending: 0.429 coefficient, 5 charges, 10 s cooldown, a recast deletes the old chain, half of chains
   waste charges (B-measured).
8. Vampiric Embrace heals him for 0.20 of every Shadow spell, including Touch of the Grave, and never from a wand
   (B-measured).
9. Raid make-up: 2-3 healers of 10, 4-5 of 20; the world-first Hyjal group ran 2 Holy and 2 Shadow priests; one
   weekly lockout for all three raids (A copy / B).
10. Heals crit for 1.501x; Twin Disciplines reaches Renew, Prayer of Mending, Holy Nova and Penance (B-measured).
11. Power Word: Shield makes threat on cast (B-measured, amount unknown).
12. Discipline was last among healers (46% of the best) before Penance was doubled on Dec 15; its top players run
    31/20/0 (B).
13. Shadow at 60 can solo three Maraudon bosses in 10-12 minutes for vendor loot, claimed 45g an hour (C).
14. Healers were charging 5-10g a dungeon in late November; selling runs in the group finder is against its stated
    purpose (C).
15. Blizzard's last hotfix post is Dec 19 and has no priest line; more low-level spell power gear is promised with no
    date (A).

## 11. Sources worth re-reading regularly

| Source | How often | For |
|---|---|---|
| `https://github.com/wowsims/forever` (`docs/evidence`, `docs/rulings`, `sim/priest`) | weekly | measured mechanics; search it for "priest" |
| `https://kami-labs.fr/en/wow-forever/` (logs articles and the three priest build pages) | weekly | what top-logged priests play, healer rankings |
| `https://forever.warcraftlogs.com/zone/statistics/3002?metric=hps` (built-in browser) | weekly | HPS by percentile, gear and consumables of ranked priests |
| `https://us.forums.blizzard.com/en/wow/t/2403040` and `https://patchbot.io/games/world-of-warcraft-forever` | daily (patch watch) | hotfixes |
| `https://www.warcrafttavern.com/forever/news/` | daily (patch watch) | hotfix write-ups, raid news |
| Blizzard's Forever podcast (YouTube; kami-labs summarises each episode) | per episode | the January class and consumable changes |
