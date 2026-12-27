# Buy time, sell time: the hour and the weekday on house 114 (Dec 27, 2026)

**Question** (owner, Dec 27): "If we simply wait to buy all of our consumables and gear until the low trend times and
sell all of the items we gather at the peak times that should in general let us a much wider margin than random buying
and selling does. If you agree that this would make a difference I would like an indicator of [whether] you are
currently playing during a buy time or a sell time or a neutral time." And later: had he bought at low or medium times
and sold at medium or high times, how much would it have changed his gold?

**Answer.** The pattern is real and it held in every week left out to test it, for all five kinds of goods he trades.
It is worth most on raid consumables (Tuesday to Thursday evenings about 10% dearer than Friday to Sunday middays) and
least on gear and enchanting mats (about 2%). On his own record it would have been worth about 3g in the month (Nov 28
to Dec 27), about 1% of the 466g he traded, because most of his trades already fell in neutral hours and he already
buys listings under the market. The indicator is in the addon (0.13.0, `Clock.lua`, its own PR) and the pipeline rebuilds the
pattern once a day (`clock.py`, `learn/clock/114.json`, `wowgold clock`).

## Method
- House 114's tracked hourly rows (data branch), Nov 28 to Dec 27, 1,881 goods. A good's price each hour is `mkt`
  (the cheapest 15% of units: what a buyer of a few pays), as a log distance from the good's own 7-day centred
  median, so a steady slide (herb goods after the Dec 17 hotfix, Mooncloth -1.5% a day) does not read as an hour.
- A kind's pattern is an hour-of-day profile plus a day-of-week profile, both in Phoenix time, each the mean over its
  goods weighted by the gold the good trades a day (`sold_sure` x price). Gear has no sales count (prediction-check,
  Dec 27), so gear's goods count equally and only gear with three listings or more is read.
- An hour of the week is LOW when the pattern puts it at least 2% under the good's week, HIGH at 2% over.
- Out of sample: each week (120 hours or more read) is left out in turn; the LOW and HIGH hours come from the others
  and are read on the left-out week against all its hours. A kind is shown only when its side came out right in all
  but one week and by at least 1% at the median; otherwise the addon says "unknown". Weeks 49 to 52 (Nov 30 to Dec 26).
- Herbs and leather are measured but not shown: he dropped Herbalism (Dec 14) and Skinning (Dec 23).

## Findings (Dec 27 run, `wowgold clock --rebuild`)
| kind | side | goods | left-out weeks right | median gain | cheapest | dearest |
|---|---|---|---|---|---|---|
| Consumables | buy | 307 | 4 of 4 | buy hours 5.0% under | 11 am-3 pm; Fri-Sun (Sat -7%) | 6-9 pm; Tue-Thu (Wed +6.5%) |
| Gear | buy | 245 | 4 of 4 | 1.7% under | 11 pm-3 am; Sat | 10 am-1 pm |
| Cloth and Mooncloth | sell | 19 | 4 of 4 | sell hours 2.7% over | 9 pm-3 am; Fri | 10 am-3 pm; Sun-Mon |
| Fish and meat | sell | 46 | 4 of 4 | 4.4% over | 8-11 pm; Thu-Fri | 8-11 am; Sun-Mon (+6%) |
| Enchanting mats | sell | 26 | 4 of 4 | 2.1% over | 1-5 am; Thu | 3-8 pm; Sun |

- Consumables are weighted by gold, so flasks, raid elixirs and mana potions set the shape: dearest on raid evenings
  mid-week, cheapest at weekend middays. The unweighted median good (cheap food and the like) swings far less (about
  1%), and its cheapest hours are around midnight. Andrew's raid kit is what the weighting describes.
- Mooncloth alone: Sunday +4.9%, Friday -3.7%, 1 pm +3.1%. Post a fresh cast on Sunday or Monday late morning.
- The weekday pattern rests on four weeks. The Dec 19 market read called it a lean on three; it now held in each of
  the four, but a holiday week or a raid release can move it, which is why the clock is rebuilt daily from the last
  four weeks and re-tested each time.
- Selling: a listing sits 8 to 24 hours, so the posting hour is worth less than the table says. The Dec 18 study
  (2026-12-18-post-hours.md, rechecked Dec 25) put the hour at about 1% of a sale. Buying is immediate, so the buy side
  is the larger gain, as the coordinator expected.

## What it would have been worth on his own trades (Nov 28 to Dec 27)
His addon's log: 336 purchases (287.6g) and 338 sales (190.0g gross). Each was matched to the hourly price of its good
(within 90 minutes before), classed by the pattern above (in sample: built on the same month), and compared with the
same good's LOW or medium hours (buys) or medium or HIGH hours (sales) within 3.5 days either side.
- **Buys**: 184.0g matched (64%; the rest is one-off gear and goods not tracked hourly). 33g (18%) was bought in HIGH
  hours, 36g in LOW, 115g in medium. Moving the HIGH-hour buys: about 2.5g saved by the pattern's typical size, and
  -0.4g on his actual trades. His HIGH-hour consumable buys were already 7% under their 7-day level: he buys
  listings under the market, which beats the clock.
- **Sales** (timed by his post, not the mail): 141.3g matched (74%). 12.5g (9%) was posted in LOW hours; posting those
  in medium or HIGH hours adds about 1.0g (0.8g on his actual trades).
- **At 60** the stakes grow: the raid kit (about 10g a night, two nights a week) and a Mooncloth every 95 hours make
  roughly 10 to 15g a month that timing can move.

## The indicator (addon 0.13.0; needs his in-game check before it merges)
- Top of the auction house panel's Buy & sell tab, the minimap coin's tooltip, and `/gl clock`.
- Headline: "Buy time: consumables", "Sell time: cloth and mooncloth", "Buy and sell time: ...", or "Neutral time".
- Per kind: "buy now, about 5% under its week", "wait if you can (6% dear); cheaper from Sat 1 pm", "ordinary hour;
  better from Sun 10 am", and the kinds that did not pass as "Unknown (the pattern did not hold)".
- It reads the clock of his Mac for the hour (the data stores UTC hours of the week), so it keeps working when the sync
  is a few days behind. It never acts; a below-usual listing is worth buying at any hour.

## Reproduce
`wowgold clock --rebuild` (needs the data branch). The month-of-trades check above was a one-off script against a copy
of the data branch (project files, analysis/buy-sell-clock/); its inputs are the addon's event log and the hourly rows.
