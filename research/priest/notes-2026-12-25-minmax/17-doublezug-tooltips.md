# 17. DoubleZug's pages and a re-read of the disputed Forever tooltips (agent 17, 2026-12-25)

Grades as in the brief: **T** = Forever tooltip I read today on `nether.wowhead.com/forever/tooltip/...`; **B** = a Forever
guide, unchecked; **B-sim** = the wowsims/forever code; **C** = one site; **calc** = my arithmetic.

**Copy dates matter.** The fetch tool often serves a stored copy and says so ("retrieved_at"). Where it gave a date, the
date is beside the value and the value is only as new as that date. Where it gave no "stored copy" note, the column says
"no note": that is most likely a fresh read of Dec 25 (two such reads, Soul Warding and Power Infusion, carry the Dec 15
tuning, which a November copy could not), but the tool does not promise it. A copy older than a known hotfix is marked
**stale** and settles nothing.

**What I could not do.** The shared fetch budget (100 an hour for all agents) was empty for most of my run; I got 44 reads
through over about 50 minutes. Not read: DoubleZug's Mobalytics profile and guide list (JavaScript shell, twice a site
error), his two Wowhead gear sets (JavaScript shell again), two YouTube videos that may be his Holy guide, and the
tooltips of Enchant Bracer - Greater Spirit (13846) and any "Boots - Greater Spirit". The fetch service's own cap on YouTube refused the video page twice.
Greater Heal 5, Flash Heal 7 and Renew 10 were already read by agent 03 (note 03, section 1) and were not repeated.

---

## Task A. DoubleZug ("dubble zug", "the zug zug guide")

| Page | Result | Grade |
|---|---|---|
| `https://mobalytics.gg/wow-forever/profile/doublezug` | Fetched: the page text is four meta tags. The profile is drawn by script; nothing readable | not read |
| `https://mobalytics.gg/wow-forever/profile/doublezug/classes` | Site error (twice, counting the first wave: four times) | not read |
| `https://mobalytics.gg/wow-forever/priest-guides` | Site error | not read |
| `https://mobalytics.gg/wow-forever/classes/holy-priest-guide` | Read (stored copy, no date). **Author "FF", not DoubleZug. Updated Sep 17, 2026 (beta).** Level 30 build 8/13/0; level 60 build given only as **"18/33/0"**, no talent list, no calculator link, "BiS later". Stat line: Intellect and Spirit first. No consumables, no enchants, no outbound links | B, beta-era, stale |
| the same page with `?ws-ngf5-5=activeVariantId%2C3` (a search result shows the guide has variants 2 and 3) | Site error. The variants may hold a newer level 60 build; unread | not read |
| `https://mobalytics.gg/wow-forever/profile/doublezug/tier-lists/healer-tier-list` | Read (stored copy, no date). **By DoubleZug, dated Oct 25, 2026: ten days before launch.** Text below | B, pre-launch |
| `https://www.wowhead.com/forever/gear-set/double-zug-pre-216405` | Fetched: name and "patch 1.60.1" only; the item list is drawn by script | not read |
| `https://www.wowhead.com/forever/gear-set/doublezug-attainable-217206` | Not tried (same page type; a search for both names returns nothing readable) | not read |
| Search results that name his other pages | `.../profile/doublezug/classes/priest-leveling-guide-level-1-60-talents-rotations-races-and-more` (the leveling guide agents 01 and 04 read; Dec 4 by one read, Dec 17 by the other), `.../classes/restoration-druid-guide-doublezug`, `https://mobalytics.gg/profile/doublezug`, `https://mobalytics.gg/wow-forever/shadow-priest-build-guides`, `https://mobalytics.gg/wow-forever/holy-priest-build-guides`, `https://mobalytics.gg/wow-forever/bis-lists/shadow-priest` | leads |
| YouTube: `https://www.youtube.com/watch?v=UEw1-o9uzwk` ("Holy Priest Raid Healing Guide for WoW Forever"), `https://www.youtube.com/watch?v=Zgk2yyXDbrY` ("Holy Priest Raid Healing Made Easy"), `https://www.youtube.com/watch?v=ELrPZSrgNAI` ("WoW Forever Healer Deep Dive - Is There A Best Healer?", which a search ties to DoubleZug) | The fetch service's cap on YouTube was reached; channel and description unread. **These are the likeliest home of "the zug zug guide" for Holy** | not read |

