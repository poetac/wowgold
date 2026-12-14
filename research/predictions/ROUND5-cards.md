# Round 5: six cards that each count as their own vote (Dec 14, 2026)

The nine first cards all sit on house 114 and share the base window Dec 11-12, so the record's cluster rule
(`predictions.clusters`, README rule 12) counts them as one vote. The record needs 16 clusters before it can say
anything. This round adds six cards. Each one is its own cluster, because:
- it is on house 114, but its target window does not overlap any of the nine's windows (Feb 15-21, Mar 1-7,
  Mar 31-Apr 6, Jun 1-7, Sep 6-12) or any other new card's window;
- no new card shares a good with the nine or with another new card, so a shared base window cannot join them.

Each card is tied to one of the owner's decisions (rule 6). The bases follow rule 7 as amended on Dec 14: five valid
days that cross no event (Dec 2-6, between the Dec 1 and Dec 7-8 hotfixes), or the last day seen (Dec 12) where a
good was still moving. In both cases the card names the moves I had already watched by the freeze (the Dec 13-14
hourly lows). Goods that had moved since the base and stayed moved were left out: Dreamfoil, Golden Sansam and
Gromsblood rose 40-100% after Dec 6. Each card uses `baseline_spread` 0.4-0.6, set by hand (not auto), and the
baselines no_change, no_change_spread and priors. Every card was frozen on Dec 14 under grader `9dd9a92b`, the
predictions.py of this branch.

## The cards in plain words

| card | goods (114) | base | target | q10 / q50 / q90 (log) | in words |
|---|---|---|---|---|---|
| P2026-12-high-herbs-q1 | Mountain Silversage, Plaguebloom, Icecap | Dec 2-6 | Mar 15-21 | -0.50 / -0.05 / +0.55 | a little lower; skewed up for the spring raid run-up |
| P2026-12-leather-q2 | Rugged Leather, Thick Leather, Devilsaur Leather | Dec 12 | Apr 19-25 | -0.55 / -0.15 / +0.25 | lower: level-60 raw goods fall between events |
| P2026-12-disenchant-q2 | Large Radiant Shard, Greater Nether Essence, Dream Dust | Dec 12 | May 3-9 | -0.55 / -0.10 / +0.35 | a little lower, wide (two of the three move fast) |
| P2026-12-felcloth-q3 | Felcloth | Dec 12 | Jul 5-11 | -0.50 / 0.00 / +0.55 | flat: Mooncloth demand against level-60 supply |
| P2026-12-fire-protection-q3 | Greater Fire Protection Potion | Dec 2-6 | Aug 16-22 | -0.55 / +0.05 / +0.85 | a fork: decay on farm, or a summer fire raid |
| P2026-12-black-lotus-y1 | Black Lotus | Dec 2-6 | Nov 7-13, 2027 | -0.40 / +0.30 / +1.05 | up a third in a year, under the 50g Black Market cap |

## The decision each one serves

- **High herbs (Herbalism slot).** The plan swaps Herbalism for Enchanting now. At the median, banking high herbs
  for a March sale pays nothing, so the swap goes ahead. Above q90, banking about 200 herbs would have earned about
  25g more, which is a reason to keep Herbalism on the alt later.
- **Leather (when Skinning goes).** The plan drops Skinning for Tailoring about Jan 2. At the median, leather sells
  on the next town trip and is never stocked, and the Jan 2 drop stands. Above q90, keeping Skinning to 60 and
  banking the leather would have paid.
- **Disenchant output (what Enchanting does with it).** At the median, he sells shards, essences and dust as they
  come and disenchants only greens whose materials clearly beat the vendor price. Above q90, holding four months of
  output would have paid about 17g.
