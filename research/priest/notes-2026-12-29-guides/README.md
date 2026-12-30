# New Forever healing material, read Dec 29, 2026

Owner, Dec 29: "please take time to research and update anything you can within the project". This pass read outside
sources on the Forever healing priest that our notes did not hold yet, checked what they claim, and worked out what it
changes for Edgarr (55, one healing set judged on boss fights, `../preraid-path.md`). Forever sources only.

Grades: **T** Forever tooltip read Dec 29 (`nether.wowhead.com/forever/tooltip/...`); **B-sim** / **B-measured** the open
simulator `wowsims/forever` and its evidence notes (Dec 29 clone); **R** recorded player data; **G** a guide's claim,
unchecked; **M** our model (`heal_model.py`), scripts here, output in `out.txt`.

## 1. What changes for him
| Finding | Change | Grade |
|---|---|---|
| On-use mana trinkets beat Serenity Field and the Royal Seal | Second Wind and Burst of Knowledge (Blackrock Depths) are worth tries now, at 55; Mindtap Talisman (Dire Maul, 56) is the best one | T, M, and sixtysim agrees |
| The gear path matches what raiding Holy priests wear | No tier 0.5 chain or 170-210g crafted piece is needed to raid | R |
| Greater Heal 5, Renew 10 and Prayer of Healing 5 cannot be learned yet | Do not look for them at the trainer at 60; the weights do not move | T, R, M |
| Inner Focus starts its cooldown when it is spent | Press it right before the heal it is for; every second it waits delays the next one | B-measured |
Talents (16/35/0), stat weights and the consumable kit stay as they are.

## 2. Trinkets
The trinket table for the gear path comes from the session that corrects `preraid-path.md` the same day; this is an
independent run that agrees with it. Tooltips (T):
- **Mindtap Talisman** (18371, 56): 6 mp5. Use: 1,250 mana over 10 s, -60 Intellect for 2 min, 7 min cooldown.
- **Second Wind** (11819, 54): 15 healing. Use: 630 mana over 10 s, doubled in mountains, 15 min cooldown.
- **Burst of Knowledge** (11832, 53): 8 mp5. Use: spells cost 150 less for 10 s, 6 min cooldown.
- **Serenity Field** (272439, 60): 21 healing. Use: +72 Spirit for 15 s, 6 min cooldown.

These three mana trinkets share a 10-second on-use lockout in the simulator's data; Serenity Field is separate.

More healing than the pair Serenity Field + Royal Seal at 60 (M, mana runs out; five casts
inside Burst's 10 seconds, second uses counted in 8 minutes):
| Pair | 2 min | 3 min | 5 min | 8 min | mana never runs out |
|---|---|---|---|---|---|
| Mindtap + Burst | +7.2% | +5.7% | +3.6% | +5.1% | -2.1% |
| Mindtap + Second Wind | +6.9% | +5.3% | +3.2% | +3.6% | -1.4% |
| Mindtap + Royal Seal in caves | +5.3% | +4.6% | +3.5% | +4.5% | -0.9% |
| Second Wind + Burst | +5.0% | +3.9% | +2.4% | +2.3% | -1.3% |

**At 55 on his own gear**, against the Blessed Prayer Beads + Theka's Last Breath he wears, for 2 / 3 / 5 minutes: Second
Wind + Burst +9.1 / +7.3 / +5.2%; Burst for Theka's +5.2 / +4.2 / +3.0%. These are the settled figures of
`../preraid-path.md` section 6 (`../preraid/trinket_pairs.py`, PR 251): four Burst casts in its 10 seconds, and the heal on
the Beads' own use counted, both of which this note's first run got wrong. The order is settled there too: Mindtap, Burst,
Second Wind (a tie with Burst in fights of 2 minutes or less), then Dormant Heart and Royal Seal in caves about level, Serenity
Field, Royal Seal elsewhere, Beads, Theka's. Easy pulls that never empty his mana gain nothing.

**How to press them** (arithmetic): Mindtap when about 2,200 mana is missing (1,250 back, and the Intellect loss takes
about 990 off the maximum), Second Wind when 630 is missing, Burst just before several heals in a row.

**Cross-check** (G): sixtysim's trinket ranking (Dec 25, the simulator's engine, 3-minute fight) also puts Mindtap first
and Second Wind second, with Serenity Field 9 to 19.5 HPS behind.

**Limits**: the level-60 stat block is assumed, though the most-worn raider set (section 3) gives the same result.
Drop chances are the tooltips' (Mindtap 18.6%, Second Wind 22.0%, Burst 23.9%); players' records hold no drop of the
three yet in too few kills to say anything.

