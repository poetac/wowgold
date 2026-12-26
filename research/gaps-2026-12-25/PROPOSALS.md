# Proposals from the gap-closing pass that need the owner's word (Dec 26, 2026)

A1, B1 and C have his word (Dec 25, 2026, 6:35 pm Phoenix) and are applied in PR 200; each says so under its
heading. The others are open.

Not applied by the integration. Each: file, exact change, why, evidence. Source write-ups: the files beside this one
(copied to the repo as `research/gaps-2026-12-25/`).

## A. Addon (in-game code: nothing merges before he tries it in the client)

### A1. `addon/WowGold/Loot.lua` lines 56-58: disenchant rows for greens of item level 51 and up
**Approved by the owner Dec 25, 2026, applied in PR 200** (addon 0.11.3; numbers only).
- Now:
  `{ 55, 175, { DREAM, 0.75, 3.5 }, { LETERNAL, 0.20, 1.5 }, { SBRIL, 0.05, 1 } },`
  `{ 60, 200, { ILLUSION, 0.75, 1.5 }, { GETERNAL, 0.20, 1.5 }, { LBRIL, 0.05, 1 } },`
  `{ 65, 225, { ILLUSION, 0.75, 3.5 }, { GETERNAL, 0.20, 2.5 }, { LBRIL, 0.05, 1 } },`
- Proposed:
  `{ 55, 175, { DREAM, 0.73, 3.6 }, { LETERNAL, 0.24, 1.65 }, { SBRIL, 0.03, 1 } },`
  `{ 60, 200, { ILLUSION, 0.74, 1.55 }, { GETERNAL, 0.23, 1.6 }, { LBRIL, 0.03, 1 } },`
  `{ 65, 225, { ILLUSION, 0.74, 3.5 }, { GETERNAL, 0.22, 2.5 }, { LBRIL, 0.03, 1 } },`
- Why: the rows are Classic's 75 / 20 / 5. The loot hint overstates the shard chance (5% assumed, 3% observed) on
  every green from item level 51 up and understates the essence a little.
- Evidence (sourced, Wowhead Forever `disenchanting` lists): 51-55 armor Dream Dust 73% x3.6, Lesser Eternal 24%
  x1.67, Small Brilliant 3% (n = 1,561 over 6 items); 56-60 Illusion 74% x1.55, Greater Eternal 23% x1.6, Large
  Brilliant 3% (n = 342; 404 with Earthenweave Cuffs 254131); 61-65 Illusion 74.4%, Greater Eternal 22.1%, Large
  Brilliant 3.3% (n = 806, Runecloth Shoulders 13867; counts per roll are ranges only, so 3.5 / 2.5 are kept).
  enchanting.md section 2c. `config/income60.yaml` `green_56_60` already uses the observed odds.

### A2. `addon/WowGold/Loot.lua` lines 12 and 280 (comment / text only)
- Change: "Forever has no skill gate" for disenchanting -> label it "guides (wow-professions and two more), unchecked".
- Why / evidence: no primary source. Wowhead Forever item pages carry no "requires Enchanting (N)" line and the UI
  source holds no error strings. It matters above item level 60 (Classic: 61-65 needs 250; he is at 225).
  enchanting.md section 2a. His check: disenchant one green that requires level 56+ at skill 225.

### A3. Gear in the game through Auctionator (new feature, proposal only)
- (1) a "gear" shopping list made through `Auctionator.API.v1` from names the dashboard picks, searched in
  Auctionator's own window with one click (the only way to see live suffix listings).
