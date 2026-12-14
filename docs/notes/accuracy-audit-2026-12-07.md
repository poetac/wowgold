# Accuracy audit, Dec 7, 2026 (owner: accuracy before everything else)

Why: on Dec 7 he left a party to act on flip alerts that promised about 30g, and there was nothing to earn. The cause
(merchant prices from the game's data files and the item API, not his client) is fixed in #59. This audit asks the same
question of every number that reaches him: where does it come from, how can it be wrong, and how wrong was it.
Measured on the data branch as of the Dec 7 23:04 UTC snapshot, house 114. Scripts: `research/studies/alert_outcomes.py`
(every alert sent against what the house did next) and `research/studies/spike_persistence.py` (every spike hour).

## What was measured

**Every market alert sent from Nov 28 to Dec 7 (63), against the house afterwards.** For each one: the lowest listing
in the snapshot it came from, and the lowest listing 1, 3, 6 and 12 hours on (the ratio to the alert's price).

| Alert type | Sent | Kept 90% of its price 3 h on | Median share kept at 3 h | Verdict |
|---|---|---|---|---|
| spike (sell into it) | 34 | **2** | **0.40** | worth far less than it said; fixed below |
| merchant flip (vendor_arb) | 17 | 16 | 1.03 | the listings stay; the price was wrong on 5 (fixed in #59) |
| Blackwater (cross_house) | 6 | 3 | 0.90 | half held; buy-side, quiet while leveling |
| supply drop | 4 | 2 | 0.71 | worth 0 by rule (information only) |
| crash | 2 | 1 | 0.88 | too few to say; buy-side, quiet while leveling |
| sell target hit | 2 | 1 | | one of the two fell 25% within 3 h of the alert |

**Every spike on house 114, not only the ones sent** (a lowest listing at 2.5x or more its 7-day median, on a good with
10 or more usually listed; 4,505 spiked item-hours on 602 goods):

| Hours spiked so far | Cases | Share left 1 h on (median) | 3 h on (median) | Kept 90% at 3 h |
|---|---|---|---|---|
| 1 (the alert's hour) | 1,423 | 0.74 | **0.51** | 13% |
| 2 | 799 | 0.84 | 0.60 | 16% |
| 3 | 543 | 0.89 | 0.67 | 23% |
| 4 | 383 | 0.92 | 0.72 | 28% |
| 5 or more | 1,357 | 0.97 | 0.83 | 38% |

So a spike alert valued at its own lowest listing overstated what selling into it pays by about half, and the alert's
advice ("spikes rarely hold more than a few days") was wrong: most lose half their price within three hours. Of the
four spike alerts in the sent log (Dec 6 and 7), each said 74s to 97s; counted at what was left three hours on, each
was worth 18s to 41s, under the 50s floor for what he holds.

**Merchant prices** (from #59): his client against the client tables 740 of 750 agree (98.7%), against the item API 679
of 687 (98.8%), against the Classic dataset 87 of 101 (86%). The 5 that mattered were all wrong in the same direction.

## What changed (this pull request)

1. **A spike is worth what is left of it three hours on** (`anomalies.SPIKE_KEEP_3H = 0.5`, `anomalies.spike_gain`,
   `plan.alert_worth`): units x (half the lowest listing minus the usual price) after the 5% cut. Under this rule
   none of the four spike alerts of Dec 6 and 7 would have reached his phone. The wording now says spikes lose half
   their price within three hours. **Owner's call to revisit:** the Craftsman's Writ alert of Dec 5 (he called it "a
   great alert") said about 51s; three hours on its lowest was 1s 99c and none had sold at the spike, so under this
   rule it is about 22s, a quiet line.
2. **Nothing is sent on an input that is not verified** (`anomalies.attach_evidence`). A headline alert stays a quiet
   line, with the reason in its "Do" line, when: the newest snapshot is over 90 minutes old; the merchant price is not
   one his game client gave; a spike or crash has under a day of hourly history for its usual price, or no sales
   measured. A sell target is not sent on a snapshot over 90 minutes old either.
3. **Every alert carries its evidence and a confidence** (on Discord and on the dashboard's alert card): the snapshot's
   time in Phoenix and its age, units listed and near the lowest, the usual price and how many hourly snapshots it
   comes from, sales a day, the merchant price's source and the day his client gave it, and for a spike the price it
   is counted at. Confidence is high (four days or more of history, or a client-confirmed merchant price), medium (one
   to four days), or unverified (not sent).

## Every number that reaches him: source and the open risks

| Number | Where it comes from | How it can be wrong | State |
|---|---|---|---|
| Merchant price (flips, deposits, the floor under a holding) | his client (addon), else client tables, item API, Classic dataset | a hotfix reaches only the client; ~1,300 market items priced by the Classic dataset alone (86% right) | flips need his client's price (#59); deposits and holdings' floors still use the table price where his client hasn't given one |
| Lowest price, units listed | the hourly Blizzard snapshot | stale when no heartbeat runs; one stray listing | alerts need a snapshot under 90 min (this PR); a small dump is ignored when posting (`plan._post_price`) |
| Usual price (7-day median) | hourly snapshots | thin history (new items, gaps) | alerts need a day of history (this PR); "thin" goods get no spike or crash alert |
| Sales a day | snapshot-to-snapshot disappearances (`sold_lo`) | counts cancels as sales; Light Leather reads about 42,000 a day | open research (AGENDA S2, P1): the evidence line says the count is at the usual price, not the spike's |
| Missing hours | heartbeat | market days covered 18.6 to 24 hours; Dec 7 lost 5 hours (06, 08, 10, 11, 19 UTC) | rates divide by hours measured (`gap_h`); an always-on heartbeat waits on him (STATUS) |
| Fees and cut | `game.fees.faction_cut` 5%; deposit from the merchant price | a wrong merchant price makes a wrong deposit | the deposit follows the merchant-price fix as his client prices items |
| His gold, bags, sales | the addon's log (his client) | sync lag | ground truth |
| Forecasts and wager odds | priors, event calendar, history | the odds check: the daily clock's cards said 12% and 51% happened | known; scored daily (`docs/MODEL.md`); play money paused until riding |
| Shopping list cost | lowest units near the low, then the typical price | thin books | prices only units listed within 5% at the low (`shopping.price_now`) |

Not measured here: the forecast and shopping-list numbers against outcomes beyond what their own scorecards already
keep, and the deposit against his client (the addon does not log a deposit yet).
