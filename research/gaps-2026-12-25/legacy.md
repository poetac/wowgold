# legacy: Legacy points, and the gold/profession rows of FOREVER-SYSTEMS.md (Dec 25, 2026)

Grades: **measured** (his records / our house data), **sourced** (Forever primary source), **guide, unchecked**,
**unknown**. Raw notes: `raw-legacy/` (two text files). Nothing in the repo was edited.

Sources used
- Wowhead Forever: achievements list (`/forever/achievements`, 497 rows), each achievement page, the Legacy
  calculator's data files (`nether.wowhead.com/forever/data/legacy-calculator?dv=4`, build 1.60.1.71346, and
  `.../data/legacy-progress?dv=3`), tooltips, `currency=3469`, `item=271994`, `npc=227853`, `npc=256386`.
- Blizzard: news 24307383 "Get to Know the World of Warcraft: Forever Legacy System"; support article 000137430.
- Client UI: Gethe/wow-ui-source, branch `forever`, commit 2b3f093 (1.60.1.71619), `Blizzard_LegacySystem`.
- His data: `sync/acct-<alias>/WowGold.lua` (sheet of Dec 25 22:42 UTC), `ledger/runs/*.jsonl` (35 runs, Nov 12 -
  Dec 24), `ledger/events` (19 catch rows), `daily/114/2026-12.csv` (Dec 18-24, median of the daily lowest price).
- **Blocked part way:** www.wowhead.com started answering "Human Verification" (a bot check) after about 25 page
  reads. I did not try to pass it. Not read because of it: the Favor vendor's `sells` list (Favor costs), the
  Wowhead Legacy guide 34790, quest pages for Unstable Magic. Tooltips (nether.wowhead.com) kept working.

---

## A. Legacy points

### 1. The 65 challenges (sourced: Wowhead achievements list + legacy-progress criteria)
Each gives 1 point. Every page says "Account-wide progress". A second set of 65 ids (63969-64033) is the Hardcore
copy (`hc: true`); `64283 Played in the WoW: Forever Beta` grants 16 points (not his).

