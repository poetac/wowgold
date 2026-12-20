# Dashboard design

**Brief:** a goblin's ledger for one player, read mostly on a phone between farming sessions. Primary job: "what do
I do in the next ten minutes?" Secondary: "is the edge working?"

**Tokens** (dark is default; light follows the OS):
| role | dark | light |
|---|---|---|
| page | `#121726` night indigo | `#eef1f6` |
| surface / raised | `#1a2033` / `#232b42` | `#ffffff` / `#f5f7fb` |
| ink / secondary | `#ece5d3` parchment / `#a9a390` | `#1b2033` / `#555b70` |
| coin gold / silver / copper | `#e0b443` / `#c3cad6` / `#cf8a55` | `#8a6408` / `#5f6774` / `#9a5a2c` (all ≥ 4.5:1 on white) |
| series 1 / 2 (charts) | `#338ced` / `#e76624` | `#257de0` / `#f47230` |
| status good / warning / serious / critical | `#0aac23` / `#fbb315` / `#f18a59` / `#dc3c3d` | same |

**Type:** Atkinson Hyperlegible (400/700) everywhere, chosen for legibility outdoors; scale 1.25 from 16px; small text
never under 14px; tabular figures only in table columns.

**The one bold element:** money. Amounts are written like the game (12g 34s 56c) with coin-colored unit letters, on
every surface (dashboard, Nixxle, the addon). Zero is a dash, never a signed "+0c" (a "+0c bad week" reads as a gain).

**Charts** (dataviz method): 2px lines, forecast as a dashed continuation of the market line with a 12% band,
recessive hairline grid, direct end labels, crosshair tooltip with keyboard support (←/→), a table view under each
chart. Series colors validated with the dataviz validator in both modes against these surfaces (light orange is below
3:1, relieved by direct labels and the table view). One y-axis per chart: supply and sales are separate charts.

**The Coach tab** (`#coach`, the landing page since Dec 14; `coach_site.py` writes `data/coach.json` each run from
the same build as `wowgold coach` and the Discord coach): a to-do list first (trainer ranks at his level, the next
Enchanting stage against his gold, goods he holds whose call is to sell, the coach's own conditions), each with a
tick box for today on this phone; then the page's calls; then the sections that are things to do (healing gear,
trade factions, sell or hold); then "Goals and dates" (tiles: gold, level and the date of 60, the epic mount, the
Tailoring switch, the first raid week) and the Goals section; then everything else folded under "More from the
coach". The sections are the coach markdown cut at its `## ` headings and drawn by a small renderer (bullets with
indented notes, tables that stack on a phone, bold, code; all text, never HTML). A heading `SECTION_ORDER` does not
know lands folded at the end, so a section added to `coach.render` shows up without a site change. Chips under the
title jump to a section (`#coach/<id>`, which also unfolds it).

**Layout:** the Quest Log leads with **your next 10 minutes** (`plan.next10`): at most three numbered steps that fit
ten minutes at the keyboard (one auction house batch, one farming loop with a place, and the goal step), ranked by
gold per minute of his time. Since Dec 13 (riding bought Dec 12) the goal step is the leveling step (level against
60, levels a day over 10 days, the date at that pace, what Jan 12 needs, on track or not) beside the gold scoreboard
(gold now, gold made this week from the last goal purchase, gold a day); riding progress with a meter shows only while
a reserve goal is open. The same steps lead Nixxle's `today`, the morning brief and
the addon's first lines. Then the War Chest line (open since riding was bought), alerts worth 50s or more
to him as cards (the rest collapse into one quiet line), and the lists behind the steps: Sell (one batch line, his own
supplies kept and shown apart), Farm today (loops, fishing on a walk, training prompts), merchant flips and bargains,
optional wagers, Hold, cooldowns; what's coming on the right.

**The riding outlook** (`riding.py`, `plan.next10.riding.outlook`; shown only while a reserve goal is open, so not
since riding was bought on Dec 12): riding at 40 opens when two gates are both open,
the gold (the riding fund, never the War Chest money set aside) and the level. A seeded Monte Carlo draws his daily
income from his own synced gold days (gaps spread over their days, one-off sales and purchases clipped to the usual,
shrunk toward a stated 40s-a-day guess until a week is synced) and his levelling pace from his synced levels (a stated
4 days a level until the history sees a level-up), and takes the later gate. The riding step says it in one line,
after the straight-line pace: "Riding: about Jan 9 (Dec 30 to Jan 24); gold is the gate (80%), level 40 by about
Dec 10." (P50 date, P10 to P90, the gate that is later in most draws). The outlook also carries how many days the
middle date moves for 50s more a day, for selling what he holds now (the plan's sell total) and for levelling 25%
faster. It only measures and shows: no step is ordered by it. The assumptions are `capital.riding_forecast` in
settings; the addon gets `e10`/`e50`/`e90`/`lv` (days) beside the riding record's old keys.

**Shopping lists** (`shopping.py`, `config/shopping.yaml`): on the Quest Log, after the alerts, one short block per
open list: the call in one sentence ("Riding comes first: buy nothing from this list yet."), the cost today, the
cheap days, the cost then and what waiting saves, the need-by day, the groups in one muted line, how the wait calls
did, and the lines behind a fold. The Shopping page (top bar, and More on a phone) has the full table: each line's
price now, its cheapest day with the price then and its likely range, and the call; the totals per group and for the
whole kit; the kit week by week. A forecast is shown to the silver ("about 9s"); today's prices keep their copper.
Bought to use, never a wager: no stake, no card, no tick box.

**Phone first:** a bottom bar (Coach, Today, Bags, More; Wagers moved into More on Dec 14) under 640px instead of the scrolling tab row; short tables
stack into two-line cards (each cell keeps its column label, empty cells disappear); tap targets at least 44px; an
amber bar on every page when prices are over 3 hours old ("the hourly collector has fallen behind"; until Dec 19: "they update while your Mac is awake", true before the watch of Dec 14). Checklist ticks
are labeled as a checklist on this phone only: decisions are made in Discord or the addon.

**Offline and on the home screen:** the dashboard installs to the phone's home screen as "Goblin Ledger" (manifest,
coin icons, theme color = the page token) and stays readable on a walk with no signal. A service worker (`site/sw.js`)
keeps the shell (page, style, script, icons, fonts) cache first, in a cache named after a hash of the shell files that
`site.copy_static` writes in at deploy, so a new shell replaces the old cache and a data-only run does not. Data files
are network first: online he always sees the newest; with no signal (or no answer in 6 seconds) the last good copy is
shown under a blue bar, "Offline: showing what was saved at 6:20 pm" (blue says no signal; amber says old prices), and
the page reads everything fresh by itself when the signal returns. Error answers are never stored. Switches: `?sw=off`
in the address unregisters the worker and clears its store on that phone (remembered, `?sw=on` undoes it);
`SW_ENABLED` in `site/app.js` turns registration off for everyone. Default on.

**Words:** one glossary on every surface: Goblin Ledger, Nixxle, War Chest (play money), training dummy (paper
record), steadiness, Long shots, Alerts. A themed word gets its plain meaning on first use. Assumption changes are
written as sentences, never config paths.

**Avoided on purpose:** cream + serif + terracotta, ALL-CAPS eyebrows, middle-dot meta strings, card grids for
everything (bets are cards because each is a self-contained decision; tables elsewhere).
