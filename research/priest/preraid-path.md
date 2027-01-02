# Pre-raid healing gear for Edgarr: one set, judged on boss fights (Dec 28, 2026)

Asked by Andrew, Dec 28 2:05-2:40 am Phoenix: "i only care about healing dungeons and getting pre raid", "i thought
bad hat was pre raid BiS", and after logging out fully buffed: "i don't want to be swapping gear between 'this is
good for bosses' and 'this is good for trash'. i just want the best overall gear (which will be the one based on boss
fights) ... there are tons of guides online covering pre raid BiS and stat calcs".

Inputs: his logout save (Dec 28 09:37 UTC: level 54, 8g 41s, gear below), ten published Forever pre-raid lists and
four Forever stat pages (section 2), our healing model on his own stats (section 3). Scripts and outputs: `preraid/`.

## 1. Answers

- **Bad Hat is the right head.** On boss fights it ties the 225g+ Mooncloth Circlet and the T0.5 Virtuous Crown
  (66.8 / 66.9 / 64.9 points, section 3 weights). Three lists name it as the runner-up (Timesaver 90%, ConquestCapped,
  wowforeverbislist). The Mystical Headwrap of Healing suggested at 2 am loses 2.0% healing on a 5-minute boss and
  2.6% on a 2-minute one. It was wrong.
- **Do not wear the Duskwoven Branch of Magic.** It loses to the Lapidis Tankard he wears in every fight that runs his
  mana down: -1.1% on a 2-minute boss, -1.2% on a 5-minute boss. It wins only when mana never matters (+0.6%).
- **Do not buy Councillor's Pants of Healing.** Against the Earthenweave Leggings he now wears (with their kit) it is
  -0.1% on a 2-minute boss and -0.6% on a 5-minute one. His leggings stay.
- Both bad calls came from one rule we used last night, "judge dungeon gear on healing first, mana lasts". That rule
  was wrong: even a 45-second all-out pull empties his 4,400 mana (section 3), so Spirit and Intellect count in every
  hard fight. The rule is retired; `gear.py` now ranks with one boss-fight weighting at every level.
- **Gold: 8g 41s, keep 4g 68s for the 56 trainer, so about 3g 70s is free. Best use: keep it.** An Obsidian Band of
  the Elder (about 1.54g) in place of Bloodmaster's Ring is +0.7% on a 5-minute boss, but two free Blackrock Depths
  quest rings beat it on his first BRD trip: Lagrave's Seal (The Last Element: 8 healing, 7 Int, 7 Spirit; 19.8 points
  against the band's 17.7 and Bloodmaster's 12.8) and Eye of Orgrimmar (The Princess Saved?: 22.4). Buy the band only if
  BRD is days away. (Corrected Dec 28 10:15 UTC, from the dungeon plan thread.)

## 2. What the published lists agree on

Ten Forever lists read Dec 27-28 (stored copies dated Dec 14 to Dec 27; Method's page refused the fetcher, so its row
is the Dec 16 read in `notes-2026-12-25/05-healer-gear.md`): Method (Dec 16), Icy Veins full and affordable (Dec 14),
ConquestCapped BiS and realistic (Dec 23), Timesaver (Dec 21, rescored Dec 26), RankedBoost (Dec 15-19),
wowforever.be (Dec 24), wowbuildsforever.com (Dec 16), mythicsim.com (Dec 27, simulated HPS, Human), foreverwow.gg
(Dec 25), wowforeverbislist.com (Dec 26, WoWSims weights). Warcraft Tavern's Holy guide is pre-launch (Oct 15 patch)
and has no list: not counted. Classic lists are not used.

