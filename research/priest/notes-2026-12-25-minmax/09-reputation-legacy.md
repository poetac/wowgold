# 09: Legacy, reputations, currencies, class quests, services (Dec 25, 2026)

> **Corrected Dec 25 (second pass):** `research/endgame/README.md` lists what in this note was wrong or guessed. Where they differ, that page wins.

Research agent 09. Edgarr, Undead Priest 53, about 6g. Everything outside gear drops and talents.

**Grades**: T = Forever tooltip I read; A = Blizzard post; B = Forever guide, unchecked; C = one site, comment or
seller page; OWN = his synced records; REPO = already in this repository (its own grade is given).

**What I could and could not read.** The shared fetch budget ran out early: 18 pages read, about 20 refused. Read:
warcraft.wiki.gg (Legacy System, Legacy Challenges, Merchant's Favor), Icy Veins (Legacy, reputations overview,
Powderfuse, Earthen Ring, priest class quests), Warcraft Tavern (Legacy, Winter Veil), RankedBoost (reputation,
Merchant's Favor), dving (reputation), ConquestCapped and Method (Reals), wowcarry (Bolder'ok), one tooltip (Serenity
Field). **Not read**: any Argent Dawn, Timbermaw, Thorium Brotherhood, Cenarion Circle, Frostwolf or honor vendor list
for Forever; the kami-labs January calendar; the mount cost page; the tooltips of the class quest rewards and of three
of the four Reals healer pieces. Those rows say "unknown in Forever" or carry the repository's earlier grade.

---

## 1. Legacy

### 1a. How points are earned (65 at launch, one each, account-wide, never twice)
| Group | Points | Challenges | Source, grade |
|---|---|---|---|
| Classes | 27 | Novice / Experienced / Master of each of 9 classes = level 25 / 45 / 60 | wiki https://warcraft.wiki.gg/wiki/Legacy_System ; Tavern https://www.warcrafttavern.com/forever/guides/legacy/ ; B, two agree |
| Tradeskills | 18 | Journeyman / Expert / Artisan = skill 150 / 225 / 300 in Alchemy, Blacksmithing, Enchanting, Engineering, Leatherworking, Tailoring | same, B |
| PvP | 12 | Rank 3, 7, 10, 13, 14 (5); Master of Alterac Valley, Arathi Basin, Warsong Gulch, **Darkspear Islands** = Exalted with each battleground faction (4); Field of Honor Week 4, 7, 10 (3) | wiki challenge list https://warcraft.wiki.gg/wiki/Legacy_Challenges + Tavern, B |
| Adventure | 2 | **Explorer** (Explore Azeroth) and **Lord Valthalak Laid to Rest** (the chain "An Earnest Proposition" to "Saving the Best for Last": the Dungeon Set 2 / T0.5 chain) | same, B |
| Dungeons | 3 | Novice / Experienced / Master Spelunker: "three point groups, each requiring **one listed boss kill**" (boss lists not read) | Tavern, B |
| Raids | 3 | Conqueror of the Wilds (Hyjal Summit), of the Deeps (Barrow Deeps), of the Lair (Onyxia): all listed encounters | wiki + Tavern, B |

- Each character spends at most **16**; each tree holds 25 (Tavern, B). Respec at class trainers (wiki, B); price 10g
  (one report, C, from notes `02-talents.md`). **At 6g he cannot undo a choice: place points once.**
- Account rewards at 15 / 25 / 40 / 55 points are cosmetic (toy, pet, tabard, Spectral Bear mount) (wiki, B).
- Hardcore (opens Feb 4, 2027) keeps its own points (REPO, A).
- No change to the system since launch is listed on the wiki ("Patch 1.60.1 added"); the next change is the summer
  2027 update ("profession and Legacy updates", REPO, A-copy). Two nodes per tree are still "Unknown" on both the
  wiki and Tavern, including the three tier-4 capstones: **nobody has published what the capstones do** (unknown in
  Forever; read them in his Legacy pane).

### 1b. What the Dec 19 note missed or has stale
1. It priced professions as if Tailoring were on the mage at 126. **Tailoring is now on the priest at 231** (OWN), so
   Tailoring 150 and 225 are earned; Enchanting 225/225 means the Expert Enchanter point is earned too (it said 200).
2. It did not list the **Dungeons** points: one listed boss kill each. These are the cheapest points left (he heals
   dungeons anyway). Which bosses: not read; the Legacy pane shows them.