### A.1 What DoubleZug's healer tier list says about priests (Oct 25, 2026; B, written before launch)
- Dungeons: Priest in S tier with Druid. "Priest has the most varied and flexible toolkit of the healers in Forever."
  Buffs and tools named: Fortitude, Divine Spirit, Shadow Protection, Dispel Magic, Fear Ward, Mind Soothe, Power
  Infusion. Pre-heal with Shield and Renew to chain pulls. Two five-player builds named, both "strong on paper": **Holy
  Nova with Searing Light**, and **Spirit Tap with Shadow Word: Death**. Prayer of Mending "stands out" where the group
  takes steady damage. Discipline and Holy both called strong.
- 20-player raid: Priest in A tier. High output, better on tanks than a druid (Greater Heal, Flash Heal; the page also
  names "Binding Heal", which is not a Forever spell in any tooltip or dump we have: Holy Binding is the Forever talent).
  Holy could be S "when there is enough damage to proc Prayer of Mending bounces". He calls the **Discipline Power
  Infusion build and the "Holy Penance" build numerically weak**. That was before the Dec 15 tuning doubled Penance
  and cut Shield's cost with Soul Warding (note 02), so it is out of date.
- 10-player raid: no unique priest utility; two priests "feasible but potentially not optimal"; Shadow expected to be
  strong for damage plus off-healing (Vampiric Embrace, Dark Inspiration).
- No talent list, no numbers, no links.

### A.2 What this means for "which talents does he have"
- **No Holy priest guide signed DoubleZug exists on Mobalytics that a search or a fetch can find.** The Mobalytics Holy
  guide is FF's beta stub. Its only level 60 line is **18/33/0**, the same split talentsforever.com lists as the raid
  build (note 02, S9). So the best guess for "the standard deep holy for raid healing (zug zug guide)" is an 18/33/0 or
  16/35/0 deep Holy build learned from a DoubleZug video, with Prayer of Mending at the bottom of Holy. It stays a
  guess: grade C.
- For Shadow the earlier notes hold: his leveling guide's order and his own character's 14/3/34 (note 01, 2.1-2.2).
- **The owner's talent pane is still the only source for his actual points.** One screenshot of each spec, or the
  built-in browser on the three YouTube pages, closes this.

---

## Task B. Tooltips re-read

### B.1 Talents and spells