## 3. What raiding Holy priests wear (R)
wowforeverprogress.com, armory data of Dec 29: 5,305 Holy priests with five or more raid bosses killed. Popularity, not
a ranking; share of those priests wearing the item.
| Slot | Most worn | His path | Share |
|---|---|---|---|
| Head | Bad Hat 27.7% (first), Virtuous Crown 22.6% | Bad Hat | 27.7% |
| Neck | Animated Chain Necklace 64.2% | same | 64.2% |
| Shoulder | Virtuous Mantle 31.4%, Scarlet Crusade 18.1% | Mantle of Lost Hope or Scarlet Crusade | 9.3%, 18.1% |
| Back | Hide of the Wild 40.1%, Drape of Recovery 30.7% | Archivist Cape, or the Drape | 2.1%, 30.7% |
| Chest | Robes of the Exalted 34.1%, Virtuous Robe 19.3%, Truefaith 15.2% | Robes of the Exalted | 34.1% |
| Wrist | Virtuous Bracers 60.6% | Wyrmthalak's Shackles | 9.7% |
| Hands | Virtuous Mitts 49.2%, Devout Gloves 15.4% | Exalted Herald | 11% |
| Waist | Virtuous Belt 32.1%, Penitent's Cinch 23.6% | Whipvine Cord, or the Cinch | 2.1%, 23.6% |
| Legs | Virtuous Skirt 35.1%, Devout Skirt 16% | Senior Designer's or Padre's | 11.5%, 11.4% |
| Feet | Virtuous Sandals 34.8%, Faith Healer's Boots 16% | Ogreseer Tower Boots | 3.8% |
| Rings | Fordring's Seal 60.8%, Blessed Band of Light 53.5% | same two | |
| Trinkets | Serenity Field 64.3%, Royal Seal 38%, Second Wind 20%, Blue Dragon 15% | Mindtap 5.6%, Burst 10.5% | |
| Weapons | Gift of the Elven Magi 53.8%, Penelope's Rose 52.4% | same two | |
| Wand | Bonecreeper Stylus 23.5%, Wand of Eternal Light 22.1% | same, if one drops | |

- The set made of the most-worn pieces is item level 62.4 with 431 healing, 142 Intellect, 165 Spirit, 4 mp5 and 105
  Stamina on items and enchants. With raid buffs that is about 492 healing, 273 Intellect, 325 Spirit (E), next to the
  485 / 270 / 312 our level-60 weights assume, so those weights rest on a realistic priest.
- Where his path differs it is the tier 0.5 chain (about 496g) or an item our math puts within a few points. The
  trinkets are the one slot where our pick goes against the crowd: Serenity Field is sure (bought with Reals), Mindtap
  is a drop, and its gain exists only when mana runs out.

## 4. Spell ranks he cannot get yet
- Greater Heal 5, Renew 10 and Prayer of Healing 5 are taught by the Codexes 21284, 21285 and 21287 (T). No trainer in
  the recorded trainer data (EG Link, builds 71139 to 71619) sells them, against 15 that sell Greater Heal 4, Renew 9,
  Prayer of Healing 4 and Power Word: Shield 10 (R). Two guides tie the books to the Ruins of Ahn'Qiraj, which is not
  open (G).
- `heal_model.py` had those ranks. Without them (`book_ranks.py`, M): 435 against 436 HPS on a 5-minute boss and the same
  weights (Spirit 1.06, Intellect 0.63, mp5 2.00, 1% crit 4.2); all-out healing 897 against 945 HPS, 5% less.
- Healing bar at 60: Greater Heal 2 (steady) and 4 (big hole), Renew 7 (cheap) and 9, Flash Heal 7, Prayer of Healing 4,
  Prayer of Mending 3 on cooldown.

## 5. Inner Focus (B-measured)
wowsims EV-0346 (Dec 29, 4,333 recasts in raid logs): the 3-minute cooldown starts when the buff is used up, not when
the button is pressed. So press it immediately before the expensive heal (Prayer of Healing or Greater Heal 4), and
early in the fight, because every second the buff waits pushes the next one back.

## 6. Stat weights and builds against others
- sixtysim (Dec 25, 3-minute single target, no Prayer of Mending, no overhealing; G): mp5 2.39, Intellect 1.76, Spirit
  1.40, 1% crit 12.3, 1% haste 7.6. Ours for 2 to 5 minutes: mp5 1.62 to 2.00, Intellect 1.20 to 0.63, Spirit 0.88 to
  1.06, crit 4.2 to 4.6. Leaving out Mending raises every mana stat; ours also counts half of each crit's extra as
  overheal (with none wasted it is 8.1). No gear pick on his path changes.
- Logs to Dec 21-22 (talentsforever, R): Restoration Druid 1,009 HPS, Holy Priest 922, Restoration Shaman 730, Holy
  Paladin 681, Discipline Priest 676. Most-played Holy builds 18/33/0 and 17/34/0; all of the top players sixtysim counts
  take Prayer of Mending. 16/35/0 has the same core and stays.
- sixtysim says Greater Heal 2 keeps only 10% of healing power at 60. The simulator's measurement (EV-0243) says it keeps
  all of it: the claim is wrong, keep using it.

## 7. Read, nothing new to use
Icy Veins Holy pages (unchanged since Dec 14; tier list Dec 16; the Umbrinoth page of Dec 27 has loot only), Wowhead's
rotation page (Dec 11; its tip that Rank 1 Lesser Heal can move a stuck Prayer of Mending is unchecked), guildloot (Nov
29, old downranking rule), brokenmeta and wowforevertierlist (beta data), Mobalytics' Holy guide (September), raiddex (Dec
19; lists Brilliant Mana Oil, which cannot be made yet), midgardhub (Dec 5 video, no numbers), the official forum's
healer threads (Dec 3-13, opinion), conquestcapped (Dec 23-25), leprestore's Hyjal nerf list (Dec 28; all in our notes).
Method's Holy page refused the reader again. The simulator's 278 commits since Dec 24 hold no other healing change.
DoubleZug's pages have their own note (`../notes-2026-12-25-minmax/17-doublezug-tooltips.md`).

## Sources
wowforeverprogress.com (Holy priest gear); sixtysim.com (Holy trinkets, weights); talentsforever (log rankings);
github.com/wowsims/forever (EV-0243, EV-0346, item database); github.com/JIVESCORP/eg-link-output-wowf (trainers, loot);
Forever tooltips on nether.wowhead.com.
