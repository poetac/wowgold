# Forever patch check, Dec 30, 2026: what changed since Dec 18, and what is coming

Thread "Check recent and upcoming patch changes" (owner, Dec 30). Forever sources only. Grades: **Blizzard** (the
official forums, read Dec 30), **client** (the game's own data tables from wago.tools, compared build against build),
**PTR** (the 1.60.2 test build), **fan site** (unchecked).

**Bottom line: nothing here changes his gear, leveling, gold or raid plan.** One item can change what to buy: the
January podcast on raid consumables.

## Live
- **Blizzard**: the hotfix thread still ends at Dec 18 (29 of 29 posts). Since then: the team letter of Dec 19 (they
  intend the size and frequency of the past month's changes not to be the norm) and Mage tuning on Dec 22. No priest,
  Tailoring, Enchanting, auction house or raid post.
- **Client**: the newest live build is still 1.60.1.71619 (Dec 22). Between 71427 (Dec 14) and 71619 the only priest
  spell changes are the known Dec 11 and Dec 15 ones (plus reworded Touch of the Grave text, same numbers).

## The Dec 21-23 changes fan sites reported, now checked (client)
| Change | Result | For him |
|---|---|---|
| Drinks restore more | **His drinks did not change.** Morning Glory Dew's and Moonberry Juice's spells are the same in the Dec 14 and Dec 22 builds; Wowhead's tooltips read Sage's Tea 3,525, Dew 3,525, Moonberry 2,394. The +25% in the Dec 22 build is on Essence Mango, the battleground rations, Lily Root and Blessed Sunfruit. Alterac water and biscuits: a fan site says +25%, the client table and Wowhead's tooltip (5,302) do not show it | none; the Dec 27 note's amounts stand, its "since Dec 22" was wrong |
| Dreamless Sleep heals more | Confirmed: 1,500 (Greater 2,624) | not a raid consumable for him |
| Some procs no longer gain from spell power | Confirmed (coefficient 0): Shadow Oil, Frost Oil, Dragonbreath Chili, Venomhide Poison, Arcane Infused Gem, Blade of Shahram, Bloodfang, Zulian Slicer, Sceptre of Smiting | none of these are in his kit or healing set |
| Arcanum of Rapidity gives spell haste | Wowhead's tooltip says 1% haste (already in `config/calendar.yaml`); not in this table comparison | none until he picks a head or leg enchant |
| PvP "Premier" rank sets raised to item level 68-70, Watcher signets to 70 | In the Dec 22 build | already counted in `research/priest/three-sets.md` for the Silken epics |

## Test realm only: 1.60.2, no date (PTR build 71567, Dec 19)
- Compared with live 71619: **no priest spell change, no Tailoring or Enchanting recipe change** except two camp
  objects (Wisplight Lantern and Shroud of Stars, 12 to 8 of one material), and no cooldown change (Mooncloth).
  ForeverDB's "Mighty Spell Power and Runecloth Bag recipes change" is **not** borne out against the live build.
- New items: a 40-slot reagent bag (source unknown), Golden Rooster, Golden Sea Turtle and Purple Skeletal Horse
  mounts, profession certification titles.

## Announced, not yet specified (Blizzard)
- **January: a podcast on raid consumables**, with "targeted adjustments to the availability of consumables and
  materials" under discussion (Dec 16 raid post). No date, no content. Advice: buy the raid potions and materials he
  will use soon, and hold bulk buys until it airs. His call (gold).
- **January: more class changes expected** (Dec 21 Mage post). Nothing named for priests.
- Hardcore opens Feb 4. Next content update: spring 2027.

## Unconfirmed
- Five item level 72 raid epics in the client with no known boss (maxdps). A new outdoor level 60 zone and a
  pirate raid (developer interview and footage, via vi.ki). Nothing to plan around.

## Events close by (not patches)
Feast of Winter Veil ends Jan 2, 06:00 server time (sell holiday pets by Jan 1: `2026-12-27-forever-catchup.md`).

## How to repeat the client comparison
`https://wago.tools/api/builds` (product `wowf` is live, `wow_classic_beta` 1.60.2.x the PTR), then
`https://wago.tools/db2/<Table>/csv?build=<version>` for SpellName, SpellEffect, Spell, SpellClassOptions (priest is
SpellClassSet 6), SpellReagents, SpellCooldowns, ItemSparse, ItemEffect, ItemXItemEffect; compare rows by ID. A build
export does not carry server-side hotfixes.

## Sources
us.forums.blizzard.com topics 2403040, 2452302, 2453136, 2455660, 2457893; wago.tools; nether.wowhead.com/forever
tooltips; foreverdb.net PTR 1.60.2 datamine; foreverchanges.pro, maxdps.com and wowforever.vi.ki patch notes.
