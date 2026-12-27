# Forever systems: what each does for his characters

Why this file exists (owner, Dec 25, 2026: "the camping is a big part of the game and you managed not to know about
it?"): camping was in our notes from Nov 29 as auction goods (research/updates/20261129-2144.yaml), and the Dec 25
leveling notes listed its guide as not fetched, yet nobody told him what it does for his priest. The research was
organised around the house, so a new system was filed as items to price.

**The rule.** One row per system Forever added or changed. A session reads this before giving advice, and:
1. when a Forever-only system, item kind or rule turns up anywhere (a hotfix, a guide, his bags), it adds a row and
   answers "what does this do for HIS characters?", or writes "unchecked" and tells him so;
2. a guide left unread ("not fetched") is a row with status `unread`, and he is told the gap exists;
3. it scans his synced bags and bank (`ledger/inventory.json` on the data branch) for items no advice covers;
4. a row moves to `told` only with the date and the place he was told (a document, a PR, a thread).

Status: `told` (he has advice for his character) · `open` (advice given, something still unchecked) · `untold`
(known to us, never explained to him) · `unread` (a guide exists and nobody opened it) · `n/a` (no use to him now).
Sources are Forever-only: Blizzard's posts, Wowhead's Forever tooltips (`nether.wowhead.com/forever/tooltip/item/<id>`),
Forever guides (Warcraft Tavern's index at warcrafttavern.com/forever/guides/ lists a guide per system). First filled
Dec 25, 2026 from that index, Blizzard's "What's New and What Feels Familiar" (news 24315821), 48 tooltips and his
sync of Dec 25 07:35 UTC (priest 53: Tailoring 231, Enchanting 225, First Aid 210, Fishing 300, Cooking 289; mage 19:
Tailoring 126, Skinning 75).

Second pass, Dec 25 evening (owner: "fill ALL GAPS"): every "Unchecked / next" cell that reading could close was
closed, the unread guides were read, and the systems this file lacked were added. Working and sources:
`research/endgame/README.md` and `research/endgame/notes-2026-12-25/` (note 08 for this file). What is left in the
last column needs his client.

## Systems new in Forever
| System | What it does for him | Status | Unchecked / next |
|---|---|---|---|
| Camping: campfire + one profession object per character per hour | He can place Fish Bowl (8% all stats), Enchanted Lute, Faction Banner (32 Spirit), First Aid Kit. They do not stack with the matching class buff, and since the Dec 18 hotfix they are no longer lost when that buff lands. Sit 1 minute, the buff lasts 1 hour. Camp Tent needs Leatherworking 20 and Camp Chair Skinning 20 to place (tooltips); the tent only tops rested XP up to 5% of a level | told Dec 25 (camping thread) | whether the buff survives a raid door or a battleground gate (his client) |
| Camping, tier 2-3 objects | Trade ready-made and need only the skill. Arcane Salvager (Enchanting 140, about 83s): a higher chance of bonus disenchant output, size unpublished. Fishing Rack (about 10s): Bloated fish and free lures for an hour. Fishing Hut (300): rare fish, unlisted. Toxin Study (First Aid 140): potions and anti-venom. Tailoring: Spinning Wheel (140) and Loom (300, a station some recipes require; blueprint from Baroness Anastari, Stratholme) | open | which Tailoring recipes need a Loom, before he pushes to 300; the rare fish; the Salvager's size from his log |
| Cozy Sleeping Bag | In his bags. 3% to all experience, quests and kills (measured on 92 of 107 turn-ins), for 2 h, through death; lying on it counts as an inn | told Dec 17 and Dec 25 | none |
| Legacy points and perks | 7 earned, 7 spent (Well Rested 5, Talented 2). 16 spendable a character, 65 exist. Reset 10g, then 20g. Account rewards at 15, 25, 40, 55 points (one site). Novice Spelunker lacks only Wailing Caverns and The Deadmines | open | whether kills in an outgrown dungeon count |
| Library books | 40 books, 38 located (note 08 lists the ones on his route). Rewards at 10/20/25/35 at Owen Thadd, Undercity: Philanthropist's Ring at 20, Museum Keeper's Chain at 35 and level 50. He holds 5 in the bank | told Dec 25 | how many he has handed in (Owen Thadd's quest text) |
| Mage Comprehension, scrolls, Research, Study | Scrolls drop for every class and only mages read them. The Orgrimmar library book (Valley of Spirits) teaches Research; Study in Undercity's Magic Quarter turns one Light Feather into 2 to 4 scrolls once an hour. The priest holds 50 Light Feathers to mail the mage, and can sell scrolls he loots | told Dec 25 (this pass) | none |
| Trade factions, Waylaid Crates, Craftsman's Writs, Merchant's Favor | Gold plan and profession plans. He has 90 Favor (no cap) and sold his three crates on Dec 25, so "You're Hired!" needs three new ones; 87 Mageweave makes two Expert Textiles crates. Favor also buys Mageweave and Runecloth Reagent Bag patterns (60, Friendly; one site) | told | what an Artisan crate pays |
| Tarnished Undermine Reals | Cap 250 (tooltip). One a day from each boss on a list: Sunken Temple 6, Blackrock Depths 11, Blackmaw Hold 7, Dire Maul 5/5/3, Lower Spire 10, Upper Spire 6 (Method). Raid bosses pay none (players). Pix Xizzix's goods need 60: Drape of Recovery 75, Blessed Band of Light 75, Serenity Field 125, Penitent's Cinch 100 | open | whether a character below 60 loots them: his first Sunken Temple boss shows it |
| Weekly "In Demand" quest at 60 | Gold and a material stack, about 17g on average; no Reals or gear in the satchel (three sources against one) | told | none |
| Black Market (Mister Graphed's fixed prices, Gift of Galloping) | Price caps for the market; nothing for his priest before 60 | n/a | |
| Biomes: items gain power by the terrain of the area | Every zone and 80 items are tagged (the simulator's game data). Hyjal Summit is Forest and Mountainous; The Barrow Deeps Haunted and Cavernous; Onyxia's Lair Cavernous and Volcanic. Royal Seal of Eldre'Thalas (+16 Spirit, Cavernous) is on in The Barrow Deeps and Onyxia; Second Wind's mana is doubled in Hyjal Summit; Darkspear Voodoo Seal is 15 mp5 in Forest (Hyjal Summit, the battlegrounds). Both trinkets he wears are Forest items; the Rune of the Guard Captain gives a healer nothing and Theka's Last Breath (6 mp5) is in his bank | told Dec 25 (this pass) | the Voodoo Seal's rank and price at Creeg Bothunk |
| Rulesets, Hardcore (Feb 4, 2027), Self-Found | Market events only | n/a | |
| Skyborne race, new race/class pairs | none | n/a | |
| Collections, transmog, barbershop, gamepad, Cooldown Manager, Damage Meter, built-in mouseover casting, ping system, Edit Mode | Toys, pets and mounts take no bag space; mouseover macros are in the raid playbook | told Dec 25 | |
| Group Finder | Dungeon and raid groups list there (premade groups has a raid category: one report). Without the Authenticator the description box is disabled (client code) | told Dec 25 (this pass) | whether his account has the Authenticator |
| World buffs, Chronoboon Displacer | Warchief's Blessing and Rallying Cry reach every capital since Dec 9. Every world buff drops at a raid door (Blizzard, Nov 23; the tooltips say "No effect while in a raid instance"); they work in dungeons | told | none |
| Travel links | Zeppelins Orgrimmar, Undercity, Grom'gol; a boat Gadgetzan to Powderfuse Port; mail between his own characters is instant | told Dec 25 (this pass) | |
| Mount Hyjal | A questing zone from level 54 (160 quests, two flight paths; reached on foot once through Darkwhisper Gorge). Loren Ravenlock (tier tokens), Aisarra Nightmeadow (tier patterns), Barkskin Burrow and the Hyjal Summit door are there | told Dec 25 (this pass) | whether the route thread adds it at 56 to 60 |
| Item suffixes reworked | 49 random suffixes, 17 new (Wowhead, Dec 8). "of Healing" on Archivist Cape (33 healing, 4 mp5) is the best dungeon cloak | open | the new suffixes' numbers |
| Pouch of Violet Dust | A launch toy that adds an hour to Camp Benefits; Blizzard said it leaves in December 2026 | open | whether it is in his toy box |
| Roadmap | Spring 2027: two raids, two dungeons, a legendary questline, a PvP season refresh. Summer: more. No dates. Arena: no Blizzard statement and no arena UI in the client | told | |

## Changed from the original game
| System | What it does for him | Status | Unchecked / next |
|---|---|---|---|
| Bags and bank: a sixth slot for a reagent bag, 48-slot bank + 8 bag slots, 4 backpack slots with the Authenticator (client code: 16 + 4), new 16-18 slot quest bags | Reagent bags 12-14 slots at about 2g; enchanting bag 20 slots; Red Bag (Beach Bot, Tanaris), Demon Hide Sack (Blasted Lands), Wayfarer's Knapsack (BRD) on his route | told Dec 25 | what is in his reagent slot (not in the sync); whether the padlocked row of 4 is open |
| First Aid: healing potions and curatives | He knows Greater Healing Potion. Superior is not worth crafting (2.6s on house 114). Major at 290 is (24s each; manual from Pexmit, Mount Hyjal, or 4.2g). Artisan through Triage (Hammerfall) at 225 | told Dec 25 | Major potion materials |
| Cooking: Well Fed gives +5% kill XP; fish foods raise Fishing skill | Consumable kits, leveling tricks | told | |
| Fishing: uncommon and rare fish, Chef's Knife (Fishing 275), tournament | A Fishing Rack adds Bloated fish (Blizzard, Nov 16). Tournament Sundays 2 to 4 pm, the first 50 win a pole and coin (guide) | open | rare fish; what the Chef's Knife prepares |
| Enchanting: wands with spell power, necklace enchants, Dust to Motes | Dust to Motes is for level 1 enchants only. Motes of Unstable Magic are the Earthen Ring's currency (below). The +24 healing bracer formula needs Argent Dawn Revered and Enchanting 300; the 4 mp5 one Honored and 290 | told Dec 25 (this pass) | whether Enchanting 225 can disenchant raid epics |
| Tailoring: reagent and dyed bags, crafted Tier 1, Mooncloth 95 h | Tailoring plan. Runecloth Cuffs pattern: Tailoring 250, 10g, no reputation. Mishta (Silithus): Swarmtender's Gloves Friendly / 285, Cord Honored / 290, Footpads Honored / 295. Crafted tier legs: Guardians of Hyjal Friendly and the quest Friendly Advice | told | the standing for the glove, shoulder and boot tier patterns (Aisarra's window) |
| PvP: rank from games played (100 a win, 25 a loss; featured map 150 and 35), honor is a currency | Season 1, week 8 in the week of Dec 22; rank resets at season end. Field of Honor (Wizzik Dustfizz, Gadgetzan, level 60) is a chain done in order; weeks 4, 7 and 10 each give a Legacy point. Rank 2 gives the Greater Insignia of the Horde (removes every loss of control). The level 55 "Premier" set needs no rank: 59,200 honor for eight, and no piece beats his raid gear. Guides heal battlegrounds as Holy 20/31/0. Nothing before 60 is worth an hour | told Dec 25 | honor per game (players say about 600 a win, 300 a loss); the season's end date |
| Racials: Cannibalize restores mana, Touch of the Grave, Will of the Forsaken removes Charm, Fear and Sleep (2 min cooldown) | Priest reference | told | |
| Class: priest talents and spells | `research/priest/README.md`. No Mass Dispel in Forever; Shadow Protection has single-target ranks at 30, 42, 56 | told | its own open list |
| XP: dungeon kill XP lower, quest XP higher, rested 150% cap; "each dungeon 5 times per hour" (Blizzard) | Route 53-60 | told | per character or per account (players report per account, shared by all dungeons: plan it so; research/gaps-2026-12-25/gold60-recheck-2026-12-27.md); any daily cap |
| Riding: 100g at 40 with the mount, 1,000g at 60; dual spec 50g | Done or planned | told | |
| Raids and attunements | Hyjal Summit and five Barrow Deeps bosses need only level 60. The Barrow Deeps door opens with one player's Brooch (about 255g to make; not his). Onyxia needs the Drakefire Amulet: 15 quests from level 55, no gold, three Upper Spire runs, and Upper Spire opens with one player's Seal of Ascension. Lockouts are weekly, Tuesday 8:00 am Phoenix (Blizzard). Tier token quests need the token first | told Dec 25 (this pass) | group size of Upper Spire (5 or 10); whether 58-59 can enter a raid |
| Level 60 dungeon keys | He holds none (bags, bank, quests). Key to the City is not needed for either Stratholme side; the Crescent Key drops 76% from Pusillin on a Dire Maul East run; the Skeleton Key and the Seal of Ascension open for the group from one holder | told Dec 25 (this pass) | his keyring (not synced) |
| Tier 0.5 chain (Virtuous) | Level 58 at Mokvar, Orgrimmar. About 496g at Dec 24 prices (20g, 142g, 360g, 496g by stage); Argent Dawn Honored only for the last stage; needs all eight Devout pieces and five of them bind on pickup at 9 to 19%. The last stage is the Lord Valthalak summon (one Legacy point). Not worth starting before raid tier | told Dec 25 (this pass) | Mokvar's vendor prices |
| Reputations at 60 | Watchers: only from The Barrow Deeps; rings 22 / 26 / 33 / 39 healing. Guardians of Hyjal: tier patterns. Argent Dawn: Neutral 550, not on his route. Timbermaw: Hostile, 125 short of Unfriendly (about 25 Deadwood kills). Earthen Ring: motes. Frostwolf: Lei of the Lifegiver at Exalted. Skip Thorium Brotherhood; Zandalar, Hydraxian and the Brood have no open content | told Dec 25 (this pass) | the first Watchers ring's cost |
| Darkmoon Faire (monthly), Winter Veil | Jan 4-10 in Elwynn Forest, Feb 8-14 in Mulgore. Decks hand in since Dec 9 (Blizzard); a Beasts Deck is 109g or more. Sayge: +10% damage or +10% Intellect or Spirit for 2 hours, no effect in raids. 14-slot box for 50 tickets | told Dec 25 | Winter Veil guide unread: what it gives his characters before it ends |
| Items in his bags with no advice | Elemental Attractor: the tool of the level 48 Earthen Ring quest Unstable Magic; use it before each dungeon (2 hours, free), motes drop only under its buff, 40 make him Friendly and pay 3.9g. Slumber Sand: 5 from a level 9 quest, sleeps an enemy 20 s | told Dec 25 | whether the sand works on a level 53 mob |
| Profession ranks: skill 50 / 125 / 200, fees 5s / 50s / 5g | Skill and fee are confirmed on Wowhead Forever's rank spells for Alchemy, Engineering, Leatherworking, Blacksmithing and Tailoring. The character level (10 / 20 / 35) rests on guides only: the rank spells show no level line. Artisan trainers for Horde: Tailoring Daryl Stack (Tarren Mill), Enchanting Annora (Uldaman, the only one), Alchemy Rogvar (Stonard) or Shurome (Felwood). The mage's Arcanite transmute needs Alchemy 275 and Gadgetzan recipes; 225 to 275 is unpriced (`research/gaps-2026-12-25/glas.md`) | untold (found Dec 26, gap pass) | on Glas (19, Tailoring 126): does Josef Gregorian show a red "Requires Level 20" on Expert? |
| Random-suffix gear ("of the Owl") | Forever builds a suffix as an item bonus list, not Classic's suffix tables; eleven three-stat suffixes are new (of the Sorcerer, Channeler, Physician, Prophet and seven more). Our collected rows are per base item, so a suffix piece is priced at its cheapest suffix; his Auctionator scan keeps each suffix. `wowgold gear-search` reads all listed gear (`research/gaps-2026-12-25/gear.md`) | untold (found Dec 26, gap pass) | the names of 45 of Auctionator's 52 suffix numbers; whether Blizzard's auction API carries the bonus list |

## Guides not yet read (each is a gap he has been told about)
Warcraft Tavern: feast-of-winter-veil, pvp-vendors (the vendor's tooltips were read instead), the per-dungeon quest
pages (those for the old 58-60 dungeons say they follow the original game, so they are not Forever evidence). Wowhead:
flight-points, the completionist's guide, the secrets pages. All of Icy Veins and Skycoach (bot checks on Dec 25) and
Wowhead's full pages (403 on Dec 25; tooltips answer). Read on the second pass and no longer here: riding, rulesets,
weapon-trainers, biomes (news 384011 and the guide), council-of-thorns (a Hyjal Summit boss page, not a system).
