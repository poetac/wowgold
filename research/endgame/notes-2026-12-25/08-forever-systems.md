# 08 Forever-only systems: audit closed where research can close it (Dec 25, 2026)

Grades: measured (his sync), T (game data: simulator database, client code, tooltip), A (Blizzard), B (Forever guide),
C (one site or wiki), unknown. SIM = /tmp/src/wowsims-forever, UI = /tmp/src/wow-ui-source, INV = /tmp/datastore/ledger/inventory.json.
Browser note: the tab cap was full for the first 20 minutes; Icy Veins bot-checked and was skipped; one WebFetch used.

## Answers
| Question | Answer | Grade | Source |
|---|---|---|---|
| What "gains power by biome" means | The game files tag each zone with terrain "areas" (ten kinds) and each such item with an area. Two forms: a base effect that is doubled or tripled in the area, or an effect that exists only there. A zone can hold several areas. A sub-zone counts as its own areas and its parent zone's | T, B | SIM proto/common.proto `AreaType`, db.json `zones[].areaTypes`, `items[].areaStats`; SIM docs/evidence/EV-0315; Wowhead Biomes guide (Dec 3) |
| Areas of the raids | Hyjal Summit: Forest and Grassland, Mountainous (its Undergrove sub-zone adds Swamp, Haunted, Cavernous). The Barrow Deeps: Haunted, Cavernous. Onyxia's Lair: Cavernous, Volcanic | T | SIM db.json zones 16597, 16805, 16871, 2159 |
| Areas of 55-60 dungeons | BRD, LBRS and UBRS: Cavernous, Volcanic, Stronghold. Blackmaw Hold: Forest, Mountainous, Cavernous, Stronghold. Dire Maul: Forest, Haunted, Stronghold. Stratholme: Wasteland, Haunted, Stronghold. Scholomance: Haunted, Stronghold. Shaper's Terrace: Forest, Swamp. Sunken Temple: Swamp, Haunted, Stronghold | T, B agrees | SIM db.json; Wowhead Biomes guide |
| Areas of battlegrounds | Warsong Gulch: Forest, Stronghold. Arathi Basin: Forest, Mountainous. Alterac Valley: Forest, Mountainous, Snowy. Darkspear Islands: Forest | T, B agrees | same |
| Second Wind (11819) in Hyjal Summit | Yes, doubled: 126 mana a second for 10 s (1,260 mana), 15 min cooldown. Also doubled in Blackmaw Hold, Arathi Basin and Alterac Valley. Not in The Barrow Deeps or Onyxia | T | SIM tooltip spell 15604, item 11819 `areaTypes [2]` |
| Royal Seal of Eldre'Thalas (18469) | +16 Spirit only in Cavernous areas: on in The Barrow Deeps, Onyxia's Lair, BRD, LBRS, UBRS, Blackmaw Hold; off in Hyjal Summit except the Undergrove boss | T | SIM item 18469 `areaStats` areaType 8 |
| His gear against the list | Both trinkets he wears are Forest and Grassland items. Jewel of the Guard Captain: 8 healing everywhere, 24 in Forest. Rune of the Guard Captain: attack power and 7 hit, nothing for healing. Nothing else he wears or holds is an area item. Theka's Last Breath (6 mp5, use effect) is in his bank | measured + T | INV gear slots 13, 14, bank 274641; SIM items 270225, 19120 |
| Healer area items not in our notes | Darkspear Voodoo Seal (272061, level 48): 10 Sta, 5 mp5, and 10 more mp5 in Forest and Grassland, so 15 mp5 in Hyjal Summit and all four battlegrounds. Wisdom of Ursol (279892, cloak, quest The Twin Bears in Blackmaw Hold): 14 healing, 10 Int, +4 mp5 in Forest. Briarwood Reed: 15/15, doubled in Swamp only (no raid). Loop of Lingering Echoes, Phantomspeaker Mask, Fang of the Forlorn, Snowrunners are raid drops for other roles or armor | T | SIM db.json items; tooltip spells 1318124, 1318125 |
| Does the simulator model biomes | Yes, fully: every zone, 80 items, and the default encounter is Hyjal Summit | T | SIM ui/sim/raid/encounter.ts line 247 |
| What a priest can train at a weapon master | Daggers, One-Handed Maces, Staves; Wands are known from the start. 10 silver each. Staves: Orgrimmar (Sayoc or Hanashi) or Thunder Bluff. Maces: Thunder Bluff (Ansekhwa). Daggers: Orgrimmar or Undercity. Use: only if a mace or staff drops that he cannot equip | B (1 guide) | warcrafttavern.com/forever/guides/weapon-trainers |
| Riding | Nothing new: 100g at 40 and 1,000g at 60, 10% off at Honored with his own city, the first mount of each tier is free | B (Tavern, wiki agree) | warcrafttavern.com/forever/guides/riding |
| Rulesets | Nothing for him. Legacy points and Collections are shared across Normal, PvP and RP; Hardcore only gives, never receives | B | warcrafttavern.com/forever/guides/rulesets |
| Per-dungeon quest pages | Tavern has a "-quests" page for every dungeon: for his route sunken-temple-quests, blackrock-depths-quests, blackmaw-hold-quests, lower- and upper-blackrock-spire-quests, dire-maul-east/west/north-quests, scholomance-quests, stratholme-living/undead-quests, shapers-terrace-quests | B | Tavern guide index (copy of Dec 24) |
| Authenticator, 4 backpack slots | True. The backpack has 16 slots plus 4 locked until an Authenticator is attached. Wowhead's bag guide says "20-slot Backpack" without mentioning the lock. The client code that adds 4 slots for a secured account is loaded in Forever. The same check gates writing a group description in the group finder | T + B | UI Blizzard_UIPanels_Game/Mainline/ContainerFrame.lua lines 129, 1031; Blizzard_GroupFinder_VanillaStyle/Blizzard_LFGVanilla_Listing.lua line 887; Tavern inventory guide |
| Dust to Motes | An Enchanting spell: 1 Strange Dust becomes 3 Motes of Magic, used by the lowest enchants and the starter wand. No use at 225 | T, B | SIM spell 1245320; Wowhead Enchanting overview (Nov 26) |
| Motes of Unstable Magic, Elemental Attractor | Different thing. The quest Unstable Magic (Nuara Tremorhoof, Skywatcher Plateau, north-west Mulgore, 33.4, 22.6) needs **level 48, not 60**. It gives the Attractor; using it gives Magical Awareness for 2 hours (30 s cooldown) and only then do "certain spellcasters and powerful enemies" drop motes. 10 motes: 500 Earthen Ring reputation. Then More Unstable Magic: 5 motes for 150 reputation and 65 silver, until Honored. Motes bind on pickup, vendor for 2 silver | T (tooltip), A (soulbound, Nov 19), B (ConquestCapped Dec 12; agrees with note 09's Icy Veins) | SIM spell 1297774; conquestcapped.com/guides/wow-forever/wow-forever-earthen-ring-reputation |
| Where motes drop | ConquestCapped, from Wowhead loot data: casters and elites of level 50 and up; Atal'ai Deathwalker in Sunken Temple about 25%, Blackmaw elites outside Blackmaw Hold 22-27%, Stratholme casters 23-26%, Anvilrage Overseer 10-13%, bosses 5-10%. The wiki says "level 55+ mobs". The guide is better supported | B vs C | same; warcraft.wiki.gg Mote of Unstable Magic |
| What it rewards him | He is Neutral 1,650/3,000. Unstable Magic plus six repeats is 1,400 reputation: Friendly for 40 motes and 3.9g back. Friendly sells eight Cloudy recipes at 10.5g each (level 30 gear, skill 175). Nothing sells above Friendly | measured + B | INV reps 2787; ConquestCapped |
| Arcane Salvager, the number | No source gives one. The buff reads "chance of bonus disenchanting output is increased". Tavern's guide says "seems to affect Disenchant in some way". Costs 83 silver on his house (Dec 24) | T for the wording, number unknown | SIM spell 1283701; /tmp/datastore/daily/114/2026-12.csv item 279985 |
| Fishing Rack: uncommon fish | They are the Bloated fish (Bloated Mithril Head Trout, Bloated Glossy Mightfish and so on), which open into loot. Blizzard, Nov 16: "Bloated Fish caught from the Fishing Rack effect have had their drop chance increased". The rack also gives lures to everyone. 9-13 silver on his house | A + measured price | Blizzard hotfixes page 24315281 (Nov 16); daily csv item 279965 |
| Fishing Hut: rare fish | Which fish and their value: no source found. Hut costs 66-73 silver on his house; crafting needs Seasonal Fish Steaks (1.3 silver) | unknown | wiki Fishing Hut; daily csv items 279966, 273295 |
| Chef's Knife | Tool, Fishing 275: "Use on unique fish to prepare them in a special way" (3 s cast). Which fish and what comes out: no source | T for the tooltip, rest unknown | SIM item 273636, spell 1292332 |
| Fishing tournament | Sundays 2 to 4 pm realm time, Stranglethorn coast, Tastyfish pools only. The first 50 to hand in win: Arcanite Fishing Pole (+35) and an Extravagant Extravaganza Coin, traded to Jang in Booty Bay for one of: Hook of the Master Angler, Surfer Shoes (water walking 5 min), Master Angler's hat, Empty Fish Bucket, Bitter Baitling pet. Blizzard raised the winner count on Nov 13 | A (more winners), C (50, times), T (items) | Blizzard hotfixes Nov 13; wiki Extravagant Extravaganza Coin; SIM items 19979, 276272-276275 |
| Next Darkmoon Faire | Monday Jan 4 to Sunday Jan 10, 2027, **Elwynn Forest** (south of Goldshire, 41.3, 70.0). Then Feb 8-14 in Mulgore | B (Wowhead schedule; Tavern's rule gives the same dates) | wowhead.com/forever/guide/darkmoon-faire-event-overview-guide (Dec 9) |
| Deck turn-in | Exists since Dec 9: "Darkmoon Faire Decks are now operational" (Blizzard). Tavern's "can't be turned in yet" is out of date | A | Blizzard hotfixes page, Dec 9 |
| Blue Dragon cost | Beasts Deck on his house, Dec 24: lowest 109g, average 139g; the eight cards at their lowest add to 57g. Trinket: 3% chance on a spell cast for +150 Spirit for 15 s | measured, T | daily csv items 19228, 19227, 19230-19236; SIM item 19288 |
| Tickets worth having | Only the 14-slot Darkmoon Storage Box (50 tickets). Tailoring items are not accepted. At 40+: 10 Evil Bat Eyes (Eastern Plaguelands bats) or 10 Glowing Scorpid Blood (Blasted Lands, Burning Steppes) pay 20 tickets and 250 reputation. Three hand-ins buy the box | B | Tavern darkmoon-faire |
| Sayge | +10% of one stat for 2 hours, 4 hour wait, lost on death. World buffs fall off on entering a raid (Blizzard, Nov 23) | A + B | Blizzard hotfixes Nov 23; Tavern |
| Legacy reset cost | 10g the first time, 20g the second, at the class trainer (Wowhead guide with a screenshot, Dec 18). Third step not stated | B | wowhead.com/forever/guide/legacy-system-overview-rewards |
| Spelunker and outgrown dungeons | Each of the three points needs every dungeon in its list (final boss). His Novice Spelunker is 4 of 6: only Wailing Caverns and The Deadmines are missing. He entered The Deadmines twice on Dec 24 with no kill XP and no completion. Whether a kill in a grey dungeon counts: no source; achievement criteria name only the boss | measured, rule unknown | INV ach 62031, 62033; ledger/runs/2026-12.jsonl |
| Cozy Sleeping Bag: kills only? | "Experience gains increased" with no restriction in the tooltip; the wiki says "applies to quests and mob kills" | T + C | SIM spell 429959; wiki Cozy Sleeping Bag |
| Slumber Sand on level 53 mobs | Casts Sleep Rank 1 (20 s, breaks on damage, 1.5 s cast). The tooltip names no level limit and no Forever page mentions the item | unknown | SIM item 3434, spell 700 |
| Camp buffs through a raid door, in battlegrounds | No source. Known: sit 1 minute, buff "Camp Benefits" lasts 1 hour (Permanence +50/100%); since Dec 18 a camp buff is no longer lost when a similar buff lands; the simulator offers camp buffs as raid buffs that do not stack with the matching class buff | A (Dec 18), T (sim), rest unknown | Blizzard hotfixes Dec 18; SIM docs/spell_data/buffs-and-debuffs.md line 446 |
| Library books | 40 book items exist in game data; Tavern locates 38. Hand in one at a time to Owen Thadd (Undercity, 74, 33). Rewards: 10 Scholarly Pendant or Erudite's Amulet; 20 Philanthropist's Ring (5 Int, 10 healing); 25 Crest of Elucidation (shield) or Researcher's Night Light; 35 at level 50 Museum Keeper's Chain (10 Sta, 10 Int, 11 healing). His three higher reward quests (79536, 82208, 84394) are not done. Five books sit in his bank | T, B, measured | SIM tooltips (flavor "library's collection"), db.json; Tavern library-books; INV |

## What this does for his priest (and mage)
1. **Trinkets by raid.** Hyjal Summit is Forest and Mountainous: Second Wind is doubled there and his Jewel reads 24. The Barrow
   Deeps and Onyxia are Cavernous: Royal Seal's 16 Spirit is on there. So the pair changes with the raid, as note 15 said.
2. **Darkspear Voodoo Seal is 15 mp5 in Hyjal Summit and in every battleground**, more than any pre-raid trinket in our lists
   in those places. It needs Darkspear Raiders reputation (Friendly by the game data, Honored in note 18; read the vendor).
3. **For healing dungeons now**, the Rune of the Guard Captain gives him nothing. Theka's Last Breath is in his bank (free).
4. **Use the Elemental Attractor before every dungeon from now on** (2 hours, free). 40 motes make him Friendly with the
   Earthen Ring and pay 3.9g; each 5 after that pay 65 silver until Honored. Sunken Temple, Blackmaw Hold and Stratholme
   trash drop them about one kill in four. Do not farm for it; the recipes are level 30 gear.
5. **Darkmoon Faire Jan 4-10 is in Elwynn Forest**, a long walk for Horde. The Blue Dragon deck costs 109g or more; he has 6g.
   Wait for Feb 8-14 in Mulgore unless a deck is given to him. Sayge's buff does nothing in raids.
6. **Library**: 15 more books give the 20-book ring. On his route and not yet held: two at Blackrock Mountain (Burning
   Steppes 31, 30), Sunken Temple entrance area (Swamp of Sorrows 70, 51), Caer Darrow and Felstone Field (Western
   Plaguelands), Light's Hope, Stratholme gate and Blackwood Lake (Eastern Plaguelands), Blasted Lands 55.3, 32.2, Lost Rigger
   Cove (Tanaris), Shadra'Alor (Hinterlands). Two minutes each near Undercity: Brill, The Sepulcher, Ambermill.
7. **Fishing camp objects**: a Fishing Rack costs about 10 silver and adds Bloated fish and free lures for an hour on a
   stroller walk. Measure the gain from his catch log before buying huts.
8. **Legacy**: one point is two old dungeons away (Wailing Caverns, The Deadmines) if grey kills count. A reset costs 10g.
9. **Mage**: every mage has the Comprehension skill (5 per level). One library book (the Orgrimmar mural, Valley of Spirits)
   teaches Research; Study in Undercity's Magic Quarter turns one Light Feather into 2 to 4 scrolls once an hour. The
   priest holds 50 Light Feathers. Unread scrolls the priest loots can be sold to mages.

## Replacement rows for docs/FOREVER-SYSTEMS.md (same columns)
| System | What it does for him | Status | Unchecked / next |
|---|---|---|---|
| Camping: campfire + one profession object per character per hour | He can place Fish Bowl (8% all stats), Enchanted Lute, Faction Banner (32 Spirit), First Aid Kit. They do not stack with the matching class buff, and since the Dec 18 hotfix they are no longer lost when that buff lands. Sit 1 minute, buff lasts 1 hour. Camp Tent needs Leatherworking | told Dec 25 | whether the buff survives a raid door or a battleground gate (his client); campfire life: Tavern 10 min, wiki 60 min |
| Camping, tier 2-3 objects | Arcane Salvager (83s): higher chance of bonus disenchant output, size unpublished. Fishing Rack (10s): Bloated fish and lures. Fishing Hut (70s): rare fish, unlisted. Toxin Study: potions and anti-venom. Tailoring: Spinning Wheel (140, makes "certain reagents") and Loom (300, a station "for recipes that require it"; blueprint from Baroness Anastari, Stratholme) | open | which Tailoring recipes need a Loom, before he pushes to 300; rare fish list |
| Cozy Sleeping Bag | In his bags. 3% to all experience (quests and kills) for 2 h, through death; counts as an inn | told | none |
| Legacy points and perks | 7 earned, 7 spent (Well Rested 5, Talented 2). Cap 16 spent per character, 65 exist. Reset 10g then 20g. Account rewards at 15, 25, 40, 55 points (toy, pet, tabard, mount). Novice Spelunker lacks only Wailing Caverns and The Deadmines | open | whether grey dungeon kills count |
| Library books | 40 books, 38 located; hands in singly at Owen Thadd. He holds 5 in the bank; the 20, 25 and 35 quests are not done | told Dec 25 | how many he has handed in (his quest log at Owen Thadd) |
| Biomes | Terrain areas per zone; his two trinkets are Forest items; raid and dungeon areas are known (this note). Voodoo Seal 15 mp5 in Forest | told (this note) | Darkspear Raiders rank for the seal |
| Bags and bank | as before; Authenticator slots confirmed (16 + 4) | told Dec 25 | does he have the Authenticator attached |
| Fishing | Rack gives Bloated fish; tournament Sundays 2-4 pm, first 50 win pole + coin; Chef's Knife prepares "unique fish" | open | rare fish, Chef's Knife recipes |
| Enchanting | Dust to Motes is for level 1 enchants only. Motes of Unstable Magic are the Earthen Ring's currency | told (this note) | none |
| Darkmoon Faire, Winter Veil | Jan 4-10 Elwynn Forest, Feb 8-14 Mulgore. Decks turn in since Dec 9; Beasts Deck 109g+. 14-slot box for 50 tickets | told (this note) | Winter Veil guide unread: what it gives his characters before it ends |
| Items in his bags with no advice | Elemental Attractor: level 48 quest, use it before dungeons, 40 motes to Friendly. Slumber Sand: Sleep Rank 1, untested | told | sand on a level 53 mob |

"Guides not yet read" becomes: Tavern council-of-thorns, pvp-vendors, feast-of-winter-veil, the per-dungeon quest pages;
Wowhead flight-points, completionist's guide, DIY heirlooms (skimmed), the secrets pages; all of Icy Veins (bot check).

## New rows (not in the file), ranked by value to him
| System | What it is (source) | For his characters | Do now? |
|---|---|---|---|
| Mage Comprehension, scrolls, Research, Study | Scrolls drop for all classes; mages decipher them; Study makes 2-4 an hour from a Light Feather in a library (Tavern mage-scrolls, wiki; B) | Mage: free buffs and imbues. Priest: sell unread scrolls, send the feathers | When the mage plays: Orgrimmar book, then Study |
| Group finder and Authenticator | Without a secured account the group description box is disabled (UI code; T) | He looks for dungeon groups every day | Check once |
| World buffs and Chronoboon Displacer | Warchief's Blessing and Rallying Cry reach all capitals since Dec 9; all world buffs drop at a raid door; the Displacer exists (Blizzard Dec 9, Nov 23; wiki) | Free stats for a dungeon run if he is in a city when a head is handed in | No action |
| Legacy reward track | Account rewards at 15/25/40/55 points (wiki; C) | 8 points to the first toy | No |
| Travel links | Zeppelins Orgrimmar, Undercity, Grom'gol; boat Gadgetzan to Powderfuse Port; Skywatcher Plateau to Valanaar; mail between his own characters is instant (wiki, Wowhead bags guide; C, B) | Feathers and cloth move to the mage at once | Use |
| Item suffixes reworked | 49 random suffixes, 17 new, 8 changed (Wowhead, Dec 8; B) | Green drops for a healer may carry new suffixes | Unchecked |
| "DIY heirlooms" | Level 1 white or grey gear with top enchants, tradeable to alts (Wowhead, Dec 8; B) | He is the enchanter; the mage stops at 35 | Only if cheap; unchecked |
| Stats changes | One crit stat; Spell Piercing can push resistance negative; spells miss raid bosses 16% (Tavern stats; B, unchecked against the priest reference) | Shadow gear choices | Check against README |
| Level 50 class quest | From the class trainer, ends in Sunken Temple, three rewards (Wowhead, Nov 21; B) | He carries Blood of Morphaz (measured) | In progress |
| Secrets and toys | Traveler's Symbols (BRD), Alcaz Operative Disguise, Night Watchman's Torch, Dawn Waker, Quel'Shalla, Scarlet Hearthstone, Scarlet Banner (cosmetic camp item) (Wowhead collections, wiki; B, C) | Cosmetic; Scarlet Hearthstone unchecked | No |
| PvP season and Field of Honor journey | Weeks 4, 7, 10 give Legacy points; client reads a season end; roadmap lists a season refresh in spring 2027 (Tavern, UI, wiki) | Three points from weekly PvP at 60 | At 60 |
| Explore Azeroth | One Legacy point; Wowhead has coordinates | Slow | No |
| Other reputations | Shen'dralar (Dire Maul library: class trinket, librams), Magram and Gelkis centaurs, Timbermaw (he is Hostile), Nightclaw Druids, Brotherhood of the Horse (Alliance) (Wowhead reputation index; B) | Only Shen'dralar matters (Royal Seal) | With Dire Maul |
| Client features | Ping system, Edit Mode, Discord and guild chat link, swing timer (Wowhead systems index; UI folder names) | Convenience | No |
| Pouch of Violet Dust | Launch toy; adds an hour to Camp Benefits; "will be removed in December 2026" (Blizzard Nov 9; wiki) | If he claimed it | Check toy box |
| Roadmap | Spring 2027: two raids, two dungeons, a legendary questline; summer: more (wiki from Blizzard's roadmap) | Planning only | No |

## Corrections
1. docs/FOREVER-SYSTEMS.md, Camping: "his Faction Banner and First Aid Kit are cancelled by his own Divine Spirit and
   Fortitude". Since Dec 18 they are not lost; they still do not stack.
2. Same file, Biomes: "nine biome types ... raid biomes not known yet; nothing matched to his gear". Ten terrain kinds, raid
   areas known, both his trinkets are area items.
3. Same file, Items: "the level 60 Earthen Ring quest Unstable Magic". It needs level 48.
4. Same file, Darkmoon: "where the Jan 4 Faire stands". Elwynn Forest.
5. Same file, Library: "5 were in his bags". They are in his bank (sync Dec 25).
6. research/priest/notes-2026-12-25-minmax/18-pvp.md line 180: "Darkspear Voodoo Seal ... 10 Sta, **5 mp5** ... Honored".
   Add 10 mp5 in Forest and Grassland. The simulator database (`repLevel 5`) and tooltip rank scale read Friendly; the
   same scale puts Darkspear Signet at Honored and the Spellblade at Revered, one step below that note's table.
7. research/priest/notes-2026-12-25-minmax/09-reputation-legacy.md line 244: "Legacy reset | 10g, class trainer | C".
   10g first, 20g second (Wowhead, B).
8. research/priest/notes-2026-12-25/05-healer-gear.md, Blue Dragon: add that decks turn in since Dec 9 and cost 109g+.

## Still unknown
- Arcane Salvager's bonus size, the rare fish and Chef's Knife products: a Wowhead item page for the hut's fish, or his log.
- Camp buffs in raids and battlegrounds; Slumber Sand at 53; grey kills for Spelunker; which recipes need a Loom.
- Third Legacy reset price. Darkspear Raiders rank for the seal and how the reputation is earned per game.
- Winter Veil's rewards for him (guide unread). Whether pet battles exist (the client loads the folder; no guide names it).

## In-game checks
1. Sit at a camp for a minute, walk into any dungeon, and say whether Camp Benefits is still on the buff bar.
2. Use a Slumber Sand on a level 53 mob and say whether it slept.
3. Open the bags: is there a padlocked row of 4 slots in the backpack?
4. Talk to Owen Thadd and say how many books the quest counts.
5. At Creeg Bothunk (Barrens), hover the Darkspear Voodoo Seal: which rank and price does it show?
6. Open the Legacy panel after the next kill of Edwin VanCleef or Mutanus and say whether Novice Spelunker moved.
7. Open the toy box and say whether Pouch of Violet Dust is there.

## Sources read
- SIM db.json, tooltips.json, tooltips_extra.json, proto/common.proto, EV-0315 (Dec 18), buffs-and-debuffs.md: T.
- UI Blizzard_LegacySystem, Blizzard_UIPanels_Game, Blizzard_GroupFinder_VanillaStyle, toc game types (build 1.60.1.71619): T.
- INV, ledger/runs, daily/114/2026-12.csv (sync Dec 25, prices Dec 24): measured.
- worldofwarcraft.blizzard.com/en-us/news/24315281 (hotfixes Nov 6 to Dec 18) and the news list (Dec 25): A.
- Warcraft Tavern: guide index, library-books, darkmoon-faire, weapon-trainers, riding, rulesets, inventory,
  cozy-sleeping-bag, camping, camping-objects-buffs, fishing, enchanting, legacy, scarlet-banner,
  nightclaw-druids-reputation, stats, experience, mage-scrolls (undated pages): B.
- Wowhead: guides index and seven sub-indexes, biomes-overview-guide (Dec 3), darkmoon-faire (Dec 9), legacy (Dec 18),
  bags-storage-bank (Nov 29), fishing (Dec 4), camping (Nov 26), enchanting (Nov 26), item suffixes, DIY heirlooms,
  Sunken Temple class quest, Brotherhood of the Horse, Shen'dralar (first paragraphs): B.
- conquestcapped.com Earthen Ring guide (Dec 12): B.
- warcraft.wiki.gg: World of Warcraft: Forever, Legacy System, Camping, Arcane Salvager, Fishing Hut, Fishing Rack, Forever
  fishing techniques, Mote of Unstable Magic, Extravagant Extravaganza Coin, Spinning Wheel, Loom, Cozy Sleeping Bag: C.