- (2) Goblin Scout keeps suffix pieces instead of dropping them (`addon/WowGoldScout/Scout.lua:236`), recording the
  suffix name with the sighting (would give the names of Auctionator's suffix numbers; 7 of 52 are known).
- (3) Item stats from `GetItemStats` in game into the sync (our item table has no stats).
- Why / evidence: gear.md section 3c and row 15. Standing decision of Dec 15: no new in-game feature merges untested.

## B. `config/settings.yaml` `capital.*` (his gold goals)

### B1. `capital.goals.gold.budget`, the `training` line (about line 238-240) and its comment (lines 214-222)
**Approved by the owner Dec 25, 2026, applied in PR 200.** His answer to (b): "I'll stick to healing ranks only now".
The healing-ranks table stays the budget for 54-60 (14g 40s); his bills at 48, 50 and 52 are in the comment;
`owner.class_training: healing_ranks` filed as finding R20261226-0142-18; the gold study's band is 71g / 196g / 290g.
- Now: `levels: {48: 1.62, 50: 5.4, 52: 2.16, 54: 2.25, 56: 4.68, 58: 2.43, 60: 5.04}` (healing ranks only: 9g 18s
  for 48-52, 23.6g for 48-60).
- Proposed, one of: (a) replace 48 / 50 / 52 with what he paid (11.61, 16.2, 19.49) and mark 54-60 as unknown until
  `wowgold training` has his trainer window (estimate 50g to 75g); or (b) keep the healing-ranks table and ask him
  whether he means to keep buying every rank (Shadow ranks too) from 54.
- Why: he buys every rank, so the goal line understates training by about five times.
- Evidence (measured, Accountant Classic and his gold log): 11g 61s at 48 (Dec 20), 16g 20s at 50 (Dec 22), 19g 49s
  at 52 (Dec 24, plus 5g 26s at a second trainer the same day): 47g to 53g where the settings count 9g 18s.
  goldplan.md correction 2 and section 4. The gold study now says 50g to 75g for 54-60 (applied: study text only).

### B2. `config/settings.yaml` lines 44-45 (`fees.deposit_fraction_24h` comment) and `src/wowgold/plan.py` lines 36-43 (comments)
- Change the wording "the game rule (5% / 20% / 60% for 2 / 8 / 24 h ...; Blackwater 5x)" -> "the 8 h rate (20%) is
  measured on 243 of his sale mails to Dec 25; the 2 h (5%) and 24 h (60%) rates and Blackwater's 15% and 5x deposit
  are Classic's, unchecked in Forever". No value changes.
- Also `plan.py` lines 39-43 comment: add "Rerun on Dec 18-25: the tide holds; the 8 h gain is about 1 point (count)
  and reversed under the certain reading; the 2 h contrast did not repeat (80% against 82%). His own posts are all
  8 h." And `docs/API_NOTES.md` line 19: mark "Blackwater 15% with 5x deposit" as "guide (conquestcapped), unchecked".
- Why not applied: the settings line feeds what the Arena charges (bets). The plan.py and API_NOTES comments are
  harmless and could go with it in one PR.
- Evidence: goldplan.md section 6 (cut 5% on 314 of 336 sale mails; 8 h deposit 20% on 243 of 286; no sale mail from
  a 2 h or 24 h post). His check: the Deposit line for one Mooncloth at 2, 8 and 24 hours (expected 2s, 8s, 24s).

### B3. Goal lines that quote Tailoring 231-300
- `config/settings.yaml` comment near line 209 ("Tailoring to 254 can go any time, the rest after the first raid
  week") and CLAUDE.md's plan section ("Runecloth Belts to 254 any time (about 9g net when disenchanted), the rest
  (about 240g)"): now Belts to 253 (about 11g net), the rest about 170g, about 180g in all (125g to 227g).
- CLAUDE.md, the mage line ("Alchemy kept"): add "the Arcanite transmute needs Alchemy 275 (Artisan) and Gadgetzan
  recipes; 225 to 275 unpriced" (glas.md C1).
- Why not applied: CLAUDE.md and `capital.*` are his; the session may not edit CLAUDE.md. Evidence: tailoring.md
  section 4; `wowgold profession tailoring --from 231 --to 300 --disenchant` = 181g 35s at Dec 25 23:15 UTC.

## C. Collect: keep per-suffix Auctionator rows (changes what the data branch holds)
**Approved by the owner Dec 25, 2026, applied in PR 200** (the suffix files, `static/suffix_items.json` and
`gear-search --suffix`; the `probe` run named under "Related" is not part of it and stays open).
- File: `src/wowgold/auctionator.py` `import_file`. Also write
  `backfill/auctionator/pve-horde/suffix/<day>.csv` (`item, suffix, min_low, min_high, qty`; about 23,000 to 35,000
  rows a scan day, roughly 0.6 MB) and `static/suffix_items.json` (the 1,621 suffix bases; `gear-search` already reads
  it when present and then marks those pieces "any suffix").
- Why: our rows are per base item, so "of the Owl" cannot be told from "of the Whale"; on item-days with 3+ suffixes
  the median suffix costs 1.56x the cheapest and the dearest 9.1x. With the suffix names this allows
  `gear-search --suffix`.
- Evidence: gear.md rows 5, 6, 10, 11 and section 3 (a2). His data, so not under the 30-day rule.
- Related, needs his API secrets (Actions only): a `probe` run printing the keys of `auctions[0]` and its `item` for
  house 114, to see whether Blizzard's auction API carries `bonus_lists` (gear.md row 8).

## D. Other items a session should not decide alone
- `research/studies/gold_to_raiding.py` lines 35-38: read `NIGHT_CORE` / `NIGHT_EXTRA` from `config/shopping.yaml`
  so the study and the coach page price one list (goldplan.md correction 5). Not applied: the task said not to
  change the script; the study's text now states both lists.
- `src/wowgold/profpath.py`: check `requires` against his synced reputations (the addon syncs them since 0.4.0)
  instead of carrying it as text (tailoring.md 5e). A reader-only follow-up; not in this pass.
- Analysis files outside the repository (`/mnt/project-files/analysis/alchemy-engineering-225-2026-12-24.md`,
  `leatherworking-blacksmithing-225-2026-12-24.md`, `legacy-points-2026-12-19.md`, `lw-bs-225/*.yaml`): the exact
  corrections are in glas.md ("Exact corrections") and legacy.md ("Exact edits proposed"). Not touched.
- The mage's income: remove Refined Deeprock Salt (the Salt Shaker requires Leatherworking 250 and the plan drops
  Leatherworking at 225) and price Alchemy 225 to 275 before promising the Arcanite transmute (glas.md C1, C8).
- Nothing in this pass touches `ledger/bets.yaml` or the War Chest, and no finding asks for it.
