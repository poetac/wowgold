# How our price calls did, a week on (Dec 27, 2026)

_House 114, daily rows through the Dec 26 market day and hourly rows to Dec 27 09:15 UTC. Script:
`research/studies/price_calls_check.py` (reads a copy of the data branch; derived numbers only). Asked for in the
owner's overnight ask of Dec 27 ("improve all of our research and fill gaps"). It re-reads the calls of the Dec 19
market read (`2026-12-19-market-read.md`), the Dec 21 check, the Dec 25 gold plan (`2026-12-25-gold-to-raiding.md`) and
the Dec 26 price snapshot. Nothing here changes a prior, a setting, a bet or the addon; the changes it recommends are
listed at the end for the owner's word._

## What it decides
- How fast Mooncloth's price falls in the plans (faster than the gold plan said).
- When to buy Felcloth and the raid kit in the day (Felcloth: after midnight, not 9 pm).
- Which kinds of call we should stop making (a trend with no cause; "settled" a day after a supply change; a sales
  count for gear or wands).

## 1. The named calls

| call (when) | what happened | verdict |
|---|---|---|
| Herbs will not rebound (Dec 19) | herbs 0.46 of the pre-hotfix price on Dec 18-19, 0.36 now | right |
| Herbs settled in a day; potions flat at 0.67, flasks 0.68 (Dec 19) | potions and elixirs 0.62 then, 0.48 now; flasks 0.72 then, 0.49 now (median over goods with 5g+ of certain sales a day) | wrong: the slide went on for ten days |
| Leather, cloth, enchanting materials, metal unmoved (Dec 19) | 0.96 to 1.03 of pre-hotfix | right |
| Raid kit core ~10.5g a night; buy it the week he raids, not early (Dec 19, Dec 25) | 10.05g now, 11.45g a week ago, 15.27g two weeks ago | right |
| Dark Rune is the one kit line rising, ~2% a day: buy it early (Dec 19; ~1%/day Dec 21) | peaked 1.61g Dec 21, 1.35g Dec 26 (-13% on Dec 19). He did not buy | wrong |
| Kit cheaper midnight to 6 am Phoenix, dearer evenings (Dec 19, pre-hotfix data) | out of sample from Dec 19: -0.6% to -2% midnight-9 am, +13% at 6-9 pm | right |
| Mooncloth falls 0.6-1% a day, 35-38g by Jan 12 (Dec 25 gold plan) | -1.7% a day Dec 19-26 (44.95g to 39.77g), -1.5% a day over two weeks | direction right, speed wrong |
| Felcloth doubled; cheapest 9 pm-midnight Phoenix (Dec 25) | +90% in a week (1.78g day median), swings 1.3g to 1.9g within a day; out of sample the cheapest hours are midnight-6 am (-10% to -13%), 9 pm-midnight only -3.6% | rise right, hours wrong |
| Wands sell 60s to 1g 25s over materials, 7 to 12 a day (Dec 19) | prices held (2.00g, 2.40g, 3.94g); the "7 to 12 a day" was `sold_lo`, listings that left. A wand is one item an auction, so no certain-sale count exists for it | price right; sales unknown |
| Pristine Scale stalled near 1g 80s (Dec 21) | 2.24g, +25% on Dec 19 | wrong (he dropped Skinning: no cost) |
| The Dec 19 two-week movers keep going | 6 of 8 did (Felcloth, Pristine Scale, Living Essence, Deeprock Salt, Cured Rugged Hide, Mooncloth); Fel Leather and Dark Iron Ore stopped | mostly right, but see section 3 |
| Superior Mana Potion +82% in a day, don't restock (Dec 26) | the 48s was one hour; the Dec 26 day median was 27.8s (+4%); this morning 35s to 39s | half right; the advice (use what he holds) stands |
| Earthenweave Vest and Leggings tripled; wait for under 3g 50s (Dec 26) | this morning 5.93g (55 listed) and 6.49g (22 listed) | open; the Vest went 6g to 2.4g in two days once before (Dec 19-21) |
| Malleable Essence ~70g (Dec 25 gold plan) | 96g to 100g since Dec 25 | the plan is low |

Winter Veil's bump is scored by the Jan 7 session and is not read here.

## 2. The model's forecasts and the frozen cards
**Forecast scorecard, Dec 3 to 25** (`state/forecast_scorecard.json`): across all goods the forecast beats "no change"
at 1, 3 and 7 days (WIS ratio 0.84, 0.88, 0.91). Cloth still HARMS (ratio 1.5 to 1.7) and stays on the strict
fallback. Herbs: an edge at 1 day now, none at 3 to 7; prices came in 11% to 29% under the forecast at 3 to 7 days (it
still expected a partial rebound). Raid consumables: no edge at 3 to 7 days, 5% to 9% under the forecast. Event goods:
the 80% band covers 50% to 58%, prices 17% to 24% above the forecast at 3 to 7 days, the same fault as on Dec 21 (the
band test re-runs Jan 3). 18 cells show today's price instead of the forecast (19 on Dec 21).

