# Forever API notes (as of 2026-11-27)

Blizzard has not documented Forever in the developer portal; these facts come from community probing and are what
the code relies on. If something breaks, re-check the sources first.

- Namespaces: `static-forever-{region}`, `dynamic-forever-{region}`, `profile-forever-{region}`. The static namespace is
  versioned behind the scenes (`static-1.60.1_70399-forever-us`); request the short name.
- No realms: `/data/wow/ruleset/index` lists rulesets **1 PvP, 2 Normal, 3 RP, 4 Hardcore, 15 RP-PvP**.
- `/data/wow/ruleset/{id}/auctions/` **needs the trailing slash** (404 without it). Every ruleset lists the same 15
  houses; a house's data is the same whichever ruleset you query.
- Houses: Alliance 110 PvP, 111 Normal, 112 HC, 119 RP, 123 RP-PvP · Horde 113 PvP, **114 Normal**, 115 HC, 120 RP,
  124 RP-PvP · Blackwater (neutral) 116 PvP, 117 Normal, 118 HC, 121 RP, 125 RP-PvP. (No 122.)
- Items: `/data/wow/ruleset/{id}/auctions/{house}`; commodities: `.../{house}/commodities` with
  `{id, item{id}, quantity, unit_price, time_left}`. Refreshed about hourly; `Last-Modified` is honored.
- Static: items, item search, professions/skill tiers/recipes work; spells and creatures 404; journal empty.
- Profile: characters by `first-last` lowercase name, no realm segment.
- Not available: realm/connected-realm index, WoW Token (Forever has no token), PvP seasons.

AH rules (game): faction houses take **5%** (measured on his sale mails), Blackwater **15%** with 5x deposit (guide, conquestcapped: unchecked); minimum deposit 1c since Nov 17
(US); durations 2/8/24h; buyouts only; commodities fill cheapest first and **newest first at equal price**; seller gold
arrives after ~60 minutes. Black Market: Madam Swyndle auctions rare items; **Mister Graphed** sells Scarce materials,
Black Lotus and Arcane Crystal at fixed prices with no limit (Bartering legacy perk: -10%).

Client: interface **16001** (patch 1.60.1), folder `_forever_`, TOC suffix `_Forever` (alias `_Camelot`); modern
(12.x) addon API with Midnight-era restrictions (combat data), AH/bag/mail APIs unaffected.

Sources: wowdb.dev/forever-api · Blizzard API forum threads 60334 and 60822 (Erorus' house map) ·
conquestcapped.com Forever AH and Black Market guides · warcraft.wiki.gg WoW_Forever and Patch_1.60.1/API_changes.
