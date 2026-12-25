# 03. Healing math for a Forever priest (research agent 03, Dec 25, 2026)

The model is `model/heal_model.py` (plain Python, `python heal_model.py`; its full output is pasted at the end).
Grades as in the brief: **T** Forever tooltip read by me (`nether.wowhead.com/forever/tooltip/spell/<id>`; all were
stored copies dated Oct 7 - Dec 9, 2026, or undated), **A** Blizzard, **B** Forever guide or tool, unchecked,
**B-sim** the open-source Forever simulator as read by agent 01 (`01-build-sheets.md`), **C** one site or comment,
**OWN** his records, **ASSUMED** a labelled guess with no Forever source.

**What I could not do.** The shared fetch budget was empty for most of the run: 14 pages were read and 13 requests
were refused. Read: 9 spell tooltips, RankedBoost's priest rank table, ConquestCapped's ability list (for spell ids),
the wiki's ability list. **Not read:** tooltips of Greater Heal 2 and 4, Flash Heal 1-6, Renew 1-9, Heal, Lesser Heal,
Prayer of Healing 1-4, Shield 1-9, Holy Nova, Lightwell, Penance 2-4, Prayer of Mending 2-3, Dark Sacrifice at his
rank, and every talent tooltip (Litany of Light, Holy Binding, Inner Focus, Improved Healing, Spiritual Healing).
DoubleZug's sheets were not opened by me (agent 01's note covers them). No coefficient is printed on any tooltip
except Prayer of Mending's.

---

## 1. Spell data

### 1.1 How to read a Wowhead Forever tooltip (new, T)
Each scaling spell carries a hidden field, for example Greater Heal 1: `ppl40:45:844:510` = base 844 at level 40,
+5.10 a level, capped at level 45, so 869.5 from 45 on (the tooltip's 819-920 averages 869.5; this is the `BASE=869.5`
in our older script). **Wowhead prints the value at the cap level even when the cap is above 60.** So its Greater Heal
5 "1893 to 2108" (cap 65), Power Word: Shield 10 "950" (cap 65), Flash Heal 7 "778 to 914" (cap 61) and Prayer of
Healing 5 "646 to 681" (cap 69) are not level-60 numbers. At 60 they are 1960, 928, 841.8 and 649, which is what
foreverchanges (notes 07) and RankedBoost list. Any note that quotes the printed range for those four is 1-2% high.

### 1.2 Tooltips read (T)
| Spell (id) | Learned | Mana | Cast | Tooltip text | Hidden field | Value at 60 (at 55) |
|---|---|---|---|---|---|---|
| Greater Heal 1 (2060) | 40 | 370 | 3 s | 819 to 920 | 40:45:844:5.10 | 869.5 (869.5) |
| Greater Heal 3 (10964) | 52 | 545 | 3 s | 1357 to 1515 | 52:57:1403:6.60 | 1436 (1422.8) |
| Greater Heal 5 (25314) | 60 | 710 | 3 s | 1893 to 2108 | 60:65:1960:8.10 | 1960 |
| Flash Heal 7 (10917) | 56 | 380 | 1.5 s | 778 to 914 | 56:61:825:4.20 | 841.8 |
| Renew 10 (25315) | 60 | 410 | instant | 830 over 15 s, 166 every 3 s | none | 830 |
| Prayer of Healing 5 (25316) | 60 | 1070 | 3 s | 646 to 681, the target's party within 40 yd | 60:69:649:1.60 | 649 |
| Power Word: Shield 10 (10901) | 60 | 500 | instant, 4 s cooldown | absorbs 950, 30 s; no second shield for 15 s | 60:65:928:4.30 | 928 |
| **Penance 1 (402174)** | 30 (talent) | **150** | 2 s channel, 12 s cooldown | "45 Holy damage to an enemy, or **260 healing** to an ally, **instantly and every 1 sec for 2 sec**" (3 bolts) | 30:39:252:0.87 | 3 x 259.8 = 780 |
| **Prayer of Mending 1 (401859)** | 40 (talent) | **210** | instant, 10 s cooldown | "heals them for **(172 + Healing x 0.429)**" on the next damage or direct heal, then jumps to a party or raid member within 20 yd "up to 5 times", 30 s after each jump; one target at a time per caster | coefficient 0.42899999 in the formula | 172 + 0.429 x healing per heal |

Prayer of Mending's tooltip is the **first coefficient confirmed on a Forever tooltip**: 0.429 = 1.5 / 3.5, the
guides' rule for an instant. That supports "cast time / 3.5" for the other heals but does not prove it for them.

### 1.3 Every rank (level-60 values)
Source: RankedBoost's priest downranking table, "Updated December 12, 2026", build 1.60.1 (B),
https://rankedboost.com/world-of-warcraft/forever/downranking/priest/ . The six rows I could compare with a tooltip
(Greater Heal 1, 3, 5; Flash Heal 7; Renew 10; Prayer of Healing 5) match to the point, so I treat the rest as
B+ (same table, same build). Learn levels agree with ConquestCapped's list (Dec 23, B),
https://conquestcapped.com/guides/wow-forever/wow-forever-priest-abilities/ .

| Spell | Rank: level learned / mana / base heal at 60 |
|---|---|
| Lesser Heal (2.5 s) | 1: 1 / 30 / 52 · 2: 4 / 45 / 98 · 3: 10 / 75 / 169 |
| Heal (3 s) | 1: 16 / 155 / 280 · 2: 22 / 205 / 390 · 3: 28 / 255 / 543 · 4: 34 / 305 / 674 |
| Greater Heal (3 s) | 1: 40 / 370 / 870 (T) · 2: 46 / 455 / 1128 · 3: 52 / 545 / 1436 (T) · 4: 58 / 655 / 1797 · 5: 60, book / 710 / 1960 (T) |
| Flash Heal (1.5 s) | 1: 20 / 125 / 204 · 2: 26 / 155 / 260 · 3: 32 / 185 / 325 · 4: 38 / 215 / 397 · 5: 44 / 265 / 524 · 6: 50 / 315 / 663 · 7: 56 / 380 / 842 (T) |
| Renew (instant, 15 s) | 1: 8 / 30 / 45 · 2: 14 / 65 / 75 · 3: 20 / 105 / 125 · 4: 26 / 140 / 160 · 5: 32 / 170 / 205 · 6: 38 / 205 / 270 · 7: 44 / 250 / 370 · 8: 50 / 305 / 510 · 9: 56 / 365 / 670 · 10: 60, book / 410 / 830 (T) |
| Prayer of Healing (3 s, per target) | 1: 30 / 410 / 185 · 2: 40 / 560 / 274 · 3: 50 / 770 / 413 · 4: 60 / 1030 / 583 · 5: 60, book / 1070 / 649 (T) |
| Power Word: Shield (instant) | absorbs 62 / 120 / 210 / 306 / 393 / 495 / 581 / 699 / 821 / 928 for ranks 1-10 learned at 6, 12, ... 54, 60 (A for the Dec 11/14 values, via notes 07). **Mana cost read only for rank 10: 500 (T).** Ranks 1-9: unknown in Forever |
| Penance (talent, ranks at 30 / 40 / 50 / 60) | rank 1: 150 mana, 3 x 260 (T). Ranks 2-4: 408 / 547 / 850 a bolt (B, wowcalc via notes 07). **Their mana costs: unknown in Forever** |
| Prayer of Mending (talent, ranks at 40 / 50 / 60) | rank 1: 210 mana, 172 a heal (T). Ranks 2-3: unknown in Forever |
| Holy Nova (talent, ranks at 20 / 28 / 36 / 44 / 52 / 60) | nothing read; 10.7% coefficient (B, ConquestCapped) |
| Lightwell (trainer, 40 / 50 / 60) | nothing read |
| Desperate Prayer | Dwarf quest spell (A): not his |
| Dark Sacrifice (undead quest, ranks at 20 / 30 / 40 / 50 / 60, id 1277324) | rank at 60: 1,640 health for 1,640 + Spirit mana (T, README). **Ranks are new (B, ConquestCapped): at 53 he has the level-50 rank, value not read** |

