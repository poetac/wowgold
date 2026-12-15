# When and how to buy the Tailoring 1-230 materials (Dec 15, 2026)

The question (coordinator, Dec 15, for the owner's agreed plan in `README.md`): the full shopping list at current
prices, what is forecast to get cheaper or dearer this week, what to buy early and what on the day, what he already
holds, and how much gold he needs on the day he drops Skinning.

**Answer: buy on the day, in the evening, in two trips.** Nothing on the list is trending, and nothing is worth buying
early with gold he doesn't have yet: the cloth has sat within a few percent for three weeks, thousands deep, and the
forecast has not beaten "today's price" on it. Three things are worth acting on:

1. **Mageweave and Silken Thread are high right now** (Dec 14 evening: Mageweave 5s 60c-5s 80c against a usual 5s 05c;
   Silken Thread 6s against 4s 80c). Buy them at or under the "good at" price below, not before.
2. **Evenings are a little cheaper.** 8 PM to 2 AM Phoenix time the cloth's lowest listing runs 2-4% under the day's
   median, 10 AM to 4 PM 1-4% over: about 1.7g on this list.
3. **Split the route into two trips.** Trip 1 (1-205, the day he drops Skinning) needs about **21g** cash. Trip 2
   (205-230, Runecloth Belts) needs about **24g**, and can be bought any day before the first Mooncloth: the belts are
   crafted anywhere, the Mooncloth pattern is bought in Everlook before the skill is reached, and every Runecloth he
   loots in Felwood comes off it. In one sitting the route needs about **44g cash at its peak** (48g with the
   pattern and 2 Felcloth), because the disenchanted belts return dust, not gold, until it sells. The 40g switch
   trigger (`capital.goals.tailoring_switch`) covers trip 1 with room to spare; it does not cover both trips in one
   sitting unless the belts go to a merchant (about 8g less back).

**Keep every cloth he loots** from now to the switch (he sold 33 Mageweave and 14 Silk on Dec 13).

## The list (house 114, median of the hourly lowest listing, market days Dec 12-14; Dec 14 is 14 hours)

He holds 157 Mageweave, 2 Bolts of Mageweave, 43 Silk and 2 Bolts of Runecloth (bags, Dec 14 21:25 UTC; bank and
mail hold none of the route's goods). The quantities are the agreed route (trainer's Long Silken Cloak; `opt.py` with
`TL_EXCLUDE='Azure Silk Cloak'`).

| item | route needs | to buy | usual (p50 Dec 1-14) | good at (p25) | spike over (p90) | Dec 14 evening |
|---|---|---|---|---|---|---|
| Silk Cloth | 815 | 772 | 1s 95c | 1s 88c | 2s | 1s 98c |
| Mageweave Cloth | 405 | 238 | 5s 05c | 4s 84c | 5s 64c | **5s 77c** |
| Silken Thread | 135 | 135 | 4s 80c | 4s 67c | 5s 60c | **6s** |
| Linen Cloth | 570 | 570 | 22c | 20c | 26c | 21c |
| Wool Cloth | 55 | 55 | 1s 98c | 1s 85c | 2s 23c | 1s 83c |
| Fine Thread, Mana Potion, Heavy Silken Thread, Heavy Leather, Elixir of Wisdom | | | | | | about 2g together |
| *trip 2:* Runecloth | 303 | 293 | 4s 95c | 4s 77c | 5s 17c | 5s |
| Rune Thread | 16 | 16 | 44s 49c | 44s 39c | 45s 25c (vendor 50s) | 44s 89c |
| Felcloth (first Mooncloth) | 2 | 2 | 85s | 69s | 1g | 84s (60s-1g within Dec 13-14) |

Coarse Thread, Blue Dye and Red Dye come from the trade supplies vendor (about 0.4g). Depth is no issue: the largest
buy (772 Silk) is under the 1,261 Silk listed within 5% of the lowest; Mageweave, Runecloth and Silken Thread the same.

Trip 1 buys about 38g of goods with the holdings taken off, plus about 7.4g of ranks and recipes (Artisan 5g in Tarren
Mill), and the cloaks and leggings sold to a merchant as he goes return about 25g inside the sitting: **peak ~21g**.
Trip 2: about 21.7g of Runecloth and Rune Thread plus 2g of recipes; the belts disenchant to about 17g of dust that sells
over the next days. At "usual" prices instead of Dec 12-14, the whole route is about 1-2g cheaper.

## What the forecast says, and how much to trust it
The v3 forecast (Dec 14 18:28 UTC) leans down on every cloth: Mageweave 5s 49c tomorrow -> 5s 26c in a week,
Runecloth 5s -> 4s 69c (a Winter Veil and raid driver), Rune Thread 44s -> 43s, Felcloth 71s -> 61s. Its own score so
far on these goods (learn/scores, Dec 1-14) is worse than "the price stays where it is" at every horizon: 7 days out,
Runecloth 15.5% mean error against 3.4% for no change, Mageweave 6.4% against 3.4%, Silk 3.9% against 0.9%. So the
week's plan uses today's price and the usual spread, not the forecast's dip. The dashboard's Shopping page now carries
this list (`config/shopping.yaml`, `tailoring-230`) and will say "wait" on those forecast dips; its useful call here is
**"Not today: a spike"** (set at 10% over the usual lowest listing for this list), which caught Silken Thread, Mana
Potion and Heavy Leather on the evening of Dec 14.

## How it was measured
- Prices: `scripts/prices.py` with the window set to Dec 12-14 (Dec 14 provisional from the hourly files, 14 hours),
  then `opt.py 1 230 de 6,5 0.4` with `TL_EXCLUDE='Azure Silk Cloak'` (69.8g bought, 47.7g back, 22g net: the same
  route as `README.md`, a little dearer for Mageweave).
- Cash: `scripts/cash.py` walks the route in order, uses what he holds first, spends merchant returns again in the
  sitting and counts disenchanted pieces as no cash.
- Timing and the "good at" limits: `scripts/timing.py` (hourly lowest listings Dec 1-14, house 114, Phoenix hours).
- Holdings: the addon's last sync (ledger/inventory.json on the data branch).

## Red team
1. Two weeks of hours is short for an hour-of-day pattern; the evening edge (2-4%) is the same size as day-to-day
   noise. It costs nothing to follow, so it stays a habit, not a rule.
2. Mageweave's jump on Dec 14 came with supply falling from 9,300 to 2,300 listed in four hours, then refilling to
   11,000 at 5s 60c-5s 80c. His own buy of 110 at 18:24 UTC was a small part of it. It may be a new level rather than a
   spike: if it is still over 5s 40c on the day, buy the 238 anyway (about 1.5g more than at the usual price).
3. The route's skill-up odds and recipe list are the ones in `README.md`, with its red team.
4. The Runecloth he loots in Felwood is not measured (the addon's loot log is empty); treat it as a bonus.
