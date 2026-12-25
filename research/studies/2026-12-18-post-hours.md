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
