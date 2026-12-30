# Life at 60: what is checked, what was a guess, what is still unknown

Dec 25, 2026. The owner: "keep pushing to fill gaps in your knowledge ... fill ALL GAPS". Nine research notes
(`notes-2026-12-25/01` to `09`) went through every line marked estimate, unchecked, unknown or open in the raid,
reputation, PvP and Forever-systems notes. This page is the summary; a number's working and source are in its note.
Read this before advising on anything at level 60. It corrects the older notes it names; where they differ, this wins.

**Grades.** measured = his own records. T = Forever tooltip, client code or the simulator's game database, read Dec 25.
A = Blizzard post. B = Forever guide (the count of guides that agree is in the note). C = one site or player reports.
Unknown = no Forever source; nothing is filled in from the original game.

Sources that worked: nether.wowhead.com Forever tooltips (item, spell, quest), the simulator's database
(github.com/wowsims/forever, `assets/database/db.json`: every item's source and drop chance, zone terrain tags), the
client's UI code (Gethe/wow-ui-source, branch `forever`), Blizzard's hotfix thread, Method, ConquestCapped, Warcraft
Tavern, ForeverDB. Blocked on Dec 25: Wowhead's full pages (403), Icy Veins and Skycoach (bot checks), Reddit.
Warcraft Tavern's pages for the old 58-60 dungeons say they are based on the original game: not Forever evidence.

## 1. What was wrong or guessed, and what is true

| Was believed | Now | Grade | Note |
|---|---|---|---|
| Reals cap 165 or 250 | **165** (corrected Dec 29: the currency's tooltip and his own currency window; 250 was the old item's row) | T, measured | 03 |
| A Real from each level 55+ dungeon boss, after the quest Show Me the Money! | A per-boss list, once a day per character: Sunken Temple 6, Blackrock Depths 11, Blackmaw Hold 7, Dire Maul East 5 / West 5 / North 3, Lower Spire 10, Upper Spire 6. The quest only asks him to bring one Real. Raid bosses pay none (C) | B (Method's table) | 03, 06 |
| Bank 150 Reals before 60 | They drop below 60 (he holds 6 at 55, sync Dec 29); about 60 by level 60 (estimate) | measured | 03 |
| The weekly In Demand satchel gives Reals and gear | Gold and a material stack only, about 17g on average (three sources against Method) | B, C | 03 |
| Three Waylaid Crates in his bags, about 170 Favor | He sold them on Dec 25. He has 90 Favor and needs three new crates. 87 Mageweave in hand makes two Expert Textiles crates | measured | 03 |
| Tier 0.5: level 58, Argent Dawn Honored, about 220g | 220g is the fees alone. Whole chain about **496g** at Dec 24 house prices (3 Mooncloth are 129g of it). Honored gates only the last stage (Hallowed Brazier). Cost by stage: 20g, 142g, 360g, 496g | T + measured prices | 04 |
| Valthalak chain 600-700g, a separate chain | It is the last stage of Tier 0.5; the figure was the whole chain at older prices. One Legacy point, once per account | B | 04 |
| He owns three of eight Devout pieces | The three are the cheap bind-on-equip ones. The other five bind on pickup and drop at 9 to 19% | T | 04 |
| Devout Bracers and Gloves drop in Scholomance, Belt in Stratholme | Bracers: Stratholme trash. Belt: Blackrock Spire trash. Gloves: Archivist Galford, Stratholme, 18.2% | T | 04 |
| The +24 healing bracer formula is an Argent Dawn vendor formula | It needs Argent Dawn **Revered** and Enchanting 300 | T | 04 |
| Argent Dawn reputation comes with the route | His 53-60 route has no Plaguelands, Stratholme or Scholomance. He is Neutral, 550 | measured | 04 |
| Onyxia attunement: 14 quests | **15**: it opens with Blood and Thunder (98325) at Warlord Goretooth. Every step needs 55 (ForeverDB). No gold cost. 12 to 16 hours, three Upper Spire runs (estimate) | B, T | 01 |
| Upper Blackrock Spire access: unknown | Key-locked; one Seal of Ascension holder opens it for the group (4 guides). He does not need his own | B | 01, 06 |
| Onyxia lockout: weekly or 5 days | Weekly. Blizzard: all raids in a region reset together weekly. Tuesday 8:00 am Phoenix | A | 01 |
| Tier token quests: take the quest first | The token is itself a quest requirement, so nothing can be collected early: token, then quest, then the dungeon | T | 01, 06 |
| The Wild King lost 60% health | 40%; Blizzard called the 60 a typo on Dec 17 | A | 01, 02 |
| World buffs drop at the raid door (guides) | Confirmed: Blizzard's Nov 23 text and the buffs' own tooltips ("No effect while in a raid instance") | A + T | 01 |
| Brooch of the Wardens | One per group opens the door (two guides). Making one needs Watchers Honored, a 200g Filigree, 2 Arcanite Bars, 1 Greater Eternal Essence, about 255g: not his to make | B | 01 |
| Will of the Forsaken frees him from the Ravus and Darlissa charm; Dispel Magic may free others | The charm has no dispel type, so Dispel Magic does nothing; Will of the Forsaken is unproven on it. The charm picks the furthest non-tank: stand mid-room | T | 02 |
| Sonya: Shadow Spheres interrupt casts, use instants in the last 20% | No tooltip or guide supports it. Dropped | T, B | 02 |
| Well of Sorrow enrages at 4 minutes | 5 minutes since Dec 16 | A | 02 |
| Wild King: Fear Ward the main tank before each Raven form | Dreadful Screech is a Magic fear on 5 random players: the job is Dispel Magic. Fear Ward should block it by the data but is untested | T | 02 |
| Minderel's Prismatic Affliction: type not stated | It lands as a Disease, a Poison or a Curse; Wither is a Disease (his). Moonfire and Faerie Fire there cannot be dispelled | T | 02 |
| Anara's Lunar Mark hits 4 | 3 | A | 02 |
| Whether the Prayer books bind | Neither binds; about 1g 48s each on house 114 (Dec 24) | T, measured | 02 |
| Mass Dispel may exist | It does not. Shadow Protection has single-target ranks at 30, 42, 56 | T | 02 |
| Royal Seal of Eldre'Thalas: which raids count is unknown | +16 Spirit in Cavernous or Underground areas: The Barrow Deeps and Onyxia's Lair are Cavernous, Hyjal Summit is not. The priest book needs level 54, does not bind, 37.5g lowest on Dec 24 | T, measured | 06, 08 |
| Second Wind "doubled in mountains" | Hyjal Summit is Forest and Mountainous: 1,260 mana there | T | 08 |
| Biomes: raid biomes not known, nothing matched to his gear | Every zone and 80 items are tagged. Both trinkets he wears are Forest items; the Rune of the Guard Captain gives a healer nothing; Theka's Last Breath (6 mp5) is in his bank | T, measured | 08 |
| Darkspear Voodoo Seal: 5 mp5, Honored | 5 mp5, 15 in Forest and Grassland (Hyjal Summit, the battlegrounds); Darkspear Raiders **Friendly** | T | 07, 08 |
| Unstable Magic is a level 60 quest | Level 48. Motes drop only under the Elemental Attractor's 2-hour buff; 40 motes make him Friendly with the Earthen Ring and pay 3.9g | T, B | 08 |
| Camp objects are cancelled by his own class buffs | Since Dec 18 they are not lost when the class buff lands; they still do not stack | A | 08 |
| Timbermaw Hold: not on his sheet | Hostile, 125 short of Unfriendly: about 25 Deadwood kills make the tunnel to Winterspring and Hyjal safe (one guide for the count) | measured, C | 05 |
| Watchers rings 26 / 33 / 37-39 healing | 22 / 26 / 33 / 39. Reputation comes only from The Barrow Deeps: Honored about week 2, Revered about week 5, Exalted about week 11 (estimate) | T, estimate | 05 |
| Guardians of Hyjal: 650 from five quests gates the crafted tier patterns | Quests give 850 to 1,050; the leg pattern needs Friendly (3,000) and the quest Friendly Advice, so it needs Hyjal Summit kills | B | 05 |
| Mishta's Silithus patterns need Cenarion Honored (unchecked) | Swarmtender's Gloves Friendly / 285, Cord Honored / 290, Footpads Honored / 295. Runecloth Cuffs pattern: Tailoring 250, no reputation, 10g | T | 05 |
| PvP season week unknown | Season 1, week 8 in the week of Dec 22; rank 14 opens Jan 5; rank resets at season end (no date; "season refresh" spring 2027) | C | 07 |
| Field of Honor: independent weeklies | An ordered chain; weeks 4, 7 and 10 each give a Legacy point | C, measured (his Legacy list) | 07 |
| The PvP trinket is the priest's Insignia | Greater Insignia of the Horde (274444), any class, rank 2, removes every loss of control | T | 07 |
| Battleground healing spec: Discipline 31/20/0 | Guides play Holy 20/31/0; his raid build with four points moved | B | 07 |
| Arena | No Blizzard statement, no roadmap line, no arena UI in the client | T (absence) | 07 |
| Authenticator gives 4 backpack slots (guide) | True (client code); the same check gates the group finder's description box | T | 08 |
| Legacy reset 10g / 20g / 40g (comments) | 10g, then 20g (Wowhead guide); the third is unknown | B | 08 |
| Darkmoon decks cannot be handed in | They can since Dec 9. Faire Jan 4-10 in Elwynn Forest, Feb 8-14 in Mulgore. A Beasts Deck is 109g or more | A, measured | 08 |
| council-of-thorns is an unread system guide | It is a Hyjal Summit boss guide | B | 05 |
| Raids are on farm; pick-up raids unknown | 12 of 179 guilds have cleared The Barrow Deeps, 14 of 101 Hyjal Summit, 39 have killed Onyxia (GuildOS, Dec 25). Pick-up raids list in the Group Finder's premade groups (one report) | C | 09 |

## 2. What this changes in the advice

1. **Tier 0.5: do none of it before the first raid weeks.** Piece for piece Virtuous ties free dungeon drops; its
   worth is the set bonus, and raid tier lands in the same slots. Look again after about three raid weeks.
2. **Reals: no banking plan until one drops for him below 60.** His loot log shows it on the first Sunken Temple boss.
   If they drop, every route dungeon pays; if not, the plan starts at 60. At 60 the order is Drape of Recovery, Blessed
   Band of Light, Serenity Field, Penitent's Cinch.
3. **Onyxia: start at 55 with Blood and Thunder in Kargath**, and do Warlord's Command on the Lower Spire run the route
   already has (its reward, Wyrmthalak's Shackles, is a healing bracer the gear list missed). No guild asks for the
   attunement to join; it costs no gold.
4. **Trinkets change with the raid**: Royal Seal in The Barrow Deeps and Onyxia, Second Wind in Hyjal Summit (and the
   Darkspear Voodoo Seal there once he has it). For dungeons now, swap the Rune of the Guard Captain for Theka's
   Last Breath.
5. **Use the Elemental Attractor before each dungeon** (free, 2 hours): motes are silver and Earthen Ring standing.
6. **Kill about 25 Deadwood furbolgs in Felwood** on the way to Winterspring, so the Timbermaw tunnel is safe.
7. **Mount Hyjal is a questing zone from level 54** (160 quests, two flight paths) and was missing from the route file;
   the route thread owns that choice.
8. **Argent Dawn does not come by itself.** Honored is needed only for the last Tier 0.5 stage and Revered for the
   +24 healing bracer formula; neither is worth a detour before raiding. Carry an Argent Dawn Commission if he enters
   Stratholme or Scholomance for tier quests.
9. **Raid cards**: stand mid-room on Ravus and Darlissa; cast normally on Sonya's last phase; dispel the Wild King's
   fear from healers and tanks; he removes Wither on Minderel; healers can get Power Overwhelming on Well of Sorrow
   (spells cost no mana while it lasts). Healers: 2 in The Barrow Deeps, 4 to 5 in Hyjal Summit.
10. **PvP**: nothing before 60 is worth an hour. From 60 the Field of Honor chain gives four Legacy points, rank 6 or 7
    and the Insignia in about 12 to 20 hours (estimate). No PvP piece beats his raid gear; the level 55 set costs
    59,200 honor for eight.
11. **Guilds**: he arrives into teams that farm the front and learn the back, or that start in the week of Jan 4.
    Shortlist: Pixel Therapy (Mon/Thu 6-9 pm Phoenix, a 20% attendance bar), Banana Trees, Celestial Darkness,
    Alterac Brewing Company (Tue/Thu, soft reserve), The Pirates (Thu 6:30-8:30, no commitment). Visage Forever,
    Anomaly and Divine ask near-full attendance and are off. No guild publishes who keeps disenchanted Essence, so
    that income is unconfirmed until he asks. Five questions for a recruiter are at the end of note 09.
12. **The mage**: every mage has Comprehension; the Orgrimmar library book teaches Research, and Study in Undercity
    turns a Light Feather into 2 to 4 scrolls an hour. The priest holds 50 Light Feathers to mail her.

## 3. Still unknown (no Forever source settles these)
- Whether a character below 60 loots Reals; whether Pix Xizzix sells before her quest is done.
- Group size of Upper Spire, Stratholme and Scholomance (guides say 10 for Upper Spire, the client's finder says 5).
- Whether a level 58 or 59 can enter a raid; the minimum level of the token quests.
- Whether the 5 entries an hour is per character or per account; whether a daily cap exists.
- Shackle Undead on Kathris's Fragmented Souls; whether Will of the Forsaken frees him from the Ravus and Darlissa
  charm or Kathris's mind control (spell data says probably not: neither carries the Charm mechanic); any Forever fire
  resistance figure for Onyxia (none exists; the 45 printed for healers is Classic-based). Dec 27:
  `notes-2026-12-27-raid-gaps.md`.
- Reputation per run for the Argent Dawn; the Watchers' gain from the door bosses; the first Watchers ring's cost (5g
  or 8 Enchanted Thorium Bars); the standing for the glove, shoulder and boot Conviction patterns.
- Honor per game as a published number; the season's end date; Field of Honor weeks 9 and 10.
- Whether Enchanting 225 can disenchant raid epics; who keeps the Essence in each guild.
- Arcane Salvager's size, the rare fish, which Tailoring recipes need a Loom, camp buffs through a raid door.
- Whether Dire Maul tribute buffs work in raids (one guide says no).
- Arena: everything.

## 4. Checks only he can make (each under a minute)
The full lists are at the end of each note; these are the ones that move advice.
1. After the first Sunken Temple or Blackrock Depths boss: is a Tarnished Undermine Real in his bags? (Settles Reals
   below 60; the sync also shows it.)
2. At 55, top of the Kargath tower: does Warlord Goretooth offer Blood and Thunder?
3. Group Finder: the player count shown for Upper Blackrock Spire, Stratholme and Scholomance (5 or 10).
4. Reputation pane: the Argent Dawn number, and whether an Argent Dawn Commission is in bags or bank.
5. Bags: is there a padlocked row of 4 slots in the backpack (the Authenticator)?
6. Sit a minute at a camp, walk into a dungeon: is Camp Benefits still on the buff bar?
7. Owen Thadd, Undercity: how many books the quest counts.
8. Character pane, PvP tab: the season number and "season ends in".
9. At 60, `/raidinfo` after a raid kill: the reset time for each raid.
10. Hover Disenchant on the first raid-quality item: does it ask for more than Enchanting 225?
11. On Ravus and Darlissa, if charmed, press Will of the Forsaken: did control return? On Kathris, one Shackle Undead
    on a Fragmented Soul: shackled or immune?
12. At Mokvar in Orgrimmar (any level): what his vendor window sells and for how much.
