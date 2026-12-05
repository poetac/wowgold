# Forever coverage audit, Dec 5, 2026

The owner, Dec 5: our list of relevant items should not miss "key things that weren't in classic or changes that
drastically make classic decisions outdated". This is the audit, and what was built so it keeps being checked.

## What our own data showed (house 114, Nov 27 to Dec 3)
- **219 Forever items the addon had named stayed "item N"** (`ledger._merge_client_items`): the item API has none of
  Forever's new gear, so it answered "missing" first, and the merge treated that line as known. They traded about
  7,300g a day: Forever-only BoE gear (Furbolg Berserker's Boots, Krol'dok Warplate Legplates, Dinosaur Hide Belt,
  Ankle Slicers) and recipes (Recipe: Draught of Water Walking, about 176g a day). Fixed: a line without a name no
  longer blocks the addon's name. They name at the next addon sync.
- **The curated list covers the big goods.** Of the gold traded a day on goods (gear and recipes left out), the list
  covers 97% on Classic items and 94% on Forever-only ones (about 2,400g a day of them are not on it). The gap is a
  tail: about 30 Forever-only goods trade 5g a day or more and are not on the list:
  Superior Spellblasting Potion (~77g a day), Dimensional Transporter - Mt. Hyjal, the EZ-Thro explosives, Waylaid
  Crates, Root Tea, Spicy Smoothie, Scroll of Greater Cryoblast and Imbue Precision, Gold Nugget, Huge Quartz Gem,
  Plague Doctor's Laboratory, Potion of Venomous Blood, Caustic Smog Potion.
- **The scouting report could not see most of them.** It reads gold a day from the market view, which only has
  sales for items in hourly tracking; an item that drops out of it reads 0 (Superior Spellblasting Potion: about
  77g a day in the daily rows, 0 in the view). The Forever watch reads the daily rows, which cover every item.
- **Renamed Classic items**: 48 traded items carry another name in Forever than in Classic. Four curated lines now
  follow a different item than the one their tags were written for (Elixir of Fortitude, Major Troll's Blood Elixir,
  Elixir of Greater Defense, Discolored Healing Potion).
- **The leads checked**: Malleable Essence of Nature, Fel Crystal, Fel Leather, Legionite Bar and Oily Blackmouth were
  already on the list (Malleable Essence has never been listed; the watch reports its first listing).