**Frozen cards, path so far** (median of the last five market days against the frozen base; the target windows are
months away, so this scores nothing):

| card | now | q10 / q50 / q90 | where |
|---|---|---|---|
| raid-kit-q1, raid-kit-q3, raid-runup-q2 | -0.71 | -0.45/-0.10/+0.25, -0.60/-0.15/+0.30, -0.35/+0.10/+0.55 | below q10 |
| high-herbs-q1 | -0.94 | -0.50/-0.05/+0.55 | below q10 |
| fire-protection-q3 | -0.68 | -0.55/+0.05/+0.85 | below q10 |
| flask-q2 | -0.57 | -0.55/-0.10/+0.35 | below q10 (new since Dec 21) |
| black-lotus-y1 | -0.52 | -0.40/+0.30/+1.05 | below q10 (new) |
| felcloth-q3 | +0.75 | -0.50/0.00/+0.55 | above q90 (new) |
| raid-herbs-q1 (7 houses) | -0.69 | -0.80/-0.20/+0.45 | inside, near q10 |
| mooncloth-q1, mooncloth-q3 | -0.12 | -1.10/-0.45/0.00, -1.40/-0.60/+0.05 | inside, heading for q50 |
| runecloth-q1, leather-q1, leather-q2, enchanting-endgame-q1/q3, disenchant-q2 | -0.05 to +0.04 | | inside |

Eight of 17 are outside their band (five a week after freezing). Seven are the hotfix (rule 4: a miss). Felcloth is
not: the card read it as a flat good and missed that every tailor reaching 230 adds two Felcloth of demand every 95
hours.

## 3. Does a move keep going?
Over the 758 goods with 20 or more certain sales a day, last week's move (Dec 17-19 against Dec 10-12) says almost
nothing about this week's (correlation +0.08; 229 of the 407 that moved over 15% kept going over 3%). Without herbs
and what is brewed from them the correlation is -0.06 and 120 of 277 kept going. The movers the Dec 19 read named did
keep going, and the two that matter to him had a cause still in force (Mooncloth and Felcloth: more tailors reaching
230 every day). Dark Rune had no named cause and turned.

## 4. Hours of the day (Phoenix), from Dec 19, against the day's median
| block | 00h | 03h | 06h | 09h | 12h | 15h | 18h | 21h |
|---|---|---|---|---|---|---|---|---|
| raid kit | -0.6% | -1.6% | -2.0% | -0.5% | -1.0% | +1.5% | +13.1% | +1.8% |
| Felcloth | -10.4% | -13.1% | -3.0% | +11.2% | +7.3% | +5.2% | +1.4% | -3.6% |
| Mooncloth | +0.6% | +0.1% | -0.3% | -0.2% | 0.0% | +1.7% | -0.3% | -0.1% |

Eight days; Felcloth rose ~9% a day in them, which tilts late blocks up by a few percent, less than the swing.

## 5. What this changes in the advice
1. **A supply change reaches what is made from it over one to two weeks, not a day.** Say "settled" only after a week
   of flat days, and keep buying of the made goods waiting until then.
2. **A trend needs a cause still in force.** Market-wide, last week's move is a coin toss for next week's. Lean on a
   trend only with a cause we can name (new tailors at 230), never on the line alone (Dark Rune).
3. **Mooncloth falls about 1.5% a day** (range 1% to 1.75%). `config/income60.yaml`'s middle case (0.10 a week in log)
   already matches; the gold plan's 0.6% to 1% does not. Sell each cast the day it is made.
4. **Felcloth: buy between midnight and 6 am Phoenix, two at a time.** **Raid kit: never 6 to 9 pm.**
5. **No sales count for gear or wands.** One item an auction: a listing that leaves may be a sale or a cancel.
   `wowgold profession`'s table now says "left the house a day (sold or pulled)" and that gear and wand sales are
   unknown. A sales claim for them waits for one of his own auctions to sell.
6. **A one-hour reading is not a move.** The snapshot's "now" is a median of the day's hours, and a jump is called
   only after it holds through two market days.

## 6. For the owner's word (gold plan; not applied)
- Gold plan Mooncloth path: -1.5% a day. The four casts from Dec 28 to Jan 9 net about 33g, 31g, 29g and 27g (121g),
  not 37.6g each (150g) or PR 212's 34.6g (138g). Felcloth at ~1.7g, not 1.39g.
- Malleable Essence of Nature at ~96g in the value of disenchanting raid epics at 60, not ~70g.
