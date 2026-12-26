# When to post: the hour, the length and the size, on house 114 (Dec 18, 2026)

**Question** (owner, Dec 18, through the coordinator): at what times should he post his auctions, from when his past
auctions sold, and should the tools say so? The auction house brings in most of his gold.

**Answer.** List for 24 hours, at about the lowest listing, and post no more than about 2 hours of the house's sales of
a good at once. The hour comes third. If he can choose, he should post between 8 am and 4 pm Phoenix and avoid
8 pm to 1 am. On his leather and cloth (about 1.8g a day) the hour is worth 2-3% of a sale, about 5s a day. The plan's
short-listing sentence now says "between 8 am and 4 pm" (was "between 4 and 8 pm", from published retail and Classic
studies and never measured here).

## Data
- House 114's hourly rows (`hourly/114/2026-12/*.csv` on the data branch), market days Dec 3 to 17, gzipped as
  `h114_<day>.csv.gz` and read by `research/studies/post_timing.py` unchanged (its `--archives` reader takes them as
  they are). 360 hours, 108 goods (what he gathers and what he posted 5+ units of), 18,064 made-up posts per length.
- His own log for the goods list and his posting hours (534 Auctionator posts since Nov 6).
- Command: `PYTHONPATH=src python research/studies/post_timing.py --archives /tmp/arch --data datastore --out pt.json`.
  No `--raw`, so the middle reading is not available; the `count` and `sure` readings are.

## Why not his own sale times
His sale mails give an arrival time (the addon's `mailSeen` keys keep it in 30-minute steps from the mail's days
left), but 206 of 236 sale mails "arrived" within 30 minutes of the moment he opened the mailbox, and the 27 real-time
"a buyer has been found" notices (from Dec 14) sit up to 5 hours before their mail. The mail times mostly measure when
he was at a mailbox, so they cannot rank hours. The hourly snapshots of the whole house can, and they are what this
uses. Gear of his sold a median 22 minutes after posting (2026-12-15-own-selling.md), so for gear any hour works.

## Findings (house 114, Dec 3-17)
1. **The lowest listing has a daily tide.** Against its market day's median (log, per good, median over goods and
   days): +1.2% to +3.1% from 6 am to 2 pm Phoenix (peak 9 am), about 0 from 3 to 6 pm, and -3.0% to -4.4% from 8 pm
   to midnight (trough 10 pm). Same shape in every kind: herbs and fish swing most (-9% to +11% for fish), the
   "other" kind least.
2. **Length.** Share of the post that sold (count / sure reading): 24 h 97.5% / 69%, 8 h 91% / 42%, 2 h 82% / 18%;
   value per unit sold the same within 1 point. Same as the Dec 12 reading of P2 (research/AGENDA.md).
3. **Size.** On 24 h listings, value per unit sold at 0.5 / 2 / 8 / 24 hours of the good's sales: 94.2 / 94.0 / 93.3
   / 91.7% (count), 86 / 84 / 75 / 48% (sure). The P2 cap holds again.
4. **Hour, short listings.** Posted 9 am-8 pm against 9 pm-5 am: 8 h value per unit 94.5% vs 91.8% (count), 82.6% vs
   80.2% (sure); share sold 91.6% vs 88.6% (count). 2 h posts made 8 am-4 pm sold 83-89% (count) against 68-78% from
   9 pm to 1 am.
5. **Hour, 24 h listings.** 94.8% vs 92.7% under the count reading, 83.2% vs 83.9% under the sure reading: a 24-hour
   post runs through the next morning, so its start hour barely matters.
6. **No single best hour.** Picked on 13 days and read on the left-out day (count reading, 24 h, 2 hours of sales):
   5 pm wins on 11 of 14 folds, gaining +0.5% at the median on the held-out day, with a range across zero on 12 of 14.
7. **His habit.** 140 of his 534 posts (26%) went up between 9 pm and 5 am.

The evening-versus-other-hours contrast of P2 was across zero on Dec 3-10 for 24 h posts, and it stays small here.
What changes is the short listing: the plan's "2 h between 4 and 8 pm" pointed at hours that sell short listings no
better than midday, next to the evening trough. Nothing else in the plan moves; no gold, bet or addon logic changes.

## Recheck, Dec 25 (the gap-closing pass, `research/gaps-2026-12-25/goldplan.md` section 7)
Rerun of `post_timing.py` on Dec 18-25 only: 192 hours, 133 goods, 13,164 made-up posts per length. All measured.
- **The tide holds.** Lowest listing +0.8% to +2.5% from 5 am to 2 pm Phoenix (peak 7 am), about 0 from 3 to 5 pm,
  -2.7% to -3.7% from 8 pm to midnight (trough 9 pm).
- **Length holds.** 24 h sold 95.3% / 73.8% (count / certain), 8 h 87.9% / 43.9%, 2 h 80.2% / 17.1%.
- **The 8-hour gain is weaker.** Posts made 8 am to 4 pm against 8 pm to 1 am: 93.6% against 92.3% of the median
  price per unit sold, about 1 point where Dec 3-17 gave 2 to 3; on the certain-sales reading it is reversed (82.4%
  against 83.8%). The worst window is 5 to 9 pm (91.3%, 79% sold). So "worth 2-3% of a sale" above is too strong:
  the hour is worth about 1%.
- **The 2-hour contrast did not repeat.** 80.3% sold by day against 82.2% late (it was 83-89% against 68-78%).
- **24-hour posts**: the start hour still barely matters (93.5% against 93.5%). **No single best hour** still holds:
  the hour picked on the other days was 8 am, 9 am or 2 pm, gaining +0.3% to +3.3% on 6 of 7 held-out days and
  losing 3.4% on one.
- **His own posts are all 8-hour posts.** The 375 posts his addon logged with a length are all the game's code 2;
  39 of them ran to exactly 8.0 hours and none longer. He has not listed for 24 hours, which is this study's first
  advice and the larger effect. Whether he saw the advice or Auctionator's default length decides it is not known.
- **Forever's auction lengths are 2, 8 and 24 hours** (his 8-hour expiries; his one longer post, Dec 6, came back
  within 25.7 hours; the client's sell frame offers three lengths and asks the server for the deposit). The house
  keeps 5%: the cut is 5% of the price to the copper on 314 of 336 sale mails (Nov 28 to Dec 25; the other 22 are
  rows the reader repairs). An 8-hour deposit is 20% of the merchant price on 243 of 286 sale mails with a known
  merchant price (the rest are 1 to 20 copper deposits where rounding moves the ratio). The 2-hour and 24-hour
  deposit rates are unmeasured: he has no sale mail from either.

What to tell him: list for 24 hours, match the lowest listing, and if he can choose, post before mid-afternoon
rather than 5 pm to midnight.