## What was built (the Forever watch, `src/wowgold/forever_watch.py`)
Every research update (the weekly run and each session's) now carries these findings, for the owner to accept or
ignore like the rest: `forever_only` (Forever-only goods trading 5g a day or more, not on the list, with a patch
that adds them under `forever_new`; unnamed ones by id), `first_listing` (a curated good or a new Forever good listed
for the first time), `new_client_items` (tradeable items a new client build adds, from wago.tools), 
`classic_name_shift` (a curated name whose Classic item Forever renamed) and `test_build` (a Forever test realm build
on wago.tools, checked once a day by the wago sync). Memory: `state/forever_watch.json` on the data branch. The
research session procedure (docs/RUNBOOK.md) now asks the session to read the news for Forever-only items and
changes and file them as external findings.

## Filed for the owner's decision (research update of Dec 5)
The Dec 1 hotfix as a calendar event (so the raid run-up study can tell it apart), Elemental Flux and the Darkmoon
Storage Box on the list, a note on Bloated Fish, and the Forever watch's own findings. New facts with sources went
into research/history/forever.md ("Where Forever differs from Classic").

## Assumptions still resting on Classic (from the assumptions audit below)
The ones that drive advice now: the alert floor's "questing pays a few gold an hour" (never measured), the leveling
pace, the raid run-up size (mixed with the Dec 1 hotfix), the scarce-material drift (Black Lotus rose 84% in a week),
gathering yields and scarce drop rates (guesses), and farming loops that stop at level 45 in Classic zones. Most of
them are measured by tools that exist and wait for the addon update to sync his loot, fishing, XP and income log.

---

## Appendix A: assumptions carried over from Classic (repository audit)

Read-only audit of /home/user/wowgold. Context: CLAUDE.md, docs/STATUS.md, research/history/forever.md, patterns.md.
Data checks below used the local `datastore/` (house 114 daily rollups Nov 27-Dec 3, owner's gold/level history, client
item table). "Era" = where the number comes from. Sev: high = drives advice or money now; medium = drives a forecast,
reserve or plan that matters within weeks; low = cosmetic, far off, or already fenced by own-data overrides.

Quick numbers from the data branch (house 114, `min_med`, days with >=12-18 h covered):
- Potions +21%, elixirs +22%, herbs +19%, food & drink 0%, "Consumable, Other" (bandages etc.) +18%: Nov 27-30 vs Dec 2-4.
- Item-level <35 gathering mats +7.5% from Nov 28-29 to Dec 2-3 (leather +15%, herbs +17%); >=35 mats +1% (herbs +21%).
- Black Lotus 7.1g (Nov 27) -> 13.0g (Dec 3); Arcane Crystal 13.8g -> 16.1g; Mooncloth flat ~60-65g; Felcloth 6.5s -> 9.5s;
  Small Egg 1s58c -> ~5s (before Winter Veil); Runecloth flat ~5s; Heavy Runecloth Bandage sells for 10s in Forever's client.
- Owner: level 38 (Dec 1-2) -> 39 (Dec 3); gold 10.2g (Nov 27) -> 14.5g (Dec 4), ~0.6g/day, noisy (8.0g to 14.5g).
- Owner's addon log on the data branch has AH events only (post/buy/sold/expired); no loot, fishing, XP or income rows yet
  (installed addon 0.3.0 lacks #16).

### Table (sorted by severity)

| # | file:line | Assumption | Era | Forever data in repo | What in Forever could break it | Sev |
|---|---|---|---|---|---|---|
| 1 | config/settings.yaml:160 (+ plan.py:25-27, DECISIONS Dec 4) | Alert floor 1g while leveling, 10g at 60, justified by "questing pays a few gold an hour at 39" | guess (not measured; Classic feel) | None: income log (#16) not synced; gold history gives ~0.6g/day total, not per hour | Quest gold added to most 48+ quests (Nov 10) raises the 48-59 rate; Forever does NOT convert XP to gold at 60 (lower 60 rate than Classic); 20% harder outdoor mobs (Dec 1) slow questing | high |
| 2 | docs/STATUS.md:8-9 ("reaches 60 around Jan 4", first raid week Jan 12) | ~1.4 days/level at 2.5 h/day from 39 to 60 (~3.5 h a level) | guess / Classic leveling pace (source not in repo: the "Fastest path to raiding" Claude Doc) | 1 level gained in synced history (38->39 Dec 3) | Dungeon XP ~60% of Classic even after the +50% hotfix (dungeon-heavy Classic routes are slower); ~1,000 new quests and new zones change routes; Dec 1 +20% outdoor damage / +10% 50+ dungeons | high |
| 3 | config/priors.yaml:24 (raid_consumable runup 0.30, lead 14, persist 0.5) and :62-63 | Raid consumables run up ~+35% into Dec 9 and settle 50% above | SoD phase launches + Classic 2019 | Partly confirms: potions/elixirs +20% Nov 27-30 -> Dec 2-4 (vs +2% by Nov 29); confounded | Dec 1 hotfix (+25% healing potions/bandages/food, +25% drinks) changes potion demand per fight; world buffs off in raids; Barrow Deeps last 3 bosses gated by Watchers rep (less early full-clear demand); 10/20-man raids need fewer consumables per player than 40 | high |
| 4 | config/priors.yaml:82 (scarce_material drift early -0.02/wk to week 8) + :76 respawn_change | Black Lotus/Arcane Crystal drift down early; spawn buffs crash them -70% | Classic 2019 / Anniversary BL history | Contradicts: Black Lotus +84% in a week (7.1g -> 13g), Arcane Crystal +17% | Mister Graphed sells both at 50g (45g reported with Bartering): ceiling, not floor; raid flasks start Dec 9; Forever's Death Lotus/Natural flasks add a parallel sink | high |
| 5 | config/gathering.yaml:10-14 (yields) | 1.8 herbs/node, 5 nodes/10 min on foot, 8 skins/10 min, 1.2 leather/skin, 30 casts/10 min | Classic (herbs 1-3 per node) / guess | None measured (loot log not synced); farming.py:969-1160 is ready to compare | Profession overhaul; Forever's scarce bonus drops and Bountiful Harvest; zone player caps (Nov 9); riding at 40 roughly doubles nodes/10 min; the plan ranks on these | high |
| 6 | config/gathering.yaml:20-56 (scarce rates 0.08 / 0.05) | Rosecap, Stranglevine, Pristine Leather/Hide/Scale rates guessed ("assumed like Frilled Lichen", "no published rate") | guess (Forever-only items) | None measured | These drive node/skin value ("2-6x the herb alone"); a wrong rate reorders the farm list | high |
| 7 | config/gathering.yaml:73-137 (loops) | Farming loops are Classic zones and Classic skinning spots (wow-professions.com/classic sources); none past level 45 | Classic 2019 | None | New zones (Mount Hyjal, Riverglades, Zephras Isle) and new herbs (Demonsage, Marefoil, Mountain Silversage) shift where 40-60 gathering pays; "a few creatures no longer skinnable" (Nov 17); he levels 40-60 by Jan | high |
| 8 | config/settings.yaml:99 and riding.py:33-38 | Riding-fund income prior 0.4g/day, sd 0.6 | owner's word (Nov-Dec 1) | Own gold history: ~0.6g/day Nov 27-Dec 4; prior weight 7 days | Quest gold at 48+ (he is 39); Dec 1 hotfix; at 40 riding binds on gold (14.5g of 90g), so the date shown depends on this | medium |
| 9 | config/settings.yaml:102 / riding.py:37 | days_per_level 4 | guess ("~10 min a day") | Contradicted by STATUS (2.5 h/day, ~1.4 d/level); history has one level-up so it is now shrunk toward it | Level is no longer the binding gate for riding40 (he is 39); matters again only for riding60 | medium |
| 10 | config/settings.yaml:88-92 | riding60 reserve 1,100g = Journeyman 1,000g + ~100g epic mount | Classic (epic mount bought separately) | forever.md: Journeyman 1,000g sourced; the +100g mount is not | Forever's Apprentice includes the first mount (TBC model); whether Journeyman includes an epic mount is unchecked; Gift of Galloping and Black Market mounts change what "mount" means | medium |
| 11 | config/settings.yaml:83-87 | Dual specialization at 40 for 50g | none cited (Classic had no dual spec) | None | Unsourced; if it doesn't exist or costs differ the goal list is wrong (reserve false, so no money effect) | low |
| 12 | config/priors.yaml:30 + calendar.yaml:31 (resist_fire runup 0.3 x emphasis 1.3) | Fire-resistance goods run up ~+48% into the unlock | Classic 2019 MC/BWL, Anniversary | Contradicts so far: fire resistance goods -3% vs Nov 22-25 (Nov 29 study); patterns.md #5 proposed 0.30 -> still 0.3 | Only Onyxia names fire; Barrow Deeps/Hyjal resistances unknown; 10/20-man raids; STRATEGY.md tells him to sell Firefin/Fire Oil into this run-up | medium |
| 13 | config/priors.yaml:36 (enchanting_mat runup 0.15, persist 0.7) | Enchanting mats run up into raids and stay | SoD/Classic | Mixed: essences/shards up, dusts down after the dungeon cap (Nov 20 study) | Raid disenchants now feed Malleable Essence of Nature and a new BoE supply; crafted tier sets need 14 essences each; Forever's Greater Astral Essence is new | medium |
| 14 | config/priors.yaml:41 (crafted_tier_mat runup 0.2, peak +21 d) + universe.yaml:521 | Tier mats (Mooncloth, Runecloth, Fel Leather, Heavy Thorium) rise after Dec 9 | guess (Forever datamine, not Classic) | Runecloth flat ~5s, Mooncloth flat ~60g, Felcloth +46% | Essence only from Hyjal/Barrow Deeps disenchants; whether it trades is unknown; one crafted piece worn at a time (two with Rousing Seed Pod, Revered Guardians of Hyjal) caps demand | medium |
| 15 | config/routes/tailoring.yaml:14,19 | Mooncloth goal at skill 250; payback priced at 20g / 10g "it will fall as tailors reach 250" | Classic (recipe skill 250; cooldown-product decay) | Contradicts: Mooncloth ~60g Nov 27-Dec 3, no fall; one Forever DB lists skill 230 | Crafted tier sets take 9 Mooncloth each, Mooncloth bags; Forever cooldown 95 h; the payback reads too pessimistic | medium |
| 16 | config/priors.yaml:81 (cooldown_product -0.03/wk) + :80 early_premium | Cooldown products decay as crafters reach them | Classic/SoD | Mooncloth flat, Arcanite heavily traded (wowfah: top gold mover Nov 29) | Tier recipes use Legionite (47 h, Fel Crystal capped at 50g), Mooncloth, Arcanite: raid crafting demand from Dec 9 | medium |
| 17 | universe.py:134-137 + priors.yaml:38,84 | Rare/epic gear req >=55 is "pre_raid_bis", fades -5%/wk and after the unlock | Classic (pre-raid BiS from dungeons) | Gear median +1%/wk, supply +43%/wk (Nov 14-25) | 9 new dungeons, Tier-0.5-style sets datamined (ilvl 55-66), 10-man Barrow Deeps with similar ilvl at 10/20/40: faster replacement | medium |
| 18 | farming.py:40-66 (HERB_SKILL, skinning 5xL, fishing 5xL-75) | Gather skill requirements from Classic 1.12 | Classic 1.12 | None in data; synced rank "decides" but zone/skill gates still filter the lists | Profession overhaul and new herbs/ores (Demonsage, Marefoil, Spectral Iron Ore, Pyrite, Bauxite) fall back to 5 x item level, likely wrong | medium |
| 19 | config/gathering.yaml:139-141, 148..; farming.py:534 (_landing), :681 (0.5 filler) | Fishing min/clean skill (+95), getaway curve, "half the casts land the target fish" | Classic (Blizzard Watch 2019) | None (catch log not synced); Barrens Deviate kept at Classic 30% though players' Forever logs say 59% | Fishing Rack and Bloated Fish loot buffs (Nov 16); Forever fishing ranks; new waters | medium |
| 20 | config/gathering.yaml:173-176 (raid_fish) | Firefin/Stonescale/Oily Blackmouth worth holding for raid potions | Classic 2019 (Blizzard Watch) | Firefin ~20-30c, Stonescale ~1s70c, flat; raid alchemy outputs unproven | Forever recipe changes (Greater Fire Protection world-drop recipe, Elixir of Holy Power from Fire Oil); 10/20-man needs | medium |
| 21 | config/scout_wagers.yaml:43-53 | Small Egg buy <2s40c, target 4s50c by Dec 17 | SoD (eggs 4-8s at Winter Veil) | Already ~5s on Dec 3 (from 1s58c Nov 27) before the event: target met before buy band | Forever's Treats quest confirmed 5 eggs (client calendar), cooking recipe changes Dec 1 (Skywall Souffle takes a Small Egg) | medium |
| 22 | config/priors.yaml:64, 62 (winter_veil_cooking runup 0.0 sd 0.6; holiday_winter_veil 0.30) | Holiday response sizes | SoD/Classic | Eggs x3 already in the run-up (see #21) | Winter Veil start (Dec 15) estimated from client; Pacific server clock assumed (calendar.yaml:45) | medium |
| 23 | crafting.py:84 + static/recipes.jsonl | Classic dataset recipes (1,433 of 3,928) used where Blizzard's API has none | Classic dataset (wow-classic-items) | Forever changed recipes (Dec 1: Pincer Bites, Skywall Souffle, SAF-T Tabs; Nov 11 bags +1 bolt) | Profession overhaul with new materials; craft margins and "make it vs buy it" warnings on those rows | medium |
| 24 | config/universe.yaml:22-38 (caps) | Mister Graphed caps: 5g/20g/50g for 14 materials; Bartering -10% | Forever (sources: Icy Veins, Kami Labs) but per-item prices except BL/AC uncited | BL/AC far under cap; 45g vs 50g unresolved | If a cap number is wrong the wild-cap bet's upside is wrong; caps may be rep-discounted | medium |
| 25 | calendar.yaml:24-35 (raids-dec9 one raid_unlock event) | All three raids treated as one unlock with full demand at once | SoD/Classic | Run-up so far on plan (#3) | Barrow Deeps brooch gate (Watchers rep, Friendly->Exalted line) and Onyxia attunement (Drakefire, UBRS) delay part of the demand by weeks; no hotfix event for Dec 1 in calendar, so the event study can't separate it | medium |
| 26 | calendar.yaml:51 + priors.yaml:55-59 | Hardcore launch ~Jan 20 softens leveling goods 4-5% | Classic Era 2023 / SoD analogs | None | Date undated by Blizzard; Forever's dead HC characters can move to other rulesets (adds Normal supply) | low |
| 27 | priors.yaml:70-72 (ban_wave bot_heavy +25%) | Bot bans cut botted supply 1-2 weeks | Classic 2019 | No ban wave on gatherers since launch | Forever uses economy holds and RMT bans, not gatherer waves | low |
| 28 | priors.yaml:90-92 (weekly_cycle raid_consumable Tue +3%, weekend -2%) | Raid-night weekly cycle | Classic (40-man raid nights) | Comment says neutral until 14+ days; raids not open yet | Tuesday 15:00 UTC reset confirmed; 10/20-man raids spread raid nights | low |
| 29 | plan.py:29-31 (DEPOSIT_RATE 2h 5%, 8h 20%, 24h 60%) | Classic deposit rule | Classic | 8 h confirmed on 9 mails (Nov 27); 2 h and 24 h untested | 1c minimum (Nov 17); any Forever deposit change | low |
| 30 | plan.py:32 (PEAK_HOURS 4-8 pm Phoenix) | Busiest AH hours "in published studies" | retail/Classic studies | post_timing.py study measures the tide on hourly rows | Realmless US houses span time zones | low |
| 31 | crafting.py:23 | Backfill days: ~30% of listings sell a day | guess | API days give sold_lo for Nov 27 on | Only the Auctionator-era (Nov 6-27) rows use it | low |
| 32 | universe.py:127 (consumables <45 not raid), :141 (lowlevel_mat ilvl<35) | Level cut-offs for auto-tags | Classic item levels | lowlevel_mat confirmed: <35 mats +7.5% in 5 days vs +1% for >=35 | Forever's new items (ids 200000+) carry Forever levels; fine | low |
| 33 | universe.yaml:549-556 (E'ko), 852-869 (DM books) | Classic hand-ins (Juju, class books need Pristine Black Diamond) | Classic | Notes say unconfirmed, no raid tag | Low impact; tags already withheld | low |
| 34 | calendar.yaml:159 (DMF "monday_after_first_saturday") vs forever.md ("after the first Friday") | DMF start rule | Forever client table | Dec/Jan/Feb dates agree | The two rules differ in months that start on a Saturday (May 2027: May 3 vs May 10) | low |
| 35 | config/gathering.yaml:66-71 (ranks) | Journeyman 10, Expert 20, Artisan 35 | Forever (Icy Veins) | Consistent with tailoring route | none known | low |

### Testable automatically (against the project's own data)

1. **Raid run-up and the Dec 1 hotfix (#3, #12, #25):** daily/114 by tag: log(min_med) vs a no-raid-tag control,
   Nov 22-25 baseline vs each day to Dec 16; add a `market_rule` event for the Dec 1 hotfix and split food/drink/bandage/
   healing potion (buffed) vs mana potion and elixirs (not named) for a difference-in-differences on Dec 1. The Dec 16
   raid study is scheduled; extending `research/history/scripts/november_events.py` covers it.
2. **Scarce-material drift (#4):** weekly log change of `scarce_material` tags across the 7 houses since Nov 27, against
   -0.02/wk; flag when any tagged item is within 20% of its `caps` value (universe caps).
3. **Lifecycle drifts (#16, #17, lowlevel_mat):** the 2026-11-29 group table (forever.md "Weeks 1-3") rerun weekly
   from daily rollups per tag; propose new `lifecycle_drift_per_week` values through `wowgold research run`.
4. **Gathering yields and scarce rates (#5, #6, #19):** as soon as the addon (#16) syncs loot/fishing rows,
   `farming.yield_stats` (and `catch_stats` for fishing) already computes per-10-minute pace, units per node and scarce drop shares and puts them
   beside the assumed values; a research finding is raised when `differs` and `enough` are true. Barrens Deviate share
   (30% vs 59%) is one of these.
5. **Income and leveling pace (#1, #2, #8, #9):** state/gold_history.json and level_history.json per market day give
   gold/day and days/level now; with the income/XP log, gold per played hour by level band (check 48+ after the quest
   gold change) and the alert floor's "few gold an hour" premise.
6. **Mooncloth / tier mats (#14, #15):** daily min_med and sold_lo for Mooncloth, Felcloth, Runecloth, Bolt of
   Runecloth, Fel Leather, Heavy Thorium Bar, Legionite Bar, and the first appearance of Malleable Essence of Nature on
   any house after Dec 9 (does it trade at all).
7. **Deposit rates (#29):** ledger/events `post` (dur) + `sold`/`expired` mails with `deposit`: deposit / (vendor sell
   x qty) per duration; 2 h posts exist in the log.
8. **Peak hours (#30):** hourly/114 `sold_lo` by Phoenix hour (post_timing.py's "tide" already measures it).
9. **Backfill turnover (#31):** for Nov 27-28 overlap days, Auctionator qty vs API sold_lo per item.
10. **Small Egg / Winter Veil (#21, #22):** daily price from Dec 10 to Jan 2 vs the 0.0/0.30 profiles; the scout card's
    buy band is already above market, so it can never fill: a check that flags scout cards whose buy band sits under
    the 7-day low.
11. **Recipe source (#23):** count crafts/alerts whose best recipe came from `wow-classic-items`; compare with Forever's
    client SpellReagents table on wago (already fetched for cooldowns) to find changed reagents.

Not testable from data (needs sources): dungeon/quest XP rates, riding60 epic-mount cost, dual spec, Watchers rep
sources, Mister Graphed per-item prices, essence tradability, new-zone herb/skin spots.

## Appendix B: Forever vs Classic on the web (sources checked Dec 5)

Method: read research/history/{forever,patterns,sources}.md and config/{universe,calendar,priors,gathering}.yaml,
then checked the web (Blizzard hotfix text via bluetracker.gg/Wowhead blue tracker copies, Wowhead Forever RSS,
Icy Veins, Warcraft Tavern, Kami Labs, ForeverDB, timesaver.gg, conquestcapped, metammo). Every "GAP" was
grepped in config/, research/, docs/ (and src/ where relevant) with no hit. "Datamined" = client data, not
announced. Outside prices were ignored. Blizzard's forum and news pages refuse the fetcher (robots), so hotfix
text was read in bluetracker.gg's copy of the living thread (https://www.bluetracker.gg/wow/topic/eu-en/639885-wow-forever-hotfixes-december-4-2026/).

### Gaps: items not on the list (config/universe.yaml)

Crafted Tier 1 / raid-gated (Dec 9)
- **Elemental Flux**: reagent in Blacksmithing crafted tier (Justice Gauntlets: 3 Malleable Essence of Nature,
  2 Arcanite Bar, 12 Heavy Thorium Bar, 1 Elemental Flux). Datamined, build 1.60.1.71139 via wago.tools
  (timesaver.gg, Dec 3: https://timesaver.gg/blog/wow-forever-artisans-tier). In Classic a vendor good from the
  Thorium Brotherhood vendor (Lokhtos), so likely a vendor-capped input, not verified for Forever. GAP.
- Crafted tier is 72 pieces in 18 sets: Blacksmithing 5 sets/20, Leatherworking 9 sets/36, Tailoring 4 sets/16;
  plus 28 other level-60 crafts (BS 7, Tailoring 6, LW 7, Enchanting 6, Engineering 2), all using Malleable Essence
  (ForeverDB, Dec 1: https://foreverdb.net/article/whats-coming-in-wow-forevers-first-content-update). The repo only
  documents the Tailoring side in prose (forever.md:53-60); Fel Leather, Fel Hide, Heavy Thorium, Arcanite,
  Cured Rugged Hide are tagged crafted_tier_mat, but no line/doc names the BS/LW sets (Justice, Grovekeeper,
  Spiritcaller, Demonheart, Manaflare), the trainer (Aisarra Nightmeadow, skill 300, per conquestcapped Nov 15:
  https://conquestcapped.com/guides/wow-forever/wow-forever-new-recipes/) or the "Unique-Equipped: Artisan's Tier (1)"
  name. Partial GAP (docs, not tags).
- **Onyxia drops/Classic Ony goods**: Scale of Onyxia / Onyxia Scale Cloak, Onyxia Hide Backpack, Mature Black
  Dragon Sinew are absent from the repo. One fan loot page lists the Classic Ony table incl. the Backpack and Sinew
  (https://www.lootguard.de/en/forever/raids/onyxias-lair, no build/date: LOW trust). Blizzard (podcast ep. 9, Dec 3)
  says Onyxia is "not 1:1 from Vanilla" (https://www.wowhead.com/news=384076/blizzard-clarifies-onyixia-encounter-in-latest-wow-forever-podcast).
  Unverified; check after Dec 9.
- Barrow Deeps / Hyjal Summit loot: still "not datamined yet" on the trackers (timesaver.gg raids page,
  build 70959). No tradeable raid material verified beyond Malleable Essence. Nothing to add yet.

Bags and holiday crafts
- **Darkmoon Storage Box**: 14-slot BoE (Unique) bag for 50 Darkmoon Prize Tickets; a bag supply that competes with
  14-slot tailored bags every Faire (Warcraft Tavern Faire guide, undated:
  https://www.warcrafttavern.com/forever/guides/darkmoon-faire/; Icy Veins headline "Damage buff and 14 slot bag").
  GAP (Faire week Dec 7 Mulgore).
- **Red/Green Winter Clothes** (Tailoring 250) and **Winter Boots** (Leatherworking 285): new Forever Winter Veil
  cosmetics, datamined (Kami Labs, Nov 29: https://kami-labs.fr/en/wow-forever/voile-d-hiver-wow-forever/; Winter
  Boots also in metammo's recipe diff https://metammo.com/wow-forever/profession-changes). Tradeability not stated.
  Relevant to the Tailoring alt. GAP.
- New bags/recipes named by conquestcapped (Nov 15) and absent from the repo: Bottomless Reagent Bag, Felblood Soul
  Bag, Light Leather Reagent Bag (metammo; Leatherworking now makes bags), Robes of Fiery Devastation. GAP (check names
  with the client resolver; conquestcapped sells gold, so names only).

Engineering / alchemy / cooking items named in sources but not on the list
- **EZ-Thro Fireproof Fuse** (reagent of Ez-Thro Dynamite II, universe.yaml:749, but not itself listed),
  **Tru-Trigger Frag Bomb** (output of EZ-Thro Tru-Trigger, universe.yaml:616), **SAF-T Tabs**, **SAF-T Copper Bomb**
  (Dec 1 hotfix: their recipes now take Linen Cloth instead of Linen *Cloak*: a demand cut for Linen Cloak that
  forever.md:73 doesn't spell out). GAP.
- **Dimensional Transporter - Mt. Hyjal** (Engineering 300, schematic from Pexmit, 10g), **Loot-A-Rang**,
  **Gnomish Poultryizer**, **Emergency Field Cloak**, goggles (Merchant's Favor schematics) (conquestcapped). GAP.
- **Caustic Smog Potion** / **Disorienting Smog Potion** (Merchant's Favor, PvP-type potions) (conquestcapped). GAP.
- **Plated Armorfish**, **Cookie's Feast** (Cooking; Cookie's Feast recipe drops in Deadmines), **Pincer Bites**,
  **Skywall Souffle** (Dec 1 recipe change), **Formula: Enchant Gloves - Lotus Claw** (Dala Fairmaw). GAP.
- **Deadwood Tribal Beads**: currency for Pattern: Mooncloth Reagent Bag at Dala Fairmaw (conquestcapped). If it
  trades (Classic: Felwood furbolg quest drop), it is an input to a bag the repo already tracks. GAP, unverified.
- **Forged Delivery Receipt**: bought from Uncertified Scribes (Horde: Kurvelk Shadowhoof, The Barrens 49.8,30.0);
  attach to a filled Waylaid Crate to earn Durotar Supply rep instead of Merchant's Favor (Wowhead, Dec 2:
  https://www.wowhead.com/news=383976/earn-azeroth-commerce-durotar-supply-reputation-faster-in-wow-forever).
  Changes the value of a filled Waylaid Crate. GAP.
- Datamined 177 "Enchant [slot] - [effect]" scroll items (ids 273458-273635, incl. 5 necklace enchants and
  Enchant Weapon - Grand Crusader), tagged "PTR only", not shipped as far as known (timesaver.gg, Nov 1/20, build
  70707: https://timesaver.gg/blog/wow-forever-enchanting-vellums). Watch item, not an AH good yet. GAP.

Not gaps (task list items already on the list): Fel Crystal, Stranglevine, Pyrite, dyes (Viridian/Cerulean/Magenta),
Sandpaper, Sulfuric Acid, Greater Astral Essence (a Classic item), Malleable Essence of Nature, Legionite Bar,
Fel Leather, Fel Hide, Heavy Thorium Ore/Bar, Azerothium Bar, EZ-Thro Tru-Trigger, SAF-T Tube, Natural flasks,
Waylaid Crates (17 lines), Sealed Writs, Whimsyfin, Oily Blackmouth, Swiftfeather/Swiftstrike ammo. Star Wood and
Simple Wood are merchant goods (38c / 45s, unlimited; Thick Logs 20g at the same vendors: playnews.gg, Nov 6:
https://www.playnews.gg/en/guides/simple-wood-in-world-of-warcraft-forever-where-to-buy-it-and-what-is-it-used-for):
no AH line needed, but universe.yaml:603 says Thick Logs is capped "if a merchant sells it": that source says one does.

### Gaps: changes the repo doesn't know

High impact
1. **Bloated Fish were probably made worse, not better.** Nov 16 hotfix: "Bloated Fish caught from the Fishing Rack
   effect have had their drop chance increased and their loot tables adjusted accordingly" (Warcraft Tavern, Nov 17:
   https://www.warcrafttavern.com/forever/news/fishing-rack-adjustments-wow-forever-hotfixes-for-november-16/).
   forever.md:83-84 records "better Bloated Fish loot". A Dec 1 player post says the change removed Bloated Fish's
   value and the Rack/Hut now mostly yield greys (https://us.forums.blizzard.com/en/wow/t/fishing-in-wow-forever/2371569;
   player, not blue). The owner fishes daily: measure from his addon log before trusting either. CORRECTION.
2. **Trade Authority rework announced as planned** (podcast ep. 8, Nov 19): designers to make Durotar Supply/Azeroth
   Commerce rep easier and recipes unlock sooner; writ rep bugged; more recipes added to these factions every patch
   (fan summary https://us.forums.blizzard.com/en/wow/t/podcast-8-summary/2422612; Kami Labs Nov 20:
   https://kami-labs.fr/en/wow-forever/factions-marchandes-wow-forever-reputation-recettes/). No date. Would move
   Waylaid Crate and Writ demand and Merchant's Favor recipe supply. GAP (candidate calendar event, unknown date).
3. **Weekly max-level gold quest** "In Demand - ..." (rotating: Blackrock Legal Records, Ancient Elven Curiosities,
   Titan Relics, Plague Records; run three named dungeons; "a bit of gold", Wowhead says up to 100g, players report
   10-25g) (Wowhead Dec 1: https://www.wowhead.com/news=384030/same-weekly-max-level-gold-quest-as-last-week-in-wow-forever).
   A weekly level-60 gold faucet not in forever.md's faucet list. GAP.
4. **A Forever PTR exists in the Battle.net launcher since Nov 30** (replaced the Beta entry; servers not yet
   updated; Blizzard says it is for stability, raids likely not tested) (Wowhead Nov 30:
   https://www.wowhead.com/news=384019/wow-forever-ptr-added-to-battle-net-launcher). The repo has no "PTR" anywhere;
   src/wowgold/wago.py:43 reads only product `wowf`. A PTR build would be the earliest datamine of the spring update.
   GAP (find the PTR product id on wago.tools before wiring it; not verified here, wago.tools blocks the fetcher).
5. **Dungeon XP**: kill XP was 40% of Classic Era at launch, raised 50% on Nov 8/9 to 60% of Classic; quest XP is
   higher than Classic (guided.news, updated Nov 10: https://guided.news/en/news/wow-forever-dungeon-xp-boost-group-fix/;
   Blizzard hotfix Nov 9 "XP awarded for all enemy kills in dungeons increased by 50%"). Explains the questing-heavy
   leveling wave and less dungeon-farmed supply of cloth/greens at low levels. GAP (forever.md has no XP line).
6. **Mixology-like alchemist perk**: an alchemist's own elixirs and flasks last twice as long and are 25% stronger
   (self only; potions unaffected) (Icy Veins Alchemy guide, Sep 29: https://www.icy-veins.com/wow-forever/alchemy;
   Mobalytics, Sep 18). Fewer flasks/elixirs per raid night for alchemist raiders. GAP.

Medium
7. **Biomes**: many items (trinkets especially) gain power by the biome the player is in, ten biomes; meant to make
   raid BiS depend on the zone (Wowhead Dec 1: https://www.wowhead.com/news=384011/all-known-biomes-in-wow-forever-where-to-find-them-how-to-gear-for-them).
   Affects which BoE/pre-raid items are in demand for Hyjal/Barrow Deeps. GAP.
8. Barrow Deeps door: Blizzard (Dec 3) said reputation crafts the key and expects "more than a week"; reputation can be
   sped up somehow (https://www.wowhead.com/news=384066/blizzard-confirms-reputation-locked-bosses-in-new-wow-forever-raid).
   forever.md:39-47 has the Watchers/Brooch reading; the "more than a week" quote and the "can affect it" hint are new.
   Minor GAP.
9. Legendary Taldramir confirmed a **healer** staff, community-forged, deliberately rare (podcast ep. 9, Dec 3:
   https://www.wowhead.com/news=384072/wow-forevers-first-legendary-weapon-confirmed-to-be-healer-staff). Teaser of a
   pirate-themed 10-player raid (https://www.wowhead.com/news=384074/new-pirate-themed-10-player-raid-teased-in-forever-podcast).
   GAP (roadmap notes).
10. Hotfix lines missing from forever.md (all from the living hotfix thread, bluetracker copy above):
    - Nov 5: Zephras Isle trade-supply vendors sell apprentice tradeskill bags (a vendor floor for low-level bags).
    - Nov 10: Swiftstrike Shot and Swiftfeather Arrow are no longer Bind on Pickup (so tradeable: universe.yaml:525-526
      doesn't say); racial vendor mounts are BoP; Arcane Salvager now needs a Runed Golden Rod; Coarse Grinding Stone
      skill-ups extend to 90; Journeyman Campfire Kit needs Cooking 90.
    - Nov 6: Tanning Rack skill requirement lowered to 125 (repo already uses 125).
    - Nov 16: Enchant Boots - Speed from reputation is BoP; Blood Red Bandana drop rate up.
    - Nov 17: Orcish War Leggings recipe granted via an item; Bronze Mace BoE.
    - Nov 23: Obsidian Sentinel loot came back **at reduced value** (Warcraft Tavern:
      https://www.warcrafttavern.com/forever/news/obsidian-sentinel-loot-nerfed-wow-forever-hotfixes-for-november-23/);
      forever.md:98 reads as a fix only.
    - Nov 28: Dire Maul Tribute chest rewards reduced when bosses are reset (Wowhead news=383989).
    - Nov 30: Reagent Economy Legacy talent stops working after death (bug; Wowhead news=384014).
    - Dec 3: Tastyfish schools keep spawning until the Extravaganza ends (more Tastyfish supply on Sundays).
    - Dec 4: Blackmaw Hold's Elder Bloodmane no longer purges buffs; hunter damage down (forever.md:76 has it).
11. **Legacy tree, economic talents not documented** (names from https://warcraft.wiki.gg/wiki/Legacy_System;
    effects from Mobalytics Sep 18 https://mobalytics.gg/wow-forever/guides/wow-forever-all-new-profession-changes):
    Working Overtime (+4% skill-up chance/rank), Bountiful Harvest / Performance Bonus (+20% scarce materials from
    gathering at 5 ranks: gathering.yaml's scarce rates should say whether they include it), Dedicated Study
    (23 h: +1 skill, or 2-4 random Elemental Essences at max skill: a small essence faucet), Luremaster (25% extra fish
    with a lure), Master Chef (10% extra cooking result, 33% longer food buffs), Reagent Economy, Reinforce.
    forever.md mentions only Bartering, Reagent Economy, Reinforce, Dedicated Study by name. GAP (numbers beta-era).
12. Other profession systems in Mobalytics (Sep 18, pre-launch, verify): Blacksmith Repair All; Leatherworking
    saddles (+mount speed) and bags; Tailoring Back Embroidery and Cloth Scavenging (extra cloth from mobs: more cloth
    supply); Enchanting ring enchants and a Shard Transmute (small to large shards: ties Small/Large Brilliant Shard
    prices); Mining "Arcanite Lodes"; Fishing Tackle Box. GAP except shards (universe mentions).
13. Forever Darkmoon Faire: Sayge buffs 2 h, lost at death, 4 h cooldown; world buffs inactive in raids (Warcraft
    Tavern guide). forever.md:24 still says "Monday after the first Friday"; calendar.yaml:159 correctly uses the
    first Saturday (they differ in months whose 1st is a Saturday, e.g. May 2027). Doc inconsistency.
14. Alcaz Prison (level 48-53, Dustwallow Marsh) was written up by Wowhead on Dec 3 as a "new dungeon"
    (https://www.wowhead.com/news=384055/break-into-alcaz-prison-new-dungeon-in-wow-forever); whether it opened that
    week or at launch is not clear from the article. Repo knows only the Alcaz toy (universe.yaml:846). Check.

Checked, nothing new: no Forever client build after 1.60.1.71139 (Nov 26) on ForeverDB's changelog
(https://foreverdb.net/changelog); Hardcore still has no date; Winter Veil Dec 15 (datamined) already in
calendar.yaml:41; Black Market price list still beta-only (50g Lotus/Crystal, 5g Pyrite/Pristine Leather:
https://www.raidmuster.com/guides/wow-forever-black-market-vendor).

### Already covered (brief)
- Dec 1 health/food/drink/bandage/potion +25%, Stamina 15 HP, recipe reagent changes: forever.md:71-76.
- Dec 3 raid times, weekly lockouts, Drakefire Amulet chain, Barrow Deeps entrances: forever.md:33-38.
- Watchers rep, Brooch fragments, rings: forever.md:39-47. Crafted Tailoring tier + Malleable Essence: forever.md:53-60.
- Black Market (Swyndle, Mister Graphed caps, Gift of Galloping, 45g vs 50g): forever.md:16-19,248-252; caps in
  universe.yaml:22-38. Riding 100g/90g, 1,000g at 60, Paladin/Warlock free: forever.md:20-23,218-220.
- Hotfixes Nov 5-25 (deposit, quest gold 48+, bags, Spectral Iron Ore, Seed Hybridizer, motes soulbound, dungeon
  cap 5/h, poisons BoP, AV): forever.md:77-112. Vendor price changes by build: forever.md:114-132.
- Cooldowns (Arcanite 47 h, Mooncloth 95 h, Legionite 47 h): forever.md:134-141.
- Healing potions moved to First Aid, Discolored Healing Potions, Merchant's Favor recipes (Grizzly, Major Frenzy,
  Mender's, Spellblasting), smoothies, Sage's Tea, Sweetpaw Jam: universe.yaml (grep).
- Camp objects and parts, Natural flasks (Hyjal-only), forever materials, Waylaid Crates, Sealed Writs, scarce
  materials and their gathering rates: universe.yaml:41-618, gathering.yaml.
- Hardcore (no date), spring/summer 2027, Winter Veil Dec 15, DMF schedule, weekly reset: calendar.yaml.
- Linked auction houses, gold-buying enforcement, Blackmaw exploit: forever.md:108-112,235-247.

### Feeds worth adding (verified)
None newly verified. The sandbox's egress proxy refuses direct HTTP to these hosts (403 policy), and the fetch tool
is blocked by robots.txt or errors on the candidates, so no feed could be fetched and confirmed:
- Wowhead Forever blue tracker: the HTML page https://www.wowhead.com/forever/blue-tracker advertises
  `https://www.wowhead.com/forever/blue-tracker?rss`. Not confirmed (the fetch returned HTML). Test it from the
  collector before adding.
- Icy Veins: no RSS for Forever found; it offers a Discord-follow news channel only
  (https://www.icy-veins.com/icy-veins-news-discord-webhook). Not a feed.
- Kami Labs (kami-labs.fr/feed/): robots-disallowed for the fetcher; WordPress site, a /en/feed/ probably exists.
  Not verified. Its patch-notes index (https://kami-labs.fr/en/patch-notes-wow-forever/) is current (Dec 4 entry).
- ForeverDB (datamined client diffs per build, Forever-only): no RSS; pages https://foreverdb.net/changelog and
  https://foreverdb.net/whats-new. Worth a manual check per build (the repo's wago sync already detects builds).
- PatchBot (patchbot.io) mirrors the Blizzard hotfix thread; Discord only, no RSS. Redundant with the thread RSS.
- Blizzard Watch site-wide feed https://blizzardwatch.com/feed is listed by feedspot; the repo's tag feed is narrower.
  Not fetched.
