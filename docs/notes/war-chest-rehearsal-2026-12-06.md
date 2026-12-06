# The day the War Chest opens: a rehearsal (Dec 6, 2026)

The War Chest (play money, 5g) waits for riding. The day the owner says `mount done` it opens, with no second condition
(his decision of Nov 28). This note acts that day out on the real data of Dec 6 (prices of 00:45 UTC, his gold, level
and wagers as last synced), says what broke and what was fixed, and what the first day looks like.

## How it was rehearsed, and how to run it again

Nothing leaves the machine: every network connection is refused (no Discord, GitHub or Blizzard call) and the real
settings and data branch are never written. The rehearsal copies config/, ledger/, research/ and a data branch into a
throwaway directory, types `mount done` to a fake Nixxle (the inbox applies it the way it will on the day), runs the
pipeline, lets Nixxle post its cards, and runs the addon on its data file in the mocked game client. Then it compares
every screen: the plan, the dashboard's files, the Quest Log, the buy list and the minimap tooltip, Nixxle's cards and
its answers to `status`, `today`, `quests`, `wagers` and `alerts`, and the morning brief.

    git fetch origin data && git worktree add /tmp/dsc origin/data       # any copy of the data branch: it is copied again
    PYTHONPATH=src python tests/war_chest_rehearsal.py --data /tmp/dsc --out /tmp/war_chest/open \
        --now 2026-12-06T00:45:00+00:00 --json /tmp/war_chest/open.json
    ... --level 60                   # the same day at level 60 (buy alerts on)
    ... --gold 2 --level 40          # the gold on his characters that day
    ... --place 1 --skip 2           # tap ✅ on the first card and ❌ on the second, then run again
    ... --keep-paused                # today as it is: the War Chest still waiting

It prints the problems it found and exits 1 if there is one. In CI, tests/test_war_chest_rehearsal.py runs the same day
on the self test's simulated market (with four scout wagers planted, as that market offers few stakes): today paused,
the opening, and a tap.

## The first day (level 39, gold as synced: 14g 47s)

His 4 open wagers hold 1g 1s 36c of the 5g (Scroll of Intellect III, Mageweave Cloth, Filet of Redgill, Craftsman's
Writ), so 3g 98s 64c is free, 6 of the 10 wager slots are open, and 65s 32c is left of the quarter that long shots
share (59s 68c of his wagers are long shots).

| Item | Kind | Stake | Buy at | Sell at | By | Chance | Trust |
|---|---|---|---|---|---|---|---|
| Wastewander Water Pouch ×32 | swing | 87s 36c | 2s 73c or less | 5s 12c | Dec 10 | 68% | 83 |
| Cat Carrier (Corrupted Kitten) ×1 | swing | 51s 94c | 51s 94c or less | 92s | Dec 10 | 51% | 74 |
| Seed Hybridizer ×1 | swing | 62s 7c | 62s 7c or less | 1g 9s 16c | Dec 10 | 33% | 74 |
| Bauxite ×7 | long shot (Black Market cap) | 21s 28c | 3s 4c or less | 6s 69c | Feb 4 | 100%, untested | 59 |

Together 2g 22s 65c, expected +1g 38s 60c, a bad week (1 in 10) still +80s 45c. Riding at 60: 10g 48s of 1,100g.
Every screen shows these four cards with the same numbers: Today and Wagers on the dashboard, the plan's buys and
headline ("21 to sell, 4 to buy"), the Quest Log and its buy list, Nixxle's four cards and `status` ("3g 98s free of
5g (1g 1s riding on wagers)"), and the minimap tooltip ("War Chest=3g 98s free", "4 wagers to decide").
With any gold from 3g 98s 64c up the cards are the same; below that the War Chest is all his gold (choice 4).

## What was checked and holds

- The limits: no stake over 1g (the largest is 87s 36c); held and staked together 3g 24s 1c of 5g; long shots 80s 96c
  (held and new) of the 1g 25s quarter; 8 wagers held or staked of 10; no event card staked (its 2g cap unused).
- His wagers count: their cost comes off the chest, they take slots, the long shots among them count against the
  quarter, and a card on something he holds says "yours" and takes no new stake.
- One riding fund on every screen: his gold less the chest's free part (10g 48s).
- Below 60 (leveling mode) no market alert reached Discord and the brief leaves the wagers out; the four wager cards
  are posted to Discord, as decided on Dec 5. At 60 the brief lists them and one buy alert goes out (choice 5).
- Stakes on guessed sales: none today. The two cards whose sales are estimated from listings (Mechanical Squirrel Box,
  Waylaid Crate: Flowering Expert Herbs) have no edge and no stake. Nothing he gathers is on a card.
- Today, paused: no stake anywhere, the tooltip says the chest opens after riding, Nixxle posts no card.
- The dashboard at 390 and 1280 px wide (Today, Wagers, Bags): the same cards, no error in the console.

## What was fixed (each with a test that failed before)

