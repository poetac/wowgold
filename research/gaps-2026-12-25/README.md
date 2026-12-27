# Gap-closing pass: gold and professions (Dec 25-26, 2026)

Why: the owner had been given facts that were Classic's, not Forever's (a recipe "sold by a vendor" that is a rare
drop; trainers who do not teach what we said), and asked for every guess to be replaced by a checked fact or
labelled as unknown. Seven readers each took one area, wrote what we held, what is true, its grade and its source.
These are their write-ups as handed in, with scratch paths and private details removed. What was applied to the
repository on Dec 26 is listed at the end; the write-ups themselves are not edited after the fact, so where one
says "nothing in the repo was edited" or "proposed", read it as the state on Dec 25.

## The grading rule (on every row)
- **measured**: computed from his own records or our collected auction data; the file, the dates and n are given.
- **sourced**: read from a Forever primary source: a Wowhead Forever tooltip or page (item, spell, npc or quest id
  given), a Blizzard post, or the Forever client's UI source. Drop and disenchant figures are count/outof.
- **guide, unchecked**: a guide, video, blog or comment that no primary source confirmed.
- **unknown**: says what would settle it, where possible a check he can do in the game in under a minute.
An estimate is never written as a fact.

## How the pages were read
The container cannot reach Wowhead, so pages were read through the built-in browser on the owner's computer, each
reader in its own tab: tooltips from `nether.wowhead.com/forever/tooltip/item|spell/<id>` (dozens a call), and the
`Listview` data blocks of `www.wowhead.com/forever/item=<id>`, `spell=<id>`, `npc=<id>`, `quest=<id>` for who sells,
drops, teaches or disenchants into what (`sold-by`, `dropped-by`, `reward-from-q`, `taught-by-npc`, `disenchanting`,
with `count` and `outof`). Wowhead answered with a "Human Verification" page several times while seven readers
shared one browser; nobody answered it, so some pages stayed unread, and each write-up lists them. NPC `sells`
lists are filled by script and could not be read: vendors come from each item's own `sold-by` list. Our own numbers
come from a copy of the data branch (house 114 hourly and daily rows, his synced addon data). Raw readings and the
scripts (`raw-<name>/` in the text) stayed in the pass's scratch folder and are not in the repository; the two
`*-sources.json` files are the machine-readable part that was kept.

## Files
| file | covers |
|---|---|
| `tailoring.md` | every row of `config/professions/tailoring.yaml` at skill 200+ or with source `unknown` (184 recipes): pattern sources, vendors, reputation and quest requirements, trainers; Earthenweave disenchant counts; 231-300 repriced |
| `tailoring-sources.json` | the same, one object a recipe, with the Wowhead ids and counts |
| `enchanting.md` | all 113 rows of `config/professions/enchanting.yaml` against Wowhead Forever's spell list; disenchant tables by item level; enchant id 8489; 225-300 repriced; the healing enchants from 250 |
| `enchanting-sources.json` | the readings behind it |
| `glas.md` | the facts under the mage's plan: rank gates, transmutes and their margins, trainers, buy lists repriced, the Dec 22 mage tuning |
| `legacy.md` | the 65 Legacy challenges and the perks, his own points (7 earned, Well Rested 5 and Talented 2 spent), and the gold and profession rows of `docs/FOREVER-SYSTEMS.md` |
| `farms.md` | gold an hour at 60 from checked parts: Blizzard's reset and vendor-price lines, what his own runs and questing paid, three solo farms built from boss tooltips |
| `goldplan.md` | every number of the gold plan re-derived: Mooncloth, goods, the raid kit, his gold in and out, income at 60, auction mechanics, the posting-hour rule |
| `gear.md` | whether gear listings are collected (they are), random suffixes, `wowgold gear-search`, and two worked shortlists |

## What was applied on Dec 26 (one pull request)
- `config/professions/tailoring.yaml` and `enchanting.yaml`: the row edits. Two new source kinds, `quest` and
  `reputation` (with `requires`), which the planner leaves out unless `--sources` names them or he knows the recipe.
  Differences from the write-ups: Josef Gregorian reads `teaches_to: 199` (the write-up's 200 under the old `<` rule
  is the same boundary under the `<=` rule the Enchanting write-up asked for), with `ranks_to` so the coach still
  sends an Expert to him; Enchant Bracer - Agility and Greater Mystic Wand were left out of the Enchanting file
  (a same-named row in Blizzard's table fails the reagent test); the three standing-gated Enchanting formulas are
  `reputation` rows.
- The disenchant table: Earthenweave Cuffs added, Runecloth Belt refreshed. `wowgold profession tailoring --from 231
  --to 300 --disenchant` then reads 181g 35s at Dec 25 23:15 UTC (the write-up's scratch run read 180g 60s before
  the Belt row was refreshed).
- `config/income60.yaml`, `trade_factions.yaml`, `gathering.yaml`, `universe.yaml`, `docs/FOREVER-SYSTEMS.md`,
  `docs/DATA.md`, the gold study and the post-hours study: wording, grades and the numbers the write-ups give.
- `src/wowgold/gearsearch.py` (`wowgold gear-search`), and the Auctionator backfill no longer counts a suffix
  piece's units twice.
- Not applied, waiting for the owner's word: the addon's disenchant rows, the class-training lines of his gold
  goals, the deposit-rate comments in settings, and keeping per-suffix Auctionator rows. The analysis files outside
  the repository that `glas.md` and `legacy.md` name were not touched.
