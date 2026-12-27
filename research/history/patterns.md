# Patterns that repeat, and what they mean for Forever

Each pattern lists the evidence (see launches.md / forever.md), how strongly it held, and the config it feeds.
"Status" says whether the current config already reflects it, or which research finding proposes the change.

## 1. The leveling wave: each level band's materials peak while the crowd is in that band, then fall
- Evidence: Forever's first weeks on Horde Normal (forever.md): mid-level goods fell 35-65% between Nov 6-8 and
  Nov 25-27 (Mageweave -38%, Iron Ore -39%, Goldthorn -54%, Healing Potion -63%, Mageweave Bag -64%); AH Ledger's
  week-1 note had Mageweave already down 64% from its launch-week median by Nov 7. SoD showed the same shape per
  level cap (phase 2 made Mageweave/Silk endgame inputs).
- Strength: strong in direction, fast (most of the fall happens in the first two weeks after the crowd passes).
- Config: `lifecycle_drift_per_week` (early_premium, profession_leveling). Status: direction matches; no change.

## 2. ...but the lowest-level gathering materials come back
- Evidence: same Forever comparison: Peacebloom x3, Briarthorn x2.6, Wool Cloth x2, Copper Bar +59%, Light Leather
  +83%; across 14 low-level herbs the median drift was +18% a week from Nov 14 to Nov 25, with listed supply falling.
  Starter zones empty out while profession leveling (alts, late starters, Forever's more useful professions) keeps
  buying.
- Strength: medium (three weeks, one house), consistent across herbs, cloth, ore and fish.
- Config: new auto tag `lowlevel_mat` (trade goods under item level 35) and a positive early drift.
  Status: proposed in this session's research update.

## 3. Raid consumables: supply builds faster than demand until raiders arrive in numbers
- Evidence: Forever Nov 14-25: the median raid consumable fell about 9% a week while listed supply grew about
  40% a week; resist-fire goods were flat to down. Classic 2019: protection potions sold at a premium until guilds
  had the boss on farm, then faded.
- Strength: medium. The run-up into an unlock (pattern 4) sits on top of this decay, it doesn't replace it.
- Config: `lifecycle_drift_per_week.raid_consumable`. Status: proposed (early decay, then small).

## 4. Run-ups into raid releases are real but are front-run, and announcements move prices more than dates
- Evidence: BWL's announcement doubled Dreamfoil and Elemental Fire within days and took Black Lotus from 55-60g to
  120-125g (Classic 2019); realms stockpiled the whole AQ war effort before it opened and finished it in 14 hours.
  Forever's raid date was announced on Sep 12, so the announcement shock is long past; by Nov 25 there was no
  run-up yet on Horde Normal.
- Strength: strong that demand rises; weak on timing (stockpilers sell into the last days, so the peak can come
  before the unlock and be smaller than the announcement move).
- Config: `event_types.raid_unlock` (runup, lead_days, peak_days). Status: kept; resist_fire runup proposed
  lower (pattern 5).
- Forever, Dec 9 raids, measured Nov 29 (analogs.yaml `event_studies_2026_11`): by the lowest listing raid
  consumables sat 2% above their Nov 22-25 level against commodities with no raid tag, where the prior expected
  +6% by then; most of it came in one day (+11% from Nov 28 to Nov 29 at the same night hours), and fire
  resistance goods were flat. On plan within the noise; the Dec 16 study measures the unlock.

## 5. Resistance gear and potions matter only where a boss demands them, and only until it's on farm
- Evidence: Classic 2019 fire resistance: tanks and Ragnaros, value gone once MC/BWL were farmed; Naxx frost
  resistance: Frozen Runes saturated after one or two weeks, strong guilds skipped resistance gear; Anniversary
  protection potions cheap to make yet ~33g (demand from many mid guilds). Forever: only Onyxia has a published
  fire resistance hint.
- Config: `raid_unlock.tags.resist_fire` runup 0.45 -> proposed 0.30.

## 6. Scarce raid materials climb with each tier and with gold supply; supply shocks crash them for weeks
- Evidence: Black Lotus tripled over Classic 2019's first five months; reached 250-350g on Anniversary mega
  realms. Spawn changes: -87% (Classic, May 2020) and 350g -> 150g on a mere statement (Anniversary), with
  recovery over about four weeks both times.
- Forever twist: Mister Graphed sells Black Lotus and Arcane Crystal at 50g with no limit, so 50g is a ceiling.
  Black Lotus was ~7g and falling on Nov 27, i.e. far from the ceiling.
- Config: `lifecycle_drift_per_week.scarce_material` (now -0.02) -> proposed early -0.02, late +0.01; new event
  type `respawn_change` ready for the next spawn hotfix. The wild-cap bet already encodes the bounded upside.

## 7. New gold faucets inflate everything for a while; new sinks and bans do the reverse
- Evidence: SoD phase 3 Nightmare Incursions (gold and XP) -> raid buffs ~75g, mats relisted at 3x. Forever added
  gold to most level 48+ quests on Nov 10. Seller index: Forever's gold lost 84% of its day-one value in two weeks
  versus about 95% for SoD and Anniversary, i.e. gold is staying scarce longer in Forever.
- Config: `lifecycle_drift_per_week.default` (0). Status: no change; watch the market index after each faucet
  hotfix (the news watcher flags them).
- Counter-example, Forever Nov 14-17 (2026-11-29 study): the Blackmaw Hold exploit (reported 100g an hour or more
  for a couple hundred players over a weekend) was hotfixed within two days, the farmers were locked out of the
  auction house and the gold removed. No inflation followed: level-50+ trade goods were 19% lower on the farm
  weekend than on Nov 11-13 (low-level materials +1%) and kept falling as their supply tripled. A faucet that is
  shut and clawed back within days does not move prices; the supply wave decides.

## 8. Holidays and turn-in events price items that were worthless
- Evidence: Winter Veil Small Eggs from copper to silver+; holiday recipes several times vendor price; Darkmoon
  Faire turn-ins (Classic phase 3) and the AQ war effort materials.
- Config: `event_types.holiday`, `darkmoon_faire`, universe groups `winter_veil`, `darkmoon_turnins`.
  Status: proposed a much larger run-up for Small Egg (`winter_veil_cooking`).
- Forever's first Faire (Nov 9-16, measured Nov 29): drop turn-ins rose a median 71% by day 3 against the day
  before it opened (Torn Bear Pelt 3.9x, Vibrant Plume 2.1x) and were back at their merchant price by the last
  day; crafted turn-ins did not move (they were still losing their launch premium). The accepted profile
  (+73% on day 2, gone in 5 days) fits the drops; one tag for both kinds overstates the crafted ones, and no
  patch op can take a tag away (a code change for a session).
- Forever's second Faire (Mulgore, Dec 7-14, measured Dec 13, `dec_events.py`): the six drops rose less, +26% on
  day 2 (15 hours covered) and +11% on day 3 against the day before, with Small Furry Paw down and Torn Bear Pelt
  doubling again; the fifteen crafted turn-ins rose +20% to +23% (range +4% to +32% on day 3) where they fell in
  November. Two faires: drops average about +47% at the peak, crafted somewhere between -12% and +23%. Proposed:
  dmf_drop runup 0.55 to 0.4 (finding of Dec 13); crafted read again at the third Faire (Jan 4).

## 9. New rulesets and seasons pull players, and their spending, away from the old houses
- Evidence: Hardcore (Aug 2023) lifted Era; SoD (Nov 2023) then drained Hardcore and Era; Anniversary drew from
  Era. Forever's Hardcore ruleset (winter, undated) will open separate houses (Horde 115).
- Config: `event_types.hardcore_launch` (small negatives on leveling goods). Status: kept, low confidence.

## 10. Thin markets cost more: smaller rulesets carry a premium
- Evidence: AH Ledger, Nov 7: across 45 items PvP ~1.00x Normal, RP ~1.63x, RP-PvP ~1.88x; Horde vs Alliance can
  differ (Mageweave 8s vs 18s on PvP US). Anniversary Black Lotus differed 20-50% between factions on one realm.
- Config: none (cross-house arbitrage wasn't chosen). Useful if an alt plays on RP.

## 11. Bans on gold-for-loot raids don't lower raid costs
- Evidence: GDKP bans in SoD (Feb 2024) and Anniversary; raid costs kept rising (Icy Veins). Forever bans GDKP.
- Config: none.

## 12. Resets: one seller buys the cheap supply and relists it far higher; liquid goods unwind within hours
- Evidence: Forever's first night of hourly API snapshots on Horde Normal (Nov 28, 03:26-11:26 UTC): ten
  buyouts-and-relists on about 500 tracked items, each one hour with the bottom of the book bought, then a book of
  almost only new listings at a single price. Liquid goods gave most of it back within one to three hours as others
  undercut: Wild Steelbloom 69c, 6s 80c, 2s 30c, 1s; Winterfall Firewater 32s, 1g, 30s; Stonescale Eel 1s 74c,
  14s 80c, 7s 22c; Tender Wolf Meat 2s 44c, 5s, 2s 89c. Thin goods stayed up longer: Frostsaber Leather 10s 73c,
  65s 48c, then down to 20s 93c over five hours; Gift of Arthas 37s 98c, 2g 4s, 99s 99c seven hours later. The
  same night's 10:26 snapshot looked like a ban wave at first (fish, herbs, meat and bars all lost most of their
  listings at once) but was resets: a ban wave leaves old listings behind, a reset leaves new ones at one price.
- Strength: strong and frequent; short-lived on anything with many sellers.
- Config: none. The spike alert names resets and never sends him farming for one (`analytics.resets`, Nov 28).
  Worth a study once there are weeks of hourly rows: how long resets hold by item type and depth, and whether they
  repeat on the same items (a reseller's targets).

## 13. Fee and access rules change what gets listed more than what it costs (added 2026-11-29)
- Evidence: Forever, Horde Normal (analogs.yaml `event_studies_2026_11`). The 1-copper minimum deposit (Nov 17):
  the number of different items listed under 1s rose from about 310 a scan to about 505 within three to five days,
  while the cheap goods already on the market did not get cheaper. The dungeon entry cap (10 to 5 an hour, Nov 20):
  no measurable effect within a week on enchanting materials, cloth or BoE gear, whose supply kept rising with the
  number of level-60 players.
- Strength: weak (one house, one week each, a market moving fast for other reasons).
- Config: none (market_rule events carry no price profile). Expect breadth, not price, from the next fee change;
  re-check a dungeon or respawn rule after two weeks, not one.

## 14. Content-phase unlocks: known needs are front-run, unknown ones spike at unlock, and Forever cuts spikes fast (added 2026-12-14)
- Evidence: the analog table in [phase-unlocks.md](phase-unlocks.md). Forever's Dec 9 unlock (seven houses): raid
  consumables +42%, herbs +69%, peak on day 0, over in about 3.5 days; fire resistance (Blizzard's one hint) bought a
  week early and gone by day 2, the four unannounced resistances +100% to +200% on the night and half kept at day 4.5;
  pre-raid BoE gear -34%. Classic: the BWL announcement (33 days ahead) about doubled Black Lotus, Dreamfoil and
  Elemental Fire within days; AQ's known nature need was built for months; Naxx kept flasks and herbs high for weeks
  (40-player progression), its new material (Frozen Runes) high for one to two weeks. Forever answered its spike with
  raid nerfs (Dec 10-11) and recipe cuts (Dec 8, Dec 11) within days.
- Strength: strong in direction (every source); medium on timing (Forever: one unlock); weak on the size of an
  announcement shock in Forever (none measured: the first date was public 88 days ahead).
- What it means for Forever: Blizzard keeps raid content unknown until it opens (no test realm, item stats hidden),
  so at the spring raids (estimated from Apr 7, more likely mid-to-late April) every resistance is "unknown" and the
  Dec 9 minor-resistance shape fits all five; the date announcement is a price event of its own; persistence is days,
  not weeks; the tier below (pre-raid and tier-1 BoE gear, crafted Tier 1 materials) falls.
- Config: `event_types.content_patch` (inherits raid_unlock at 0.8), the spring-2027 and summer-2027 calendar entries.
  Status: proposed in `research/studies/2026-12-14-phase-unlock-external.yaml` (spring raids to Apr 21 +-28 days,
  summer tier to Aug 4, a `phase_announcement` type and an estimated announcement entry, one unknown-resistance profile
  for content_patch, and a review finding on persistence); none applied.

## Dec 20, 2026 (weekly research): tuning hotfixes, an unannounced step, and the run-up's fade (house 114)
- **Difficulty nerfs do not move consumable prices within a day.** The Dec 10 raid nerfs (melee -25%): raid-tagged
  goods +1% against the control (-2% to +3%) over the next 27 hours; their listings fell 13% (fire and frost
  resistance -23%). The Dec 15 class tuning: the goods it names +4% (+2% to +11%), five goods. Read the Dec 16 nerfs
  through supply, not price, and expect the consumable price answer from recipe and herb hotfixes, not difficulty.
- **The Dec 14 raid items update**: pre_raid_bis -4% (-6% to -1%) and enchanting materials -3% to -6% against the
  control in the two days after; about the size of the tag's drift alone (-16% to -26% a week), so no event effect
  of its own is visible.
- **An unannounced step can hold for days.** shock-20261213-03 (12 liquid goods: Raw Redgill, Magic Dust, Greater
  Arcane Protection Potion and more): +24% on the day, +33% (+21% to +50%) on Dec 14-16, +26% on Dec 16-17, then
  wiped out by the Dec 17 herb hotfix (-7% to -14% from Dec 18). The same Saturday-evening hours a week later gave +6%:
  a one-off, not a weekly raid-night swing. Cause still unknown.
- **C2's first reading**: the raid run-up (Dec 8) was +0.34 log over the control; the first raid week's median held
  +0.18, just over half; the week from Dec 16 (four days) fell to +0.03 and the reading went negative on Dec 18-19.
  That fall is the Dec 17 herb hotfix (flask herbs are in the group), not demand running out: the verdict date (Dec 30)
  reads a group whose supply changed. Analog: `analogs.yaml`, `events_2026_12_10_to_15`.

## Dec 27, 2026 (weekly research): a yield change is a level shift; a buff to a new buyer is a spike (house 114)
- **Doubling a gathering yield halves the price and keeps it there.** The Dec 17 herb hotfix: non-scarce herbs -43% in a
  day, -60% by day 9, no recovery; the products followed over a week (potions and flasks -44%). The Classic
  respawn_change prior (herbs -33% recovering half over three weeks) was too shallow and too quick to recover.
- **An event type is only as narrow as its tags.** The same prior gave every scarce_material good -70% for a hotfix that
  named them as excluded; they did not move, and the forecast read the prior's fade as a 40% rebound. When a hotfix
  says what it leaves out, give it a type whose tags match.
- **Difficulty nerfs, again, barely move prices**: the third raid nerf (Dec 16) moved raid goods -2% to -4%.
- **A buff that opens a good to a new class of buyer** (Arcanum of Rapidity's haste now counting for casters, Dec 22)
  priced its libram 10-20x in a day; sellers halved the peak within three days, and the enchant's other reagents did
  not move. Expect a spike-and-halve, not a step, when a good gains buyers but its supply (a dungeon drop) is unchanged.
