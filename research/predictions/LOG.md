# Prediction log

One dated line per freeze, score, void or grader disagreement, written by `wowgold predict`. Never edited.

- 2026-12-14 freeze P2026-12-enchanting-endgame-q1: lead 63 days, base {"Large Brilliant Shard": {"114": 20445.5}, "Greater Eternal Essence": {"114": 34772.0}, "Illusion Dust": {"114": 1513.0}, "Nexus Crystal": {"114": 494373.0}}
- 2026-12-14 freeze P2026-12-mooncloth-q1: lead 77 days, base {"Mooncloth": {"114": 474850.0}}
- 2026-12-14 freeze P2026-12-mooncloth-q3: lead 266 days, base {"Mooncloth": {"114": 474850.0}}
- 2026-12-14 freeze P2026-12-raid-kit-q1: lead 77 days, base {"Major Mana Potion": {"114": 16531.0}, "Greater Mageblood Elixir": {"114": 14282.5}, "Dark Rune": {"114": 15199.0}, "Sage's Tea": {"114": 2387.0}}
- 2026-12-14 freeze P2026-12-runecloth-q1: lead 77 days, base {"Runecloth": {"114": 489.0}, "Bolt of Runecloth": {"114": 2803.0}}
- 2026-12-14 grader: predictions.py changed after the five December freezes (git's output is now read as UTF-8, for CI's EncodingWarning check; no scoring logic changed). Frozen grader 5891617e…, current 13eba685…. The frozen cards stand as written.
- 2026-12-14 freeze P2026-12-enchanting-endgame-q3: lead 266 days, base {"Large Brilliant Shard": {"114": 20445.5}, "Greater Eternal Essence": {"114": 34772.0}, "Illusion Dust": {"114": 1513.0}, "Nexus Crystal": {"114": 494373.0}}
- 2026-12-14 freeze P2026-12-flask-q2: lead 169 days, base {"Flask of Distilled Wisdom": {"114": 297141.0}}
- 2026-12-14 freeze P2026-12-raid-kit-q3: lead 266 days, base {"Major Mana Potion": {"114": 16531.0}, "Greater Mageblood Elixir": {"114": 14282.5}, "Dark Rune": {"114": 15199.0}, "Sage's Tea": {"114": 2387.0}}
- 2026-12-14 freeze P2026-12-raid-runup-q2: lead 107 days, base {"Major Mana Potion": {"114": 16531.0}, "Greater Mageblood Elixir": {"114": 14282.5}, "Flask of Distilled Wisdom": {"114": 297141.0}, "Greater Cleric's Elixir": {"114": 11695.0}}
- 2026-12-14 grader: red team (REDTEAM-2026-12-14.md). Correction to the line above: the five were frozen under 5891617e, the four later ones under dc70a999 (main's file; 13eba685 is no committed version), and dc70a999 changed more than git's encoding (priors baseline, auto spread, play calls); the five cards' grade is unchanged (checked on 2,000 random outcomes each). Now 9ba6ea75: score waits while the data ends before the window, reads the one freeze line (CRLF as LF), notes newer rules, adds `standstill` and `pooled`; freeze refuses a good with no base. No frozen card's scoring rule changed. The frozen cards stand as written.
- 2026-12-14 grader 9dd9a92b (before any card is scored): the record's rules change, no card's grade does. The record's interval is 95%; cards sharing a good on a house and a base window are one cluster (the nine first cards are now one vote); a BEAT that standing still also earns votes 0; SKILL SHOWN also needs pooled WIS below no_change_spread where the cards carry it; score records when the card's hash line was first committed (REDTEAM-2026-12-14.md R3, R6, R8, R10, R12).
- 2026-12-14 freeze P2026-12-high-herbs-q1: lead 91 days, base {"Mountain Silversage": {"114": 1492.0}, "Plaguebloom": {"114": 2099.0}, "Icecap": {"114": 1599.0}}
- 2026-12-14 freeze P2026-12-leather-q2: lead 126 days, base {"Rugged Leather": {"114": 1420.0}, "Thick Leather": {"114": 522.0}, "Devilsaur Leather": {"114": 8549.0}}
- 2026-12-14 freeze P2026-12-disenchant-q2: lead 140 days, base {"Large Radiant Shard": {"114": 13148.0}, "Greater Nether Essence": {"114": 17086.0}, "Dream Dust": {"114": 2137.0}}
- 2026-12-14 freeze P2026-12-felcloth-q3: lead 203 days, base {"Felcloth": {"114": 6600.0}}
- 2026-12-14 freeze P2026-12-fire-protection-q3: lead 245 days, base {"Greater Fire Protection Potion": {"114": 10969.0}}
- 2026-12-14 freeze P2026-12-black-lotus-y1: lead 328 days, base {"Black Lotus": {"114": 124499.0}}
- 2026-12-14 grader ffdacc82 (red team REDTEAM-2026-12-14b.md S1, before any card is scored): `standstill` now reads each good's last valid day up to the last market day closed at the freeze (`seen_until`: frozen.at), not the base window's last day, so a base that ends days before the freeze (Dec 2-6, frozen Dec 14) no longer hides the moves watched in between. No card's grade changes; the record's vote can: P2026-12-high-herbs-q1's standstill reads Dec 12 (BEAT) instead of Dec 6 (LOST), so a BEAT of that card votes 0. The nine first cards and the three Dec 12 bases read the same day as before. The frozen cards stand as written.