| Slot | Named most often (lists) | Free or cheap pick most lists accept | Boss-fight points (sec. 3) |
|---|---|---|---|
| Head | Virtuous Crown, T0.5 (5); Mooncloth Circlet (3) | Bad Hat (3 as runner-up); Devout Crown (2) | Bad Hat 66.8 = Circlet 66.9 = Virtuous Crown 64.9 |
| Neck | Animated Chain Necklace (7) | same | 40.4 (Glowing Eye 25.5) |
| Shoulder | Mooncloth Shoulders, 210g (4) | Mantle of the Scarlet Crusade (5), Mantle of Lost Hope (4) | Lost Hope 41.6, Scarlet 40.3 (Earthenweave 38.7) |
| Back | Hide of the Wild, 172g (all 10) | Drape of Recovery, 75 Reals (4); Cloak of the Cosmos (5) | Archivist Cape of Healing 41.0, Drape 39.0, Cosmos 28.8 |
| Chest | Truefaith (5), Virtuous Robe (4), Robes of the Exalted (3) | Robes of the Exalted | Truefaith 90.0, Exalted 72.0, Embrace of the Wind Serpent 71.7 (Earthenweave 58.0) |
| Wrist | Virtuous Bracers (6) | Wyrmthalak's Shackles (4), Verek's Loyal Wraps (2) | Shackles 35.9 = Virtuous 35.9, Verek's 34.8 |
| Hands | Virtuous Mitts (5); Hands of the Exalted Herald (5) | Herald | Herald 52.7 (Devout Gloves 39.9 + set) |
| Waist | Penitent's Cinch, 100 Reals (4) | Whipvine Cord (5), Wisdom of the Timbermaw (4) | Cinch 48.4, Whipvine 47.2 |
| Legs | Padre's Trousers (8) | same; Senior Designer's (4) | Padre's 64.9, Senior Designer's 60.9 (Earthenweave 54.0 + kit) |
| Feet | Virtuous Sandals (7) | Ogreseer Tower Boots (5) | Ogreseer 48.8, Boots of the Full Moon 46.0 (Elegant Boots of Healing 42.0) |
| Rings | Fordring's Seal (all 10) | Blessed Band of Light, 75 Reals (5); Band of Mending (6, a 2% drop); Rosewine (3) | Fordring's 41.2, Blessed Band 39.5, Rosewine 36.0 |
| Trinkets | Royal Seal of Eldre'Thalas (6), Serenity Field, Reals (6), Second Wind (5) | same | scored with their effects Dec 29 (section 6): Mindtap, then Burst of Knowledge or Dormant Heart |
| Weapons | Gift of the Elven Magi + Penelope's Rose (6); Glowing Brightwood Staff, 198g (5) | Gift + Rose | Gift 148.7 + Rose 40.2 = 188.9; Brightwood 179.6; Argent Crusader 166.4 |
| Wand | Wand of Eternal Light (7) | same | 17.2 (his Glowstar Rod of the Elder 10.3) |

Where they disagree it is about cost, not stats: the T0.5 lists assume the whole Virtuous chain (about 496g, endgame
note) and the 170-210g crafted pieces. The free lists (Icy Veins affordable, ConquestCapped realistic,
wowbuildsforever) match our math slot for slot.

**Stat pages.** wowforeverbislist (WoWSims): mp5 2.5, Intellect 1.35, Spirit 1.25, healing 1, 1% crit 10.1.
Timesaver (Dec 5): crit 6, mp5 1.2, healing 1, Intellect 0.60, Spirit 0.40. ConquestCapped (Dec 23): healing, then
Spirit ("does two jobs": Spiritual Guidance and Meditation), then mp5 and Intellect. Icy Veins (Nov 4, "preliminary"):
healing, mp5, Spirit, Intellect. All four put healing first per point and none values Spirit below 0.4. Ours (5-minute
boss at 60): Spirit 1.06, Intellect 0.63, mp5 2.00, 1% crit 4.2, between the WoWSims list and Timesaver. Only
Timesaver's low Spirit weight would favour the Duskwoven Branch or the Councillor's Pants; the other three, and ours, do
not.

## 3. How the boss-fight weights were checked on his own character

`preraid/w.py` runs `notes-2026-12-25-minmax/model/heal_model.py` (spell rows from the Forever simulator's game data,
regeneration measured on his sheet) on his gear of Dec 28: healing 454 on gear (items, three Mystic Thick Armor Kits,
Devout 3-piece), Intellect 210 before Mental Strength (pool 4,443), Spirit 259, mp5 8, his Holy talents 14/33.
It finds the most healing he can put out in a fight of a given length:

| Fight (full mana at the pull) | Limited by | Spirit | Intellect | mp5 | 1% crit |
|---|---|---|---|---|---|
| first 20 s of all-out healing | cast time | 0.25 | 0.11 | 0 | 5.2 |
| 45 s pull, no potion | mana | 0.82 | 3.38 | 1.80 | 4.1 |
| 2-minute boss, one mana potion | mana | 1.23 | 1.85 | 2.58 | 3.9 |
| 5-minute boss, one potion | mana | 1.58 | 0.97 | 3.23 | 3.8 |
| 5-minute raid boss at 60 (README s11) | mana | 1.06 | 0.63 | 2.00 | 4.2 |

