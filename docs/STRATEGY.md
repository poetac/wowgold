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

## Dec 9 playbook (revised Nov 28 with research/history/)
- **Starting point:** no positions (the owner has made no bets yet). Everything below is a candidate, sized with
  play money, and paper-traded either way.
- **Don't buy raid consumables while they fall:** on Horde Normal they were dropping ~8% a week with supply up ~50%
  a week (Nov 14-25). Buy only once the 7-day trend flattens; the screener already refuses falling knives.
- **Sell into the run-up, not after:** fire-resistance inputs (Small Flame Sac, Firefin Snapper -> Fire Oil -> Fire
  Protection Potion; Elemental Fire + Dreamfoil -> Greater Fire Protection Potion), raid elixirs/flasks and their
  herbs. In Classic the announcement moved prices more than the date, and Forever's date is old news, so expect a
  smaller, later bump than the old prior: list 1-2 days before the unlock and don't hold past it.
- **Farm targets** (herbalism, skinning, fishing, cooking): your own `raid_consumable` / `resist_fire` mats cost
  nothing to hold until Dec 7-9. Low-level herbs, fish and cloth have been rising since mid-November (Peacebloom x3),
  so don't dump them; mid-level leveling mats are the ones to sell promptly.
- **Play money:** small positions in liquid consumables whose forecast peak clears 15% after the 5% cut.
- **Don't buy during the rush** (Dec 8-10): that's when we sell.
- **After:** the event study will say which tags overshot or undershot. That's the payoff of this first event.

## After the unlock (Dec 11 reading, `docs/notes/raid-launch-2026-12-11.md`)
- **What held:** healer elixirs, mana potions, flasks and flask herbs rose 35-90% and sell more than before; cooldown
  products (Mooncloth, Arcanite, Cured Rugged Hide) fell 20-42%; Black Lotus stayed at its cap.
- **What did not:** raid fish, fire resistance goods and leather did not lift. Don't hold them: sell as caught.
- **Writs:** the Dec 8 hotfix made Craftsman's Writs one-time quests; writ wagers are lost.
- **The raid kit** (shopping list, after riding) costs about 50% more than on Dec 5; buy in the forecast's window
  (Jan 8 to 11) and plan 35-40g for the core. _Dec 25: the core has since halved (the Dec 17 herb hotfix); buy it
  the week he first raids, not early (`research/studies/2026-12-25-gold-to-raiding.md`; the coach page prices it
  every run)._

## Your ten minutes (the farm planner, Nov 28)
_Dec 25, 2026: written when he gathered herbs and leather and saved for riding. Riding was bought Dec 12; Herbalism
(Dec 14) and Skinning (Dec 23) are dropped for Enchanting and Tailoring. Of the gathering below only fishing is
still his; his income before 60 is questing, dungeons and the Mooncloth cast every 95 hours
(`research/studies/2026-12-25-gold-to-raiding.md`)._
- **Gathering is the income; bets are optional.** Every day starts with one AH batch and one farming loop with a
  place, ranked by gold per minute. Wagers only when minutes are left and the War Chest is open.
- **Scarce bonuses change what's worth picking.** Any node or skin can also drop a scarce material (Icy Veins).
  Frilled Lichen (~34s) comes from 4-20% of low herb nodes (Kingsblood, Grave Moss, Stranglekelp, Wild Steelbloom...),
  which makes those nodes worth 2-6 times the herb alone; Rosecap from Liferoot to Purple Lotus; Pristine Hide from
  mobs around 26-45. Node and skin values include the expected bonus at today's price (config/gathering.yaml, with
  sources; yields are estimates until measured).
- **Sell as you go while saving for riding.** Hold only for an event-driven peak within 14 days and +25%; a slow
  trend is named a trend, never a reason to wait. His own supplies (water an innkeeper sells, potions usable at his
  level, poles, lures, the knife) are kept, and the AH has to beat a merchant by 10% and 5c.
- **Fishing is the relaxed income**: the best safe spot for his skill, raid fish kept for the sell window before the
  raid (Firefin Snapper, Stonescale Eel, Oily Blackmouth), junk catches vendored, and an honest per-10-minute
  comparison with skinning and herbing.
- **Alerts must be worth his time:** 50s or more to him, or something he gathers; unconfirmed Classic vendor prices
  and buy-and-relist ideas nobody is buying are quiet lines.

## Risk rules
- Mount first. The War Chest (play money: 25g, ≤5g per bet, ≤25% wild, since Dec 14) is **paused until he says
  `goal done warchest_go`** (CLAUDE.md rule 2; it was paused until riding, Nov 28 to Dec 12, and again from Dec 15):
  every card is paper-traded meanwhile, so the training dummy keeps learning.
- Never size above ~3 days of an item's sales.
- Liquidity beats margin: an item that doesn't sell is a loss in slow motion.
- Every bet states how it would be wrong (`invalidation`); when that happens, exit.

## Reagent watch (costpush.py)

Every recipe is mapped both ways: product -> recipes -> reagents (intermediate goods roll up two levels: ore -> bar ->
armor; vendor reagents at their fixed price) and reagent -> the products that use it, with its share of each product's
crafting cost. Each product's crafting cost is priced every market day from the same daily rows as everything else,
and changes are only measured within one price source (Auctionator scans or the API: never across the switch).

Two ideas, both measured on our own history before they change anything:
- **Cost push:** a product whose reagents got dearer while it lagged may catch up (crafters stop when crafting loses
  money, supply thins). The Reagent watch lists liquid products whose reagent cost rose 10-100% over 3 days (and was
  still up the day before, so one odd scan can't do it) while the product stayed flat, with the reagents that moved
  and the crafting margin. Until the study proves it, the rows are hints with no expected gain.
- **Demand pull:** a product that jumped (a raid flask) bids up its reagents. "Your mats" lists the herbs, skins, fish
  and cloth you gather whose products jumped 15%+ while they haven't followed yet.

**The study** (`costpush.study`, re-run by every research update): the gapped design (everything known by day t-1
explains the move from day t on, so one day's measurement noise can't sit on both sides), a pooled regression with
product fixed effects (and a two-way version with day effects), day-clustered errors, an event study (cost jumps of
15%+ against same-day lookalikes), an out-of-sample check (fit on the first 60% of days, rank the rest), the reverse
direction, and subsets (consumables, equipment, trade goods, raid-tagged, liquid/thin, crafting at a loss).

First reading (Nov 6-27 scans, 1,207 crafted items, 14 usable days): **not supported yet.** The cost effect is
slightly negative to slightly positive depending on the price measure (-0.12 to +0.08 over 3 days, every 90%
interval spans zero), the event study is flat, and out of sample it ranks nothing. Scans are noisy: daily changes
correlate at -0.36 (products) and -0.29 (costs), so only about 54-68% of a 3-day change is real, which shrinks any
slope by that much and makes a genuine effect hard to see in two weeks of data. The reverse direction is the one hint
of something: reagents rose about 2% more than lookalikes in the 3 days after their product jumped 15%+ (90%
interval +1.0% to +3.7%), though the regression version isn't significant. The weekly research update re-runs the
study on API days (far less noisy) and proposes `forecast.cost_push` only when the effect is positive in the
regression, the event study and out of sample: then the expected catch-up is added to those items' forecasts (and so
to their wagers). Until the owner accepts that, no forecast uses it (rule 5).