1. **A tap moved the other cards.** Placing a card sized every card again out of what was left after its stake, the
   placed card included, so its stake counted twice. On the real cards, after ✅ on Wastewander and ❌ on Cat Carrier,
   the Bauxite ×7 Nixxle had already posted fell to ×0 on the dashboard and in the game, and a ✅ on it would have
   recorded "Placed wager Bauxite ×0". Now the cards are sized once, the placed ones among them: a tap moves no
   other card, and together they still stay within what is free. Test: tests/test_war_chest_rehearsal.py.
2. **The game's riding fund counted the War Chest.** The Quest Log and the tooltip read 14g 47s, the plan 10g 48s.
   The game now counts his gold less the chest's free part, as the plan does (tests/test_addon.py).
3. **The headline left the long shots out of "to buy"** ("3 to buy" beside four cards), and the day's minutes counted
   the bet generator's buys instead of the cards' (both 15 minutes today; tests/test_plan.py).
4. **Long shots he holds did not count against the quarter** (59s 68c today; tests/test_wagers.py, test_bets.py).
5. **A card on something he holds could take a new stake**, a second gold on one item (none today; test_wagers.py).
6. **A skipped card still counted**: in "Staked on today's cards", in all staked wagers together, and in the Quest
   Log's sums (tests/test_wagers.py, test_addon.py).

## Open choices (his; nothing here was changed)

1. **Untested odds take real gold.** Bauxite's 100% runs to Feb 4, past the 5 days the odds have been graded for, and
   its card says so; it gets 21s 28c as a tryout long shot. If untested odds took no stake: 3 cards, 1g 93s 18c,
   expected +1g 9s 62c (Wastewander ×29: the freed slot goes to a card that then ends too small).
2. **The swing record lets the big stakes through.** Swing and event cards weigh 2, the most, from a paper record of
   120 results, 66% hit, +65% (event: 34 results, 100% hit). That record counts a win at once and a loss only at its
   date, so it reads better than it is (being reworked now). At weight 1 the day is about the same (4 cards, 2g 36s
   61c). At 0.75 ("not yet better than luck") or less nothing is staked at all: a tryout stake is at most 25s, one Cat
   Carrier or Seed Hybridizer costs more, and the rest end under the 20s expected that makes a trip worth it.
   *Later the same day*, with the record counting a result on its date (the paper record's fix, merged beside this):
   swing cards still weigh 2, from 93 results at their date, 56% hit, +60% (data of 06:20 UTC); event cards are a
   tryout again (0.5: none has reached its date). No event card was staked here, so the first day is unchanged.
3. **A skip keeps its share.** With Cat Carrier skipped its 51s 94c stays unused that day. If a skip freed it:
   Wastewander ×36 (98s 28c), and Pyrite ×10 (20s 40c, another untested long shot) joins: 2g 2s 3c in all.
4. **Under 5g the chest is all his gold.** It is 5g less what his wagers hold, or his gold if that is less. With 2g
   the day he trains riding: the chest is 2g, the riding fund (60) 0c, one card (Wastewander ×18, 49s 14c). Riding at
   60 is a reserve goal (1,100g), so by the letter of "bets never use gold reserved for the next goal" every copper is
   reserved; the code reads the Nov 28 decision (opens with riding, no second condition) as: the 5g carve-out first,
   the reserve gets the rest.
5. **At 60, buy alerts are sized from the 5g, not from what is free.** "Powerful Mojo crashed to 28%: buy up to 8 at
   59s 52c or less" (up to 4g 76s 16c) reached Discord beside 2g 22s 65c of staked cards and 3g 98s free: about 7g in
   all, the rest from riding's gold. Options: size an alert from what is free after the cards (3 at most today), keep
   it outside the chest as now, or keep buy alerts off until riding at 60.
6. **Bargains.** Today shows only bargains under 1g while the chest waits; the cap lifts the day it opens, though he
   still saves for riding at 60. Today's one bargain costs 1s 34c (Rugged Leather), so nothing changes yet.
7. **A card that ends too small still takes a slot and a share.** Today 2 of the 6 slots went to cards that ended under
   20s expected (Minor Troll's Blood Elixir, Stranglevine). Leaving such cards out first: 5 cards, 2g 53s 97c,
   expected +1g 68s 38c (Wastewander ×36, and Pyrite ×10 joins).

## Seen, not changed here

- A card Nixxle posted is not edited when a later run (new prices) changes its stake; a ✅ then records the new
  quantity, which can be ×0 ("Placed wager X ×0"). The fix above removed the case where nothing had changed.
- A card that rides along under another card on the same item can take a share and a slot before it is zeroed, and
  "all staked wagers together" would count it. No such card had a stake today.
- Today's short wager list shows Bauxite's 100% without the "untested past 5 days" that its card on the Wagers page,
  Nixxle's card and the game carry.
- The Wagers page reads "Odds check: 156 of 50 wagers graded so far": the odds check is being reworked in another
  branch.
