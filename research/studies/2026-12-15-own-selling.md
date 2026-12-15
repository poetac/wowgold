# What actually sells for him: his own auction results per item (Dec 15, 2026)

**Question.** Per item he lists on house 114: how much of what he posts sells, how fast, what expiries cost in
deposits, and what a listing nets. Then which items are worth listing, at what price against the lowest listing, and
which go to a merchant. The play plan for Dec 15 tells him to post Frost Protection Potions, Long Elegant Feathers and
Soul Dust; earlier notes said the Chromatic Resistance writs "sell slowly".

**Data.** His addon log on the data branch up to the newest save (04:53 UTC Dec 15): 411 auctions from 247 posts,
Nov 28 to Dec 15, each read to its end by `selling.auctions` (the Bags page's own reading: posts, the game's auction
ids, sale, expiry and cancel mails, his ids in the hourly snapshots). Deposits come from his own sale mails or the
game's rule. Prices come from house 114's hourly snapshots: the lowest listing at most 90 minutes before each post, and
the last 7 market days for the plan's items. His "buy" rows give what he paid. Script:
`research/studies/own_selling.py` (derived numbers only). Not used: Auctionator's posting history from before Nov 28
(it has no ends), and Accountant Classic (not on the data branch until PR 132 merges; its auction lines would repeat
the mail log). The Auctionator fix in PR 131 doesn't touch any of this. It mends the daily price import, and these
prices come from the hourly Blizzard snapshots.

## Findings

**1. Almost everything he lists sells. The writs are the exception.** Leaving out the two Craftsman's Writs, 207 of 235
finished listings sold (88%), 19 expired and 9 he cancelled. The writs were 173 of the 411 listings, and only 19 sold,
all for 1c to 48c.

**2. Expiries cost him almost nothing.** Deposits lost on everything that didn't sell came to **1.03g in 17 days**.
0.40g of that was one Golden Pearl, and the 173 writ listings lost under 1s together. The cost of a listing that fails
is his time, not the deposit.

**3. Pricing at the lowest listing is right, and undercutting buys nothing.** Sell-through of commodities by where his
price stood against the lowest listing (writs left out):

| his price | sold / finished | |
|---|---|---|
| under the lowest (more than 1%) | 60 / 64 | 94% |
| at it (within 1%) | 45 / 47 | 96% |
| up to 25% over | 52 / 57 | 91% |
| 25% or more over | 11 / 14 | 79% |

The lowest listing in a snapshot can be up to an hour old, so "over" often means a price the market had already moved
to. Still, listings up to 25% over the snapshot's lowest sold about as well as listings at it. Gear is too small a
sample for this (12, 9, 1 and 5 listings in the four bands; 92% sold under the lowest, 67% at it).

**4. Time to sell.** For gear, the game reports the minute an auction leaves his list. Gear that sold went in a median
of **22 minutes** (quartiles 2 minutes and 1.6 hours, 29 sales). For commodities that minute is no sale time: of the
five commodity listings the hourly snapshots followed by id, three were still up one to two hours after it. Their
time comes from the sale mail instead, which only bounds it: a median of **at most 3.2 hours** (quartiles 0.2 h and
24 h, 175 sales). The bound is loose because he opens the mail when he is next at a mailbox.

**5. Where the money came from.** 85.7g of sale money after the cut in 17 days, from 135 different items:
- **Leather and cloth he gathered: 30.5g from 49 listings**, all of which sold (Thick Leather 6.5g, Mageweave 6.1g,
  Silk 6.0g, Heavy Leather 5.0g, Bolt of Silk 2.8g, Heavy Hide 1.2g). This is his steady earner.
- **Goods he had bought: 40.9g of sales on 30.4g paid**, so 10.5g gained. That counts every item he bought and later
  sold, so Mageweave bought for Tailoring and then sold is in there too.
- **54 items netted under 5s a listing** (most fish, meat and low herbs): 90 listings for 2.1g together. They sell,
  but with about 10 minutes at the keyboard a day they aren't worth the clicks.

## The plan's items (today's post)

Market of the last 7 market days on house 114 (median lowest listing, its quartiles, and units gone a day):

