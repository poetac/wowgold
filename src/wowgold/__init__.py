"""wowgold (shown to the owner as Goblin Ledger): auction house intelligence for World of Warcraft: Forever.

Layout (see docs/ARCHITECTURE.md):
  blizzard   Forever web API client (OAuth, rulesets, auctions, commodities, items, recipes)
  snapshot   raw auctions -> per-item order-book stats, and sales estimates from consecutive snapshots
  store      the `data` branch: hourly/daily price history, state, static metadata, sync uploads
  collect    one collection run (fetch, aggregate, persist)
  hardcore   the Hardcore watch: notices the hour the Hardcore houses open, collects them from then, analyses none
  fates     each hour's listing fates (taken, partial, pulled, lapsed, passed, stood, born), counts only
  own_hours  the owner's own listings (his logged auction ids) hour by hour, for the sales count's test G1
  gearwatch  the gear players look for (config/gear_watch.csv) by the hour, each random suffix apart
             (`wowgold gear-watch`; the only reader of an auction's bonus_lists)
  universe   curated + automatic item universe with demand/supply tags
  calendar   content and recurring events
  analytics  history loading, market index, bands, volatility
  forecast   event-driven forecasts from priors, calibration log
  forecast_scorecard  does the forecast beat no change / a weekday baseline, per kind of good and horizon; the fallback
  anomalies  crashes, spikes and supply shocks with suggested actions
  crosshouse the other houses' price and the gap beside every item (research H7); the sell switch is the owner's
  betting    best bets, wild bets, paper trading (the training dummy)
  wagers     wager cards: simulated chance / upside / bad week / expected gold, trust, War Chest stakes
  crafting   recipe graph, craft-vs-buy margins, cooldown value
  profpath   `wowgold profession NAME`: the cheapest leveling path priced from the latest snapshots (rods, trips)
  gearsearch `wowgold gear-search`: gear and weapons listed, by slot, type and level, from the daily all-items
             file and his Auctionator scans (the pieces the tracked list does not follow)
  training   what class training costs to 60, from the trainer's window the addon read (`wowgold training`)
  luaparse   SavedVariables (Lua table) parser
  ledger     addon sync ingestion, inventory, transactions, portfolio
  legacy     `wowgold legacy`: Legacy points, the challenges and the Explorer sweep, read from the addon sync
  questlog   `wowgold quests`: his active quest log, quests done, where he is, hearthstone, guide step, talents
             of both groups, Legacy perks, sheet stats, lockouts (addon 0.11.0), cleaned for the inventory
  selling    his own selling record: every auction the addon logged and how it ended (the Bags page)
  plan       the 10-minute daily plan
  shopping   shopping lists (config/shopping.yaml): cost today, the forecast's cheapest day before the need-by
             date, wait or buy (riding first), and the score of every wait call (learn/shopping)
  research   market research updates: findings -> accept/ignore -> config patches
  forever_watch  research findings for what Classic never had or Forever changed: Forever-only goods, first
             listings, new client builds' items, renamed Classic items, test builds
  patch_watch  Blizzard's hotfix thread and blue tracker against the facts the plans rest on
             (config/patch_watch.yaml): a Discord callout per post that names one, open hits for the daily session
  alerts     Discord delivery with de-duplication
  alert_feedback  the owner's 👍/👎/🕒 on market alerts: labels, the suppress-only gate, the sent-alert log
  metadata   item data from Blizzard and offline sets, the merchant floor (trusted vendor prices, weekly refresh)
  lab        the Gurubashi Arena: simulated challengers, murlocs, seasons (docs/LAB.md)
  inbox      the owner's decisions from Discord and the addon, applied in one place
  discord_bot  Nixxle: two-way Discord (commands, ✅/❌ cards) by REST polling
  ask        Ask Nixxle: the owner's questions answered by Claude with read-only dashboard lookups (off by default)
  site       dashboard data and the addon data file (an inert JSON string the addon decodes)
  wago       Forever's own client tables per build (wago.tools): names, vendor prices, price-change history
  probe      read-only checks of what the Blizzard API offers for Forever (a manual workflow)
  event_study  an event's tags on the seven Normal houses against a narrow control: binned paths, the prior's
             profile fitted per house, intervals widened for the houses' correlation, shrinkage toward the prior
             (the Dec 9 study's method; research.find_event_studies runs it on every calendar event)
  costpush   the recipe graph both ways, the reagent -> crafted-item lead-lag study and the Reagent watch
  calibrate  the wager model's fitted parameters and calibration maps (config/model.yaml), the untested flag,
             the refit finding; calibrate_fit replays the history causally to fit them (docs/MODEL.md)
  research_stats  day-level ranges, days needed and anytime-valid readings for research/studies (AGENDA rule 7)
  predictions  long-horizon prediction cards: check, freeze, score once with WIS, the record (research/predictions)
"""

__version__ = "0.1.0"
