# Notes behind `../dungeons-healer.md` (Dec 27, 2026)

- `casts-map<id>.txt`: every creature players met in each dungeon on Forever builds, from EG Link's combat logs
  (github.com/JIVESCORP/eg-link-output-wowf, CC BY 4.0, Efficient Games; all builds 1.60.1.70205 to 71619 merged),
  one line each: level range, max health seen, deaths logged, and each spell cast with its count and, from Forever's
  client tables (wago.tools, product `wowf`, build 1.60.1.71619), its dispel type and mechanic. Maps: 109 Sunken
  Temple, 230 Blackrock Depths, 2974 Blackmaw Hold, 429 Dire Maul (all wings), 229 Blackrock Spire (Lower and Upper).
  A few names are Korean where only a Korean client logged the spell; `dump.py` now prints the client's English name.
- `dump.py` (full lines with spell text), `compact.py` (the files here), `sp.py <spell ids>` (text, duration and
  effects of any spell). They expect EG Link's creatures merged into `/tmp/cre.json` (the merge is the first block of
  this README's history: loop over `data/wowf/*/creatures.json`, keep creatures whose combat-log positions are on the
  map) and the wago CSVs in `/tmp/db2/`.
- `loot.py`: every item a priest can use that drops in these zones (wowsims/forever db.json), scored with the Holy
  weights of README section 11 at 53-55 and the Shadow preset, against his gear in `ledger/inventory.json` (data
  branch, Dec 27 10:24 UTC). Uses the gear-rankings harness (`/mnt/project-files/gear-rankings/harness-2026-12-26.tgz`).
  `loot-shortlist.txt` adds Wowhead's Forever drop chance from each tooltip.
- `quest-rewards.txt` (`qr.py`): each quest's reward choices from the server's quest records, scored the same way.
  The page adjusts gains for gear he owns but does not wear (Devout Gloves, Earthenweave Mantle, Theka's Last Breath).
- Spell numbers worth knowing (DB): Vicious Maul 1245164 (30% + 10%/s for 10 s), Nightmare Detonation 1246362 /
  1246364 (50%), Crimson Wrest 1246456 (fear aura, no mechanic), Intimidating Roar 1242884, Curse of the Satyr
  1310285, Writhing Mass 1302780 (2.5 s), Hex of Jammal'an 12480, Deep Slumber 12890, Cause Insanity 12888, Mother's
  Milk 16468, Veil of Shadow 7068, Mark of Flames 15128.
