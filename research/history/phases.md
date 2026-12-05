# Phase changes: what Forever's next updates are likely to move (Dec 5, 2026)

Written by a Claude session on Dec 5, 2026, four days before the first raids, for the owner's ask "come up with
other relevant studies to run now that will help us in the future". The owner's reading copy is the Claude Doc
"WoW Forever: preparing for the next content phases". Nothing here changes a prior or the calendar: those changes
go through a research update the owner decides. The tests it leads to are C1-C3 in `research/AGENDA.md`.

## Forever's roadmap after Dec 9: what is confirmed and what is hinted
Searched Dec 5, 2026. Labels: confirmed (Blizzard), reported (a site quoting Blizzard), datamined, speculation.
- Confirmed, Dec 3: the raids open Dec 9 at 3 pm PST (23:00 UTC); all raids of a region reset together, NA on
  Tuesday 7:00 am PST; Onyxia: "build fire resistance", no number
  (https://worldofwarcraft.blizzard.com/en-us/news/24320506). `calendar.yaml` has the unlock at 15:00 UTC (a guess);
  the thread that tracks the raids was told.
- Datamined, Dec 1: crafted Tier 1, 72 pieces at item level 61 (Leatherworking 36, Blacksmithing 20, Tailoring 16)
  and 28 other crafts at 65, all needing Malleable Essence of Nature from disenchanting Hyjal Summit or Barrow Deeps
  gear (3 per tier piece, Icy Veins); the other materials and where the recipes come from are not published
  (https://www.icy-veins.com/wow-forever/news/wow-forever-crafted-tier-sets-datamined-recipes-costs-and-set-bonuses/;
  https://www.wowhead.com/forever/news/itemization-of-crafted-tier-sets-revealed-in-wow-forevers-first-raid-tier-383946).
  Whether the essence trades is unknown. `universe.yaml` already tags Rugged Hide's cooldown product, Runecloth,
  Bolt of Runecloth, Mooncloth, Arcanite and Heavy Thorium Bar `crafted_tier_mat`.
- Reported (Wowhead on Blizzard's teaser, about Dec 1; datamined by bald.gg Dec 2-4): Barrow Deeps' last bosses sit
  behind a door that needs the Broach of the Wardens (fragments from the first five bosses, Watchers reputation);
  the fragments, the Broach and the reputation rewards are bind on pickup. Nothing to trade.
  (https://www.wowhead.com/forever/news/no-onyxia-changes-and-possible-rep-locked-bosses-blizzard-releases-raid-teaser-384036;
  https://bald.gg/wow-forever/blog/wow-forever-the-watchers-reputation)
- Hotfix Dec 1 (Blizzard's living hotfix article): potions, food and bandages heal 25% more, drinks restore 25% more;
  Pincer Bites and Skywall Souffle use Mild Spices instead of Simple Flour; the SAF-T recipes use Linen Cloth.
  Dec 3 and Dec 4: no economy lines (Hunter damage lowered Dec 4).
- Reported, undated: every raid tier has at least one 10- and one 20-player raid (Tim Jones;
  https://www.icy-veins.com/wow-forever/news/blizzard-will-release-at-least-two-raids-every-tier-in-wow-forever/).
- Reported, Oct 22: Molten Core will get new mechanics (Aggrend). That it is summer's "revamped iconic raid" is
  speculation (https://www.wowhead.com/forever/news/blizzard-confirms-molten-core-will-have-new-mechanics-in-wow-forever-383543).
- Reported, Nov 30: a test realm (PTR) replaced the beta in the launcher; its servers are not up yet
  (https://www.wowhead.com/forever/news/wow-forever-ptr-added-to-battle-net-launcher-384019). The spring update is
  likely to be datamined there first: test C3.
- Nothing new: no names for the spring raids or dungeons, no Hardcore date, no PvP season date, no Black Market
  or cooldown changes, no ban wave (searched Dec 5; timesaver.gg's roadmap page, checked Dec 4, agrees).

## The run-up on Horde Normal, Nov 24-27 against Dec 1-4
Lowest listing, median per window, days with 6 hours or more collected (`scripts/phase_watch.py`). One house, one
week; no control group or range here (C2 has them).

| Good | Nov 24-27 | Dec 1-4 | Change |
|---|---|---|---|
| Fire Protection Potion | 6.5s | 24.1s | +271% |
| Dreamfoil | 18.0s | 34.8s | +93% |
| Elemental Fire | 30.6s | 55.1s | +80% |
| Flask of Distilled Wisdom | 15.44g | 27.00g | +75% |
| Black Lotus | 7.70g | 12.36g | +61% |
| Elemental Earth | 24.1s | 37.0s | +54% |
| Major Mana Potion | 88.5s | 1.24g | +40% |
| Purple Lotus | 5.7s | 8.0s | +39% |
| Golden Sansam | 11.3s | 15.4s | +37% |
| Gromsblood | 31.1s | 39.5s | +27% |
| Arcane Crystal | 14.32g | 15.64g | +9% |
| Mooncloth | 59.17g | 62.00g | +5% |
| Rugged Leather | 19.0s | 18.1s | -5% |
| Cured Rugged Hide | 22.70g | 21.00g | -7% |
| Thick Leather | 7.0s | 6.1s | -12% |
| Runecloth | 5.9s | 4.9s | -16% |
| Thorium Bar | 24.2s | 20.0s | -18% |
| Righteous Orb | 10.44g | 8.31g | -20% |
| Illusion Dust | 26.4s | 16.7s | -37% |

Flask herbs, elementals, fire protection and flasks have started the run-up the prior expects (pattern 4); the
level-60 trade goods that are not raid consumables keep falling as level-60 supply grows (pattern 1 for the top band).

## Classic analogs for a phase change (searched Dec 5; mostly forum posts and guides, few price charts)
- Classic 2019-20: Elemental Fire had a premium at BWL until bosses were on farm; Elemental Earth rose through phase
  4 and jumped at AQ (Greater Nature Protection Potions); a guide put the burn of stockpiled consumables at about two
  raid weeks after AQ opened (https://almarsguides.com/wow/farming/classic/auctionhouse/phases/phase4/). Arcane
  Crystal fell from about 80g to 38-42g across phase 5 on one realm; Naxx attunement demand for it was one-time
  (https://bittsguides.com/?p=490). The Black Lotus spawn fix of mid-2020 is quoted at 120g to 70g and 220-240g to
  under 100g (https://us.forums.blizzard.com/en/wow/t/black-lotus-fix-did-nothing-currently-sitting-at-140g-per/573992).
  Naxx week 1: raiders estimated 1,000-1,200g of consumables a week, herb stacks 40-60g
  (https://us.forums.blizzard.com/en/wow/t/naxx-consumes-1200-gold-a-week/758093).
- Season of Discovery: each level-cap raise lifted the next band's herbs, ore and cloth in launch week (a gold
  seller's blog, no numbers; low weight). Righteous Orb drops were switched off by hotfix on Apr 15, 2024
  (https://www.wowhead.com/news=338749/righteous-orbs-no-longer-dropping-in-season-of-discovery-phase-3).
- Anniversary 2025 (Dreamscythe is a Normal realm): flasks about 400g a week before BWL; in BWL week 1 Flask of
  Distilled Wisdom about 130g, Greater Fire Protection Potion about 10g, Major Mana about 3g
  (https://us.forums.blizzard.com/en/wow/t/raid-consumable-prices-are-out-of-control/2084254); Black Lotus 83-129g
  by faction on Dreamscythe on Mar 25 (https://us.forums.blizzard.com/en/wow/t/half-an-epic-mounts-worth-of-gold-per-week/2082810).
- Forever: a forum thread of Nov 17 reported raid stockpile goods "doubled in the last 2 days"
  (https://us.forums.blizzard.com/en/wow/t/2419206): the run-up may start earlier here than the prior's 14 days.

What the analogs agree on: consumables and their herbs peak in launch week and week 2 and fade once bosses are on
farm; one-time goods (attunement, resistance) peak at the announcement; supply hotfixes move scarce goods more than
phase dates. What no source measured: the size of the AQ war effort moves, Frozen Runes, ZG coins and bijous, SoD
cloth and ore, or multi-month series for Arcanite, Thorium, Righteous Orb or the elementals.

## What follows for the owner (the doc's advice, in short)
- Play money is paused until riding, and after that (5g, 1g a bet) a bought stockpile cannot clear the 10g/hour floor
  at 60; the useful levers are when to sell what he gathers and the Mooncloth cooldown on the alt.
- Sell high-level herbs into the run-up (now to about Dec 20); keep Rugged Leather and Runecloth rather than dump
  them until C1 says whether crafted Tier 1 pulls them; never hold Black Lotus or Arcane Crystal for a phase (50g cap,
  hotfix risk).
- The spring raids (about Apr 7) are the first phase where buying in the quiet back half could pay; C2 measures how
  long the quiet takes to arrive, C3 watches the test realm for what to buy.