Healing power = 1. Mana runs out in every fight longer than about 20 seconds of nonstop healing, which is why Spirit and
Intellect count everywhere. The raid row is the one set (`gear.py` profile `boss`); every pick below holds on the
2-minute row too. Swaps re-solved exactly (`preraid/swaps_out.txt`, % more healing he can put out):

| Swap | 2-min boss | 5-min boss |
|---|---|---|
| Duskwoven Branch of Magic for the Tankard | -1.06% | -1.18% |
| Councillor's Pants of Healing + kit for Earthenweave Leggings + kit | -0.14% | -0.58% |
| Mystical Headwrap of Healing for Bad Hat | -2.59% | -1.98% |
| One Obsidian Band of the Elder for Bloodmaster's Ring | +0.80% | +0.71% |
| Embrace of the Wind Serpent (ST, a 1.93% drop: do not plan on it) for Earthenweave Vest | +2.03% | +1.77% |
| Mantle of Lost Hope (BRD) for Earthenweave Mantle | +1.18% | +0.35% |
| Senior Designer's Pantaloons (BRD) for Earthenweave Leggings | +1.14% | +0.76% |
| Quel'dorai Channeling Rod (DM East) for Dirk + Tankard | +1.28% | +1.28% |
| Lorespinner (DM East quest) for Charstone Dirk | +0.55% | +1.10% |

## 4. The path, slot by slot (one set; wear the newer piece when you get it)

His Devout belt, bracers and gloves give a 3-piece +18 healing. Replace them two at a time: Hands of the Exalted
Herald alone is a loss (52.7 against 39.9 + the share of the +18); Herald and Whipvine Cord together are a gain.

