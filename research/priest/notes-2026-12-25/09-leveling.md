# 09 — Leveling 52-60, Shadow solo / Holy dungeons (researched 2026-12-25)

**Read this first: the research is incomplete.** The shared WebFetch budget (100 an hour across all agents) ran out
after 19 pages. Everything below comes from those 19 pages plus what the repo already held. Pages I could NOT open
are listed at the end ("Not fetched") with what each should settle. Only two tooltips were confirmed on Wowhead
(Cannibalize, Will of the Forsaken). No item tooltip was confirmed in this run, so no new item ids are given as
checked. Nothing here is filled in from Classic memory; where Forever sources were silent it says UNKNOWN.

Grades: A = Blizzard post / Wowhead Forever tooltip; B = Forever-specific guide or database; C = forum, comment,
seller blog. "repo" = already held in `/home/user/wowgold/research/` (not re-opened today).

Pages opened today (all stored copies; fetch date shown by the tool):
| # | Page | Author / page date | Copy of |
|---|---|---|---|
| 1 | https://www.warcrafttavern.com/forever/guides/priest-leveling/ | Cyradys; no date; written for the level-30 beta ("Level 60 builds will be added at launch") | Dec 24 |
| 2 | https://www.icy-veins.com/wow-forever/shadow-priest-leveling (chars 0-120k) | Anshlun; updated Nov 17, 2026 | Dec 24 |
| 3 | https://www.method.gg/wow-forever/wow-forever-priest-leveling-guide-and-talents | Amaxagon; "Last Updated: 4th October 2026" (PRE-LAUNCH) | Oct 27 |
| 4 | https://www.warcrafttavern.com/forever/guides/experience/ | Luxrah; no date (images Oct 2026) | Dec 24 |
| 5 | https://www.warcrafttavern.com/forever/guides/leveling/ | Luxrah; no date | Dec 24 |
| 6 | https://www.icy-veins.com/wow-forever/news/blizzard-reveals-how-leveling-will-work-in-wow-forever/ | no date | unknown |
| 7 | https://mobalytics.gg/wow-forever/profile/twicks/classes/shadow-priest-leveling-guide-1-60 | Twicks; published Oct 21, updated Oct 24, 2026 (PRE-LAUNCH) | unknown |
| 8 | https://nether.wowhead.com/forever/tooltip/spell/20577 (Cannibalize) | tooltip | Nov 21 |
| 9 | https://nether.wowhead.com/forever/tooltip/spell/7744 (Will of the Forsaken) | tooltip | Nov 21 |
| 10 | https://warcraft.wiki.gg/wiki/Priest_abilities_(Forever) | wiki | Dec 24 |
| 11 | https://conquestcapped.com/guides/wow-forever/wow-forever-priest-abilities/ | Kir; updated Dec 23, 2026 | Dec 24 |
| 12 | https://leprestore.com/guides/world-of-warcraft-forever/wow-forever-winter-veil-guide/ | Graham Smith; Dec 19-20, 2026; a boost seller's page | Dec 24 |
| 13 | https://www.warcrafttavern.com/forever/news/world-buffs-in-all-cities-wow-forever-hotfixes-for-december-9/ | Dec 9 hotfix report | Dec 24 |
| 14 | https://www.warcrafttavern.com/forever/news/paladin-warlock-riding-skill-wow-forever-hotfixes-for-december-18/ | Dec 18 hotfix report | Dec 25 |
| 15 | https://www.warcrafttavern.com/forever/guides/dungeons/ | Nevermore; no date | Dec 24 |
| 16 | https://www.warcrafttavern.com/forever/guides/sunken-temple/ | Luxrah; no date | Dec 24 |

Failed at the site: mobalytics Kargoz guide, dotgg "reach 60 before Dec 9", Wowhead tooltip for spell 15338.

---

## 1. Confirmed facts (primary source, or two Forever sources agreeing)

