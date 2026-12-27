# Are flip alerts too slow? (Dec 27, 2026)

Scripts: `research/studies/flip_speed/` (run with the data branch's worktree as the working directory:
`python3 ../research/studies/flip_speed/flips.py`, then `snipe.py`). Derived numbers only.
Data: house 114, Nov 28 - Dec 27 19:16 UTC, 635 hourly looks.

## Merchant flips (listings under what a vendor pays), learn/flips/114
- Real flips (leaving out the Dec 7 wrong-vendor-price camping reagents and Blinding Powder, which merchants refuse):
  1,732 sightings in 28 days, 46g in all if every one had been bought at the snapshot. 20s+ ones: 1.7 a day, ~0.87g a day.
- Still there one hour later: 3% (under 5s profit), 1% (5-20s), 3% (20s-1g), 0% (1g+).
- The only flips that lasted were false ones (vendor price wrong or no merchant buys them).
- Example: Runecloth at 1s21 x70 (16.8s) in the Dec 27 01:16 UTC snapshot, Discord alert at 01:20; gone by 02:16.
- Alert delay: Discord goes out ~4 min after Blizzard's snapshot, but the snapshot is hourly, so a listing seen was
  already up to an hour old, and cheaper ones were taken before any snapshot saw them (price-gaps note, Dec 21).

## His own flip record (ledger events flip=true)
- 11 Linen Belts at 20c (merchant 22c) Dec 1; 1 Blinding Powder Dec 12 (merchants refuse it); 1 Falchion Dec 27
  at 4c under merchant. Net: about nothing.

## One-off cheap listings (the Bargains rule: under 0.7x the usual lowest, few units)
- ~240 a day; 8% gone by next hour, 66% still there. Bought one hour late and sold at the next 72 h median lowest
  less the 5% cut: median -8%, 43% win. The cheap ones that last are mostly not bargains (thin or falling goods).
- Same as the lab's CONCLUSION (Dec 14): no buy list works for a player one hourly snapshot late.

## Decision
Owner, Dec 27 (decision card "Turn off the flip and bargain alerts that arrive too late?"): **Remove flips entirely**.
The alerts, the addon's toast, Flips tab and page, Search flips, Sell flips, the watch list and the dashboard's
bargains are gone; the hourly record in `learn/flips/` stays, so this can be measured again.
