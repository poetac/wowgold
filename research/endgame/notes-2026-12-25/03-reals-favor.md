# 03: Reals, Merchant's Favor and the weekly "In Demand" quest (Dec 25, 2026)

**DEC 29 CORRECTION: the Reals cap is 165, not 250** (the currency 3469 tooltip and his synced currency window), and
Reals drop below 60. Every "250" below is wrong.

Grades: measured (his own records), T (Forever tooltip, client or simulator data read today), A (Blizzard post),
B (Forever guides, with the count), C (one site or a player post), unknown.

## Answers

| Question | Answer | Grade | Source |
|---|---|---|---|
| Reals cap: 165 or 250? | **250.** The Real is an item (id 226404), not a currency: "Binds when picked up, Unique (250), Max Stack: 250", item level 60, **no "Requires Level" line**. The 165 comes from Method (Dec 16) and FrostyBoost (Nov 29: "the currency entry in the database lists 165, the coin's own tooltip reads Unique (250)"). I scanned Forever currency ids 3380 to 3420 and found only Merchant's Favor (3402), so that currency entry could not be found. | T | nether.wowhead.com/forever/tooltip/item/226404; wowsims `assets/database/tooltips_extra.json` ("u": 250, "r": 1); warcraft.wiki.gg/wiki/Tarnished_Undermine_Real (unique=250); ConquestCapped Dec 23 (250) |
| Was the cap changed by a hotfix? | No. Blizzard's running Forever hotfix thread (Nov 6 to Dec 18) has no cap change. The wiki's "raised from 150 to 250" line is a Season of Discovery patch (1.15.7), not Forever. | A | us.forums.blizzard.com/en/wow/t/2403040 |
| Which bosses give a Real? | A per-boss list, not a level rule. "Level 55+" is wrong: Atal'alarion (level 50), Morphaz (52), Dreamscythe (53), Jammal'an (54), Fineous Darkvire (54) and Bael'Gar (54) are listed at 1 Real each, while Gerstahn (52) and Roccor (51) give 0. A player asked Blizzard on Nov 21 for the rule and got no answer; Blizzard added four Shaper's Terrace bosses by hotfix on Dec 15. | B (Method's table, FrostyBoost agrees on Sunken Temple; ConquestCapped says "55+ only" and is the weaker claim) + T for boss levels + A for the hotfix | method.gg Reals page; nether.wowhead.com/forever/tooltip/npc/8580, 5719, 5721, 5710, 9056, 9016, 9018, 9025; forum topics 2424713, 2403040 |
| Reals per clear on his route | Sunken Temple 6 (Atal'alarion, Morphaz and Hazzas, Jammal'an and Ogom, Dreamscythe and Weaver, Shade of Eranikus, Avatar of Hakkar; the altar minibosses 0). Blackrock Depths 11 (Fineous, Incendius, Bael'Gar, Angerforge, Argelmach, Hurley, Phalanx, Flamelash, Magmus 1 each, Emperor 2; the Seven unconfirmed; the prison, arena and bar bosses 0). Blackmaw Hold 7 (all seven bosses). Dire Maul East 5. Lower Blackrock Spire 10 (Wyrmthalak 3, Zigris 0). | B (one table, Method; FrostyBoost repeats it) | method.gg Reals page (undated; our earlier note read it Dec 16; its BRD rows are newer than its summary) |
| Daily limit | Each boss gives its Real once a day per character. The limit is on the boss, not the dungeon, and there is no daily or weekly total. | B (Method, ConquestCapped, FrostyBoost) + C (forum topic 2458748, Dec 22) | as named |
| Does the PLAYER need to be 60 (or 55) to loot one? | **Still unknown.** Nothing read says either way. For: the item has no level requirement. Against: nothing. His own loot log settles it on his first Sunken Temple or Blackrock Depths boss (the addon records item 226404). He has run neither yet (measured: runs since Dec 20 are Zul'Farrak, Maraudon, Alcaz Prison). | unknown | /tmp/datastore/ledger/runs/2026-12.jsonl, ledger/loot/2026-12.jsonl |
| "Show Me the Money!" | Quest id **83934**, from Pix Xizzix, Booty Bay (28.4, 75.8). Objective: "Bring a Tarnished Undermine Real to Pix Xizzix". So it is **not a quest that unlocks the drops; it asks for a Real he already looted**. Needs level 55 (two guides; the wiki's box says 55 too but is the Season of Discovery page). Players report a Real looted before accepting it does not count for the quest, so he would need one more after accepting (C). Whether the vendor sells before the quest is done: unknown. | T for the text, B for level 55, C for the rest | nether.wowhead.com/forever/tooltip/quest/83934; ConquestCapped Dec 23; FrostyBoost Nov 29 |
| Do raid bosses give Reals? | No, as of Dec 10 to 16 (two player threads: "0 reals" from Barrow Deeps; "Raid bosses should drop reals"). No Blizzard statement. | C | forum topics 2445342, 2452430 |
| Weekly cap on Reals | None found. Only the 250 held at once. | B | ConquestCapped, FrostyBoost |
| Vendor list | 37 gear items in the simulator database, all sold by Pix Xizzix (npc 227853), all "Requires Level 60" except Libram of Holy Alacrity (55). Prices from Method and ConquestCapped (they agree): 13 class belts 100, 4 cloaks 75, 4 rings 75, 4 trinkets 125, 10 relics 50, 2 older relics 15. Plus a Damaged Undermine Supply Crate (5 Reals per ConquestCapped; a player on Dec 24 opened "5 ghost mushrooms worth 30s"). **No recipes, no bags, no cloth, nothing for Tailoring or Enchanting.** ConquestCapped also lists five flask recipes and "Molten Core" materials; a level 60 alchemist reported on Dec 23 that the vendor shows only "the crate and equipment", and Blizzard's hotfix notes do not mention them. | T for the list and stats, B for prices, C for the crate | wowsims `db.json` (soldBy 227853); tooltips below; forum topic 2459068 |
| The four priest healer pieces (tooltips read today) | **Drape of Recovery** (272413) 75: back, 46 armor, 8 Sta, 4 mp5, 31 healing and 10 damage. **Blessed Band of Light** (272407) 75: ring, Unique, 10 Sta, 8 Spi, 31 healing and 10 damage (its hit was removed Nov 13, A). **Penitent's Cinch** (272394) 100: priest only, 52 armor, 14 Sta, 24 Spi, 23 healing and 8 damage. **Serenity Field** (272439) 125: 21 healing and 7 damage, use +72 Spirit 15 s, 6 min cooldown, one Undermine trinket worn. Total 375, as believed. | T | nether.wowhead.com/forever/tooltip/item/<id> |
| Shadow side | Magician's Cord (272393) 100: 12 Sta, 24 Int, 19 damage and healing; priests can buy it since the Dec 1 hotfix (A). Channeler's Ring 75: 14 Int, 1% hit, 9. Arcanoweave Cloak 75: 8 Int, 1% hit, 16. Weakness Analyzer 125: 18, use 5% crit 20 s. | T | same |
| PvP use | None of the 37 has a PvP stat. The Drape and Band are plain healing pieces with 8 and 10 Stamina. | T | same |
| Merchant's Favor: what it is | Currency id 3402, per character, **no cap** (his client reports max 0). Paid by filled Waylaid Crates; spent at the trade faction camp (Horde: Durotar Supply and Logistics, west of the Crossroads, crate clerk Dokimi 50.0, 29.2). Reputation is separate and gates the recipes. | measured + T + B | /tmp/datastore/sync/acct-*/WowGold.lua (currency 3402, "m" = 0); nether tooltip currency/3402; ConquestCapped Dec 16 and Dec 24 |
| How Favor and reputation are earned | Filled crate: Favor only (Apprentice 5, Journeyman 10, Expert 15; double for a green sealed crate; Artisan "not confirmed" at ConquestCapped, 20 in our older notes). "Shipping Label" (first crate): 50 Favor, 2,000 rep. **"You're Hired!"** (3 more filled crates): 25 Favor, 3,000 rep, a Sealed Journeyman Writ. **"Special Deliveries"** (3 Craftsman's Writs): 30 Favor, 4,000 rep, a writ of his choice. A writ: reputation only (175 / 225 / 300 by tier per ConquestCapped), each named order once (one-time since Dec 8). Forged Delivery Receipt (15 Favor, Friendly): an empty crate becomes 50 rep. | A for the three quests and the Dec 8 change; B for the amounts | forum topic 2403040 (Dec 8); ConquestCapped |
| Where he stands | **90 Favor, Neutral 2,000 / 3,000** with Durotar Supply. So Shipping Label is done; "You're Hired!" is not in his quest log. | measured | WowGold.lua faction 2587; ledger/inventory.json |
| "3 Waylaid Crates in his bags" | **No longer true.** His bags at Dec 25 22:42 UTC hold no crate. He posted 2 Flowering Artisan Herbs crates (4s 28c each) and 1 Expert Textiles crate (4s 81c) on the auction house at 17:41 UTC on Dec 25; the Textiles crate sold (4s 58c net); the other two are not in his bags or his auction list. He has sold 13 crates since Dec 4, for 2 copper to 94 silver each. | measured | /tmp/datastore/ledger/events/2026-12.jsonl; ledger/inventory.json |
| What Favor buys an Enchanter and Tailor | Enchanting: Neutral 45 Favor: Enchant Weapon - Insight, Recovery, Revelation (skill 140). Friendly 120: **Enchant Necklace - Healing Power** and Spell Power (210), Twisting Essence Jar (220), Enchant Chest - Absorption (220). Honored 180: Brilliant Wand (275), Boots - Speed (280). Honored 240 (skill 300): 2H Weapon - Mighty Healing Power, Bracer - Greater Spellpower, Off Hand - Wisdom, Gloves - Holy Power and others. Tailoring: Friendly 60: Nethergeld Shoulders (195) and Cuffs (205), Gilded Waistcord (215), **Mageweave Reagent Bag (190) and Runecloth Reagent Bag (215)**. Honored 90: Gilded Sandals (235). Cooking: Wicked Smoothie Honored 90. Certification title 1,000 Favor. Pack Kodo 6,000 Favor at Exalted. | B (one site's full table; it matches every row of our `config/trade_factions.yaml`) | conquestcapped.com/guides/wow-forever/wow-forever-durotar-supply-and-logistics-reputation/ (Dec 24) |
| Weekly "In Demand" quest | Pix Xizzix, **level 60 required**, weekly, shareable. Four versions in rotation with no fixed order: Blackrock Legal Records (quest 96075: Drakkisath, Wyrmthalak, Emperor Thaurissan), Ancient Elven Curiosities (96076: Alzzin, Tortheldrin, King Gordok), Titan Relics (96088: Shade of Eranikus, Varrox Bleakhoof, Nanaya), Plague Records (Gandling, Balnazzar, Baron Rivendare; this week, to Dec 29). The items drop only with the quest in the log. An unfinished quest is removed at the Tuesday reset (A, Nov 13). | T for three quest texts; B for the rest | nether tooltip quest/96075, 96076, 96088; warcraft.wiki.gg In_Demand pages; ConquestCapped Dec 25 |
| What it pays | An Undermine Satchel (item 271994, bind on pickup): one vendor treasure (Gold Nugget 10g about 1 in 2, Huge Quartz Gem 20g about 1 in 5, Silver Necklace 40g about 1 in 10, Gold Ring 100g about 1 in 20; average about 17g) plus one stack of materials (herbs, ore, Dream Dust, Greater Eternal Essence, Essence of Air; sometimes Arcane Crystal or Black Lotus). **No Reals and no gear** (wiki, ConquestCapped, FrostyBoost; Method alone says Reals can come from the satchel). | B (3 against 1); odds C (one site, "more than 5,000 satchels") | warcraft.wiki.gg/wiki/Undermine_Satchel; ConquestCapped Dec 25 |
| Other level 60 weeklies | PvP: "Field of Honor" from Wizzik Dustfizz, Gadgetzan (51.8, 27.2), level 60: one numbered quest a week, 300 Honor and 500 to 1,000 Rank Points; earlier weeks stay open all season; weeks 4, 7 and 10 give a Legacy Point each. Raids reset Tuesday 7:00 am PT. No dungeon daily quest exists. Black Market: nothing new found. | C (one site) | ConquestCapped weekly guide Dec 25 |

## What this does for his priest (and mage)

**Reals, 53 to 60.** There is no proven way to bank Reals before 60, and no proven bar either. It costs nothing to find
out: his route already runs Sunken Temple, Blackrock Depths, Blackmaw Hold, Dire Maul East and Lower Blackrock Spire.
- Exact first step, today, level 53: in his next Sunken Temple run, kill the bosses after the altar ring (Atal'alarion
  is the first that pays) and loot every boss. If a Tarnished Undermine Real appears, sub-60 earning works and every
  boss on the list above is worth killing once a day. If six bosses give none, it does not, and nothing is lost.
- At 55: next time he is in Booty Bay (he has the flight point), take "Show Me the Money!" before his next dungeon, so
  the next Real he loots completes it. Do not make a special trip for it.
- If sub-60 earning works, a fair estimate to 60 (about 9 days, one dungeon a day, partial BRD clears): 2 Sunken
  Temple days 12, 3 BRD days about 18, 2 Blackmaw days 14, DM East 5, LBRS 10: about 60 Reals, range 40 to 80. Not the
  150 our notes assumed.
- At 60 (estimate): one full dungeon a day is 8 to 10 Reals, two is about 18 (Method's rates are 5 to 11 an hour for a
  level 60 group). 75 Reals is 4 days at two runs a day or 8 at one. From Jan 3 to the raid week of Jan 12, with about
  60 banked and one to two runs a day, he reaches 150 to 220: the Drape and the Band before the first raid, the
  trinket in the second or third raid week.
- Order to buy (the order of note 06, which compared each piece with the free route; the tooltips it lacked are now
  read and do not change it): **Drape of Recovery (75) first, Blessed Band of Light (75) second, Serenity Field (125)
  third, Penitent's Cinch (100) last or never.** Cost in gold: none. The cap of 250 never binds on this plan.
- Nothing on the vendor helps Tailoring or Enchanting, and nothing is sellable: Reals are not a gold source.

**Merchant's Favor, today.** He has 90 Favor and is 1,000 reputation short of Friendly. The three crates are sold, so
the old "one stop makes him Friendly with 170 Favor" plan needs three new crates.
- Cheapest road: buy any three empty crates on the auction house (he has sold them for 2 copper to 94 silver; herb,
  ore and Curiosities crates are the cheap ones), or keep the next three he loots instead of posting them. He holds 87
  Mageweave Cloth: two Expert Textiles crates take 40 each. Accept "You're Hired!" from Dokimi first, fill, hand in.
- Result: Friendly, and 90 + 25 + about 45 = about 160 Favor. Buy **Formula: Enchant Necklace - Healing Power** (120,
  skill 210; he is 225): +11 healing on the neck for good. 40 left.
- If he would rather not spend on crates now: at Neutral he can already buy Enchant Weapon - Insight (45).
- New for a tailor: the Mageweave and Runecloth Reagent Bag patterns (60 Favor each, Friendly). Their tooltips were
  not read; check before buying.
- Honored (Gilded Sandals; the level 300 healing enchants at 240 Favor) needs "Special Deliveries": three different
  Craftsman's Writs.

**The mage.** Glas's bank holds 20 "Craftsman's Writ: Golden Scale Gauntlets" (Expert, needs level 20) and 7
"Craftsman's Writ: Flask of Chromatic Resistance" (Artisan, needs level 35). Since Dec 8 each named order counts once
per character, so 27 writs are two completions, not 27. The tooltips show no binding, so they may be mailable to the
priest for "Special Deliveries"; the Flask order needs a flask and is not worth filling.

**In Demand at 60.** One satchel a week, about 17g on average plus a material stack, for three bosses he will kill
anyway for Reals. Titan Relics week is the easy one for him (Sunken Temple, Blackmaw Hold; Shaper's Terrace needs 60
Power Crystals). He must be 60 to take it.

## Corrections

| File | Text | Should say |
|---|---|---|
| `config/gear.yaml` (~line 103) | "one per level 55+ dungeon boss a day, after Show Me the Money!" | One per listed boss a day (the list includes level 50 to 54 bosses in Sunken Temple and BRD). The quest asks for a Real; it does not unlock them. Whether a character under 60 loots them is unknown. |
| `/mnt/project-files/analysis/healer-prebis-2026-12-21.md` lines 21, 32 | "cap 165"; "the cap means 165 at most banked" | Cap 250 (Forever tooltip). |
| `research/priest/notes-2026-12-25-minmax/06-preraid-gear.md` line 302 | "Cap 165 ... Blackrock Depths 'unconfirmed'" | Cap 250. BRD: 11 Reals on Method's per-boss table. Dire Maul East 5, LBRS 10. |
| same, lines 314 and 468 | "Bank to 150+ before 60" | Unproven that Reals drop below 60; if they do, expect about 60 by 60. |
| `.../09-reputation-legacy.md` line 152, 285 | "He is carrying the three crates (OWN)" | He sold them on Dec 25 (events log). He needs three new crates for "You're Hired!". |
| same, lines 173 to 176 | "1 per non-rare dungeon boss of level 55+"; "also Pix Xizzix's weekly quest and the Undermine Satchel"; "Cap: 165 or 250 ... plan on 165" | Per-boss list, not a level rule. The satchel holds no Reals (3 sources against Method). Cap 250. |
| same, line 188 to 191 | "Band, Drape, Cinch, Serenity Field"; "He starts earning at 55 in Blackrock Depths" | Use note 06's order (Drape, Band, Serenity Field, Cinch last). Earning below 60 is unknown; Sunken Temple is the first test, at 53. |
| `.../08-enchants-professions.md` lines 254, 259, 326 | "three crates in his bags" | Sold Dec 25. |
| `research/priest/README.md` line 311 | "Reals below 60 and the cap (165 or 250)" | Cap settled at 250; Reals below 60 still open. |
| `config/income60.yaml` in_demand | "rarely 100g (Gold Ring) or 300g (Golden Statue)"; gold [13, 19, 25] | No source read today names a 300g item. Odds now exist (C): 10g 1 in 2, 20g 1 in 5, 40g 1 in 10, 100g 1 in 20, average about 17g, plus a material stack. |
| `research/studies/2026-12-25-gold-to-raiding.md` line 137 | "none gives odds" | ConquestCapped (Dec 25) gives odds from "more than 5,000 satchels" (C). |
| `config/trade_factions.yaml` | "Nethergeld Cuffs ... cost disputed: Wowhead lists 0 Favor" | ConquestCapped's vendor table: 60 Favor, Friendly. Add the two Reagent Bag patterns (60, Friendly). |
| `docs/FOREVER-SYSTEMS.md` row 32 | open: "Reals from which dungeon level" | A per-boss list from Sunken Temple up; open point is now "does a character under 60 loot them". Row 31: the crates were sold. |

## Still unknown

1. Whether a level 53 to 59 character loots Reals. Settled by his loot log after one Sunken Temple or BRD run
   (item 226404), with no action from him beyond looting.
2. Whether Pix Xizzix sells before "Show Me the Money!" is done, and the quest's level in Forever (two guides say 55;
   Wowhead's Forever quest page was blocked today).
3. Whether the Real sits in bags or in the currency tab (the tooltip says item; ConquestCapped says currency tab).
4. The Favor an Artisan crate pays (20 in our notes, "not confirmed" at ConquestCapped).
5. Whether the vendor sells flask recipes and core materials (one guide yes, one player and the hotfix notes no).
   Does not matter for a Tailor and Enchanter.
6. The tooltips of the Mageweave and Runecloth Reagent Bags (slots, what they hold).
7. Black Market and Mister Graphed: nothing new read; not researched further here.

## In-game checks

1. At Pix Xizzix in Booty Bay (at 55 or later): say whether "Show Me the Money!" is offered and whether her vendor
   window opens; report the price shown on Drape of Recovery and on the Damaged Undermine Supply Crate.
2. When the first Real drops: hover it and report the "Unique (N)" line and whether it is in a bag or the currency tab.
3. At Dokimi, west of the Crossroads: say whether "You're Hired!" is offered, and what Jim'bek's tooltip says on
   Pattern: Runecloth Reagent Bag.

## Sources read

| Source | Date | Grade |
|---|---|---|
| nether.wowhead.com/forever/tooltip item 226404, 226405, 271994, 272393, 272394, 272406 to 272415, 272437 to 272440, 228175, 264078, 264121, 248693, 248696, 262890, 262902; quest 83934, 96075, 96076, 96088; npc 227853 and 36 bosses; currency 3402 | read Dec 25 | T |
| /tmp/src/wowsims-forever `assets/database/db.json`, `tooltips_extra.json` (commit of Dec 25) | Dec 25 | T |
| /tmp/src/wow-ui-source (1.60.1, build 71619): no mention of Reals, Favor or crates in the UI code | Dec 22 | T |
| /tmp/datastore ledger/inventory.json, events, loot, runs; sync WowGold.lua | to Dec 25 22:42 UTC | measured |
| us.forums.blizzard.com/en/wow/t/2403040 (Kaivax, Forever hotfixes Nov 6 to Dec 18) | Dec 18 | A |
| Forum topics 2424713 (Nov 21), 2452028 (Dec 15), 2458748 (Dec 22), 2459068 (Dec 23), 2445342 (Dec 10), 2452430 (Dec 16) | as dated | C |
| method.gg/wow-forever/tarnished-undermine-reals-in-wow-forever-how-to-farm-them-and-all-items | undated | B |
| conquestcapped.com/guides/wow-forever/ tarnished-undermine-real (Dec 23), weekly-quest (Dec 25), merchants-favor (Dec 16), durotar-supply-and-logistics-reputation (Dec 24), what-to-do-at-60 (Nov 26) | as dated | B |
| frostyboost.com/blog/guides/wow-forever-tarnished-undermine-real | Nov 29 | C |
| warcraft.wiki.gg: Pix_Xizzix, Show_Me_The_Money! (Season of Discovery page), Tarnished_Undermine_Real, Undermine_Satchel, In_Demand pages | read Dec 25 | B |
| www.wowhead.com/forever/quest=83934 | blocked (403) | not read |