| Spell (id) | Text read today | Copy date | Against the README / wave one |
|---|---|---|---|
| **Litany of Light** (1317006) | "When you cast a healing spell, gain Mana equal to **20%** of the base cost of the spell if your previous heal was a different spell." Talent, no rank data on the page | no note (likely Dec 25) | **Changes the README** (section 6: "refunds 10% of its base cost") and note 02 (10%, B2). Agrees with the simulator's code comment (20%, note 03 line 103). Wowhead talent pages show the max rank where it can be checked (Darkness 10%, Twin Disciplines 5%, Soul Warding 60%), so read this as 20% at 2/2. Grade T, with his own tooltip as the last word |
| **Improved Mind Flay** (1225139) | "Each instance of damage of Mind Flay deals **20%** more damage than its previous instance of damage." | no note this time (wave one's read was a Nov 15 copy) | Same 20% as before. Timesaver's Dec 23 dump says 35% (B); Blizzard's Dec 4 post said 18% / 25% (A, second-hand). **Still open**: I cannot prove this read is newer than Nov 15. His tooltip decides |
| Holy Binding (1328569) | Flash Heal on someone else heals him for 50% of the amount; that healing causes no threat | Nov 23 | Confirms |
| Spirit Tap (15270) | "a **0%** chance" (the rank number does not render) to gain +100% Spirit for 15 s after killing a target that gives experience, or when an enemy under his Vampiric Embrace dies; 50% of mana regeneration continues while casting for that time | Nov 28 | Confirms the effect text; the chance per rank is unreadable on Wowhead. Note 02's "100% at 5/5" stays B |
| Shadow Weaving (15257) | 100% chance; Shadow damage the target takes from him +**2%** for 15 s, 5 stacks | **Oct 17, stale** | Older than the Dec 4-7 tuning that made it 3% (note 02). Settles nothing |
| Darkness (15259) | "Increases your Shadow damage done by 10%." | Oct 19 | Confirms |
| Meditation (14521) | 50% of mana regeneration continues while casting | Nov 20 | Confirms |
| **Inner Focus** (14751) | Instant, **3 min cooldown**. Next spell costs 100% less mana and has +25% critical chance (non-periodic only) | Dec 24 | **New T**: the cooldown was B (Icy Veins) |
| **Power Infusion** (10060) | Level 40 talent, **20% of base mana, 3 min cooldown**, instant, 30 yd. "Infuses the Priest and their target with power, increasing their spell damage and healing done by 20% for 15 sec." | no note (carries the Dec 15 change) | **New T**: cost and cooldown were "unknown in Forever" (note 02) |
| Soul Warding (402000) | "Reduces the cooldown on your Power Word: Shield spell by 4 sec and reduces its mana cost by 60%." | no note (carries the Dec 15 change) | Confirms; now T |
| Twin Disciplines (1225132) | "Increases the damage and healing of your instant cast spells by 5%." | no note | Confirms. Whether a channel (Mind Flay) counts as instant is still unknown |
| **Dark Sacrifice, rank 4** (1277327) | Requires level 50. Instant, **10 min cooldown**. "Cannibalize **1330** of your own Health over 15 sec to gain (**1330 + Spirit**) Mana." Buff: 266 health into 266 mana every 3 s | no note | **New**: the README has only the level 60 rank (1,640). This is his rank at 53 |
| **Penance, top rank** (1316995) | Requires level 60. **385 mana, 12 s cooldown**, channeled. **92 Holy damage to an enemy or 850 healing to an ally at once and again every 1 s for 2 s** (three bolts) | no note | **Settles note 02's open point**: 850 is per bolt, so 2,550 before healing power. 2,550 / 385 = 6.6 healing per mana at base (calc) |
| **Prayer of Mending, top rank** (1240827) | Requires level 60. **390 mana**, 10 s cooldown, instant, 40 yd. Heals for **413 + 42.9% of healing power** the next time the target takes damage or a direct heal, then jumps to a party or raid member within 20 yd, up to 5 times, 30 s each; one target per priest. (The reader also reported two multipliers, 1.05 and 1.02, in the formula; they look like level-scaling fields, not tooltip words: unchecked) | Dec 24 | **New T**: the top-rank base and cost were unknown (note 02: "top-rank base unknown") |
| **Power Word: Shield, rank 10** (10901) | Requires level 60. **500 mana**, 4 s cooldown, instant, 40 yd. Absorbs **950** (page prints the level 65 cap; the scaling marker "60:65:928:4.30" gives **928 at level 60**, by note 03's reading rule), 30 s; the target cannot be shielded again for 15 s | Nov 28 | New numbers. With Soul Warding: 200 mana and no cooldown (calc). The Nov 28 copy predates Dec 15, but that tuning changed the talent, not the spell |

### B.2 Items

| Item (id) | Text read today | Copy date | Against the README / wave one |
|---|---|---|---|
| **Elixir of the Sages** (13447) | Requires 38. "Increases Intellect and Spirit by 18 for 1 hour." **No crit.** | Dec 19 | Confirms. The 11 in his bags give no crit |
| **Elixir of Sages** (250338) | Requires 55. "Drink to increase your Spirit by 25 and chance to critically hit by 2%. Lasts for 1 hour." | no note | Confirms. A different item from the one he holds |
| Elixir of the Mongoose (13452) | Requires 46. "Increases Agility by 25 and chance to get a critical hit by 2%. Lasts for 1 hour." | no note | Confirms the wording. It does not say melee or spell; the Sages line says "chance to critically hit". The in-game test (README 8.1) is still the only way to know |
| Major Mana Potion (13444) | Requires 49. Restores 1,350 to 2,250 mana, 2 min cooldown | Dec 16 | Confirms |
| Sage's Tea (249870) | Requires 45. 3,525 mana over 30 s; Well Fed: +44 healing for **15 min**, +5% kill experience | Dec 5 | Confirms; the 15 min duration is new to our notes |
| Lobster Stew (13933) | Requires 45. 2,585 health over 30 s; Well Fed: +28 spell damage for **15 min**, +5% kill experience | Dec 18 | Confirms; same 15 min |
| Greater Arcane Elixir (13454) | Requires 47. "Increases spell damage by up to 35 for 1 hour." | no note | Confirms |
| Wizard Oil (20750) | Requires 40. 5 charges. Spell damage and healing +24 for 30 min | Dec 24 | Confirms |
| Greater Cleric's Elixir (250333) | Requires 55. Healing +40, 1 hour | no note | Confirms |
| **Greater Mageblood Elixir** (250341) | Requires 55. "Drink to regenerate 20 mana every 5 sec. **Lasts for 30 min.**" | **Dec 9** | **Differs from the README (1 h).** The README's value came from a later read (note 03: "T-repo"), and its rule row says every elixir read on Dec 25 said 1 hour, so the likeliest story is a change between Dec 9 and Dec 25; I cannot show it. At 62s a bottle, 30 minutes would double its cost per hour: **hover it in game before buying a stack** |
| Stormcloth Vest (10020) | Uncommon, item level 45, binds when equipped, **requires 40**; 59 armor, 8 Sta, 8 Spi; healing 58 / damage 10. Set Stormcloth Regalia (6: Pants, Gloves, Vest, Headband, Shoulders, Boots): 3 = +10 Spirit; 6 = healing 22 / damage 8 | no note | Confirms note 06 exactly |
| Wand of Eternal Light (22254) | Rare, item level 57, binds when picked up, **requires 52**; 58-109 Holy, speed 1.50, 55.67 dps; 6 Int, 2 mp5; healing 9 / damage 3 | no note | Confirms note 06 |
| **Devout Gloves** (16692) | Rare, item level 59, binds when equipped, **requires 54**; 52 armor, 8 Sta, 10 Int, 17 Spi; healing 15 / damage 5. Drops from Archivist Galford, 18.57%. Set Vestments of the Devout (8): **2 = +8 all resistances; 3 = +18 damage and healing; 4 = when struck, 2% chance of a 488 absorb shield, once a minute; 5 = spellcasts have a 5% chance of 200 mana; 6 = 8 mp5** | Dec 9 | Confirms note 06 (which read the set on the robe). `config/gear.yaml` has the stats right and no set line |
| Drape of Recovery (272413) | Rare, item level 65, binds when picked up, requires 60; 46 armor, **8 Sta**, 4 mp5; healing 31 / **damage 10** | Dec 17 | Confirms gear.yaml; fills the "?" in note 06 |
| Blessed Band of Light (272407) | Rare, item level 65, binds when picked up, **Unique**, requires 60; **10 Sta**, 8 Spi; healing 31 / **damage 10** | Dec 23 | Confirms; fills the "?" |
| Penitent's Cinch (272394) | **Epic**, item level 60, binds when picked up, priest only, requires 60; 52 armor, **14 Sta**, 24 Spi; healing 23 / **damage 8** | Dec 9 | Confirms; fills the "?" |
| Serenity Field (272439) | Not re-read (note 06 read it today: healing 21 / damage 7; use +72 Spirit 15 s, 6 min) | | |
| **Second Wind** (11819) | Rare, item level 59, binds when picked up, unique-equipped, requires 54; healing 15 / **damage 5**; Use: "Restores 63 Mana every 1 sec for 10 sec. This effect is doubled in Mountainous areas." **15 min cooldown.** Golem Lord Argelmach, 22.08% | no note | Confirms; **the 15 min cooldown is new** (note 06: "cooldown was not read"). 630 mana per 15 min is 3.5 mp5 on average (calc), 7 in a "mountainous" place |
| **Bad Hat** (260212) | Rare, item level 56, binds when picked up; 65 armor, 17 Int, 17 Spi; healing 37 / damage 12. **The tooltip shows no required level** | no note | Stats confirm. The README's "56" is the quest's level as an earlier note recorded it, not an item requirement: if the quest can be taken earlier, the hat can be worn earlier (see Open checks) |

### B.3 Enchants

| Enchant (spell id) | Text read today | Copy date | Against the notes |
|---|---|---|---|
| Enchant Bracer - Healing Power (23802) | Healing up to 24, damage up to 8. **Runed Arcanite Rod.** 2 Large Brilliant Shard, 20 Illusion Dust, 4 Greater Eternal Essence, 6 Living Essence | Dec 16 | Confirms note 04's guide values; now T; the rod is new |
| Enchant Weapon - Healing Power (22750) | Healing up to 55, damage up to 19. **Runed Arcanite Rod.** 4 Large Brilliant Shard, 8 Greater Eternal Essence, 6 Living Essence, 6 Essence of Water, Righteous Orb | Dec 11 | Confirms; now T |
| Enchant Gloves - Healing Power (25079) | Healing up to 35, damage up to 12. **Runed Arcanite Rod.** 3 Nexus Crystal, 8 Large Brilliant Shard, Righteous Orb | no note | Confirms; now T |
| Enchant Chest - Greater Stats (20025) | "+4 to all stats." **Runed Arcanite Rod.** 4 Large Brilliant Shard, 15 Illusion Dust, 10 Greater Eternal Essence | Dec 8 | Confirms note 04; now T |
| Bracer - Greater Spirit (13846), Boots - Greater Spirit | **Not read** (budget); the Spirit amounts stay unrecorded | | |

The skill each formula needs is not on these tooltips.

---

## Corrections to the README

1. **Litany of Light is 20% of base cost at 2/2, not 10%** (section 6 and note 02). T, read today, agreeing with the
   simulator. By note 03's estimate the difference is worth about 5% of total healing per mana when he alternates
   heals, so the "alternate heals" habit matters twice as much as written.
2. **Inner Focus: 3 min cooldown** (T). **Power Infusion: 20% of base mana, 3 min cooldown, 30 yd** (T). Both were
   B or unknown.
3. **Penance at 60: 385 mana, 850 healing per bolt, three bolts, 12 s cooldown** (T). **Prayer of Mending at 60: 390
   mana, 413 + 42.9% of healing power per jump** (T). **Shield rank 10: 500 mana, 928 absorb at 60** (T + calc).
4. **Dark Sacrifice at his level (rank 4, from 50): 1,330 health for 1,330 + Spirit mana, 10 min** (T). Section 2
   lists only the level 60 rank.
5. **Second Wind has a 15 min cooldown** (T).
6. **Well Fed from Sage's Tea and Lobster Stew lasts 15 minutes** (T, Dec 5 and Dec 18 copies): four an hour, not two.
   That doubles the food cost per hour against any plan that assumed 30 minutes (Lobster Stew 20s an hour at 5s each,
   Sage's Tea 40s an hour at 10s each; calc).
7. **Greater Mageblood Elixir: a Dec 9 copy says 30 minutes**, the README says 1 hour. Mark it "1 h (repo read) or
   30 min (Wowhead copy of Dec 9): hover in game".
8. **Bad Hat's tooltip has no level requirement**; "56" belongs to the quest, source unrecorded.
9. Improved Mind Flay: Wowhead still shows 20%; do not write 35% as fact. Shadow Weaving on Wowhead's stored copy
   (Oct 17) shows 2% and is stale.
10. DoubleZug: there is no Holy priest guide of his on Mobalytics; the page there is FF's beta stub (18/33/0, Sep 17).
    His healer tier list is from Oct 25, before launch, and calls the Penance builds weak: out of date since Dec 15.
11. The three Healing Power enchants (bracer 24 / 8, weapon 55 / 19, gloves 35 / 12) and Chest Greater Stats (+4) are
    now T and all need the
    **Runed Arcanite Rod**.

Confirmed unchanged (T today): Elixir of the Sages 13447 (no crit), Elixir of Sages 250338 (+25 Spirit, 2% crit),
Mongoose wording, Major Mana Potion, Greater Arcane Elixir, Wizard Oil, Greater Cleric's, Stormcloth Vest, Wand of
Eternal Light, Devout Gloves and the Devout set bonuses, the three Reals pieces, Holy Binding, Meditation, Darkness,
Soul Warding, Twin Disciplines.

## Open in-game checks

1. **His two talent panes** (one screenshot each). Nothing found tonight tells us his Holy points.
2. **Litany of Light tooltip** at his rank: 10% or 20%, and at 1/2.
3. **Improved Mind Flay tooltip**: 20%, 25% or 35%.
4. **Spirit Tap tooltip**: the chance at his rank (Wowhead renders "0%").
5. **Greater Mageblood Elixir**: hover on the auction house: 30 min or 1 hour.
6. **Deadliest Catch** (Kurll, Valormok, Azshara): can he pick it up at 53 or 54? The hat itself has no level
   requirement on its tooltip.
7. Elixir of the Mongoose and spell crit (README 8.1), unchanged.
8. Hover Twin Disciplines with Mind Flay and Shield tooltips before and after the talent, if he ever respecs: does
   either number move.
9. For a later session with the built-in browser: the two Wowhead gear sets (216405, 217206), the Mobalytics profile,
   the three YouTube pages, the Holy guide's variants 2 and 3, and tooltip 13846.

## Recommendations for Edgarr (by value per silver or per hour)

1. **Free, now: alternate two different heals whenever both would do** (Flash Heal then Greater Heal, Renew between).
   At 20% of base cost back, every alternated heal is a fifth cheaper before Improved Healing. (T; needs Litany 2/2,
   which a deep Holy build has.)
2. **Free, at 54: Devout Gloves from the bank** for the 3-piece +18 damage and healing in both specs, and put the
   spare Mystic Thick Armor Kit from the bank on them. (T; already in note 06.)
3. **Sell the 11 Elixir of the Sages (13447)**: no crit on the tooltip (T, Dec 19 copy), Spirit lost under Divine
   Spirit, Intellect lost under Arcane Intellect and smaller than his Greater Intellect. About 4.7g at today's low
   (note 12). This is the third independent read of that tooltip.
4. **Free: use Dark Sacrifice on cooldown out of danger** (1,330 + Spirit mana every 10 min at 53, T) and Cannibalize
   after it to take the health back.
5. **Free, 53-54: ask Kurll at Valormok for Deadliest Catch.** If the quest is offered, Bad Hat (37 healing, 17 Int,
   17 Spi) replaces the Circlet three levels early. Ten minutes to find out.
6. **Before buying Greater Mageblood at 55, read its duration.** At 30 minutes it is 1.24g an hour for 20 mp5; the
   Lesser (6 mp5, 3.5s) stays the leveling pick either way.
7. **Food is a 15-minute buff**: eat at the start of a dungeon pull chain or a quest camp, not before a flight.
   Lobster Stew in Shadow costs about 20s an hour, Spotted Yellowtail about 4s for 6 less damage: his call to carry
   one kind is fine, the price of it is 16s an hour.
8. **Blackrock Depths picks, unchanged but now fully read**: Wand of Eternal Light (52), Second Wind (54; 630 mana
   every 15 min, a small trinket: take it, do not farm it).
9. **At 60, Penance is strong on the tooltip** (2,550 base healing for 385 mana in 2 s, T) and Shield with Soul
   Warding is 200 mana for 928 absorb with no cooldown (T + calc). That supports the Penance + Soul Warding hybrid as
   the second healing spec (README section 6), against DoubleZug's pre-launch verdict.
10. **Do not plan on the Healing Power enchants soon**: all three need the Runed Arcanite Rod and Nexus Crystals or
    Righteous Orbs (T). Buy the casts at 60.

## Sources read
- Tooltips, all `https://nether.wowhead.com/forever/tooltip/spell/<id>`: 1225139, 1317006, 1328569, 15270, 15257, 15259,
  14521, 14751, 10060, 402000, 1225132, 1277327, 1316995, 1240827, 10901, 23802, 22750, 25079, 20025; and `.../item/<id>`:
  13447, 250338, 13452, 13444, 249870, 13933, 13454, 20750, 250333, 250341, 10020, 22254, 16692, 272413, 272407,
  272394, 11819, 260212.
- Spell ids for the talents came from `github.com/wowsims/forever`, `sim/priest/spell_data_auto_gen.go` at commit
  `81ff9b7` (B-sim). Useful for a later pass: each Forever talent is one spell id with a rank count, e.g. Improved
  Healing 14912, Spiritual Healing 14898, Divine Fury 18530, Holy Specialization 14889, Improved Renew 14908, Mental
  Agility 14520, Mental Strength 18551, Dark Inspiration 1326159, Devouring Contagion 1309950, Early Demise 1310076,
  Renewed Hope 425280, Divine Aegis 431622, Shadow Word: Death ranks 1309595 / 1309633 / 1309635 / 1309636, Penance
  ranks 402174 / 1240720 / 1240721 / 1316995, Prayer of Mending ranks 401859 / 1240826 / 1240827, Dark Sacrifice ranks
  1277324 to 1277328.
- Mobalytics: `/wow-forever/classes/holy-priest-guide`, `/wow-forever/profile/doublezug/tier-lists/healer-tier-list`.

---

## Task A, read again on 2026-12-29 (owner's Mac, built-in browser)

The pages that would not load on Dec 25 were opened in a real browser on the owner's Mac. What they hold:

| Page | What it is | Grade |
|---|---|---|
| Mobalytics profile `doublezug`: Classes tab | Three guides only: **Priest Leveling Guide (Dec 17)**, Feral Druid leveling (Dec 17), Restoration Druid (Dec 17). Guides and BiS Lists tabs: **none published** | read |
| Mobalytics Tier Lists tab | **Healer Tier List, updated Dec 9**. Text is the Oct 25 text (A.1 above) unchanged: Priest S in dungeons, A in 20-player, still calls the Power Infusion and Penance builds weak (before the Dec 15 tuning) | B, stale on Penance |
| Wowhead gear set 217206 "DoubleZug Attainable" | **Not his**: made by user `sojoo1343`; an Undead Priest set with **no items filled in** | discard |
| Wowhead gear set 216405 "double zug pre" | **Not his and not a priest set**: a Druid set by user `Brockoless` (Living Crown, Robes of the Exalted, Devout Skirt, Wildheart pieces, Royal Seal of Eldre'Thalas, Serenity Field...) | discard |

**No calculator, sheet or Holy priest guide of his is public.** The owner says his guides and calculators are posted in
DoubleZug's Discord (owner, Dec 29); that is members-only, so anything read there goes to private notes, not this repo.

### The Dec 17 leveling guide against the Dec 4 read (section 2.2 of note 01)
- Endgame variant is now **17/3/31**. Path: Spirit Tap 5 (10-14), Improved SW:Pain 2, Shadow Focus 5, Mind Flay, Improved
  Mind Flay 2, Vampiric Embrace, Shadow Weaving 3, **Dark Inspiration 3**, Silence, Devouring Contagion 2, Darkness 5,
  Shadowform (40); then Twilight Focus 3 (41-43), Wand Specialization 2, Twin Disciplines 5, Mental Strength 3,
  Meditation 3 (54-56), Inner Focus (57), Mental Agility 3 (58-60). Readers' comments point out that the prose still
  describes the older path (Shadow Reach, Improved Mind Blast) and that Improved PW:Shield at 46 is impossible.
- New lines since Dec 4: Undead is his pick for both Shadow and healing at 60 (Cannibalize and Dark Sacrifice); "keep
  the weapon up to date" (Forever put much more spell power on weapons); train every Shadow Word: Pain rank (4, 10,
  18, 26, 34, 42, 50, 58); Raid Style Party Frames, mouseover casting, the `/!shoot` macro (already ours), Does It Die.
- Unchanged and still wrong for a priest with Meditation: "1 mp5 is about as valuable as 1 Spirit" (note 01, 3.4).
- Nothing here changes our talent builds (Holy 16/35/0, Shadow 17/0/34, README section 11) or the healing weights.
