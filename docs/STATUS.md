# Status (handoff)

_Where things stand, what waits on the owner, and the latest dated entries. Older entries (Nov 27 to Dec 2) are in
`docs/notes/status-log-2026-11-27-to-12-02.md`, word for word; why things are the way they are is in
`docs/DECISIONS.md`. A session adds its dated entry under "Log" and keeps the three sections above it true._

## Where things stand (Dec 29, 2026)
Read this block first; the dated blocks below are kept for their measurements and rules. The plan itself is one
section of CLAUDE.md, "The plan as of Dec 28, 2026".
- **The character** (his Dec 28 evening save): Edgarr 55, 865k XP to 60, 45.1g. Holy and Shadow on dual spec. Tailoring
  232, Enchanting 225, First Aid 225. The mage, Glas, is 19 (Tailoring 126, Skinning 75, to be dropped). He plays on
  the Mac laptop; the PC is parked.
- **Level 60: about Jan 5** at the 55.4 hours a week he logged in over the last seven days (Jan 6 to 9 at his own recent
  pace). There is no raid date: "No rush to first raid" (owner, Dec 28).
- **What changed on Dec 28** (his answers, DECISIONS.md, Dec 29): no raid deadline; Enchanting 225 to 300 before 60;
  every Mooncloth cast sold; Glas stays at about 20 with trades to 225 only; one healing set judged on boss fights;
  buddy gear on demand only; 5g kept in bags on top of training money.
- **Enchanting to 300** before 60 (owner, Dec 28) by the oil route, about 57g net at Dec 30 prices: the Jan 1 Mooncloth
  pays 225 to 276, the Jan 5 one 276 to 300; training at 60 comes from the Jan 9 cast (gold study, section 10).
- **Mooncloth**: the next casts are ready Jan 1, 10:15 am and Jan 5, 9:15 am Phoenix, then every 95 hours. The price
  falls about 1.5% a day.
- **Legacy points**: 7 earned of 65, spent as Well Rested 5 and Talented 2. 16 is the cap a character can spend.
- **The War Chest is paused until he says `goal done warchest_go`** (rule 2). Every card is paper-traded.
- **Addons**: the repository and his game both have Goblin Ledger 0.16.1; the in-game checks under "Waiting on the
  owner" can happen now.
- **Read before advising**: `research/priest/README.md` (the priest), `preraid-path.md` (gear),
  `dungeon-plan-preraid.md` (dungeons), `docs/FOREVER-SYSTEMS.md` (each Forever system) and `research/gaps-2026-12-25/`
  (gold, trades and Legacy facts with their grades).

## Where things stood on Dec 21, 2026 (the review)
- **The character, measured** (synced Dec 21): priest level 49 (102k of 141k), gold 23.8g (7.0g on Dec 14). Dec 14-21
  he logged in 15.0 hours on the priest and 3.1 on the mage (Accountant Classic), in a busy work week (he expects much
  more play once it eases, owner Dec 21), and made 360k XP: 24k per logged-in hour. 1.82M XP is left to 60.
- **Level 60**: at last week's hours and mix, about Jan 25. Jan 12 needs about 25 logged-in hours a week at that mix,
  or about 34 hours of dungeons in all (54k an hour, measured on only 3 runs). Earlier dates on record (Dec 30 on
  Dec 14, Jan 2 on Dec 17) came from stated hours and were wrong; Dec 20's Jan 20 was the first measured one.
- **Gold, Dec 14-21** (Accountant): quests 19.5g and merchants 23.4g brought it in; the auction house took 30.1g and
  returned 18.7g (net -11.4g); training 12.5g. The week ended +16.8g.
- **What works**: the hourly collection (no missed hour since Dec 16), the forecast (its error is 16% under "no change"
  at 1 day and 12% at 3 days over 18 scored days, its 80% band holds 79%), measuring from his own records, and the
  habit of finding and fixing our own wrong numbers.
- **What does not yet**: addon work piled up behind in-game tests (four PRs; merged Dec 25 on his word, the in-game
  check is under "Waiting on the owner"); PRs under the 24-hour veto were not merged when the window ended; four plan
  documents in five days; an outside figure passed on as fact (Dec 21). The rules under "How to work" in CLAUDE.md
  cover the last three.

## Priest min-max, second pass (Dec 25 night)
- `research/priest/README.md` section 9 and `research/priest/notes-2026-12-25-minmax/` (18 notes, two model scripts):
  Shadow casts to the kill (no wand finish), Prayer of Mending and Penance on cooldown, new stat weights, gear by level
  from the simulator's item database, raids, battleground PvP, addons. The owner's page:
  https://claude.ai/artifact/JZo2sJn1ZTioNAEJLbvh1N