3. **Lord Valthalak Laid to Rest** is the end of the T0.5 chain he is going to do anyway (starts at 58; 20g + 80g per
   REPO gear.yaml). One point comes with it.
4. PvP is 12 points, with a fourth battleground (Darkspear Islands) and the Field of Honor weeks. Not for now.
5. Perk details and gating (next table), and the reset price.
6. Master Priest (level 60) and the three raid points arrive in January without extra work.

### 1c. His points (estimate; the addon does not sync Legacy until 0.9.2)
Priest 25 and 45 (2), Enchanting 150 and 225 (2), Tailoring 150 and 225 (2) = **at least 6**; plus whatever the mage's
level and his dungeon kills have given. By Jan 12: +1 (level 60), +1 to 3 (Spelunker), then +3 (raids), +1
(Valthalak), +2 (Tailoring and Enchanting 300): about 15-16, which is the cap one character can spend.

### 1d. Every perk (Icy Veins, last updated Oct 8, 2026, before launch: B, unchecked; https://www.icy-veins.com/wow-forever/legacy-system )
Tier 2 needs 5 points in the tree, tier 3 needs 10.
| Tree | Perk (ranks) | Effect | Needs |
|---|---|---|---|
| Adventure | Well Rested (5) | rested XP builds 4-20% faster and the cap is as much higher | - |
| | Thrill of Adventure (5) | 1-5% of max health and mana over 10 s after a kill that is not trivial; off in dungeons, raids, battlegrounds | - |
| | High Alert (2) | stealth detection as if 1-2 levels higher | 5 pts |
| | Talented (5) | talent points start at level 9-5 (cap stays 51): worthless at 53 | 5 pts + Well Rested 5 |
| | Field Guide (3) | campsite cooldowns -8 / 16 / 25% | 5 pts |
| | Field Medicine (2) | Recently Bandaged 5 / 10 s shorter, outdoors only | 5 pts |
| | Frequent Flier (1 on Icy Veins; 3 on the wiki) | flight paths 50% cheaper, taxi 20% faster | 10 pts + Field Guide 3 |
| Professions | Working Overtime (5) | skill-up chance +4-20% | - |
| | Bountiful Harvest (5) | 20-100% more Scarce materials from gathering | - |
| | Bartering (2) | vendor prices -5 / 10% | 5 pts |
| | Performance Bonus (3) | 5-15% chance of double Merchant's Favor per crate | 5 pts + Bountiful Harvest 5 |
| | Master Chef (5 on Icy Veins; 1 on the wiki) | 10-50% chance of an extra cooking result | 10 pts |
| | Dedicated Study (1) | +1 skill in the lowest profession, 23 h cooldown; an Elemental Essence once all are maxed | 10 pts + Bartering 2 |
| | Luremaster (2) | 25 / 50% chance of an extra fish with a lure on | 10 pts |
| Resourcefulness | Gourmand (3) | food buff lasts 33 / 66 / 100% longer | - |
| | The Quick and the Dead (2) | faster as a ghost; helpful spells free for a short time after a resurrection | - |
| | Reinforce (5) | 8-40% less durability loss on death (A for the numbers: Nov 25 hotfix, REPO) | - |
| | For Great Honor (5) | honor +2-10% | 5 pts |
| | Permanence (2) | long party buffs and camp rest benefits last 50 / 100% longer | 5 pts + Gourmand 3 |
| | Diplomat (5) | reputation +2-10% | 5 pts |
| | Reagent Economy (1) | class spells need no vendor reagents (Sacred Candles) | 10 pts + Quick and the Dead 2 |
No perk adds a combat stat. Rank counts of Master Chef and Frequent Flier differ between the two sources: unresolved.

### 1e. What to take: leveling Shadow, 53 to 60 (working shown)
Assumptions: he is logged out about 150 h a week (OWN: 15-18 h played); rested builds 5% of a level per 8 h (REPO, B);
his rested bar at the sync was 72 XP (OWN), so he burns all he earns; a level is about 6 h of his play (7 levels in
about 40 h, my estimate).
- **Well Rested 5/5**: his pool grows about 94% of a level a week; +20% is +19% of a level a week, about +47% of a
  level of rested pool by Jan 12. If the pool is XP earned at double rate, that is +0.23 level of free XP, about
  **1.4 h**; if the pool is the bonus itself, 2.8 h. Dead at 60.
