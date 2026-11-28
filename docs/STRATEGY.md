# Strategy: where the edge comes from

## The thesis
Only a few hundred to a thousand items in Forever really move gold. Their prices are driven by things that are
**scheduled** (raid unlocks, holidays, patches, weekly resets) or **structural** (cooldowns, scarce materials with a
Black Market ceiling, leveling demand that fades as the population reaches 60). Most sellers price off the last scan.
Few players hold inventory for weeks, and almost nobody keeps score of their own predictions.

So the edge is not speed (Forever's megaserver AH is crowded with goblins and bots) but **foresight plus memory**:
1. **Calendar × priors.** Each item carries demand tags; each event type has a tag response (run-up, peak,
   persistence). Forecasts say what an item should be worth around the next event and when to sell.
2. **Score everything.** Forecasts are logged and graded; every suggested bet is paper-traded. After each event the
   event study measures what really happened per tag. That turns the next raid tier from a guess into a measurement.
3. **You stay in charge of assumptions.** Research updates propose changes with evidence; you accept or ignore.
   The decision log becomes a record of which kinds of evidence you trust.
4. **Own data, kept forever.** Most trackers keep 30 days; we keep the hourly book of every item for good, and the
   addon adds the one thing nobody else has: your own fills, holdings and cooldowns.

## The launch cycle (prior, to be measured)
- **Weeks 0-6 (now):** materials for leveling and professions are expensive and falling as supply catches up;
  cooldown products (Arcanite, Mooncloth, Cured Rugged Hide, Refined Deeprock Salt) carry an early premium that decays
  as more crafters reach the cooldowns.
- **Raid unlock (Dec 9):** consumables and their reagents run up in the 1-2 weeks before, peak around the unlock,
  then settle **above** the old level because raiding is weekly. World buffs don't work in raids, so consumables carry
  the whole buff load. Fire resistance is called out for Onyxia. Natural flasks only work in the Hyjal raids.
  GDKP is banned, so raid gold flows into consumables, repairs, enchants and BoEs rather than loot auctions.
- **Between tiers:** pre-raid BoEs drift down as raid loot replaces them; gold supply grows as more players farm at 60.
- **Spring/Summer 2027:** new raids repeat the pattern (smaller); the summer profession update moves profession mats.
- **Hardcore (winter):** a separate economy; on Normal it may pull some players away.
- **Ceilings:** Mister Graphed sells Black Lotus, Arcane Crystal and the Scarce materials at fixed prices with no
  limit, so their upside is capped (Black Lotus at 50g, 45g with Bartering).

## Dec 9 playbook
- **Hold, then sell into the run-up:** fire-resistance inputs (Small Flame Sac, Firefin Snapper → Fire Oil → Fire
  Protection Potion; Elemental Fire + Dreamfoil → Greater Fire Protection Potion), raid elixirs/flasks and their herbs.
  Start listing 1-2 days before the unlock; don't hold past the peak.
- **Farm targets** (your professions: herbalism, skinning, fishing, cooking): anything tagged `raid_consumable` or
  `resist_fire` is worth holding for Dec 7-9 rather than dumping now; leveling materials are better sold promptly.
- **Play money:** small positions in liquid consumables whose forecast peak clears 15% after the 5% cut.
- **Don't buy during the rush** (Dec 8-10): that's when we sell.
- **After:** the event study will say which tags overshot or undershot. That's the payoff of this first event.

## Risk rules
- Mount first. Play money only (5g, ≤1g per bet, ≤25% wild) until the paper record earns more.
- Never size above ~3 days of an item's sales.
- Liquidity beats margin: an item that doesn't sell is a loss in slow motion.
- Every bet states how it would be wrong (`invalidation`); when that happens, exit.