- **Felcloth (the Mooncloth cooldown's input).** At the median, he buys two at a time before each cooldown and keeps
  no stock. Above q90, a 90-Felcloth stock bought in January would have saved about 44g.
- **Fire protection (his raid kit as a Holy priest).** At the median, he buys 2-4 a raid week as needed. Above q90,
  a 40-potion stock bought in January would have saved about 54g in a summer fire raid.
- **Black Lotus (the epic mount plan).** At the median (about 17g), Black Lotus is no reason to keep a herbalist at
  300 on ten minutes a day, and the mount fund leans on Mooncloth. Above q90 (36g or more), a herbalist alt at 60
  would bring about 70g a month toward the mount.

## Cluster check (all fifteen cards, after the freeze)

The script builds one record entry per card (frozen item ids, houses, base and target windows) and runs
`predictions.clusters` on all fifteen. Cluster size is the number of cards in the card's cluster.

```
cards: 15 clusters: 7
  P2026-12-black-lotus-y1                base 2026-12-02..2026-12-06  target 2027-11-07..2027-11-13  cluster size 1
  P2026-12-disenchant-q2                 base 2026-12-12..2026-12-12  target 2027-05-03..2027-05-09  cluster size 1
  P2026-12-enchanting-endgame-q1         base 2026-12-11..2026-12-12  target 2027-02-15..2027-02-21  cluster size 9
  P2026-12-enchanting-endgame-q3         base 2026-12-11..2026-12-12  target 2027-09-06..2027-09-12  cluster size 9
  P2026-12-felcloth-q3                   base 2026-12-12..2026-12-12  target 2027-07-05..2027-07-11  cluster size 1
  P2026-12-fire-protection-q3            base 2026-12-02..2026-12-06  target 2027-08-16..2027-08-22  cluster size 1
  P2026-12-flask-q2                      base 2026-12-11..2026-12-12  target 2027-06-01..2027-06-07  cluster size 9
  P2026-12-high-herbs-q1                 base 2026-12-02..2026-12-06  target 2027-03-15..2027-03-21  cluster size 1
  P2026-12-leather-q2                    base 2026-12-12..2026-12-12  target 2027-04-19..2027-04-25  cluster size 1
  P2026-12-mooncloth-q1                  base 2026-12-11..2026-12-12  target 2027-03-01..2027-03-07  cluster size 9
  P2026-12-mooncloth-q3                  base 2026-12-11..2026-12-12  target 2027-09-06..2027-09-12  cluster size 9
  P2026-12-raid-kit-q1                   base 2026-12-11..2026-12-12  target 2027-03-01..2027-03-07  cluster size 9
  P2026-12-raid-kit-q3                   base 2026-12-11..2026-12-12  target 2027-09-06..2027-09-12  cluster size 9
  P2026-12-raid-runup-q2                 base 2026-12-11..2026-12-12  target 2027-03-31..2027-04-06  cluster size 9
  P2026-12-runecloth-q1                  base 2026-12-11..2026-12-12  target 2027-03-01..2027-03-07  cluster size 9
```

That is seven clusters in all: the nine first cards as one, plus the six new cards. The record still needs nine
more before it says anything.

## What constrains the next cards
- On house 114 the windows still free (not overlapping any frozen card) are about Mar 8-14 and Mar 22-30,
  Apr 7-18 and Apr 26-May 2, May 10-31, Jun 8-Jul 4 and Jul 12-Aug 15, Aug 23-Sep 5, and Sep 13-Nov 6 or
  Nov 14 onward.
- A new card on house 114 must keep its target window clear of every frozen card's window there (they share the
  house), and must not share a good with a frozen card that has the same base window.
- A base must be five clean days or the last day seen. The Dec 14 raid-items hotfix, the Dec 15 class tuning and
  Winter Veil (Dec 15 to Jan 2) all fall in the next days, so a clean five-day base is unlikely before January.

## Review check before merge (Dec 14)
Three cards use the Dec 2-6 base, so the forecaster saw a week of prices after it. Graded as if every good stood at
its Dec 12 daily price (the last closed day): high-herbs-q1 **BEAT** (no_change -0.125; the three herbs read -0.29,
-0.21 and -0.13 against the base), fire-protection-q3 LOST (+0.120) and black-lotus-y1 LOST (+0.545). So the Dec 12
level would hand high-herbs-q1 a BEAT. The card's reasoning says why it was kept: Dec 12 was the low of a dip, and
the Dec 13-14 hourly lows were back inside the base range. Kept as frozen, with this flag. If its score is BEAT and
the Mar 15-21 prices sit near Dec 12's, read it as a TIE. The Dec 12 base cards are LOST or TIE when graded at the base.