Forever added, against Classic: Penance, Prayer of Mending, Holy Binding (passive on Flash Heal), Litany of Light,
Lightwell and Divine Spirit as trainer spells. Nothing else new for healing was found in the three lists read.

### 1.4 Coefficients
| Spell | Coefficient | Grade | Source |
|---|---|---|---|
| Prayer of Mending | 0.429 per heal | **T** | tooltip 401859 |
| Greater Heal, Heal | 0.857 (3 / 3.5) | B | RankedBoost table; ConquestCapped stat page ("from the game's spell data where it shows them") |
| Flash Heal | 0.429 | B | same |
| Lesser Heal | 0.429 / 0.571 / 0.714 by rank (RankedBoost) or 0.714 (foreverchanges): the model uses 0.714 | B, two versions | notes 07 |
| Renew | 1.0 over the 15 s | B | same |
| Prayer of Healing | 0.286 per target | B | same |
| Power Word: Shield | 0.10 | B, odd, untested | ConquestCapped |
| Penance | **no Forever source**. The simulator measured that rank 3 keeps 0.95 of "its" coefficient, so one exists. Model: 2 s / 3.5 = 0.571 for the whole channel | ASSUMED | - |
| Holy Nova | 0.107 | B | ConquestCapped |
Low ranks: share kept = clamp((32 + the rank's last level - player level) / 20, 0.1, 1) (B-sim, measured; agent 01).
The base heal is not cut. At 60 the whole ranks are Greater Heal 2+, Flash Heal 5+, Renew 7+, Prayer of Healing 2+,
Prayer of Mending 1; Greater Heal 1 keeps 85%, Penance 1 keeps 55%, Heal 4 keeps 55%. At 55: Greater Heal 1+, Flash
Heal 4+, Renew 6+ are whole; Heal 4 keeps 80%.

---

## 2. Mana rules

| Rule | Forever statement | Grade |
|---|---|---|
| Spirit regeneration | 6.25 + Spirit/8 mana a second above 50 Spirit (= 12.5 + Spirit/4 per 2 s tick). Three things agree: the simulator's rule, DoubleZug's sheet (204 Spirit shows "158"), RankedBoost's measured 191 per 5 s at 256 Spirit | B-sim + two C checks; no Blizzard line |
| Five-second rule | Spirit regeneration stops for 5 s after a spell that costs mana | B (three guides); the trigger (cast end against cast start) is unsettled, notes 07 |
| Meditation 3/3 | 50% of Spirit regeneration continues while casting | T (README) |
| mp5 | never paused; 1 mp5 = 0.2 mana a second | B |
| Mana per Intellect | 15 | B (guides say "follows Classic", untested) |
| Crit per Intellect | 59.2 Intellect = 1% | B, same caveat |
| Crit heal | 1.5 x (measured 1.501 on 54 groups) | B-sim |
| Base mana with no Intellect | **unknown in Forever**. Model: 1,436 at 60, 1,250 at 55 | ASSUMED; it moves results by 1-2% |
| Inner Focus | next spell free, +25% crit, does not start the five-second rule; the cooldown starts when the buff is used. Cooldown length not read | B / B-sim. Model: one free top-rank cast a fight |
| Litany of Light 2/2 | a heal that differs from the previous one refunds 10% of its base cost (Method) or 20% (a comment in the simulator's code). Counted per spell, so two ranks of one heal are the same heal; Shield does not count; Flash, Lesser, Heal, Greater, Renew, Penance, Prayer of Healing and Prayer of Mending do | B against B-sim: **his tooltip decides**. 10% against 20% is worth 5% of total healing |
| Holy Binding | Flash Heal on someone else heals the priest for 50% of it, no threat | B (three guides + simulator) |
| Improved Healing 3/3 | 15% off Lesser Heal, Heal, Greater Heal, Penance, Prayer of Mending | B-sim for the list, B for 5% a rank |
| Spirit Tap | +100% Spirit and 50% regeneration while casting for 15 s after a kill that gives XP (T). **Not a healer's tool**: it needs his killing blow (or his Vampiric Embrace on the dying target), so it is worth nothing in a Holy dungeon run or a raid | T, my reading |
| Dark Sacrifice | 10 min cooldown; at 60: 1,640 health over 15 s for 1,640 + Spirit mana (about 1,950: more than a Major Mana Potion, on its own cooldown). His current rank's numbers: not read | T at 60 |
| Cannibalize | 7% of health and mana every 2 s for 10 s (35%), 2 min cooldown, humanoid or undead corpse | T (README). At 4,550 mana that is about 1,590 mana per use: 66 mana per 5 s averaged over the cooldown, more than a Greater Mageblood, for free, wherever a corpse and 10 quiet seconds exist (between pulls; not in a boss fight) |
| Mana potions and runes | Greater 700-900, Superior 900-1,500, Major 1,350-2,250; Dark Rune 900-1,500 for 600-1,000 health; two separate 2 min cooldowns | T (README) |

---

## 3. The model, in short

- **Per cast**: heal = (base at his level + coefficient x share kept x healing power) x talents; crit adds 50% of the
  crit chance; a share of each heal is counted as overheal (15% in the dungeon case, 25% in the raid case; 25% and 35%
  for Renew; half of every crit bonus). Mana = cost x talents - Litany refund on half the casts.
- **Per fight**: a small linear program. The priest splits the fight between every spell rank he has and standing
  idle; mana in = pool + regeneration while casting + potions, runes, Dark Sacrifice, one Inner Focus cast; idle time
  earns the paused half of Spirit regeneration after its first 5 s. Renew, Shield, Penance and Prayer of Mending are
  capped by their cooldowns and target counts. The answer is the most effective healing the fight allows.
- **Stat weights** are finite differences of that total (+10 of a stat), divided by the gain from +10 healing power.
  "Burst" is the same with unlimited mana: what a stat is worth when mana lasts the fight.
- **Assumed stat totals** (the addon does not sync them):
  (a) level 55, his gear: healing on gear 325 (OWN: the sum of the per-item healing the addon read on Dec 25),
  Intellect 220, Spirit 240 with his Divine Spirit, 2 mp5, base crit 1%, talents Meditation 3, Twin Disciplines 5,
  Holy to Spiritual Healing (no Penance, no Prayer of Mending, no Mental Strength). Result: healing power 385, crit
  9.7%, mana 4,550.
  (b) level 60 pre-raid: healing 553 and Spirit 272 are the level-60 Holy medians (B, RankedBoost, Dec 22-23), plus
  Divine Spirit 40; Intellect 270, 20 mp5 are ASSUMED; deep Holy 16/35. Result: healing power 563, crit 11.0%, mana
  5,891. No other raid buff is counted (Arcane Intellect, Mana Spring and Blessing of Wisdom values were not read).
- **Not in the model**: Prayer of Healing in the fight mix (it has its own table), Holy Nova, Lightwell, Inspiration's
  armor, Divine Aegis, Renew crits, haste, threat, movement.

---

## 4. Answers

### 4.1 Best spell and rank
**Tank healing at 55 (his talents assumed, no Penance or Prayer of Mending).** Greater Heal, and the rank barely
matters for mana: ranks 1, 2 and 3 give 3.86, 3.82 and 3.83 effective healing per mana (1,307 / 1,589 / 1,910 a
cast, 2.5 s with Divine Fury). Pick the rank by the size of the hole, not by efficiency. Heal 4 is 5% behind at 55
(3.66; 80% of its coefficient left) and is the natural second spell for Litany. Everything else costs more per
point: Renew 6-8 2.65-2.89, Flash Heal 4-6 2.61-2.64, Shield 9 about 1.84.
**Spot healing at 55.** Renew 6 (195 mana, 750 over 15 s) when the target can wait; Flash Heal 4 (204 mana, 613) or
6 (299 mana, 903) when it cannot. Flash Heal ranks 4-6 cost the same per point, so again choose by size.
**Tank healing at 60 (deep Holy).** Prayer of Mending on cooldown, then Greater Heal 2 or 3 (3.75 / 3.73 per mana)
as the filler and Greater Heal 5 (828 a second) only when the tank needs speed. Prayer of Mending rank 1 costs 157
mana after talents and heals 451 a jump at 563 healing power: **8.6 effective healing per mana if 4 of its 5 heals
land, 2.3 times Greater Heal** (T for cost, base and coefficient; B for the talents). Taking it out of the mix
costs 20% of total healing on a 5-minute fight.
**Spot healing at 60.** Renew 7 (222 mana, 1,068: about the same per mana as Greater Heal before crits when every tick lands, and the
best Renew rank at every healing power in the table), Flash Heal 5 (252 mana, 834) for speed. Flash Heal 7 is the
worst of the three whole Flash ranks per mana.
**With the hybrid build (Penance, Soul Warding).** Penance rank 1 is 7-8 effective healing per mana at 55 and 60
(150 mana before talents for about 1,095), and Shield 10 becomes 200 mana for about 1,240 absorbed (5.3 per mana;
A for the 60% discount, B for Improved Shield's 20%). On a 5-minute fight the hybrid with only rank-1 Penance comes
out 4% ahead of deep Holy with rank-1 Prayer of Mending in this model; that is inside the model's error, so the two
builds are level on mana and differ in what they are good at (shields and one target against bounces).

### 4.2 When downranking pays
- **For mana, almost never at his gear.** At 563 healing power Greater Heal 1-5 give 4.43 / 4.54 / 4.51 / 4.46 /
  4.41 raw healing per mana: a 3% spread. The gap opens with gear: at 1,000 healing power Greater Heal 2 beats rank
  5 by 10%, at 1,200 by 13%.
- **Never below the whole ranks**: at 60 that is Greater Heal 2, Flash Heal 5, Renew 7, Prayer of Healing 2. Greater
  Heal 1 (85% kept) is still within 2.5% of rank 2. **Heal 4 at 60 is 13% worse per mana than Greater Heal 2** and
  Heal 2 is 40% worse, so Method's "Heal rank 2 or 4 for low-mana spot heals" is wrong in Forever (B-sim rule). The
  simulator's own Litany cycle uses Heal 4 only as a "different spell".
- **It pays against overheal**: a 1,395 heal into a 1,400 hole wastes nothing where a 2,662 heal wastes half. That,
  not efficiency, is the reason to carry Greater Heal 1-3 on the bars.
- **It does not help Litany**: two ranks of one spell count as the same heal (B-sim).

### 4.3 Are Renew, Shield and Flash Heal worth their mana?
- **Renew: yes, as a weave.** Before crits it is as efficient as Greater Heal at 60 (rank 7) and 13% behind at 55
  (rank 6 against Greater Heal 1), it costs one global cooldown instead of 2.5 s, and it makes the next heal "different" for
  Litany. It loses when ticks overheal: at 35% waste it falls to 3.1 against 3.75. Top-rank Renew is never the best
  rank per mana.
- **Shield: no in deep Holy, yes with Soul Warding.** Without the talents it absorbs 1.9 per mana, half of Greater
  Heal: an emergency button only. With Soul Warding and Improved Shield it is 5.3 per mana and the best filler in
  the game after Penance and Prayer of Mending. Its 10% coefficient is B and untested; if the real number is higher
  the Shield only gets better.
- **Flash Heal: only for speed, or when he is hurt himself.** It gives a third less healing per mana than Greater Heal and,
  with Divine Fury making Greater Heal 2.5 s, it is also slower per second (612 against 828 at 60). With Holy Binding
  fully useful (he is missing health) Flash Heal 7 becomes 4.27 per mana and 1,027 a second: the best spell he has
  while a raid-wide hit is on him.
- **Prayer of Healing** (rank does not matter per mana): it matches Greater Heal per mana only with all 5 hurt
  (3.4 against 3.6) and beats it per second from 4 hurt (915 against 828 at 60). Inner Focus belongs on it (1,070
  mana saved).

### 4.4 Consumables: healing per silver (README Holy table, prices of Dec 25)
Buff items: extra effective healing per second on 5-minute fights, times the buff's length, times 40% of that time
spent in fights, per silver. Level 60 raid case; the level 55 dungeon case is in the output and ranks the same except
where noted.

| Item | Price | + healing a second over a fight | + burst a second | Healing per silver |
|---|---|---|---|---|
| Lesser Mana Oil (5 charges) | 14s | 12.4 | 7.7 | 3,190 |
| Lesser Mageblood Elixir | 3.5s | 4.2 | 0 | 1,720 |
| Lesser Wizard Oil (5 charges; not with the mana oil) | 11s | 4.3 | 6.2 | 1,400 |
| Lesser Cleric's Elixir | 8s | 5.4 | 7.7 | 965 |
| Sage's Tea | 10s | 11.8 | 17.0 | 850 |
| Greater Cleric's Elixir | 27s | 10.7 | 15.5 | 570 (the 20 extra healing over the Lesser: 400 per silver) |
| Wizard Oil | 55s | 6.4 | 9.3 | 420 |
| Bat Hachee | 9s | 4.1 | 0.8 | 330 |
| Greater Mageblood Elixir | 62s | 13.9 | 0 | 320 (over the Lesser: 240) |
| Wicked Smoothie | 17s | 6.8 | 1.9 | 290 |
| Elixir of Greater Intellect (no mage in the group) | 26s | 5.2 | 1.1 | 285 |
| Cleric's Elixir | 64s | 8.0 | 11.6 | 180 |
| Elixir of the Mongoose, if its 2% crit counts for heals | 30s | 1.5 | 4.5 | 74 |
| Flask of Distilled Wisdom | 15g | 23.2 | 0 | 45 |
| Elixir of the Owl / Whale / Sages (crit only) | 1g 25s | 1.5 | 4.5 | 18 |

Per use, when mana is the limit (one mana = 3.75 healing): Greater Mana Potion 2,780 healing for 1.6s (**1,740 per
silver**); Superior 4,180 for 31s (135; the 400 mana over a Greater costs 29s: 52 per silver); Major 6,260 for 84s
(75; the 1,000 mana over a Greater: 46 per silver); Dark Rune 4,180 for 1g 40s (30); Night Dragon's Breath 1,480,
free. Major Mender's Potion adds about 1,000 healing in its 30 s and costs the mana potion it displaces (6,750): the
README's "skip" stands.
What changes against the README's verdicts: nothing is reversed. The order is now measured: **oil, Lesser Mageblood,
Lesser Cleric's, Sage's Tea first; they cost 36 silver an hour together and give about 34 healing a second on a
fight**; Greater Cleric's and Greater Mageblood are the next step (about 78s more an hour for 15 more a second); the
flask and the crit elixirs are 10 to 100 times worse per silver. At 55 without Prayer of Mending the Wicked Smoothie
adds slightly more on a long mana-bound fight than Sage's Tea (6.5 against 5.7 a second) but costs 17s against 10s
and gives a ninth of the burst: Sage's Tea still wins.

### 4.5 Where the older weights hold and where they fail
Older (`priest-stat-weights.py`): mana runs out: Spirit 2.0, Intellect 1.6, 1 mp5 5.7; mana lasts: Spirit 0.25.

| Case (healing power = 1) | Spirit | Intellect | 1 mp5 | 1% crit |
|---|---|---|---|---|
| 55 dungeon, mana-bound, 2 / 5 / 8 min | 1.64 / 2.49 / 2.69 | 2.39 / 1.45 / 1.00 | 3.71 / 5.52 / 5.95 | 4.0 |
| 60 raid, deep Holy **without** Prayer of Mending, 5 min | 1.99 | 1.31 | 4.35 | 6.0 |
| 60 raid, deep Holy **with** Prayer of Mending, 2 / 5 / 8 min | 0.97 / 1.27 / 1.31 | 1.41 / 0.77 / 0.52 | 1.95 / 2.60 / 2.70 | 3.7 / 2.9 / 2.8 |
| 60 raid, same, no potion, rune or Dark Sacrifice, 5 min | 1.56 | 0.93 | 3.24 | 2.1 |
| 60 raid, hybrid (Penance 1, cheap shields), 5 min | 2.84 | 1.97 | 6.79 | 5.6 |
| Mana lasts (burst), 55 / 60 | 0.25 / 0.25 | 0.10 / 0.11-0.17 | 0 / 0 | 5.8 / 5.8-9.2 |

- **They hold** for a mana-bound 5-minute fight without Prayer of Mending: the model gives 2.0-2.5 / 1.3-1.45 /
  4.35-5.5 against 2.0 / 1.6 / 5.7. The "mana lasts" Spirit 0.25 is exact (it is Spiritual Guidance and nothing else).
- **They fail on fight length.** Intellect is a pool: worth 2.4 on a 2-minute fight and 1.0 on an 8-minute one. Spirit
  and mp5 go the other way (1.6 to 2.7; 3.7 to 6.0). One number per stat hides a factor of two.
- **They fail once Prayer of Mending is talented.** Each cast of it carries 5 x 0.429 = 2.1 of healing power for one
  global cooldown, so healing power becomes worth much more and every mana stat falls to about half: Spirit 1.3,
  Intellect 0.8, mp5 2.6 at 5 minutes. For a level-60 deep Holy raid set these are the numbers to use, not 2.0 / 1.6 / 5.7.
- **They fail when overheal is high**: at 40% waste on direct heals the mana weights drop by a third.
- **They are missing a crit weight**: 1% crit is worth 3-6 healing power mana-bound and 6-9 in burst, so the 2% crit
  elixir is about 8-12 healing power for 1g 25s, against Greater Cleric's 40 for 27s.
- **Which regime is he in?** The model's steady-need table: at 55 his mana never runs out at 100 healing a
  second, lasts 17 minutes at 150 and 3.4 minutes at 200; at 60 with Prayer of Mending it never runs out below about 300 and lasts 3.5
  minutes at 400 and 2.3 at 500. The simulator's Holy priest does 445 a second on a 3-minute 10-player fight
  (B-sim), which sits right on that edge. So: short dungeon pulls with a drink between are "mana lasts" (use the
  burst row); a long dungeon boss or a raid boss past 3 minutes is mana-bound. His own healing per second in dungeons
  is not recorded anywhere we hold: a meter reading would settle which row to use.
- The simulator's healer weights (Intellect 0.30, Spirit 0.25, mp5 0.60, agent 01) sit between the burst row and
  the Prayer of Mending row for a 2-3 minute fight with potions; they are consistent with this model for a fight where
  mana barely binds.

---

## Corrections to the README
1. **Prayer of Mending rank 1 is now T**: 210 mana, 172 + 0.429 x healing a heal, 10 s cooldown, up to 5 jumps. The
   README lists it only as a talent name. It is the most mana-efficient heal in the game on tooltip numbers.
2. **Penance rank 1 is now T**: 150 mana, three bolts of 260 (at once, +1 s, +2 s), 12 s cooldown. Notes 01 had "bolt
   count unchecked"; notes 07 had no cost.
3. **Section 6, stat priority**: "when it runs out, Spirit 2.0, Intellect 1.6, 1 mp5 5.7" is right only for a
   5-minute fight without Prayer of Mending. Replace it with the table in 4.5 (three fight lengths, with and without
   Prayer of Mending) and add a crit weight.
4. **Section 6, Litany of Light**: 10% is Method's number; the simulator's code comment says 20%, counted per spell
   (ranks do not count as different), and Shield does not trigger it. Mark it "10% or 20%, his tooltip decides".
5. **Section 2, Dark Sacrifice**: "1,640 health for 1,640 + Spirit" is the level-60 rank. The spell has ranks at
   20 / 30 / 40 / 50 / 60 (B), so his number at 53 is lower and not read.
6. **Section 1, low ranks**: the rule to use is the simulator's measured one (agent 01); with it Heal 4 is a real
   option until about 55 (80% kept) and dead at 60 (55%).
7. **Reading tooltips**: Wowhead prints scaling spells at their cap level, which is above 60 for the top ranks
   (section 1.1). Level-60 numbers: Greater Heal 5 = 1,960, Shield 10 = 928, Flash Heal 7 = 842, Prayer of Healing
   5 = 649. Notes 07's foreverchanges figures (1853-2067, 928) are the level-60 ones and are right.
8. **Holy consumable table**: verdicts stand; the order per silver is in 4.4. "Lesser Mageblood: best value there
   is" is second to Lesser Mana Oil (which he can keep on for 2.5 hours a bottle).
9. **"Holy tricks: no Renew before the tank has the pack"** is about threat and stays; add "Renew rank 6 at 53-55 and
   rank 7 at 60 are the efficient ranks, not the top rank".

## Open in-game checks (what only his client can settle)
1. **Character sheet at the trainer or in town, Holy spec, no buffs**: Intellect, Spirit, max mana, spell crit, bonus
   healing, mana regeneration (casting and not). With those five numbers the model's two assumed stat blocks become
   OWN, and max mana minus 15 x Intellect gives the base mana no source states.
2. **Trainer tooltips for Penance ranks 2-4 and Prayer of Mending ranks 2-3** (mana cost and heal). The model's
   break-even: a Penance rank is better per mana than Greater Heal while its cost is under about 445 (rank 2), 565
   (rank 3) or 825 (rank 4) mana. If a higher rank costs more than that, keep rank 1 on the bar for mana and do not
   pay the trainer for efficiency.
3. **Litany of Light tooltip**: 10% or 20%, and "base cost" or cost after talents.
4. **Prayer of Mending in the combat log**: 5 heals or 6 from one cast (is the first heal one of the five jumps)?
5. **One coefficient test**: Greater Heal 3's tooltip with and without the Charstone Dirk (116 healing): the
   difference divided by 116 should be 0.857 x 1.09 (Spiritual Healing) = 0.93 if the guides' rule holds. The same on
   Shield (0.10?) and Penance (unknown) fills the two gaps left.
6. **Inner Focus cooldown; Dark Sacrifice's tooltip at his level.**
7. **A healing meter on one dungeon run** (Details or Recount): his effective healing per second on bosses and his
   overheal share. That picks the row of the weights table and replaces the model's assumed 15% / 25%.
8. Whether Renew crits (one guide says it can); whether Twin Disciplines raises Prayer of Mending.

## Recommendations for Edgarr (best value first)
1. **Free, now: cast by size, not by habit.** Greater Heal ranks 1-3 cost the same per point healed; put all three
   on the bar and match the hole. Stop using Flash Heal as a filler (a third less healing per mana and slower per second
   than a 2.5 s Greater Heal); keep it for emergencies and for when he is hurt himself (Holy Binding).
2. **Free: Renew rank 6 now, rank 7 from 60, between two Greater Heals** (Litany refund on all three, B). Skip the
   top Renew rank when mana matters.
3. **Free: Cannibalize between pulls in humanoid or undead dungeons** (35% of his mana every 2 minutes, T) and Dark
   Sacrifice at the start of every boss.
4. **1.6s each: Greater Mana Potions are the potion to drink** (1,740 healing per silver; he holds 18). Superior and
   Major buy the last 400-1,000 mana at 46-52 healing per silver: hard bosses only. Dark Runes at 30 per silver: raids only.
5. **36 silver an hour: Lesser Mana Oil, Lesser Mageblood, Lesser Cleric's, Sage's Tea** in that order of value; he
   already holds the oil (5 bottles), the Mageblood (5) and the tea (15). From 55 swap in Greater Cleric's (27s) before
   Greater Mageblood (62s). Do not buy the crit elixirs or the flask for healing at his gold.
6. **Talents: before paying for a rank of Penance or Prayer of Mending, read its mana cost at the trainer** (check
   2). Rank 1 of either is already the cheapest healing he can cast (7-8.6 per mana against 3.8 for Greater Heal), so
   a dungeon build with Penance is worth taking at 53 on rank 1 alone, and Prayer of Mending is worth the 31st Holy
   point as soon as he can reach it. I do not know his talents: ask before advising points.
7. **Gear weights for `gear.py`**: keep the two profiles but (a) use the fight-length table in 4.5, (b) halve the
   mana weights for a level-60 deep Holy set with Prayer of Mending (Spirit 1.3, Intellect 0.8, mp5 2.6, 1% crit 3),
   (c) keep Spirit 2.5, Intellect 1.45, mp5 5.5 for long dungeon bosses while leveling without Prayer of Mending, and
   Spirit 0.25, Intellect 0.1 for ordinary pulls.
8. **At 60, Heal is dead and Greater Heal 2 / Flash Heal 5 / Renew 7 are the lowest ranks worth a bar slot.**

---

## Model output (`python model/heal_model.py`, Dec 25, 2026)
Columns of the spell tables: "heal" is the raw average cast with talents, "eff." after the assumed overheal and
with crits, "per mana" and "per sec" are of the effective number. Stat weights are in healing-power equivalents.

```
# heal_model.py output (WoW: Forever priest healing model, Dec 25, 2026)

Assumed stat totals (not synced by the addon):
  (a) level 55, current gear: {'level': 55, 'heal': 325.0, 'int': 220.0, 'spirit': 240.0, 'mp5': 2.0, 'crit_extra': 0.0, 'base_mana': 1250.0}
  (b) level 60, pre-raid:     {'level': 60, 'heal': 485.0, 'int': 270.0, 'spirit': 312.0, 'mp5': 20.0, 'crit_extra': 0.0, 'base_mana': 1436.0}
  Not modelled for want of a number: Prayer of Mending ranks 2-3 (learned at 50 and 60 (B); values and costs not read); Penance ranks 2-4 (408 / 547 / 850 a bolt (B, wowcalc); mana costs not read); Holy Nova (ranks at 20/28/36/44/52/60 (B); values and cost not read; coefficient 10.7% (B)); Lightwell (trainer spell at 40/50/60 in Forever (B); nothing read); Desperate Prayer (Dwarf quest spell (A): not available to an Undead priest); Power Word: Shield ranks 1-8 (absorb 62/120/210/306/393/495/581/699 (A); mana costs not read)

### (a) Level 55 dungeon, every rank he has (overheal 15% direct, 25% Renew, 10% Shield)
healing power 385, crit 9.7%, mana 4550, regen casting 93 mp5 / idle 183 mp5
spell                    lvl coef kept   mana  cast   heal   eff. per mana per sec
Lesser Heal 1              1      0.10     24   2.5     87     76     3.16      30
Lesser Heal 2              4      0.10     36   2.5    137    120     3.32      48
Lesser Heal 3             10      0.10     60   2.5    214    187     3.12      75
Heal 1                    16      0.10    124   2.5    341    298     2.41     119
Heal 2                    22      0.20    164   2.5    497    435     2.65     174
Heal 3                    28      0.50    204   2.5    772    675     3.31     270
Heal 4                    34      0.80    244   2.5   1022    894     3.66     358
Greater Heal 1            40      1.00    296   2.5   1307   1143     3.86     457
Greater Heal 2            46      1.00    364   2.5   1589   1389     3.82     556
Greater Heal 3            52      1.00    436   2.5   1910   1670     3.83     668
Flash Heal 1              20      0.10    119   1.5    240    210     1.77     140
Flash Heal 2              26      0.40    147   1.5    355    311     2.11     207
Flash Heal 3              32      0.70    176   1.5    480    420     2.39     280
Flash Heal 4              38      1.00    204   1.5    613    536     2.62     357
Flash Heal 5              44      1.00    252   1.5    751    657     2.61     438
Flash Heal 6              50      1.00    299   1.5    903    789     2.64     526
Renew 1                    8      0.10     28   1.5     96     72     2.51      48
Renew 2                   14      0.10     62   1.5    130     97     1.58      65
Renew 3                   20      0.10    100   1.5    187    140     1.41      94
Renew 4                   26      0.40    133   1.5    359    270     2.03     180
Renew 5                   32      0.70    162   1.5    543    407     2.52     272
Renew 6                   38      1.00    195   1.5    750    562     2.89     375
Renew 7                   44      1.00    238   1.5    864    648     2.73     432
Renew 8                   50      1.00    290   1.5   1024    768     2.65     512
Prayer of Healing 1       30      0.80    390   3.0    298    260     0.67      87  per target
Prayer of Healing 2       40      1.00    532   3.0    419    366     0.69     122  per target
Prayer of Healing 3       50      1.00    732   3.0    570    499     0.68     166  per target
Power Word: Shield 9      54      1.00    442   1.5    902    812     1.84     541
Penance 1                 30      0.80    120   2.0   1094    956     7.97     478  (talent not taken in this build)
Prayer of Mending 1       40      1.00    168   1.5    368   1250     7.44     833  (talent not taken in this build)  5 heals, 80% of them counted

### (b) Level 60 raid, deep Holy 16/35 (overheal 25% direct, 35% Renew, 15% Shield)
healing power 563, crit 11.0%, mana 5891, regen casting 133 mp5 / idle 246 mp5
spell                    lvl coef kept   mana  cast   heal   eff. per mana per sec
Lesser Heal 1              1      0.10     24   2.5    100     78     3.26      31
Lesser Heal 2              4      0.10     36   2.5    151    117     3.25      47
Lesser Heal 3             10      0.10     60   2.5    228    177     2.95      71
Heal 1                    16      0.10    124   2.5    358    278     2.24     111
Heal 2                    22      0.10    164   2.5    478    371     2.26     149
Heal 3                    28      0.25    204   2.5    723    562     2.76     225
Heal 4                    34      0.55    244   2.5   1024    796     3.26     318
Greater Heal 1            40      0.85    296   2.5   1395   1085     3.66     434
Greater Heal 2            46      1.00    364   2.5   1755   1365     3.75     546
Greater Heal 3            52      1.00    436   2.5   2091   1626     3.73     650
Greater Heal 4            58      1.00    524   2.5   2485   1932     3.69     773
Greater Heal 5            60      1.00    568   2.5   2662   2070     3.64     828
Flash Heal 1              20      0.10    119   1.5    249    193     1.63     129
Flash Heal 2              26      0.15    147   1.5    323    251     1.70     167
Flash Heal 3              32      0.45    176   1.5    473    368     2.09     245
Flash Heal 4              38      0.75    204   1.5    630    490     2.40     327
Flash Heal 5              44      1.00    252   1.5    834    649     2.58     433
Flash Heal 6              50      1.00    299   1.5    986    767     2.56     511
Flash Heal 7              56      1.00    361   1.5   1181    918     2.54     612
Renew 1                    8      0.10     27   1.5    116     75     2.82      50
Renew 2                   14      0.10     58   1.5    150     98     1.69      65
Renew 3                   20      0.10     93   1.5    207    135     1.44      90
Renew 4                   26      0.15    125   1.5    280    182     1.46     121
Renew 5                   32      0.45    151   1.5    525    341     2.25     227
Renew 6                   38      0.75    182   1.5    792    515     2.82     343
Renew 7                   44      1.00    222   1.5   1068    694     3.12     463
Renew 8                   50      1.00    271   1.5   1228    798     2.94     532
Renew 9                   56      1.00    325   1.5   1411    917     2.82     612
Renew 10                  60      1.00    365   1.5   1594   1036     2.84     691
Prayer of Healing 1       30      0.55    390   3.0    298    232     0.60      77  per target
Prayer of Healing 2       40      1.00    532   3.0    474    369     0.69     123  per target
Prayer of Healing 3       50      1.00    732   3.0    626    486     0.67     162  per target
Prayer of Healing 4       60      1.00    978   3.0    811    631     0.64     210  per target
Prayer of Healing 5       60      1.00   1016   3.0    883    687     0.68     229  per target
Power Word: Shield 9      54      1.00    415   1.5    921    783     1.88     522
Power Word: Shield 10     60      1.00    470   1.5   1034    878     1.87     586
Penance 1                 30      0.55    120   2.0   1095    851     7.09     426  (talent not taken in this build)
Prayer of Mending 1       40      1.00    157   1.5    451   1352     8.60     901  5 heals, 80% of them counted

### (b2) Level 60, hybrid 21/30 (Penance, Soul Warding)
healing power 563, crit 11.0%, mana 5891, regen casting 133 mp5 / idle 246 mp5
spell                    lvl coef kept   mana  cast   heal   eff. per mana per sec
Lesser Heal 1              1      0.10     24   2.5    100     78     3.26      31
Lesser Heal 2              4      0.10     36   2.5    151    117     3.25      47
Lesser Heal 3             10      0.10     60   2.5    228    177     2.95      71
Heal 1                    16      0.10    124   2.5    358    278     2.24     111
Heal 2                    22      0.10    164   2.5    478    371     2.26     149
Heal 3                    28      0.25    204   2.5    723    562     2.76     225
Heal 4                    34      0.55    244   2.5   1024    796     3.26     318
Greater Heal 1            40      0.85    296   2.5   1395   1085     3.66     434
Greater Heal 2            46      1.00    364   2.5   1755   1365     3.75     546
Greater Heal 3            52      1.00    436   2.5   2091   1626     3.73     650
Greater Heal 4            58      1.00    524   2.5   2485   1932     3.69     773
Greater Heal 5            60      1.00    568   2.5   2662   2070     3.64     828
Flash Heal 1              20      0.10    119   1.5    249    193     1.63     129
Flash Heal 2              26      0.15    147   1.5    323    251     1.70     167
Flash Heal 3              32      0.45    176   1.5    473    368     2.09     245
Flash Heal 4              38      0.75    204   1.5    630    490     2.40     327
Flash Heal 5              44      1.00    252   1.5    834    649     2.58     433
Flash Heal 6              50      1.00    299   1.5    986    767     2.56     511
Flash Heal 7              56      1.00    361   1.5   1181    918     2.54     612
Renew 1                    8      0.10     28   1.5    116     75     2.64      50
Renew 2                   14      0.10     62   1.5    150     98     1.58      65
Renew 3                   20      0.10    100   1.5    207    135     1.35      90
Renew 4                   26      0.15    133   1.5    280    182     1.37     121
Renew 5                   32      0.45    162   1.5    525    341     2.11     227
Renew 6                   38      0.75    195   1.5    792    515     2.64     343
Renew 7                   44      1.00    238   1.5   1068    694     2.92     463
Renew 8                   50      1.00    290   1.5   1228    798     2.75     532
Renew 9                   56      1.00    347   1.5   1411    917     2.65     612
Renew 10                  60      1.00    390   1.5   1594   1036     2.66     691
Prayer of Healing 1       30      0.55    390   3.0    298    232     0.60      77  per target
Prayer of Healing 2       40      1.00    532   3.0    474    369     0.69     123  per target
Prayer of Healing 3       50      1.00    732   3.0    626    486     0.67     162  per target
Prayer of Healing 4       60      1.00    978   3.0    811    631     0.64     210  per target
Prayer of Healing 5       60      1.00   1016   3.0    883    687     0.68     229  per target
Power Word: Shield 9      54      1.00    177   1.5   1105    940     5.31     626
Power Word: Shield 10     60      1.00    200   1.5   1240   1054     5.27     703
Penance 1                 30      0.55    120   2.0   1095    851     7.09     426
Prayer of Mending 1       40      1.00    168   1.5    451   1352     8.05     901  (talent not taken in this build)  5 heals, 80% of them counted

### (a) Level 55 dungeon: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    32501     271   7973      3.86    1.64  2.39  3.71     4.0   Greater Heal 1 59%, (idle) 41%
   5 m  mana    54618     182  12508      3.86    2.49  1.45  5.52     4.0   (idle) 60%, Greater Heal 1 40%
   8 m  mana    81039     169  18242      3.86    2.69  1.00  5.95     4.0   (idle) 63%, Greater Heal 1 37%
 burst  time              668                     0.25  0.10  0.00     5.8   (mana ignored: the weights when mana lasts)

### (a2) Level 55 dungeon with Penance rank 1 talented: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    37107     309   7973      3.86    1.54  2.29  3.55     4.4   Greater Heal 1 50%, (idle) 33%, Penance 1 17%
   5 m  mana    66133     220  12508      3.86    2.29  1.37  5.17     4.5   (idle) 53%, Greater Heal 1 31%, Penance 1 17%
   8 m  mana    99464     207  18242      3.86    2.46  0.95  5.55     4.6   (idle) 55%, Greater Heal 1 28%, Penance 1 17%
 burst  time              668                     0.25  0.10  0.00     5.8   (mana ignored: the weights when mana lasts)

### (a3) Level 55 dungeon with Prayer of Mending rank 1 talented: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    39678     331   7973      3.86    1.13  1.50  2.34     1.9   Greater Heal 1 45%, (idle) 40%, Prayer of Mending 1 15%
   5 m  mana    72562     242  12508      3.86    1.45  0.76  2.96     1.4   (idle) 59%, Greater Heal 1 26%, Prayer of Mending 1 15%
   8 m  mana   109750     229  18242      3.86    1.51  0.50  3.08     1.3   (idle) 62%, Greater Heal 1 23%, Prayer of Mending 1 15%
 burst  time              693                     0.25  0.06  0.00     3.7   (mana ignored: the weights when mana lasts)

### (b) Level 60 raid, deep Holy: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    64989     542  14748      3.75    0.97  1.41  1.95     3.7   Greater Heal 2 74%, Prayer of Mending 1 15%, (idle) 11%
   5 m  mana   112614     375  22540      3.75    1.27  0.77  2.60     2.9   Greater Heal 2 44%, (idle) 41%, Prayer of Mending 1 15%
   8 m  mana   170678     356  33333      3.75    1.31  0.52  2.70     2.8   (idle) 45%, Greater Heal 2 40%, Prayer of Mending 1 15%
 burst  time              839                     0.25  0.11  0.00     5.8   (mana ignored: the weights when mana lasts)

### (b2) Level 60 raid, hybrid: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    66769     556  14748      3.75    1.56  2.62  3.65     5.8   Greater Heal 2 50%, Power Word: Shield 10 30%, Penance 1 17%, (idle) 3%
   5 m  mana   117064     390  22540      3.75    2.84  1.97  6.79     5.6   (idle) 33%, Power Word: Shield 10 30%, Greater Heal 2 20%, Penance 1 17%
   8 m  mana   177797     370  33333      3.75    3.13  1.41  7.57     5.6   (idle) 37%, Power Word: Shield 10 30%, Penance 1 17%, Greater Heal 2 16%
 burst  time              828                     0.25  0.17  0.00     9.2   (mana ignored: the weights when mana lasts)

### (b3) Level 60 raid, deep Holy, no potion, rune or Dark Sacrifice: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    45289     377   9086      3.75    1.22  1.83  2.59     2.9   Greater Heal 2 44%, (idle) 41%, Prayer of Mending 1 15%
   5 m  mana    82475     275  13878      3.75    1.56  0.93  3.24     2.1   (idle) 59%, Greater Heal 2 26%, Prayer of Mending 1 15%
   8 m  mana   119662     249  18671      3.75    1.68  0.63  3.46     1.8   (idle) 64%, Greater Heal 2 21%, Prayer of Mending 1 15%
 burst  time              839                     0.25  0.11  0.00     5.8   (mana ignored: the weights when mana lasts)

### (a) Level 55 dungeon: how long mana lasts at a steady healing need
need/s    lasts   cheapest mix that meets it
   100  60+ min   (idle) 70%, Greater Heal 1 30%
   150   16.6 m   (idle) 67%, Greater Heal 1 33%
   200    3.4 m   (idle) 56%, Greater Heal 1 44%
   250    2.3 m   Greater Heal 1 55%, (idle) 45%
   300    1.7 m   Greater Heal 1 66%, (idle) 34%
   400    1.1 m   Greater Heal 1 87%, (idle) 13%

### (b) Level 60 raid, deep Holy: how long mana lasts at a steady healing need
need/s    lasts   cheapest mix that meets it
   200  60+ min   (idle) 54%, Greater Heal 2 31%, Prayer of Mending 1 15%
   300  60+ min   (idle) 54%, Greater Heal 2 31%, Prayer of Mending 1 15%
   400    3.5 m   Greater Heal 2 48%, (idle) 37%, Prayer of Mending 1 15%
   500    2.3 m   Greater Heal 2 67%, (idle) 18%, Prayer of Mending 1 15%
   600    1.7 m   Greater Heal 2 84%, Prayer of Mending 1 15%, Greater Heal 3 1%
   800    1.1 m   Greater Heal 4 71%, Prayer of Mending 1 15%, Greater Heal 5 14%

### (a) Level 55: Prayer of Healing 3 against Greater Heal 3 (3.83 per mana, 668 per second)
hurt in the group   heal per mana per sec
                1    499     0.68     166
                2    997     1.36     332
                3   1496     2.04     499
                4   1994     2.73     665
                5   2493     3.41     831

### (b) Level 60: Prayer of Healing 5 against Greater Heal 5 (3.64 per mana, 828 per second)
hurt in the group   heal per mana per sec
                1    687     0.68     229
                2   1373     1.35     458
                3   2060     2.03     687
                4   2746     2.70     915
                5   3433     3.38    1144

### (b) Level 60: Prayer of Healing 2 against Greater Heal 5 (3.64 per mana, 828 per second)
hurt in the group   heal per mana per sec
                1    369     0.69     123
                2    737     1.39     246
                3   1106     2.08     369
                4   1475     2.77     492
                5   1843     3.47     614

### (a) Level 55 dungeon: what each consumable adds (5-minute fights, 40% of the buff's time in fights)
baseline: 182 healing a second over the fight (mana-limited), burst 668 a second; one more mana is worth 3.86 healing
item                                            price +heal/s fight +burst/s healing per silver
Lesser Mana Oil, 5 charges                      14.0s           9.9      6.5               2540
Lesser Mageblood Elixir                          3.5s           4.3      0.0               1771
Lesser Wizard Oil, 5 charges                    11.0s           2.1      5.2                681
Lesser Cleric's Elixir                           8.0s           2.6      6.5                468
Sage's Tea (Well Fed)                           10.0s           5.7     14.4                412
Greater Mageblood Elixir (55)                   62.0s          14.3      0.0                333
Bat Hachee (Well Fed)                            9.0s           3.8      0.6                301
Greater Cleric's Elixir (55)                    27.0s           5.2     13.1                278
Wicked Smoothie (Well Fed)                      17.0s           6.5      1.6                274
Elixir of Greater Intellect, no mage            26.0s           4.7      0.8                261
Wizard Oil, 5 charges                           55.0s           3.1      7.8                204
Cleric's Elixir                                 64.0s           3.9      9.8                 88
Elixir of the Mongoose: 2% crit if it counts    30.0s           1.0      3.8                 50
Flask of Distilled Wisdom                      1500.0s          23.9      0.0                 46
Elixir of the Sages etc: 2% crit only          125.0s           1.0      3.8                 12
per use (one fight)                             price      +healing          healing per silver
Greater Mana Potion (700-900)                    1.6s          2870                        1794
Superior Mana Potion (900-1500)                 31.0s          4304                         139
Major Mana Potion (1350-2250)                   84.0s          6457                          77
Dark Rune (900-1500, costs health)             140.0s          4304                          31
Night Dragon's Breath (394-456)                  0.0s          1525                        free
Major Mender s Potion (+88 for 30 s)            50.0s           862                          17   and it costs the mana potion it replaces: -4634 healing when mana-limited

### (b) Level 60 raid: what each consumable adds (5-minute fights, 40% of the buff's time in fights)
baseline: 375 healing a second over the fight (mana-limited), burst 839 a second; one more mana is worth 3.75 healing
item                                            price +heal/s fight +burst/s healing per silver
Lesser Mana Oil, 5 charges                      14.0s          12.4      7.7               3187
Lesser Mageblood Elixir                          3.5s           4.2      0.0               1718
Lesser Wizard Oil, 5 charges                    11.0s           4.3      6.2               1404
Lesser Cleric's Elixir                           8.0s           5.4      7.7                965
Sage's Tea (Well Fed)                           10.0s          11.8     17.0                849
Greater Cleric's Elixir (55)                    27.0s          10.7     15.5                572
Wizard Oil, 5 charges                           55.0s           6.4      9.3                421
Bat Hachee (Well Fed)                            9.0s           4.1      0.8                330
Greater Mageblood Elixir (55)                   62.0s          13.9      0.0                323
Wicked Smoothie (Well Fed)                      17.0s           6.8      1.9                288
Elixir of Greater Intellect, no mage            26.0s           5.2      1.1                285
Cleric's Elixir                                 64.0s           8.0     11.6                181
Elixir of the Mongoose: 2% crit if it counts    30.0s           1.5      4.5                 74
Flask of Distilled Wisdom                      1500.0s          23.2      0.0                 45
Elixir of the Sages etc: 2% crit only          125.0s           1.5      4.5                 18
per use (one fight)                             price      +healing          healing per silver
Greater Mana Potion (700-900)                    1.6s          2784                        1740
Superior Mana Potion (900-1500)                 31.0s          4175                         135
Major Mana Potion (1350-2250)                   84.0s          6263                          75
Dark Rune (900-1500, costs health)             140.0s          4175                          30
Night Dragon's Breath (394-456)                  0.0s          1479                        free
Major Mender s Potion (+88 for 30 s)            50.0s          1022                          20   and it costs the mana potion it replaces: -6750 healing when mana-limited

### Our older weights (priest-stat-weights.py) against this model
older, mana runs out: Spirit 2.0, Intellect 1.6, 1 mp5 5.7; older, mana lasts: Spirit 0.25
55 dungeon  2 min (mana-limited): Spirit 1.64, Int 2.39, mp5 3.71, 1% crit 4.0
55 dungeon  5 min (mana-limited): Spirit 2.49, Int 1.45, mp5 5.52, 1% crit 4.0
55 dungeon  8 min (mana-limited): Spirit 2.69, Int 1.00, mp5 5.95, 1% crit 4.0
60 raid     2 min (mana-limited): Spirit 0.97, Int 1.41, mp5 1.95, 1% crit 3.7
60 raid     5 min (mana-limited): Spirit 1.27, Int 0.77, mp5 2.60, 1% crit 2.9
60 raid     8 min (mana-limited): Spirit 1.31, Int 0.52, mp5 2.70, 1% crit 2.8

### Sensitivity: what the unknowns move (level 60 raid, 5 minutes)
baseline (deep Holy, Litany 10%, half the casts alternate) healing  112614 ( +0.0%)  Spirit 1.27 Int 0.77 mp5 2.60
Litany of Light refunds 20% (the simulator's comment)      healing  118213 ( +5.0%)  Spirit 1.28 Int 0.79 mp5 2.66
every cast alternates (Litany on all)                      healing  118213 ( +5.0%)  Spirit 1.28 Int 0.79 mp5 2.66
no Litany at all                                           healing  107629 ( -4.4%)  Spirit 1.26 Int 0.75 mp5 2.54
deep Holy without Prayer of Mending                        healing   90237 (-19.9%)  Spirit 1.99 Int 1.31 mp5 4.35
Prayer of Mending: only 3 of 5 heals count                 healing  102473 ( -9.0%)  Spirit 1.42 Int 0.88 mp5 2.99
hybrid 21/30 (Penance 1, Soul Warding shields)             healing  117064 ( +4.0%)  Spirit 2.84 Int 1.97 mp5 6.79
no runes                                                   healing  104264 ( -7.4%)  Spirit 1.35 Int 0.81 mp5 2.75
no potions, no runes, no Dark Sacrifice                    healing   84946 (-24.6%)  Spirit 1.53 Int 0.91 mp5 3.18
Spirit constant 13 instead of 12.5 per tick                healing  112771 ( +0.1%)  Spirit 1.27 Int 0.77 mp5 2.59
base mana 1,000 instead of 1,436                           healing  111097 ( -1.3%)  Spirit 1.28 Int 0.77 mp5 2.62
overheal 40% on direct heals instead of 25%                healing   91898 (-18.4%)  Spirit 1.01 Int 0.54 mp5 1.92
idle blocks of 20 s (more time outside the rule)           healing  114952 ( +2.1%)  Spirit 1.29 Int 0.73 mp5 2.47

### Downranking: healing per mana by rank and healing power (level 60, deep Holy talents, raw heal)
rank             heal at 563    300    563    800   1000   1200
Greater Heal 1          1395   3.77   4.43   5.03   5.54   6.04
Greater Heal 2          1755   3.90   4.54   5.11   5.59   6.08
Greater Heal 3          2091   3.98   4.51   4.99   5.40   5.80
Greater Heal 4          2485   4.02   4.46   4.86   5.20   5.53
Greater Heal 5          2662   4.00   4.41   4.78   5.09   5.40
Flash Heal 4             630   2.50   2.93   3.32   3.64   3.97
Flash Heal 5             834   2.68   3.15   3.57   3.92   4.27
Flash Heal 6             986   2.74   3.13   3.48   3.78   4.08
Flash Heal 7            1181   2.78   3.11   3.40   3.65   3.89
Renew 6                  792   2.94   4.11   5.17   6.06   6.95
Renew 7                 1068   3.26   4.54   5.70   6.67   7.65
Renew 8                 1228   3.23   4.28   5.23   6.03   6.83
Renew 9                 1411   3.24   4.11   4.90   5.57   6.24
Renew 10                1594   3.36   4.14   4.84   5.43   6.03
Heal 4                  1024   3.43   3.95   4.42   4.82   5.21

### Flash Heal with Holy Binding (half of it also heals him, if he is hurt), level 60, 25% overheal
Greater Heal 5: 3.64 per mana, 828 per second, 2.5 s cast
Flash Heal 7, self-heal 0% useful: 2.54 per mana, 612 per second
Flash Heal 7, self-heal 50% useful: 3.41 per mana, 820 per second
Flash Heal 7, self-heal 100% useful: 4.27 per mana, 1027 per second

### Penance ranks 2-4: the mana cost at which each stops beating Greater Heal per mana (level 60)
Greater Heal 5: 3.64 effective healing per mana
Penance 1:  1095 a cast (  851 effective) in 2 s; beats Greater Heal per mana while its cost before talents is under   275 mana  (tooltip: 150)
Penance 2:  1769 a cast ( 1376 effective) in 2 s; beats Greater Heal per mana while its cost before talents is under   444 mana  (cost not read)
Penance 3:  2246 a cast ( 1747 effective) in 2 s; beats Greater Heal per mana while its cost before talents is under   564 mana  (cost not read)
Penance 4:  3287 a cast ( 2556 effective) in 2 s; beats Greater Heal per mana while its cost before talents is under   825 mana  (cost not read)
```

## Sources
- Tooltips (T): https://nether.wowhead.com/forever/tooltip/spell/2060 , /10964 , /25314 , /10917 , /25315 , /25316 ,
  /10901 , /402174 , /401859 (stored copies of Oct 7 to Dec 9, 2026; the two talent spells undated).
- RankedBoost, Priest Downranking in WoW Forever (Dec 12, 2026): https://rankedboost.com/world-of-warcraft/forever/downranking/priest/
- ConquestCapped, Priest Abilities and Spells by Level (Dec 23, 2026): https://conquestcapped.com/guides/wow-forever/wow-forever-priest-abilities/
- warcraft.wiki.gg, Priest abilities (Forever), revision of Nov 3, 2026: https://warcraft.wiki.gg/wiki/Priest_abilities_(Forever)
- metaforge spell list (names only, no numbers): https://metaforge.app/wow-forever/database/spells?sub=Priest+-+Holy
- In the repository: `research/priest/README.md`, `notes-2026-12-25/01-holy-guides.md`, `07-mechanics.md`,
  `notes-2026-12-25-minmax/01-build-sheets.md` (the simulator's rules), `/mnt/project-files/analysis/priest-stat-weights.py`.