- The priest's leveling kit follows his rule "the best I can use, fewer kinds" (`config/consumables.yaml`).
- The kit also carries the camp (Basic Campfire Kit, Fish Bowl; Camp Tents to hand to a leatherworker), from the
  camping note, so the auction panel lists it (owner's ask, Dec 25 2:13 am).
- Next: his two talent panes and character sheet (not synced) replace the models' guesses; `gear.py` weights,
  `gear.yaml`, `enchanting.yaml` and `raid_ready.yaml` fixes listed in DECISIONS (Dec 25 night).

## Open pull requests (keep this list true)
- **AH value check and quiet writ spikes** (PR 266, Jan 2, `research/studies/2027-01-02-ah-value.md`): under the 24-hour veto,
  window ends **Jan 2, 11 pm Phoenix**. Alerts only: spike alerts on goods whose whole market trades under his floor
  stay off his phone. Also: `ah_value.py --since` and the monthly coach's rerun of it (research/coach-2026-12-14/README.md).
  The `tailoring-300` shopping list (config/shopping.yaml; gated on level 60) has his yes (card, Jan 2, 1:52 am Phoenix).

- **Gear library** (Jan 2): `library/gear/` + `wowgold bis`, best gear from every source for 25 builds at every level. Docs,
  data and a read-only command (no addon, bets or gold): under the 24-hour veto. A second pass the same night (set bonuses
  and caster procs simulated, healer and tank effects estimated, flags on rare drops and battleground vendors) restarted
  the window: it ends Jan 3, ~1:30 am Phoenix.

- **Priest gear checked against the gear library** (Jan 2, `research/priest/preraid-path.md` section 8, two rows in
  `dungeon-plan-preraid.md`): docs only; Devout 5-piece and Robes of Insight checked after the library's second pass; 24-hour veto ends Jan 3, about 1:30 am Phoenix.
- **Forecast v3 live** (PR 267, Jan 2, `research/studies/2027-01-02-forecast-v3-live.md`): v3 with fallback only on
  HARMS, on his card of Jan 2. Merges when CI is green; recheck on the Jan 12 scoring day.

261 (the Dec 28 research update and the name-check fix) merged Jan 1 after its 24-hour veto passed with no objection.

- Priest gap pass, Jan 2 (`research/priest/notes-2027-01-02-gaps/`; docs plus one recipe count in `config/professions/enchanting.yaml`): 24-hour veto ends Saturday Jan 2, 11:30 pm Phoenix (not Friday night); the next session merges it if he has not said no.

Before it: none open (Jan 1, 9 am Phoenix). 261 (the Dec 28 research update and the name-check fix) merged Jan 1 after its
24-hour veto passed with no objection.

Merged Dec 30 on his tap ("Merge them now", 3:50 pm Phoenix), each brought up to date with main and the full suite
run on the result: 254 (are battlegrounds broken? `research/endgame/notes-2026-12-30-pvp-queues.md`), 255 (patch
check, `research/news/2026-12-30-patch-check.md`), 256 (gold and profession tips), 257 (leveling and system tricks,
`research/priest/tricks-2026-12-30.md`) and 258 (priest forum pass: Weapon - Insight on hold, a shield build, Mending
clashes; the talent reset in it is not planned). Also merged Dec 30: 252 (Enchanting to 300 by the oil route), and
249, 250, 251 and 253 (after their 24-hour veto). Merged Dec 28 and 29: 240, 242 (three gear sets), 243 (stock
enchant and profession mats), 244 and 245 (protection and raid potions), 246 (raid guilds), 247 (no date for the
first raid).

Merged Dec 28 evening on his word ("install all updates after you merge any open changes", 3:03 pm Phoenix), each
brought up to date with main and the full suite run on the result: 238 first (Rumsey Rum Black Label on the regular
kit, addon 0.16.1; main's Goblin Ledger matches addon-test/GoblinLedger-0.16.1-test-build.zip file for file), then
233 (which buffs add and which cancel; its conflict with 238 in config/consumables.yaml kept 238's rum and Greater
Fortitude lines and 233's Arcane Intellect note), 236 (pre-raid healing path) and 237 (dungeon plan 54 to
pre-raid). 234 was closed by its own thread.

Merged Dec 28 on his word ("permission to merge any open work and continue working through the night", 2:32 am
Phoenix), each brought up to date with main and the full suite run on the result: the addon stack 227 (consumables
restock, 0.14.0), 228 (kit check window, 0.15.0) and 230 (PvP kill tracker, 0.16.0), then 232 (Goblin Scout 0.3.2,
the "blocked from an action" fix), 229 (talents and Legacy perks, the order to 60) and 231 (Blood Shard buffs). The
addons on main match the test build addon-test/GoblinLedger-0.16.0-test-build.zip file for file (it leaves out only
the placeholder WowGold_Data.lua, which the installer keeps). Earlier the same night: 226 (no market sell alerts for
his kit consumables).

Merged Dec 27 evening: 225 (Clock.lua, addon 0.13.0, after his in-game check: "i reloaded - i like the changes"),
221, 222 and 223; and on his word ("Merge that and anything else now") 218, then 208-217. Earlier: everything open
on Dec 25 and Dec 27 morning (log).

## Where things stand (Dec 20, 2026)
- **Direction, Dec 13 (owner, after the audit; DECISIONS.md, Dec 13)**: a long-term coach and play caller, calls a
  quarter to a year out written before and scored once. No new short-horizon trading work; the lab is closed.
- **The goals (owner, Dec 13; gold long-term, owner Dec 19)**: level to 60 for the raid week of Tue Jan 12, and make
  gold overall, leveling first. Riding was bought Dec 12 at 44.
- **Dec 20 sync**: Edgarr 49 (66% in), 1.83M XP to 60; Enchanting 200/225 (Artisan next, Uldaman), Skinning 284,
  Tailoring not yet trained on the priest (the alt Glas, 19, has 126); 17g 80s and about 40g of goods (192
  Mageweave and 80 Silk kept for Tailoring, consumables for the next levels). Gold -7g 25s this week: 81g 68s bought on
  the auction house against 37g 84s sold.
- **Level 60, one date, Jan 20** (fixed Dec 20; it read Jan 2 and "on track" on the bar, Jan 15 on the coach page,
  Jan 10 in raid readiness): 72 hours of play at his own 25k XP a logged-in hour, at the 16.5 hours a week he was
  logged in since Dec 14. Jan 12 needs 22 logged-in hours a week. While XP comes in he earns 32k an hour (66% of his
  logged-in time earned XP); dungeons measured 54k an hour against 28k questing (Dec 7-20).
- **Gold work only where it beats what normal play pays an hour** (owner, Dec 4): the alert floor (1g, 10g at 60;
  50s to sell stock he holds) is unchanged. Mount first still holds as a rule, but no reserve goal is open: the epic
  mount (riding60, 900g at Honored with Undercity, first epic mount included; corrected from 1100g Dec 14) is tracked,
  not reserved (his choice, Dec 13). The War Chest reopened at riding (Dec 12), grew to 25g (Dec 14) and is
  **paused until the Tailoring switch** (`paused_until: tailoring230`, Dec 15; since Dec 25 `warchest_go`: his word).
- **Dec 15 rules** (CLAUDE.md "Standing decisions"): data analytics first; the strict forecast fallback; no new addon
  buttons or in-game features merge until tried in the real client.
- **The reset of Dec 11 stands otherwise**: the addon update and a PC heartbeat, research only where a study names
  the decision it changes, and new modules, swarm waves, dashboards and Discord features paused until riding plus 30
  days (from Dec 12, so about Jan 11). The Dec 13 refocus changes existing screens; it adds no module.
- **Running**: hourly snapshots of the seven houses around the clock (the Mac or PC heartbeat, and the always-on
  `watch` since Dec 14; a missed hour is alerted at once since Dec 15), forecast v2 live
  (Dec 2), wager cards on the hourly clock, the alert floor (#26, #27), Nixxle and the health alerts, the weekly
  forecast backtest. Market days Nov 28 to Dec 3 on house 114 covered 18.6 to 24 hours each: a day loses hours when
  no heartbeat runs. Since Dec 6 (round 3): a sales count for every good, the raid shopping list priced every run,
  the training dummy's record counted at each wager's date, and the Hardcore houses watched for their opening.
- **Scheduled sessions**: the list and times are in CLAUDE.md, "Scheduled work" (kept there, one place). The daily
  study's last run is Dec 16; the private lab has had no scheduled work since Dec 14. Nixxle warns when the daily
  study has not written to research/AGENDA.md for 36 hours (`wowgold health --study-commits`, to Dec 17).

## Waiting on the owner
Ordered by what each unlocks. Items from Dec 1-3 are listed as not confirmed done.
- [x] **The wager odds correction in settings** (R20261214-1827-03): applied Dec 27 on his yes (log, Dec 27).
- [ ] **Check Goblin Ledger 0.16.1 and Goblin Scout 0.3.2 in game** (0.16.1 is installed, his Dec 28 save) (0.10.0 through 0.12.0 and 0.14.0
      through 0.16.0 merged before any in-game test, on his word, Dec 25, Dec 27 and Dec 28; 0.13.0 he checked; the
      0.14.0-0.16.0 steps are the project's `addon-test/test-0.16.0-2026-12-28.md`): quit the game, then in his wowgold folder `git pull` and
      `bash mac/install.sh`, start the game, tick Goblin Scout again under AddOns. Checks: the 11 steps of the project's
      `addon-test/test-night-2026-12-21.md` (consumable ranks, `/scout` meter, `/gl debug` Legacy line, trainer bill,
      reward pick, `/gl xp`, town check); 0.12.0's auction house panel (a "Buy & sell" tab and a "Flips" tab, Search all
      searching the open tab only; Arena and Scout tabs hidden when empty); after one login and `/reload`, a session runs
      `wowgold quests` and reads `sheetApi` (0.11.0's quest log and character readings). The 0.9.0 lines (gear tooltip
      disenchant/auction/vendor, `/gl loot`) are still unconfirmed too. Tell a session what breaks.
- [ ] **The PC's sync token** (`windows/install-sync.ps1 -SetToken`, Contents: Read and write) and the addons
      switched on in the PC's game client (thread "Set up wowgold on Windows PC"). Not pressing: the PC is parked
      and he plays on the Mac laptop (owner, Dec 25).
- [ ] **The price alarm outside GitHub (5 minutes, free)**: a healthchecks.io check (period 1 h, grace 1 h) and its
      ping URL as the repository secret `HEALTHCHECK_URL` (docs/ALWAYS-ON.md, Dec 15). It emails when no fresh
      prices have come for about 2 hours, even if GitHub itself stops starting runs; nothing else can say that.
- [ ] **GitHub settings** no session can change: Settings > General > "Automatically delete head branches"; the
      rulesets in docs/DEVELOPING.md; Actions read-only default token; secret scanning and push protection.
- [ ] **Old refs from before the Nov 28 history scrub**: the tags `archive-2026-11` and `raw-2026-11` (point at the
      old main commit 9c4eb0e), the branch `weekly-squash` (applied Nov 28), and the Dependabot pull refs #3-#8
      (only GitHub Support can drop those). The lab's merged branches `claude/project-thread-n1n66u`, `-tiz6xe`,
      `-upp4ud`, `-yxzumx` (its Branches page). Merged branches here go with the `prune-branches` workflow.
- [ ] **Seven War Chest choices, due when the War Chest resumes (his `goal done warchest_go`)** (`docs/notes/war-chest-rehearsal-2026-12-06.md`,
      "Open choices"): untested odds taking real gold, the swing record's full weight, a skip's share, the chest under
      5g, buy alerts at 60, the bargain cap, cards too small to buy. Nothing changes until he answers.
- [ ] **The raid shopping list** (`config/shopping.yaml`) holds the lines of his document "Raid shopping list, bought
      cheap" (Dec 5): two nights as Holy, core and extras, Greater Fire Protection Potion for Onyxia. A changed
      quantity goes there (or tell a session).
- [ ] Optional: the private sync repository (docs/SYNC_REPO.md); friends' scans channel and webhooks
      (docs/FRIENDS.md); one look that no window flashes when the PC's tasks run.
- [x] **The prediction record's rules**: v3 since his yes of Dec 14, with the weekly factory session scheduled
      (Tuesdays 10:41 am Phoenix; it starts Jan 12). Listed as open until Dec 27 by mistake.
- [ ] **A research update between Jan 1 and Jan 7** (any session: "run a research update"): the event finder reads the
      Dec 9 raids once Dec 31's data close, and the hourly tree drops the unlock's first hours after about Jan 7.
      The Dec 11 hotfix is not on the calendar yet (the shock finder proposes it): without it, that step folds into
      the raids' decay.
- [x] **The side game** (`research/studies/2026-12-15-arena-audit.md`): both proposals have his yes since Dec 14
      and are in settings (`capital.link: placed_only`, `capital.play_money.guards`). Listed here as open until
      Dec 25 by mistake.
- [ ] In game, when convenient: the shells come out of the mail before Dec 27; check Auctionator's selected
      duration (8 h vs 24 h: all 375 of his logged posts are 8-hour posts, and 24 hours sells more); a bank alt for
      Frilled Lichen stays at level 25 or lower.
- [ ] **Proposals from the Dec 26 gap pass that need his word** (`research/gaps-2026-12-25/PROPOSALS.md` holds the
      list with the evidence). Approved Dec 25 and applied in PR 200: the addon's disenchant rows for greens of item
      level 51 and up (A1); Auctionator's per-suffix rows on the data branch (C); class training at the healing
      ranks only from 54 (B1: "I'll stick to healing ranks only now"). B2, A2 and D's raid list applied Dec 27 on his yes.
      Still open: gear in the game through Auctionator (A3) and the rest of section D.
- [ ] **One-minute checks only he can do** (each write-up in `research/gaps-2026-12-25/` ends with its list). The
      ones that move a plan: disenchant the next Earthenweave Cuffs he makes and one green of level 56+ (is there a
      skill gate at 225?); in Elderwild, Mount Hyjal, does Mez'dan offer "Threading a Solution"; the Legacy reset
      price on the confirmation box; the Deposit line for one Mooncloth at 2, 8 and 24 hours; on Glas, does Josef
      Gregorian show "Requires Level 20" on Expert; after a fifth reset in an hour, does a different dungeon still
      let him in; log in on Glas once so her Legacy sheet syncs.

## Next
- **Freeze the Hardcore launch cards** (written Jan 1): `wowgold predict freeze research/predictions/P2027-01-hc-normal-pull.yaml`
  between Feb 2 and Feb 4 10:00 UTC (before the launch), then the five Hardcore cards (`P2027-01-hc-*`) between Feb 8
  and Feb 10 10:00 UTC, each through a PR that merges before its deadline. Check first that the data branch holds the
  base window and that the Hardcore watch saw houses 115 and 112 open.
The sprint is chosen from `docs/ROADMAP.md` ("Now"). Open research threads, in the order the log left them, are in
the log's last "Next" (`docs/notes/status-log-2026-11-27-to-12-02.md`) and in `research/AGENDA.md`. From the alerts
work (his go, Dec 5): leveling mode, thumbs up/down per alert and the floor per town trip (done); his own gold an
hour once the addon update syncs.

## Log

### Jan 2, 2027: is the auction house tracking paying him?
Owner's ask (Jan 1): make sure the AH tracking provides value. Measured on his own log, Nov 28 to Jan 1
(`research/studies/2027-01-02-ah-value.md`, `ah_value.py`): 447g bought, 290g sold. He already buys 3.1% under the
7-day median; a patient max-price buyer would add ~12.5g on consumables and mats and ~11g (24%) on 46g of gear. The
shopping list's wait calls were right 4 of 5. Spike alerts to the phone: 1 of 29 ever saw a sale at the spike price,
15 were two Craftsman's Writs: now capped by what buyers spend a day (`anomalies.spike_units`). Next, ranked: the
suffix's usual price in game when buying gear (addon, his word), match the lowest when posting, max prices on the
Tailoring 300 list, a monthly rerun.

### Jan 1, 2027: monthly coach (scheduled session)
- Scored: none. No card's `score_on` has passed (the first two are Feb 11: P2026-12-leather-q1, P2026-12-raid-herbs-q1).
  Summary line: "Predictions: 17 frozen, 0 scored; next scored Feb 11". Record: NOT YET (v3); factory 0 frozen.
- Coach page, read against the data: one call, "Pristine Leather +211% at the same hour on most Normal houses". Checked
  hour by hour: on 114 the lowest listing jumped to 6.7s early on Dec 31 (16 listed) and was back at 1.5-1.9s by that
  evening and on Jan 1, level with Dec 29-30; 117 and 124 spiked about tenfold and kept about twice their old level,
  113 and 116 rose 40-50%. A real cross-house move that mostly reversed on 114, and he has no Skinning or
  Leatherworking: **no big call for him**. Left for the Jan 2 research update to explain (a new use in the Dec 28
  update?). Gold 5.8g, level 56, 60 about Jan 14 at 27.7 logged-in hours a week. Epic mount (900g): Dec 1, 2027 at his
  21-day pace with no change, about Feb 7-11 only if the at-60 income plan holds (an estimate; 30 hours a week of
  dungeons, against his own "no time spent just making gold"): read it as not before spring. Raid kit core 24.0g
  (30-day median 31.5g); Mooncloth cast 33.5g, -21% over 14 days.
- New cards: the Hardcore launch is confirmed (Feb 4, 2027, 23:00 UTC; calendar `hardcore-launch`), so
  `research/predictions/hardcore/instantiate.py --launch 2027-02-04T23:00Z` wrote the six launch cards
  (P2027-01-hc-normal-pull, -starter, -band2, -crafted, -ench-low, -lhp-level); `wowgold predict check` passes on all
  six. **None can be frozen today**: the Normal card's base window is Jan 30 to Feb 1, so it freezes between Feb 2 and
  Feb 4 10:00 UTC (before launch); the five Hardcore cards (houses 115 and 112) freeze between Feb 8 and Feb 10 10:00
  UTC. The Tuesday factory sessions of Feb 2 and Feb 9 (10:41 am Phoenix) fall inside those windows (see Next).
  Two decision lines were brought up to date before any freeze (cards and templates): the Normal card no longer says
  his priest gathers herbs and leather, and the starter card names his Hardcore Gnome rogue with Mining on house 112.
  No other card: every owner decision (raid kit, flask, Enchanting, Tailoring and Mooncloth, Runecloth) and every big
  event 3-12 months out (spring update and raids, summer) already has one; the epic mount is low priority (Dec 28).
- Data health, house 114, December: 26 of 31 market days full (20+ hours), 84%, under the 90% bar. About 61 hours
  lost, all before the always-on watcher: Dec 1 (18 h), Dec 7-9 (15, 11 and 17 h), Dec 13 (17 h), smaller gaps on
  Dec 2, 6, 10 and 12. Every day since Dec 14 is full (18 of 18).

### Jan 1, 2027: lifecycle tests, one-month reading (M1)
- Scored once, all days present: LC1's spread (scarce endgame inputs minus leveling metal, against each house's
  general level) is -34% (90% range -49% to -14%), under zero on all seven houses. Not a verdict (that is M2, Jan 28
  to 30), but it runs against the video. LC2's recipes -32% (first look). LC3's index still rises on 7 of 7 houses
  (verdict Feb 1). The video's named calls on 114: 5 of 11 hit. No finding raised. Numbers: research/AGENDA.md, Log.

### Dec 31: the Dec 28 research update applied (issue 239), and the name check that called live goods "not in Forever"
- **His cards** (project chat, Dec 31 8:28 am Phoenix): "Lower both" (R20261228-2209-01, -02): the Winter Veil run-up
  is +2.7% for holiday goods (was +9%) and +1.2% for raid consumables (was +4%). "Mark it" (-03): the Dec 27 01:00 UTC
  shock is on the calendar (`shock-20261227-01`); no calendar event covered it. "Keep tracking them" (-12): ignored.
- **The rest**: -04 and -05 ignored (all ten goods were already on the list); notes -06 to -11 and news -13 to -22
  accepted (no config change). The ten posts are read in `research/news/2026-12-31-dec28-update-news.md`: nothing
  changes his plan; Rapidity leaves Arcanum of Focus first on boss fights.
- **The Jan 7 Winter Veil test is untouched**: `--score` reads the forecasts frozen on Dec 14
  (`research/studies/winter-veil-2026/frozen.yaml`), not today's priors.
- **Fix** (`metadata.apply_client_db`): an item the API said it does not have kept its `missing` mark after Forever's
  client tables gave it a name, and every reader that skips missing rows skipped it. 12 items: the six Letters of
  Recommendation, Drums of Glory, Blessed Moonwell Water, Wisplight Lantern, Dark Iron Brazier, Moongazer's Lens and
  Shroud of Stars. Their curated lines matched no id, so they were never tracked as curated goods (the reason -04 and
  -05 proposed adding lines that already existed). On the Dec 31 data the unresolved list goes from 11 to 0 (Major
  Troll's Blood Elixir had already resolved on Dec 29, when the API named item 20004).
- Issue 239 closed by hand with the label taken off first, so the apply workflow does not run again on main.

### Dec 27: merchant flips and bargains removed (owner: "Remove flips entirely")
- He said the flips we alert him to are gone by the time he sees them. Measured (`research/studies/2026-12-27-flip-speed.md`):
  1-3% of real flips last an hour, all of them caught is ~0.9g a day, his own flips netted ~0. On his decision card the
  alerts, the dashboard's flips and bargains, Nixxle's `flips` and the addon's Flips tab, page, toast, Search flips and
  Sell flips are gone (addon 0.13.0); the hourly record stays. DECISIONS.md, Dec 27.
- Speed-free edges named to him instead: Mooncloth, buying what he needs at cheap hours with Auctionator max prices,
  posting 8 am-4 pm, selling where dear.

### Dec 27: every approved finding and update applied (owner: "I say yes to all the ones besides the ones I need to confirm in game")
- Research updates: all 13 findings of 20261220-1942 (issue 168) and all 18 of 20261227-1951 (issue 220) accepted and
  applied with `wowgold research apply` (decisions.jsonl): the four Dec 9 raid priors, the herb hotfix's own event type,
  the Rapidity hotfix marker, Winter Veil runup +9%, gifts confirmed, Hardcore dated Feb 4 23:00 UTC, 26 goods tracked,
  Pristine Leather and Scale at 0%. Both issues closed by hand with the label taken off first (the apply workflow would
  have run a second time on main).
- Wager odds: R20261214-1827-03 applied (`wagers.kind_odds`: cap 90%, fill haircut 8%, what the code already did).
  The War Chest stays paused.
- RECORD_RULES v3 and the weekly factory run were already in place (his yes of Dec 14; the scheduled "weekly factory
  cards" session, Tuesdays 10:41 am Phoenix, inside the freeze window): the open line here was stale.
- Gold plan (gold study section 9): Mooncloth -1.5% a day, Felcloth ~1.7g, Malleable ~96g, Tailoring 231-300 ~213g,
  class training at 60 10g 8s (settings: 54-60 now 19g 44s).
- Labels (PROPOSALS B2, A2): the 2 h and 24 h deposit rates and Blackwater's fee read unchecked; the addon's "no skill
  gate" comments read unchecked (comments only, no in-game change). D: the gold study prices a raid night from
  `config/shopping.yaml`. A3 (gear through Auctionator) was not asked and stays open.

### Dec 27: weekly research update (20261227-1951, 18 findings)
- Data findings as the run made them, less three dropped by hand (the update file's header says why): the Dec 9 raid
  study by tag (resist_nature, hyjal_raid, enchanting_mat, pre_raid_bis), daily movers and Forever-only goods (four of
  the camp objects among them), first listings, two Pristine drop rates from his skinning log, raid_consumable drift.
- Session findings: the Dec 17 herb hotfix gets its own event type (herbs fell twice as far as the prior, potions and
  flasks followed, scarce goods did not move though the forecast still carried -70% for them and called a 40% rebound);
  the Dec 22 Arcanum of Rapidity buff (haste for casters too, tooltip checked; Libram of Rapidity 40s to 3-8g) as a
  calendar marker and a tracked good; a note for 1.60.2's cheaper camp objects.
- Event studies: Dec 16 raid nerfs and Dec 17 herb hotfix (`research/history/scripts/dec17_events.py`, analogs.yaml).
  C2 and LC3 Sunday readings in research/AGENDA.md. Winter Veil is left to its Jan 7 scoring.
- Issue 168 (Dec 20 update) is still open; this run's update repeats none of its findings.
- `pytest -q` with the data worktree present: 3 failures not from this change (no code or config here):
  `test_forecast_shadow_v3` fails under full-suite load and passes alone (site/addon/WowGold_Data.lua differs), and
  two `test_profpath` checks against the data branch's recipe table (Enchanting: Enchant Necklace - Healing Power;
  Tailoring: 99 rows such as Novice Ardent's Sash and the Filigreed gowns). CI has no data worktree and skips them.

### Dec 27: Forever news catch-up: Winter Veil, hotfixes since Dec 18, 1.60.2, PvP queues
- **Why**: owner, Dec 27: "spend the rest of the night working to improve all of our research and fill gaps in our
  knowledge base"; this thread took current Forever news and the unread Winter Veil guide.
- **What**: `research/news/2026-12-27-forever-catchup.md`; `docs/FOREVER-SYSTEMS.md` gains a Winter Veil row, a
  consumable-mana row and a 1.60.2 row, the PvP row's queue recheck, and the guides list. Findings: every Winter Veil
  quest is level 60 in Forever (full XP at 53-59); Treats, Reason and Metzen are about 7.5k XP for a short detour, the
  Greench chain is not worth the trip; the presents give a sellable pet; the event ends Jan 2, 06:00 server time.
  Drinks give about 20% more mana than Classic (Dec 22, tooltips confirm). No Blizzard hotfix notes after Dec 18; no
  priest, raid, auction house or PvP change in 1.60.2; solo battleground queues unchanged.
- **Docs only**: no config, code, addon, bet or gold change. PR 209, 24-hour veto to Dec 28, 2:00 am Phoenix.

### Dec 27: one answer per fact (consistency pass)
- **Why**: owner, Dec 27: "spend the rest of the night working to improve all of our research and fill gaps in our
  knowledge base". This pass read every project note and the front pages for answers that disagree, are stale or
  state a guess as fact, and settled each from a Forever source; it builds on PRs 208 to 212 without editing them.
- **What**: `research/consistency-2026-12-27.md`: 17 disputes with the one answer to use, six gaps closed (Blood of
  Morphaz gives all three items; Artisan at level 35 and Expert at 20 from players' trainer windows; the Onyxia
  cloak enchant is a trainer recipe he lacks, Hgarth 27s; Torch of Light's materials, about 250g; the level 60
  healing ranks list four spells, not the two the budget counts; scroll and elixir groups), the stale lines fixed
  here, and what is still open. New source: EG Link's `trainers.json` and the server quest records.
- **Docs only**: no config, code, addon, bet or gold change. The training table at 60 waits for his word.

### Dec 27: every open PR merged (owner: "keep going - merge anything open now")
- 205 (route order), 197 (leveling XP rules), 198 (life at 60, second pass), 203 (best in slot at 60), 204 (priest
  quests), 199 (priest gap pass, addon 0.11.2), 200 (gold and professions gap pass, addon 0.11.3), 201 (auction house
  panel: flips on their own tab, addon 0.12.0). Each merged main first; the full suite passed on every result.
- Conflicts settled by hand: the route page keeps main's quest-XP-by-level rule with 197's kill estimate and 198's
  Reals cap (250, tooltip); the priest README's gap pass is section 12 (section 11 is "Life at 60"), references
  updated; FOREVER-SYSTEMS keeps 198's rows plus 200's profession-rank and random-suffix rows; the addon is 0.12.0.
- Goblin Ledger 0.10.0 through 0.12.0 and Goblin Scout 0.3.1 are merged but untried in his client: the check is under
  "Waiting on the owner".

### Dec 25 (evening): the gear watch, top ten pieces for every build, level and slot (thread "Rank best gear for every class")
- **Asked** (owner): track the best gear for every class at every level, "not only BiS ... the top 10 items any player
  might want for that slot per level", with "our eyes on that data more than any other gear".
- **Done**: `config/gear_watch.csv` (every tradeable piece in a top ten for 25 builds, levels 1 to 60, each random
  suffix apart) and `gearwatch.py`, which writes those pieces every hour on house 114 (`gear/` on the data branch,
  docs/DATA.md) and is read with `wowgold gear-watch`. Blizzard's auctions do name the random suffix
  (`item.bonus_lists`), which the project had taken as impossible to price; the collector dropped it.
- **Weak**: stat weights come from the open-source Forever simulator at eleven levels, not from play; healers and
  tanks from simple fights; effects on healing and tanking pieces are not scored.
- **Next**: after two weeks of rows, "usual price" per suffix is real and cheap pieces can be called; whether the
  lists are ever shared with other players is the owner's to say (they are not in this repository).

### Dec 26: Gap-closing pass: gold and professions
Owner: "keep pushing to fill gaps in your knowledge ... fill ALL GAPS". Seven readers checked what we held against
Wowhead Forever's pages and tooltips, Blizzard's posts and his own records; their write-ups are in
`research/gaps-2026-12-25/` (README there: the grading rule and how the pages were read).
- **Done, Tailoring** (`config/professions/tailoring.yaml`, 119 rows): no city trainer teaches Bolt of Runecloth or
  Runecloth Belt (Daryl Stack, Tarren Mill: what he found in game); Runecloth Bag, Mooncloth Robe and Admiral's Hat
  patterns are drops, not vendor goods; 41 patterns sit behind a reputation and 5 come from a quest (new source kinds
  the planner leaves out unless asked); 39 of the 49 `unknown` rows now name their source. Earthenweave Cuffs are in the
  disenchant table (62 on Wowhead). 231 to 300 reads 181g 35s with `--disenchant` (was 256g 11s on the same prices)
  and 280g 27s to a merchant.
- **Done, Enchanting** (`enchanting.yaml`, 42 rows): Superior Defense, Major Stamina and Lesser Intellect (chest)
  formulas are drops, not vendor goods; the five wands and Smoking Heart are bind-on-pickup drops, not trainer
  recipes; every rod guess was right; fees and places filled. The 225 pair (Minor Speed, Gloves - Strength) is the
  Expert trainers' (`trainer_for`, `<=`). Two rows left out (they fail the reagent test; the file's header says why).
- **Done, gold**: the gold study's sections 1 to 5 corrected in place, section 7 rewritten, section 8 added (gold at
  60: 12g / 160g / 290g, restated 71g / 196g / 290g after his word that he trains the healing ranks only from 54;
  training for 54-60 is 14g 40s on that word, where his bills for every rank pointed to 50g to 75g; Swarmtender's Footpads leave the book at a median 45g, not
  55g to 75g; kit totals on the 23:15 UTC prices). The post-hours study has a Dec 25 recheck (the hour is worth about
  1%, the 2-hour result did not repeat, all his posts are 8-hour posts). `config/income60.yaml`: Blizzard's reset line
  quoted, the "80% less" claim reworded, Maraudon from boss tooltips, questing from his own stretches, Zul'Farrak
  and Dire Maul East added as farms (never part of his fun-only week; the page's "farming instead" line now rests on
  Zul'Farrak's mid, which assumes a guide's run time and the Mallet he does not have).
- **Done, tools**: `wowgold gear-search` reads the gear our daily rows and his scans already hold (about 4,950
  pieces a day on 114); the Auctionator backfill no longer counts a suffix piece's units twice (new backfill days
  read about half the old `qty` for those pieces; prices unchanged).
- **Done, docs**: FOREVER-SYSTEMS rows for Legacy (7 points, spent Well Rested 5 and Talented 2), camping, Favor,
  Reals, bags, fishing, Enchanting, Tailoring, the reset cap's wording, rank level gates (guide-only) and suffixes.
- **Not applied** (his word needed; listed under "Waiting on the owner"): the addon's disenchant rows, the training
  line of his gold goals, the deposit wording in settings, per-suffix Auctionator rows.
- **Next**: his answers to the one-minute checks; the six other
  Earthenweave pieces' disenchant counts; `requires` checked against his synced reputations instead of left as text.
- **Open questions**: how a Seal of Armorcrafting is earned; whether the reset cap counts per dungeon; whether
  disenchanting is gated by skill above item level 60; which faction the Merchant's Favor patterns mean; the 2-hour
  and 24-hour deposit rates.

### Dec 25: the corrections the min-max pass listed, applied (thread "Align all plans and project data")
The min-max pass (DECISIONS, Dec 25 night) left six config corrections "for a later session". Applied:
- `gear.py` weights: with Prayer of Mending, a 5-minute fight weighs Spirit 1.34, Intellect 0.84, mp5 2.70 (were
  2.0 / 1.6 / 5.7); when mana lasts, Intellect 0.14 (was 0.07). The healing gear list ranks by these from 55.
- `config/gear.yaml`: Necklace - Healing Power takes 5 Large Radiant Shards (it said 2); Stormcloth Vest (+58
  healing at 40) is on the list; the Royal Seal's Spirit is "cavernous or underground".
- `config/professions/enchanting.yaml`: Lesser Mana Oil, Wizard Oil and Runed Arcanite Rod are vendor formulas, so
  `wowgold profession enchanting` counts their fees and trips.
- `config/raid_ready.yaml`: the Barrow Deeps door hides four bosses and one player's Brooch opens it for the group
  (guides, unchecked in game); his own Honored is only for a Brooch of his own.
- `config/shopping.yaml`: Sage's Tea 12 for two nights (was 4); the unsupported "Hyjal's Snow Giants are frost" is
  gone. `config/trade_factions.yaml`: Enchant Weapon - Insight (45 Favor) added; Gloves - Holy Power is damage.
- Applied later that night (addon 0.11.1): the `levelLog` repair and one Arcane potion on the raid list (DECISIONS,
  Dec 25 night). Still not applied: the suffix greens
  and Blackrock Depths pieces for `gear.yaml` (stats not all read from tooltips yet), and the other shopping-list
  suggestions (Sacred Candles, Arcane Protection, 2 Fire Protection a kill): his list, his call.

### Dec 25: screens, settings and docs brought in line with the Dec 25 plan (thread "Align all plans and project data")
Owner: "review and update any out of date data within the project so we stay aligned with our current assumptions
and goals". The real pipeline was run on the data branch and every line it shows was read against the night's plans.
- **Screens that contradicted the plan, fixed**: the farm lists told him to skin leather and told the mage to train
  Journeyman Skinning (Skinning is dropped: `owner.leaving`); sell-or-hold called leather he no longer gathers; the
  to-do list said "train Artisan Enchanting" and "Enchanting 200 to 250" at 53 with 7g, which the gold plan leaves
  for 60 (`capital.goals.professions_wait`; Tailoring is not held: PR 188 stages its climb to 300); the addon update line gave only the PC's command (he plays on the
  Mac); the storage advice still said "never buy a 10g+ bag before riding".
- **Settings and docs**: `owner.professions`, the budget's order comment, CLAUDE.md's profile and a new section
  "The plan as of Dec 25", README, ROADMAP, STRATEGY, `docs/plans/mooncloth.md` (superseded), income60's notes
  (dual spec is his; the Tailoring setup is done), this page's top block and two stale "waiting" items.
- **Left alone on purpose**: the prediction cards (frozen; three of them ask questions he has since answered:
  "When Skinning goes", "The Herbalism slot", "Whether to start Tailoring before 60", and the Black Lotus card
  still says 1,100g), `config/consumables.yaml`, `shopping.yaml` and `gear.yaml` (two threads are reworking the
  kit that night), and the log below.
- **Seen, not a fault**: "Income at 60" shows the mount date as unknown at the mid case until Dec 27: the gold
  scoreboard restarted on Dec 24 (dual spec and the Tailoring goal were marked done) and needs 3 synced days.


### Dec 25: the quests he carries, and more of the character, in the sync (thread "Sync your quest log from the addon")
- **Goblin Ledger 0.11.0** (three new files, read only, each reading bounded): the active quest log (id, title,
  level, zone, tag, objective progress, ready to turn in), talents of both talent groups and Legacy perks from
  Forever's trait trees (the client has no `GetTalentInfo`, so talents never synced before), the quests done, where
  he is and his hearthstone, sheet stats, lockouts, /played, and from addons he runs: RestedXP's guide step and
  flight points, Dungeon Journal's flight points and measured flight times. `wowgold quests` reads it back.
- **Untested in the real client.** The calls were read from Forever's own interface code (build 71619) and run here
  only against the mock. `sheetApi` in the first sync says which reading answered. His check: log in, `/reload`,
  and the next session runs `wowgold quests`.
- Merged the same night under the owner's permission of Dec 25 ("tonight's new work may merge"). It adds no button,
  window or chat line.
- **Next**: once a sync carries it, route sessions start from `wowgold quests`; settings' `owner.flight_paths` (read
  once on Dec 15) can be replaced by the synced `flights`; the leveling study can use `flight_times`.
### Dec 25: camping read as something he uses (thread "Pick camping gear worth carrying")
Owner: "camp tent ... research it and find out what i should buy given my trades", then asked why nobody had told him.
The camp objects were filed Nov 29 as auction house goods only. `research/priest/notes-2026-12-25/10-camping.md` and
section 7a of the priest reference now read them from their Forever tooltips and his records: a feature needs its
profession to place (he cannot place a tent), his own pick is the Fish Bowl (+8% stats), a tent from someone else's
camp pays 2.5% of a level (his rested pool drains by a kill's whole XP; the three "unexplained" rested jumps in the
lost-time study were tents), and he already keeps the Cozy Sleeping Bag up (92 of 107 turn-ins at base x 1.03).
Open: whether camp buffs survive a raid door or a battleground; what the Arcane Salvager and Fishing Hut really give.

### Dec 25: every open PR merged (owner: "feel free to merge any open work now rather than wait")
- Merged after bringing each up to date with main and running the full suite on the result: 176 (bolts made for a
  craft give skill points), 170 (Goblin Scout 0.3.1), 152 (consumable ranks in the panel), 166 (the leather and
  raid-herb cards, frozen in public Dec 19 before their Dec 22 deadline; hashes check), 153 (post 8 am-4 pm), 158
  (Goblin Ledger 0.9.2: Legacy points, achievements, explored zones) and 161 (0.10.0: trainer bill, reward pick,
  `/gl xp`, town check). 158 and 161 had collided on version lines and tests (0.10.0 kept, 158's sheet tests kept).
- The addon PRs merged before the in-game test, on his word: the check is under "Waiting on the owner". Their
  STATUS and DECISIONS entries are folded into this one and DECISIONS, Dec 25, so the branches stopped colliding
  with the other threads writing to main that night.

### Dec 25: gold from 53 into raiding (thread "Plan gold from 53 through raiding")
- Owner, Dec 25: spend the night on the project's goals; tonight's new work may merge without waiting for him; at 60
  he wants regular raiding, and PvP as updates firm it up; 3 to 9 hours a day; dungeons beside his questing zones.
- `research/studies/2026-12-25-gold-to-raiding.md` (script `gold_to_raiding.py`): no farming needed to raid. A
  Mooncloth nets 37g 60s (four casts before Jan 12), a raid night's core kit is 10g 46s and fell by half in nine days
  (buy it the week he raids), Tailoring and Enchanting past 231 and 225 wait for 60. New: Malleable Essence of Nature
  comes from disenchanting raid drops (about 70g each; he is an enchanter), and two Tailoring 295 boots sell 30g to
  50g over their reagents on a thin market.
- **Settings**: `tailoring230` and `dualspec40` marked done (Dec 24). The War Chest stays paused: it now waits for
  `goal done warchest_go`, his word (the project's coordinator chose this over reopening it at 6g; he can reopen it
  whenever he likes). The raid shopping list waits for `goal done level60`. The finished Tailoring shopping list is
  gone; the coach page no longer dates a Tailoring switch that is done.
- **Later on Dec 25 (owner: "ill go to 300 on the priest and just to mooncloth on the mage")**: section 7 of the
  study. 231 to 300 is about 252g staying home and disenchanting (280g to a merchant; 191g with Mount Hyjal and
  Silithus patterns he cannot buy yet). Belts to 254 cost 9g net and can go any time; the rest waits until the first
  raid week is paid. `wowgold profession` gained `--disenchant` (a craft counts at what it disenchants into when
  that beats a merchant) and the `auction` source (a traded drop pattern costs its listing); the Earthenweave,
  Ghostweave Hood and Runed Stygian Belt patterns are now priced that way instead of "unknown".
- Waiting on him, in game: his trainer's bill at 54, what his raid does with disenchants, whether a 52-56 dungeon
  boss gives an Undermine Real, the first "In Demand" satchel, Mishta's pattern requirement, a raid night's repairs. Also: what one Earthenweave craft disenchants into,
  and what the Mount Hyjal pattern vendors require.
### Dec 25: the route from 53 to 60 (thread "Build the 53 to 60 quest route")
Owner: when to run Blackrock Depths "so i can get the quest xp but also so they don't derail my efficient questing";
3 to 9 hours a day, and he will group for dungeons near his questing zones. `research/priest/route-53-60.md` holds the
checked numbers (62 quest tooltips, ForeverDB's player-recorded XP and minimum levels, 21 reward tooltips); the plan
he reads is the project document "Priest route 53 to 60: quests and dungeons in order".
- One clear of each dungeon with every quest: Sunken Temple at 54 (87k), Blackrock Depths in two or three trips from
  54 (235k over 25 quests), Blackmaw Hold and Dire Maul East at 55 to 57, Lower Blackrock Spire at 57+. Dungeon quests
  are about 614k of the 1,299k left, kills inside about 265k, outdoor questing (Un'Goro, half of Felwood) about 420k.
- Not settled, asked of him: what Galamav offers after Disharmony of Flame, whether Blood of Morphaz gives all three
  rewards, whether RestedXP has a Forever route for 50 to 60.
- Nothing in the toolkit reads this page yet; the plan's leveling step still names zones from `config/`.

### Dec 25: where his logged-in time goes (thread "Find lost leveling time")
- Every minute online since Dec 14 (41.0 hours on the priest, Accountant Classic) put in one bin from his own logs:
  `research/studies/lost_time.py`, write-up `research/studies/2026-12-25-lost-time.md`. A study: no screen, setting
  or assumption changed.
- Outside the Tailoring switch (7.1 hours, once): play 52% (field 40%, dungeons 12%), flights 17%, town 14%, quiet
  16%; 25.1k XP an hour online, 1.30M XP left to 60 at the Dec 25, 12:35 am sync (level 53), so 52 hours online at
  this mix and about 43 with half of town and quiet turned into play.
- Not done: the level date on the screens still uses the older weekly rate; a line of this on the coach page would
  be a screen change, for a later session.

### Dec 25: the priest reference (thread "Optimize Holy and Shadow setups for Forever")
- Owner: "ingest endgame minmaxing guide content ... dont rely on classic ... an efficient buy list for both specs ...
  trust your knowledge of the details going forward". Ten research passes (about 300 guide pages) and about 290 Forever
  tooltips read; the result is `research/priest/README.md` (the reference; CLAUDE.md "How to work" points to it) with the
  passes' notes in `research/priest/notes-2026-12-25/`.
- The leveling kit (`config/consumables.yaml`) redone on it for both specs, ranked by what a silver buys: Spotted
  Yellowtail for Lobster Stew, Lesser Cleric's for Cleric's Elixir, Lesser Arcane Elixir added, oils counted as
  5-charge bottles, Greater Intellect and Greater Defense on the list because he uses them.
- Not changed, for a later session: `config/gear.yaml` (Necklace Healing Power needs 5 Large Radiant Shards, not 2;
  the Shadow pieces are not in it), `config/shopping.yaml` (the raid list's Sage's Tea count and its Snow Giants
  note), and the six in-game checks in the reference's last section, which wait for him.

### Dec 21: the review (thread "Improve weak areas, build on strengths")
- Re-read the project against his synced records (numbers in "Where things stand", Dec 21). Corrected CLAUDE.md's
  hours (his 30-40 against 15 measured), added two working rules (outside claims labelled; veto PRs listed here until
  merged) and this file's "Open pull requests".
- Built one test build of the four waiting addon PRs (152, 158, 161, 170; full suite passes) and a 15-minute test sheet
  in the project's `addon-test/` folder, so one sitting in game clears all four.
- PR 164 merged Dec 21 on his tap ("merge each when its window ends"); 169 merged after its window (Dec 21), 171 after its window (Dec 22).

### Dec 21: dungeons measured as whole trips
Owner: "Does the dungeon figure factor in the quest xp ... that's only first run". It did (turn-in time was not
timed). `sessions.trip` now adds the play before the first pull that earned no XP and the time to the last dungeon
quest turned in, less time away, from his XP samples (from Dec 14, so 2 trips so far, both Zul'Farrak): 57k XP a
whole-trip hour (first clear 64k, second 46k) against questing's 29k. A repeat run with no quests left: 41k on a full
rested bar, 20k without (each run drew 42-55k from the pool). Rule for the plan: one clear of each dungeon with its
quests; repeats only on a full rested bar.

### Dec 21: the weak forecast cells tested for a fix (none beats no change yet)
- `research/studies/2026-12-21-weak-forecast-fixes.md` + `weak_forecast_fixes.py`: shrink the move, widen no change's
  band, or revert to the 7-day median, each fitted out of sample per forecast day. Cloth and herbs: nothing beats no
  change (the fallback stays). Event goods: a doubled band covers 82% at +1 day (live 56%) and scores 0.85 vs 0.90,
  not yet clear of zero against the live forecast. Read again Jan 3 and Jan 12; a band multiplier goes to the owner
  only if it clears.

### Dec 20: full refresh; one level-60 date, and it is Jan 20, not Jan 2
Owner: "a full refresh of the project... catch errors... improve the plan". The pipeline on the Dec 20 data (synced
21:53 UTC), every screen read against his records. Health: every step ok, the full suite passes.
- **The level bar said Jan 2 and "on track"; his XP says Jan 20.** Two faults stacked. (1) At a level-up the addon
  writes the new level beside the old XP bar ("48, 123,231 of 129,100" between "47, 110,253" and "48, 19,572"), and
  every reader of the samples counted a level of XP that was never earned: twice on Dec 20, 526k "gained" against
  351k. `xp.sample_level` puts such a sample back on its level (measured rate, rested use, sessions, rates). (2) The
  bar multiplied Accountant's logged-in hours (AFK in) by an XP rate from the stretches that earned XP (AFK out). The
  rate is now XP per logged-in hour over the same window (`xp.logged_rate`: 25k), and the bar adds the active rate
  (32k) and the share of logged-in time that earned XP (66%).
- **Four level-60 dates became one**: the coach page's glance (Jan 15, the /played table's rate), its goals line (Jan
  1, the played hours read at 5 am Phoenix while counting the whole day's play), raid readiness (Jan 10, the questing
  rate) and the gold cases now take the bar's date.
- **Dungeons against questing flipped**: questing read 62k an hour (the level-up fault) against 54k in dungeons; it is
  28k. Dungeons paid about twice the XP an hour (3 runs, Dec 10 and Dec 20).
- **"Raid kit cheap: buy two weeks"** compared the kit with a 30-day median made of pre-hotfix days: after the Dec 17
  herb hotfix the kit's level is lower for good. The median now starts the market day after a supply change on the
  calendar (`respawn_change`), so the call waits for 10 post-hotfix days.
- **"Enchanting 200 to 250 is affordable"** (12g of his 17g 80s) ignored the gold order, where the 40g Tailoring switch
  comes first. The callout now counts the switch's gold as spoken for until Tailoring is trained.
- **Seen, not changed**: wild cards printing 257x expected returns (the War Chest is paused; the zero-count interval
  fix the Dec 20 research update named is still open); the "Level 48: train your healing ranks" callout at 49 (no
  trainer reading syncs until addon 0.10.0, PR 161); open PRs 153, 164 and 166 from other threads.

### Dec 21: Goblin Scout 0.3.1, light enough for the game's addon meter
- **Ask** (owner, Dec 21): make sure the addons do nothing that gets them blocked or disabled; he keeps getting
  warnings and Goblin Scout keeps being turned off.
- **Found** (his Mac's WoW folder, read only): Scout was `disabled` in `AddOns.txt` on both characters and its saved
  file stopped changing on Dec 20 at 17:57; Goblin Ledger stayed on. The Forever client carries retail's AddOn
  Profiler and its performance warnings (`C_AddOnProfiler`, `addonPerformanceMsgWarning`/`Error` in the binary), and
  his logs show no blocked or forbidden action. Scout 0.3.0 did three things in one frame: it re-read the whole
  browse list at every page of it (his browse snapshots hold about 2,600 items), it read 2,000 Full Scan rows a
  frame, and the first tooltip hover parsed the whole saved file (800 KB on his Mac).
- **Done** (PR for his in-game test, addon code): browse lists read once, half a second after they stop changing, a
  slice per frame; Full Scan and the price index a slice per frame (at most 500 rows or about 3 ms); the index is built
  10 s after login instead of on a hover; `/scout` shows the game's own meter for Scout. Nothing in Scout or the
  Ledger calls a protected action except "Sell flips" (one click of his at a merchant, out of combat), as before.
- **Waits on**: his test: re-enable Scout on the character screen (AddOns), browse and run a Full Scan, then `/scout`.

### Dec 20: weekly research update (Hardcore dated Feb 4; event studies of Dec 10-15; C2 and LC3 read)
- Research update `research/updates/20261220-1942.yaml`, 13 findings for the owner: Hardcore opens Feb 4, 2027 at
  23:00 UTC (Blizzard's post; the calendar held Jan 20 +-45 days); Winter Veil items running 42% under the bump the
  prior expected (runup 0.30 to 0.09); the Dec 25 gifts confirmed by Blizzard's WoW Weekly; goods traded every day and
  not on the list (holiday food, Bottomless Bag, Crawler Claw, the Letters of Recommendation, Hyjal Berries); the
  pre_raid_bis and collectible drift reviews. Dropped from the generated file: the two Pristine Leather/Scale yield
  findings (0 in 5 and 0 in 37 windows set a rate of 0 with a "90% range 0.0% to 0.0%": a zero count printed as a
  certain zero; the scorer's interval needs a fix before such a finding is filed again).
- Event studies (`research/history/scripts/dec14_events.py`, `analogs.yaml`): the Dec 10 nerfs and the Dec 15 class
  tuning barely moved prices; the Dec 14 raid items update is the tags' own drift; the unannounced Dec 13 step (+33%)
  held five days and ended with the herb hotfix, and did not repeat a week later. C2 and LC3 Sunday readings in
  `research/AGENDA.md`'s Log (C2: the run-up's fade will read "faster than the prior" by Dec 30, but the herb hotfix
  made it).
- No new Forever hotfix after Dec 18 found on Dec 20.

### Dec 19: quality pass; main and alt kept apart, five wrong lines fixed
A sweep of what the pipeline shows on today's data (synced 06:09 UTC, snapshot 06:32 UTC), outside the level and gold
steps that PRs 147, 151, 154 and 155 already rework. Health: no missed hour since Dec 16, every workflow green, the
full suite and the long fuzz (48 fixed cases, 40 new random seeds) pass, the lab's frozen files match their hashes.
- **Road to Mooncloth** read "Tailoring 126 on Glas (level 16)" and "blocked until Glas levels up": the best rank on
  any character stood in for the priest's, who has not learned Tailoring. A route written for the main is now priced
  from the main's own skill: from 1, 64g 72s of materials, 38g 37s back, 26g 35s net (it said 24g 28s net from 126).
- **Farm today** told the level-16 alt that Journeyman Skinning "opens Black Dragonscale and Heavy Scorpid Scale",
  the main's next goods. A rank now names only what skill over its cap opens, for the character it was listed for.
- **Recipes worth learning** showed a tailor at 126 Belt of the Archmage (422g "profit") and an enchanter at 200 the
  level-60 relics: Blizzard's recipe list has no skill, and an unknown skill passed as 0. Such a recipe is now judged
  by what it makes (5 skill a level of the piece), with 25 points of slack.
- **The renamed-goods finding** came back in every research update since Dec 16, accepted or not. The six lines were
  checked against the item table and the Dec 9 prices (all six follow the right Forever item; Elixir of Fortitude
  doubled with Greater Fortitude at the raid unlock, so `raid_tank` stays) and each note names its Forever item,
  which takes a checked line off the list.
- **"Prices update while your Mac is awake ... they stop overnight"** (Status page, the stale bar, Nixxle, the health
  alert): untrue since the watch of Dec 14. They now say hourly around the clock and point at the watch.
- **Research updates 143, 146, 149**: all 26 findings applied together in a scratch copy, `wowgold config check` and a
  run on a copy of the data branch clean. Recommended: all (the ones that change something: fire resistance persist
  0.05 to 0.2; raid consumable, melee, tank, fire resistance and herb profiles nudged toward the Dec 9 measurement;
  cost-push off; six goods tracked; the Dec 16 nerf numbers and the Dec 17 herb hotfix on the calendar; 3.6 herbs a
  node). Nothing applied yet: the veto day runs from this report.
- **Dec 20, the veto day passed with no objection**: the 26 findings of issues 143, 146 and 149 were applied by
  PR 165. Of the older ones, R20261214-1711-03 to -06 are accepted (spring raids Apr 21 with 28 days either side,
  the summer tier Aug 4, one unknown-resistance profile for new raid tiers, the review note) and R20261202-0503-01
  and R20261212-2154-01 ignored as superseded. The Tailoring list's date was moved to Dec 28 by PR 159.
- **Seen, not changed** (his word, or another thread's work): the Tailoring shopping list's date (above); wild cards
  that print an expected return of 335x (Stranglevine, "0.1% of its Black Market cap") while the War Chest is paused;
  swing cards that expect herbs and elixirs back at their 7-day median after the Dec 17 hotfix doubled the herbs
  (the calendar entry in issue 149 is what tells the forecast); the addon still reads no talents on this client
  (`C_ClassTalents only`), no achievements and no explored zones.
### Dec 19: a market read after the hotfix; the profession planner lists crafts that sell
Owner asked for a deep read of the hourly data. Herbs settled at half and potions at two thirds within a day of the
Dec 17 hotfix; leather, cloth and enchanting materials did not move. The raid kit's core is about 23g (34g before);
it ran 4-7% cheaper on weekends and 5% cheaper before 6 am Phoenix. The 80-100 goods that triple each evening are
buyouts that fall back. `wowgold profession` now lists the crafts that sell on the auction house for more than their
materials (Enchanting's wands: 60s to 1g 26s a craft); its path still counts merchant prices. Study:
`research/studies/2026-12-19-market-read.md`. Open in game: disenchant 20 Greater Magic Wands and count.

### Dec 19: two cards frozen, leather and the raid herbs to early February
- P2026-12-leather-q1 (Thick and Rugged Leather, median -30%, band -59% to +35%) and P2026-12-raid-herbs-q1 (six
  level 50-60 raid herbs, median -18%, band -55% to +57%), base Dec 14-18 on all seven houses, target Feb 1-7, scored
  Feb 11. From the Dec 14 drafts: the 12-hour / 8-listing valid day he accepted, and bands widened on the Dec 14
  width studies (said in each card). Under v3 they join the one hand-card cluster.

### Dec 19: patch watch, no Blizzard change to the plans
- Read the Dec 18 hotfixes (forum 2403040/29) and Kaivax's "A Letter From the WoW Forever Team" (2455660/1, Dec 19
  01:26 UTC). No fact in `config/patch_watch.yaml` changes: raid bug fixes (Sonya Darkhallow's cache, stuck combat),
  Maraudon's Shadowshard Fragments drop for the whole group, Camping buffs pause instead of vanishing under a similar
  buff, free Apprentice Riding for paladins and warlocks. The letter says the past month's pace of changes is not
  meant to continue; plans for content and systems come "in the new year". The three open hits are closed under
  `handled`; post 28 had come back under the thread's new title (its link changes each time the thread is retitled).

### Dec 19: the raid date's gold budget on the gold scoreboard
The Dec 18 gold plan (training first, then the Tailoring switch, the raid kit Jan 2-8, Enchanting last) lived only in
a document. `capital.goals.gold.budget` now holds its lines in that order, and the gold step (dashboard, addon, brief,
Nixxle) leads with them against the gold his own pace reaches by Jan 12 (`plan.budget_status`). The raid kit lines are
priced from the shopping list each run, after what he holds; the Tailoring line is `goals.tailoring_switch` and drops
out when `tailoring230` is done. On Dec 18's data: about 138g of buys (class training 60g, a guess; Tailoring 40g; raid
core 20g; Enchanting 11.5g; extras 6g) against about 21g at 42s a day, so not even training is covered; all of it
needs about 4g 68s more a day. Upkeep is left out (his pace is net of it). Class training stays a guess: his
Accountant log has no class-trainer visit yet (the Dec 14 Sun Rock Retreat fees, 92s 70c, look like Expert
Enchanting); his bill at 48 replaces it. Touches his gold goals' screens; merged on his word (Dec 19: "I approve all").

### Dec 18: the level-60 date at the hours he logs in
The leveling step, the coach page and its Discord card now date 60 at the hours a week Accountant Classic measured
on the priest (9.6 since Dec 14), not the 30-40 he expected: **Feb 13**, was Jan 2. The step says what Jan 12 needs
(about 21.7 logged-in hours a week from Dec 18) and is behind. `capital.goals.leveling.hours_from: stated` brings the
old hours back. Note: the Onyxia amulet (three UBRS runs and the drakes after 60) cannot fit before Jan 12 at this
pace; the first raid week is Barrow Deeps or Hyjal, which need no attunement.

### Dec 18: when to post, measured on house 114; a gold plan to 60
Owner asked for the best times to post from when his auctions sold, and a gold plan for level 60. His mail times can't
rank hours (206 of 236 sale mails "arrived" within 30 minutes of his opening the mailbox), so `post_timing.py` ran on
house 114's hourly rows of Dec 3-17: list 24 h, post at most ~2 hours of sales at once, and if he can choose, post 8 am
to 4 pm Phoenix (the lowest listing runs +1 to +3% from 6 am to 2 pm and -3 to -4% from 8 pm to midnight). The plan's
2 h sentence now says "between 8 am and 4 pm" (was "4 and 8 pm", from published studies). Write-up
`research/studies/2026-12-18-post-hours.md`. The gold plan (a Claude Doc in the project thread "Plan gold for 60 and
auction timing") puts the Tailoring switch first, the raid kit Jan 2-8, and needs ~156g by Jan 12; class training
48-60 is the big unknown (40-110g estimated).

### Dec 18: consumables ranked by tier; a kit for the mage alt
Owner asked to tune the addon's consumable picks and add his mage alt, ranked "from need this to probably dont need
this". Every kit line now has a tier (1 Need to 4 Probably don't need; `config/consumables.yaml`), and lines are kept
in tier order so the Restock button and the Auctionator list work down from tier 1. The priest's kit was retuned from
his own purchases and the Dec 17 prices (Bat Hachee, Major Mana and the Cleric's elixirs down to tier 4; Superior Mana
to tier 3). New `mage` kit (class mage, Fire, levels 1-60): healing and mana potions, the mage-only staff imbues,
Fire Power, Well Fed food by level, teleport runes. The shipped addon already filters kits by class, so the mage sees it
at the next sync; showing the tier word in the panel is a separate addon PR waiting on his in-game test. Write-up:
`research/coach-2026-12-18/consumables-review.md`.

### Dec 18: patch watch, the Dec 17 hotfixes double the herbs
Blizzard's Dec 17 hotfixes (forum 2403040/28) double the herbs a node gives, add a bonus Black Lotus chance to raid
herbs and double mana potion drops. House 114 fell the same hour: raid herbs -40 to -60%, Major Mana Potion -35%; the
core raid kit is about 28g, from 35g. Note `docs/notes/patch-2026-12-18.md`; two findings (the calendar event, 3.6
herbs a node) wait in `research/updates/20261218-1344.yaml`.

### Dec 17: every number he reads, checked against his raw data (second pass)
- **Level 60 date**: the brief, the plan's leveling step, the addon and the coach's Goals said Feb 12; the coach's tile,
  raid readiness and measured rates said Jan 2. The leveling bar took his own XP samples once two hours had synced:
  2.1 hours, 1.75 of them a profession evening at 0 XP, read as 7.5k XP an hour. It now asks what the measured rates
  ask of a live line (8 hours over 3 days, `capital.goals.leveling.measured_min_hours/_days`); until then his /played
  history keeps the date: Jan 2 everywhere.
- **Gold this week**: the coach's "+5.7g a day this week" counted Dec 10-11's saving for riding; the brief said "+2g 1s
  since Dec 12, about 40s a day". The coach's 7-day pace now counts from the last goal bought, as the brief does:
  0.4g a day, and the Tailoring switch at this week's pace moves from Dec 23 to Mar 3 (Dec 24 at the 21-day pace).
- **Enchanting 200 to 250 "affordable"** at 9g 69s for 7g 12s of materials, beside the 5g Artisan rank it can't pass
  225 without: the rank's fee is now part of the stage's price.
- **One auction clicked twice was two purchases**: the buy hook logs every click; 39 rows since Nov 28 repeat an
  auction id (Lesser Mana Oil, Dec 14: 17 bought for 2g 37s, 14 in his bags). Dropped at read time.
- **Questing gold an hour 1.9g to 1.7g** (`config/measured_rates.yaml`): the Dec 11-13 window counted 5.4g of clicks
  that bought nothing (three Runecloth Reagent Bag clicks and two Green Silk Pack clicks, one mail each).
- Left for later: a buy click on a listing someone else took still reads as a purchase when it has its own auction id
  (the addon would have to log on the "Auction won" mail or the purchase event: an in-game change); the sales count
  reads 26k Rugged Leather sold on Dec 16 where 855 are certain fills (DATA.md's caveat; "28,764 sell a day" in the
  sell list rests on it).

### Dec 17: patch watch, the Dec 16 raid nerfs have numbers
Blizzard's Dec 16 hotfixes (forum 2403040/27) list the raid cut: trash -15% health again, every boss but Umbrinoth
10-60% less health and 10-40% less melee, Onyxia -33% health. `raid-nerfs-dec16` is confirmed; nothing for a priest,
a profession or consumable supply. Note `docs/notes/patch-2026-12-17.md`; the finding to add the numbers to the
calendar waits in `research/updates/20261217-1346.yaml`.

### Dec 16: daily study, the last run; market day Dec 15 full
Market day Dec 15 had 23 of 24 hours, so the study read thirteen days. The other houses' price still ranks the moves
on all seven houses at every horizon (28% of a gap closed the same day, 35% a day later, 38% at 4 days). Buying where
a good is 20%+ under the other houses weakened again: a day later -3.2% after the cut (-5.0% to +0.7% over goods and
days), 4 days -1.3% (-5.0% to +4.3%); it beats any liquid item on every new day and still loses money while the market
falls. X7 unchanged (four weeks, +0.9%, across zero); its fifth week (Dec 10 to 17) goes to the Sunday run. No new
test, no finding. The daily study ends here; the agenda is read on Sundays and by the event sessions. The lab's daily
block is retired; nothing ran there.

### Dec 16: the Dec 9 raid unlock through its first raid week (scheduled raid study)
- Market days to Dec 15 on seven houses (`research/studies/2026-12-16-raid-unlock-week.md`, `raid_unlock_week.py`):
  raid consumables +22% by Dec 8, +40% on the unlock day, +15% at the week's end; the priors decided Dec 14 fit them,
  the herbs and the enchanting materials. Fire resistance kept +9% (the prior says -3%): one finding, persist 0.05 to
  0.20 (`research/updates/20261216-2024.yaml`, for the owner). Supply of raid goods rose 50-100% with the price. The
  Dec 11 hotfix's herbs came back within four days; its products and Dark Rune kept their step. His kit on 114: 43g on
  Dec 9, 27-28g Dec 13-15.
- Agenda E1 scored once: undecided (runs again at the next event with a prior). H10 rerun: leveling goods rose no more
  than the rest of the list. Paper event cards on the unlock: 38 of 50 hit, most of the hits quick bounces.
- Nov 25-27 have no full API day and were left out (base Nov 28-30); no market day Nov 28 to Dec 15 had under 15 hours.

### Dec 16: a read of today's plan on real data
- The plan's farm step told the main (Skinning 279) "Your Skinning is capped at 75: ... Glas is 75/75": the cap
  note took any character's training prompt. It now names only the farming character's own cap (`plan.next10`).
- The brief's gold line read "+91s since Dec 12. About -1g 46s a day": the pace was a least-squares slope that one
  high day (Dec 13) pulled down. It is now the counted change over its days (+23s a day). The coach's gold tile, which
  leaves a big buy out, now says so ("earned, a 17.7g spend left out"), so the two numbers read as different things.
- "Feast of Winter Veil in -1 days" in the brief and the dashboard: an event that has started reads "under way".
- The coach's questing row showed "the guide's pace: 40k" beside his own RestedXP rates: his own now lead; the update
  note for the addon no longer says gear and reputations "show after your next sync" when they already do.
### Dec 16: raid readiness on the coach page; owner items the sync now answers
- Coach page, "Raid readiness" (`raid_ready.py`, `config/raid_ready.yaml`; ROADMAP Now 1): each raid's gate against
  his sync. Hyjal level 60 only; the Barrow Deeps' locked wing and The Watchers' raid weeks to Honored (not met yet:
  about 2 weeks of the first five bosses after the trash's Friendly, so not before about Jan 26); the Drakefire
  Amulet chain's next step from his quest turn-ins (none before 55; LBRS, UBRS and four drakes).
- Goblin Ledger 0.9.0, Accountant Classic and his reputations and Merchant's Favor (90) synced on Dec 16, so the
  "update the addon", "re-install the Mac sync" and "read off his reputations" items are done and removed.
- Goblin Ledger 0.9.1: his synced error list held twelve `CHAT_MSG_SYSTEM` errors of Dec 10 ("a secret string
  value"): the client can hand an addon a string it may not read. Such strings are now skipped (the sale still logs
  from its mail). No new button; nothing to try in game beyond installing it with the next sync update.
### Dec 16: research update of Dec 16 applied (issue 138)
- The Dec 16 raid nerfs are on the calendar (`raid-nerfs-dec16`, hour estimated); nine goods tracked, two of them
  (Gingerbread Cookie, Preserved Holly) tagged as Winter Veil goods. DECISIONS.md, Dec 16.
### Dec 16: patch watch
- The Dec 15 class tuning is live (hotfix post #26): Penance, Soul Warding and Power Infusion facts confirmed. Dec 16
  blue post: a third raid nerf (almost every encounter, numbers pending) and consumable supply "under discussion".
  Note: docs/notes/patch-2026-12-16.md. One finding for the owner: put the Dec 16 raid nerfs on the calendar
  (research/updates/20261216-1344.yaml).
### Dec 15, evening: research updates decided, addon PRs cleared to merge
- Owner: go with the session's suggestions on issues 56, 70, 127 and 130, and merge PRs 114 and 118 before the
  in-game test. Applied all but two findings (DECISIONS.md, Dec 15 evening); the camp-reagent notes now say 50s.
### Dec 15: dungeons against questing, from Dungeon Journal and RestedXP (Goblin Ledger 0.9.0)
He asked whether his dungeon runs pay better than questing. Two addons he already runs keep the answer: Dungeon
Journal (24 timed runs on the main: start, end, kill XP, coin, merchant value of loot) and RestedXP Guides (/played
and XP by zone for every level 11-47). Goblin Ledger 0.9.0 copies their numbers only (no party, roll or other player
names) and takes an XP sample at every loading screen; `sessions.py` puts dungeons and questing side by side on the
coach page ("Dungeons vs questing") and the Discord card. First reading, before any dungeon quest turn-in is counted:
the last four runs (levels 38-41) 22k kill XP and 3g 53s an hour; questing at 42-46 from RestedXP 22k an hour with
every AFK minute in /played counted, 31k in his most focused levels. His own live questing samples replace the
RestedXP range once they hold an hour.

### Dec 15: disenchant, auction or vendor on gear (Goblin Ledger 0.8.0)
Enchanting is 150 on the priest (last sync). Gear tooltips now say which pays most and what each is worth,
and "Keep" for a possible upgrade; `/gl loot` sums up the bags; a merchant visit names what to
disenchant first (`Loot.lua`, docs/ADDON.md). On Dec 13 prices a 46-50 green disenchants for about 66s, a 41-45 one
about 43s, a 51-55 one about 94s (Forever has no skill gate: first
version gated on Classic's skill per tier, removed before merge). Version 0.8.0, after PR 112's 0.7.0. Untested in the real
client: the Soulbound line in tooltip data, `GetAuctionPriceByItemLink`, `C_Item.IsEquippedItem`. Found on the way:
`config/income60.yaml`'s `green_56_60` basket counts 2.625 Illusion Dust a green (the 2-5 range of 61-65); Forever's
observed is about 1.1-1.2 (items 13864 and 254123), so the at-60 disenchanting income is overstated. Not changed here.

### Dec 15, afternoon: daily study, no new market day
- The study ran a second time today; market day Dec 14 was already read this morning (#128) and Dec 15 closes at
  10:00 UTC Dec 16, so readings stand. One line in the agenda's Log. Next: the last daily run, Dec 16.

### Dec 15: open work merged, orientation docs made current
- Merged #132 (gold and XP an hour by activity, Accountant Classic sync), #133 (own selling study), #131 (price gaps
  alerted at once, Auctionator import mended) and #84 (healing gear on the coach page) once CI was green, resolving
  the STATUS/DECISIONS conflicts between them by keeping every entry.
- Left open, waiting on an in-game test (the Dec 15 rule): #114 (Goblin Ledger 0.8.0, disenchant / auction /
  vendor on gear tooltips) and #118 (0.9.0, Dungeon Journal and RestedXP copied live; it conflicts with main and will
  need the version bump redone after #114).
- CLAUDE.md now carries the Dec 15 standing decisions, where his character data comes from, and every scheduled
  workflow and scheduled session in one list; "Where things stand" here points to it. Duplicate and outdated
  owner items removed (the addon update was listed twice; the sleeping-Mac heartbeat is done by `watch`).
- Branch deletion is refused to sessions; `prune-branches` (dry run, Dec 15) lists 29 merged branches it would delete.


### Dec 15: gold an hour by activity, measured (coach page; research/studies/2026-12-15-activity-rates.md)
- Questing at 42-46 paid **1.9g a logged-in hour (1.3-2.3g)**, net of training, repairs and flights, and 22.5k XP;
  dungeons at 37-41 2.7-4.9g a focused hour; auction sales 4.8g a day. At 30-40 hours a week from 7.3g: the first
  Tailoring trip (21g) about Dec 17, the 40g switch about Dec 19, level 60 about Dec 31 (Dec 24-Jan 13), the epic mount
  about Jan 22 (Jan 16-Feb 3, the at-60 income being the plan's).
- Accountant Classic now syncs (GUID lines left out) and replaces the questing line after 8 hours over 3 questing days.
  **Owner step on the Mac**: `bash mac/install.sh` once after pulling (it copies the new sync script); the PC's
  install-sync pulls it itself.

### Dec 15: what actually sells for him (research/studies/2026-12-15-own-selling.md)
- Done: his own auction results per item, 411 auctions Nov 28 to Dec 15 (script `own_selling.py`, read through
  `selling.auctions`). Without the writs 88% of finished listings sold; deposits lost on everything unsold were 1.03g
  in 17 days; commodities sold 91-96% from under the lowest listing to 25% over it. Gathered leather and cloth were
  30.5g of the 85.7g. The Craftsman's Writs are a copper market (19 of 173 sold, for 1-48c), not a slow one. Today's
  post: potions +1.0g over cost, feathers at 20s, not 12-16s (this lot cost 20.9s), Soul Dust break-even.
- Against PR 132's 4.8g a day: right range for sale money, but its `net` counts the deposit back, and about a third
  of the sale money repaid goods he had bought; the auction house added 3.8g a day over 14 days (5.5g over 7).
- Next: if the owner agrees, the Bags page's selling record could carry the per-item call (list / vendor / don't
  list) and the plan's "about Xg" for a post could say the gain over cost beside the gold back.

### Dec 15: weekly research (research/updates/20261215-1500.yaml, 3 findings for the owner)
- **The Dec 8 shock has a cause**: a silent merchant price cut. The six camp-workstation reagents (Bottled Screams,
  Golem Heart and four more) sell to a merchant for 50s since about Dec 7 21:00 UTC (was 2g 50s); their auction price
  slid 78% to just above that in 18 hours and held a week; the workstations fell 40-54%. Two findings move the
  calendar entry and fix the six universe notes (they still say 2g 50s).
- **The Dec 8 recipe cost cut** moved no reagent within a day; over the week only the dyes fell (Magenta -54%,
  Cerulean -26%). Recorded in analogs.yaml; no prior (for review).
- Web research Dec 14-15: nothing new beyond the patch watch's filing (Dec 14 hotfixes, Dec 15 class tuning). Winter
  Veil: still no Blizzard post; the client calendar says Dec 15 06:00 realm time. Hardcore: still no date. The Dec 9
  raid unlock is left to the Dec 16 study. Script: research/history/scripts/dec8_events.py.

### Dec 15: the price gaps of Dec 7-9, alerts at the first miss, the Auctionator import mended
- **Why the coach saw 12 of 17 days full**: Dec 7-9 (and Dec 1, Dec 13) lost hours while the Mac slept, before the
  night watch existed (Dec 14). Since the watch around the clock, 39 of 39 hours kept (Dec 14 00:30 to Dec 15 14:29
  UTC). The lost hours can't be backfilled: Blizzard serves only the current snapshot, and his Auctionator scans keep a
  day's low and high, which those days' daily rows already have (docs/ALWAYS-ON.md, Dec 15).
- **Auctionator's import had read nothing since Nov 28** (its new chunked format); fixed, and a file that yields no
  prices is now a warning. The next upload writes Nov 28 to Dec 14 into `backfill/auctionator/`.
- **Alerts**: "Collection has stopped" at 2 hours (was 4), and a closed hole of one hour or more is said once
  ("1 hour of prices missed"). The dead-man's switch pings only on fresh prices; it waits on the owner's
  healthchecks.io check (above). A watch whose loop fails still hands over.

### Dec 15, daily study: market day Dec 14 full; X7's fourth week lost
Market day Dec 14 had all 24 hours, so the study read twelve days. The other houses' price still ranks the moves on
all seven houses at every horizon. X7's fourth held-out base day (Dec 6, sold Dec 13) lost 2.0% after the cut while
any liquid item lost 5.1%: the cheap-house purchase beats the control on 4 of 4 days, but the four pooled are +0.9%
(-2.7% to +6.5%), across zero. The fifth day (Dec 10, sold Dec 17) is read in the Sunday run. No new test: the rest of
Next tests is closed, scheduled elsewhere, or short-horizon work stopped on Dec 13. No finding. Next: the last run,
Dec 16. The lab's daily block is retired; nothing ran there.

### Dec 15: monthly coach (scheduled session, its first run)
- Scored: none. No card's `score_on` has passed (the first is P2026-12-enchanting-endgame-q1, Feb 25, 2027).
  Summary line: "Predictions: 15 frozen, 0 scored; next scored Feb 25, 2027". Record: NOT YET (v3); factory 0 frozen.
- Coach page (`wowgold coach`), read against the data: one call (Warbear Leather, Rugged Leather, Heavy Scorpid Scale,
  Thick Leather and Raw Nightfin Snapper fall 10%+ a week on 5+ of the 7 houses: sell each day he logs in). Gold
  7.3g; the Tailoring trigger (40g) about Dec 20-22; epic mount (900g) Apr 13, 2027 at his 7-day pace (7.5g/day,
  no raid kit), about Jan 25-26, 2027 if the level-60 income plan holds (an estimate until his addon logs 60 runs);
  level 60 about Dec 31. The arithmetic checked (32.7g / 7.5g a day; 893g / 7.5g a day); nothing looked wrong.
- New cards: none. Every named decision (epic mount via Mooncloth, raid consumables, Enchanting, Tailoring and
  Mooncloth) and every big event 3-12 months out (spring update, spring raids, summer) already has a card frozen
  Dec 14. The one uncovered event, the autumn 2027 tier (~Dec 1, 2027, content unknown), names no decision yet and
  would score after this routine ends; under v3 any new hand card would share a cluster with the 15 anyway.
  Hardcore has no announced launch date (web search, Dec 15), so its templates stay unfilled.
- Data health, house 114: since the API archive began (Nov 28 to Dec 14, 17 closed market days), 12 were full
  (20+ hours), 71%, under the 90% bar. About 60 hours were lost, most on Dec 7-9 (15, 11 and 17 hours) and on
  Dec 1 (18) and Dec 13 (17): days with no heartbeat running. The always-on heartbeat (Waiting on the owner) fixes it.

### Dec 15: patch watch, the Dec 14 hotfixes
- Blizzard's Dec 14 hotfixes (forum 2403040/25): Hyjal's Underdusk Frenzies hit softer and most raid gear is modestly
  better. `raid-tuning` updated in `config/patch_watch.yaml`, the post handled, `checked_through` moved to Dec 15 01:09
  UTC; what it means for him: `docs/notes/patch-2026-12-14.md`. No plan file changes; no finding raised. The Dec 15
  priest tuning is still announced, not confirmed live.

### Dec 15: the forecast's accuracy scorecard, and a fallback where it has no edge (owner: "top notch" analytics)
- `forecast_scorecard` (research/studies/2026-12-15-forecast-scorecard.md): every run scores the last 28 days of
  forecasts by kind of good and horizon against "no change" and a weekday baseline, with block-aware intervals:
  ADDS, NO EDGE or HARMS. Pooled, live v2 is 0.85 / 0.89 of no change's score at +1 / +3 days. Cloth is HARMS (1.65x
  at +1 day): calm goods give the forecast nothing to win, and Runecloth's raid tag drew a rise and then a "dip" that
  never came. Small predicted dips (3-10%) don't come; big ones mostly do.
- Where a cell is NO EDGE or HARMS, the forecast he sees shows today's price and band, and "wait" / "hold for a
  rise" say "no edge" (raw forecasts are still logged and scored, so a cell can earn its way back). On Dec 15 that is
  74% of forecast points, mostly 3 days and beyond, where the live record is still short. `forecast.scorecard_fallback`:
  on (default), `harms` (only where worse past doubt), `off`.

### Dec 15, evening: the War Chest paused for the Tailoring switch
- Owner: "lets pause the wager pot and push for tailoring faster". `paused_until: tailoring230` (resume with `goal done
  tailoring230`); the plan keeps what the Tailoring and raid lists buy instead of selling it. The fastest path, from his
  /reload after clearing his wagers: research/tailoring-2026-12-14/README.md, "Dec 15" (trip 1 about Dec 16, trip 2 and
  the first Mooncloth about Dec 19-21).

### Dec 15: data audit end to end (docs/notes/data-audit-2026-12-15.md)
- **Asked** (owner, Dec 15): no new in-game features until the addon is tested in the client; make the data
  analytics trustworthy and red-team the assumptions against real data.
- **Found**, ranked: the Coach tab dated his skills and bags from the upload, not the game's save (a logout-old save
  read as today's); the weekly forecast backtest has failed since Dec 10 (a relative path) and nothing said so; 4
  overnight holes over 6 hours since Nov 28 (86% of hours collected on 114) never reached the coach; an older save
  could take back newer skills and level once two computers upload; the addon in game is 0.6.0 against 0.7.0.
- **Changed**: a data line (`datahealth.py`) first on the Coach tab, the coach page and the morning card (prices'
  age, the last market day's hours, the save's age with "/reload or log out" past 24 hours, an old addon); save
  times kept per character (`savedAt`, `profsAt`, `levelAt`); weekly workflows alerted at their first failure; the
  backtest's path fixed. The Classic-sourced assumptions still standing are listed in the note.

### Dec 15: when to buy the Tailoring 1-230 materials (research/tailoring-2026-12-14/BUYING.md)
- **Asked** (coordinator, for the owner's "more work"): the cheapest way to time the Tailoring purchase.
- **Found**: nothing on the list is trending and the forecast has not beaten "no change" on these cloths (7 days out:
  Runecloth 15.5% error against 3.4%), so buy on the day, in the evening (2-4% cheaper), at the "good at" limits;
  Mageweave (5s 77c) and Silken Thread (6s) were high on Dec 14. He holds 157 Mageweave and 43 Silk. In one sitting
  the route needs about 44g cash at its peak (disenchanted belts are dust, not gold); split in two trips it needs
  about 21g on the switch day (1-205) and about 24g before the first Mooncloth (Runecloth Belts).
- **Changed**: a `tailoring-230` list in `config/shopping.yaml` (need-by Dec 19; the Runecloth trip Dec 22; spikes at
  10%), so the Shopping page prices it daily, takes off what he holds and calls the spikes. No code change.
- **Open**: move the list's dates to the real switch day; the 40g switch trigger stays (it covers trip 1).

### Dec 14, night: buying a wager places it (Goblin Ledger 0.7.0)
- The real-wager scoreboard (PR 109) found 13 of his 15 real trades bought without Place, and 5 that paid 3g 14s over
  their cards' limits. A **Wager** button above Restock on the auction house panel names the next card with what is
  left to buy and the stake; a click searches it in Auctionator capped at the card's limit, and the buy writes the
  Place itself, with the card's terms (`via: "buy"`). A buy of a card's item that didn't come through the panel stays
  a plain purchase, but its row says "bought, not placed" with a Place button. Mock game only: not yet seen in game.

### Dec 14, evening: his trading record in real gold (owner: "play stock market trader")
- **Built**: `ledger.trading_record` (plan `trading_record`): every buy a card named in the 72 hours before it, placed
  or not, one row per card: paid each against the card's "buy at X or less" (slippage over it), sold after the cut,
  banked, on the shelf at today's lowest listing, win/loss once nothing is held. Placed trades are told from the ones
  bought on a card's tip without Place, which the War Chest does not count (capital.link: placed_only). Shown on the
  Wagers page ("Your trading record", above "Your wagers" and apart from the training dummy), on Nixxle's `wagers`
  and `status` (one line) and in full with `record` (`trades`, `pnl`). No setting; nothing else changes.
- **What the data can and can't see**: buys (with the mail's Amount Paid) and sales (mail, or the house's snapshots
  until the mail is read) are already synced, so no addon change is needed. Units used or turned in show as "used"
  and count in neither result. Held units still go to an item's oldest buy, so a good he also gathers (Mageweave)
  reads as held.

### Dec 14, evening: the night watch around the clock
Why market day Dec 13 lost 10:00-15:59 UTC: the Mac ticked last at 05:19 UTC and next at 17:26, and the night watch
was merged only at 04:07 UTC Dec 14, so GitHub's two scheduled runs in that time (08:01, 13:41) started nothing after
them. Nothing failed. The hours cannot be backfilled (Blizzard keeps only the current snapshot; Auctionator scans only
while he plays). The watch now stays alive around the clock: it rests while the Mac ticks, relays every 5 h 30 min,
and the Mac's collect ticks and the schedule restart it if the chain breaks (docs/ALWAYS-ON.md, "the watch around
the clock"; off switch `WATCH_RELAY=off`). Replayed on Nov 28 to Dec 13: 12 hours lost by scheduling with the watch
as it was, 0 with this. For the daily study: X7 reads Dec 13 only as a sale day, from its last four hours (06:00 to
09:59 UTC Dec 14), which were collected; only `read_day`'s 20-hour gate drops it. Since the evening of Dec 14 a day
with a complete outcome window serves as X7's sale day (AGENDA X7 amendment), which restores base day Dec 6's week. Next: the outside tick (docs/ALWAYS-ON.md) remains the only trigger that does not live on GitHub.

### Dec 14, daily study: no new full market day
Market day Dec 13 closed with 18 of 24 hours on all seven houses (none at 10:00 to 15:59 UTC), under the study's 20,
so the readings stand as of Dec 12. X7's base day Dec 6 lost its week; its read at five now waits for market day
Dec 18 (after this study's last run, Dec 16). Market day Dec 14 has every hour so far. Next: the runs of Dec 15 and
16 (the last). The lab's daily block is retired; nothing ran there.

### Dec 14, afternoon: the trade faction costs from his synced state
His first full sync (19:44 UTC): Durotar Supply Neutral 2,000/3,000 (Shipping Label done), Merchant's Favor 90,
**Undercity already Honored** (16,433: the 900g epic mount price is his; the cloth donations leave the plan).
`favor.honored_road` now starts from his synced rep and skips the quests his rep shows done: You're Hired! (3
crates) and Special Deliveries (3 writs) remain, about 2.3g up front on Dec 13 prices, about 2.9g back.

### Dec 14, afternoon: Restock, one button down the consumables list (owner: "an easier experience purchasing the highest value consumables")
- Goblin Ledger 0.6.0: a **Restock** button on the auction house panel names the next consumable to buy, best value
  first; a click searches it in Auctionator capped 25% over its usual price, a buy moves it on, right-click skips. A
  budget row (-1g/+1g, `/gl kit budget N`) keeps the top lines that fit; the Auctionator list and Search all follow it.
- Not yet seen in game: a Blizzard patch landed the same afternoon and he could not log in. If the client's interface
  number changed, the addon list says "out of date" until the TOC is bumped (`/gl debug` reports the build).
### Dec 14, noon: the cards' odds made honest (research/studies/2026-12-14-card-odds.md)
- The cards showed 0.97-0.998 for event, scout and long-shot cards; cards shown 0.85 hit 0.68, and cards past their
  date reached their target about two-thirds of the time (not "86% of 397", which counted small gains on expired
  cards as wins; corrected here and in DECISIONS). New `kind_odds`: each kind's chance is corrected from its own paper
  record pooled toward all cards, at most 0.9, at most the average card's rate for a kind with under 10 graded ideas,
  and a hit pays 8% less for fills above the limit; stakes size from it. On by code default (`wagers.kind_odds:
  {enabled: false}` turns it off): it passed its out-of-time check, narrowly (Brier 0.234 to 0.231 on Dec 7-11).
  Dec 14's long shots now show 0.54, event cards 0.66-0.72. The Black Market cap thesis does not hold on this data (a
  material far below its cap rose 50% of the time over a week, like anything else): research update
  20261214-1827 asked him to stop those cards; he kept them as long shots (Dec 14), now shown at about 0.54.

### Dec 14, afternoon: the consumables list in the addon (owner: "incorporate the consumables purchasing list into the addon")
- `config/consumables.yaml` is the one source for the kits by level: the leveling kit (his Claude Doc's ranked list,
  with each upgrade under the line it replaces at 49 and 55) and, at 60, the raid list from `shopping.yaml`
  (`list: raid-week-1`, so that list keeps one source). `consumables.py` prices each line; the data file carries it
  as `cons`; the Shopping page shows every line with its levels.
- Goblin Ledger 0.5.0 (`Consumables.lua`): the auction house panel shows the kit for his class and live level,
  have/carry from bags, bank, mail and AH buys since the mailbox; Auctionator list "Goblin Ledger consumables" with
  what is missing, capped 25% over the usual price; `/gl kit`; a tooltip line. A new file in the TOC: the game needs a
  full restart, not a /reload.
- Open: the Doc stays his readable page and does not read the repository; a change to quantities goes in the yaml.
  Major Mana Potion at 49 is read as 2 for the hardest bosses beside the 3 Superior (the Doc gives no number).
### Dec 14, late morning: the War Chest is 25g, up to 5g a wager (owner: "lean into the play of wagers")
- `capital.play_money`: budget 25g, max 5g a wager, 20 open, and the Dec 11 reset's guards as stake rules (no
  wild-reset long shots, nothing under 5 sales a day, above 1.5x the 7-day median or above craft cost). On the data of
  Dec 14 the plan stakes 11 of 12 cards, about 13g in all, the largest about 3g. He was told the odds plainly: the
  paper record (about two-thirds of cards past their date reached their target) grades small lots at the card's limit; his realized record is about +1g 14s.

### Dec 14, late morning: the owner's yes to every pending finding (41), applied
- Research updates 20261214-0320, -0945, -1257, -1454 and -1514 applied (docs/DECISIONS.md lists what changed):
  the raid unlock's priors now follow Dec 9 as measured, lifecycle drifts slow to a floor, cost push is on, the
  calendar carries the December hotfixes and shocks, and v3 runs as the shadow from the next collect. Three tests
  that pinned the old shadow setting now pin it explicitly. Still pending: 20261213-1946 and 20261214-1711.

### Dec 14, late morning: round 17, v3 ready to shadow; how prices meet a new raid tier
- **v3 shadow readiness (research/studies/2026-12-14-v3-shadow-readiness.md): ready.** Under a second a run, about
  3.5 MB a day of logs; nothing he sees changes but the Research page's shadow card. No look-ahead in the live path.
  Fixed: the shadow report's ranges now draw blocks of days (a day's ratio carries over, lag-1 about 0.7), shadow
  scores are gzipped after their month, and an item's "driver" tag no longer changes between runs on a tie. A verdict
  at +1 day needs about 9-12 forecast days. He accepted the shadow (Dec 14); it goes on with the research apply.
- **Phase unlocks (research/history/phase-unlocks.md): no date for the spring raids.** Blizzard's stated minimum of
  four months between tiers makes Apr 7 the earliest day; no content comes between; there is no test realm, so every
  resistance at the next tier is a surprise like Dec 9's. Forever cuts its cost spikes within days, so the Dec 9 decay
  (about 3 days), not Classic's weeks, is the analog. Research update 20261214-1711 (4 findings) for his decision.

### Dec 14, day: consumables for a Holy priest, checked against his own buffs (owner: "not list anything i wouldn't ever use")
- `research/coach-2026-12-14/priest-consumables.md`: Forever's stacking rules (an elixir adds nothing to a stat that
  Fortitude, Divine Spirit or Arcane Intellect already gives; food, alcohol and Blasted Lands buffs do stack), the
  Forever tooltips of every healer good, what is left out and why, and prices on 114. Blizzard's Dec 11 hotfix
  (opened this time) confirms stat elixirs last 1 hour.
- Raid list (`config/shopping.yaml`): out Elixir of the Sages, Major Mender's Potion, Magic Resistance Potion; in
  Elixir of the Whale for its crit. The owner's readable version is his Claude Doc "Consumables for a Holy priest".
- Open: no Blizzard post states the stacking rules (Wowhead's test plus five guides); Mark of the Wild against an
  Intellect or Spirit elixir is assumed. A one-minute check in game settles each (the character sheet before and
  after drinking).
### Dec 14, night: the coach as the dashboard's first tab (owner: one place to open while playing)
A **Coach** tab leads the dashboard and is where the page (and the installed phone app) opens: what to do next, then
goals and dates, then the coach's deeper sections folded (docs/DESIGN.md, "The Coach tab"). `coach_site.py` writes
`data/coach.json` every pipeline run from one coach build that the Discord coach now shares (`pipeline.coach_build`),
so the page, the Discord card and `wowgold coach` never disagree. Sections from the coach PRs still open (healing gear,
trade factions, Character) appear on the tab when they merge, with no site change. The Quest Log stays one tap away.

### Dec 14, night: the patch watch, and the Dec 15 class tuning read (owner: "keep adding to your scope")
Blizzard's posts read at 09:30 UTC (`docs/notes/patch-2026-12-15.md`): no hotfix after Dec 11; the Dec 15 class
tuning (Kaivax, Dec 12) is announced, not live: Penance base healing doubled, Soul Warding's shield discount 60%,
Power Infusion always buffs the priest too and boosts shields. Penance is Discipline row 5 by a fan database (not
Blizzard), so it costs a deep Holy build about 20 points in Discipline; his talents aren't in the repo (open
question). No profession, raid, reputation or gold line in it; the raid kit is unchanged (the Dec 11 herb cut is
already in its prices). New: `config/patch_watch.yaml` (31 facts the plans rest on, each confirmed, unconfirmed or
announced, with its Blizzard source and the files to recheck), `wowgold patchwatch` (the collect run reads the
hotfix thread and blue tracker at most hourly; a post that names a fact gets one Nixxle callout and an open hit in
state/patch_watch.json), and the daily patch watch session (6:41 am Phoenix) that turns hits into notes, fact
updates and findings. A new module during the Dec 11 reset's pause (to about Jan 11): his call at merge.

### Dec 14, night: consistency review of the night's plans (owner: "more and deeper and better")
Every fact two parts of the project stated differently, checked against the data branch: docs/notes/consistency-2026-12-14.md.
The epic mount is 900g for him (was 1,100g in settings, 1,000g in the coach's dates) and the Tailoring switch gold
and skill (40g, 230, owner approved via PR 87) live in `config/settings.yaml`, read by the coach page and the Discord coach. Red team: 60
lands Dec 23 to 31 on his own XP record (Dec 22-25 needs 30-40 hours at a guide's rate); PR 81's Jan 21 mount date
is a scenario resting on 23 unmeasured dungeon hours a week and a flat Mooncloth price. Asks for PRs 78, 80, 81, 87
are in the note.
### Dec 14, morning: round 16, buys without Place on the War Chest, and the night-gap sales rate
- **War Chest (red team F21):** under `placed_only`, buys made on a card's tip without Place now get their own line
  (dashboard, morning brief, Discord status, the addon's minimap tooltip): what he paid, the card, how far over the 1g
  cap it would have been. On real data: Long Elegant Feather x20, 3g 69s 89c in 2 buys on Dec 13, not counted as
  wagers. A Place on a card of the same item within 24 hours still links a buy (the existing flow; no new action).
- **Gap-aware sales (research/studies/2026-12-14-gap-aware-sales.md): not adopted.** A lost night reads high because
  the measured hours' rate is spread evenly over the day, and 3-9 am Phoenix is the quietest stretch. An hour-of-day
  profile fixes house and tier totals (Dec 13's +11% to 0%) but makes single slow goods slightly noisier, so it
  failed its pre-registered rule. Keeping one collection run inside the night fixes it for every good; the
  consumers of sales read 7-day windows, which shrink one lost night to about 1.5%.

### Dec 14, morning: round 15, where the live forecast's error sits, and a red team of rounds 13-14
- **v2 error anatomy (research/studies/2026-12-14-v2-error-anatomy.md): no single fix, the band is what's left.**
  47% of v2's WIS is the median's miss (about 70% of that is noise no forecast can reach), 29% band width, 24%
  misses outside the band. No slice holds more than 4.4% of the error. Three pre-registered fixes (blend toward no
  change, a volatility-scaled band, a band by kind) each failed the rule on held-out days. The band that follows a
  good's own volatility is what v3 already does, so the finding is to run v3 as the shadow (`forecast.shadow: v3`;
  today `v2`, which runs nothing): research update 20261214-1514, for his decision.
- **Red team (research/studies/REDTEAM-2026-12-14c.md): 23 findings, no verdict changes.** Fixed: a 3-hour look-ahead
  in the step study's calibrations (v3 moved by 0.002 or less), wording in three write-ups. `placed_only` checked end
  to end: the War Chest goes from 0 of 5g free to 5g of 5g. For Jan 7: the Winter Veil test's base is stale (Small
  Egg was already +0.27 above it by Dec 13), so read each good against its Dec 13 level before the headline. Open:
  buys made from a card without Place now count nowhere against the 1g cap (F21, a War Chest line suggested); the
  factory must not run between Jan 5 and Jan 6 22:00 UTC or it freezes Jan 4 cards (F22; the scheduled run is Tuesdays
  from Jan 12, after that window).

### Dec 14, morning: round 14, a test frozen before Winter Veil and the cost of the Mac's sleep
- **Winter Veil (research/studies/2026-12-14-winter-veil-preregistration.md): frozen at 14:46 UTC, a day before the
  holiday opens.** The priors' moves for Small Egg, Ice Cold Milk and the raid basket against no change and a
  no-Winter-Veil engine, on all seven Normal houses, base Dec 10-13, windows Dec 16-19 and Dec 22-26 deciding, with
  an analyst's column beside it. Score once on or after Jan 7, 2027 (`winter_veil_test.py --score`; a scheduled
  session does it). Seen while freezing: `winter_veil_cooking`'s run-up is 0 in config/priors.yaml, so Small Egg's
  move comes from the holiday tag alone; left as it is, for the test to judge.
- **Collection gaps (research/studies/2026-12-14-collection-gaps.md): prices are fine, sales are not.** A gappy
  day's `min_med` is off about 3% (bias +0.4%), an eighth of a normal day's move; the cards' 18-hour valid-day rule
  drops more truth than it saves (dropping a gappy day moves a 3-day window 12-15%, keeping it under 1%). A night
  gap over 6 hours makes sales per day read 9-14% high; one or two collection runs inside the night fix most of it.
  Three findings for his decision, no code changed.

### Dec 14, morning: round 13, two engines tested, two decisions in (owner's yes on the record and the wagers)
- **His two answers** (docs/DECISIONS.md): `RECORD_RULES = "v3"` with weekly factory cards from the period of Jan 11
  (a scheduled session each Tuesday from Jan 12; factory.yaml lost the herbs before any card), and
  `capital.link: placed_only` (only cards he placed are wagers; about 4g 45s of the 5g can be staked again).
- **Step engine (research/studies/2026-12-14-step-engine.md): no.** A changepoint forecaster beat no change by only
  2-4% on the final week and failed the pre-registered rule; v2 and v3 beat no change by 12-15% at +1 and +3 days.
  The lifecycle study's "no change is best" holds for baskets over weeks, not for one good a few days out.
- **Interval widths (research/studies/2026-12-14-interval-widths.md): study only.** The live engine's 80% band is
  about right on average (77-79% in the raid week); its 50% band is too wide and its 95% band too narrow, gear's
  bands too wide, consumables' and event goods' too narrow. A calibration layer cut WIS by under 1% but did not help
  the 80% band in the raid week, so nothing changed in src. Its table of widths for new cards is in the study.

### Dec 14, night: Tailoring re-priced from Forever's recipe table; the trigger is 40g, not 135g
`research/tailoring-2026-12-14/`: Forever's whole Tailoring list (Wowhead's Forever spell data: colours, reagents,
fees), house 114's Dec 11-13 prices, Forever's merchant prices for the crafted pieces and Forever's observed disenchant
odds. Cheapest trainer route 1-230 (silk cloaks, Black Mageweave Leggings, Runecloth Belts): **~70g bought, ~49g back,
~21g net** plus ~9g of ranks and recipes, in batches of at most ~25g. Mooncloth nets ~45g a cooldown (11g a day).
Call: drop Skinning at the next Undercity visit; the pattern (Qia, 1g 90s, BoP) at the first Everlook trip, which opens
at Timbermaw Unfriendly (Deadwood kills in Felwood, 48-50). `coach.TAILORING_TRIGGER_G` 135 -> 40;
`config/routes/tailoring.yaml` is the new route for the priest, goal skill 230; `leveling.plan` now counts what the
pieces sell back for (Forever's client prices only) and the dashboard shows the net. Cross-checked with PR 85's
`wowgold profession Tailoring` (32g net merchant-only, same as ours).
### Dec 14: the character sheet in the addon (0.4.0) and the coach's Character section
Goblin Ledger records what he wears (item, enchant, healing bonus from the tooltip, durability), his talents (points
per tree, ranks, points unspent) and his currencies (Merchant's Favor, 3402), read only, in `Character.lua`; level,
XP, reputations and profession skills were already recorded but his installed 0.3.0 predates the reputations. Every
call is guarded and `sheetApi` (also in `/gl debug` and bug reports) names which answered, so the first sync with
0.4.0 says what Forever's client allows; the talent read assumes Classic trees (`GetTalentInfo(tab, i)`) and says
"missing" or "C_ClassTalents only" otherwise. The ingest keeps each part as of its own time. `wowgold coach` has a
Character section (`character.py`): upgrades per slot against `config/gear.yaml` (the gear thread's list; none until
it merges), worn-out pieces, unspent points, Undercity to Honored (the 900g mount), Durotar Supply and Logistics,
Merchant's Favor against what it buys, the next profession rank, and the update step when the synced addon is older.
Fixed: a profession window he only looked at (a link in chat, a guild list, an NPC crafter, or a profession the
character lacks) no longer writes recipes onto his character; his alt's 78 Enchanting recipes and his main's
Herbalism entry go at the next ingest. `install-sync.ps1` now pulls the clone first, so updating is one run and a
`/reload`. Not known until his first 0.4.0 sync: whether Forever's client has Classic talent calls and
`C_TooltipInfo`.

### Dec 14, morning: round 12, the long view (owner: "keep going - i want more and deeper and better")
- **Lifecycle curves** (`research/studies/2026-12-14-lifecycle-curves.md`): after the launch shake-out (Nov 4 to
  about Nov 25) prices move in steps (the raid week, the hotfixes), not drifts; out of sample no change was best or
  tied for 10 of 17 baskets. Two drifts are real: pre-raid BoE gear (about -10% a week, slowing to a floor by
  February) and low/mid materials (+10-15% in a year). The house level is flat. None of the 15 cards is outside the
  lifecycle band; six lean low (both Mooncloth, both endgame enchanting, flask-q2, disenchant-q2), and the cards are
  2-3 times narrower than the archive supports. New guidance for the monthly coach's cards: README, "Guidance for
  new cards".
- **Research update 20261214-1257** (9 findings, pending the owner): three market shocks as dated calendar entries
  (the camp-reagent vendor cut Dec 8, the Dec 11 hotfix, a weak Dec 13 one), three lifecycle drift corrections
  (pre_raid_bis, cooldown_product, raid_consumable early), and the weekly run's new movers and cost push. Two
  tag-drift findings this run repeated from 20261214-0945 were dropped by hand.
- **The side game, ready for a yes** (`2026-12-15-arena-audit.md`, "Ready for a yes"): `capital.link: placed_only`
  frees the 5g (the book goes from 28 rows to the 2 placed cards); `capital.play_money.guards` (wild-reset, thin, spike,
  craft cost), `show_limit` and `scoreboard` are each one line; with none set the run is byte-identical (checked on
  the real data and the selftest). The site and Discord need small follow-ups to show the new fields.
- **The event finder's wait can chase itself**: a longer read refits a longer decay and the window extends again;
  it reads at the latest at 21 days (`MAX_WINDOW`). A test that sat on that edge failed on one CI runner; it now reads
  past the cap.

### Dec 14, night: priest talent plan through 60 (owner: level 46-47, healing dungeons, Holy raider at 60)
- The owner's Claude Doc "Priest talent plan, level 47 to 60 and raiding": the leveling order from 47 (Holy hybrid
  14/32/5 at 60, Spirit Tap and Meditation first, Prayer of Mending at 58), the 17/34/0 raid build, dungeon
  (21/30/0) and battleground (19/32/0) variants, one reset at 60, dual spec (50g) later, and which trainer ranks
  44 to 60 to buy (~69g), hold for 60 (~16g) or skip (~51g).
- The facts behind it, graded: `research/coach-2026-12-14/priest-talents.md`. Open: the Dec 15 tuning (Penance
  healing +100%, Soul Warding 60%) may move the raid build toward Discipline; recheck about Jan 5, before the reset.
- The owner says he dropped Herbalism for Enchanting (Dec 14); `owner`/profession settings were not changed here.

### Dec 14, night: a pre-raid healing gear list, and the coach's "Healing gear" section (owner: spend the night on research and tool buildout)
He dropped Herbalism for Enchanting and is level 46 to 47. The gear research (Wowhead's Forever tooltips for about
200 items and 25 enchants, cross-checked on metaforge; prices from 114's daily rows, Dec 6-12) is a Claude Doc,
"Pre-raid healing gear for poetac". The biggest finding: cheap binds-on-equip pieces carry Forever-buffed healing
(Cassandra's Grace +44 head at 42 for about 6g; the Stormcloth pieces +15 to +24 at 39-45 for 1-3g each; the
Earthenweave pieces +22 to +40 at 47-56 for 2-6g each), about +80 healing for 21g now. Maraudon at 49-51 gives a
+116 dagger and a +112 staff (quest) from one boss. `config/gear.yaml` holds the list (items by slot, level, source;
the healing enchants with reagents) and `wowgold coach` now prints "Healing gear": the auction house pieces he can
wear at his synced level priced against their 7-day median (cheap or dear today), what opens in the next five
levels, and each enchant's reagents priced today against his Enchanting rank. Disputes the doc records: Truefaith
Vestments is +73 in Forever on both databases; the Stormcloth Vest (+58) has no known pattern source and was never
listed on 114; Enchant Bracer - Lesser Healing Power needs Desolace centaur reputation, not a quest.

### Dec 14, morning (Phoenix early hours): the side game audited
(The write-ups named `2026-12-15-*` and their "red team of Dec 15" were written on Dec 14 UTC; the date in their
names is a slip, kept because the grader's comments cite those paths.)
`research/studies/2026-12-15-arena-audit.md`: the War Chest reopened Dec 12 with 5g and has staked nothing: 5g 31s
is counted "in wagers", 70% of it feathers bought Dec 13 with no card placed (auto-linked within 72 hours, at 13-46%
over the card's limit). Since riding: +1s 98c realized (7 Mageweave). The paper record (71% hit) grades cards at
their limits, not his fills. The Arena honestly says "Not yet" (season 1 had no trial cells; first judged season Dec
17). Fixed: a sale mail's deposit refund was counted as wager profit. None of the reset's guards is in the stake
code yet (proposals P1-P4).

### Dec 14, morning: when can the record say something? (the red team's R19 and P6)
- **Re-simulated with the clustering as coded** (`research/studies/2026-12-15-record-grid.md`,
  `record_grid_sim.py`): at two hand cards a month on 114 the first verdict is about Feb-Mar 2028 under v1 (and its
  interval is too narrow: 3-5% false positives for 2.5%), about 2030 under v2. A grid of target weeks speeds v1 by
  counting overlapping cards as votes; the other houses as replicates give 10-20% false positives. A weekly card
  factory on 114 holds 2-3% and speaks after 16 weeks, but only with a band that follows the last 28 days' volatility.
- **Built, off until the owner says yes**: `RECORD_RULES = "v3"` (v2's vote and words, clusters by span, the factory
  a record of its own; default v1 unchanged, no card's grade changes: grader b487f9b3, LOG.md) and `wowgold predict
  factory --month` (`src/wowgold/factory.py`, `research/predictions/factory.yaml`; deterministic, refuses a changed
  rule under a month with cards). No factory card is committed.

### Dec 14, early morning: round 10 (owner: "keep going - i want more and deeper and better")
- **Do the other houses lead 114?** No (`research/studies/2026-12-14-lead-lag.md`): a move on 4+ other houses told
  nothing about 114's next 1-24 hours on held-out days (edge +0%, 90% range -4 to +4). The big houses (111, 113, 114)
  lead the small ones; 114 leads most. Nothing built.
- **Unannounced shocks** (`src/wowgold/shocks.py`, `2026-12-14-market-shocks.md`): simultaneous moves on 6 of 7
  houses (bursts 5 of 7). It caught the Faire, the camp-reagent vendor cut (22 hours before the client build), the
  raid unlock and the Dec 11 hotfix (+1.9 h after the post); chance rate about one calendar proposal in 7 weeks. The
  research run now proposes a dated `market_rule` entry for a shock the calendar lacks; the coach calls out a 25%+
  shock on his kit, enchanting materials, leather or cloth that no calendar event explains. Leads: Document Box left
  every house on Dec 8; the Dec 7 bind-on-pickup change (grade C) is confirmed by listings.
- **Red team of rounds 7-9** (`2026-12-15-redteam-rounds-7-9.md`): fixed the v3 calibration bins for +14/+30 days,
  and the event finder no longer proposes a lead it cannot see, a persist across a sign flip, or a path a pending
  finding already sets (its Dec 14 output drops from 9 findings to 2). The coach's call record says its sell-or-hold
  calls to Dec 13 are in-sample. **The record-rules choice is withdrawn for now** (R19): v2 as coded clusters coarser
  than simulated, and the first verdict is about 2028 under either rule; re-simulate before asking the owner.
- **Its method proposals P2-P5, done** (the write-up's last section): the event finder reads a tag once, when its
  window has closed (the decay plus 3 days, at most 21: the Dec 9 raids wait for Dec 31's data and must be read by
  about Jan 7, before the hourly tree drops the start). Every point is the statistic its interval is centred on, and
  the control is chosen on listings before the start. A hold call is right when the week's end is above the price it
  saw (hold 21 of 28), and its gold is a 7-day hold. The unreliable flag reads a 7-day-block range of the hit rate,
  with hysteresis: it flips 3-6 times less often on a coin. A no-edge call stays flagged about 40% of days; two
  other rules are in the write-up for the owner. The kit rule's callout no longer claims the page stops a call.

### Dec 14, small hours: round 9, the tools keep their own score (owner: "keep going - i want more and deeper and better")
- **Forecast shadow, any engine** (`pipeline.py`, `forecast_v3.py`): `forecast.shadow` may name legacy, v2 or v3
  beside the live model; off as configured today (v2 beside v2 runs nothing). `forecast.shadow: v3` logs
  `learn/forecasts_v3/`, scores it with the live scorer, calibrates v3 on its own last 10 days of scores, about +1 s
  a run. Every forecast and score row now carries `model`. `wowgold forecast shadow-report` compares the two.
  `find_forecast_bias` blocks forecast days by horizon with an effective n for autocorrelation (red team F2, F3);
  on today's scores still no finding, intervals wider.
- **Event studies, automatic** (`src/wowgold/event_study.py`, shared with the Dec 9 study script, output unchanged):
  the weekly finder now reads all seven houses, a narrow control (level 35+ trade goods with no event tag), the
  hourly pre-window, a robust peak, and fits timing as well as size, shrunk halfway toward the prior and proposed only
  when the interval excludes it. On raids-dec9 it proposes the hand-made findings' directions at about half their
  size. It cannot take a hotfix's step out on its own (the calendar does not list the goods a hotfix names).
- **The coach keeps score of its own calls** (`src/wowgold/call_record.py`): sell-or-hold calls replayed causally and
  judged over the next 7 market days, the kit rule ("not 6-10 pm") day by day. Dec 5-7: sell-each-day right 10 of 13,
  hold right 20 of 28, the kit rule 11 of 14 days (in-sample). A call type wrong more often than right over three
  weeks (12+ calls) is dropped from the page with a callout.

### Dec 14, late night: round 8 (owner: "keep going - i want more and deeper and better")
- **News sweep** (`research/news/2026-12-14-sweep.md`): no Hardcore date (the calendar's Jan 20 stays a guess); the
  Dec 15 class tuning buffs the Priest too (Power Word: Shield 60% cheaper with Soul Warding, Penance +100%); the
  raid items rework was due Dec 14 and had not landed by 08:00 UTC; no hotfix after Dec 11.
- **The Dec 9 raid unlock** (`research/studies/2026-12-14-raid-unlock-event.md`, seven houses): the kit's run-up
  began about a week out with most of it in the last two days, peaked on the unlock night and was over in about 3.5
  days; the Dec 11 hotfix took a third of the rise. For Jan 12 (not an unlock): buy the kit weekly, before 5 pm, don't
  stock. For the next unlock: buy 8 days out, never in the last 3 (about 20g saved per kit-week on Dec 9). Method
  flaw found: the broad "untagged goods" control rose 15-25% into the unlock and hides a fifth of an event's effect
  (fixed the same night: `find_event_studies` runs this method on every calendar event, `src/wowgold/event_study.py`).
- **Research update 20261214-0945** (9 findings, pending the owner): unlock timing (lead 10 days, peak day 0, decay
  3), healer consumables larger, fire resistance front-run, pre-raid gear falls at an unlock, the herb and crafting
  tags, two tag drifts, and the two news findings.
- **The record's rules, simulated** (`research/studies/2026-12-14-record-rules.md`): `RECORD_RULES = "v2"` (a
  symmetric standstill vote, one cluster per house and freeze day, exclusive verdict words) never shows skill for a
  no-skill or lucky forecaster and doubles the power of today's rules; implemented, default still `v1`, the owner's
  choice before Feb 25 (grader f7d00f93; no card's grade changes).

### Dec 14, night: round 7, deeper (owner: "keep going - i want more and deeper and better")
- **Gold per minute** (`research/studies/2026-12-14-gold-per-minute.md`): his synced sessions show 285-587 minutes
  logged in a day on Dec 11-13 (Mac only), not ten. Measured: a selling trip 55-110 s/min, questing about 2.5 s/min,
  cloth and skins on the way about 1 s/min; disenchanting greens loses to the vendor. At 50-60 Mooncloth is the best
  keyboard minute by far (one transmute every 95 h, about 45g; 36g 73s a cast on Dec 25,
  `research/gaps-2026-12-25/glas.md`). The market absorbs his volume (84% of units posted
  sold). Epic mount: about Jan 28 at 3-5 h a day, early April at 1-2 h. Coach pace fixes: the day riding was bought
  no longer counts as zero income, and the at-60 income starts at the level-60 date.
- **When to buy** (`2026-12-14-buy-timing.md`): the raid kit costs 3-12% more from 6 to 10 pm Phoenix (Major Mana
  +6.8%, all seven houses, every week, held out); any hour from 1 am to 5 pm is as good as another. Leather and fish
  list best mid-morning (held out, 9 of 9 leathers). Weekdays can't be measured yet. No code reads
  `priors.yaml: weekly_cycle`.
- **Forecast v3 candidate** (`2026-12-14-forecast-v3-race.md`, `src/wowgold/forecast_v3.py`, off): bands from each
  good's own realized volatility, calibrated on its own resolved misses. On the held-out houses WIS 0.974 / 0.981 /
  0.996 of v2's at +1 / +3 / +7 days at the same coverage; it does not fix the raid-week under-coverage. Proposal:
  run it as a shadow beside v2 (needs pipeline code) before any switch.
- **Red team of rounds 5-6** (`2026-12-14-redteam-hold-sell.md`, `research/predictions/REDTEAM-2026-12-14b.md`):
  fixed: the standstill check now reads the last day closed at the freeze, not the base's end (grader ffdacc82;
  high-herbs-q1 now votes 0 if it BEATs), and the gap bridge no longer runs for sold-out items. In the sell-or-hold
  rule: a call needs its slope 2 standard errors from zero, "pennies" is under 25c (it hid Thick Leather), and herbs
  are no longer read (Herbalism dropped). Proposals for the owner before the first score (Feb 25): a BEAT voted 0 by
  standstill while a LOST keeps its score biases the record toward NO SKILL (S2); the six round-5 cards are worth
  about 2.4 votes, not 6 (S3).

### Dec 14, night: the income plan at 60 (owner: research and tool buildout through the night)
`config/income60.yaml` + `src/wowgold/income60.py`, on the coach page as "Income at 60" (write-up:
`research/studies/2026-12-14-income-at-60.md`): every level-60 source for a Holy priest who doesn't farm, priced on
114 each run, ranked by gold an hour, a week's plan, and the epic mount (900g) under three cases and 10/20/30 hours a
week. On Dec 12 prices: Mooncloth about 64g a week once a tailor, the weekly In Demand satchel about 20g, leftover
55-60 quests 9g/h, dungeons as the healer 6.6g/h (1.6-18, grade C/D), raids a sink (kit 30g/week), battlegrounds,
crates and Favor no gold; Enchanting adds about 1g a run (a disenchanted green about equals its vendor price). Mid
case at his stated 30 h a week, with 60 counted in XP (PR 80's meter, Dec 23-25): **the mount Jan 17, 2027** (Jan 3
high to Mar 28 low), about 214g a week net of the kit; without Tailoring Jan 23; farming solo as Shadow instead of
dungeons Dec 30. Before PR 80 lands, 60 comes from his level pace (mount Jan 21). His loot log replaces the dungeon
estimate after five level-60 runs (needs the addon update). The coach's "assumed at 60" row (20g/day) now reads the
plan's mid week. `owner.professions` in settings still lists Herbalism (tests read it); the synced professions win.

### Dec 14, night: Enchanting priced step by step, and a command that prices any profession (owner: Enchanting now)
He dropped Herbalism for Enchanting (skill 1, level 46, 24g 75s). `wowgold profession enchanting --to 250`
(`src/wowgold/profpath.py`, `config/professions/`) finds the cheapest path from his synced skill: per skill point the
recipe with the lowest cost per expected point (chance 1 while orange, (grey - s) / (grey - yellow) after), each rod
made once (Wowhead's Forever tooltips: every enchant needs one; timesaver.gg's route leaves three out), trainer trips
counted (two visits a few crafts apart are one trip), crafts sold back at the merchant price, bags and bank taken
off the list. On Dec 14 07:29 UTC prices: Enchanting 1-250 **19g 42s** (12g 22s materials net, 1g 65s recipes, 5g 55s
ranks), about 300 crafts, Sun Rock at 150 and Uldaman at 200. The same command prices Tailoring 1-230 for the main
at **32g 30s net** (72g 71s cash before selling the crafts back), well under the 95g target of the Dec 14 plan, and
finds a Horde vendor for Azure Silk Cloak (Jun'ha, Arathi Highlands; the plan had it Alliance-only). Found: the
addon records a profession window he only looked at (the alt shows 78 Enchanting recipes it does not have); the
tool reads recipes only from a character that has the profession.

### Dec 14, night: the callouts replayed over the history (owner: "as active as it can be useful")
`wowgold replay` (`src/wowgold/replay.py`) replays the Discord callouts hour by hour, seeing only what was known each
hour, and scores each claim strictly; write-up `research/studies/2026-12-14-callout-replay.md`. Nov 28 to Dec 14:
the coach's rules 2 callouts (both right, 7s), the market alerts that went out 0 of 9 scored right (five vendor flips
at a wrong merchant price on Dec 7, spikes that fell within 3 hours), a hindsight ceiling of about 35s a day for sell
timing. Candidate sell windows and buy dips were noise, not shipped. Tuned: held goods by a week's stake, the cheap
kit once a raid week; new: a profession rank to train. Open: whether spike alerts stay on Discord (his call).

### Dec 14: the coach on Discord (owner: "as active as it can be useful ... hourly updates if they were actually valuable")
A daily coach card at 8 am Phoenix and hourly callouts sent once per change, each with one thing to do and what it
is worth (`coach_discord.py`, docs/DISCORD.md "The coach"). On Dec 14's data the card reads 25g, +9g a day this
week, level 46, 60 around Dec 30, Enchanting 1 to 130 at about 3g 85s of materials (affordable), 51 Thick Leather
to sell; the callouts were the level 46 healing ranks (3g 40s), Enchanting 1 to 130, and the Thick Leather.

### Dec 14, night: the level meter counts XP and his hours (owner: 30-40 hours this week, at 46)
The leveling step drew a straight line through his levels, so level 59 counted like level 41 (it said Jan 15 on his
old pace; counted in XP that pace was Feb 4). `src/wowgold/xp.py` has Forever's XP table (Classic's: 4,084,700 to
60), hours left at a bracket prior (40k XP an hour in the 40s, 51k in the 50s) and his own XP an hour from the
addon's XP samples once they sync. `goals.leveling.hours_week: [30, 40]` (his words), `pace_days` 5. The step, Nixxle
and the addon say "about Dec 24 at 35 hours a week", the 30-40 range (Dec 22-25) and his last 5 days' pace (Jan 2)
beside it. Route, dungeons as a healer and the chains to start (Onyxia at 55): his doc "Level 46 to 60: route and
date" and docs/notes/leveling-46-60-2026-12-14.md; facts in research/history/forever.md. He dropped Herbalism for
Enchanting: `owner.professions` is for the professions thread.

### Dec 14, night: reputations and Merchant's Favor (owner: "tool buildout, scope expansion")
`wowgold favor` and a coach section price the trade faction from the data (`src/wowgold/favor.py`,
`config/trade_factions.yaml`); the plan is `research/coach-2026-12-14/reputation-plan.md`. Since Dec 8: crates pay
Favor only; three one-time quests plus 3 writs reach Honored with Durotar Supply; writs and their items trade on the
AH (no profession needed), about 20-30c a point of rep. His bank holds 2 Expert Textiles crates and the leather to
fill four: Honored for about 1.6g cash and about 175 Favor (Wicked Smoothie 90, then Necklace Healing Power 120 at
Enchanting 210). Undercity's Wool/Silk/Mageweave donations: 1,050 rep for 5.4g. Favor comes from the 0.4.0 character sheet.
The Discord coach calls it out once ("Honored with Durotar Supply is cheap") and again when synced Favor buys a recipe.

### Dec 14, evening: sell or hold made live on the coach page (owner: "keep pushing")
`wowgold coach` has a "Sell or hold" section (`src/wowgold/hold_sell.py`, shared with the study script): per good he
gathers, the slope of the last 14 valid days on 114 and on each of the seven houses, listings growth, and a call
(sell each day, sell within the week, hold, no edge). Goods with under 1s a unit a week at stake are named once,
not called. A rise measured across a raid opening on `config/calendar.yaml` reads "sell within the week" (low
confidence), not hold. A callout fires when a good falls 10%+ a week on 5+ houses. On Dec 14: sell leather and
scales each day; sell the raid herbs and Black Lotus within the week.

### Dec 14, afternoon: sell or hold, six more cards, the forecast bands audited (owner: "keep pushing")
**Sell or hold** (`research/studies/2026-12-14-hold-or-sell.md`): leather (Thick, Rugged, the scales) and the level 50+
fish fell 6-22% a week on 114 and on most of the seven houses while listings grew about 30% a week: sell every trip,
never stock (high confidence). Flask herbs doubled into the Dec 9 raids; holding them measures nothing yet: sell
within the week (low confidence, read again about Dec 20). **Six more cards** frozen (`research/predictions/
ROUND5-cards.md`: high herbs in March, leather in April, disenchant output in May, Felcloth in July, Greater Fire
Protection in August, Black Lotus in a year), each its own cluster: fifteen cards, seven votes of the sixteen the
record needs. high-herbs-q1 would BEAT if prices stood at Dec 12 (flagged in the file). **Forecast bands**
(`research/studies/2026-12-14-forecast-calibration.md`, 32,689 scored forecasts): v2's median is unbiased at 1-7
days and beats v1 at +1 and +3 days; its 10-90% band held 73-77% (on target on calm days, 70-75% in the raid week).
Two method flaws fixed: a target in a snapshot gap was scored on the next 24 hours' average (now bridged between the
snapshots on either side), and the forecast-bias finding counted rows, not forecast days (R20261213-1946-01 rests on
three days; today it finds nothing). Proposals only: don't accept that finding; an event band term of about 1.25,
re-measured in the Jan 12 raid week; a legacy shadow beside v2 (pipeline.py, not touched).

### Dec 14, midday: our assumptions and the grader checked before anything is scored (owner: "keep pushing")
**Priors retro** (`research/studies/2026-12-14-priors-retro.md`): replayed from Nov 8-10 and Nov 27, the event and drift
priors tie "no change" at one to two weeks and lose at five; resist_fire, dmf_drop, pre_raid_bis and endgame_crafting
hurt, enchanting_mat, raid_healer and the resist tags helped a little. Finding R20261213-1946-01 ("14-day forecasts
run 9% low", +2.05%/wk) would have been worse than no change at five weeks (the bias was the raid fortnight). **Flaw
fixed:** that finding writes `lifecycle_drift_per_week.default`, which no code read, so accepting it changed nothing;
`Priors.weekly_drift` now adds `default` to every good (0.0 today: no forecast changes until the owner accepts a value).
**Grader red team** (`research/predictions/REDTEAM-2026-12-14.md`): score now waits for data instead of voiding,
reads exactly one freeze line, records `standstill` and `pooled`. Before any card is scored the record's rules
changed (no card's grade did): a 95% interval; cards sharing a good, a house and a base window are one cluster (the
nine first cards are one vote); a BEAT that standing still also earns votes as a TIE (raid-kit-q1, raid-kit-q3 and
flask-q2 would BEAT on Dec 12 prices alone); SKILL SHOWN also needs pooled WIS below `no_change_spread`; score records
when a card's hash line was first committed. New cards take a base of five or more days (predictions README rule 7;
the monthly coach task's prompt still says two days and could not be edited from here: the README overrides it).

### Dec 14, morning: tools for the coach (owner: "a long session to further research and improve our tools")
`wowgold coach` writes one plain page for the long goals (gold and level pace, the epic mount date under three
income cases, the raid kit's cost and share of income, the Mooncloth cooldown's value, open predictions, the next
90 days); it has no schedule or Discord yet. The prediction grader gained a `priors` baseline (what the config
already implies, frozen at freeze), a reference-class spread (`baseline_spread: auto`, too wide while the archive is
short: see the predictions README), play calls scored in gold against his stated habit, and `predict summary
--line`. Four more cards frozen (the spring raid run-up, Flask of Distilled Wisdom in June, the raid kit and the
endgame enchanting materials in September): nine in all. Research update 20261214-0320: 13 findings from the coach
research (calendar markers, 2027 holidays and the third tier, the epic mount at 900g as a note, raid_consumable and
endgame_crafting drifts, a phase_announcement event type); five proposals dropped where our data disagreed.
`research/predictions/hardcore/`: card templates from Normal's launch month, filled by `instantiate.py` once
Hardcore has a date (the Normal-side card must be frozen before launch day).

### Dec 14, early: research for the long-term coach (owner: "push forward with more research")
Five parallel research passes for the turn to a long-term coach (`research/coach-2026-12-14/`, its README lists
them): Forever's dated calendar to Dec 2027 with 15 corrections to calendar.yaml and forever.md (not applied), long
horizon analogs from past fresh servers, month-scale baselines from the archive, the game facts behind the
profession plan, and how to score long-horizon predictions. Built from the last: `research/predictions/` and
`wowgold predict check|freeze|score|summary` (`src/wowgold/predictions.py`, WIS on the log scale against no-change,
score once, no `--force`; 17 tests). Five cards frozen against market days Dec 11-12 on house 114 (Mooncloth in March
and September, the Holy priest raid kit and Runecloth in March, the endgame enchanting materials in February), each
with the decision it changes. Plan facts: the epic mount is 900g at Honored with Undercity (mount included), not
about 1,100g; Mooncloth is learned at Tailoring 230 on Forever, with a 95 h cooldown; Mooncloth fell 25% in the raid
week while its listed supply tripled. Calendar and prior changes wait for a research update the owner decides.

### Dec 13, evening: daily study (scheduled session)
Market day Dec 12 has 20 of 24 hours but only one of its last four, so the rerun on eleven days gained no new pair
at any horizon (research/AGENDA.md, Log). X7's base day Dec 5 gets no week: its fifth held-out day is now Dec 10,
read after market day Dec 17 closes, past this study's last run. Sunday reading of the slow ideas: nothing moved
past its range; B1 now shows a house of another realm moving with his as much as the Alliance house does, so it
measures the market moving together. G1 (his own listings as known answers for the sales count) was read: neither
bar, his expired listings never counted sold (0 of 5), 10 of 14 sales counted in sold_lo. No finding. The private
lab's daily block ran.

### Dec 13, afternoon: weekly market research (scheduled session)
Update `research/updates/20261213-1946.yaml`, 14 findings for the owner. From the news: the Dec 11 alchemy hotfix
(flasks and elixirs need about a third fewer raiding herbs, 30-minute stat elixirs last an hour, the Undermine crate
gives Dark Rune and Death Lotus) and the Dec 10 raid nerfs, each proposed as a calendar marker. Measured: the herbs
the hotfix cuts fell 22% and the changed potions and elixirs 36% within a day (market day Dec 12 vs Dec 10), Death
Lotus 66%; the raid shopping list gets cheaper on its own. The second Darkmoon Faire's drops rose +26%, not the
first's +71%: dmf_drop's prior proposed down from 0.55 to 0.4. LC3's second reading: the endgame share rose on all
seven houses. No Hardcore date; Winter Veil Dec 15 still from the client only. Details in research/history
(forever.md, patterns.md, analogs.yaml, `scripts/dec_events.py`).

### Dec 13: Goblin Ledger refocused on leveling and gold
Riding was bought on Dec 12 (gold history 66g 8s to 1g 12s, level 44), and on Dec 13 the owner asked:
"lets update goblin ledger to focus on the new goal of overall gold making and fast leveling" (DECISIONS.md, Dec 13).
`config/settings.yaml` marks riding40 done on Dec 12, keeps the epic mount tracked but not reserved, and adds
`capital.goals` (60 by Jan 12, pace read over 10 days; the gold week counted from the last goal purchase). The plan's
"Your next 10 minutes", the dashboard, Nixxle's morning brief and the addon now lead with a leveling step and a gold
scoreboard; the riding meter and row show only while a reserve goal is open. Play money's gate (riding) is met, so
the War Chest reopens under the reset's goal 4, and its seven open choices are due. The addon shows the new lines
once the update is installed in game (the synced copy is still 0.3.0).

### Dec 12, evening: daily study (scheduled session)
Market day Dec 11 was full (23 of 24 hours), so the study was rerun on ten days (research/AGENDA.md, Log). The
cross-house gap still closes (29% the same day, 38% a week later), but the week-long cheap-house purchase weakened
again: its third held-out week (Dec 4 to 11) lost 3% after the cut, still 3.5 points better than buying anything.
Its last two weeks (bases Dec 5 and 6) are read in the run of Dec 14. P2 was read once: posting about 2 hours of a
good's sales at a time pays better than 8 hours, and the hour of posting makes no difference; that is one finding
waiting for the owner (R20261212-2154-01). 24-hour against 8-hour listings missed its bar by a hair. From today the
slow-moving ideas (H1 to H6, H8, B1) are read on Sundays, as the reset asked. The private lab's daily block ran.

### Dec 11, evening: two-week retrospective and the reset (owner: "what we've done wrong ... and reset our goals")
The retrospective is the owner's Claude Doc "wowgold: two-week retrospective and proposed reset". Gold Nov 28 to
Dec 11: +55g, from the Dec 5 to 8 stock clear-out (about 28g), questing past 40, and no AH buys for use since Dec 4;
wagers and trades net about +40s. Wrong: holding raid fish, fire resistance and leather for the raid; the writs (Dec 8
hotfix); stale Mooncloth; wrong numbers that reached him (Dec 7 flips); the heartbeat gaps; the addon still 0.3.0;
studies re-read daily with no decision attached. Right: raid consumables and Small Flame Sac rose as called, the
cross-house gap, the afternoon selling window, the posting advice, the negative results on flipping. He adopted the
five goals as written (DECISIONS.md, Dec 11).

### Dec 11, evening: daily study (scheduled session)
Market day Dec 10 was full (21 of 24 hours), the first since Dec 6, so the study was rerun on nine days
(research/AGENDA.md, Log). The cross-house gap still closes (30% the same day, 40% by four days), but the week-long
cheap-house purchase weakened: its second held-out week (Dec 3 to 10, the raids' first days inside it) came out
flat, so that test has two of its five weeks and no verdict. The price tide by hour grew to 7.6%. P2 (listing length
and post size) has its five days; how it is read was written down first, and it is read in the next run, once
market day Dec 11 is archived. The private lab's daily block ran.

### Dec 11, Phoenix: the raids opened (owner: "the market moved in extreme ways. update our plans accordingly")
A reading of house 114 from the unlock (Dec 9, 23:00 UTC) to 16:30 UTC Dec 11, data current to that hour:
`docs/notes/raid-launch-2026-12-11.md` (script `research/studies/raid_launch_reading.py`). Healer elixirs, mana
potions, flasks and flask herbs rose 35-90%; cooldown products fell 20-42%; raid fish, fire resistance and leather
did not lift. The Dec 8 hotfix made Craftsman's Writs one-time quests, so the writ wagers are lost. The plan: sell
Kingsblood, fish and leather as gathered; hold no skins for C1; the raid kit after riding now costs about 35-40g. No
prior or test changed (E1, C1, C2, LC4 keep their dates). STRATEGY.md has an "After the unlock" section.

### Dec 10, evening: daily study (scheduled session)
No new full market day for the third run in a row: Dec 9 closed with 17 of 24 hourly snapshots on every house
(nothing from 3 to 6 am and 10 pm to 2 am Phoenix, the hours the Mac sleeps), so the study was not rerun and the
readings stand as of Dec 7 (research/AGENDA.md, Log). P2 still waits for a fifth full day and X7 for a full Dec 12.
Dec 10 has already lost three hours and can still count if the heartbeat holds through 2 am Phoenix. The private
lab's daily block ran.

### Dec 9, evening: daily study (scheduled session)
No new full market day for the second run in a row: Dec 8 closed with 11 of 24 hourly snapshots on every house, so
the study was not rerun and the readings stand as of Dec 7 (research/AGENDA.md, Log). Dec 9 has already lost three
morning hours and can still count if the heartbeat runs through tomorrow 2 am Phoenix. The gaps fall in the hours
the Mac sleeps: a heartbeat that runs without it (docs/ALWAYS-ON.md, or the PC) is what these tests are waiting on.
The private lab's daily block ran (hashes checked; nothing to score on a short day).

### Dec 8, evening: daily study (scheduled session)
No new full market day: Dec 7 has 15 of 24 hourly snapshots on every house and Dec 8 has already missed 10:00 to
13:59 UTC, both from gaps in the heartbeat. The study was not rerun; P2 now waits for Dec 9 and X7's read moves to
after Dec 12 (research/AGENDA.md, Log). A heartbeat that runs while the Mac sleeps would have saved both days. The
private lab's daily block ran (nothing to score on a short day).

### Dec 8, Phoenix: accuracy audit (owner: accuracy before everything else)
Every market alert sent since Nov 28 was checked against what the house did next (`docs/notes/accuracy-audit-2026-12-07.md`).
Spike alerts were the worst: 34 sent, 2 kept their price three hours on. A spike now counts at half its lowest listing,
an alert is sent only on verified inputs (fresh snapshot, his client's merchant price, a day of history, measured
sales), and each alert shows its evidence and confidence. Open: the sales count includes cancels (S2, P1), deposits
and holdings' floors still use table merchant prices until his client gives them.

### Dec 7, evening Phoenix: wrong merchant prices in the flip alerts (owner: "completely wrong", "30+ gold discrepancies")
Five flip alerts that afternoon on Forever's camping reagents claimed about 53g on a merchant price of 2g 50s (the
client tables and the item API); his client says 50s. A flip now counts only at his own client's price (any other is
a quiet line marked unconfirmed, on every screen), the addon prices every item on the market in the background after
login, and a newer client build no longer brings back a price it never changed. Why and the numbers: DECISIONS.md,
Dec 7. Waiting on him: the addon update.

### Dec 7, evening: daily study (scheduled session)
Market day Dec 6 added to `reagents_and_products.py` (eight full days). H7 holds at every horizon; its purchase a
day later turned up on the newest base day and is back at the line, not tradeable; X7's first held-out week
(Nov 29 to Dec 6) is positive, one of the five it needs (read after Dec 11). B1 stays across zero. **P1 read**
(`research/studies/listing_fates.py`, Dec 2 to 6; the recorder's check matched all five raw pairs): the post first
in line at the lowest goes first on 7 of 7 houses (largely built into the walk), so the posting advice stands; on
house 114 a matched post is passed within the hour about one time in three, 40% of new posts undercut and 20%
match, and pulls at the lowest are about 5% of what leaves there, so sold_lo's cancel doubt is small at the front.
S2's last pair read, verdict unchanged. Nothing clears a bar; no finding. Next: P2 once Dec 7 closes (its five days
are Dec 3 to 7), X7 after Dec 11. The private lab's daily scoring ran.

### Dec 6, evening: daily study (scheduled session)
Market day Dec 5 added to `reagents_and_products.py` (seven full days). H7 holds (held out 7 of 7 at every horizon,
now to a week); its purchase a day later weakened again (49% won, median -1.0%, falling each base day since Nov 28);
the first week-later pair looks strong (63% won, +14%) but is one pair in the fit, so it is stated as test X7 and
read after market day Dec 11. B1 (the Alliance house leading his) is across zero for the first time. **S2 read: the
repost mark does not separate** (four usable raw pairs, Dec 2 to 5; the Dec 1 pair is 2.6 hours apart): listings
counted sold carry the mark less often than certain sales, so `repost_units` stays out of the hourly rows and the
sales count is unchanged; the doubt goes to P1d. P1 has 4 of 5 recorded days. Nothing clears a bar; no finding. The
private lab's daily scoring ran.

### Dec 6, Sunday: weekly research update (scheduled session)
`research/updates/20261206-1950.yaml`, 13 findings for the owner to decide in its issue. Web check (Blizzard's
hotfix page, news sites): nothing for the economy after Dec 4; class tuning on Dec 7 (Shadow Priest damage up), no
Hardcore date, no ban wave. Event study of the Dec 1 consumables hotfix (`research/history/scripts/hotfix_dec1.py`):
no price response on house 114, food sold 19% more against the control from a listing 12% lower; one finding writes
that into the event's notes, no prior. LC3's first Sunday reading is in research/AGENDA.md's Log (3 houses up, 4
down after five days). Every finding applied together passed a full run on the data.

### Dec 6, Phoenix: gaps, round 3 (owner: "keep going", then "push forward and expand or improve as much as possible")
Seven pull requests, one per piece, tested together (full suite, a real-data run and the pages at phone and desk
width on the combined code). Write-up: `docs/notes/gap-audit-2026-12-05.md`, "Round 3".
- **The training dummy counted a win at once and a loss only at its date.** 34 event cards read "closed, 100% hit,
  +64%" with none at its date; the odds check read 156 graded, said 32%, 70% happened. A result now counts on its
  date: swing 93 at their date, 56% hit, +60% (06:20 UTC data); event none yet, its stake weight 2 to 0.5 (tryout).
  The odds check grades one simulation clock at a time: the daily clock's cards said 12% and 51% happened (92 cards);
  the hourly clock's verdict needs 50 cards over 4 weeks, about Christmas. Verdicts and refits need the per-day gaps
  on one side (AGENDA rule 7). A repeat whose target moved more than 25% is a new paper trade. `docs/MODEL.md`.
- **The War Chest's first day, rehearsed** on the day's data, at 39 and at 60 (`tests/war_chest_rehearsal.py`, run in
  CI; `docs/notes/war-chest-rehearsal-2026-12-06.md`). Fixed: a tap re-sized every other card (a posted Bauxite x7
  fell to x0), the game's riding fund counted the chest (14g 47s against the plan's 10g 48s), long shots he holds did
  not count against their quarter, a card on what he holds could take a second stake, a skipped card still counted.
  Seven choices are left to him (below).
- **Sales a day for every good**: 1,104 of 7,514 goods had a measured count; the others used 30% of the listing.
  The daily rows count every good: goods sell 153% of their listing a day (134% to 173%), gear 38%, recipes 36%; the
  count says the next day better than the guess (log error 0.54 against 0.86). `research/studies/2026-12-06-sales-of-every-item.md`.
- **His selling record** read every post row against every sale mail ("26 of 305 posts sold, 9 expired"). Per auction
  since the addon logged posts: 108 auctions, 25 sold, 49 ran out (44 of them one writ), 10g 63s after the cut
  (`src/wowgold/selling.py`, the Bags page).
- **The raid shopping list is in the run** (`config/shopping.yaml`, `src/wowgold/shopping.py`, the Shopping page and a
  Quest Log block): 34g 15s today, about 28g 86s on Jan 11, the forecast's cheapest day; mount first, so nothing on it
  says buy before riding. Each day's call is logged and scored.
- **Hardcore from its first hour**: houses 115, 112 and 118 are looked at every snapshot hour and collected from the
  run that sees 100 auctions; the owner is told once and the calendar's launch hour is proposed as a finding. They
  never enter the cross-house prices, the forecast or the Arena (docs/DATA.md, "The Hardcore watch").
- Two held wagers (Scroll of Intellect III, 8, and Filet of Redgill, 31) were "supplies you can use at your level", so
  the plan never said to sell them: a wager's units are goods now. Two curated lines' notes, written in the tag
  column, made 16 junk tags on the market page; `wowgold config check` names such a line. Item pages show the daily
  rows' sales count (8 goods had it hidden).

### Dec 6, Phoenix: gaps, round 2 (owner: "keep going")
- The research update's event study no longer reads a tag before its peak window closes (`hyjal_raid` peaks Dec 23:
  the Sunday runs would have proposed a prior from one or two days). The forecast scorecard reads per demand tag on
  the dashboard ("By kind of good"); no tag loses to standing still past doubt yet. Why the studies disagree on when
  to sell herbs (the `hyjal_raid` second peak) is written under C2, which now checks it Dec 27 and Jan 3.
  `docs/notes/gap-audit-2026-12-05.md`, "Round 2".

### Dec 5, evening Phoenix: gaps in the analyses and studies (owner: find them and fix them)
- Write-up: `docs/notes/gap-audit-2026-12-05.md`. **A public instrument flaw**: one joke listing (9,999,999,999c,
  the last Dense Sharpening Stone after a sweep) put house 111's market index at x1,000,000 for Dec 1; 23 such
  rows on six houses in a week, none on 114 yet. Fixed in `market_index` (weights from median prices) and the daily
  rollup (hours over 10x the item's median hour left out of the typical prices).
- **Test D1** (`tag_drift.py`): the lifecycle drifts of priors.yaml, never scored, now scored on the API's days in
  every research update, with a bar; first look (6 days, under the bar): low-level mats on plan, `collectible` -44%
  a week against +1%, the raid run-up about 11% a week behind its prior on 7 of 7 houses.
- The riding study's "biggest lever" (auction house buys for use) is now a knob in the riding outlook; H10's and the
  lifecycle scorings' scripts are tested end to end (two faults fixed in H10 before its Dec 16 run).
- Disagreements settled on our own data: low-level herbs did not fall on our houses (the consensus figure does not
  hold); Rugged Leather did fall 13% (C1 scores the hold Jan 12).

### Dec 5, 2:47 pm Phoenix: daily study (H7 Supported; the other houses' price beside every item)
- `reagents_and_products.py` with market day Dec 4 added. **H7 cleared its Supported bar** on five same-day market
  days: 31% of a gap to the other houses closes by evening (29% to 33%), 39% a day later, held out on 7 of 7 houses.
  Not tradeable on its own (buying the cheap house, a day later: 50% won, median -0.3%). Other readings in
  `research/AGENDA.md`; B1 faded to 1.7%, H3 still adds nothing held out.
- **Built**: `crosshouse.py`, the other houses' price and the gap on the market and item pages, and a sentence on
  sell lines 18% under or 22% over. The call it would change (wait a day when cheap, sell when dear) is
  `selling.cross_house`, off: finding `R20261205-2159-01` waits for the owner.
- G1 16 of 20 cases; P1, P2, S2 wait for more days. The private lab's daily scoring ran.
- Next: the Arena family that buys the cheap house (AGENDA, Next tests); the addon could show the gap too.
- **Accepted the same evening** (his decision card): `R20261205-2159-01`, `selling.cross_house: true`. It acts once
  riding is bought.

### Dec 5, ~2-4 am Phoenix: names for Forever goods, UTF-8 for Windows (#39, #40, merged)
- **#39**: 96 goods on the market page (Furbolg Berserker's Boots, Teebu's Blazing Longsword...) still read "item N":
  #36's fix ran only on uploads ingested after it, and his last upload was read before. A new `ledger.NAMES_RULE`
  reads every upload once more for names only when the rule changes, and the pipeline reloads names after the
  ingest. On a copy of the data branch: 96 of 3,000 market rows unnamed before, 1 after.
- **#40**: every text file, gzip text stream and pipe names UTF-8 (426 places); CI runs pytest with
  `PYTHONWARNDEFAULTENCODING=1` and fails on any new one; the lab's trials run without fork; paths the store reports
  use `/`. Not run on Windows from here: the ROADMAP's Windows line says what is left.
- Checked, nothing to change: the live v2 scorecard (+1d skill vs the last price 0.02 to 0.22 on Dec 2-3 origins,
  p10-p90 coverage 0.77-0.82); the weekly backtest is next due Dec 9 by the heartbeat; health clean (7/7 houses).

### Dec 5 Phoenix: the Forever watch (owner: cover what Classic never had and what Forever changed)
- **Audit** (`docs/notes/forever-gap-audit-2026-12-05.md`; two parallel research agents plus the data): the list
  covers 97% of the gold traded a day on Classic goods and 94% on Forever-only goods; the gaps are a tail of about 30
  Forever-only goods (Superior Spellblasting Potion ~77g a day, EZ-Thro explosives, Dimensional Transporter - Mt.
  Hyjal, Waylaid Crates, new foods and scrolls). The scouting report missed them: its gold a day comes from hourly
  tracking only. 219 Forever items (BoE gear and recipes, ~7,300g a day) stayed "item N" because the API's "missing"
  line blocked the addon's names: fixed. Malleable Essence, Fel Crystal, Legionite, Oily Blackmouth were on the list.
- **Built**: `forever_watch.py` findings in every research update (forever_only, first_listing, new_client_items,
  classic_name_shift, test_build); the wago sync notes Forever test builds daily; research/history/forever.md has a
  "Where Forever differs from Classic" section; the RUNBOOK's session procedure reads the news for Forever changes.
- **For the owner**: research update `20261205-0651` (Forever-only goods to add, renamed curated lines, the Dec 1
  hotfix as a calendar event, Elemental Flux, Darkmoon Storage Box, a Bloated Fish note).
- The watch's memory (`state/forever_watch.json`) starts on the data branch with the next research workflow run;
  its first run takes the baseline (no first-listing or new-build findings that run).
- **Next**: the assumptions still resting on Classic that drive advice (alert floor's gold an hour, leveling pace,
  gathering yields and scarce rates, farming loops past 45) are measured by tools that wait for the addon update.

### Dec 5, early morning Phoenix: daily study (agenda, S1, F2 verdicts)
- First daily study since Nov 30. `reagents_and_products.py` on five full market days (Nov 28 to Dec 3 less Dec 1,
  which had 18 hours on house 114). H7 (prices out of line with the other houses come back) holds on four days and
  is one full day from Supported; its purchase a day later weakened to the line (51% won, median +0.3%). B1 faded
  to 2%. Readings in `research/AGENDA.md`.
- **S1: the buyer's order holds** on the Nov 30 pair (1 of 3,673 cheaper listings unchanged, all 1,106 newer ones
  gone): the sales count's walk from Dec 1 stands.
- **F2 and F2b: resetting thin goods does not pay** (five days, 634 thin resets, median -35%; following the market
  down, held out, 417 resets, median -11%). Resets of thin goods stay off the flip board.
- No bar cleared that builds anything; no finding raised. The private lab's daily scoring ran.
- Next: a fifth full day for H7's Supported reading; S2 and P2 wait for five market days from Dec 1 and Dec 3.

### Dec 5 Phoenix: leveling mode and thumbs on market alerts
- Until 60, buy-side ideas stay on the dashboard even after riding opens the War Chest; the brief leaves out wagers;
  a target hit is sent only when selling clears the held-stock floor over cost (Dec 4's Mageweave was a loss).
  `status` in Discord names the floor and the mode. docs/DISCORD.md "Market alerts", docs/DECISIONS.md Dec 5.
- **Thumbs on market alerts** (same day): one message per alert named in its footer; Nixxle puts 👍 👎 🕒 on it and
  logs his taps and reply reasons as labels (`learn/alerts/`); a 👎 mutes the item 3 days, a kind he keeps turning
  down is quieted (1 in 4 still sent as a check). `alerts` command, a `status` line, a dashboard line.
  docs/DISCORD.md "Thumbs on market alerts", docs/DECISIONS.md Dec 5.
- **One floor per town trip** (same day): the auction house trip leads his ten minutes, the brief and `quests` only
  when all it sells clears 50s (5g at 60); every line from 3s up rides along (the plan had dropped all but the six
  biggest: 14 lines, 3g 47s on Dec 5, Silk Cloth to a merchant among them). docs/DECISIONS.md Dec 5.
- Next in this sprint: his own gold an hour once the addon update syncs.

### Dec 4-5 Phoenix: market alerts worth his time (#26, #27, merged)
- **The ask** (Dec 4): alerts like a Skinning Knife spike are noise; a project-wide standard that anything under X
  profit isn't alerted, X set against what questing pays; thumbs up/down on each alert. An analysis by five parallel
  agents (audit of every alert sent, gold-per-hour benchmark, feedback loop, level-first strategy, where a floor
  plugs in) is the owner's Claude Doc "Making market alerts worth acting on". Of 58 alerts Nov 20 - Dec 4, one was
  worth more than 1g (a 2.5g Runecloth flip): the worth was miscounted (tools and supplies as stock, spikes priced at
  listings nobody bought, supply moves with no gold, three bypasses).
- **Decided by the owner**: alert floor 1g, 10g at 60 (`alerts.floor_gold`); selling stock he holds into a spike 50s
  (`alerts.floor_held_gold`; 5g at 60 is the session's reading, half the floor). docs/DECISIONS.md, Dec 4 and 5.
- **#26**: honest worth (spike units capped by sales at the spike price; supply moves worth 0; supplies/tools and
  posted items not "held"; no bypasses) and the floor. **#27**: soulbound goods are not his to sell (Sage's Stave,
  worn, made a spike alert): the addon now counts soulbound units (`bags.bound`, `bank.bound`, client `isBound`);
  `ledger.holdings(sellable=True)` drops those, bind-on-pickup and quest items; bind-on-equip gear the addon hasn't
  read binding for is kept off alerts. Goods bought to resell (Craftsman's Writs) are not supplies: the owner called
  the Writ alert "a great alert".
- **For the owner**: update the addon in game (binding, and the income log of #16, which his installed copy lacks).
- **Next (proposed, not started)**: leveling mode (Discord nearly silent until 60), thumbs up/down per alert
  (suppress-only score; floors move only by research finding), the floor applied to a town trip, not each item.
- Merged branches go with the `prune-branches` workflow (Dec 5).

### Dec 3, ~7 pm Phoenix: open work merged, the repositories tidied
- Merged: #23 (ruff B023 in the GPU bootstrap: main's CI was red after a direct commit to main), then #22 (the sync
  on Windows) and #24 (wager-odds replays on Windows; the hourly clock re-checked to Dec 2), each green on the main
  it merged into. No other pull request was open in either repository. Main's CI is green.
- `sim_clock: hourly` / `hourly_noise: fitted` were already on in `config/settings.yaml` (switched Dec 2 under the
  owner's "use your best judgement", #19); #24's text calls it still his decision. Nothing changed here: the undo
  is beside each line.
- **The workflow is written down** (docs/DEVELOPING.md, CLAUDE.md "How to work"): a branch and a draft pull request
  for every change, squash-merged when CI is green, the branch deleted after. A session on the PC once committed
  straight to main and turned CI red; `.githooks/pre-push` (on with `git config core.hooksPath .githooks`) now
  refuses pushes to main/data and runs ruff first. Mac, Windows and WSL working copies are in the same page.
- CI on pushes to main now also runs for `windows/`, `friends/`, `research/**/*.py` and `.githooks/` changes (their
  tests already ran on pull requests).
- **For the owner** (a Claude session cannot change these: GitHub settings and ref deletions are refused to it):
  Settings > General > "Automatically delete head branches" on; the rulesets in docs/DEVELOPING.md (main: no
  deletion, no force push; data: no deletion); delete the merged branches `claude/project-thread-edixrh`, `-n1n66u`,
  `-tiz6xe`, `-ttmajs`, `-upp4ud`, `-yxzumx`, `compute/lint-fix`, `compute/spawn-wager-odds`, `windows-sync`,
  `research/lifecycle-tests` and `weekly-squash` (each merged through its pull request; `weekly-squash` was
  approved and applied Nov 28), and in wowgold-lab `claude/project-thread-n1n66u`, `-tiz6xe`, `-upp4ud`, `-yxzumx`.
  The tags `archive-2026-11` / `raw-2026-11` are still the old history (above).

### Dec 3, ~noon Phoenix: the sync on Windows (pull request, not merged)
- He now also plays on a Windows desktop (WoW Forever in `C:\Program Files (x86)\World of Warcraft\_forever_`).
  `windows/wowgold-sync.ps1` + `windows/install-sync.ps1` port the Mac sync to a scheduled task: uploads, the
  analysis dispatch, Auctionator, the data file (same inert check), the weekly backup copy. The ticks stay with
  `windows/wowgold-heartbeat.ps1`. Tested by `tests/test_windows_sync.py` under pwsh, and on his PC under Windows
  PowerShell 5.1 (`WOWGOLD_PWSH=powershell.exe`).
- Installed on his PC from the branch. Uploads wait for his token (`-SetToken`, Contents: Read and write).
- **Installing from a Claude desktop session on Windows**: the app is a packaged (MSIX) app, so what its shell
  writes under `%LOCALAPPDATA%` lands in `Packages\Claude_*\LocalCache\Local\` and the scheduled task (outside the
  package) can't see it: the task "runs" with result 0 and does nothing. Run the installer through a one-off
  scheduled task instead (or have him run it). Run by the owner from his own PowerShell, nothing of this applies.
- The `conhost --headless` launcher runs the script under Task Scheduler on a real PC (Windows 11 build 26300).
  Whether a window flashes is still to be watched by him.
- Open: the full suite on Windows has about 19 failures that are Windows-only (`fork`, `\` paths, cp1252 reads);
  CI on Linux is the reference.

