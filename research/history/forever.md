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

## Raids and roadmap
- Dec 9, 2026: The Barrow Deeps (10 players, 8 bosses), Hyjal Summit (20, 13 bosses), Onyxia's Lair (40; needs the
  Drakefire Amulet; the only published prep hint is fire resistance). Group loot. New tier sets and an unrevealed
  legendary reward (timesaver.gg; expcarry; Warcraft Tavern; magicgameworld).
- Hardcore ruleset: "sometime after launch", shown in the winter slot, no date (Blizzard launch post via
  timesaver.gg).
- Spring 2027: two raids (10 and 20 players), two dungeons, new area and quests, a legendary questline, PvP
  season refresh. Summer 2027: a revamped iconic raid, a new raid, two dungeons, world content, PvP refresh,
  profession and Legacy system updates (Icy Veins, conquestcapped, esports.gg). Blizzard Watch, reasoning from
  past Classic cadence, guessed early March and late May/early June.

## Hotfixes that touch the economy
- Nov 5: every listing cost at least 1 silver deposit (Wowhead via timesaver.gg).
- Nov 9: player caps lowered in crowded zones, more so on PvP (Warcraft Tavern).
- Nov 10 (live Nov 17 for the AH part): minimum deposit 1 copper; gold added to most quests of level 48+; Forever
  does not convert XP to gold at level 60 (Blizzard forums; patchbot; IGGM on the delay).
- Nov 11: some Tailoring bags made cheaper/larger; Nov 16: Fishing Rack lures for everyone and better Bloated Fish
  loot (Warcraft Tavern).
- Nov 17: Spectral Iron Ore (new in Forever) spawns more often and can be tracked; a few creatures that shouldn't
  be skinnable no longer are; no auction house, Fishing, Cooking or Tailoring changes (Warcraft Tavern). No later
  hotfix posts found as of Nov 28.

## Profession cooldowns (Wowhead's Forever data, via timesaver.gg, Nov 12)
- About an hour shorter than Classic: Transmute: Arcanite 47 h, Mooncloth 95 h, Salt Shaker 71 h, the essence
  transmutes 23 h; Iron to Gold and Mithril to Truesilver dropped to 1 h. New: Transmute: Legionite (47 h) and the
  Legacy perk Dedicated Study (23 h). `crafting.COOLDOWN_HOURS` uses these.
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
