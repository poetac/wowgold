# The order of his buys before the raid date (Dec 19, 2026)

**Question** (owner, Dec 19: "keep rolling with the research, fixes, updates, analysis"). The gold scoreboard of
Dec 18 set about 138g of buys before Jan 12 against the 21g his net pace reaches. What is a realistic order: what
to drop, what to defer, does the Tailoring switch still pay, and where do the cheap Legacy points go?

**Data.** His auction log, gold history, Accountant Classic and the synced bags and bank (data branch of Dec 19,
07:09 UTC); house 114's daily file to Dec 17; `wowgold profession` for the profession costs. Script:
`research/studies/gold_order.py` prints every number below. Class training fees are a guide's, not his bill.

## Findings

1. **The gap is buying, not earning.** Since riding (market days Dec 12-18) his auctions brought **47.6g** net and
   he bought **75.7g** there (93 purchases; the "Auction won" mails he opened confirm 66.1g of it): 23.1g of
   potions, elixirs and food, 22.1g of trade goods (the Enchanting climb to 200, 110 Mageweave), 8.4g of bags,
   8.4g of wagers sold again, 13.7g of the rest. Outside the auction house the same days paid about 50g. The
   scoreboard's "-5g since Dec 12" is all of that netted.
2. **He holds 42.8g of goods against 2.6g of gold.** 10.7g is supplies inside his kits, 8.4g is cloth the
   Tailoring list needs, and **20.2g is supplies beyond his kits**: 4 Cleric's Elixir, 5 Superior Mana Potion and
   10 Sage's Tea bought ahead for raids, 9 Frost Protection Potion and Lesser Mana Oil left from wagers, 5 armor
   kits. The plan called every one of them "you can use it at your level" and never offered them for sale.
3. **The Tailoring switch pays, and nothing else on the list does.** Tailoring 1-230 is 30.2g net today (after
   44g of crafts sold to a merchant), about 37g with the pattern and the first Felcloth. One Mooncloth nets
   **43.0g** (Mooncloth 46.99g less the cut, Felcloth 84s each): the first cooldown pays the switch back, the
   second does at half the price. Mooncloth fell 60g to 48.6g in the week to Dec 10 and has held 46-52g since.
   **Each day the switch slips costs about 10.9g.** First Mooncloth on Dec 28: four cooldowns and about 172g by
   Jan 12 (83g at half price); on Jan 5: two and 86g.
4. **The switch does not need 40g at once.** Crafted in batches of ten and sold to a merchant as he goes, the
   purse's lowest point is 10.1g by skill 171, 19.0g by 205 and 33.0g by 230. 1-205 can be done the evening he
   holds about 19g; the last 25 points (Runecloth) and the pattern need about 18g more.
5. **Class training is smaller than 60g if he trains what he heals with.** A guide's fees for 48-60: every rank
   116g, the healing ranks 58g; to 58, 88g against 41g; to 52 (where his pace gets him by Jan 12), 38g against
   24g. A second guide prices the same ranks a third lower. A guess until his bill at 48.
6. **The buys come due with the levels, not with the date.** At the 8.7 hours a week Accountant Classic measured,
   60 is forecast for Feb 19 and his level on Jan 12 is 53. The raid kit (20.5g core) and the ranks from 54 up
   are not due by Jan 12 at that pace. If he plays the 21.7 hours a week the raid date needs, those hours also
   earn: about 1.2g to 2.3g a logged-in hour (live Accountant days, 3.8 hours; Dec 11-13, 24.6 hours), so 77
   hours to 60 pay about 90g to 180g before Mooncloth.
7. **Legacy points.** Enchanting 225 is 3.05g (200-225, no new rank) and one point. Tailoring 150 on the mage is
   2.6g, but the priest's switch passes 150 and 225: the same two points, already inside the switch's cost.
   Enchanting 225-250 is 8.5g with the Artisan rank and gives no point before 300.

## The order

1. Sell the supplies beyond the kits (about 11g by the plan's count with the raid list held back, 20g at the
   floor) and buy nothing from the auction house but the switch.
2. The Tailoring switch: 1-205 at about 19g in hand, then the pattern in Everlook and 205-230.
3. Class training as the levels come, healing ranks only.
4. From the first Mooncloth: Enchanting to 225 (the Legacy point), then supplies as the kits ask.
5. The raid kit's core when his pace reaches 58 by the raid date.

Deferred past the raid date: Enchanting 225-250. Dropped: the raid kit's extras until Mooncloth pays for them;
Tailoring 150 on the mage; auction house gear (3.8g on four greens of +6 to +8 healing since Dec 14).

## What changed in the code (this PR; his gold goals, so it waits for his word)

- `capital.goals.gold.budget`: the order above. A line can be a sum by level (`levels`: class training, counted
  to the level his pace reaches by the date, `plan.level_by`) or wait for a level (`from_level`: the raid kit at
  58). What waits is listed as waiting, not added to the sum.
- The gold step names the supplies he holds beyond his kits and their worth (`plan.spare_supplies`), and says
  what the auction house brought and took over the scoreboard's days (`plan.auction_flow`).
- `config/shopping.yaml`: the raid list waits for `tailoring230` (it said "Buy now" for 28g on Dec 19).

On Dec 19's data the gold step reads: "Before Jan 12 your buys come to about 67g: the Tailoring switch 40g, class
training to 52 24g (a guess), Enchanting to 225 3g 5s. Your gold hasn't grown this week, so it is about 2g 59s by
then: not enough for the Tailoring switch yet; all of it needs about 2g 59s more a day. The supplies you hold
beyond your kits would sell for about 11g (4 Cleric's Elixir, 9 Frost Protection Potion, 5 Superior Mana Potion
and 7 more). Waiting for level 54: class training 33g (a guess). Waiting for level 58: the raid kit's core 21g.
About -84s 75c a day since Dec 12. Your auctions brought 47g 63s and you bought 75g 73s there."

## Not measured

- Class training fees: two guides (outof.games, method.gg, read Dec 19) that disagree by a third.
- Mooncloth at Tailoring 230, a 95-hour cooldown, the pattern bind on pickup from Qia in Everlook and a moonwell
  to craft at: guides (wowforeverdb.net) and the recipe table of Dec 14, not his own client. The pattern has never
  been listed on any of the seven houses.
- Gold a logged-in hour in the 50s: no level played yet.
- The live questing line rests on 3.8 hours.