| Slot | Wears now | Next, on his route 54-60 | Pre-raid at 60 (free) | Only if gold piles up |
|---|---|---|---|---|
| Head | Bad Hat | keep | Bad Hat | none: nothing beats it |
| Neck | Glowing Eye of Mordresh | (Dragon's Eye, ST, is level) | Animated Chain Necklace (Strat, Ramstein) | Cainwyn 161g: no |
| Shoulder | Earthenweave Mantle | Mantle of Lost Hope (BRD, Lord Roccor) | Lost Hope or Mantle of the Scarlet Crusade | Mooncloth Shoulders 210g: +7, no |
| Back | Elegant Cloak of Healing | keep | Archivist Cape of Healing (Strat) or Drape of Recovery (75 Reals) | Hide of the Wild 172g: +8, no |
| Chest | Earthenweave Vest | keep (Embrace of the Wind Serpent in ST is a 1.93% drop, about 52 runs: a bonus, not a plan) | Robes of the Exalted (Strat, Baron Rivendare, 14.1%, about 7 runs, level 58) | Truefaith: his own Tailoring 295, pattern 9% from Dathrohan, 8 Mooncloth |
| Wrist | Devout Bracers | keep (set) | Wyrmthalak's Shackles (LBRS quest Warlord's Command) | - |
| Hands | Devout Gloves | keep until Whipvine too | Hands of the Exalted Herald (BRD, Moira); Desert Bloom Gloves 59.5 (Silithus quest, needs a raid: section 7) | - |
| Waist | Devout Belt | keep until Herald too | Whipvine Cord (DM East, Alzzin), or Penitent's Cinch (100 Reals) | - |
| Legs | Earthenweave Leggings + kit | Senior Designer's Pantaloons (BRD, Fineous) | Padre's Trousers (DM West, Illyanna) | - |
| Feet | Elegant Boots of Healing | keep | Ogreseer Tower Boots (LBRS, rare) or Boots of the Full Moon (DM North) | - |
| Ring 1 | Band of Crimson Light | Emperor's Seal of Healing (BRD) / Ring of Nature's Cycles (Hyjal) / Eye of Orgrimmar | Fordring's Seal (In Dreams, 58) | - |
| Ring 2 | Bloodmaster's Ring | Lagrave's Seal and Eye of Orgrimmar (BRD quests The Last Element, The Princess Saved?) | Blessed Band of Light (75 Reals) | - |
| Trinkets | Theka's Last Breath, Blessed Prayer Beads (Dec 29) | Burst of Knowledge, Second Wind (BRD) | **Mindtap Talisman (DM West, Kalendris) + Burst of Knowledge**; Dormant Heart of the Mountain if its formula drops (section 6) | Royal Seal (book about 29-39g): only if neither BRD trinket drops |
| Weapons | Charstone Dirk + Lapidis Tankard | Lorespinner (his Lethtendris's Web quest, DM East); Quel'dorai Rod if it drops there | Gift of the Elven Magi (Strat) + Penelope's Rose (Scholo quest, 56) | Brightwood 198g: loses to Gift + Rose |
| Wand | Glowstar Rod of the Elder | Wand of Eternal Light (BRD vault) | same | Torch of Light 305g: no |

Reals (corrected Dec 29): the cap is **165**, not 250 (section 7), and Serenity Field drops out of the plan (section 6).
Buy the Blessed Band of Light first (75), then the Drape of Recovery (75) if Archivist Cape has not dropped, then the
Cinch (100). Serenity Field (125) only if no better trinket has dropped by then.

## 5. Limits

- Item stats are the Forever simulator's database (client 1.60.1.71619 and Dec 25 hotfixes), not tooltips read today.
  Trinket on-use and proc effects are scored in section 6 (Dec 29), not in the tables above it.
- Stamina is not scored. The Jewel's zone bonus (forest/grassland) is not counted.
- Base mana at 54 is an estimate (958 at 53 measured, 1,096 at 60 from the simulator).
- AH prices are the 09:15 UTC hour of Dec 28 (`gear/hourly/114` on the data branch); greens move fast.

## 6. Trinkets, scored with their effects (Dec 29, 2026)

`preraid/trinkets.py` (output `trinkets_out.txt`) puts each trinket in an empty slot and solves the fight again, one use
a fight. Stats and drop chances are Forever tooltips read Dec 29. % = more healing he can put out.

| Trinket | Source | 60, 5-min dungeon boss | 5-min raid boss | 8-min raid boss | If mana never runs out |
|---|---|---|---|---|---|
| **Mindtap Talisman** (6 mp5; use 1,250 mana, 7 min) | DM West, Kalendris, 18.6%, level 56 | **+5.1** | **+4.3** | **+3.1** | -0.1 |
| **Burst of Knowledge** (8 mp5; use: spells cost 150 less, 10 s, 6 min) | BRD, Flamelash, 23.9%, level 53 | **+3.5** | +2.9 | +2.4 | 0 |
| Royal Seal of Eldre'Thalas, caves (22 healing, 16 Spirit) | the priest book, about 29-39g | +3.1 | +2.9 | +3.0 | +1.1 |
| Second Wind (15 healing; use 630 mana, 15 min) | BRD, Argelmach, 22.0%, level 54 | +3.1 | +2.7 | +2.1 | +0.7 |
| Darkmoon Card: Blue Dragon | Beasts deck | +2.7 | +2.3 | +2.4 | +0.3 |
| **Dormant Heart of the Mountain** (40 healing while he casts Greater Heal every 15 s) | he crafts it: Enchanting 265 | +2.7 | +2.9 | +2.9 | **+1.7** |
| Serenity Field (21 healing; use 72 Spirit) | 125 Reals | +1.8 | +1.7 | +1.6 | +1.0 |
| Royal Seal outside caves | | +1.6 | +1.5 | +1.5 | +1.0 |
| Blessed Prayer Beads (has it) | | +1.4 | +1.2 | +1.0 | +0.5 |
| Theka's Last Breath (has it) | | +1.2 | +1.0 | +1.0 | 0 |

- **The guides split, and the math decides**: ConquestCapped (updated Dec 29) lists Mindtap with Serenity Field before
  raids and Burst of Knowledge with Blue Dragon in raids; Timesaver (Dec 28) lists Royal Seal with Second Wind;
  RankedBoost (Dec 29) shows Serenity Field worn by 45% of level 60 Holy and Discipline priests, Royal Seal 29%,
  Second Wind 24%, Burst 12%, Mindtap 4%. None of the pages read mentions the Dormant Heart.
- **The pick: Mindtap + Burst of Knowledge**, both free drops. Wear Burst or Second Wind as soon as one drops in BRD.
- **Burst rescored Dec 30**: the 150 comes off the cost before talents (wowsims EV-0347), so it is +3.2% on the 5-minute
  dungeon boss, not +3.5%: a tie with Second Wind (`notes-2026-12-30-forums/README.md` section 4).
- **The one order** (settled Dec 29 with the guides session's own run, PR 250): Mindtap, Burst of Knowledge, Second Wind,
  then Dormant Heart and Royal Seal in caves about level, Serenity Field, Royal Seal elsewhere, the Beads, Theka's. In
  fights of 2 minutes or less Burst and Second Wind are a tie.
- **As pairs, against the Beads + Theka's he wears** (`preraid/trinket_pairs.py`, level 55, one mana potion):
  | Pair | 2 min | 3 min | 5 min | 8 min |
  |---|---|---|---|---|
  | Mindtap + Burst (from 56) | +13.4% | +10.9% | +7.6% | +5.4% |
  | Mindtap + Second Wind (from 56) | +13.5% | +10.7% | +7.2% | +4.8% |
  | Second Wind + Burst (now) | +9.1% | +7.3% | +5.2% | +3.7% |

  Burst is counted with four casts in its 10 seconds (Greater Heal back to back); five casts add about 1% to a 3-minute
  fight, three take 1% off. PR 250 first gave +9.4% for Second Wind + Burst at 3 minutes: it counted five casts and left
  out the heal on the Beads' own use. The table above shows single trinkets against an empty slot at 60, so its numbers are smaller.
- **Dormant Heart does not beat them all.** It equals Burst on a 5-minute raid boss, beats it on long ones and when
  mana lasts. It is about 8-9g to make, against 29-39g for the Royal Seal book, so make it if the formula drops.
- Second Wind's mana is doubled in Mountainous areas (Hyjal Summit): there it equals Mindtap.
- The Darkspear Voodoo Seal (+2.5% to +2.9% in forest and grassland) needs Darkspear **Raiders** standing (the battleground), not the
  Darkspear Trolls he is Honored with.
- Limits: a use trinket is worth less when he forgets the button or mana does not run out, and only one use a
  fight is counted. Dormant Heart is counted at 95%
  uptime; at 75% it is +2.1% to +2.2%, at 50% about +1.4%. The numbers come from our healing model, not from logs.

## 7. Open facts settled on Dec 29

- **Dormant Heart of the Mountain**: Formula 249521 needs **Enchanting 265**, binds on pickup and **drops from Mother
  Smolderweb (Lower Blackrock Spire), 16.4%** (Forever tooltip). Players' records agree (EG Link: 3 of 16 loot rolls).
  Materials: 1 Blood of the Mountain (1.7-2.7g), 1 Essence of Water (3.9-4.2g), 3 Small Brilliant Shards (0.75-0.85g each). The
  trinket binds on pickup, so he must craft it himself.
- **Royal Seal**: the quest (7504) takes **only the book**, from level 54 (the server's quest record lists one objective;
  the diamond and shards were Classic's).
- **Reals cap: 165.** The currency's own Forever tooltip says "Total cap: 165", his synced currency window shows a max of
  165, and Icy Veins (Dec 16) and ConquestCapped (Dec 27, corrected) agree. The 250 came from the old item row.
- **Reals do drop below 60**: he holds 6 at level 55 (sync Dec 29), what one Sunken Temple clear pays.
- **Desert Bloom Gloves are obtainable** (51 healing, 5 Int, 5 Spirit: 59.5 points, against Herald's 51.9). The quest
  Armaments of War (min level 58) is live: the simulator's logs show 67 priests wearing them and RankedBoost 2% of level
  60 Holy priests. The catch is the step before it, The Calling: a raid quest ("Assemble an army"). The steps before
  that pay about 11g. Do it only when a guild or a zone group is killing the Qiraji Emissary.
- **Torch of Light**: Formula 279295 needs Enchanting 300 and binds on pickup (tooltip). No Forever source read names
  where it drops; two of our notes said The Barrow Deeps without a source, so treat that as unchecked.
- **Arcanum of Focus** (quest 7484, min level **54**, not 60): Libram of Focus, 1 Pristine Black Diamond, 4 Large Brilliant
  Shards, 2 Skin of Shadow. Skins drop only in Scholomance in players' records (Ravenian 6 of 24 corpses, Malicia 4 of
  24, Illucia 3 of 24, Polkelt 1 of 25, Risen Construct 6 of 38, Risen Bonewarder 3 of 26). The diamond is a rare drop
  from many mobs (1-3% where seen): buy it (about 9g). The Libram is on the house daily (about 6-7g).

**Only his client can settle:** whether Pix Xizzix sells the level 60 items to a level 55-59 character (if so, buy the
Blessed Band early and the cap never bites).

## 8. Checked against the gear library (Jan 2, 2027)

The new gear library (`wowgold bis priest holy --level N`, `library/gear/`) uses the same boss-fight weights at 60
(Spirit 1.06, Intellect 0.63, mp5 2.0, healing 1) and agrees with this plan slot for slot for the free pre-raid set.
Checked on his Jan 1 save (level 56, 4g 55s, worn: Bad Hat, Dragon's Eye, Earthenweave Mantle/Vest/Leggings, Devout
belt/bracers/gloves, Elegant Boots of Healing, Bloodmaster's Ring, Band of the Hierophant, Theka's Last Breath, Blessed
Prayer Beads, Adventurer's Cape of Healing, Charstone Dirk, Lapidis Tankard, Glowstar Rod of the Elder).

- **Added, free rolls on kills already planned:** Thaurissan's Royal Scepter (BRD Emperor, 17.55%, +17.0 over the
  Tankard at 60, +15 at 56) and Heart of the Fiend (Scholomance, Kirtonos, 19.11%, +4.7 over Dragon's Eye, the fallback
  neck if Animated Chain misses). Both rows are in `dungeon-plan-preraid.md`.
- **No auction house buy pays at his gold.** The library's cheap-looking upgrades are dear on house 114 (usual = median
  of the daily lows, `wowgold gear-watch`, Jan 2): Maiden's Circle 70.39g, Uther's Strength 80.69g, Jungle Ring of the
  Prophet 18.99g, Dragon Finger of Healing 18.99g. The nearest is Glowstar Rod of Healing (usual 9.24g, don't pay over
  11.55g, +11 on the wand), and the BRD Wand of Eternal Light beats it for free.
- **Trinkets: section 6 stands.** The library ranks Mindtap below Burst of Knowledge and Uther's Strength and puts
  Serenity Field first at 60; its healer on-use effects are a known weak spot, and section 6 models the mana.
- **Side-grades, no change:** Mantle of the Scarlet Crusade = Mantle of Lost Hope; Masterwork Crimson Hammer (Strat,
  60%) = Lorespinner (-0.9); Dire Nail drops with a random suffix, so its "of the Prophet" 140.9 is not a plan; the
  crafted Conviction pieces (Tailoring 300, Guardians of Hyjal) cost 2-3 Mooncloth each for +2.6 over Padre's.
- **Devout 5-piece: keep the three Devout pieces; switch back if two more drop (library second pass, checked here).**
  Forever's Devout 5-piece bonus is "5% chance on a spellcast to gain 200 mana" (spell 450576, level 60; the 6-piece
  adds 8 mp5). On the healing model (`preraid/devout5.py`, one cast every 2.2 s) Devout gloves, belt, bracers, sandals
  and skirt beat Herald, Whipvine, Wyrmthalak's Shackles, Ogreseer and Padre's by **+2.7%** on a 5-minute boss at 60
  (+2.2% in 8-minute raid fights; about 1,360 mana a 5-minute fight). Without the proc, the same pieces lose 1.6%.
  So: swap to Herald and Whipvine as planned, keep the Devout pieces in the bank, and in Stratholme Undead roll on
  Devout Sandals (Maleki the Pallid, 22%) and Devout Skirt (Baron Rivendare, 14%, the Robes of the Exalted kill). With
  both, wear the five. The 2.2 s cast rate is an assumption; the gain drops with fewer casts.
- **Robes of Insight** (world drop, usual 30g on 114, don't pay over 37.50g): its use (spells cost 200 less for 12 s,
  10-minute cooldown) makes it +2.5% over the Earthenweave Vest on a 5-minute boss at 60 with one use, against +1.2%
  for Robes of the Exalted (`preraid/robes_insight.py`). In 8-minute raid fights it ties Robes of the Exalted, and the
  cooldown covers only every other dungeon boss. Not worth 30g while gold is short; Robes of the Exalted stays.
- **Stormcloth Vest** (Tailoring 190, +58 healing, beats the Earthenweave Vest by 6): the pattern has no known source
  and neither it nor the vest was listed on any of the seven houses in Nov-Dec. Not a plan.
