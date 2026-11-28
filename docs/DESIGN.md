# Dashboard design

**Brief:** a goblin's ledger for one player, read mostly on a phone between farming sessions. Primary job: "what do
I do in the next ten minutes?" Secondary: "is the edge working?"

**Tokens** (dark is default; light follows the OS):
| role | dark | light |
|---|---|---|
| page | `#121726` night indigo | `#eef1f6` |
| surface / raised | `#1a2033` / `#232b42` | `#ffffff` / `#f5f7fb` |
| ink / secondary | `#ece5d3` parchment / `#a9a390` | `#1b2033` / `#555b70` |
| coin gold / silver / copper | `#e0b443` / `#c3cad6` / `#cf8a55` | `#a77a0e` / `#6c7482` / `#9a5a2c` |
| series 1 / 2 (charts) | `#338ced` / `#e76624` | `#257de0` / `#f47230` |
| status good / warning / serious / critical | `#0aac23` / `#fbb315` / `#f18a59` / `#dc3c3d` | same |

**Type:** Atkinson Hyperlegible (400/700) everywhere, chosen for legibility outdoors; scale 1.25 from 16px;
tabular figures only in table columns.

**The one bold element:** money. Amounts are written like the game (12g 34s 56c) with coin-colored unit letters.

**Charts** (dataviz method): 2px lines, forecast as a dashed continuation of the market line with a 12% band,
recessive hairline grid, direct end labels, crosshair tooltip with keyboard support (←/→), a table view under each
chart. Series colors validated with the dataviz validator in both modes against these surfaces (light orange is below
3:1, relieved by direct labels and the table view). One y-axis per chart: supply and sales are separate charts.

**Layout:** sticky pill tabs; Today leads with a one-sentence instruction ("Sell 3, buy 2. About 8 minutes."), the
purse (gold, play money, mount-fund meter), alerts full-width, then the checklist (left) and what's coming (right).
Checklist ticks are stored per day in the browser only.

**Avoided on purpose:** cream + serif + terracotta, ALL-CAPS eyebrows, middle-dot meta strings, card grids for
everything (bets are cards because each is a self-contained decision; tables elsewhere).