| item | he has | he paid | lowest listing (p25 / median / p75) | gone a day | merchant | call |
|---|---|---|---|---|---|---|
| Frost Protection Potion | 9 (bank) | 24s each (War Chest swing, target 44.6s by Dec 18) | 35s / 40s / 49s | 82 certain, 365-523 counted | 3s | **List.** At 37s it nets 35s, about +1.0g on the 9. Hold for a day if the lowest is under 30s. |
| Long Elegant Feather | 10 (bags) | 20.9s each (the second lot) | 14s / 17s / 20s | 249 certain, 1,095-1,729 counted | 5.3s | **List at 20s, not 12-16s.** At 20s it nets 19s, 2s under what this lot cost. The first 10 sold at 20s within about 10 minutes (Dec 14). Below 17s, hold a day. |
| Soul Dust | 10 (bank) | 4.8s each (82 bought Dec 14, 72 used) | 4.9s / 5.1s / 5.3s | 600 certain, 7,900+ counted | 1c | **Break-even.** It nets about 4.8s, which is what he paid: about 0.47g for the 10. Keep them if another Waylaid Crate wants 20. |
| Chromatic Resistance writ | 12 (alt's bank) | 1.2s each (36 bought) | 2c / 27c / 5.8s | 0 certain | 1c | **Don't list.** |

What today's post really earns: at the median lows the three items bring about 5-6g back into his bags, close to
the plan's ~4.8g. Most of that is his own War Chest money coming back. The gain over what he paid is about **+0.8g**:
potions about +1.0g, feathers about -0.2g, dust about 0.

**The writs don't "sell slowly". They don't sell for money at all.** The Flask of Chromatic Resistance writ went up 152
times from Dec 1 to Dec 9: at 31s (31 listings, none sold), then 7c, 48c, 1s 2c, 1c, 32-33c and 20c. 19 sold, for 1c to 48c.
75 expired, and 58 ended without a mail he logged (identical expiry mails that arrive together are logged once).
The Golden Scale Gauntlets writ expired 21 of 21 at 2c. The market's lowest listing had a median of 2c to 27c on 5 of
the last 8 market days, and the certain sales count is 0. The roughly 1g he paid for them is gone. The 33 he still holds are worth
nothing on the auction house.

## List, price, vendor

- **List, at the lowest listing (a hair under is fine, never deep):** the leather and cloth he gathers (Thick, Heavy,
  Medium and Rugged Leather, Heavy Hide, Silk, Mageweave, the bolts), Kingsblood, Liferoot, Wild Steelbloom and
  Stranglekelp in amounts worth a listing, and gear that disenchants for less than it sells. All of these sold 80-100%.
  Prices up to about 25% over the lowest listing still sold 91% of the time, so he doesn't need to chase the bottom.
- **List only above what he paid:** War Chest goods (Frost Protection Potion, Long Elegant Feather). His own record
  says they sell within the day at the lowest listing. The question for these is only the price.
- **Vendor instead** (the auction house nets under 1.16x the merchant price, `selling.vendor_below_x`): Golden Pearl
  (merchant 1g; one listing expired and cost a 40s deposit), Aquamarine, Superior Healing Potion, Minor Mana Oil, the
  Green Hills of Stranglethorn pages, Raw Rockscale Cod.
- **Don't list:** the Craftsman's Writs (copper market), and fish, meat or herbs under about 5s a listing, unless he is
  at the auction house anyway.

## How sure

- **Sell-through overall and the price bands for commodities**: 235 finished listings, with 47-64 in each main band.
  This is solid for his kind of goods at these prices.
- **Per item**: most items have 1-7 listings. A "list" from his own record means 3 or more finished listings, 80% or
  more sold. Under 3, the call comes from the market (units gone a day against his quantity, and the lowest listing
  against the merchant price), and the table says so.
- **Gear**: 29 sales and 39 finished listings. Too few to say how price changes its chances.
- **Commodity time to sell** is a bound, not a measurement (see 4).
- **War Chest calls** use the lowest listings of Dec 8-15. A potion or feather market that moves under his cost
  changes the call to "hold".

## Against the gold-per-hour count (PR 132)

PR 132 counts auction sales as **4.8g a day** (14 days, 176 sales): the sum of the sale mails' `net`. Recomputed here:
- The 14 days to Dec 14 give 4.9g a day of sale money after the cut (163 sales), and the 14 days to Dec 15 16:00 UTC
  give 5.6g a day (200 sales). The window moves the figure, so 4.8g is in the right range.
- The mail's `net` includes the deposit coming back, which was his own money. That is about 7% of the total (5.8g
  against 5.4g a day to Dec 15 04:53). Counting gross less the cut is the cleaner figure.
- **About a third of that sale money was gold he had already spent on the same goods.** Taking off what the resold
  units cost and the deposits lost, the auction house added **3.8g a day over 14 days**, or 5.5g a day over the last
  7 (the War Chest and the Dec 13-14 leather and cloth). As income from an activity, 3.8-5.5g a day is the figure to
  use. 4.8g overstates it, unless his buys are counted as spending somewhere else.
