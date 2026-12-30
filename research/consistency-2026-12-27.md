# One answer per fact: consistency pass (Dec 27, 2026)

Why: the owner, Dec 27: "spend the rest of the night working to improve all of our research and fill gaps in our
knowledge base". Five threads did new research that night (PRs 208 to 212); this pass did not repeat it. It read every
project note and the repository's front pages (`CLAUDE.md`, `docs/STATUS.md`, `research/priest/README.md`, the route
and XP-rule pages, `research/endgame/README.md`, `research/gaps-2026-12-25/`) and looked for places where two of them
give different answers, where a line is out of date, or where a guess reads as a fact. Where two disagreed it checked a
Forever source (his own synced data, the server's quest and trainer records players uploaded, Forever tooltips), never
a Classic one.

Grades as in `research/gaps-2026-12-25/README.md`: **measured** (his records or players' recorded game data),
**sourced** (a Forever primary source), **guide** (unchecked), **unknown**.

New source used here: **EG Link** (`github.com/JIVESCORP/eg-link-output-wowf`, CC BY 4.0, Efficient Games), already
named in `research/priest/hyjal.md` (PR 211). Besides quests and kill XP it holds `trainers.json`: every trainer window
players opened, with each service's level, skill rank and price by standing; and `quests.enUS.json`, the server's own
quest records, which separate `items` (all given) from `choices` (pick one). Clone it with `--depth 1` (about 490 MB).

## 1. Disputes settled (the answer to use)

| Question | Answer | Grade, source | Where the other answer was |
|---|---|---|---|
| Blood of Morphaz (8257): one reward or all three? | **All three**: Blessed Prayer Beads, Woestave and Circle of Hope are fixed rewards, not a choice | measured: the server's quest record lists them under `items` (a choice quest such as Deadliest Catch lists `choices`); EG Link 1.60.1.71619 | `priest/class-quests.md` 1 and check 1; `priest/README.md` check 10; route page "Not settled" |
| Character level for Expert and Artisan ranks | **Journeyman 10, Expert 20, Artisan 35** for the crafting trades (gathering ranks have no level) | measured: players' trainer windows (Daryl Stack, Rogvar, Shurome, Hahrana Ironhide, Brikk Keencraft, Kaylaena Springwhisper all show Artisan at 35; every Expert at 20) | the mage notes called the 20 and 35 gates "guide-only" |
| Enchant Cloak - Fire Resistance (+12, for Onyxia) | **A trainer recipe, not learned yet.** Hgarth (Sun Rock Retreat) teaches it at Enchanting 175 for 27s at Honored (30s elsewhere); it takes a Runed Golden Rod, a Lesser Mystic Essence and an Elemental Fire. His Dec 26 recipe list has Cloak - Resistance (+3 all) but not this one | measured (trainer windows; his sync); sourced (tooltip, spell 13657) | the raid playbook's open check "is it learned" |
| Commander Gor'shak's prerequisite | Disharmony of Flame (3906) only. It is in his log, not handed in | measured (PR 211) | an older route line called it disputed |
| Reals cap | **165** (corrected Dec 29; this table said 250) | measured (his currency window; the currency's Forever tooltip "Total cap: 165"). 250 was the old item's row | route and min-max notes asked "165 or 250" |
| Timbermaw Hold standing | **-3,125** (Hostile; 125 to Unfriendly) on Dec 26 | measured (his sync) | one note said about -3,300 |
| Kill XP below his level | Z = 14 at 45 to 54, **15 at 55 to 59** | measured (players' records, PR 211) | the Dec 25 table said 15 at 50-54 and 16 at 55-59 (PR 211 corrects `leveling-xp-rules.md`) |
| Mount Hyjal's size | 97 Horde quests, 377,800 quest XP with his 3%, about 600,000 with kills | measured (PR 211) | 93 quests / 370,000 (Dec 25), 120 quests / 438,000 (Dec 26), "160 quests" (all factions, Dec 25) |
| His talents | Holy 14/32/0 and Shadow 14/0/32, Inner Focus taken in both; nothing unspent | measured (Dec 26 sync) | notes said "talents do not sync" and "Holy point unspent" |
| Legacy reset price | 10g the first time, 20g the second, at the class trainer; third step not stated | guide with a screenshot (Wowhead's Legacy guide, Dec 18; `endgame/notes-2026-12-25/08`) | one note said "cost unknown, no source". Talent resets are a different ladder (1g, 5g, 10g; grade C) |
| Gold on the day he reaches 60 | **71g / 196g / 290g** (low / mid / high) | estimate, the gold study section 8 | 12g / 160g / 290g was the band before his "healing ranks only" (Dec 25) |
| Tailoring 231 to 300 | **About 180g staying home and disenchanting** (Dec 26 prices; 125g to 227g); PR 212 reprices it at Dec 27 prices | estimate | 252g (Dec 25 first version), 282g (a tool route, Dec 26), about 240g in two Dec 25 notes and a settings comment |
| Runecloth Belts stage | **To 253, about 11g net** disenchanted | estimate (`gaps-2026-12-25/tailoring.md`) | "to 254, 9g" in Dec 25 notes and a settings comment |
| Dungeon entries an hour | Plan as **5 an hour per account**, all dungeons shared | player reports (PR 212) | "per character or account unknown" |
| The three rested jumps of Dec 23-24 | Camp Tents other players placed (a tent sets the pool to 5% of a level) | measured shape (`priest/notes-2026-12-25/10-camping.md`) | `2026-12-25-lost-time.md` left them unexplained |
| Elixir of Fortitude | Forever's is item 250334: +200 max health (Greater, 250335: +400). Item 3825 is Elixir of Lesser Fortitude, +120 | sourced (tooltips) | not a conflict: two items with near names |
| Bad Hat | A reward choice of Deadliest Catch (91611): the Mammoth Shark is killed in deep water off Azshara, not fished | sourced (quest record; ForeverDB) | an older digest called it "a fishing quest" |

## 2. Gaps closed tonight

1. **Blood of Morphaz gives all three items** (section 1). No pick to make: wear the beads and the ring, keep Woestave
   for the Shadow spec if it beats his wand.
2. **Rank level gates** (section 1): the mage's Artisan Tailoring and Alchemy wait for level 35, as planned.
3. **Fire resistance for Onyxia**: the +12 cloak enchant is learnable at Hgarth for 27s; materials are about 20s on house
   114 (Elemental Fire about 10s, Lesser Mystic Essence about 9s, Dec 24-25 daily rows). Whether his Runed Truesilver Rod stands in for the Golden Rod is
   **unknown** (tooltips name only the Golden Rod).
4. **Torch of Light** (the Holy best-in-slot wand, `priest/bis-60.md`): crafted by Enchanting (spell 1306520), 3 s cast,
   **2 Malleable Essence of Nature, 1 Nexus Crystal, 6 Large Brilliant Shards, 5 Lesser Eternal Essence**, binds when
   equipped, level 60, item level 65, +17 healing, +11 Spirit. At house 114 prices that is about 250g of materials:
   two essences at about 94g (PR 212's Dec 27 price), a Nexus Crystal about 49g, the shards about 12g, the
   Eternal Essences about 5g (Dec 25 daily rows). Its formula needs Enchanting 300 and binds on pickup (tooltip, Dec 29); where it drops is still **unknown**.
5. **Class training at 60 is likely more than the budget's table** (measured, players' trainer windows). The table in
   `capital.goals.gold.budget` matches the windows at 54 (Power Word: Shield 9, 2g 25s at Honored), 56 (Flash Heal 7 and
   Renew 9, 4g 68s) and 58 (Greater Heal 4, 2g 43s). At 60 it counts two spells (5g 4s), but the windows list four
   healing ranks at 2g 52s each: Power Word: Shield 10, Prayer of Healing 4, **Prayer of Mending 3 and Penance 4**, the two
   spells the healing model uses on cooldown. That is 10g 8s, and the raid buffs (Divine Spirit 4, Power Word:
   Fortitude 6, Inner Fire 6, Prayer of Spirit 1) are another 10g 8s if he counts them. Not changed: it touches his
   gold goals, so the table waits for his word. His own trainer window at 54 (`/gl train` with Unavailable ticked)
   settles it.
6. **Scrolls and elixirs** (simulator data, grade B-sim): scrolls sit in their own groups ("scroll 29/3" Intellect),
   apart from elixirs ("29/3"), so a Scroll of Intellect and an Intellect elixir should both count; a scroll still
   gives way to Arcane Intellect. Elixir of Fortitude is in the Health group, apart from Stamina buffs. Both stay
   on the in-game list because the simulator is not the game.

## 3. Lines corrected in this pull request
- `research/priest/README.md`: the old stat weights (2.0 / 1.6 / 5.7) and "his talents do not sync" now point to
  section 11 and the sync; check 10 (Blood of Morphaz) is answered.
- `research/priest/class-quests.md`: Blood of Morphaz is all three items; check 1 answered.
- `docs/STATUS.md`: the top block's addon line (his game runs 0.12.0 since his Dec 26 evening sync).
- `CLAUDE.md`: the same addon line.
The project's private notes got the same corrections. Left alone on purpose: anything in the open PRs 208 to 212, the
settings and addon wording changes PR 212 lists for his word, `config/settings.yaml` (its Tailoring comment still says
254 / 240g), and `src/wowgold/gear.py`'s Holy weights (Spirit 1.34, Int 0.84, mp5 2.70 from the Dec 25 min-max pass
with Prayer of Mending, against section 11's 1.06 / 0.63 / 2.00 at 60 and 1.48 / 0.89 / 2.98 at 53 to 55: a
display-only change for a later code PR).

## 4. Still open (most useful first, for a level 53 priest heading to raids)
1. The class trainer at 54: the real bill to 60 (section 2, item 5). In game, one minute.
2. Settled Dec 29: Undermine Reals do drop below 60 (he holds 6 at level 55).
3. Where Torch of Light's formula drops (section 2, item 4; skill 300 settled Dec 29).
4. Will of the Forsaken on the Ravus and Darlissa charm, Kathris's mind control and Onyxia's roar (PR 208: spell data
   says no, no, yes).
5. Whether the hourly dungeon cap is per account (PR 212; his one-minute test).
6. Camp buffs through a dungeon or raid door.
7. Whether the Legacy perk Adaptability (talent reset, 4 h cooldown) can be bought.