- **Thrill of Adventure 5/5**: about 1,500 kills left (half of about 1.25M XP at about 400 a kill, my estimate) x 5% =
  75 mana bars and 75 health bars. At about 25 s of drinking a bar that is about **0.5-0.75 h**, less because Spirit
  Tap and Cannibalize already cover part of it. Still works at 60 for outdoor farming.
- So for a player who is offline most of the week, **Well Rested first, then Thrill**; note 07 put Thrill first without
  a number. Both are small (under 3 h in total). If he would rather not strand 5 points in a perk that dies at 60 with
  a 10g reset, Thrill 5/5 is the no-regret choice. He decides; either is defensible.

### 1f. What to take: level 60 healer (16 points)
Resourcefulness: Gourmand 3 (food buffs last twice as long: half the Sage's Tea bill), The Quick and the Dead 2
(free rebuffing after a wipe), **Permanence 2** (Fortitude and Spirit last twice as long: half the candles and half
the rebuff mana), **Diplomat 5** (+10% on The Watchers, whose Honored opens the Barrow Deeps wing, and on Argent
Dawn), Reagent Economy 1 (no Sacred Candles) = 13. The last 3: Reinforce 3 (-24% repair on wipes). Order as points
arrive: Gourmand 3, Quick and the Dead 2, Permanence 2, Diplomat 3, Reagent Economy 1, Diplomat 2 more, Reinforce 3.
- If he still has to level Tailoring 231-300 and Enchanting 225-300 after 60 (about 290g of materials on Dec 19
  prices, REPO), Working Overtime 5/5 before those crafts was ranked first here. **Corrected Dec 30: skip it**, about 11g saved
  if it multiplies the chance (`research/news/2026-12-30-gold-profession-tips.md`); Bartering 2 after it
  takes 10% off vendors. **Open check worth up to 90g**: does Bartering lower the 900g Journeyman Riding price? No
  source says. Read the trainer's price with and without it before buying riding.
- One caution on Diplomat: Earthen Ring's paying repeatable stops at Honored (section 2), so more reputation per
  turn-in means fewer 65-silver turn-ins.

---

## 2. Reputations

### 2a. Forever's own factions on his sheet
| Faction | What and where | His standing (OWN) | Rewards | Verdict |
|---|---|---|---|---|
| **Bolder'ok Clan** | Horde only; exiled Twilight's Hammer ogres, camp in the north of the Riverglades, chief Clugfist. 24 quests, about 3,960 rep, **no repeatable, no kill rep, no quartermaster**; rewards are quest rewards (Thud Hammer; the epic Bloodmaster's Ring from an 11-quest chain) | Friendly 701/6000 | none to buy (RankedBoost: "Rewards: none") | **Done**: he wears Bloodmaster's Ring. Nothing more to gain. wowcarry (seller page, C) https://wowcarry.com/wow-forever/reputation/bolderok-clan ; RankedBoost (B) https://rankedboost.com/world-of-warcraft/forever/reputation/ |
| **Powderfuse** | Neutral goblins, Powderfuse Port, east Riverglades; quartermaster Friz Frazzlespark (77.2, 52.8). Quests only (7 listed, 610 rep), "no repeatable source has been found" | Friendly 5391/6000 (609 short) | Friendly: plate gloves, mail legs, Agility ring. Honored: Primitive Fishing Pole (a polearm), **Thrash's Trash (a shield with spell damage and healing)**. Revered: a cosmetic monocle | **Stop.** Nothing a priest can wear. Icy Veins, Dec 13 (B) https://www.icy-veins.com/wow-forever/powderfuse-reputation-guide |
| **Earthen Ring** | Horde; Skywatcher Plateau, north-west Mulgore; quartermaster Sutara Plainstalker. Quest "Unstable Magic" (level 48) gives an Elemental Attractor: its buff makes "powerful enemies" drop Motes of Unstable Magic (motes last 2 h, lost on death; **soulbound since Nov 19**, A, REPO). First 10 motes: 500 rep. Repeatable "More Unstable Magic": **5 motes = 150 rep + 65 silver**, stops at Honored. Rep capped at Honored | Neutral 1650/3000 | Friendly: 8 Cloudy recipes at skill 175, for Tailoring the **Cloudy Stormsewn Cowl and Epaulets** (stats not read) | **The one worth a look, for the silver.** 1,350 to Friendly = 9 turn-ins = 45 motes = **5.85g**; all the way to the cap about 49 turn-ins = about 32g. Whether it is worth it depends on the drop rate, which no page gives. Icy Veins, Dec 7 (B) https://www.icy-veins.com/wow-forever/earthen-ring-reputation-guide |
| **Durotar Supply and Logistics** | Horde trade faction, camp west of the Crossroads; Dokimi. Crates pay Merchant's Favor and no rep; rep from 3 one-time quests, writs, receipts (A, Dec 8 hotfix, REPO) | Neutral 2000/3000 | Recipes need at most Honored (309 recipes: 67 Tailoring, 37 Enchanting); Honored: Advertising License; Revered: Packmule Treat; Exalted: tabard, Pack Kodo (6,000 Favor) | See section 3a: **one trip makes him Friendly and unlocks the healer recipes.** RankedBoost, Dec 18 (B) https://rankedboost.com/world-of-warcraft/forever/professions/merchants-favor/ |

Earthen Ring check for him: does he hold the Elemental Attractor (one of the unnamed soulbound items in his bags)? If
"powerful enemies" means elites, every dungeon he heals from now on is also motes. Turn in at Thunder Bluff trips.

### 2b. The older factions (Forever lists not read: names only, from RankedBoost's Forever table, B)
| Faction | His standing | What a healing priest gets | Standing | How, from 53 | Verdict |
|---|---|---|---|---|---|
| Argent Dawn | Neutral 550/3000 | Formula: Enchant Bracer - Mana Regeneration (REPO, config, needs Enchanting 290); "recipes Friendly to Revered, mantles, food"; quartermasters in Tirisfal, WPL, EPL sell from Friendly | Honored for the formula (REPO) | Plaguelands quests at 55+, Scholomance and Stratholme kills with the trinket | **Comes with questing and the 55+ dungeons.** No grind before 60 |
| Timbermaw Hold | not on his sheet | Patterns: Wisdom of the Timbermaw (belt, 31 healing, 14 Int, 9 Spi; Tailoring 255) and Mantle of the Timbermaw (290), Meilosh, Felwood (REPO). Standing for each: **unknown in Forever** | unknown | Felwood quests at 53-55; repeatable turn-ins exist (dving, pre-launch, C) | Do the Felwood quests when he is there. He is Tailoring 231: the belt is 33g on the house, so the pattern is real gold later |
| Barkskin Burrow (new, Felwood / Hyjal furbolgs) | not on his sheet | Honored: Barkskin Mooncloth Reagent Bag pattern (Tailoring 255); Revered: **Barkskin Baubles, off hand, +22 healing, priest**; also Recipe: Alchemist's Stone, "Defender of the Barkskin" (REPO reputation-plan, B; RankedBoost: 10 rewards, starts at -3,400) | Honored / Revered | Quests at 54-58, about 5,450 rep; then 8 Deadwood Tribal Beads = 150 (REPO, B) | **Pays off while questing**: do its quests on the Felwood pass at 54+ |
| Thorium Brotherhood | Neutral 100/3000 | Blacksmithing plans only on the list read | - | - | **Skip** (nothing for a priest found; full list unread) |
| Cenarion Circle | Neutral 300/3000 | Swarmtender's patterns (Tailoring; Method: Honored for the Footpads, B, REPO); Gaea's Embrace pattern | Honored | Silithus quests at 55+ | With Silithus questing; no grind |
| Frostwolf Clan | Neutral 0/3000 | Lei of the Lifegiver (off hand, 37 healing, 5 mp5, ConquestCapped via REPO, B) at **Exalted**; Don Rodrigo's Band | Exalted | Alterac Valley only | **Not before Jan 12.** Exalted is a long grind for one off hand |
| The Watchers (60) | not yet | Initiate's Signet of Resolve at Friendly (5g, +22 healing), then 26 / 33 / 37-39 at Honored / Revered / Exalted; Honored opens the last Barrow Deeps bosses (REPO, B) | Friendly first | Barrow Deeps trash to Friendly, 770 a boss, 1,500 an Unsullied Owl Statuette | Comes from raiding; Diplomat helps |
| Guardians of Hyjal (60) | not yet | Gates the crafted Conviction patterns; Rousing Seed Pod at Revered (REPO); RankedBoost lists only tabard and seed pod | - | 650 rep from five summit quests | Do the five quests at 60 |
| Undercity | Honored 8548/12000 | 900g instead of 1,000g for Journeyman Riding with the first epic mount (REPO, B) | Honored: **he has it** | - | Nothing to do |
| Orgrimmar, Thunder Bluff, Darkspear | Honored | nothing found for a priest | - | Winter Veil's "The Feast of Winter Veil" gives 200 Thunder Bluff, 50 the others | Nothing to do |
| Booty Bay, Ratchet, Everlook, Gadgetzan | Friendly 5940, 5709, 4174; Honored 29 | nothing found for a priest in Forever | - | Winter Veil "Metzen the Reindeer": 200 with each goblin faction (Tavern, B) | Metzen alone makes Booty Bay and Ratchet Honored. What Honored gives there in Forever: unknown |

**Worth grinding before 60: none.** Worth a detour of minutes: Durotar Supply to Friendly (one stop), Earthen Ring
motes if they drop where he already fights. Pays off while questing: Barkskin Burrow and Timbermaw (Felwood, 54+),
Argent Dawn (55+), Cenarion Circle (Silithus).

---

## 3. Currencies

### 3a. Merchant's Favor (he has 90, the same as on Dec 14: nothing earned or spent in 11 days)
- Earned per filled crate: Apprentice 5, Journeyman 10, Expert 15, Artisan 20; double for the crafted crates (Fabrics,
  Ingots, Parts). No cap stated. Performance Bonus (Legacy) 5-15% chance of double (RankedBoost Dec 18, B; agrees with
  REPO `config/trade_factions.yaml`).
- Everything he wants needs **Friendly or Honored**, and he is Neutral 2000/3000. The road (REPO, A for the quests):
  "You're Hired!" = hand in 3 more filled crates = 3,000 rep and 25 Favor. **He is carrying the three crates** (OWN):
  1 Expert Textiles (takes 40 Mageweave; he has 90) and 2 Flowering Artisan Herbs (20 Dreamfoil, Mountain Silversage,
  Plaguebloom or Icecap each: buy the cheapest 40).
- After that stop: **Friendly 2000/6000, Favor 90 + 25 + 15 + 20 + 20 = 170.**
- Best spend (REPO `favor_targets`, grades B/C; I could not re-read the vendor list, RankedBoost's page names none of
  them):
  1. **Formula: Enchant Necklace - Healing Power, 120 Favor, Friendly, Enchanting 210**: +11 healing / +4 damage on the
     neck (T in the README; 5 Large Radiant Shards a cast). He is 225: usable the same day.
  2. Then 50 left. Next 120: **Twisting Essence Jar** (Enchanting 220; off hand 19 healing, 8 Sta, 8 Spi, REPO, C) against
     his scepter's 5; or Pattern: Nethergeld Cuffs (60 Favor, Tailoring 205, +20 healing bracers; one source says 0
     Favor). Read both at Jim'bek before spending.
  3. Drop "Recipe: Wicked Smoothie" (90, Honored) from the old plan: the README found the smoothie loses to Sage's Tea.
  4. Honored (9,000) needs "Special Deliveries" (3 writs). Only the level 300 enchants (240 Favor each) and Gilded
     Sandals (Tailoring 235, +31 healing boots, 90 Favor) sit behind it: **Gilded Sandals is the reason to go Honored**
     once the neck formula is bought (he is Tailoring 231).
- More Favor: every looted crate (they drop in dungeons too, A, Nov 9), filled with its cheapest bundle. Artisan
  Textiles takes 40 Runecloth; crates list on the house for a few copper.

### 3b. Reals (Tarnished Undermine Real)
| Fact | Source | Grade |
|---|---|---|
| 1 per non-rare dungeon boss of level 55+, once per boss per day; some give more, some none; also Pix Xizzix's weekly quest and the Undermine Satchel | Method, Dec 16 https://www.method.gg/wow-forever/tarnished-undermine-reals-in-wow-forever-how-to-farm-them-and-all-items | B |
| Per clear: BRD about 10, Blackrock Spire 12, Dire Maul 11, Scholomance 13, Stratholme 14; about 60 for all five in a day | ConquestCapped, Dec 23 https://conquestcapped.com/guides/wow-forever/wow-forever-tarnished-undermine-real/ | B |
| **Cap: 165 (Method) or 250 (ConquestCapped).** The two disagree; the currency tooltip was not read | both | **unresolved**: plan on 165 |
| Vendor Pix Xizzix, Booty Bay (28.4, 75.8); **every item needs level 60**; one Undermine trinket worn; two different Undermine rings but not two of the same | Method; Serenity Field tooltip | B / T |
| Vendor has only belts (100), cloaks (75), rings (75), trinkets (125), relics (50). **No wand, no weapon, no armor beyond the belt, nothing under 60** (this closes open point 4 of note 05) | Method's full list | B |

Priest pieces:
| Item (id) | Reals | Stats | Grade |
|---|---|---|---|
| Blessed Band of Light (272407) | 75 | 31 healing, 8 Spi, 10 Sta | B (ConquestCapped); tooltip not read |
| Drape of Recovery (272413) | 75 | 31 healing, 4 mp5, 8 Sta | B |
| Penitent's Cinch (272394), priest only | 100 | 23 healing, 24 Spi | B |
| Serenity Field (272439) | 125 | "healing up to 21 and damage up to 7"; use: +72 Spirit for 15 s, **6 min cooldown**; item level 65, level 60, bind on pickup, unique-equipped Undermine Trinkets (1) | **T** https://nether.wowhead.com/forever/tooltip/item/272439 |
| Magician's Cord (272393) / Channeler's Ring (272406) / Arcanoweave Cloak (272411) / Weakness Analyzer (272438) | 100 / 75 / 75 / 125 | 24 Int + 19 damage / 14 Int, 1% hit, 9 damage / 8 Int, 1% hit, 16 damage / 18 damage and healing, use +5% crit 20 s | B: Shadow side, not for two healing specs |

Order for a healer, healing gained per Real against what he wears today: Band +22 for 75 (0.29), Drape +19 and 4 mp5
for 75 (0.25 + regen), Cinch 23 + 24 Spi for 100 (depends on his belt at 60), Serenity Field +13 for 125 (0.10; the
use is 72 Spirit = 18 healing for 15 s every 6 min). **Band, Drape, Cinch, Serenity Field.** Total 375.
With a 165 cap: arrive at 60 holding 150-165, buy Band + Drape at once (150), then earn the rest. He starts earning
at 55 in Blackrock Depths; whether a quest ("Show Me the Money!", REPO gear.yaml) must be done first: check at Pix.

### 3c. Honor (23)
Not read: no Forever honor vendor page fetched. Known: battleground factions are Frostwolf (Alterac Valley), Warsong
Outriders, The Defilers and the new Darkspear Raiders (Darkspear Islands, 22 rewards) (Icy Veins overview Dec 13 and
RankedBoost, B). Healer items named by guides: Lei of the Lifegiver (Frostwolf Exalted), Dryad's Wrist Bindings
(Warsong, Exalted for the 60 version, REPO). Rank requirements, honor prices, queue availability: **unknown in
Forever**. With 18 days to 60 and raids, **no PvP time before Jan 12**; revisit for the Legacy points (Rank 3 is the
cheapest PvP point in name; its cost in Forever is unknown).

### 3d. Winter Veil (Dec 15 to Jan 2; presents Dec 25 to Jan 2). No holiday currency, no XP or reputation buff.
Source: Warcraft Tavern's Forever guide (B) https://www.warcrafttavern.com/forever/guides/feast-of-winter-veil/ ;
dates agree with the client calendar (REPO). He has done only "Great-father Winter is Here!" (OWN, at 47).
| Do | Level | What it gives | Worth it? |
|---|---|---|---|
| **Presents under the tree, Orgrimmar** (from today) | 1 / 10 / 20 / 40 | Gaily Wrapped Present: one of four pets, bind on use (sellable); Ticking Present: Mechanical Greench or 5 Preserved Holly; Festive Gift: Wand of Holiday Cheer; food | **Yes, 2 minutes.** Sell the pet. The mage opens its own if it is 20+ |
| Stolen Winter Veil Treats, You're a Mean One, A Smokywood Pastures' Thank You! | 30 | Greench is a level 36 elite in Alterac (solo at 53); XP (3,300 for the kill quest, one seller page, C); **Smokywood Pastures Special Gift** = one tradeable recipe (Formula: Enchant Weapon - Winter's Might, Pattern: Gloves of the Greatfather or Green Holiday Shirt, Elixir of Frost Power, Edge of Winter, Snowmaster 9000) | Yes if he passes Tarren Mill; the recipe sells |
| Metzen the Reindeer | 40 | level 45 mobs in Tanaris or Searing Gorge; XP; **200 rep with each goblin town** (Booty Bay and Ratchet reach Honored); 5 Preserved Holly; a gift by mail | Yes when he is in Tanaris anyway |
| Treats for Greatfather Winter | 10 | 5 Gingerbread Cookies + 1 Ice Cold Milk (he cooks; the recipe is on the holiday vendor; 5 Small Eggs); Gift Pack, small XP, 25 goblin rep | Only with the present run |
| The Reason for the Season, The Feast of Winter Veil | 10 | book to Cairne in Thunder Bluff; small XP, 200 Thunder Bluff rep | Skip unless in Thunder Bluff (Earthen Ring turn-in is next door in Mulgore) |
| Mistletoe | - | /kiss a Winter Reveler in an inn, once an hour: +20 Spirit (duration not given; stacking with Divine Spirit unknown) | Free; take it when he is at an inn |
XP from these is small at 53 (low-level quests); the gold from the pet and the recipe is the point for a 6g character.

---

## 4. Class and race quests, and January

| Quest | State | Detail | Grade |
|---|---|---|---|
| Touch of Weakness (10), Dark Sacrifice (20), Aelthalyste, Undercity War Quarter | done (he has the spells) | Dark Sacrifice trainer ranks: rank 4 at 50, rank 5 at 60 (REPO, B x2); rank at 60: 1,640 health for 1,640 + Spirit mana (README, T) | B / T |
| **Level 50 chain**: Cenarion Aid, Of Coursers We Know, The Ichor of Undeath, **Blood of Morphaz** | **Cenarion Aid turned in at 52 (OWN, quest 8254); the rest open** | Azshara: Mosshoof Coursers (drop is not certain), undead in the Ruins of Eldarath; then kill Morphaz in the Sunken Temple (Hazzas roams with him). About 20k XP and coin for the chain. **Choice of one: Blessed Prayer Beads, Circle of Hope, Woestave** | Icy Veins, Nov 16 (B) https://www.icy-veins.com/wow-forever/priest-class-quests |
| Reward stats | - | Woestave: wand, 51.3 dps, +11 Shadow (README, T): barely above his Glowstar Rod (50.0). **Blessed Prayer Beads and Circle of Hope: tooltips not read (fetch refused): unknown in Forever.** His trinkets carry 8 and 0 healing, so a healing trinket is the likely pick for a future double healer, but read all three at the choice window | T / unknown |
| Level 60 epic staff (Benediction / Anathema) | - | **Unknown in Forever.** Icy Veins' Forever priest quest page stops at the level 50 chain; Molten Core is not open in Forever (README), and no Forever page read names a priest staff chain | unknown |
| Dungeon Set 2 (T0.5) chain | from 58 | Ends in "Saving the Best for Last" = the Lord Valthalak Legacy point; 20g + 80g (REPO) | B |

His bag holds 1 Ichor of Undeath (the trade good); whether the quest wants that item or its own drop: read the quest.
The Azshara steps fit his level now; Blood of Morphaz needs one Sunken Temple run (he quested there at 47-52).

**January** (calendar page not read; from REPO, graded there):
- Winter Veil ends Jan 2 (about 14:00 UTC, estimated).
- Darkmoon Faire about **Jan 4-10** (the Monday after the first Saturday; B). Sayge: +10% to one stat for 2 h (C);
  world buffs work in dungeons and fall off at a raid door (README, B).
- Raid week Jan 12. Hardcore opens Feb 4 (A). Lunar Festival about Feb 2-16 (estimated). Spring update: two raids,
  two dungeons. **No XP event is announced before Jan 12** (REPO).

---

## 5. Services and gold sinks
| Service | Fact | Grade |
|---|---|---|
| Dual spec | level 40, 50g, any class trainer in a capital; he has it. Ten guide titles agree on 50g | B |
| Talent reset | 1g, 5g, 10g, rising toward 50g; falls a step per quiet week (REPO `02-talents.md`) | C |
| Legacy reset | 10g, class trainer | C |
| Journeyman Riding at 60 | 1,000g with the first epic mount included; **900g for him** (Honored with Undercity) (REPO patch_watch) | B |
| Riding discounts beyond that | a search hit is titled "Skyborne Now Save 10% on Riding Training" (guided.news): page not read, what "Skyborne" is: unknown. Bartering (Legacy, -10% vendor prices): whether it covers training is unknown | unknown: check before paying |
| Flight | Frequent Flier (Legacy): half price and 20% faster, needs 10 Adventure points and Field Guide 3 | B |
| Camps | Field Guide shortens campsite cooldowns; Permanence lengthens camp rest benefits | B |
| Bank slots, bag vendors, hearthstone perks | not read | unknown in Forever |
At about 6g the epic mount is out of reach for Jan 12 (REPO `12-own-records.md` says the same).

---

## Corrections to the README (and to older notes)
1. README section 4 says "Reals pieces need 60": confirmed by tooltip for Serenity Field (T) and by Method for all.
   Add: the vendor sells **only** belt, cloak, ring, trinket, relic.
2. Reals cap: every note of ours says 165 (Method). ConquestCapped (Dec 23, the newer page) says 250. Mark the cap
   as disputed until the currency tooltip is read.
3. Serenity Field's cooldown is 6 min and it also gives 7 spell damage (T); note 05 had the cooldown from a digest.
4. `analysis/legacy-points-2026-12-19.md`: Tailoring is on the priest at 231, Enchanting is at 225 (two points it
   priced are earned); it omits the three Spelunker points, the Valthalak point's link to T0.5, the Darkspear Islands
   and Field of Honor points, the perk gating and the 10g reset.
5. Note 07 put Thrill of Adventure as the best Legacy perk for leveling. On his hours (offline about 150 h a week)
   Well Rested 5/5 is worth about twice as much (section 1e); both are small.
6. `research/coach-2026-12-14/reputation-plan.md` step 2 (Wicked Smoothie for 90 Favor): superseded; the README
   shows Sage's Tea beats it. Spend on the neck formula.
7. The README does not say that Bolder'ok and Powderfuse are finished for him: nothing further to gain in either.

## Open in-game checks
1. **Legacy pane**: points earned and spent; the two "Unknown" nodes and the tier-4 capstone in each tree (nobody has
   published them); the Spelunker boss lists; the reset price at the priest trainer.
2. Hover Tarnished Undermine Real in the currency tab: is the cap 165 or 250? Ask Pix Xizzix whether a quest is needed
   before bosses drop them.
3. At Jim'bek (Durotar Supply): the Favor price and standing of Enchant Necklace - Healing Power, Twisting Essence
   Jar, Nethergeld Cuffs, Gilded Sandals.
4. Does he hold the Elemental Attractor? Which enemies drop Motes of Unstable Magic, and how many an hour?
5. At the Blood of Morphaz turn-in: the three reward tooltips (screenshot before choosing).
6. Timbermaw and Barkskin quartermasters: the standing each pattern needs.
7. With Bartering taken (or on a friend who has it): does the riding trainer's price drop?
8. Mistletoe: duration, and whether it adds Spirit under Divine Spirit.
9. Honor vendor: any cloth healer item under rank 3.

## Recommendations for Edgarr (best value per silver or per hour first)
1. **Today, 2 minutes, earns gold**: open the presents under the tree in Orgrimmar (and on the mage). Sell the pet.
2. **One stop at the Durotar Supply camp**: fill the three crates he is carrying (40 Mageweave he owns; 40 of the
   cheapest Artisan herb), hand them in for "You're Hired!": Friendly and 170 Favor. Buy the neck Healing Power
   formula (120): +11 healing for good, for the price of 40 herbs.
3. **Finish the level 50 priest chain** (Azshara, then Morphaz): about 20k XP and a free trinket, ring or wand.
4. **Spend his Legacy points** if any are unspent: Well Rested 5/5 (or Thrill of Adventure 5/5 if he wants the perk
   to outlive 60); do not expect to reset before he has 10g spare.
5. **Greench chain** on a pass through Tarren Mill and **Metzen** when in Tanaris, before Jan 2: a sellable recipe,
   XP, Booty Bay and Ratchet to Honored.
6. **From 55**: every dungeon boss is a Real. Arrive at 60 with 150+; buy Blessed Band of Light and Drape of
   Recovery first.
7. **Felwood at 54+**: take the Barkskin Burrow and Timbermaw quests with the zone (off hand +22 healing at Barkskin
   Revered; tailoring patterns).
8. **Earthen Ring motes**: only if the Attractor's motes drop from what he already kills; each 5 is 65 silver.
9. **Do not grind** Powderfuse, Bolder'ok, Thorium Brotherhood, Frostwolf or honor before Jan 12.
10. At 60: respec Legacy into Resourcefulness (Gourmand, Permanence, Diplomat, Reagent Economy) when 10g is spare;
    Working Overtime first if the 231-300 and 225-300 profession pushes are still ahead.