| Group | n | Exact criteria |
|---|---|---|
| Classes | 27 | Novice / Experienced / Master <Class>: "Reach level **25 / 45 / 60** for the first time on a <Class>", nine classes (Priest 62000-62002, Mage 61994-61996) |
| Tradeskills | 18 | Journeyman / Expert / Artisan: "Reach **150 / 225 / 300** skill in X for the first time", X = Alchemy, Blacksmithing, Enchanting, Engineering, Leatherworking, Tailoring (62012-62030). Blizzard: "each non-gathering primary profession". Cooking, Fishing, First Aid, Herbalism, Mining, Skinning: none |
| Dungeons | 3 | Novice Spelunker 62031 (6): Ragefire Chasm **or** Hall of Thanes; Ruins of Lordaeron (Rath'mael); Wailing Caverns (Mutanus the Devourer); The Deadmines (Edwin VanCleef); Shadowfang Keep (Archmage Arugal); Excavation Site: Wetlands (Relic Guardian) |
| | | Experienced Spelunker 62032 (10): City of Dalaran (Shade of the Archmage); Blackfathom Deeps (Aku'mai); Gnomeregan (Thermaplugg); The Drowned City (Min'loth the Serpent); Scarlet Monastery Graveyard (Thalnos), Library (Doan), Armory (Herod), Cathedral (Mograine); Razorfen Kraul (Charlga); Krol'dok Stronghold (Overlord Mugg) |
| | | Master Spelunker 62033 (17): Razorfen Downs (Amnennar); Uldaman (Archaedas); Zul'Farrak (Chief Ukorz); Maraudon (Princess Theradras); Alcaz Prison (Blazeroar); Temple of Atal'Hakkar (Shade of Eranikus); Blackrock Depths (Emperor Thaurissan); Blackmaw Hold (Varrox Bleakhoof); Lower Blackrock Spire (Wyrmthalak); Upper Blackrock Spire (Drakkisath); Scholomance (Gandling); Stratholme: Live (an encounter criterion, boss not named in the data); Stratholme: Dead (Baron Rivendare); Dire Maul East (Alzzin), North (King Gordok), West (Immol'thar); The Shaper's Terrace (Nanaya) |
| Raids | 3 | Conqueror of the Wilds 62034 (Hyjal Summit, 13 encounters); Conqueror of the Deeps 62035 (Barrow Deeps, 8); Conqueror of the Lair 684 (Defeat Onyxia) |
| Adventure | 2 | Explorer 62382: "Have a character with the Explore Azeroth achievement" (62053 = Explore Eastern Kingdoms + Explore Kalimdor). Lord Valthalak Laid to Rest 62054: the questline An Earnest Proposition to Saving the Best for Last (the Tier 0.5 chain) |
| PvP | 12 | Rank 3 / 7 / 10 / 13 / 14; Master of Alterac Valley / Arathi Basin / Warsong Gulch / Darkspear Islands (Exalted); Field of Honor: Week 4 / 7 / 10 |

The dungeon criterion is the kill of the named boss. "Only the final boss is needed" is a Wowhead comment
(unchecked); his own record agrees: his Wailing Caverns run of Nov 12 had 159 kills and no end boss, and Wailing
Caverns is still unticked.

### 2. Semantics
| Question | Answer | Grade |
|---|---|---|
| Points account-wide? | Yes. "These points are Battle.net account-wide and available to all your non-Hardcore characters"; each character spends them separately, up to 16 | sourced (Blizzard 24307383) |
| Dungeon credit per character or account? | Account, criterion by criterion. Edgarr's sheet ticks Ruins of Lordaeron on Novice Spelunker, but Edgarr has no run there and no kill XP there since level 11; Glas finished it Dec 19 | measured (WowGold.lua `ach` 62031 4/6, `levelLog`, `ledger/runs`) + sourced ("Account-wide progress") |
| Points after unlearning a profession? | The text is "Reach N skill ... for the first time" and the challenge is an achievement with an earned date; nothing in the client or Blizzard's post takes one back. The unlearn case itself was not tested by anyone I could read | sourced wording; the case itself **unknown** (check 3 below settles it without unlearning anything) |
| Do outgrown (grey) dungeons count? | A Wowhead commenter got Razorfen Kraul credit on a level 60 druid | comment, unchecked. His own test is the two missing Novice bosses |
| Hardcore | Challenges done on Normal do not show in Hardcore; Hardcore ones count everywhere; 12 Hardcore challenges replace the PvP ones | sourced (Blizzard) |
| One character's ceiling | 29: 3 leveling, 6 tradeskills, 12 PvP, 2 Adventure, 6 dungeons and raids | sourced (Blizzard) |

### 3. Perk reset cost
- Held as: "10g/20g/40g, Wowhead comments, unchecked".
- Found: "at your own class trainer; first reset 10 gold (beta); whether it rises is not known"
  (gamerblurb.com/guides/wow-forever-how-to-reset-legacy-points): **guide, unchecked**. The client's Legacy window has
  its own Reset button (`C_Traits.ResetTree`, shown unless the tree is flagged `cannotRefund`) and shows no price
  anywhere in its code, so the client source does not settle it. 20g and 40g have no source I could find.
- **unknown** until he looks: the price is on the confirmation box (check 1 below).
- Why it matters now: he has **already spent 7 points in Adventure** (below), and the advice for 60 is all in
  Resourcefulness, so that plan needs one reset.

### 4. The perks (sourced: Wowhead Legacy calculator data, build 1.60.1.71346; spell tooltips agree)
Three trees; the third is "Resourcefulness" on Wowhead and in Blizzard's post, "Progression" in the client's
constants and in his sync. "Needs N" = points already spent in that tree.

Perks we advised
| Perk | Tree, max, needs | Rank advised | Exact effect |
|---|---|---|---|
| Gourmand | Res., 3, 0 | 3 | food buff duration +33% a rank, +100% at 3 |
| The Quick and the Dead | Res., 2, 0 | 2 | +10% speed while dead; helpful spells cost nothing for 2 min after being resurrected or until combat (1 min, 5% at rank 1) |
| Reinforce | Res., **5**, 0 | 3 | 8% less durability loss on death a rank: 24% at 3, 40% at 5 |
| Permanence | Res., 2, 5 | 2 | party/raid-wide long class buffs last +100%; camp rest benefits last +100% (50% each at rank 1; the Wowhead search blurb says camp +50% at rank 2, the calculator says +100%) |
| Diplomat | Res., 5, 5 | 5 | reputation gains +2% a rank, +10% at 5 |
| Reagent Economy | Res., 1, 10 | 1 | "Your class abilities no longer require reagents purchaseable from vendors" |
| Thrill of Adventure | Adv., 5, 0 | 5 | 1% of max health and mana over 10 s per killing blow on a non-trivial enemy, a rank (5% at 5); not in dungeons, raids, battlegrounds |
| Well Rested | Adv., 5, 0 | 5 | rested XP builds 4% faster and its cap is +4% a rank (20% at 5) |
| Talented | Adv., 5, 5 | 5 | talent points start at level 9/8/7/6/5 instead of 10; never more than 51 |

The priest's 16 (3+2+3+2+1+5) and the mage's 15 are both legal orders of spending.

Perks that touch gold or professions (all in the Professions tree)
| Perk | Max, needs | Effect | Worth to him |
|---|---|---|---|
| Working Overtime | 5, 0 | skill-up chance from any tradeskill +4% a rank (20%) | priced Dec 30: Tailoring 232-300 is 160g without it, 149g if it multiplies the chance (likelier), 83g if it adds 20 points; a player's 25 green crafts showed no effect. Not worth 5 points (`research/news/2026-12-30-gold-profession-tips.md`) |
| Bountiful Harvest | 5, 0 | +20% a rank chance of Scarce materials from Mining, Herbalism, Skinning | none: he has no gathering skill |
| Bartering | 2, 5 | vendor item prices -5% / -10% | 10% of what he buys from vendors (thread, vials, vendor recipes); "items", so trainer fees are not named |
| Master Chef | 5, 5 | cooking: 10% a rank chance of an extra result | consumables only |
| Performance Bonus | 3, 5 | 5% a rank chance of double Merchant's Favor on a crate | +15% Favor at 3 |
| Luremaster | 2, 5 | with a lure: 25% / 50% chance of an extra fish | his fish sell for 0.05s to 1.7s each: nothing |
| Dedicated Study | 1, 10 | 25 s cast, 23 h cooldown: +1 skill in the lowest of his primary and secondary tradeskills; with all five at 300, 2-4 of a random Elemental Essence | one free point a day, lowest skill first (First Aid 210, then Enchanting 225) |
| 2 locked nodes per tree | | "To be added in a future update" | |

No perk changes disenchanting, the auction cut, crafting output of Tailoring or Enchanting, or vendor **sell**
prices. Frequent Flier (Adventure, needs 10): flights 50% cheaper and 20% faster.

Is a different pick better for gold/professions? **No change recommended.** The only countable gold perks are
Bartering (10% off vendor goods, needs 5 points first) and Dedicated Study (needs 10 first); together 11 points for
a few gold a week, against wipe recovery, 2-hour buffs and free candles for a raider. Two corrections matter more
than the pick:
1. **He has earned 7 points, not 16.** "16 a character" is the spending cap. Advice must be ranked for the points he
   will actually have at 60 (about 8 to 10, list below), not for 16.
2. The mage cannot spend 15 either: she spends from the same earned total (7 today).

Order for the priest at 60 with N points (same perks, cut to fit): Gourmand 3, Quick and the Dead 2 (5 spent, opens
the next row), Permanence 2 (7), then Reinforce to 3 (10, opens Reagent Economy), Reagent Economy (11), Diplomat
last.

### 5. His own data (measured, WowGold.lua sheet Dec 25 22:42 UTC; addon 0.11.1)
- **The `legacy`, `perks` and `ach` blocks are present for Edgarr.** Glas has none yet (her sheet is older than
  0.9.2: it still says `talents: C_ClassTalents only`); it fills the next time she logs in.
- Earned 7 of 65, spent 7: `legacy = {e: 7, s: 7, q: 0, max: 65}`. **Perks spent: Adventure 7 = Well Rested 5,
  Talented 2.** Professions 0, Progression 0. This closes the row's open question.
- The 7: Novice Priest (Nov 16), Experienced Priest (Dec 13), Journeyman Enchanter (Dec 14), Expert Enchanter
  (Dec 23), Journeyman Tailor (Dec 23), Expert Tailor (Dec 24), Experienced Spelunker (Dec 10).
- Novice Spelunker **4/6: missing Wailing Caverns and The Deadmines.** The run log agrees: Wailing Caverns Nov 12 not
  finished; two Deadmines entries on Dec 24 with at most 3 kills. One point for two old end bosses.
- Master Spelunker **4/17**: has Razorfen Downs, Zul'Farrak, Maraudon, Alcaz Prison. Missing 13: Uldaman, Temple of
  Atal'Hakkar, Blackrock Depths, Blackmaw Hold, Lower and Upper Blackrock Spire, Scholomance, Stratholme Live and
  Dead, Dire Maul East, North and West, The Shaper's Terrace. His 53-60 route covers five of them.
- The run log's `done` flag under-counts: Gnomeregan (Nov 21) has no `done`, yet Experienced Spelunker needed it and
  was earned Dec 10. Trust the `ach` block over `ledger/runs` for completion.
- Artisan Tailor 231/300, Artisan Enchanter 225/300.
- Explorer: 2 of 43 zone achievements done (Thousand Needles, Moonglade). Close: The Barrens 24/25, Tirisfal 15/16,
  Silverpine 14/15, The Hinterlands 12/14, Felwood 10/12, Searing Gorge 6/7, Dustwallow 5/7. The sheet names each
  missing subzone (`ach.a[<id>].m`), so the Dec 19 line "his explored zones aren't in the synced data" is out of date.
- Points in reach: Master Priest at 60 (+1), the two Novice bosses (+1), Novice Mage at 25 (+1), Artisan Tailor
  (+1, planned), Artisan Enchanter (+1), Master Spelunker (+1, 13 dungeons). **The mage's Tailoring gives nothing
  any more**: Journeyman and Expert Tailor were earned by the priest on Dec 23-24, so the Dec 19 table's "Tailoring
  150 on the mage (~3g)" as a cheap point is void. Alchemy on the mage is the cheap one left (150 / 225 / 300; the
  Dec 19 cost estimate was about 17g in all and has not been re-priced).

---

## B. Checklist rows (gold and professions)

### 6. Reagent bag slot; Authenticator
- Sizes (sourced, tooltips): Linen 6, Light Leather 6, Woolen 8, Silk 10, Mageweave 12, Runecloth 14, Mooncloth 18,
  Bottomless 20. All bind when equipped; crafted (Tailoring, and Leatherworking for the leather one).
- House 114, Dec 18-24 (measured): Linen 5s, Light Leather 8s, Woolen 1.02g, Silk 4.00g, Mageweave 2.20g,
  **Runecloth 2.28g (14 slots)**, Mooncloth 54g, Bottomless 205g. The row's "12-14 slots at about 2g" holds.
- **Correction, enchanting bags** (tooltips): Enchanted Mageweave Pouch is 20 slots (1.65g), **Enchanted Runecloth
  Bag is 26 slots (4.99g)**. The row says "enchanting bag 20 slots".
- Which slot takes which bag (does an enchanting bag go in the sixth slot?): **unknown**, not in a tooltip.
- Authenticator: **true in Forever, sourced.** Blizzard support 000137430: the backpack has 16 slots; "4 more slots
  when you add both the Battle.net Authenticator and Battle.net Phone Notifications"; names WoW Forever. Both are
  needed, not the Authenticator alone. His sync shows 90 slots in all and cannot tell 16 from 20.

### 7. Camp objects
- **Arcane Salvager** (item 279985, Enchanting 140): tooltip only says "enables more efficient disenchanting, and
  provides all the benefits of an Enchanted Lute". The buff is spell 1283701 Boosted Disenchanting: "While near
  Arcane Salvager, chance of bonus disenchanting output is increased." **No number exists in any tooltip: the size
  is unknown.** Wowhead comments (unchecked) disagree: two testers (50 belts; 20 weapons) saw no effect, one at
  skill 225 saw "extra dusts every 3 or 4" disenchants; the wiki lists a Nov 10 hotfix "now correctly applies its
  disenchanting bonus to lower-level enchanters", which postdates some tests. The buff is lost on leaving the fire.
- Price (measured): 85s on house 114 (materials 2 Vision Dust + 1 Lesser Nether Essence = 71s; blueprint 15g).
  **Worth it?** Not known. It pays on a batch only if it adds more than 85s of materials: on the Runecloth Belt run
  (about 9g net) that is a gain of roughly 10%. Recommendation: buy one for the next batch of 20 or more
  disenchants and let the log decide; do not buy the blueprint.
- **Fishing Rack** (279965, Fishing 140; 9.5s): "ability to catch uncommon fish for 1 hour, provides Fishing Skill
  lures, and all of the benefits of a Fish Bowl". **Fishing Hut** (279966, Fishing 300; 78s): the same for rare
  fish. **Toxin Study** (279940, First Aid 140; 11s): "contains healing potions and anti-venom, and all of the
  benefits of a First Aid Kit". Each needs a campfire, replaces its tier 1 object, shares the 1 hour camp cooldown
  (all sourced, tooltips; prices measured).
- Crafting them for sale does not pay (measured, Dec 18-24, after the 5% cut): Fishing Hut +14s each (blueprint
  62g), Arcane Salvager +9s, Fishing Rack +2s, Toxin Study +1s.
- In his bags: 10 Camp Tents (he cannot place them: Leatherworking 20), 20 Fish Bowls, 40 Basic Campfire Kits.
  No Salvager, Rack or Hut.

### 8. Fish
- **What the uncommon and rare fish are: unknown.** No guide I could open names one (Warcraft Tavern, the wiki,
  Mobalytics only repeat the tooltips), and Wowhead's pages were closed to me by then. Measured: not one
  uncommon- or rare-quality fish item was listed on house 114 in December (7,892 items in `daily/114/2026-12.csv`),
  so they are either not tradeable, or common-quality items we cannot tell apart by name.
- Chef's Knife (273636; sourced tooltip): requires level 35 and Fishing 275; "Use on unique fish to prepare them in
  a special way" (Prepare Fish, 3 s cast). 7s on the house, 3s from a vendor. What it makes is not in the tooltip;
  Seasonal Fish Steaks (273295, a cooking reagent, 1.8s, also a Fishing Hut material) is the likely product:
  inference, unchecked.
- His catch log (measured): only 19 catch rows, Dec 6-12, Riverglades and the Undercity canals: Raw Greater
  Sagefish 4, Longjaw Mud Snapper 3, Rockscale Cod 3, Mithril Head Trout 3, Old Skull 2, one each of Bristle Whisker
  Catfish, Brilliant Smallfish, Oily Blackmouth, Stranglekelp. Best price among them 1.7s (Greater Sagefish,
  Stranglekelp). **No fish worth targeting shows in his log or on the house.** 19 rows is too few to rate a water.
- The test that answers it: one Fishing Hut (78s) at a campfire on a walk; the addon logs every catch.

### 9. Tarnished Undermine Real; "In Demand"
- **Dropped by 83 bosses** (sourced, Wowhead `currency=3469`): Temple of Atal'Hakkar (6: Atal'alarion, Shade of
  Hakkar, Morphaz, Dreamscythe, Jammal'an, Shade of Eranikus; boss levels 49-55), Blackmaw Hold (7), Blackrock
  Depths (10), Lower and Upper Blackrock Spire (12), Dire Maul (11), Scholomance (13), Stratholme (14), The
  Shaper's Terrace (10). **Not on the list: Maraudon, Zul'Farrak, Alcaz Prison.** So Reals start with Sunken Temple,
  his next dungeon. Mobalytics says "level 55 and above" (guide; Wowhead's list contradicts it for Sunken Temple).
- One per boss per day, more from end bosses, 105 a day in all, must be looted from the corpse: Wowhead comment,
  unchecked. The item (226404) is Unique (250), binds on pickup (tooltip).
- What it buys: Wowhead shows no `sells` list for Pix Xizzix (npc 227853, Booty Bay). Mobalytics (guide, unchecked):
  gear only: belts 100, cloaks and rings 75, trinkets 125, idols/librams/totems 50. **Nothing that makes gold.**
- **In Demand** (sourced, npc=227853 `starts`): four quests (Blackrock Legal Records 96075, Ancient Elven
  Curiosities 96076, Plague Records 96087, Titan Relics 96088), each **requires level 60**, reward Undermine Satchel
  (271994). "Show Me the Money!" (83934) requires 55. Weekly, three dungeons, 5 Reals: comments, unchecked.
- **Undermine Satchel contents** (sourced, Wowhead `contains`, out of 5,853 opened): Gold Nugget 2,861 (sells to a
  vendor for 10g), Huge Quartz Gem 1,171 (20g), Silver Necklace 576 (40g), Gold Ring 264 (100g); then 32 materials
  at 128-189 each, e.g. Black Lotus 175, Arcane Crystal 155, Fel Crystal 156, Refined Deeprock Salt 162, Greater
  Eternal Essence 171, Essences of Earth/Fire/Water/Air (4-6), Dream Dust (4-6), the high herbs (4-6).
  Value by those counts: **17.3g of vendor valuables + about 3.6g of materials at house 114 prices = about 21g a
  week** (the count shares sum to 83% and 87%, so each satchel probably holds one valuable and one material, which
  would make it about 25g). The gold study's weekly figure should be checked against this.

### 10. Dust to Motes; Motes of Unstable Magic: two different things
- **Dust to Motes** (spell 1245320, sourced): "Divides 1 pile of Strange Dust into 3 Motes of Magic", tool Runed
  Copper Rod. **Mote of Magic** (247786) is a crafting reagent "Available from enchanting vendors" (10c; 6c on the
  house). One Strange Dust is 1.14s, so the spell turns 114c into 18-30c: never worth casting for gold.
- **Mote of Unstable Magic** (274964, sourced tooltip): binds on pickup, stacks to 250, sells for 2s; looted. It is
  the turn-in for Unstable Magic / More Unstable Magic (Earthen Ring 98477 / 98476; a Kirin Tor version 96603 /
  96602). Wowhead news 383935: made soulbound, "gold strategy nerfed". Not an Enchanting material. He has done none
  of the four quests and holds no motes. Where they drop and what More Unstable Magic pays: **unknown** (quest
  pages not read).

### 11. Merchant's Favor, trade factions, writs
- His state (measured): Favor **90**; Durotar Supply and Logistics **2,000 / 3,000 Neutral**. Of Dokimi's one-time
  quests, **You're Hired! (100361) and Special Deliveries (100363) are not done** (both sourced as started by
  Dokimi, npc 256386). By the config's numbers (3,000 and 4,000 reputation, Blizzard hotfix, not rechecked) the
  first alone makes him Friendly and both make him Honored. He holds no crates and no writs.
- `config/trade_factions.yaml` against the Forever tooltips (sourced):
  | Entry | Config | Tooltip | Verdict |
  |---|---|---|---|
  | Enchant Weapon - Insight | neutral, 140 | Enchanting 140, no standing | agrees |
  | Enchant Necklace - Healing Power | friendly, 210; "+11 healing" | Enchanting 210, Friendly; +11 healing and +4 spell damage | agrees |
  | Twisting Essence Jar | friendly, 220; "(crafted, sellable)" | Enchanting 220, Friendly; the Jar **binds when picked up** | **wrong: not sellable** |
  | Recipe: Wicked Smoothie | honored, skill null | **Cooking 250**, Honored; 3,525 mana, +20 Spirit 15 min, +5% kill XP | fill skill 250 |
  | Pattern: Nethergeld Cuffs | friendly, 205 | Tailoring 205, Friendly; cuffs bind when picked up, +20 healing | agrees; own use only |
  | Pattern: Gilded Sandals | honored, 235 | Tailoring 235, Honored; sandals bind when picked up, +31 healing | agrees; own use only |
  Favor **costs** (45 / 60 / 90 / 120 / 240) were not checked: the vendor's list was behind the bot check. The
  Nethergeld "0 Favor" dispute stays open.
- **What pays:** nothing on this vendor is a product to sell: every recipe checked makes a bind-on-pickup item, so
  Favor buys his own gear and enchants (Insight now at Neutral; Healing Power neck and the Jar at Friendly), not
  income. The gold in this system is the writ coin and the crates, which `favor.py` already prices.
- Sealed writs on house 114 (measured): Journeyman 5s, Expert 0.9s, Artisan 1.0s each.
- Performance Bonus in the config's comment ("5% a rank, up to 15%, chance of double Favor") matches the perk text.

---

## Exact edits proposed

`docs/FOREVER-SYSTEMS.md`
- Line 27 (Camping, tier 2-3), last cell: `the size of each gain: measure from his log` ->
  `Salvager: buff is Boosted Disenchanting ("chance of bonus disenchanting output is increased"), no number in any tooltip, player tests disagree; 85s on house 114: try one on the next batch of 20+ disenchants. Rack 9.5s, Hut 78s, Toxin Study 11s; crafting them to sell does not pay`
- Line 29 (Legacy), replace cells 2-4:
  `7 points earned of 65 (account-wide), spent on the priest as Well Rested 5, Talented 2 (sync Dec 25). 16 is the spending cap, not what he has. Next points: Master Priest at 60, the end bosses of Wailing Caverns and The Deadmines (Novice Spelunker 4/6), Tailoring 300, Enchanting 300, mage to 25. The mage's Tailoring gives no points (the priest earned 150 and 225). Perk numbers and all 65 challenges: research/gaps-2026-12-25/legacy.md` | `open` | `reset price (guide: 10g at the class trainer, unchecked); whether grey dungeons count; Glas's sheet not synced`
- Line 31 (Trade factions), cells 3-4: `told` | (empty) -> `open` | `Favor 90, Durotar Supply 2,000/3,000 Neutral; You're Hired! and Special Deliveries not done; Favor recipes all make bind-on-pickup items; Favor costs unchecked`
- Line 32 (Reals), last cell: `Reals from which dungeon level` -> `Reals drop from Sunken Temple up (83 bosses; not Maraudon, Zul'Farrak or Alcaz); they buy gear only. In Demand needs level 60; its satchel is worth about 21g a week (Wowhead counts, 5,853 opened)`
- Line 42 (Bags): `enchanting bag 20 slots` -> `enchanting bags 20 slots (Enchanted Mageweave Pouch, 1.65g) and 26 (Enchanted Runecloth Bag, 5g)`; `4 backpack slots with the Authenticator` -> `4 backpack slots with the Authenticator and Phone Notifications together (Blizzard support 000137430)`; last cell -> `what is in his reagent slot (not in the sync); whether he has both security features`
- Line 45 (Fishing), cells 2-4: `Rack and Hut let him catch uncommon / rare fish for an hour; no such fish was listed on house 114 in December and no source names one. Chef's Knife (level 35, Fishing 275, 7s): "use on unique fish to prepare them". His log has 19 catches, best 1.7s a fish` | `open` | `one Fishing Hut (78s) on a walk shows what the rare fish are`
- Line 46 (Enchanting), last cell: `what Motes of Unstable Magic are for (he holds an Elemental Attractor)` ->
  `Dust to Motes makes Motes of Magic (a 10c vendor reagent): never worth casting. Motes of Unstable Magic are a different, soulbound quest item (Unstable Magic, Earthen Ring), 2s each to a vendor; where they drop is unchecked`

`config/trade_factions.yaml` (through a research finding, rule 5)
- Line 105-106: `why: "off-hand +8 Sta +8 Spi +19 healing (crafted, sellable)"` -> `(crafted, binds when picked up: own use)`
- Line 107: `skill: null` -> `skill: 250`

`/mnt/project-files/analysis/legacy-points-2026-12-19.md` (lead session; I did not write there)
- "65 challenges, 1 point each, shared across the account; each character can spend up to 16": add "he has 7 (Dec 25)".
- Table row "Tailoring | mage 126": the 150 and 225 points are taken (priest, Dec 23-24); only 300 is left and the
  priest is the one going there. "Cheapest points: ... Tailoring 150 on the mage (~3g)": delete.
- "His explored zones aren't in the synced data": they are since addon 0.9.2 (2 of 43 done; missing subzones named).
- Add class levels 25 / 45 / 60 and the Spelunker lists above.

Memory-style notes (for the lead to save if it wants)
- Legacy: points are earned per account (7 on Dec 25), spent per character up to 16. Never write "16 points" as if
  he had them. His priest has Well Rested 5 + Talented 2.
- Legacy dungeon criteria are account-wide per dungeon and need the end boss; the addon's `ach` block is the truth,
  `ledger/runs` `done` under-counts.
- A profession tier's point is earned once per account: a second character reaching the same skill gives nothing.
- Wowhead's Legacy calculator data file is the primary source for perk numbers; www.wowhead.com rate-limits to a
  bot check after about 25 page reads in a few minutes (tooltips on nether keep working).
- Favor recipes checked so far all make bind-on-pickup items.

## Only the owner can check (each under a minute)
1. **Reset price**: at a priest trainer, pick the option to unlearn Legacy points and read the gold on the
   confirmation box (cancel). Also look at whether the Reset button in the Legacy window (Y) is lit and free.
2. **Grey dungeons**: next time near Westfall or the Barrens, kill Edwin VanCleef or Mutanus; if Novice Spelunker
   ticks, grey dungeons count (and the second boss finishes the point).
3. **Unlearned professions**: Legacy window, Challenges, Tradeskills: a completed card shows its date and stays;
   nothing to do, just confirm Journeyman Enchanter still reads Dec 14.
4. **Backpack**: open the backpack: 16 or 20 slots?
5. **Reagent slot**: drag an Enchanted Runecloth Bag link or any enchanting bag onto the sixth slot: does it fit?
6. **Favor prices**: at the Favor vendor by Dokimi, read the cost of Insight, Healing Power, Twisting Essence Jar and
   Nethergeld Cuffs.
7. **Salvager**: one Salvager (85s) at a fire before the next disenchant batch; the log does the counting.
8. **Rare fish**: one Fishing Hut (78s) on a stroller walk; the log shows what comes up.
9. Log in on Glas once so her Legacy and achievement sheet syncs.