| Fact | Source | Grade | Status |
|---|---|---|---|
| **Cannibalize (spell 20577)**: 2 min cooldown, 5 yd; regenerates **7% of total Health AND 7% of total Mana every 2 s for 10 s** (35% of each for a full channel); Humanoid or Undead corpses only; moving, acting or taking damage cancels it | Wowhead Forever tooltip (#8) | A | checked. Confirms the brief |
| **Will of the Forsaken (spell 7744)**: instant, 2 min cooldown, removes Charm, Fear and Sleep | Wowhead Forever tooltip (#9) | A | checked. The summary shows no lasting immunity window; read the in-game tooltip for a duration |
| **Devouring Plague is a trainer spell at level 20** for every priest, not an undead racial; it heals for the damage dealt | wiki (#10), Tavern (#1), Twicks (#7) | B x3 | agree |
| **Undead priest quest spells: Touch of Weakness (10) and Dark Sacrifice (20)**; Dark Sacrifice has trainer ranks: rank 4 at 50, rank 5 at 60 | wiki (#10), conquestcapped (#11) | B x2 | agree. Tooltip text NOT read |
| **Rested XP**: 5% of the level per 8 h in an inn/capital (or with the Cozy Sleeping Bag), cap 150% of a level, doubles **kill XP only** (not quest or exploration XP) | Tavern (#4); repo (rankedboost) | B x2 | agree |
| **Well Fed from cooked food = +5% XP from kills**, about 15 min, lost on death | Tavern (#4), Twicks (#7), repo | B x3 | agree. Blizzard: "crafted food can provide a small XP bonus" (#6, via Icy Veins) |
| **XP curve unchanged from Classic** (4,084,700 to 60; level 53 needs 167,100 (corrected Dec 25: his own bar shows it at 53), 59 needs 209,800) | Tavern table (#4); Blizzard via Icy Veins (#6) | B (A relayed) | agree with repo |
| **Dungeon enemies give less XP, dungeon quests "substantially more"** | Blizzard via Icy Veins (#6); Tavern dungeons (#15): "repeat runs after a dungeon's questline is complete give considerably less XP than open-world questing" | B (A relayed) | agree with repo (dungeon kill XP about 60% of Classic since Nov 9; quest extra XP halved Oct 1) |
| **Group kill XP**: 5 players = kill XP / 5 x 1.4 (a 100 XP kill gives 28 each); quest XP is not split | Tavern (#4) | B | one source |
| **Dungeon resets capped at 5 an hour** | Tavern (#15) | B | one source |
| **Dungeons 48-60** (Tavern): Alcaz Island Prison (new) 48-55 Dustwallow; Maraudon 46-55; Zul'Farrak 44-54; Sunken Temple 50-60; BRD 52-60; Dire Maul East 54-60; LBRS 55-60; **Blackmaw Hold (new) 55-60 Azshara**; DM West/North 56-60; **Shaper's Terrace (new) 58-60 Un'Goro**; Stratholme x2 and Scholomance 58-60; UBRS 59-60 | Tavern (#15); repo (Blizzard post) | B / A | agree except Alcaz upper bound (see Contradictions) |
| **Zones 50-60** (minimum questing level): 50 Burning Steppes, Western Plaguelands; 53 Winterspring, Eastern Plaguelands; 55 Silithus, **Deadwind Pass**; 60 Mount Hyjal. Also 45 Azshara, Felwood, Blasted Lands; 48 Un'Goro; 40 Shen'dralas (new) | Tavern (#1, #5) | B | one site, two pages |
| **The Barrow Deeps is a level-60 raid/instance**, not leveling content (Dec 18 fixes to "Sonya Darkhallow", "Cache of the Wardens") | Dec 18 hotfix (#14); repo | A relayed | agree |
| **Dec 18 hotfix: Camping buffs are no longer removed by a similar buff**; the camp buff drops to zero value while the other is active and resumes after | #14; repo patch note | A relayed | agree |
| **Dec 9: Warchief's Blessing and Rallying Cry apply in all six capitals; Warchief's Blessing no longer applies in Durotar/Barrens** | #13 | A relayed | checked |
| **Dual Talent Specialization at level 40 from the class trainer** | Tavern (#1); repo (50g) | B | agree |
| **Sunken Temple priest quest: "Blood of Morphaz", from Ogtinc (Azshara)**; search results list "Cenarion Aid" (quest 8254) and "Blood of Morphaz" (quest 8257) as level 52 Forever priest quests | Tavern Sunken Temple (#16); foreverdb page titles (not opened) | B | quest exists; **rewards NOT read** |
| **New ranks 50-60** (conquestcapped, Dec 23): see the table in section 5 | #11; partly matches method.gg (#3: SW:Pain 7 at 50, Mind Blast 8 at 52, Mind Blast 9 and SW:Pain 8 at 58) | B x2 | agree where both list |

## 2. Guide claims, unchecked

| Claim | Source | Grade | Note |
|---|---|---|---|
| Shadow single target: (PW:Shield optional) > Mind Blast > SW:Pain > Devouring Plague* > Mind Flay* > wand to finish. Starred steps "can be dropped when mana is low" | Icy Veins (#2, Nov 17) | B | The only post-launch rotation read |
| Level 40-60: PW:Shield > Mind Blast > SW:Pain > **SW:Death on cooldown** > Mind Blast on cooldown > Mind Flay to fill | method.gg (#3, Oct 4) | B | Pre-launch; no wand step at 40+ |
| Finish every mob with the wand: mana regen stops for 5 s after each mana spend (timer starts when the cast ENDS); front-load spells, then wand so regen runs into the next pull | Icy Veins (#2), Twicks (#7) | B x2 | The "wand-weaving rule" as Forever guides state it. No Forever change to the 5-second rule was found |
| Spirit Tap "restores mana on a killing blow"; **Vampiric Embrace can trigger it without a killing blow** | Icy Veins (#2) | B | Wording suggests the Forever talent differs from a pure regen buff. Tooltip fetch failed: **read it in game** |
| Spirit Tap and Meditation let some regen continue inside the 5 s window; Inner Focus, Contingency Plan and Desperate Prayer do not stop regen | Twicks (#7) | B | pre-launch |
| Shield before each pull (stops pushback, protects Inner Fire charges); re-shield on tankier mobs; emergency order Shield > Flash Heal/Heal; Psychic Scream only in true emergencies (pulls more) | Icy Veins, method, Twicks, Tavern | B x4 | agree |
| 2-3 mobs: SW:Pain on all, Shield (+Renew), kill one at a time with the wand; **Devouring Contagion spreads Devouring Plague when the plagued target dies**, so kill one fast; costs Inner Fire and mana, only in easy areas | Icy Veins (#2), Twicks (#7) | B x2 | agree |
| "DoTs are instant tagging mobs, unlike previous Classic" | method (#3) | B | SW:Pain tags at once |
| DoT/HoT values update dynamically as they tick, not snapshotted at cast | Tavern (#1) | B | A wizard oil or trinket applied mid-DoT counts for the remaining ticks |
| About 6% miss against mobs up to 2 levels above you | Icy Veins (#2) | B | Fight at-level or lower mobs |
| Stat priority leveling Shadow: Spell Power > Crit > Hit > Int > Spirit > Sta > mp5 | Icy Veins (#2) | B | Contradicted, see below |
| Skip training: Holy Fire, Smite past rank 2, Fear Ward, Mind Vision, Mana Burn, Shadow Protection, Resurrection past rank 1, Shackle Undead upgrades | Twicks (#7) | B | Written for a pure Shadow leveler; Edgarr heals dungeons, so Resurrection/Shadow Protection ranks are judgment calls |
| "Don't be afraid to heal dungeons as a shadow specced priest, all the way until level 60" | method (#3) | B | With dual spec this is moot, but means a Holy spec is not needed to be accepted |
| Leveling as Holy is "not recommended due to slow kill times" | Tavern (#1) | B | supports Shadow for solo |
| Trainer price is one price a level: 50 2g, 52 2g40s, 54 2g50s, 56 2g60s, 58 2g70s, 60 2g80s per spell; level-60 top ranks come from books | repo (method.gg all-class-spells) | B | not re-opened today |
| First respec 1g, each later one costs more | Icy Veins (#2) | B | repo: 1g, 5g, 10g ... toward 50g, decays weekly (amounts C) |
| Dual spec costs 50g | repo (Timesaver player reports, Dec 7) | C | he already has it |
| Cozy Sleeping Bag: up to 3 "Well-Rested" stacks, +1% XP each, persists through death; quest chain across both continents | Tavern (#4) | B | repo (rankedboost) adds: applies to kills AND quests, 2 h. Chain steps not read |
| Camp Tent (Leatherworking camp object): rested-style buff, 1 hour, persists through death | Tavern (#4) | B | Needs a leatherworker's camp; exact % not read |
| Legacy talent "Well Rested": +4% rested accrual and +4% cap per rank (5 ranks, repo); Legacy "Talented": talents unlock up to 5 levels sooner | Tavern (#4, #1) | B | check his Legacy points |
| Health potions can be crafted with First Aid in Forever | Tavern (#1) | B | He has First Aid 210: recipes/skills not read |
| "Tarnished Undermine Real" drops in dungeons with loot and buys extra rewards | Tavern (#15) | B | brief says from 55+ dungeon bosses |
| Dungeon groups hold up to 10 players | Tavern (#15), an author reply in comments | C | Would cut kill XP per head; unconfirmed |
| A party member more than 12 levels above a dungeon mob zeroes that kill's XP for all | repo (wowforeverguides) | B | don't accept level-60 carries for XP |
| Winter Veil (Dec 15 - Jan 2; presents Dec 25 - Jan 2): **Mistletoe from /kiss on a Winter Reveler in an inn, once an hour, +20 Spirit, "stacks with other buffs"**; the other result is Fresh Holly (cosmetic) | leprestore (#12) | C | Reads like compiled Classic text; duration not given; whether it stacks with Divine Spirit in Forever is UNKNOWN |
| Winter Veil quests give small XP; "You're a Mean One" (Greench, level 36 elite) 3,300 XP; "Metzen the Reindeer" (level 40) some XP; the page itself says the event is "not a leveling overhaul" and has no XP buff | leprestore (#12) | C | Winter hats are cosmetic (repo, Dec 18 hotfix) |
| Darkmoon Faire opens the Monday after the first Saturday of each month | repo | B | That puts the next one at **Jan 4-10, 2027** (my arithmetic). Sayge's buffs and whether they stack: not researched here |

## 3. Contradictions

| Topic | Version 1 | Version 2 | Better supported |
|---|---|---|---|
| Shadow rotation at 40-60 | Icy Veins (Nov 17, after launch): Mind Blast, SW:Pain, optional DP and Mind Flay, **wand to finish** | method.gg (Oct 4, before launch): add **SW:Death and Mind Blast on cooldown, Mind Flay filler**, no wand | Icy Veins for mana-neutral solo grinding (later date; Twicks agrees on wand finishing). method's is a burst sequence, usable when rested or with Cannibalize up. Neither gives mana math |
| Leveling stat priority | Icy Veins: SP > Crit > Hit > Int > Spirit | Twicks: SP > **Spirit** > Int > Sta > Crit > Hit | Both B. Spell power first is agreed; the rest should be settled by `/mnt/project-files/analysis/priest-stat-weights.py`, not a guide |
| Alcaz Island Prison range | Tavern: 48-55 | Blizzard post (repo): 48-53 | Blizzard (A) |
| Mount Hyjal range | Tavern: 60 | games.gg (repo): "55 to 60" in text, 60 in its table | 60. Reached through level-60 elites; treat Hyjal as post-60 content |
| What rested boosts | Tavern Experience page: kill XP only | Tavern Leveling overview: "a Rested buff increases XP from each source" | The Experience page (specific, matches repo) |
| Cozy Sleeping Bag scope | Tavern: +1% XP a stack (source not stated) | rankedboost (repo): kills and quests, 2 h | Unresolved; read the buff in game |
| Is Devouring Plague racial | Brief: baseline | Twicks: "was an Undead racial and is now baseline at level 20" | Same thing; consistent |
| Cannibalize | Brief: health AND mana | Twicks: "grants mana" | Tooltip (A): both, 7% each per 2 s |

Nothing found contradicts the "What we already hold" list in the brief. Two refinements: Dec 18 changed how camp
buffs interact with similar buffs (suppressed, not removed), and Cannibalize is now tooltip-confirmed.

## 4. Unknown in Forever (not found; do NOT substitute Classic values)

- Spirit Tap's exact Forever tooltip (the Icy Veins wording hints it returns mana on a kill; tooltip fetch failed).
- Dark Sacrifice tooltip: health cost, mana returned, cooldown, by rank.
- Mana cost, damage and coefficient of every rank at 52-60, so **"best spell per mana" could not be computed**.
- Whether Cannibalize can be used in Shadowform (it is not a healing spell; untested).
- Rewards of Cenarion Aid / Blood of Morphaz in Forever; whether a Benediction/Anathema equivalent exists and where.
- Priest-only quests at 54/56/58/60 other than those two and the Dire Maul trinket the repo holds
  ("Holy Bologna: What the Light Won't Tell You", Royal Seal of Eldre'Thalas, `config/gear.yaml`).
- Quest XP at 60 converting to gold: no Forever source read mentions it.
- Any XP potion/elixir or XP event: **no source read lists one**; the Dec 9 and Dec 18 hotfix reports contain no XP
  change; searches for an XP buff event between now and Jan 12 returned only Retail events. Treat as "none announced".
- Sweetpaw Jam: only a recipe page exists in search results (metabot.gg, rankedboost); tooltip, id and where it works
  were not read. The repo's line (Well Fed, +5% kill XP, 15% run speed in Hyjal) stays unchecked.
- Quest lists and caster rewards for BRD, Alcaz, Blackmaw Hold, Dire Maul East (pages not opened).
- Holy dungeon-healing advice specific to 52-60 (Icy Veins holy-priest-leveling page not opened).
- Mistletoe's duration and stacking with Divine Spirit in Forever.

## 5. Tricks and min-max details (what to do with the above)

### Shadow solo loop (guide-supported, B)
1. Fortitude, Inner Fire, Well Fed (+spell damage food also gives the +5% kill XP).
2. PW:Shield (skip on mobs that die before reaching you) > Mind Blast > SW:Pain > [Devouring Plague on cooldown if
   health is wanted; with Devouring Contagion it jumps when the target dies, so open the NEXT pull beside the corpse]
   > [one Mind Flay] > **wand from about the time DoTs will finish the mob**. Stop spending mana early: the 5-second
   timer starts when the last cast ends, and Spirit Tap/Meditation regen run while wanding.
3. 2-3 mobs: SW:Pain each, Shield, wand one down at a time; Psychic Scream only where no extra pulls are possible.
4. **Humanoid/undead zones are worth more to an undead priest**: Cannibalize returns 35% health and 35% mana every
   2 min with zero drink cost (tooltip). Eastern/Western Plaguelands (undead, humanoid cultists), Burning Steppes
   (orcs, dwarves), Silithus (Twilight humanoids), BRD and Stratholme/Scholomance trash all qualify; Winterspring
   and Un'Goro beasts mostly do not. Pair it with Dark Sacrifice (health into mana) right before a Cannibalize.
5. Will of the Forsaken: breaks Fear/Charm/Sleep. Save it for fears while healing (e.g. dungeon fears), not solo.
6. Pick mobs at or below your level (about 6% miss up to +2 levels, more above, per Icy Veins).

### Ranks to train 52-60 (ranks: conquestcapped Dec 23, B; price per spell: method.gg via repo, B; the keep/skip
column is my judgment, not a guide's, except where Twicks is cited)
| Level | Price each | New ranks | Shadow solo | Holy dungeons | Skip / defer |
|---|---|---|---|---|---|
| 52 | 2g 40s | Mind Blast 8, Devouring Plague 5, Mind Flay 5, Greater Heal 3, Holy Nova 5, Mind Soothe 3 | Mind Blast 8 first, then DP 5, Mind Flay 5 | Greater Heal 3 | Holy Nova (if untalented), Mind Soothe |
| 54 | 2g 50s | PW:Shield 9, Smite 8, Holy Fire 7 | PW:Shield 9 | PW:Shield 9 | Smite, Holy Fire (Twicks) |
| 56 | 2g 60s | Renew 9, Flash Heal 7, SW:Death 4, Mana Burn 5, Psychic Scream 4, Shadow Protection 3 | SW:Death 4 only if he uses it | Renew 9, Flash Heal 7 | Mana Burn, Scream, Shadow Protection (Twicks) |
| 58 | 2g 70s | Mind Blast 9, SW:Pain 8, Greater Heal 4, Desperate Prayer 7*, Resurrection 5, Mind Control 3 | Mind Blast 9, SW:Pain 8 | Greater Heal 4 | Resurrection 5, Mind Control (*Desperate Prayer listed for all; in the wiki it is a Dwarf quest spell) |
| 60 | 2g 80s (+books) | PW:Fortitude 6, PW:Shield 10, Dark Sacrifice 5, Prayer of Spirit, "19 others" | n/a | Shield 10, Fortitude 6, heals | books from drops/AH can wait |
At under 1g on hand, the order at 52 is: **Mind Blast 8 (kills faster every pull) > Greater Heal 3 (dungeons) > DP 5 >
Mind Flay 5**. Since he plans to heal at 60, Shadow ranks at 58 (Mind Blast 9, SW:Pain 8: 5g 40s) are the first to
drop if he will be 60 within a day or two of 58. Low ranks keep full spell power for roughly 17 levels (repo, C), so
an un-upgraded heal rank is still efficient per mana: skipping a rank costs throughput, not efficiency.

### XP mechanics that change decisions
- Rested doubles KILL XP only and Well Fed adds 5% to kills only, so **spend rested XP on mob-dense questing/grinding,
  not on quest hand-in sessions**; in dungeons kill XP is about 60% of Classic and split (28% each in a 5-group), so
  rested is poorly spent there too. Do each 52-60 dungeon once with every quest in the log (the quest XP is the
  point), then go back to questing; repeat runs are for gear/Reals, not XP (Tavern, Blizzard via Icy Veins).
- Log out in an inn/capital every time (5% of a level per 8 h). The 150% cap takes about 10 days;
  8 hours logged out is 5% of a level.
- Sunken Temple (50-60): 6 Horde/neutral outdoor-start quests plus the priest quest "Blood of Morphaz" (Ogtinc,
  Azshara; prerequisite Cenarion Aid). Collect them all before the one run: The Temple of Atal'Hakkar (Fel'zerul,
  Swamp of Sorrows), Zapper Fuel (Liv Rizzlefix, Barrens), The Sunken Temple (Witch Doctor Uzer'i, Feralas;
  shareable), The Stone Circle / Into the Depths (Marvon Rivetseeker, Tanaris), Jammal'an the Prophet (Atal'ai
  Exile, Hinterlands; shareable), The God Hakkar (Yeh'kinya, Tanaris), plus Secret of the Circle and The Essence of
  Eranikus inside. Cloth there: Vestments/Gloves/Kilt of the Atal'ai Prophet (Jammal'an), Embrace of the Wind
  Serpent (Avatar of Hakkar, needs the Ancient Egg chain), Soulcatcher Halo, Atal'ai Gloves (zone drops). Stats and
  ids NOT confirmed for Forever.
- New Forever dungeons in range: Alcaz Island Prison (48-53/55, Dustwallow) now, Blackmaw Hold (55-60, Azshara),
  Shaper's Terrace (58-60, Un'Goro; drops Reals since Dec 16). First-run quest XP in each is new XP he has not used.
- No level-60 or 12-levels-above player in the group: it zeroes dungeon kill XP (repo).
- The Winter Veil quests are small XP and a detour; Mistletoe (+20 Spirit, if it works as the seller page says) is
  free from any inn's Winter Reveler when he is already logging out there. Ends Jan 2.

### Gold saving
- Train only the rows marked for the spec he is using that day; one price per spell means every skipped rank is
  2g 40s to 2g 80s kept. By the table above the 52-58 keep list is 10 ranks, about 25g 40s (52: 9g 60s; 54: 2g 50s; 56: 5g 20s; 58: 8g 10s);
  the skipped ranks in the same levels (10 of them, counting SW:Death 4 and not Desperate Prayer) would cost about 25g 60s.
- He has dual spec, so no respecs are needed while leveling; the respec price rises with each use and decays weekly
  (repo), so the one planned reset at 60 (Shadow slot to a second healing spec) should be the only one.
- Cannibalize + Dark Sacrifice + wand finishing replace most water in humanoid/undead zones.
- First Aid health potions (Tavern claim) may replace bought potions: check his First Aid recipe list.

## 6. In-game tests Andrew should run
1. Read and screenshot the **Spirit Tap** talent tooltip and the buff it gives after a kill (mana returned? regen %?
   duration?). Does a Vampiric Embrace target's death trigger it?
2. Read the **Dark Sacrifice** tooltip (ranks 3-4): health cost, mana gained, cooldown. Then: Dark Sacrifice at full
   health, immediately Cannibalize; note mana before/after.
3. **Cannibalize in Shadowform**: does it channel, and does the health part tick (Shadowform blocks healing spells)?
4. Mana-neutral check: 10 same-level mobs with Mind Blast > SW:Pain > wand only, then 10 adding DP + one Mind Flay.
   Note mana at start/end and total time for each set.
5. /kiss a Winter Reveler in an inn: note the Mistletoe buff's stat, duration, and whether Spirit on the character
   sheet rises while Divine Spirit is up.
6. Hover the Cozy Sleeping Bag buff if he has it (does it say kills, quests or both?) and check his Legacy tree for
   Well Rested / Talented ranks.
7. At the priest trainer at 52: confirm 2g 40s per rank and whether Dark Sacrifice/Touch of Weakness ranks cost gold.
8. Open the quest log for "Cenarion Aid" (priest trainer at 50+) and record the three "Blood of Morphaz" reward
   tooltips.
9. First Aid trainer/recipe list: is there a craftable health potion at 210?

## 7. Not fetched (budget ran out): open these next
| URL | Should settle |
|---|---|
| https://wowhandbook.com/classes/priest/quests/ ; https://foreverdb.net/quest/8254-cenarion-aid ; https://foreverdb.net/quest/8257-blood-of-morphaz ; https://www.foreverwiki.net/w/Blood_of_Morphaz/ | Priest quests 50-60 and reward stats/ids; Benediction equivalent |
| https://www.icy-veins.com/wow-forever/holy-priest-leveling ; https://www.warcrafttavern.com/forever/guides/holy-priest/ | Holy dungeon healing 52-60, talent order |
| https://www.warcrafttavern.com/forever/guides/cozy-sleeping-bag/ ; .../camping-objects-buffs/ ; .../legacy/ | Sleeping bag chain, tent/camp buff values, Legacy XP talents |
| https://www.warcrafttavern.com/forever/guides/blackrock-depths/ ; .../alcaz-island-prison/ ; .../blackmaw-hold/ ; .../dire-maul-east/ ; .../shapers-terrace/ | Dungeon quests and caster loot |
| https://www.method.gg/wow-forever/all-class-spells/priest | Trainer costs and mana costs per rank |
| https://gamer-guides.com/warcraft-forever/priest-talents-changes/ ; https://conquestcapped.com/guides/wow-forever/wow-forever-priest-talents/ | Spirit Tap text |
| https://timesaver.gg/blog/wow-forever-dual-spec-respec-cost ; https://www.icy-veins.com/wow-forever/news/respec-costs-on-wow-forever-beta-down-to-1-silver/ | Respec price ladder |
| https://rankedboost.com/world-of-warcraft/forever/recipes/recipe-sweetpaw-jam/ ; https://metabot.gg/en/wow-forever/items/recipe-sweetpaw-jam | Sweetpaw Jam |
| https://www.warcrafttavern.com/forever/guides/darkmoon-faire/ | Sayge buffs, January dates |
| https://mobalytics.gg/wow-forever/classes/toleduck-priest-leveling-guide ; https://www.coachcarry.com/blog/restedxp-vs-dungeon-leveling-in-wow-forever | More leveling tricks; RestedXP route notes |


**Added Dec 25 (note 10):** the sleeping bag's scope is settled from his own turn-ins (quest XP too, +3%), and the
Camp Tent needs Leatherworking 20 to place, so he gets it only from other players' camps. See `10-camping.md`.
