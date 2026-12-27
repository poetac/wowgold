# World of Warcraft: Forever - facts and first data

## The game (as announced and patched)
- Announced at BlizzCon on Sep 12, 2026; beta from Sep 17; launched worldwide Nov 4, 2026 (3 p.m. PST = 23:00 UTC).
  Included with a WoW subscription. Level cap 60 and staying there; content comes in seasonal updates, not
  expansions (Ten Ton Hammer; Skycoach; PC Gamer).
- Realmless: players pick a ruleset (Normal, PvP, RP, RP-PvP; Hardcore later). Auction houses are per ruleset and
  faction plus a neutral Blackwater house (15% cut) - see docs/API_NOTES.md. Deeper markets than realm-based
  Classic, smaller gaps, less room for one player to move a price (Ten Ton Hammer's expectation).
- New content: zones Mount Hyjal, Zephras Isle, The Riverglades; ~1,000 new quests; nine new dungeons (incl. Hall
  of Thanes, Ruins of Lordaeron, City of Dalaran, The Drowned City); new neutral race (the Skyborne); new
  battleground on the Darkspear Islands; a professions overhaul with new materials (dyes, Starwood, Pyrite,
  sandpaper, Greater Astral Essence, Fel Crystal, Stranglevine) (Ten Ton Hammer; wow.gg; Mobalytics; PC Gamer).
- No WoW Token and no paid boosts planned; GDKP banned; stricter enforcement against gold buying promised
  (LFCarry and AccountShark quoting Blizzard; GosuGamers).
- Black Market in Powderfuse Port (Riverglades): Madam Swyndle runs a Black Market Auction House (gear, mounts,
  pets); Mister Graphed sells rare materials at fixed prices with no stock limit - Black Lotus and Arcane Crystal
  at 50g, plus new materials - which caps what those can cost on the AH. He also sells Gift of Galloping (150g,
  +10% mount speed for 15 days, stacks with other speed items) (Icy Veins; PC Gamer; Kami Labs; 17173).
- Riding at level 40: Apprentice Riding costs 100g and includes the first racial mount (Burning Crusade model);
  Honored with the home faction takes 10% off (90g). Journeyman Riding at 60 is 1,000g
  (https://www.method.gg/wow-forever/how-to-get-a-mount-in-wow-forever-cost-requirement-and-mount-options;
  https://www.warcrafttavern.com/forever/guides/riding/; https://conquestcapped.com/guides/wow-forever/wow-forever-mount-cost/).
  Added Dec 14, 2026: the first epic mount is included in that price, Honored takes it to 900g, and further epic
  mounts cost 200g each (timesaver.gg, guided.news; grade C/B, research/coach-2026-12-14/facts.md section 5).
- Darkmoon Faire: the first ran Nov 9-16 in Elwynn Forest; it opens the Monday after the first Saturday of each month
  (Forever's client holiday table, as config/calendar.yaml has it; corrected Dec 14, 2026: this line said the first
  Friday, which differs only in a month that starts on a Saturday, so May 2027's faire opens Mon May 3, not May 10)
  and alternates with Mulgore, so the next is Mon Dec 7 in Mulgore (Gfinity; Warcraft Tavern's Forever Faire guide;
  see launch_wagers research Nov 28 for the price study: turn-ins ran 1.84x their vendor price on day 3, against
  1.09x for 570 control items, and were back at vendor price by the last day).

## Raids and roadmap
- Dec 9, 2026: The Barrow Deeps (10 players, 8 bosses), Hyjal Summit (20, 13 bosses), Onyxia's Lair (40; needs the
  Drakefire Amulet; the only published prep hint is fire resistance). Group loot. New tier sets and an unrevealed
  legendary reward (timesaver.gg; expcarry; Warcraft Tavern; magicgameworld).
- **Raid readiness (checked Dec 14, 2026, for the owner's raid guide; sources opened that day).** Entry: Hyjal
  Summit and the Barrow Deeps need only level 60; Onyxia needs the Drakefire Amulet in every raider's bags. Horde
  chain: a new Forever quest, Blood and Thunder, leads to Warlord Goretooth (Kargath, from 55), then the classic chain:
  LBRS documents, Rend in UBRS (Seal of Ascension needed by one player), 20 Black Dragonspawn Eyes, four elite drakes,
  Drakkisath; about 8-12 hours (https://www.method.gg/wow-forever/onyxias-lair-attunement-in-wow-forever-how-to-get-the-drakefire-amulet).
  Brooch of the Wardens: 5 Corrupted Shards (one per first-five boss, bind on pickup) plus Intricate Filigree and
  Nelanna's Enchanted Jewel, sold at Honored with The Watchers (9,000 from Neutral; Skycoach, timesaver; Blizzard still
  says only "enough reputation", grade B). Watchers rep: 770 per first-five boss kill, 1,500 per Unsullied Owl
  Statuette, trash only to Friendly (Method, Dec 11): about 3,850 a clear, Honored on the second or third. Whether one
  brooch opens the door for the raid is unknown; no guild had killed the last three by Dec 11. Healers: players call
  3 the norm for the 10 (Blizzard forum, Dec 11), guides 4-5 in Hyjal and 8-12 at Onyxia; Blizzard said Dec 10 that
  healing needs ran higher than intended. Onyxia's hidden enrage went 10 to 12 minutes on Dec 10 (hotfix data, not a
  post); she is tauntable and has no fire immunity in Forever (Warcraft Tavern). No Raid Finder: raids form in the
  group listing (playstyle tags Learning, Relaxed, Competitive, Carry Offered). Sources disagree on the Barrow Deeps
  boss count (8, or 9 with Umbrinoth on Icy Veins) and on whether Kathris is her own Hyjal boss or Gharalis's second
  half. The owner's guide: "Raid readiness for a fresh 60 Holy priest" (project document, Dec 14).
- **Dec 15 hotfixes and the Dec 16 raid announcement (checked Dec 16, 2026, patch watch;
  https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-15-2026/2403040/26,
  https://us.forums.blizzard.com/en/wow/t/wow-forever-additional-raid-adjustments-december-16/2452302).** The Dec 15
  class tuning is live as previewed (Penance base healing +100%, Soul Warding 60%, Power Infusion on the priest and on
  Power Word: Shield; Holy Shock, Riptide and other Paladin and Shaman healing buffs). Barrow Deeps and Hyjal Summit
  trash health -15% and about a dozen boss abilities -9 to -33%; Shaper's Terrace bosses drop Tarnished Undermine
  Reals; "The Wild King Must Die" gives a reward (Rix Xizzix, Booty Bay). Dec 16 (blue post): the raids were
  "prohibitively expensive" in consumables; health and damage of almost every encounter cut from the next day,
  Umbrinoth excluded, no numbers yet; Blizzard is "discussing" targeted changes to consumable and material
  availability, for the January podcast. docs/notes/patch-2026-12-16.md.
- **Dec 14 hotfixes (checked Dec 15, 2026, patch watch; https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-14-2026/2403040/25).**
  Hyjal Summit's Underdusk Frenzies hit "significantly" softer; most raid gear from the Barrow Deeps, Hyjal Summit and
  Onyxia's Lair "modestly improved"; Power Overwhelming no longer leaves raid instances; Winter's Chill scales with
  Frostbolt's cast time. The Dec 15 class tuning (Penance, Soul Warding, Power Infusion) was not yet confirmed live.
- **Dec 12-14 news (checked Dec 14, 2026, news sweep; research/news/2026-12-14-sweep.md).** The fourth class in
  the Dec 15 tuning is the Priest (Blizzard forum post "Class Tuning Incoming - December 15", Dec 12: "we're
  looking improve the healing of three classes who have fallen behind in group content at max level", Paladin, Priest
  and Shaman, plus a Warrior reply): Soul Warding's mana discount on Power Word: Shield 15% to 60%, Penance base
  healing +100%, Power Infusion always applies to the Priest too, and Power Word: Shield benefits from it (no spec
  named; https://us.forums.blizzard.com/en/wow/t/wow-forever-class-tuning-incoming-december-15/2447984/1). Dec 11:
  Mage, Priest and Warlock shields and Drain Life stronger at ranks below the top (Power Word: Shield +6.9% one rank
  below max, up to 30% at lower ranks; max rank unchanged; Wowhead news 384196). The raid items rework (blue post Dec
  12, "We expect this work to be complete on Monday, December 14"; "a majority of drops from the raids will be
  affected") had no hotfix entry yet at about 08:00 UTC Dec 14 (Blizzard's article and forum thread end at Dec 11).
  Raid drop of note for healers: Moonwoven Leggings (278203), cloth, spell power doubled at night (datamined 21:00 to
  05:30 server time; Wowhead news 384169). A 40-player summon fight, Altairus on Zephras Isle (Dawn Waker chain,
  started by Baron Marinous in Darkshore with 20 Mathystral Amulet Fragments from Ruins of Mathystra naga; reward
  Eluvi'tor and a pet), found by players Dec 12-13; Blizzard has said nothing; whether the fragments trade is not
  stated (Icy Veins, Dec 12 and 13). Emergency realm restarts Dec 10 at 11 pm Pacific for "a critical issue"
  (Wowhead news 384176). Hardcore: still no date (no Blizzard post after the Sep 21 "sometime after launch"; kami-labs
  Dec 1, wowforevertierlist Dec 8, timesaver Dec 9). Winter Veil: still no Blizzard post; fan pages of Dec 7-13 give
  Dec 15 06:00 realm time to Jan 2 and presents from Dec 25, all from the client calendar. No auction house, Black
  Market, ban-wave, Black Lotus, Arcanite or Mooncloth-cooldown news.
- **Dec 6-13 news (checked Dec 13, 2026, weekly research).** Raids opened Dec 9 as announced. Onyxia is retuned
  up for Forever's player power and her Deep Breath changed (Icy Veins, Dec 9, citing two designers; no fire
  resistance number published). Lead designer Aggrend, Dec 10: launch night "likely overshot a bit"; nerfs to follow
  (Warcraft Tavern). Dec 10 hotfix: all enemy melee in the Barrow Deeps and Hyjal Summit 25% lower, 10-20% health off
  several bosses; Dec 11: Hyjal's Anara Chillwind spell damage 35% lower, two spells now resistible (Blizzard's hotfix
  list; PC Gamer; Massively OP, Dec 11). Hardcore: still no date (roadmap "winter"); Winter Veil: Dec 15 from the
  client calendar, no Blizzard post yet (kami-labs, Gfinity Dec 7, which lists new Forever holiday recipes and pets).
  No auction house, Black Market or ban-wave news.
- **Dec 5-6 news (checked Dec 6, 2026, weekly research).** No hotfix entries after Dec 4 on Blizzard's Forever
  hotfix page; no auction house, Black Market, drop-rate, respawn, gold or raid-tuning change, no ban wave, no
  Hardcore date (still "sometime after launch"). Blizzard's forum post "Class Tuning Incoming" (Kaivax, Dec 4) lists
  more class changes for Dec 7, among them Shadow Priest damage up (Shadow Weaving 3% a stack, Improved Mind Flay);
  nothing for professions or consumables (timesaver.gg's summary of it, Dec 5). Measured: the Dec 1 consumables
  hotfix moved no prices on house 114 (analogs.yaml `hotfix_dec1_2026_12_01`).
- **Dec 1-5 news (checked Dec 5, 2026).** Blizzard, Dec 3 ("Raids Go Live December 9"): all three open Dec 9 at
  3:00 pm PST globally (23:00 UTC), level 60; resets Tuesdays 7:00 am PST in the Americas (15:00 UTC), so the first
  lockout ends Dec 15; one-week lockouts for all three, the 10-player too (Blizzard podcast, Dec 3). Onyxia needs the
  Drakefire Amulet in the bags (Horde chain from Warlord Goretooth, Badlands, startable at 55, ends with General
  Drakkisath in UBRS); fire resistance advised. Barrow Deeps entrances: Mount Hyjal, Winterspring and Blackmaw Hold
  (https://www.wowhead.com/forever/blue-tracker/news/us/world-of-warcraft-forever-raids-go-live-december-9-world-of-warcraft-blizzard-24320506).
- Blizzard, Dec 1 video "Forever's First Raids": the deepest part of the Barrow Deeps (by most readings its last three
  bosses) is behind a door; the first five bosses each drop a fragment of the Brooch of the Wardens, reforged only
  with "enough reputation" with The Watchers. The standing is not given. The Watchers: neutral faction, camp in
  Winterspring (~52.8, 40.4), quartermaster Nelanna Keeneye, level 60 to deal with; 16 bind-on-pickup rings in one
  unique group, four lines by role from Friendly to Exalted (healer line: Initiate's/Tracker's/Watcher's/Warden's
  Signet of Resolve, up to 22/26/33/37 healing). The only rep source seen in game data is the bind-on-pickup
  Unsullied Owl Statuette ("slightly"); raid kills as a source are guides' guesses. Nothing tradeable in the gate is
  known (https://kami-labs.fr/en/wow-forever/profondeurs-des-saisons-wow-forever-reputation/;
  https://conquestcapped.com/guides/wow-forever/the-watchers-reputation/).
- Loot (developer interviews, Nov 6): the Tier 1 set is split across all three raids; item level about the same at
  10, 20 and 40; every boss has a small chance at a rarer "chase" item; Onyxia drops more than a 20-player boss.
  Legendary staff Taldramir, the Whispering Wood: teased Nov 4, source not announced; dataminers tie a Cenarion
  Circle ritual and Hyjal Summit encounters to it, and Blizzard placed the first legendary questline in the spring
  update. Raid buffs last an hour and totems reach the whole raid (Crix interview).
- Crafted Tier 1 (datamined from client data Nov 20, not announced; Icy Veins, Kami Labs Nov 21): Tailoring makes the
  mage, warlock and both priest sets (Vestments/Raiments of Conviction). A Tailoring set takes 9 Mooncloth, 70 Bolt of
  Runecloth, 32 Rune Thread and 14 Malleable Essence of Nature (3 a piece, 5 for legs), skill 300 at a camp Loom.
  Bind on equip; one crafted tier piece worn at a time, two with the Rousing Seed Pod (Revered with the Guardians of
  Hyjal). The essence comes only from disenchanting Hyjal Summit or Barrow Deeps loot, so none exists before Dec 9;
  whether it trades is unknown
  (https://kami-labs.fr/en/wow-forever/sets-fabriques-palier-1-wow-forever/;
  https://www.icy-veins.com/wow-forever/news/wow-forever-crafted-tier-sets-datamined-recipes-costs-and-set-bonuses/).
- Hints, not facts: the minimum deposit "coming" back down (Nov 6; done Nov 17); "more" raids than returning originals;
  returning Classic raids "in a meaningful way", no date.
- Hardcore ruleset: "sometime after launch", shown in the winter slot, no date (Blizzard launch post via
  timesaver.gg).
- Spring 2027: two raids (10 and 20 players), two dungeons, new area and quests, a legendary questline, PvP
  season refresh. Summer 2027: a revamped iconic raid, a new raid, two dungeons, world content, PvP refresh,
  profession and Legacy system updates (Icy Veins, conquestcapped, esports.gg). Blizzard Watch, reasoning from
  past Classic cadence, guessed early March and late May/early June.

## Hotfixes that touch the economy
- **Dec 7-11 (checked Dec 13, 2026, weekly research; https://news.blizzard.com/en-us/article/24315281/wow-forever-hotfixes-december-11-2026).**
  Dec 7: bind-on-pickup boss loot only for players present at the kill (Dire Maul's Tribute chest too); Black
  Dragonflight Molt drops for the whole party; more Badlands buzzards. Dec 8: Craftsman's Writs are one-time quests,
  no longer daily (journeyman up to 1g, expert 2g 50s at level 20, artisan 6g at 35); the reputation (Merchant's
  Favor) recipes cost "significantly" less to craft (Blizzard gives no numbers; the client tables of build 71346, read
  by Icy Veins and kami-labs: 191 recipes, Tailoring 101, reagents 5,407 to 4,059 in all (-25%), Cerulean Dye 388 to
  217, Golden Pearl 110 to 18, Mooncloth in the Bottomless Reagent Bag 12 to 4); two new reputation and Merchant's
  Favor quests; Engineering and Tailoring pattern purchases restored (corrected Dec 14, 2026: this line said "cheaper
  with more reputation", which is not what Blizzard's line says; research/coach-2026-12-14/calendar.md); Gyrofreeze Ice Reflector back at Xizzer Fizzbolt, Stormshroud Pants at Leonard Porter and Werg
  Thickblade; healthstones, mana biscuits and similar heal about 25% more. Dec 9: world buffs (Warchief's Blessing)
  apply in all capitals. Dec 10: raid nerfs (above); Rend, Pyroguard and Valthalak elite again in Blackrock Spire.
  Dec 11 (forum post "Adjustments to Consumables are Now Live", 22:06 UTC, https://us.forums.blizzard.com/en/wow/t/2447585):
  30-minute stat elixirs last an hour, Winterfall and Distilled Firewater 30 minutes; the four flasks take about a
  third fewer raiding herbs (Flask of the Titans: Gromsblood 30 to 20, Stonescale Oil 10 to 6; Distilled Wisdom and
  Supreme Power: Dreamfoil 30 to 20; Chromatic Resistance: Icecap 30 to 20), about twenty elixirs and potions one
  herb fewer (Major Mana Potion: Dreamfoil 3 to 2, Icecap 2 to 1; Greater Mageblood Elixir: Blindweed 3 to 2,
  Arthas' Tears 2 to 1), several switch from Imbued to Crystal Vial; the Damaged Undermine Supply Crate gives more
  raiding herbs plus Dark Rune and Death Lotus, and no more Raw Winter Squid, Stonescale Eel, Devilsaur Leather or
  Huge Emerald; disenchanting crafted raid items no longer yields Malleable Essence of Nature. Greater Mageblood
  Elixir is Forever-only, 20 mana per 5 seconds for 30 minutes (warcraft.wiki.gg); whether it counts as a stat
  elixir for the new hour is not stated: check the tooltip.
  Measured (dec_events.py, market day Dec 12 vs Dec 10): the ten herbs cut -22%, the changed products -36%, Death
  Lotus -66%, Dark Rune -33%, commodities with no raid tag -6% (analogs.yaml `alchemy_hotfix_2026_12_11`).
- **Dec 7-8 lines the entry above lacked (checked Dec 14, 2026, news sweep; Wowhead's copy of Blizzard's hotfix
  article 24315281 and Warcraft Tavern, Dec 8 and 9).** Dec 7: Pattern: Cenarion Herb Bag shows on Mishta's vendor
  list again; Potion of Demon Slaying and Potion of Beast Slaying now give Ranged Attack Power too. Dec 8: writ
  rewards, journeyman 175 reputation (was 75), expert 225 (was 125), artisan 300 (was 200); writs drop slightly more
  often against Waylaid Crates; stocking Wool, Silk, Mageweave, Runecloth and Golden Power Cores gave a lower-tier
  turn-in crate than intended, fixed; the two new quests are "You're Hired!" (3 more stocked Waylaid Crates: 3000
  reputation, 25 Merchant's Favor, a Sealed Journeyman Writ) and "Special Deliveries" (3 writs: 4000 reputation, 30
  Merchant's Favor, a Sealed Journeyman, Expert or Artisan Writ; writs done before count); Mooncloth Boots is now
  learned from the quest "Sacred Cloth", and a tailor missing it relearns it from Meilosh above 240 Tailoring;
  Healthstones heal 25% more and Lesser Arcanum of Constitution gives 50% more health (tooltip later); the reputation
  recipes' required levels were raised to match each profession tier. Not in Blizzard's text and not verified: a fan
  site's reading that Golden Statue, Gold Ring, Silver Necklace, Huge Quartz Gem and Gold Nugget became bind on
  pickup on Dec 7 (foreverchanges.pro; grade C, research/news/2026-12-14-sweep.md).
- Dec 1: bandages, food and healing potions restore 25% more health; drinks restore 25% more mana (mana potions not
  named); Stamina gives 15 health a point above 20; outdoor enemies hit 20% harder, 50+ dungeons 10%. Recipes: Pincer
  Bites and Skywall Souffle take Mild Spices instead of Simple Flour, Skywall Souffle "now only requires one Small Egg" (corrected Dec 14, 2026: this said "also one Small Egg", which reads as an egg added; Warcraft Tavern's copy of the Dec 1 list); SAF-T Tabs
  and SAF-T Copper Bomb take Linen Cloth (https://worldofwarcraft.blizzard.com/en-us/news/24315281). Dec 3: nothing
  economic (Discombobulator Ray, Dire Maul Tribute buffs end at death, BRD quest drop for Horde). Dec 4: class damage
  changes (hunters down; druids, mages, shamans, warriors), nothing for priests.
- Nov 5: every listing cost at least 1 silver deposit (Wowhead via timesaver.gg).
- Nov 9: player caps lowered in crowded zones, more so on PvP (Warcraft Tavern).
- Nov 10 (live Nov 17 for the AH part): minimum deposit 1 copper; gold added to most quests of level 48+; Forever
  does not convert XP to gold at level 60 (Blizzard forums; patchbot; IGGM on the delay).
- Nov 11: five dyed Tailoring bags got bigger (Green/Red Woolen Bag 10 slots, Green/Black Silk Pack 12, Red
  Mageweave Bag 14) and each needs one more bolt: larger, not cheaper (Icy Veins' headline said cheaper; the itemised
  list shows the extra bolt; storage research Nov 28). Nov 16: Fishing Rack lures for everyone and better Bloated
  Fish loot (Warcraft Tavern).
- Nov 13: Drowned City non-boss respawn 1 h -> 2 h; more cooking supplies at Nyalah Brightfire; more Fishing
  Extravaganza winners per ruleset. Nov 9: Waylaid Crates and Craftsman's Writs can drop inside dungeons.
- Nov 17: Spectral Iron Ore (new in Forever) spawns more often and can be tracked; a few creatures that shouldn't
  be skinnable no longer are; Reagent Economy (Legacy) should no longer stop working; UBRS back to full difficulty
  (Warcraft Tavern; Blizzard's hotfix thread post 12).
- Nov 19: Seed Hybridizer re-enabled with adjusted values and a chance of failure; Scarce Herb Seeds can no longer
  go in it; Motes of Unstable Magic are now soulbound; Tauren Cultivation more reliable, and fixed for Purple Lotus
  (https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-november-25-2026/2403040/13).
- Nov 20: each dungeon can be reset and entered at most 5 times an hour (was 10): less dungeon-farmed supply
  (cloth, BoE gear, enchanting materials); Perfect Yeti Hide drop bug fixed; Gor'marok respawns faster; Toron
  Rockhoof's forge and anvil in Summit of Eternity usable again
  (https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-november-25-2026/2403040/14).
- Nov 23: clam foods give the right Well Fed and are recategorized; Murloc Fin Soup buffed to the next food tier;
  the Obsidian Sentinel (Uldaman) drops its loot; world buffs no longer fall off when changing zones (still off on
  raid entry); Darkmoon Faire buffs were granting twice their power, fixed
  (https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-november-25-2026/2403040/15).
- Nov 25: all rogue poisons and Blinding Powder temporarily bind-on-pickup while a bug is fixed (and the client
  tables of the same day sell all 20 poisons to vendors for 0: their merchant floor is gone); Unerring Purpose sells
  to vendors for more than 2c; Magram Village centaurs respawn faster; Alterac Valley reputation and honor reworked
  toward objectives, and AV lootable quest items are no longer mailed
  (https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-november-25-2026/2403040/16). The Blizzard article
  is one living page (https://news.blizzard.com/en-us/article/24315281/wow-forever-hotfixes-november-25-2026); the
  forum thread's RSS (`/t/x/2403040.rss`) gets a post per update, which is what the news watcher reads.
- Economy holds and exploits (blue posts): Blackmaw Hold non-elites dropped elite loot over the Nov 14-16 weekend;
  hotfixed Nov 16, exploit gold removed and heavy abusers suspended Nov 17
  (https://us.forums.blizzard.com/en/wow/t/actions-for-blackmaw-hold-abuse-november-17/2419757/1). A lockbox exploit
  got a temporary change Nov 22 (9:55 PST) with a proper fix in progress
  (https://us.forums.blizzard.com/en/wow/t/lockbox-exploit-and-economy-hold-heuristic/2426335/4).

## Leveling 46 to 60: checked 2026-12-14 (the leveling thread)
Facts behind `src/wowgold/xp.py` and docs/notes/leveling-46-60-2026-12-14.md, each page opened Dec 14.
- **XP table**: Forever keeps Classic's. "XP to 60" is published as 4,084,700, Classic's exact sum
  (https://wowforeverinfo.com/guides/leveling-horde/; https://lfcarry.com/guides/wow-forever-power-leveling).
- **Hours**: LFCarry (a boosting service) gives 29 hours for 40-50 and 35 for 50-60 on a quest-led route with one run
  of each dungeon, 120 for 1-60, "100 to 150" for a strong Classic player; CoachCarry says 140-150 solo for an addon
  route and that Blizzard publishes no figure (https://www.coachcarry.com/blog/restedxp-vs-dungeon-leveling-in-wow-forever).
- **Dungeons vs questing**: Aggrend (Oct 8): dungeon XP an hour should be very close to the best questing. Kill XP
  60% of Classic since Nov 9 (above); dungeon quests lost half their extra XP on Oct 1; a party member more than 12
  levels above a dungeon enemy zeroes that kill's XP for the whole party (Nov 13-14)
  (https://wowforeverguides.com/leveling/experience).
- **Rested**: 5% of a level per 8 hours, capped at 150%; doubles kill XP only. Well Rested (Legacy) has 5 ranks of 4%
  rate and cap each. Nutritious food +5% kill XP 15 min; Cozy Sleeping Bag +1% a stack (3) kills and quests, 2 h
  (https://rankedboost.com/world-of-warcraft/forever/buffs/xp-buffs/).
- **Dungeons 40-60** (Blizzard, http://worldofwarcraft.blizzard.com/en-us/news/24301455; Icy Veins): Krol'dok
  Stronghold 40-45 (Riverglades), Alcaz Prison 48-53 (Dustwallow), Blackmaw Hold 55-60 (Azshara), Shaper's Terrace
  58-60 (Un'Goro), with Classic's Uldaman 41-51, Zul'Farrak 44-54, Maraudon 46-55, Sunken Temple 50-60, BRD 52-60,
  Dire Maul 54-60, LBRS 55-60, Scholomance and Stratholme 58-60, UBRS 59-60.
- **Zones**: Mount Hyjal is "55 to 60" (games.gg) or "60" (wowforeverinfo, games.gg's own zone table); reached
  through Darkwhisper Gorge (level 60 elites) south of Everlook. Shen'dralas, south-east of Desolace: no published
  range (exputer: "40-45 or 45-53"). Riverglades 35/36-44/45.
- **Keys**: Hyjal Summit and the Barrow Deeps need only level 60; Onyxia the Drakefire Amulet (Kargath, 55, 15
  quests); Scholomance key from the Bulwark (55); BRD's Shadowforge Key (Dark Iron Legacy, 48/52); Dire Maul's
  Crescent Key from Pusillin; the UBRS seal's last reward may be missing from the game data
  (https://conquestcapped.com/guides/wow-forever/wow-forever-attunements/).

## Where Forever differs from Classic: checked 2026-12-05 (the Forever-coverage audit)
The audit behind the Forever watch (docs/notes/forever-gap-audit-2026-12-05.md). New facts, with their sources;
"datamined" means client data, not announced.
- **Dungeon XP**: kill XP in dungeons was 40% of Classic Era's at launch and was raised by half on Nov 8-9, to about
  60%; quest XP is higher than Classic's (Blizzard hotfix Nov 9; https://guided.news/en/news/wow-forever-dungeon-xp-boost-group-fix/).
  Classic's dungeon-farming routes and the cloth and greens they supplied are smaller in Forever.
- **Bloated Fish**: the Nov 16 hotfix raised their drop chance from the Fishing Rack and "adjusted their loot tables
  accordingly"; the line under "Hotfixes" reads it as better loot, a player post of Dec 1 says they lost their value
  (https://www.warcrafttavern.com/forever/news/fishing-rack-adjustments-wow-forever-hotfixes-for-november-16/;
  https://us.forums.blizzard.com/en/wow/t/fishing-in-wow-forever/2371569). Unsettled: his catch log decides.
- **A Forever test realm (PTR)** appeared in the Battle.net launcher on Nov 30, replacing the beta entry; its servers
  were not updated then (https://www.wowhead.com/news=384019/wow-forever-ptr-added-to-battle-net-launcher). The
  wago sync now notes any Forever product besides `wowf` once a day, and research reports a new test build.
- **A weekly level-60 gold quest**, "In Demand" (four in rotation, three named dungeons each; players report 10-25g)
  (https://www.wowhead.com/news=384030/same-weekly-max-level-gold-quest-as-last-week-in-wow-forever): a gold faucet at
  60 that Classic did not have.
- **The trade factions** (Durotar Supply and Logistics / Azeroth Commerce Authority): easier reputation, recipes
  sooner and more recipes each patch were announced as planned (podcast, Nov 19; no date). A Forged Delivery Receipt
  (Uncertified Scribes; Horde: the Barrens) turns a filled Waylaid Crate into reputation instead of Merchant's Favor
  (https://www.wowhead.com/news=383976/earn-azeroth-commerce-durotar-supply-reputation-faster-in-wow-forever).
- **Alchemists' own elixirs and flasks** last twice as long and are 25% stronger on themselves (potions not)
  (https://www.icy-veins.com/wow-forever/alchemy): fewer flasks a raid night for an alchemist raider.
- **Crafted Tier 1 beyond Tailoring** (datamined, build 1.60.1.71139): 72 pieces in 18 sets (Blacksmithing 20,
  Leatherworking 36, Tailoring 16) and 28 other level-60 crafts, all with Malleable Essence of Nature; Blacksmithing
  also takes Elemental Flux, Arcanite and Heavy Thorium (https://foreverdb.net/article/whats-coming-in-wow-forevers-first-content-update;
  https://timesaver.gg/blog/wow-forever-artisans-tier).
- **Biomes**: many items, trinkets most, gain power by the biome the wearer is in (ten biomes), so which BoE gear is
  wanted depends on the raid's zone (https://www.wowhead.com/news=384011/all-known-biomes-in-wow-forever-where-to-find-them-how-to-gear-for-them).
- **Hotfix lines the log above lacked**: Swiftstrike Shot and Swiftfeather Arrow no longer bind on pickup (Nov 10,
  so they trade); the Obsidian Sentinel's loot came back at reduced value (Nov 23); Dire Maul Tribute chest rewards
  are cut when bosses are reset (Nov 28); Zephras Isle trade-supply vendors sell apprentice profession bags (Nov 5);
  Tastyfish schools keep spawning until the Extravaganza ends (Dec 3).
- **Renamed Classic items** (our own data, Forever's names against the Classic dataset's for the same id): 48 traded
  items, e.g. 3825 Elixir of Fortitude -> Elixir of Lesser Fortitude (and "Elixir of Fortitude" is now a new item,
  250334), 3826 Major Troll's Blood Elixir -> Troll's Blood Elixir, 8951 Elixir of Greater Defense -> Elixir of
  Defense, 9206 Elixir of Giants -> Elixir of Greater Strength, 9224 Elixir of Demonslaying -> Potion of Demon
  Slaying, the water-walking and detection elixirs -> Draughts, many "Plans:" -> "Pattern:". The research update's
  `classic_name_shift` finding lists the curated lines this touches.
- Not verified: Onyxia's Forever loot ("not 1:1" with Classic, Blizzard podcast Dec 3); Barrow Deeps and Hyjal
  Summit loot not datamined yet; no client build after 1.60.1.71139 on Dec 5 by ForeverDB's changelog.

## Vendor prices Forever changed (its client tables by build, via wago.tools)
Forever's own client tables (ItemSparse, by build) give the exact merchant price and its history; hotfixed prices
reach them 2-3 days after the hotfix. `wowgold.wago` keeps this history on the data branch
(`static/client/items.jsonl`, changes in `static/vendor_changes.jsonl` with source `client-db`).
- Build 70862 (Nov 7): Mild Spices sells for 1c (was 2c; hotfix Nov 5).
- Build 70938 (Nov 13): Iron Grenade 5s -> 1s 25c and Minor Arcane Elixir 25c -> 5c (hotfixes Nov 10), plus 116
  armor pieces (mostly crafted chain and plate) whose sell and buy-back prices fell ("vendor buy-back prices for
  some crafted armor were reduced", Nov 10). 140 items changed price between launch and Nov 25 in all.
- Build 71139 (Nov 25), not in any hotfix text: the 20 rogue poisons now sell for 0 (Deadly Poison was 30c), and
  Gustberry Juice's vendor buy price rose from 25c to 1s 25c a stack of 5 (its sell price 5c -> 6c).
- Build 71346 (built Dec 9; checked Dec 15, 2026, weekly research), not in any hotfix text: the six camp-workstation
  reagents (Bottled Screams, Lich's Index Finger, Essence of Anarchy, Undeath Engine, Golem Heart, Maker's Spark)
  sell for 50s (was 2g 50s) and list a buy price of 2g (was 10g). It was live before the build: the owner's client
  read 50s at 22:31 UTC Dec 7. On house 114 their auction price slid from 5.4x to 1.1x the new merchant price in
  about 18 hours and held there for a week; the workstations fell 40-54% (analogs.yaml
  workstation_reagents_merchant_cut_2026_12_07). This is the "Dec 8 03:00 shock" that shocks.py found.
- About 10% of the Classic dataset's vendor prices (499 of 4,814 comparable items) are wrong for Forever, 77 of
  them consumables, trade goods or reagents: Greater Mana Potion 3s -> 1s 20c, Heavy Mageweave Bandage 8s -> 6s,
  Magic Resistance Potion 1s 50c -> 20c, Common Parchment 31c -> 1s 25c. The merchant floor now trusts the owner's
  game client first, then these tables, then Blizzard's API; the dataset is only a soft floor (metadata.py).
- Datamined, unconfirmed: build 71037 (Nov 20) added 72 pieces of nine Tier-0.5-style sets (Feralheart, Darkmantle,
  Heroism, Beastmaster's, Deathmist, Sorcerer's, Virtuous, Soulforge, The Five Thunders; item level 55-66, selling
  for 5-20g); since launch the client also gained "Elixir/Scroll of Endless ..." items (ids 289081-289334), Ruined
  Herb Seeds (291874, ties in with the Nov 19 Seed Hybridizer change) and Camper's Lure (291005). Research
  material, not facts (`static/client/new_items.jsonl`).

## Profession cooldowns (Forever's client tables, SpellCooldowns build 71139; first seen via timesaver.gg Nov 12)
- About an hour shorter than Classic: Transmute: Arcanite 47 h (spell 17187), Mooncloth 95 h (18560), Salt Shaker
  71 h (19566), the essence transmutes 23 h; Iron to Gold and Mithril to Truesilver dropped to 1 h. New: Transmute:
  Legionite (47 h) and the Legacy perk Dedicated Study (23 h). `crafting.COOLDOWN_HOURS` uses these; the client
  values are re-read each build (`static/client/cooldowns.json`, `wago.check_cooldowns`).
- On Nov 12 (US, estimated at medians after the cut) Arcanite was the best per day (about 12.6g), then the Salt
  Shaker selling the salt (about 9.6g; the salt was worth more than a Cured Rugged Hide), Water to Air, Mooncloth
  (about 4g). Our own Horde Normal scan had Mooncloth at 24g on Nov 16 and 57g on Nov 27, so these move fast.

## The price of gold (seller index, scarcity signal only)
- About $7.98 per gold on day one, $1.25 by week two (-84%). SoD and Anniversary fell about 95% over the same two
  weeks: gold is staying scarce longer in Forever (MmoGah order data). Not advice; we never buy gold.

## Week 1 (AH Ledger medians, Nov 7)
- 38 commodities across 8 US markets; mid-level goods already falling fast (Mageweave -64% from its launch-week
  median); RP markets ~1.63x and RP-PvP ~1.88x Normal prices; PvP ~1.00x (timesaver.gg).

## Weeks 1-3 on Horde Normal (our Auctionator backfill, owner's scans)
Prices are Auctionator's daily lowest listing (midpoint of the day's low and high minimum). Full table:
`research/history/analogs.yaml`; reproduce with `research/history/scripts/` (set WOWGOLD_DATA to the data branch).

Nov 6-8 versus Nov 25-27, selected commodities:

| Item | Nov 6-8 | Nov 25-27 | Change |
|---|---|---|---|
| Peacebloom | 26c | 77c | x3.0 |
| Briarthorn | 1s 3c | 2s 70c | x2.6 |
| Wool Cloth | 95c | 1s 87c | x2.0 |
| Copper Bar | 94c | 1s 49c | +59% |
| Light Leather | 23c | 42c | +83% |
| Greater Magic Essence | 2s 62c | 4s 12c | +57% |
| Thick Leather | 5s 29c | 6s 37c | +20% |
| Silk Cloth | 1s 94c | 1s 98c | flat |
| Mageweave Cloth | 7s 39c | 4s 58c | -38% |
| Iron Ore | 4s 75c | 2s 88c | -39% |
| Goldthorn | 9s 58c | 4s 45c | -54% |
| Vision Dust | 9s 50c | 8s 20c | -14% |
| Healing Potion | 2s 17c | 80c | -63% |
| Greater Healing Potion | 6s 45c | 2s 99c | -54% |
| Mageweave Bag | 1g 74s | 63s 64c | -64% |

Median weekly change by group, Nov 14-16 versus Nov 24-27 (2,533 liquid items, at least 20 listed):

| Group | Items | Median change per week | Middle half | Listed supply per week |
|---|---|---|---|---|
| farm_herb, item level <35 | 14 | +20% | +12% to +34% | -8% |
| farm_fish, item level <35 | 50 | +12% | +3% to +28% | -21% |
| farm_cloth, item level <35 | 9 | +10% | 0% to +16% | +5% |
| farm_ore, item level <35 | 19 | +6% | +4% to +20% | -31% |
| farm_leather, item level <35 | 22 | +2% | -4% to +11% | -7% |
| farm_herb, item level 35-49 | 9 | +14% | +9% to +32% | +8% |
| farm_ore, item level 35-49 | 13 | +4% | +1% to +10% | +8% |
| farm_leather, item level 35-49 | 9 | 0% | -11% to +10% | +1% |
| farm_ore, item level 50+ | 15 | +5% | -21% to +11% | +42% |
| farm_leather, item level 50+ | 16 | -9% | -29% to +4% | +96% |
| farm_elemental, item level 50+ | 8 | +1% | -9% to +13% | +53% |
| enchanting_mat | 27 | +9% | -9% to +18% | +19% |
| recipe | 160 | +7% | -5% to +35% | -3% |
| raid_consumable | 62 | -8% | -36% to +7% | +51% |
| resist_fire | 14 | -1% | -34% to +7% | +28% |
| potion | 38 | 0% | -13% to +22% | +3% |
| elixir | 37 | +1% | -19% to +24% | -3% |
| food | 133 | -4% | -22% to +6% | +19% |
| endgame_crafting | 101 | +2% | -7% to +13% | +25% |
| gear | 993 | +1% | -1% to +10% | +43% |
| new in Forever (ids 200000+) | 457 | 0% | -23% to +23% | +19% |

Whole market: the median item was flat (+0.6% a week) but value-weighted prices fell about 10% a week: the
expensive endgame goods are getting cheaper as supply arrives, while starter goods get dearer.

Caveats: one house, three weeks, the owner's scan coverage varies by day (partial days are skipped by the
window medians), and Auctionator's minimum sits a little below the cheapest-15% "market" price the API collector
will use.

## Black Lotus and Arcane Crystal now
- Black Lotus ~7.2g (down about 40% in a week) and Arcane Crystal ~15g on Nov 27, against a 50g Black Market
  ceiling. In past launches Black Lotus tripled within five months; here the ceiling bounds that at ~7x.

## Checked 2026-11-29 (weekly research session)
- **No hotfix after Nov 25.** The newest section of Blizzard's living hotfix article (read through Wowhead's blue
  tracker copy; Blizzard's own page returned no body) is Nov 25; a Nov 27 news roundup (space4games) cites Nov
  19-25 only; Blizzard Watch called the Nov 24 maintenance week quiet.
  (https://www.wowhead.com/forever/blue-tracker/news/eu/wow-forever-hotfixes-november-25-2026-world-of-warcraft-blizzard-news-24315281;
  https://space4games.com/en/games-en/wow-forever-news-2026-11-27/)
- Nov 25 lines not recorded above: Paladins and Warlocks now get Journeyman Riding from their class mount quests
  (those who already finished them can claim it from their class trainers), so those two classes skip the 1,000g
  riding cost at 60; the Revelation weapon enchant procs once per wave instead of once per target; the Legacy perk
  Reinforce cuts durability loss by 8-40% (smaller repair bills). Nov 23: Pattern: Centaur Hoofwarmers can be
  learned again; The Mortar: Reloaded is learnable after Goblin Mortar. (Same Wowhead copy.)
- Rogue poisons and Blinding Powder bind on pickup (Nov 25, temporary): on our scans 12-16 poison items were listed
  each day through Nov 23 and one from Nov 24 on.
- Lockboxes: peeking at their contents has been switched off since Nov 22 while an exploit fix is worked on, and
  Blizzard promised a post later (space4games citing Blizzard; ties in with the Nov 22 lockbox post above).
- Raids (Dec 9): still no hour announced; raid lockouts are planned to reset weekly; no resistance is named for
  Barrow Deeps or Hyjal Summit, only fire for Onyxia; Barrow Deeps has entrances in Mount Hyjal, Winterspring and
  Blackmaw Hold (https://www.gfinityesports.com/article/getting-a-wow-forever-character-ready-for-the-december-9-raids,
  Nov 18; https://www.warcrafttavern.com/forever/guides/raids/).
- Hardcore: still only "winter 2026/2027" on the roadmap (https://warcraft.wiki.gg/wiki/WoW_Forever); Legacy
  rewards are kept separate on Hardcore, and a dead Hardcore character can move to another ruleset (PvP named)
  (https://www.warcrafttavern.com/forever/news/legacy-rewards-will-be-separate-on-the-wow-forever-hardcore-ruleset/,
  Sep 21). Winter Veil: no Blizzard announcement found; the client calendar stays the source.
- Gold buying (older posts, first recorded here): on Oct 1 Blizzard said it keeps closing accounts that bot for gold
  or buy it and announced a warning in the trade window for gold from strangers
  (https://us.forums.blizzard.com/en/wow/t/2368705/1); from Oct 14 "Temporary Economy Holds" limit trade, mail,
  guild bank and auction house use on accounts suspected of selling or receiving such gold until a review clears
  them (https://www.warcrafttavern.com/forever/news/blizzard-intensifies-their-battle-against-gold-buying-in-wow-forever/).
  Icy Veins later reported nearly 4,000 accounts banned for it in a month, and some players flagged by mistake
  (gold moved between their own characters, a group pooling gold) restored after review
  (https://www.icy-veins.com/wow-forever/news/wow-forevers-rmt-ban-system-is-catching-innocent-players/). No ban wave
  on gatherers or bots has been reported since launch.
- Linked auction houses: on the official podcast in late October a senior designer said that if a ruleset grows too
  empty, its auction house could be linked with another's (RP and RP-PvP were the example); a fallback with no plan,
  date or threshold (https://www.playnews.gg/en/news/wow-forever-blizzard-changes-everything-and-plans-to-link-auction-houses-if-a-ruleset-dries-up,
  Oct 30). A link would close the price gaps between rulesets (patterns.md #10).
- Black Market at launch (added Dec 14, 2026, news sweep): Rivendare's Deathcharger "has already been removed from
  the offerings"; the auction side focuses on selected dungeon drops and set pieces with few mounts and pets, and rare
  resources such as Black Lotus are capped by a fixed-price vendor instead (Zierhut and Greenfield to MrGM, recapped by
  Wowhead; https://guided.news/en/news/wow-forever-black-market-dungeon-set-pieces-deathcharger/, Nov 7). The 3,000g
  mount bid below is the beta's.
- Black Market (beta, Sep 23): one-day bid auctions; starting bids of 100g for pets and TCG items, 400g for Tier 0
  pieces, 3,000g for rare mounts (https://www.icy-veins.com/wow-forever/news/wow-forever-just-landed-one-of-retails-more-controversial-systems/).
  A Nov 22 outside analysis gives 45g, not 50g, for Black Lotus and Arcane Crystal at Mister Graphed
  (https://www.wowauctions.net/blog/blackmaw-hold-exploit-economy): unconfirmed (a reputation discount would
  explain it); the cap stays 50g until a primary source says otherwise. Black Lotus is about 7-8g anyway.
- Outside snapshots from fan sites that read Blizzard's API (read once, nothing imported): wowfah.com, 03:00 UTC Nov
  29, 36 houses: Arcanite Bar moved the most gold in a day (about 5,960 sold, about 219,000g); the Blackwater
  houses take 1-6% of a ruleset's trade at a median price about 50% above the faction houses in the Americas
  (https://wowfah.com/reports/state-of-the-auction-house).

## November's events measured (2026-11-29, Horde Normal, house 114)
From the owner's Auctionator scans (rescaled to the API where days overlap) and the API's first days; script
`research/history/scripts/november_events.py`, numbers in analogs.yaml `forever.event_studies_2026_11`.
- **Darkmoon Faire, Nov 9-16:** the four drop turn-ins priced the day before it opened rose a median 71% by day 3
  (Torn Bear Pelt 3.9x, Vibrant Plume 2.1x, Small Furry Paw 1.4x, Soft Bushy Tail 1.2x) and were back at their
  merchant price by the last day; six crafted turn-ins fell a median 12% (still shedding their launch premium:
  Barbaric Harness 53s to 30s). The accepted turn-in profile (+73% on day 2) fits the drops.
- **Blackmaw Hold faucet, Nov 14-17:** no inflation. Against Nov 11-13, level-50+ trade goods were 19% lower on the
  farm weekend (low-level materials +1%) and 31% lower a week on, with their listed supply tripled; level-45+
  consumables -30% then -35%. Motes of Unstable Magic sank from 14s to 8s 65c by Nov 19, then left the house
  (soulbound). An outside study of US and EU PvP houses saw the same direction (-18% for level-60 materials).
- **1-copper deposit, Nov 17:** the number of different items listed under 1s went from about 310 a scan (Nov 13-19)
  to 440 on Nov 20 and about 505 from Nov 22, three to five days after the change; cheap goods already on the
  market did not get cheaper (dearer commodities fell instead, the leveling wave).
- **Dungeon cap, Nov 20:** no measurable effect within a week on enchanting materials (-5% against level 35+ herbs
  and ore, interval -8% to +9%), cloth (+1%) or BoE green and blue gear (-4%); their supply kept rising like the
  control's. Essences and shards rose (Greater Eternal Essence +51%, Large Brilliant Shard +19% by Nov 27-28) while
  dusts and Runecloth fell (Illusion Dust -24%, Runecloth -34%).
- **The Dec 9 raid run-up so far:** by the lowest listing, raid consumables were 2% above their Nov 22-25 level
  against commodities with no raid tag (the prior expects +6% by now, +35% at the Dec 8 peak), healer and caster
  consumables +12-13%, fire resistance goods -3% (a wide interval). Most of it came in one day: the same night hours
  on Nov 28 and Nov 29 show raid consumables +11% and herbs +14%. On plan within the noise; no change proposed.

## The Dec 9 raid unlock through its first raid week (2026-12-16, seven Normal houses)
Read in market days to Dec 15 (`research/studies/2026-12-16-raid-unlock-week.md`; the hourly reading to day 4 is
`2026-12-14-raid-unlock-event.md`). Against trade goods with no raid tag, base Nov 28-30:
- **Raid consumables** +22% by Dec 8, +40% on the unlock day, +15% at the week's end (Dec 13-15); healer goods +32%,
  +65%, +23%. The priors set on Dec 14 (lead 10, peak 0, decay 3, persist about 0.5) fit them.
- **Fire resistance kept +9%** (+15% over the week), not the 0 the Dec 14 reading suggested: day 3 was the hotfix's
  low day, and Onyxia's weekly kills keep buying. Frost, nature, shadow and arcane protection kept +39% to +149%.
- **Supply rose with the price**: listings of raid goods +50% to +100% by Dec 8, and still there a week later.
- **The Dec 11 hotfix**: its herbs were back within four days (-3%); its products (-24%) and Dark Rune and Death
  Lotus (-47%) kept their step.
- **Pre-raid BoE gear** -30% by the week's end; herbs +25%; enchanting materials +11%; elementals -4%.
- A Holy priest's weekly kit on house 114 went 18g (Nov 28), 36g (Dec 8), 43g (Dec 9), 23g (Dec 12), then 27-28g.
- Paper event cards aimed at the unlock: 38 of 50 filled cards hit (median +52%), but 24 of the hits came within two
  days of the fill, bounces off low listings rather than the run-up. E1 (does a rise already made count against the
  lift?) scored undecided.

## 2026-12-17 (patch watch): the Dec 16 raid nerfs, with numbers
Blizzard's Dec 16 hotfixes (forum 2403040/27, posted 01:45 UTC Dec 17): Barrow Deeps and Hyjal Summit trash -15%
health and -10% melee again; every boss 10-60% less health (The Wild King -60%, Ravus and Darlissa and the Time-Lost
Battalion -40%) and 10-40% less melee, most abilities 20-60% softer; Onyxia -33% health (guards and whelps -30%), the
first Onyxia line; Umbrinoth not named. Hyjal Berries now drop from Hyjal bears and Deadwood Furbolgs. No profession,
consumable or herb line.

## 2026-12-18 (patch watch): the Dec 17 hotfixes double the herbs
Blizzard's Dec 17 hotfixes (forum 2403040/28, posted 01:04 UTC Dec 18), "to decrease the prices and increase the
availability" of raid consumables: herb nodes give 100% more herbs on average (not scarce or zone herbs); the
high-level herbs have a 1-3% chance of a bonus Black Lotus; mobs drop mana potions twice as often and food less
often. Eight Forever food recipes (Prehistoric Pulled Raptor, Soaring Pamplona among them) sell for 5 silver and no
longer bind on pickup; Formula: Enchant Bracer - Agility no longer binds on pickup; The Wild King's Dec 16 cut was
40%, not 60% (a typo); Venomhide Ravasaur no longer needs Raptor Riding. House 114 broke at the 01:32 UTC snapshot:
raid herbs -40 to -60%, Black Lotus about 19g to 10-11g, Major Mana Potion -30 to -39%, Flask of Distilled Wisdom
37g to 24g by the morning.

## 2026-12-19 (patch watch): a quieter pace promised
Blizzard's Dec 18 hotfixes (forum 2403040/29, posted 01:17 UTC Dec 19): Sonya Darkhallow fixes in Barrow Deeps (no
stuck combat in the Seat of the Raven; the Cache of the Wardens spawns unlocked for everyone); Maraudon's Shadowshard
Fragments drop for every group member; Camping buffs fall to 0 under a similar buff and come back when it ends instead
of being lost; paladins and warlocks missing Apprentice Riding after their level 40 quest get it free. No tuning, no
consumable, profession or priest line. Kaivax's "A Letter From the WoW Forever Team" (2455660/1, 01:26 UTC Dec 19):
the size and frequency of the past month's changes is not meant to be the norm; content and systems plans "in the
new year". Read as a signal that the raid and consumable tuning of Dec 10-17 is the base to plan on.

## 2026-12-20 (weekly research): Hardcore dated
Blizzard's news post "The World of Warcraft: Forever Hardcore Ruleset Goes Live February 4" (news.blizzard.com
24319210, mid-December; repeated in the WoW Weekly of Dec 18, 24319213): Hardcore opens Thu Feb 4, 2027 at 3:00 pm
PST (23:00 UTC, market day Feb 4). A dead Hardcore character can move to any other ruleset through a transfer service
(PvP named; faction and ruleset balance limits), and cannot go back. Self-Found characters (chosen at creation, can be
turned off at an Apprentice Watcher, not back on) cannot mail, trade or use the auction house. Legacy points from
other rulesets do not carry into Hardcore; 12 Hardcore-only points at launch. The test realm 1.60.2 has run Hardcore
since Dec 15. The same WoW Weekly confirms Winter Veil Dec 15 to Jan 2 with presents under the tree on Dec 25. No
Forever hotfix entry after Dec 18 was found (the forum thread's newest heading on Dec 20 was Dec 18). Blizzard said
on Dec 16 (Kaivax; PC Gamer's report) that its thinking on consumable supply comes on the WoW Forever podcast in
January: no date.

## 2026-12-27 (weekly research): the Dec 22 Rapidity hotfix, and nothing new from Blizzard
Around the Dec 22 weekly reset Arcanum of Rapidity (the Dire Maul libram enchant for head or legs) changed from attack
speed +1% to haste +1%, which in Forever also counts for spells: the Forever tooltip of spell 22840 reads "1% haste"
(read Dec 27). There is no Blizzard note: the running hotfix article still ends at Dec 18 (read Dec 27), and the news
comes from Wowhead's Forever news (about Dec 23) and fan sites. A fan site's list for Dec 22-23 (wowhandbook.com,
unchecked) adds that Shadow Oil, Frost Oil, Dragonbreath Chili, the Arcane Infused Gem and several item and set procs
lost their spell-power scaling, plus dungeon mob changes in Shaper's Terrace and a Sonya Darkhallow damage cut. On
house 114 the Libram of Rapidity went from about 40s to 7-8.5g in a day and settled at 3-4g (analogs.yaml,
libram_of_rapidity_2026_12_22). The news catch-up of the same day (research/news/2026-12-27-forever-catchup.md, PR
209) covers Winter Veil, the drink mana buff (datamined Dec 22), the 1.60.2 test build and the battleground queues;
not repeated here. Players report crowded level-55-60 zones (Searing Gorge, Felwood, the Blasted Lands, Winterspring;
Half-Baked Warcraft, Dec 26; no Blizzard reply): more players reaching 60, a demand signal for the raid goods, not
measured.

## 2026-12-27 (weekly research): what the Dec 17 herb hotfix did, nine days on (house 114)
Herbs the hotfix named -43% against the control on day 1 and -57% by Dec 25-27; the other non-scarce herbs -64%;
Black Lotus (bonus from raid herbs) -61% with listings nearly tripled; potions and flasks -23% on day 1 and -44% by day
9; mana potions (drop twice as often) -58%. The scarce materials it excluded did not move. No recovery after nine days:
Forever's yield change is a level shift, not the Classic spike-and-half-recovery (analogs.yaml events_2026_12_16_to_18;
finding R20261227-1951-18 proposes its own event type). The Dec 16 raid nerfs: raid goods -2% to -4% over 31 hours.
