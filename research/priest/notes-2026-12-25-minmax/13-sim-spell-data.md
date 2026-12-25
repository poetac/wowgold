# 13. Priest spell data and rules from the Forever simulator, and both models rerun (research agent 13, Dec 25, 2026)

**Source.** The open-source simulator `github.com/wowsims/forever`, commit `81ff9b7f08928f05adc89a037d4101682f432475`
(Dec 24, 2026, 23:26 +0100). Its generated tables are built from the game files of build 1.60.1. Grades:
**B-sim** = the simulator's code or generated data; **B-measured** = one of its evidence notes
(`docs/evidence/EV-*.md`) with a stated measurement from logs or Blizzard's API; **T** = a Forever tooltip read by an
earlier agent. Neither B grade is a tooltip. No web page was fetched for this note.

**How it was read.** `sim/core/spelldata/spells_auto_gen.go` is 5.2 MB, too large for the GitHub file tool, so I made
a shallow read-only clone of the public repository into `/tmp/mm/13/repo` (same commit as the GitHub tool showed) and
extracted the priest rows with a script (`/tmp/mm/13/scripts/extract2.py`, `gen.py`, `masks.py`). Nothing was written
to that repository.

**What the simulator cannot say.** It is a level-60 simulator (`sim/core/constants.go`: `CharacterLevel = 60`;
ruling R-0032). Values "at 53" and "at 55" below are the game-file rows put through the simulator's own level rule,
not something it runs. It has no base mana or base health for a priest below 60, no Cannibalize, no kill XP, and no
per-creature health multipliers.

---

## 1. How a row turns into a number

`sim/core/spelldata/effect.go` (`AverageAt`, `levelGain`), B-sim; the per-level count from BaseLevel is EV-0257:

    value at level L = BasePoints + points per level x (min(L, MaxLevel) - BaseLevel)      (never below BasePoints)

MaxLevel 0 means no cap. This is the same rule note 03 found in Wowhead's hidden `ppl` field, and it is why a
tooltip shows the value at the rank's MaxLevel. Every rank has its own growth: the first pass had it for 9 ranks.

Low heal ranks (`sim/core/aura_helpers.go` `HealCoefficientShare`; **B-measured**, EV-0243, 727 points over 28
ranks, player levels 16 to 60):

    share of the +healing coefficient kept = clamp((32 + rank's MaxLevel - player level) / 20, 0.1, 1)

The base heal is not cut. Applied by the simulator to Lesser Heal, Heal, Greater Heal, Flash Heal, Renew, Prayer of
Healing, Penance's heal bolt and Holy Nova's heal. **Not** applied to Power Word: Shield or Prayer of Mending
(`power_word_shield.go`, `prayer_of_mending.go`). Damage spells take **no** low-rank cut at 60 (**B-measured**,
EV-0246: ranks measured keep 0.93 to 1.08 of the row's coefficient, Shadow Word: Pain 1 and 6 and Holy Fire among them).

## 2. Spell tables

All from `sim/core/spelldata/spells_auto_gen.go` (rows) and `sim/priest/spell_data_auto_gen.go` (which ids are which
spell's ranks), B-sim. "Value at 53 / 55 / 60" uses the rule in section 1 (a rank he cannot yet learn shows its
starting value). Mana is before talents. Periodic spells show the whole duration (ticks x the row's tick).

**Lesser Heal**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2050 | 1 | 3 | 30 | 1.5 s | 0 s | 51 | 0.3 | 51.6 / 51.6 / 51.6 | 0.429 | 0.10 / 0.10 |
| 2 | 2052 | 4 | 9 | 45 | 2 s | 0 s | 94 | 0.7 | 97.5 / 97.5 / 97.5 | 0.571 | 0.10 / 0.10 |
| 3 | 2053 | 10 | 15 | 75 | 2.5 s | 0 s | 163 | 1.2 | 169.0 / 169.0 / 169.0 | 0.714 | 0.10 / 0.10 |

**Heal**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2054 | 16 | 21 | 155 | 3 s | 0 s | 270 | 2 | 280.0 / 280.0 / 280.0 | 0.857 | 0.10 / 0.10 |
| 2 | 2055 | 22 | 27 | 205 | 3 s | 0 s | 375 | 2.9 | 389.5 / 389.5 / 389.5 | 0.857 | 0.20 / 0.10 |
| 3 | 6063 | 28 | 33 | 255 | 3 s | 0 s | 523 | 4 | 543.0 / 543.0 / 543.0 | 0.857 | 0.50 / 0.25 |
| 4 | 6064 | 34 | 39 | 305 | 3 s | 0 s | 651 | 4.5 | 673.5 / 673.5 / 673.5 | 0.857 | 0.80 / 0.55 |

**Greater Heal**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2060 | 40 | 45 | 370 | 3 s | 0 s | 844 | 5.1 | 869.5 / 869.5 / 869.5 | 0.857 | 1.00 / 0.85 |
| 2 | 10963 | 46 | 51 | 455 | 3 s | 0 s | 1099 | 5.8 | 1128.0 / 1128.0 / 1128.0 | 0.857 | 1.00 / 1.00 |
| 3 | 10964 | 52 | 57 | 545 | 3 s | 0 s | 1403 | 6.6 | 1409.6 / 1422.8 / 1436.0 | 0.857 | 1.00 / 1.00 |
| 4 | 10965 | 58 | 63 | 655 | 3 s | 0 s | 1782 | 7.5 | 1782.0 / 1782.0 / 1797.0 | 0.857 | 1.00 / 1.00 |
| 5 | 25314 | 60 | 65 | 710 | 3 s | 0 s | 1960 | 8.1 | 1960.0 / 1960.0 / 1960.0 | 0.857 | 1.00 / 1.00 |

**Flash Heal**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2061 | 20 | 25 | 125 | 1.5 s | 0 s | 194 | 1.9 | 203.5 / 203.5 / 203.5 | 0.429 | 0.10 / 0.10 |
| 2 | 9472 | 26 | 31 | 155 | 1.5 s | 0 s | 249 | 2.2 | 260.0 / 260.0 / 260.0 | 0.429 | 0.40 / 0.15 |
| 3 | 9473 | 32 | 37 | 185 | 1.5 s | 0 s | 312 | 2.5 | 324.5 / 324.5 / 324.5 | 0.429 | 0.70 / 0.45 |
| 4 | 9474 | 38 | 43 | 215 | 1.5 s | 0 s | 383 | 2.8 | 397.0 / 397.0 / 397.0 | 0.429 | 1.00 / 0.75 |
| 5 | 10915 | 44 | 49 | 265 | 1.5 s | 0 s | 507 | 3.3 | 523.5 / 523.5 / 523.5 | 0.429 | 1.00 / 1.00 |
| 6 | 10916 | 50 | 55 | 315 | 1.5 s | 0 s | 644 | 3.7 | 655.1 / 662.5 / 662.5 | 0.429 | 1.00 / 1.00 |
| 7 | 10917 | 56 | 61 | 380 | 1.5 s | 0 s | 825 | 4.2 | 825.0 / 825.0 / 841.8 | 0.429 | 1.00 / 1.00 |

**Renew (5 ticks of 3 s; base and coefficient shown for the whole 15 s)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 139 | 8 | 13 | 30 | 0 s | 0 s | 45 | 0 | 45.0 / 45.0 / 45.0 | 1.000 | 0.10 / 0.10 |
| 2 | 6074 | 14 | 19 | 65 | 0 s | 0 s | 75 | 0 | 75.0 / 75.0 / 75.0 | 1.000 | 0.10 / 0.10 |
| 3 | 6075 | 20 | 25 | 105 | 0 s | 0 s | 125 | 0 | 125.0 / 125.0 / 125.0 | 1.000 | 0.10 / 0.10 |
| 4 | 6076 | 26 | 31 | 140 | 0 s | 0 s | 160 | 0 | 160.0 / 160.0 / 160.0 | 1.000 | 0.40 / 0.15 |
| 5 | 6077 | 32 | 37 | 170 | 0 s | 0 s | 205 | 0 | 205.0 / 205.0 / 205.0 | 1.000 | 0.70 / 0.45 |
| 6 | 6078 | 38 | 43 | 205 | 0 s | 0 s | 270 | 0 | 270.0 / 270.0 / 270.0 | 1.000 | 1.00 / 0.75 |
| 7 | 10927 | 44 | 49 | 250 | 0 s | 0 s | 370 | 0 | 370.0 / 370.0 / 370.0 | 1.000 | 1.00 / 1.00 |
| 8 | 10928 | 50 | 55 | 305 | 0 s | 0 s | 510 | 0 | 510.0 / 510.0 / 510.0 | 1.000 | 1.00 / 1.00 |
| 9 | 10929 | 56 | 61 | 365 | 0 s | 0 s | 670 | 0 | 670.0 / 670.0 / 670.0 | 1.000 | 1.00 / 1.00 |
| 10 | 25315 | 60 | 65 | 410 | 0 s | 0 s | 830 | 0 | 830.0 / 830.0 / 830.0 | 1.000 | 1.00 / 1.00 |

**Prayer of Healing (per target)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 596 | 30 | 39 | 410 | 3 s | 0 s | 178 | 0.8 | 185.2 / 185.2 / 185.2 | 0.286 | 0.80 / 0.55 |
| 2 | 996 | 40 | 49 | 560 | 3 s | 0 s | 265 | 1 | 274.0 / 274.0 / 274.0 | 0.286 | 1.00 / 1.00 |
| 3 | 10960 | 50 | 59 | 770 | 3 s | 0 s | 401 | 1.3 | 404.9 / 407.5 / 412.7 | 0.286 | 1.00 / 1.00 |
| 4 | 10961 | 60 | 69 | 1030 | 3 s | 0 s | 583 | 1.5 | 583.0 / 583.0 / 583.0 | 0.286 | 1.00 / 1.00 |
| 5 | 25316 | 60 | 69 | 1070 | 3 s | 0 s | 649 | 1.6 | 649.0 / 649.0 / 649.0 | 0.286 | 1.00 / 1.00 |

**Power Word: Shield (absorb; 4 s cooldown, Weakened Soul 15 s)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 17 | 6 | 11 | 45 | 0 s | 4 s | 57 | 1 | 62.0 / 62.0 / 62.0 | 0.100 | - |
| 2 | 592 | 12 | 17 | 80 | 0 s | 4 s | 112 | 1.6 | 120.0 / 120.0 / 120.0 | 0.100 | - |
| 3 | 600 | 18 | 23 | 130 | 0 s | 4 s | 200 | 2.1 | 210.5 / 210.5 / 210.5 | 0.100 | - |
| 4 | 3747 | 24 | 29 | 175 | 0 s | 4 s | 294 | 2.6 | 307.0 / 307.0 / 307.0 | 0.100 | - |
| 5 | 6065 | 30 | 35 | 210 | 0 s | 4 s | 378 | 3 | 393.0 / 393.0 / 393.0 | 0.100 | - |
| 6 | 6066 | 36 | 41 | 250 | 0 s | 4 s | 478 | 3.4 | 495.0 / 495.0 / 495.0 | 0.100 | - |
| 7 | 10898 | 42 | 47 | 300 | 0 s | 4 s | 564 | 3.6 | 582.0 / 582.0 / 582.0 | 0.100 | - |
| 8 | 10899 | 48 | 53 | 355 | 0 s | 4 s | 680 | 3.9 | 699.5 / 699.5 / 699.5 | 0.100 | - |
| 9 | 10900 | 54 | 59 | 425 | 0 s | 4 s | 801 | 4.2 | 801.0 / 805.2 / 822.0 | 0.100 | - |
| 10 | 10901 | 60 | 65 | 500 | 0 s | 4 s | 928 | 4.3 | 928.0 / 928.0 / 928.0 | 0.100 | - |

**Prayer of Mending (per heal; 5 charges)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 401859 | 40 | none | 210 | 0 s | 10 s | 172 | 0 | 172.0 / 172.0 / 172.0 | 0.429 | - |
| 2 | 1240826 | 50 | none | 305 | 0 s | 10 s | 298 | 0 | 298.0 / 298.0 / 298.0 | 0.429 | - |
| 3 | 1240827 | 60 | none | 390 | 0 s | 10 s | 413 | 0 | 413.0 / 413.0 / 413.0 | 0.429 | - |

**Penance, healing (3 bolts; base and coefficient shown for the 3 bolts)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 402174 | 30 | 39 | 150 | 0 s | 12 s | 756 | 2.61 | 779.5 / 779.5 / 779.5 | 0.570 | 0.80 / 0.55 |
| 2 | 1240720 | 40 | 49 | 220 | 0 s | 12 s | 1200 | 2.94 | 1226.5 / 1226.5 / 1226.5 | 0.570 | 1.00 / 1.00 |
| 3 | 1240721 | 50 | 59 | 270 | 0 s | 12 s | 1608 | 3.81 | 1619.4 / 1627.1 / 1642.3 | 0.570 | 1.00 / 1.00 |
| 4 | 1316995 | 60 | 60 | 385 | 0 s | 12 s | 2550 | 0 | 2550.0 / 2550.0 / 2550.0 | 0.570 | 1.00 / 1.00 |

**Penance, damage (3 bolts)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 402174 | 30 | 39 | 150 | 0 s | 12 s | 126 | 0.87 | 133.8 / 133.8 / 133.8 | 0.570 | - |
| 2 | 1240720 | 40 | 49 | 220 | 0 s | 12 s | 150 | 0.99 | 158.9 / 158.9 / 158.9 | 0.570 | - |
| 3 | 1240721 | 50 | 59 | 270 | 0 s | 12 s | 204 | 1.29 | 207.9 / 210.5 / 215.6 | 0.570 | - |
| 4 | 1316995 | 60 | none | 385 | 0 s | 12 s | 276 | 0 | 276.0 / 276.0 / 276.0 | 0.570 | - |

**Holy Nova, damage**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 15237 | 20 | 26 | 185 | 0 s | 0 s | 27 | 0.2 | 28.2 / 28.2 / 28.2 | 0.107 | - |
| 2 | 15430 | 28 | 34 | 290 | 0 s | 0 s | 49 | 0.4 | 51.4 / 51.4 / 51.4 | 0.107 | - |
| 3 | 15431 | 36 | 42 | 400 | 0 s | 0 s | 75 | 0.6 | 78.6 / 78.6 / 78.6 | 0.107 | - |
| 4 | 27799 | 44 | 50 | 520 | 0 s | 0 s | 106 | 0.8 | 110.8 / 110.8 / 110.8 | 0.107 | - |
| 5 | 27800 | 52 | 58 | 635 | 0 s | 0 s | 143 | 1 | 144.0 / 146.0 / 149.0 | 0.107 | - |
| 6 | 27801 | 60 | 66 | 750 | 0 s | 0 s | 187 | 1.2 | 187.0 / 187.0 / 187.0 | 0.107 | - |

**Holy Nova, heal (the cast's mana is on the damage rows)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 23455 | 20 | 26 | 0 | 0 s | 0 s | 51 | 0.4 | 53.4 / 53.4 / 53.4 | 0.107 | 0.15 / 0.10 |
| 2 | 23458 | 28 | 34 | 0 | 0 s | 0 s | 82 | 0.5 | 85.0 / 85.0 / 85.0 | 0.107 | 0.55 / 0.30 |
| 3 | 23459 | 36 | 42 | 0 | 0 s | 0 s | 116 | 0.6 | 119.6 / 119.6 / 119.6 | 0.107 | 0.95 / 0.70 |
| 4 | 27803 | 44 | 50 | 0 | 0 s | 0 s | 159 | 0.7 | 163.2 / 163.2 / 163.2 | 0.107 | 1.00 / 1.00 |
| 5 | 27804 | 52 | 58 | 0 | 0 s | 0 s | 238 | 0.8 | 238.8 / 240.4 / 242.8 | 0.107 | 1.00 / 1.00 |
| 6 | 27805 | 60 | 66 | 0 | 0 s | 0 s | 311 | 0.9 | 311.0 / 311.0 / 311.0 | 0.107 | 1.00 / 1.00 |

**Desperate Prayer (Dwarf only; not his)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 13908 | 10 | 16 | 0 | 0 s | 600 s | 149 | 2.4 | 163.4 / 163.4 / 163.4 | 0.429 | 0.10 / 0.10 |
| 2 | 19236 | 18 | 24 | 0 | 0 s | 600 s | 276 | 3.4 | 296.4 / 296.4 / 296.4 | 0.429 | 0.10 / 0.10 |
| 3 | 19238 | 26 | 32 | 0 | 0 s | 600 s | 458 | 4.5 | 485.0 / 485.0 / 485.0 | 0.429 | 0.45 / 0.20 |
| 4 | 19240 | 34 | 40 | 0 | 0 s | 600 s | 595 | 5.3 | 626.8 / 626.8 / 626.8 | 0.429 | 0.85 / 0.60 |
| 5 | 19241 | 42 | 48 | 0 | 0 s | 600 s | 856 | 6.4 | 894.4 / 894.4 / 894.4 | 0.429 | 1.00 / 1.00 |
| 6 | 19242 | 50 | 56 | 0 | 0 s | 600 s | 1143 | 7.4 | 1165.2 / 1180.0 / 1187.4 | 0.429 | 1.00 / 1.00 |
| 7 | 19243 | 58 | 64 | 0 | 0 s | 600 s | 1383 | 8.2 | 1383.0 / 1383.0 / 1399.4 | 0.429 | 1.00 / 1.00 |

**Lightwell Renew (per drink: 5 ticks of 2 s; the row carries no coefficient)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 7001 | 40 | none | 0 | 0 s | 0 s | 800 | 0 | 800.0 / 800.0 / 800.0 | 0.000 | 1.00 / 1.00 |
| 2 | 27873 | 50 | none | 0 | 0 s | 0 s | 1165 | 0 | 1165.0 / 1165.0 / 1165.0 | 0.000 | 1.00 / 1.00 |
| 3 | 27874 | 60 | none | 0 | 0 s | 0 s | 1600 | 0 | 1600.0 / 1600.0 / 1600.0 | 0.000 | 1.00 / 1.00 |

**Mind Blast**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 8092 | 10 | 15 | 50 | 1.5 s | 8 s | 39 | 0.6 | 42.0 / 42.0 / 42.0 | 0.429 | - |
| 2 | 8102 | 16 | 21 | 80 | 1.5 s | 8 s | 68 | 0.9 | 72.5 / 72.5 / 72.5 | 0.429 | - |
| 3 | 8103 | 22 | 27 | 110 | 1.5 s | 8 s | 101 | 1.1 | 106.5 / 106.5 / 106.5 | 0.429 | - |
| 4 | 8104 | 28 | 33 | 150 | 1.5 s | 8 s | 151 | 1.4 | 158.0 / 158.0 / 158.0 | 0.429 | - |
| 5 | 8105 | 34 | 39 | 185 | 1.5 s | 8 s | 196 | 1.6 | 204.0 / 204.0 / 204.0 | 0.429 | - |
| 6 | 8106 | 40 | 45 | 225 | 1.5 s | 8 s | 258 | 1.9 | 267.5 / 267.5 / 267.5 | 0.429 | - |
| 7 | 10945 | 46 | 51 | 265 | 1.5 s | 8 s | 324 | 2.1 | 334.5 / 334.5 / 334.5 | 0.429 | - |
| 8 | 10946 | 52 | 57 | 310 | 1.5 s | 8 s | 405 | 2.4 | 407.4 / 412.2 / 417.0 | 0.429 | - |
| 9 | 10947 | 58 | 63 | 350 | 1.5 s | 8 s | 485 | 2.6 | 485.0 / 485.0 / 490.2 | 0.429 | - |

**Shadow Word: Pain (6 ticks of 3 s; whole 18 s shown)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 589 | 4 | none | 25 | 0 s | 0 s | 30 | 0 | 30.0 / 30.0 / 30.0 | 1.200 | - |
| 2 | 594 | 10 | none | 50 | 0 s | 0 s | 60 | 0 | 60.0 / 60.0 / 60.0 | 1.200 | - |
| 3 | 970 | 18 | none | 95 | 0 s | 0 s | 108 | 0 | 108.0 / 108.0 / 108.0 | 1.200 | - |
| 4 | 992 | 26 | none | 155 | 0 s | 0 s | 180 | 0 | 180.0 / 180.0 / 180.0 | 1.200 | - |
| 5 | 2767 | 34 | none | 230 | 0 s | 0 s | 288 | 0 | 288.0 / 288.0 / 288.0 | 1.200 | - |
| 6 | 10892 | 42 | none | 305 | 0 s | 0 s | 426 | 0 | 426.0 / 426.0 / 426.0 | 1.200 | - |
| 7 | 10893 | 50 | none | 385 | 0 s | 0 s | 582 | 0 | 582.0 / 582.0 / 582.0 | 1.200 | - |
| 8 | 10894 | 58 | none | 470 | 0 s | 0 s | 762 | 0 | 762.0 / 762.0 / 762.0 | 1.200 | - |

**Mind Flay (3 ticks of 1 s; whole channel shown, before Improved Mind Flay)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 15407 | 20 | 28 | 45 | 0 s | 0 s | 63 | 0 | 63.0 / 63.0 / 63.0 | 0.501 | - |
| 2 | 17311 | 28 | 36 | 70 | 0 s | 0 s | 102 | 0 | 102.0 / 102.0 / 102.0 | 0.501 | - |
| 3 | 17312 | 36 | 44 | 100 | 0 s | 0 s | 153 | 0 | 153.0 / 153.0 / 153.0 | 0.501 | - |
| 4 | 17313 | 44 | 52 | 135 | 0 s | 0 s | 225 | 0 | 225.0 / 225.0 / 225.0 | 0.501 | - |
| 5 | 17314 | 52 | 60 | 165 | 0 s | 0 s | 294 | 0 | 294.0 / 294.0 / 294.0 | 0.501 | - |
| 6 | 18807 | 60 | 68 | 205 | 0 s | 0 s | 390 | 0 | 390.0 / 390.0 / 390.0 | 0.501 | - |

**Devouring Plague (8 ticks of 3 s; whole 24 s shown; heals the priest for the damage)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2944 | 20 | none | 215 | 0 s | 24 s | 128 | 0 | 128.0 / 128.0 / 128.0 | 0.800 | - |
| 2 | 19276 | 28 | none | 350 | 0 s | 24 s | 232 | 0 | 232.0 / 232.0 / 232.0 | 0.800 | - |
| 3 | 19277 | 36 | none | 495 | 0 s | 24 s | 344 | 0 | 344.0 / 344.0 / 344.0 | 0.800 | - |
| 4 | 19278 | 44 | none | 645 | 0 s | 24 s | 488 | 0 | 488.0 / 488.0 / 488.0 | 0.800 | - |
| 5 | 19279 | 52 | none | 810 | 0 s | 24 s | 656 | 0 | 656.0 / 656.0 / 656.0 | 0.800 | - |
| 6 | 19280 | 60 | none | 985 | 0 s | 24 s | 848 | 0 | 848.0 / 848.0 / 848.0 | 0.800 | - |

**Shadow Word: Death (backlash: 30% of his maximum health)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1309595 | 32 | 37 | 175 | 0 s | 18 s | 295 | 1.5 | 302.5 / 302.5 / 302.5 | 0.429 | - |
| 2 | 1309633 | 40 | 45 | 205 | 0 s | 18 s | 370 | 1.9 | 379.5 / 379.5 / 379.5 | 0.429 | - |
| 3 | 1309635 | 48 | 53 | 250 | 0 s | 18 s | 403 | 2.2 | 414.0 / 414.0 / 414.0 | 0.429 | - |
| 4 | 1309636 | 56 | 61 | 340 | 0 s | 18 s | 448 | 2.5 | 448.0 / 448.0 / 458.0 | 0.429 | - |

**Smite**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 585 | 1 | 6 | 20 | 1.5 s | 0 s | 15 | 0.1 | 15.5 / 15.5 / 15.5 | 0.429 | - |
| 2 | 591 | 6 | 11 | 30 | 2 s | 0 s | 27 | 0.3 | 28.5 / 28.5 / 28.5 | 0.571 | - |
| 3 | 598 | 14 | 19 | 60 | 2.5 s | 0 s | 45 | 0.5 | 47.5 / 47.5 / 47.5 | 0.714 | - |
| 4 | 984 | 22 | 27 | 95 | 2.5 s | 0 s | 60 | 0.7 | 63.5 / 63.5 / 63.5 | 0.714 | - |
| 5 | 1004 | 30 | 35 | 140 | 2.5 s | 0 s | 81 | 1 | 86.0 / 86.0 / 86.0 | 0.714 | - |
| 6 | 6060 | 38 | 43 | 185 | 2.5 s | 0 s | 94 | 1.1 | 99.5 / 99.5 / 99.5 | 0.714 | - |
| 7 | 10933 | 46 | 51 | 230 | 2.5 s | 0 s | 126 | 1.1 | 131.5 / 131.5 / 131.5 | 0.714 | - |
| 8 | 10934 | 54 | 59 | 280 | 2.5 s | 0 s | 170 | 1.3 | 170.0 / 171.3 / 176.5 | 0.714 | - |

**Holy Fire, direct part**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 14914 | 20 | 24 | 85 | 3.5 s | 0 s | 54 | 1.3 | 59.2 / 59.2 / 59.2 | 0.750 | - |
| 2 | 15262 | 24 | 30 | 95 | 3.5 s | 0 s | 63 | 1.4 | 71.4 / 71.4 / 71.4 | 0.750 | - |
| 3 | 15263 | 30 | 36 | 125 | 3.5 s | 0 s | 80 | 1.5 | 89.0 / 89.0 / 89.0 | 0.750 | - |
| 4 | 15264 | 36 | 42 | 145 | 3.5 s | 0 s | 92 | 1.5 | 101.0 / 101.0 / 101.0 | 0.750 | - |
| 5 | 15265 | 42 | 48 | 170 | 3.5 s | 0 s | 106 | 1.5 | 115.0 / 115.0 / 115.0 | 0.750 | - |
| 6 | 15266 | 48 | 54 | 200 | 3.5 s | 0 s | 139 | 1.7 | 147.5 / 149.2 / 149.2 | 0.750 | - |
| 7 | 15267 | 54 | 60 | 230 | 3.5 s | 0 s | 173 | 1.9 | 173.0 / 174.9 / 184.4 | 0.750 | - |
| 8 | 15261 | 60 | 66 | 255 | 3.5 s | 0 s | 208 | 2 | 208.0 / 208.0 / 208.0 | 0.750 | - |

**Holy Fire, burn (5 ticks of 2 s; whole 10 s shown)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 14914 | 20 | 24 | 85 | 3.5 s | 0 s | 20 | 0 | 20.0 / 20.0 / 20.0 | 0.250 | - |
| 2 | 15262 | 24 | 30 | 95 | 3.5 s | 0 s | 25 | 0 | 25.0 / 25.0 / 25.0 | 0.250 | - |
| 3 | 15263 | 30 | 36 | 125 | 3.5 s | 0 s | 30 | 0 | 30.0 / 30.0 / 30.0 | 0.250 | - |
| 4 | 15264 | 36 | 42 | 145 | 3.5 s | 0 s | 35 | 0 | 35.0 / 35.0 / 35.0 | 0.250 | - |
| 5 | 15265 | 42 | 48 | 170 | 3.5 s | 0 s | 45 | 0 | 45.0 / 45.0 / 45.0 | 0.250 | - |
| 6 | 15266 | 48 | 54 | 200 | 3.5 s | 0 s | 50 | 0 | 50.0 / 50.0 / 50.0 | 0.250 | - |
| 7 | 15267 | 54 | 60 | 230 | 3.5 s | 0 s | 65 | 0 | 65.0 / 65.0 / 65.0 | 0.250 | - |
| 8 | 15261 | 60 | 66 | 255 | 3.5 s | 0 s | 75 | 0 | 75.0 / 75.0 / 75.0 | 0.250 | - |

**Touch of Weakness, the hit on the attacker (cast costs: 25/45/75/105/145/195)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2943 | 10 | none | 0 | 0 s | 0 s | 8 | 0 | 8.0 / 8.0 / 8.0 | 0.107 | - |
| 2 | 19249 | 20 | none | 0 | 0 s | 0 s | 12 | 0 | 12.0 / 12.0 / 12.0 | 0.107 | - |
| 3 | 19251 | 30 | none | 0 | 0 s | 0 s | 18 | 0 | 18.0 / 18.0 / 18.0 | 0.107 | - |
| 4 | 19252 | 40 | none | 0 | 0 s | 0 s | 28 | 0 | 28.0 / 28.0 / 28.0 | 0.107 | - |
| 5 | 19253 | 50 | none | 0 | 0 s | 0 s | 40 | 0 | 40.0 / 40.0 / 40.0 | 0.107 | - |
| 6 | 19254 | 60 | none | 0 | 0 s | 0 s | 56 | 0 | 56.0 / 56.0 / 56.0 | 0.107 | - |

**Shadowguard (Troll only; not his), per charge, 3 charges**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 28377 | 20 | none | 0 | 0 s | 0 s | 13 | 0 | 13.0 / 13.0 / 13.0 | 0.267 | - |
| 2 | 28378 | 28 | none | 0 | 0 s | 0 s | 22 | 0 | 22.0 / 22.0 / 22.0 | 0.267 | - |
| 3 | 28379 | 36 | none | 0 | 0 s | 0 s | 33 | 0 | 33.0 / 33.0 / 33.0 | 0.267 | - |
| 4 | 28380 | 44 | none | 0 | 0 s | 0 s | 50 | 0 | 50.0 / 50.0 / 50.0 | 0.267 | - |
| 5 | 28381 | 52 | none | 0 | 0 s | 0 s | 70 | 0 | 70.0 / 70.0 / 70.0 | 0.267 | - |
| 6 | 28382 | 60 | none | 0 | 0 s | 0 s | 96 | 0 | 96.0 / 96.0 / 96.0 | 0.267 | - |

**Dark Sacrifice (5 ticks of 3 s; health paid and mana gained over 15 s, plus his Spirit once as mana)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1277324 | 20 | 28 | 0 | 0 s | 600 s | 400 | 5 | 440.0 / 440.0 / 440.0 | 0.000 | - |
| 2 | 1277325 | 30 | 38 | 0 | 0 s | 600 s | 680 | 5 | 720.0 / 720.0 / 720.0 | 0.000 | - |
| 3 | 1277326 | 40 | 48 | 0 | 0 s | 600 s | 980 | 5 | 1020.0 / 1020.0 / 1020.0 | 0.000 | - |
| 4 | 1277327 | 50 | 58 | 0 | 0 s | 600 s | 1290 | 5 | 1305.0 / 1315.0 / 1330.0 | 0.000 | - |
| 5 | 1277328 | 60 | 68 | 0 | 0 s | 600 s | 1600 | 5 | 1600.0 / 1600.0 / 1600.0 | 0.000 | - |

**Inner Fire (armor; 20 charges, 10 min)**

| Rank | Spell id | Learned | Rank's last level (MaxLevel) | Mana | Cast | Cooldown | Base (BasePoints) | Per level | Value at 53 / 55 / 60 | Coefficient | Share kept at 55 / 60 (heals) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 588 | 12 | none | 30 | 0 s | 0 s | 315 | 0 | 315.0 / 315.0 / 315.0 | 0.000 | - |
| 2 | 7128 | 20 | none | 65 | 0 s | 0 s | 495 | 0 | 495.0 / 495.0 / 495.0 | 0.000 | - |
| 3 | 602 | 30 | none | 105 | 0 s | 0 s | 720 | 0 | 720.0 / 720.0 / 720.0 | 0.000 | - |
| 4 | 1006 | 40 | none | 165 | 0 s | 0 s | 945 | 0 | 945.0 / 945.0 / 945.0 | 0.000 | - |
| 5 | 10951 | 50 | none | 235 | 0 s | 0 s | 1170 | 0 | 1170.0 / 1170.0 / 1170.0 | 0.000 | - |
| 6 | 10952 | 60 | none | 315 | 0 s | 0 s | 1395 | 0 | 1395.0 / 1395.0 / 1395.0 | 0.000 | - |

**Utility rows** (same file):

| Spell (id) | Cost | Cooldown | What the row states |
|---|---|---|---|
| Inner Focus (14751) | none | **180 s**, restarted when the buff is used or runs out (`talents_discipline.go`, ruling R-0015, "evidence pending") | next spell costs 100% less; +25% crit on Lesser Heal, Heal, Greater Heal, Flash Heal, Prayer of Healing, Prayer of Mending, Penance bolts, Holy Nova, Mind Blast, Mind Flay, Smite, Holy Fire. Not on Renew or Shield (class mask) |
| Power Infusion (10060) | 20% of base mana | 180 s | +20% damage done and +20% healing done for 15 s. The simulator also lets the Shield take it (its own TODO: unverified) |
| Vampiric Embrace (15286) | **40** (20 in Shadowform) | **30 s**, lasts 30 s | heals the party for 10% of his Shadow spell damage on that target and himself for twice that: **20%, B-measured** (EV-0242: Mind Flay 51,297 hits, Shadow Word: Pain 30,929, Devouring Plague 22,083, Mind Blast, Shadow Word: Death, Touch of Weakness all 0.20; a wand's Shoot never heals, even a Shadow wand) |
| Shadowform (15473) | 40% of base mana | 1.5 s | +10% Shadow damage; -15% physical damage taken; Shadow spells cost 50% less; +100% crit bonus (crits x2) on Mind Blast, Shadow Word: Pain, Mind Flay, Devouring Plague, Shadow Word: Death, Shadowguard. Agrees with the README (T) |
| Spirit Tap buff (15271) | - | 15 s | +100% Spirit, 50% of regeneration while casting. Talent 15270: 20/40/60/80/100% chance on a kill; a target that dies with his Vampiric Embrace on it always grants it (`talents_shadow.go`) |
| Shadow Word: Death, effect 2 | - | - | a script effect of 150 the simulator does not use; effect 3 = 30 (the backlash, 30% of maximum health). What the 150 does is unknown in Forever |
| Weakened Soul (6788) | - | 15 s | blocks a second Shield |
| Lightwell (724 / 27870 / 27871) | 225 / 295 / 365 | 10 min, 1.5 s cast, lasts 3 min | the Lightwell Renew a drinker gets has no coefficient on its row |
| Cannibalize | | | **not in the simulator** (no row read) |

## 3. Rules

| Rule | The simulator's value | Where | Grade | Against the first pass |
|---|---|---|---|---|
| Spirit regeneration | Spirit/4 a second up to 50 Spirit, **6.25 + Spirit/8** above | `sim/core/mana.go`; EV-0253 (Blizzard's profile API, 12 EU characters, e.g. 211 Spirit reads 163 per 5 s) | **B-measured** | same formula, better grade |
| Five-second rule | regeneration is held until max(mana spent + 5 s, end of the cast); mana is spent when the cast completes; a paid channel holds it until max(start + 5 s, end) | `mana.go` `SpendCost`, ruling R-0036 | B-sim | agrees with "cast end" |
| Meditation | 17 / 33 / **50%** of Spirit regeneration while casting | talent curve 14521 | B-sim (T in README) | same |
| mp5 | never paused | `mana.go` | B-sim | same |
| Mana per Intellect | 15, except the first 20 Intellect give 1 each | `mana.go` `EnableManaBarWithModifier` | B-sim | same slope |
| Priest pool at 60 | **1376 + 20 + 15 x (Intellect - 20) = 1096 + 15 x Intellect** | `sim/core/base_stats.go` `ExtraClassBaseStats` | B-sim | the first pass assumed 1436 + 15 x Int: **340 too many** |
| Spell crit | base **0.8%**, **0.0168% per Intellect (59.5 a point)** | `base_stats.go`, `base_stats_auto_gen.go` `CritPerIntMaxLevel` | B-sim, level 60 | 1.0% and 59.2 assumed |
| Crit multiplier | 1.5 for spells and heals (heals measured 1.501, EV-0243); Shadowform doubles the bonus on five Shadow spells | `sim/core/spell.go` | B-sim / B-measured | same |
| Periodic crits | Renew, Shadow Word: Pain, Mind Flay, Devouring Plague and Holy Fire's burn carry "Periodic Can Crit" (attribute word 8, 0x200), and the simulator rolls a crit on each tick | `spelldata/attributes.go`, `spell.go` `TickOutcome`, `renew.go` | B-sim | Shadow: same (was a guide claim). **Renew crits: new** (first pass left them out) |
| Spell miss | 4% at equal level, 1 point a level, **17% at +3 or more**, 0 at -4 | `sim/core/target.go` `spellMissChance` | B-sim | same for -2..+2 |
| Spell resistance | average resist = R / (R + 8 x caster level + 19); a default target has none | `spell_resistances.go`; EV-0091 | B-measured | not in either model |
| Pushback | a hit delays a hardcast 1.0 s, then 0.8, 0.6, 0.4, 0.2 (each capped at the cast time done); a hit cuts **a quarter of a channel's full length** off its end, with the ticks past the new end | EV-0240 | **B-measured** | first pass assumed +1.0 s and "a third of a Mind Flay". With the ramp below the lost third tick is 44% of the channel |
| Global cooldown | 1.5 s on every priest row | `GCDMs: 1500` | B-sim | was assumed |
| Player reaction | a median 335 ms between casts, 154 ms after a Mind Flay's last tick | EV-0255 | B-measured | not modelled |

**Talent values** (talent curves in `sim/core/spelldata`, read by `sim/priest/talents_*.go`; B-sim; "names" = the
spells the effect's class mask covers, decoded from the rows):

| Talent (id) | Per rank | Names / how the code applies it |
|---|---|---|
| Twin Disciplines (1225132) | 1 / 2 / 3 / 4 / **5%** | direct part: Penance bolts, Holy Nova, Desperate Prayer, **Shadow Word: Death**; periodic part: **Renew, Shadow Word: Pain, Mind Flay, Devouring Plague**. Prayer of Mending's heal takes it too (**B-measured**, EV-0242). **Not** Power Word: Shield, not Mind Blast |
| Mental Agility (14520) | 3 / 7 / **10%** less mana | Renew, Shield, Prayer of Mending, Holy Nova, Shadow Word: Pain, Devouring Plague, Smite, Holy Fire, Vampiric Embrace, Touch of Weakness, Inner Fire. Not Penance, Mind Flay or Shadow Word: Death |
| Mental Strength (18551) | 2 / 4 / 6 / 8 / **10%** Intellect | (the code comment says 3% a rank; the code reads the curve) |
| Improved Power Word: Shield (14748) | 7 / 14 / **20%** | Shield only |
| Soul Warding (402000) | 1 rank | Shield: cooldown -4 s (none), mana -60% |
| Wand Specialization (14524) | 13 / **25%** | wand shots, magic schools |
| Holy Specialization (14889) | 1% crit a rank, 5 | all heals including Renew, Smite, Holy Fire |
| Divine Fury (18530) | 0.1 s a rank, 0.5 | Heal, Greater Heal, Smite, Holy Fire |
| Improved Renew (14908) | 5 / 10 / **15%** | Renew |
| Improved Healing (14912) | 5 / 10 / **15%** less mana | Lesser Heal, Heal, Greater Heal, Penance, Prayer of Mending |
| Holy Binding (1328569) | 1 rank, 50% | Flash Heal on someone else heals him for 50% of the amount healed, no threat (`talents_holy.go`) |
| **Litany of Light (1317006)** | **5 / 10%** of the spell's **base** cost | fires when a heal completes and the previous heal was a different spell. One mask per spell, so two ranks are the same heal. Counted: Flash Heal, Lesser Heal, Heal, Greater Heal, Renew, Penance, Prayer of Healing, Prayer of Mending. Shield is not a heal here and does not break or reset the chain. The first heal of a fight refunds nothing. **The "20%" in the code comment is the unranked row; the code reads the curve, so the simulator's answer is 10% at 2/2**, which is Method's number |
| Spiritual Guidance (14901) | healing 5 / 10 / 15 / 20 / **25%** of Spirit; damage 1 / 3 / 5 / 6 / **8%** | stat dependency. The row excludes Shadowform; the code's TODO says it is unverified whether Shadowform turns it off |
| **Spiritual Healing (14898)** | 3 / 7 / **10%** | every heal including Renew and Prayer of Mending; not Shield. **B-measured** (EV-0242, EV-0243 divide out "3, 7 or 10%"). The first pass used 9% |
| Inspiration (14892) | 8 / 17 / 25% armor | on his non-periodic crit heals |
| Divine Aegis (431622) | 5 / 10 / 15% of a crit heal as a shield, cap 20 x level | non-periodic crits of his own heals |
| Shadow Focus (15260) | 1% hit a rank, **5** | all Shadow spells incl. Vampiric Embrace |
| Improved Shadow Word: Pain (15275) | +3 / **+6 s** | (two more ticks: 8 x 97 = 776 for rank 7) |
| Improved Mind Blast (15273) | -0.5 s cooldown a rank, 2.5 | |
| **Improved Mind Flay (1225139)** | each tick **18 / 35%** more than the one before, compounding | `mind_flay.go`: tick n x ramp^(n-1). At 2/2: 1, 1.35, 1.82 = **1.391 x** a plain channel; two ticks only = 0.56 of it |
| Dark Inspiration (1326159) | 3 / 6 / 9 / 12 / **15%** Spirit for 10 s | on a landed Mind Blast or a Mind Flay's last tick; whole party |
| Shadow Weaving (15257) | chance 33 / 67 / **100%**; **3% a stack**, 5 stacks, 15 s | on each landed Shadow **cast** (not ticks) |
| Devouring Contagion (1309950) | mana -25 / **-50%**; jump range 5 / 10 yd | Devouring Plague |
| Early Demise (1310076) | +15 / 30% crit for Shadow Word: Death at or under 20% health | |
| Darkness (15259) | 2% a rank, **10%** | Shadow damage |
| Blackout, Silence, Improved Psychic Scream, Martyrdom, Blessed Recovery, Spirit of Redemption | | not modelled by the simulator |

**Multiplier stacking the simulator uses.** Renew: Spiritual Healing x Improved Renew x Twin Disciplines. Penance:
Spiritual Healing and Twin Disciplines **added** (B-measured, EV-0243). Holy Nova's heal: multiplied. Shield: only
Improved Power Word: Shield (and Power Infusion, unverified). Shadow: Shadowform x Darkness x Shadow Weaving, and Twin
Disciplines on the four spells above.

**Targets and creatures.**
- Default raid target: level 63 (`sim/core/target.go`), so 17% spell miss before hit. Presets
  (`sim/encounters/onyxia_ai.go`, `umbrinoth_ai.go`): Onyxia level 63, 6,044,247 health, 3,731 armor, 2.5 s swing,
  4,421 minimum base damage; Umbrinoth level 63, 2,260,000 health. Tank healing evidence for later work: EV-0287
  (Ancient of Decay: 4,843 to 5,405 on a 3.0 s swing; his tanks receive about 1.26 times their damage taken as
  healing), EV-0294 (Onyxia's first ground phase), EV-0317 (Umbrinoth).
- Dungeon creature damage mods (`sim/core/expected_stat_mods_auto_gen.go`): **1.1 x melee and spell** in Sunken
  Temple, Blackrock Depths, Blackrock Spire, Scholomance, Stratholme and Dire Maul; 1.0 in the lower dungeons.
- Creature values by level, the game files' ExpectedStat table (`sim/core/base_stats_auto_gen.go`
  `CreatureStatsByLevel`), B-sim. A creature's own health multiplier is not in the simulator. Melee dps is before the
  creature's melee mod (1.0 with no mana, 0.93 or 0.73 for casters, EV-0303 for armor) and before the target's armor.

| Level | 48 | 49 | 50 | 51 | 52 | 53 | 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Health | 2681 | 2779 | 2909 | 3040 | 3174 | 3317 | 3458 | 3602 | 3755 | 3909 | 4105 | 4234 | 4365 | 4496 | 4629 | 4763 |
| Armor | 2907 | 2963 | 3018 | 3072 | 3128 | 3183 | 3237 | 3292 | 3348 | 3402 | 3457 | 3512 | 3566 | 3622 | 3677 | 3731 |
| Melee dps | 56.3 | 57.6 | 59.0 | 60.2 | 61.7 | 62.8 | 64.3 | 65.6 | 66.9 | 68.3 | 69.6 | 71.1 | 72.5 | 73.8 | 75.3 | 76.6 |

The first pass's shadow model used Classic-era health (3,090 at 53) and 1.1 x level melee dps (58.3): both 7% low.

---

## 4. What was changed in the two scripts

Every changed value carries a comment with its source and grade. Both still run with plain Python.

`model/heal_model.py`
- Spell rows: all ranks of Lesser Heal, Heal, Greater Heal, Flash Heal, Renew, Prayer of Healing with their own
  per-level growth; **Shield ranks 1-10 with costs** (rank 9: 425 mana, 805 at 55; was assumed 442 / 821);
  **Penance ranks 1-4** (150 / 220 / 270 / 385 mana; 3 bolts of 252 / 400 / 536 / 850; 0.19 a bolt = 0.57 a cast,
  the first pass assumed 0.571); **Prayer of Mending ranks 1-3** (210 / 305 / 390 mana; 172 / 298 / 413 a heal).
- Lesser Heal's cast time and coefficient by rank (1.5 / 2.0 / 2.5 s; 0.429 / 0.571 / 0.714).
- Low-rank rule keyed on the game files' MaxLevel (same results as before for the ranks that matter).
- Spiritual Healing 10% (was 9%); Mental Agility 7% for 2 of 3 points (was 6%).
- Twin Disciplines on Renew and Prayer of Mending, added to Spiritual Healing on Penance, **removed from Shield**.
- Renew ticks and Prayer of Mending heals can crit (were 0).
- Base crit 0.8%, 59.52 Intellect per 1%.
- Pool at 60 = 1096 + 15 x Intellect (was 1436 + 15 x). At 55 it is still a guess, scaled the same way (918).
- Inner Focus: a free top-rank cast at the pull and every 180 s (was once a fight).
- Dark Sacrifice at 60: 1600 + Spirit (the tooltip's 1640 is the level-68 value). Rank 4 at 55: 1,315 health for
  1,315 + Spirit mana; shown as a free per-use line, not put into every dungeon pull.
- Penance's table now prints real numbers for ranks 1-4; a fight table without Prayer of Mending was added.

`model/shadow_model.py`
- Spell bases scale with his level: Mind Blast 8 = 407.4 at 53 (was 417), Shadow Word: Death 4 = 448 at 56 (was
  460.5), Shield 9 = 801 at 54 (was 821), Holy Fire 6 direct 147.5 at 53.
- Improved Mind Flay 2/2: ramp 1.35 a tick, 1.391 x a channel (was 1.25 x).
- Mob health and melee dps by level from the game table (3,317 and 62.8 at 53).
- Shadow Focus 5/5 = 5% (was 4%); +3 levels = 17% miss.
- Vampiric Embrace costs 20 in Shadowform (was 15).
- Pushback from EV-0240: an unshielded Mind Flay in melee lands 61% (was 67%); Mind Blast +0.45 s (was +1.0 s).
  The mob's 2 s swing and 90% hit chance behind those two numbers are still guesses.
- Pool at 53 scaled to the simulator's level-60 base: 4,140 (was 4,400); crit per Intellect 59.52.
- A Twin Disciplines switch (off by default) for Shadow Word: Pain, Mind Flay, Devouring Plague, Shadow Word: Death.

## 5. What changed against the first run, and whether a recommendation flips

Healing (first run at the end of note 03; new run below).

| Quantity | First run | New run | Flips? |
|---|---|---|---|
| 55: Greater Heal 1 / 2 / 3, effective healing per mana | 3.86 / 3.82 / 3.83 | 3.89 / 3.85 / 3.86 | No. Rank still does not matter for mana |
| 55: Greater Heal 3 per second | 668 | 674 | No |
| 55: Heal 4 / Flash Heal 6 / Renew 8 / Renew 6 / Shield 9 per mana | 3.66 / 2.64 / 2.65 / 2.89 / 1.84 | 3.69 / 2.66 / 2.76 / 3.01 / 1.79 | No |
| 55: mana pool, crit | 4,550, 9.7% | 4,218, 9.5% | - |
| 55, 5 min, most healing per second (no Penance, no Mending) | 182 | 180 | No |
| 60: Greater Heal 2 / 5 per mana; Greater Heal 5 per second | 3.75 / 3.64; 828 | 3.78 / 3.68; 835 | No |
| 60: Flash Heal 7 per mana (self-heal 0 / 50 / 100% useful) | 2.54 / 3.41 / 4.27 | 2.56 / 3.43 / 4.30 | No |
| 60: Renew 7 / Renew 10 per mana (35% overheal) | 3.1 / 2.84 | 3.32 / 3.02 | No; Renew is a little better (crits) |
| 60: Shield 10 per mana, deep Holy / with Soul Warding | 1.87 / 5.3 | 1.80 / 5.02 | No |
| 60: Prayer of Mending | rank 1 only: 8.60 per mana | **rank 3: 2,350 effective for 289 mana, 8.14 per mana, 1,566 per cast-second**; rank 1 9.55 | **Yes, the rank**: cast rank 3. Rank 1 is 17% cheaper per point but heals 37% less a cast, and the cooldown, not mana, limits it |
| 60: Penance | rank 1 only: about 7-8 per mana | **rank 4: 3,302 a cast for 308 mana, 8.33 per mana, 1,283 per second** | **Yes, the rank**, and Penance is now clearly the best single-target heal in the game per mana and per second |
| 60 deep Holy, 5 min: healing per second | 375 | **435 (+16%)** | - |
| 60 hybrid, 5 min | 390 (+4% over deep Holy) | **472 (+8.6% over deep Holy)** | No flip, but the hybrid's lead doubled; still under the model's error for a raid where bounces land on several people |
| 60 deep Holy weights, 2 / 5 / 8 min: Spirit | 0.97 / 1.27 / 1.31 | 1.04 / 1.34 / 1.37 | No |
| ... Intellect | 1.41 / 0.77 / 0.52 | 1.52 / 0.84 / 0.58 | No |
| ... 1 mp5 | 1.95 / 2.60 / 2.70 | 2.05 / 2.70 / 2.79 | No |
| ... 1% crit | 3.7 / 2.9 / 2.8 | **5.5 / 5.4 / 5.4** | **Crit is worth about twice what the first pass said in a Mending build** (Mending and Renew crit). 1% crit is about 5.4 healing power, still far under what gear charges for it |
| Litany of Light | 10% (Method) against 20% (simulator comment): open | **10%: the simulator's data agrees with Method** | Settled at B-sim; his tooltip is still the final word |
| Consumable order per silver, 55 and 60 | Lesser Mana Oil, Lesser Mageblood, Lesser Wizard Oil, Lesser Cleric's, Sage's Tea | same order | No |

Shadow (first run at the end of note 04).

| Quantity | First run | New run | Flips? |
|---|---|---|---|
| Best rotation, his pace (30 s between kills) | c2 no Shield: Mind Blast, Pain, Plague, Flay/Blast to the end, 27,380 XP/h | same, 27,269 | No |
| Best rotation, dense camp | c2, 46,969 | c2, 45,963 | No |
| Cast to the end against wand finishing, his pace (a9 against a0) | 26,557 against 19,816 (+34%) | 26,532 against 18,161 (**+46%**) | No; the gap grew (tougher mobs, stronger Mind Flay) |
| ... dense camp (c2 against c3 "wand after the opener") | 46,969 against 38,488 (+22%) | 45,963 against 36,270 (+27%) | No |
| Shield or not at his pace (c1 against c2) | 27,152 against 27,380 | 27,049 against 27,269 | No: level; Shield first only when mobs have 20% more health or hit hard |
| Mind Flay r5, a full channel | 630 damage, 7.63 per mana | **701, 8.49 per mana** | No; Mind Flay is even more clearly the best filler. Never clip the third tick (44% of the channel) |
| Mind Blast r8 at 53 | 654 | 641 | No |
| +16 spell damage (Lesser Wizard Oil), dense camp | +0.8% | +1.4% | No, but spell damage is worth about 60% more than the first run said |
| Shadow Word: Death as the killing blow | +2.5% / +5.3% | +3.0% / +5.1% | No |
| Kill time against his log at 52, 30 s between kills, one Flay | 50.5 s (log median 53.5 s) | 52.3 s | Fits a little better |
| Twin Disciplines 5/5 (new line) | - | +1.0% / +2.4% XP/h | New |

## 6. The questions the task asked again

**Best heal and rank, tank healing.**
- At 55 (no Penance, no Mending): Greater Heal. Ranks 1, 2, 3 cost the same per point (3.89 / 3.85 / 3.86), so
  size it to the hole: rank 3 (1,928 a cast, 674 a second) when the tank is taking it, rank 1 (1,319) when he is
  not. Heal 4 is 5% behind (0.80 of its coefficient at 55, 0.75 at 56, 0.55 at 60) and is the cheap "different
  heal" for Litany.
- At 60 deep Holy: Prayer of Mending **rank 3** on cooldown (8.1 per mana at 4 of 5 heals), Greater Heal 2-3 as the
  filler (3.78 / 3.76), Greater Heal 5 (835 a second) for speed. With the hybrid: Penance **rank 4** on cooldown
  (8.3 per mana, 1,283 a second), Shield 10 at 200 mana (5.0 per mana).

**Spot healing.**
- At 55: Renew 6 (195 mana, 3.01 per mana at 25% waste) if it can wait; Flash Heal 4-6 (2.65 / 2.63 / 2.66 per
  mana, 540 / 662 / 795 effective) if not, sized to the hole.
- At 60: Renew 7 (220 mana after Mental Agility, 3.32 per mana at 35% waste, the best Renew rank at every healing
  power in the table); Flash Heal 5 (2.60) for speed, Flash Heal 7 only for size.

**Are Flash Heal, Renew and Shield worth their mana?**
- Flash Heal: 30% less healing per mana than Greater Heal and, with Divine Fury, less per second too (617 against
  835). Worth it only for speed, or when he is hurt himself: with Holy Binding fully useful it is 4.30 per mana and
  1,036 a second.
- Renew: yes as a weave. 12% behind Greater Heal per mana at 60 at 35% waste, level with it when every tick lands;
  its ticks crit (B-sim).
- Shield: no in deep Holy (1.8 per mana, half of Greater Heal; Twin Disciplines does not help it), yes with Soul
  Warding (5.0). A rank 1 Shield is not a mana trick: 2.0 per mana.

**Stat weights (healing power = 1), level 60, potion + rune + Dark Sacrifice.**

| Fight | With Prayer of Mending: Spirit / Int / mp5 / 1% crit | Without: Spirit / Int / mp5 / 1% crit |
|---|---|---|
| 2 min | 1.04 / 1.52 / 2.05 / 5.5 | 1.34 / 2.08 / 2.87 / 6.0 |
| 5 min | 1.34 / 0.84 / 2.70 / 5.4 | 1.96 / 1.29 / 4.29 / 6.0 |
| 8 min | 1.37 / 0.58 / 2.79 / 5.4 | 2.05 / 0.89 / 4.53 / 6.0 |
| mana lasts | 0.25 / 0.14 / 0 / 7.5 | 0.25 / 0.17 / 0 / 9.2 |

At 55 in a dungeon (no Mending): Spirit 1.71 / 2.55 / 2.73, Intellect 2.47 / 1.48 / 1.01, mp5 3.85 / 5.64 / 6.04,
1% crit 4.0. With Mending talented (rank 2 from level 50): Spirit 1.20 / 1.53 / 1.59, Intellect 1.59 / 0.83 / 0.55.
The shape is the first pass's: Intellect wins short fights, Spirit and mp5 long ones, and Prayer of Mending cuts
every mana stat's weight by a third because it makes healing cheap.

**Shadow rotation ranking.** With Improved Mind Flay at the simulator's 35% a tick: cast to the end beats wand
finishing by 46% at his pace and 27% in a dense camp; the order of the first eight rotations is unchanged. Opener
Mind Blast, Shadow Word: Pain, Devouring Plague, then Mind Flay / Mind Blast to the death, Shadow Word: Death only as
the killing blow. Shield first is level with no Shield at his pace and worse in a dense camp.

## 7. Inputs that are still guesses

**His own sheet (not synced, the largest unknowns):** Intellect (220 at 55, 270 at 60), Spirit (240 / 312 Holy, 215
Shadow), spell crit, mana pool, maximum health (3,300), armor, healing power beyond the per-item sum (325), Shadow
spell power (160), mp5. The level-60 set is other people's medians, not his.
**His talents:** which points he has at 53-55 in either spec (Meditation, Twin Disciplines, Shadow Focus, Darkness,
Shadow Weaving, Improved Mind Flay, Mental Agility ranks are all assumed).
**Below level 60:** base mana and base health (the simulator is level 60 only); base crit and crit per Intellect are
the level-60 values.
**Fights:** overheal shares (15 / 25 / 10% dungeon, 25 / 35 / 15% raid), half of casts alternating for Litany, 4 of
5 Mending heals landing, idle blocks of 10 s, one potion and rune per 2 minutes.
**Shadow model:** time between kills (fitted to his loot log), a creature health multiplier of 1.0, the mob's swing
speed and hit chance, the 4.5 s before a mob reaches him, Shadow Weaving's 6% average, kill XP formula (fits three of
his kills), drink and eat rates, the armor formula's constants, Cannibalize in Shadowform.
**From the simulator but unmeasured there:** Inner Focus's cooldown restart (ruling R-0015, "evidence pending"),
Spiritual Guidance in Shadowform, Power Infusion on the Shield, Renew and DoT crits (row attribute, no log count
quoted), Improved Mind Flay compounding rather than adding (code reading of "X% more than its previous").

## Corrections to the README (and to notes 01-04)

1. **Improved Mind Flay is 18% / 35% a tick in the simulator's current data** (commit of Dec 24), compounding. The
   README's "each tick 20% stronger" is the November value; note 02's "25% or 35%: open" closes at 35% (B-sim).
2. **Litany of Light: 10% at 2/2** in the simulator's talent curve; the "20%" was a stale code comment. Note 03's
   open question closes at 10% (B-sim, agreeing with Method).
3. **Spiritual Healing is 3 / 7 / 10%**, not 9% at 3/3 (B-measured).
4. **Twin Disciplines** reaches Renew, Prayer of Mending, Penance, Holy Nova, Shadow Word: Pain, Mind Flay,
   Devouring Plague and Shadow Word: Death; not Shield and not Mind Blast (B-sim masks; Mending B-measured).
5. **Renew ticks can crit** (B-sim, row attribute).
6. **Dark Sacrifice at 60 is 1,600 + Spirit**, not 1,640 (the tooltip prints the level-68 value). His rank at 53-59
   is rank 4: 5 x (258 + level - 50) health for the same mana plus Spirit: 1,305 at 53, 1,315 at 55.
7. **Vampiric Embrace**: 40 mana, 30 s duration, 30 s cooldown; his self-heal is 20% (B-measured).
8. **Priest pool at 60 is 1096 + 15 x Intellect**; base spell crit 0.8%; 59.5 Intellect per 1%.
9. **Shield ranks 1-9 have known costs** (45 / 80 / 130 / 175 / 210 / 250 / 300 / 355 / 425); the Shield's 0.10
   is of healing power and is confirmed in the game rows (still not log-measured).
10. **Penance ranks 2-4 cost 220 / 270 / 385; Prayer of Mending ranks 2-3 cost 305 / 390 and heal 298 / 413.**
11. **Mental Strength is 2% a rank (10%)**, Mental Agility 3 / 7 / 10%, Meditation 17 / 33 / 50%.
12. Blackrock Depths and the other level 50+ dungeons multiply creature melee and spell damage by 1.1.

## Open in-game checks

1. His character sheet in both specs: Intellect, Spirit, mana, spell crit, healing and Shadow spell power, armor,
   health. This is the single most valuable reading: every "still a guess" line above about him closes.
2. Improved Mind Flay's tooltip (35%?) and three consecutive Mind Flay ticks in the combat log (1 : 1.35 : 1.82 if
   it compounds, 1 : 1.35 : 1.70 if it adds).
3. Litany of Light's tooltip (5% / 10%?) and the mana returned by Renew after a Greater Heal (41 for rank 10 at 10%).
4. Whether a Renew tick ever crits in his log.
5. Dark Sacrifice's tooltip at 53 (the model says 263 x 5 at 55).
6. Health of five ordinary level 53-55 mobs he kills (the table says 3,317 / 3,458 / 3,602 for multiplier 1.0).
7. Cannibalize while in Shadowform (carried over from the README).

## Recommendations for Edgarr (free unless stated; best first)

1. **Never clip Mind Flay.** The third tick is 44% of the channel at 35% a tick. Shield or step back rather than
   channel while a mob is hitting him: one landed hit removes the third tick.
2. **Shadow: keep casting to the kill** (Mind Blast, Pain, Plague, Flay / Blast, Shadow Word: Death to finish). 46%
   more XP an hour than opening and wanding at his pace.
3. **At 60, train and cast the top rank of Prayer of Mending (and of Penance if hybrid).** They are limited by
   cooldown, not mana, so the low rank's better efficiency is the wrong trade.
4. **Holy at 55: Greater Heal sized to the damage, Heal 4 as the Litany partner, Renew 6 on a target that can wait.**
   Flash Heal and Shield are for speed only.
5. **Blackrock Depths hits 10% harder than its level suggests**: carry the mana potions there first.
6. **Spell damage is worth more than the first pass said for Shadow** (+16 = +1.4% XP an hour in a dense camp), so
   the README's Wizard Oil and Lobster Stew choice stands on a slightly firmer footing; no purchase changes.
7. **Crit is not worth buying for healing** (5.4 healing power per 1%), in either build.

---

## New model output: `python3 model/heal_model.py` (Dec 25, 2026, after the changes)

```
# heal_model.py output (WoW: Forever priest healing model, Dec 25, 2026)

Assumed stat totals (not synced by the addon):
  (a) level 55, current gear: {'level': 55, 'heal': 325.0, 'int': 220.0, 'spirit': 240.0, 'mp5': 2.0, 'crit_extra': 0.0, 'base_mana': 918.0}
  (b) level 60, pre-raid:     {'level': 60, 'heal': 485.0, 'int': 270.0, 'spirit': 312.0, 'mp5': 20.0, 'crit_extra': 0.0, 'base_mana': 1096.0}
  Not modelled for want of a number: Holy Nova (data now known (B-sim): rank 5 at 52 = 635 mana, heals 238 + 0.8/level, 0.107 of healing power; rank 6 at 60 = 750 mana, 311. Needs a group-damage model, so it is not in the fight mix); Lightwell (data now known (B-sim): 225 / 295 / 365 mana, 1.5 s cast, 10 min cooldown, each drink 800 / 1165 / 1600 over 10 s, no coefficient on the row. Depends on others clicking it); Desperate Prayer (Dwarf quest spell (A): not available to an Undead priest); Divine Aegis, Inspiration, Renewed Hope (talent effects on other people's damage taken or crit)

### (a) Level 55 dungeon, every rank he has (overheal 15% direct, 25% Renew, 10% Shield)
healing power 385, crit 9.5%, mana 4218, regen casting 93 mp5 / idle 183 mp5
spell                    lvl coef kept   mana  cast   heal   eff. per mana per sec
Lesser Heal 1              1      0.10     24   1.5     75     65     2.73      44
Lesser Heal 2              4      0.10     36   2.0    131    115     3.19      57
Lesser Heal 3             10      0.10     60   2.5    216    189     3.15      76
Heal 1                    16      0.10    124   2.5    344    301     2.43     120
Heal 2                    22      0.20    164   2.5    501    438     2.67     175
Heal 3                    28      0.50    204   2.5    779    680     3.34     272
Heal 4                    34      0.80    244   2.5   1031    901     3.69     360
Greater Heal 1            40      1.00    296   2.5   1319   1153     3.89     461
Greater Heal 2            46      1.00    364   2.5   1604   1401     3.85     561
Greater Heal 3            52      1.00    436   2.5   1928   1685     3.86     674
Flash Heal 1              20      0.10    119   1.5    242    211     1.78     141
Flash Heal 2              26      0.40    147   1.5    359    313     2.13     209
Flash Heal 3              32      0.70    176   1.5    484    423     2.41     282
Flash Heal 4              38      1.00    204   1.5    618    540     2.65     360
Flash Heal 5              44      1.00    252   1.5    758    662     2.63     441
Flash Heal 6              50      1.00    299   1.5    910    795     2.66     530
Renew 1                    8      0.10     28   1.5     96     75     2.62      50  ticks can crit (B-sim)
Renew 2                   14      0.10     62   1.5    131    101     1.64      68  ticks can crit (B-sim)
Renew 3                   20      0.10    100   1.5    189    146     1.46      97  ticks can crit (B-sim)
Renew 4                   26      0.40    133   1.5    363    281     2.11     187  ticks can crit (B-sim)
Renew 5                   32      0.70    162   1.5    548    424     2.63     283  ticks can crit (B-sim)
Renew 6                   38      1.00    195   1.5    757    585     3.01     390  ticks can crit (B-sim)
Renew 7                   44      1.00    238   1.5    872    675     2.84     450  ticks can crit (B-sim)
Renew 8                   50      1.00    290   1.5   1034    800     2.76     533  ticks can crit (B-sim)
Prayer of Healing 1       30      0.80    390   3.0    301    263     0.67      88  per target
Prayer of Healing 2       40      1.00    532   3.0    423    369     0.69     123  per target
Prayer of Healing 3       50      1.00    732   3.0    569    497     0.68     166  per target
Power Word: Shield 1       6      1.00     45   1.5    100     90     2.01      60
Power Word: Shield 2      12      1.00     80   1.5    158    143     1.78      95
Power Word: Shield 3      18      1.00    130   1.5    249    224     1.72     149
Power Word: Shield 4      24      1.00    175   1.5    346    311     1.78     207
Power Word: Shield 5      30      1.00    210   1.5    432    388     1.85     259
Power Word: Shield 6      36      1.00    250   1.5    534    480     1.92     320
Power Word: Shield 7      42      1.00    300   1.5    620    558     1.86     372
Power Word: Shield 8      48      1.00    355   1.5    738    664     1.87     443
Power Word: Shield 9      54      1.00    425   1.5    844    759     1.79     506
Penance 1                 30      0.80    120   2.0   1098    960     8.00     480  (talent not taken in this build)
Penance 2                 40      1.00    176   2.0   1663   1453     8.25     726  (talent not taken in this build)
Penance 3                 50      1.00    216   2.0   2123   1855     8.59     928  (talent not taken in this build)
Prayer of Mending 1       40      1.00    168   1.5    389   1361     8.10     907  (talent not taken in this build)  5 heals, 80% of them counted
Prayer of Mending 2       50      1.00    244   1.5    535   1870     7.66    1246  (talent not taken in this build)  5 heals, 80% of them counted

### (b) Level 60 raid, deep Holy 16/35 (overheal 25% direct, 35% Renew, 15% Shield)
healing power 563, crit 10.8%, mana 5551, regen casting 133 mp5 / idle 246 mp5
spell                    lvl coef kept   mana  cast   heal   eff. per mana per sec
Lesser Heal 1              1      0.10     24   1.5     83     65     2.70      43
Lesser Heal 2              4      0.10     36   2.0    143    111     3.08      55
Lesser Heal 3             10      0.10     60   2.5    230    179     2.98      72
Heal 1                    16      0.10    124   2.5    361    281     2.26     112
Heal 2                    22      0.10    164   2.5    482    374     2.28     150
Heal 3                    28      0.25    204   2.5    730    567     2.78     227
Heal 4                    34      0.55    244   2.5   1033    802     3.29     321
Greater Heal 1            40      0.85    296   2.5   1408   1094     3.69     437
Greater Heal 2            46      1.00    364   2.5   1772   1376     3.78     551
Greater Heal 3            52      1.00    436   2.5   2110   1640     3.76     656
Greater Heal 4            58      1.00    524   2.5   2507   1948     3.72     779
Greater Heal 5            60      1.00    568   2.5   2687   2088     3.68     835
Flash Heal 1              20      0.10    119   1.5    250    195     1.64     130
Flash Heal 2              26      0.15    147   1.5    326    253     1.72     169
Flash Heal 3              32      0.45    176   1.5    477    370     2.11     247
Flash Heal 4              38      0.75    204   1.5    636    494     2.42     329
Flash Heal 5              44      1.00    252   1.5    842    654     2.60     436
Flash Heal 6              50      1.00    299   1.5    994    773     2.58     515
Flash Heal 7              56      1.00    361   1.5   1192    926     2.56     617
Renew 1                    8      0.10     26   1.5    117     79     3.00      53  ticks can crit (B-sim)
Renew 2                   14      0.10     57   1.5    152    103     1.79      68  ticks can crit (B-sim)
Renew 3                   20      0.10     92   1.5    209    142     1.53      95  ticks can crit (B-sim)
Renew 4                   26      0.15    123   1.5    282    191     1.55     127  ticks can crit (B-sim)
Renew 5                   32      0.45    150   1.5    529    358     2.40     239  ticks can crit (B-sim)
Renew 6                   38      0.75    180   1.5    800    541     3.00     361  ticks can crit (B-sim)
Renew 7                   44      1.00    220   1.5   1078    730     3.32     486  ticks can crit (B-sim)
Renew 8                   50      1.00    268   1.5   1239    839     3.13     559  ticks can crit (B-sim)
Renew 9                   56      1.00    321   1.5   1424    964     3.00     643  ticks can crit (B-sim)
Renew 10                  60      1.00    361   1.5   1609   1089     3.02     726  ticks can crit (B-sim)
Prayer of Healing 1       30      0.55    390   3.0    301    234     0.60      78  per target
Prayer of Healing 2       40      1.00    532   3.0    479    372     0.70     124  per target
Prayer of Healing 3       50      1.00    732   3.0    631    490     0.67     163  per target
Prayer of Healing 4       60      1.00    978   3.0    818    636     0.65     212  per target
Prayer of Healing 5       60      1.00   1016   3.0    891    692     0.68     231  per target
Power Word: Shield 1       6      1.00     42   1.5    118    101     2.40      67
Power Word: Shield 2      12      1.00     74   1.5    176    150     2.01     100
Power Word: Shield 3      18      1.00    121   1.5    267    227     1.88     151
Power Word: Shield 4      24      1.00    163   1.5    363    309     1.90     206
Power Word: Shield 5      30      1.00    195   1.5    449    382     1.96     255
Power Word: Shield 6      36      1.00    232   1.5    551    469     2.02     312
Power Word: Shield 7      42      1.00    279   1.5    638    543     1.94     362
Power Word: Shield 8      48      1.00    330   1.5    756    642     1.95     428
Power Word: Shield 9      54      1.00    395   1.5    878    747     1.89     498
Power Word: Shield 10     60      1.00    465   1.5    984    837     1.80     558
Penance 1                 30      0.55    120   2.0   1099    854     7.12     427  (talent not taken in this build)
Penance 2                 40      1.00    176   2.0   1779   1383     7.86     691  (talent not taken in this build)
Penance 3                 50      1.00    216   2.0   2258   1754     8.12     877  (talent not taken in this build)
Penance 4                 60      1.00    308   2.0   3302   2565     8.33    1283  (talent not taken in this build)
Prayer of Mending 1       40      1.00    156   1.5    478   1484     9.55     990  5 heals, 80% of them counted
Prayer of Mending 2       50      1.00    226   1.5    623   1937     8.58    1291  5 heals, 80% of them counted
Prayer of Mending 3       60      1.00    289   1.5    756   2350     8.14    1566  5 heals, 80% of them counted

### (b2) Level 60, hybrid 21/30 (Penance, Soul Warding)
healing power 563, crit 10.8%, mana 5551, regen casting 133 mp5 / idle 246 mp5
spell                    lvl coef kept   mana  cast   heal   eff. per mana per sec
Lesser Heal 1              1      0.10     24   1.5     83     65     2.70      43
Lesser Heal 2              4      0.10     36   2.0    143    111     3.08      55
Lesser Heal 3             10      0.10     60   2.5    230    179     2.98      72
Heal 1                    16      0.10    124   2.5    361    281     2.26     112
Heal 2                    22      0.10    164   2.5    482    374     2.28     150
Heal 3                    28      0.25    204   2.5    730    567     2.78     227
Heal 4                    34      0.55    244   2.5   1033    802     3.29     321
Greater Heal 1            40      0.85    296   2.5   1408   1094     3.69     437
Greater Heal 2            46      1.00    364   2.5   1772   1376     3.78     551
Greater Heal 3            52      1.00    436   2.5   2110   1640     3.76     656
Greater Heal 4            58      1.00    524   2.5   2507   1948     3.72     779
Greater Heal 5            60      1.00    568   2.5   2687   2088     3.68     835
Flash Heal 1              20      0.10    119   1.5    250    195     1.64     130
Flash Heal 2              26      0.15    147   1.5    326    253     1.72     169
Flash Heal 3              32      0.45    176   1.5    477    370     2.11     247
Flash Heal 4              38      0.75    204   1.5    636    494     2.42     329
Flash Heal 5              44      1.00    252   1.5    842    654     2.60     436
Flash Heal 6              50      1.00    299   1.5    994    773     2.58     515
Flash Heal 7              56      1.00    361   1.5   1192    926     2.56     617
Renew 1                    8      0.10     28   1.5    117     79     2.78      53  ticks can crit (B-sim)
Renew 2                   14      0.10     62   1.5    152    103     1.66      68  ticks can crit (B-sim)
Renew 3                   20      0.10    100   1.5    209    142     1.42      95  ticks can crit (B-sim)
Renew 4                   26      0.15    133   1.5    282    191     1.44     127  ticks can crit (B-sim)
Renew 5                   32      0.45    162   1.5    529    358     2.22     239  ticks can crit (B-sim)
Renew 6                   38      0.75    195   1.5    800    541     2.78     361  ticks can crit (B-sim)
Renew 7                   44      1.00    238   1.5   1078    730     3.07     486  ticks can crit (B-sim)
Renew 8                   50      1.00    290   1.5   1239    839     2.90     559  ticks can crit (B-sim)
Renew 9                   56      1.00    347   1.5   1424    964     2.78     643  ticks can crit (B-sim)
Renew 10                  60      1.00    390   1.5   1609   1089     2.80     726  ticks can crit (B-sim)
Prayer of Healing 1       30      0.55    390   3.0    301    234     0.60      78  per target
Prayer of Healing 2       40      1.00    532   3.0    479    372     0.70     124  per target
Prayer of Healing 3       50      1.00    732   3.0    631    490     0.67     163  per target
Prayer of Healing 4       60      1.00    978   3.0    818    636     0.65     212  per target
Prayer of Healing 5       60      1.00   1016   3.0    891    692     0.68     231  per target
Power Word: Shield 1       6      1.00     18   1.5    142    121     6.70      80
Power Word: Shield 2      12      1.00     32   1.5    212    180     5.62     120
Power Word: Shield 3      18      1.00     52   1.5    320    272     5.23     181
Power Word: Shield 4      24      1.00     70   1.5    436    371     5.29     247
Power Word: Shield 5      30      1.00     84   1.5    539    458     5.46     306
Power Word: Shield 6      36      1.00    100   1.5    662    562     5.62     375
Power Word: Shield 7      42      1.00    120   1.5    766    651     5.43     434
Power Word: Shield 8      48      1.00    142   1.5    907    771     5.43     514
Power Word: Shield 9      54      1.00    170   1.5   1054    896     5.27     597
Power Word: Shield 10     60      1.00    200   1.5   1181   1004     5.02     669
Penance 1                 30      0.55    120   2.0   1099    854     7.12     427
Penance 2                 40      1.00    176   2.0   1779   1383     7.86     691
Penance 3                 50      1.00    216   2.0   2258   1754     8.12     877
Penance 4                 60      1.00    308   2.0   3302   2565     8.33    1283
Prayer of Mending 1       40      1.00    168   1.5    478   1484     8.84     990  (talent not taken in this build)  5 heals, 80% of them counted
Prayer of Mending 2       50      1.00    244   1.5    623   1937     7.94    1291  (talent not taken in this build)  5 heals, 80% of them counted
Prayer of Mending 3       60      1.00    312   1.5    756   2350     7.53    1566  (talent not taken in this build)  5 heals, 80% of them counted

### (a) Level 55 dungeon: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    31577     263   7641      3.89    1.71  2.47  3.85     4.0   Greater Heal 1 57%, (idle) 43%
   5 m  mana    53883     180  12176      3.89    2.55  1.48  5.64     4.0   (idle) 61%, Greater Heal 1 39%
   8 m  mana    80530     168  17910      3.89    2.73  1.01  6.04     4.0   (idle) 64%, Greater Heal 1 36%
 burst  time              674                     0.25  0.10  0.00     5.9   (mana ignored: the weights when mana lasts)

### (a2) Level 55 dungeon with Penance talented (rank 3 from 50): the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    41661     347   7641      3.89    1.72  2.53  3.90     5.4   Greater Heal 1 42%, (idle) 42%, Penance 3 17%
   5 m  mana    79092     264  12176      3.89    2.59  1.54  5.76     6.0   (idle) 60%, Greater Heal 1 24%, Penance 3 17%
   8 m  mana   120865     252  17910      3.89    2.78  1.07  6.18     6.1   (idle) 62%, Greater Heal 1 21%, Penance 3 17%
 burst  time              716                     0.25  0.11  0.00     6.4   (mana ignored: the weights when mana lasts)

### (a3) Level 55 dungeon with Prayer of Mending talented (rank 2 from 50): the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    42830     357   7641      3.89    1.20  1.59  2.46     3.5   (idle) 48%, Greater Heal 1 37%, Prayer of Mending 2 15%
   5 m  mana    82016     273  12176      3.89    1.53  0.83  3.08     3.3   (idle) 66%, Greater Heal 1 19%, Prayer of Mending 2 15%
   8 m  mana   125542     262  17910      3.89    1.59  0.55  3.19     3.3   (idle) 69%, Greater Heal 1 16%, Prayer of Mending 2 15%
 burst  time              760                     0.25  0.08  0.00     4.8   (mana ignored: the weights when mana lasts)

### (b) Level 60 raid, deep Holy: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    70498     587  14368      3.78    1.04  1.52  2.05     5.5   Greater Heal 2 64%, (idle) 21%, Prayer of Mending 3 15%
   5 m  mana   130455     435  22870      3.78    1.34  0.84  2.70     5.4   (idle) 49%, Greater Heal 2 36%, Prayer of Mending 3 15%
   8 m  mana   200940     419  34373      3.78    1.37  0.58  2.79     5.4   (idle) 52%, Greater Heal 2 33%, Prayer of Mending 3 15%
 burst  time              945                     0.25  0.14  0.00     7.5   (mana ignored: the weights when mana lasts)

### (b2) Level 60 raid, hybrid: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    74985     625  14368      3.78    1.65  2.73  3.77     7.7   Greater Heal 2 42%, Power Word: Shield 9 30%, Penance 4 17%, (idle) 11%
   5 m  mana   141674     472  22870      3.78    2.85  2.00  6.68     9.0   (idle) 39%, Power Word: Shield 9 30%, Penance 4 17%, Greater Heal 2 14%
   8 m  mana   218889     456  34373      3.78    3.07  1.42  7.28     9.2   (idle) 42%, Power Word: Shield 9 30%, Penance 4 17%, Greater Heal 2 11%
 burst  time              910                     0.25  0.19  0.00    10.2   (mana ignored: the weights when mana lasts)

### (b3) Level 60 raid, deep Holy, no potion, rune or Dark Sacrifice: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    50771     423   8746      3.78    1.33  2.00  2.76     5.4   (idle) 51%, Greater Heal 2 34%, Prayer of Mending 3 15%
   5 m  mana    97711     326  13538      3.78    1.70  1.05  3.47     5.2   (idle) 69%, Greater Heal 2 16%, Prayer of Mending 3 15%
   8 m  mana   144652     301  18331      3.78    1.83  0.73  3.71     5.1   (idle) 73%, Prayer of Mending 3 15%, Greater Heal 2 12%
 burst  time              945                     0.25  0.14  0.00     7.5   (mana ignored: the weights when mana lasts)

### (b4) Level 60 raid, deep Holy WITHOUT Prayer of Mending: the most healing a fight allows, and stat weights (healing power = 1)
 fight limit  healing per sec   mana heal/mana  Spirit   Int   mp5 1% crit   mix
   2 m  mana    55178     460  14368      3.78    1.34  2.08  2.87     6.0   Greater Heal 2 84%, (idle) 16%
   5 m  mana    92156     307  22870      3.78    1.96  1.29  4.29     6.0   Greater Heal 2 56%, (idle) 44%
   8 m  mana   139661     291  34373      3.78    2.05  0.89  4.53     6.0   Greater Heal 2 53%, (idle) 47%
 burst  time              835                     0.25  0.17  0.00     9.2   (mana ignored: the weights when mana lasts)

### (a) Level 55 dungeon: how long mana lasts at a steady healing need
need/s    lasts   cheapest mix that meets it
   100  60+ min   (idle) 70%, Greater Heal 1 30%
   150   16.6 m   (idle) 67%, Greater Heal 1 33%
   200    3.3 m   (idle) 57%, Greater Heal 1 43%
   250    2.2 m   Greater Heal 1 54%, (idle) 46%
   300    1.6 m   Greater Heal 1 65%, (idle) 35%
   400    1.1 m   Greater Heal 1 87%, (idle) 13%

### (b) Level 60 raid, deep Holy: how long mana lasts at a steady healing need
need/s    lasts   cheapest mix that meets it
   200  60+ min   (idle) 60%, Greater Heal 2 25%, Prayer of Mending 3 15%
   300  60+ min   (idle) 60%, Greater Heal 2 25%, Prayer of Mending 3 15%
   400    9.4 m   (idle) 55%, Greater Heal 2 30%, Prayer of Mending 3 15%
   500    2.7 m   Greater Heal 2 48%, (idle) 37%, Prayer of Mending 3 15%
   600    1.9 m   Greater Heal 2 66%, (idle) 19%, Prayer of Mending 3 15%
   800    1.2 m   Greater Heal 3 79%, Prayer of Mending 3 15%, Greater Heal 4 6%

### (a) Level 55: Prayer of Healing 3 against Greater Heal 3 (3.86 per mana, 674 per second)
hurt in the group   heal per mana per sec
                1    497     0.68     166
                2    995     1.36     332
                3   1492     2.04     497
                4   1990     2.72     663
                5   2487     3.40     829

### (b) Level 60: Prayer of Healing 5 against Greater Heal 5 (3.68 per mana, 835 per second)
hurt in the group   heal per mana per sec
                1    692     0.68     231
                2   1385     1.36     462
                3   2077     2.04     692
                4   2769     2.72     923
                5   3461     3.41    1154

### (b) Level 60: Prayer of Healing 2 against Greater Heal 5 (3.68 per mana, 835 per second)
hurt in the group   heal per mana per sec
                1    372     0.70     124
                2    744     1.40     248
                3   1115     2.10     372
                4   1487     2.80     496
                5   1859     3.49     620

### (a) Level 55 dungeon: what each consumable adds (5-minute fights, 40% of the buff's time in fights)
baseline: 180 healing a second over the fight (mana-limited), burst 674 a second; one more mana is worth 3.89 healing
item                                            price +heal/s fight +burst/s healing per silver
Lesser Mana Oil, 5 charges                      14.0s           9.9      6.6               2547
Lesser Mageblood Elixir                          3.5s           4.3      0.0               1786
Lesser Wizard Oil, 5 charges                    11.0s           2.1      5.3                672
Lesser Cleric's Elixir                           8.0s           2.6      6.6                462
Sage's Tea (Well Fed)                           10.0s           5.6     14.5                407
Greater Mageblood Elixir (55)                   62.0s          14.5      0.0                336
Bat Hachee (Well Fed)                            9.0s           3.8      0.6                304
Wicked Smoothie (Well Fed)                      17.0s           6.5      1.6                277
Greater Cleric's Elixir (55)                    27.0s           5.1     13.2                274
Elixir of Greater Intellect, no mage            26.0s           4.7      0.8                263
Wizard Oil, 5 charges                           55.0s           3.1      7.9                202
Cleric's Elixir                                 64.0s           3.8      9.9                 87
Elixir of the Mongoose: 2% crit if it counts    30.0s           1.0      3.9                 49
Flask of Distilled Wisdom                      1500.0s          24.1      0.0                 46
Elixir of the Sages etc: 2% crit only          125.0s           1.0      3.9                 12
per use (one fight)                             price      +healing          healing per silver
Greater Mana Potion (700-900)                    1.6s          2894                        1809
Superior Mana Potion (900-1500)                 31.0s          4341                         140
Major Mana Potion (1350-2250)                   84.0s          6512                          78
Dark Rune (900-1500, costs health)             140.0s          4341                          31
Night Dragon's Breath (394-456)                  0.0s          1538                        free
Dark Sacrifice r4 at 55 (1,315 health -> 1,555)   0.0s          5626                        free
Major Mender s Potion (+88 for 30 s)            50.0s           870                          17   and it costs the mana potion it replaces: -4674 healing when mana-limited

### (b) Level 60 raid: what each consumable adds (5-minute fights, 40% of the buff's time in fights)
baseline: 435 healing a second over the fight (mana-limited), burst 945 a second; one more mana is worth 3.78 healing
item                                            price +heal/s fight +burst/s healing per silver
Lesser Mana Oil, 5 charges                      14.0s          12.3      8.1               3163
Lesser Mageblood Elixir                          3.5s           4.2      0.0               1732
Lesser Wizard Oil, 5 charges                    11.0s           4.2      6.4               1363
Lesser Cleric's Elixir                           8.0s           5.2      8.1                937
Sage's Tea (Well Fed)                           10.0s          11.5     17.7                825
Greater Cleric's Elixir (55)                    27.0s          10.4     16.1                555
Wizard Oil, 5 charges                           55.0s           6.2      9.7                409
Bat Hachee (Well Fed)                            9.0s           4.4      1.1                351
Greater Mageblood Elixir (55)                   62.0s          14.0      0.0                326
Elixir of Greater Intellect, no mage            26.0s           5.5      1.4                303
Wicked Smoothie (Well Fed)                      17.0s           7.0      2.0                296
Cleric's Elixir                                 64.0s           7.8     12.1                176
Elixir of the Mongoose: 2% crit if it counts    30.0s           2.8      6.1                134
Flask of Distilled Wisdom                      1500.0s          23.4      0.0                 45
Elixir of the Sages etc: 2% crit only          125.0s           2.8      6.1                 32
per use (one fight)                             price      +healing          healing per silver
Greater Mana Potion (700-900)                    1.6s          2807                        1754
Superior Mana Potion (900-1500)                 31.0s          4211                         136
Major Mana Potion (1350-2250)                   84.0s          6316                          75
Dark Rune (900-1500, costs health)             140.0s          4211                          30
Night Dragon's Breath (394-456)                  0.0s          1491                        free
Dark Sacrifice r4 at 55 (1,315 health -> 1,555)   0.0s          5456                        free
Major Mender s Potion (+88 for 30 s)            50.0s          1064                          21   and it costs the mana potion it replaces: -6807 healing when mana-limited

### Our older weights (priest-stat-weights.py) against this model
older, mana runs out: Spirit 2.0, Intellect 1.6, 1 mp5 5.7; older, mana lasts: Spirit 0.25
55 dungeon  2 min (mana-limited): Spirit 1.71, Int 2.47, mp5 3.85, 1% crit 4.0
55 dungeon  5 min (mana-limited): Spirit 2.55, Int 1.48, mp5 5.64, 1% crit 4.0
55 dungeon  8 min (mana-limited): Spirit 2.73, Int 1.01, mp5 6.04, 1% crit 4.0
60 raid     2 min (mana-limited): Spirit 1.04, Int 1.52, mp5 2.05, 1% crit 5.5
60 raid     5 min (mana-limited): Spirit 1.34, Int 0.84, mp5 2.70, 1% crit 5.4
60 raid     8 min (mana-limited): Spirit 1.37, Int 0.58, mp5 2.79, 1% crit 5.4

### Sensitivity: what the unknowns move (level 60 raid, 5 minutes)
baseline (deep Holy, Litany 10%, half the casts alternate) healing  130455 ( +0.0%)  Spirit 1.34 Int 0.84 mp5 2.70
Litany of Light refunds 20% (not what the simulator's data says) healing  136327 ( +4.5%)  Spirit 1.35 Int 0.86 mp5 2.75
every cast alternates (Litany on all)                      healing  136327 ( +4.5%)  Spirit 1.35 Int 0.86 mp5 2.75
no Litany at all                                           healing  125228 ( -4.0%)  Spirit 1.33 Int 0.83 mp5 2.64
deep Holy without Prayer of Mending                        healing   92156 (-29.4%)  Spirit 1.96 Int 1.29 mp5 4.29
Prayer of Mending: only 3 of 5 heals count                 healing  112834 (-13.5%)  Spirit 1.53 Int 0.97 mp5 3.16
hybrid 21/30 (Penance 4, Soul Warding shields)             healing  141674 ( +8.6%)  Spirit 2.85 Int 2.00 mp5 6.68
no runes                                                   healing  122034 ( -6.5%)  Spirit 1.43 Int 0.89 mp5 2.86
no potions, no runes, no Dark Sacrifice                    healing  102694 (-21.3%)  Spirit 1.63 Int 1.01 mp5 3.32
Spirit constant 13 instead of 12.5 per tick                healing  130619 ( +0.1%)  Spirit 1.34 Int 0.84 mp5 2.69
pool 340 larger (the first pass's base mana 1,436)         healing  131648 ( +0.9%)  Spirit 1.33 Int 0.84 mp5 2.67
Spiritual Healing 9% (the first pass)                      healing  129270 ( -0.9%)  Spirit 1.34 Int 0.84 mp5 2.70
Inner Focus once a fight (the first pass)                  healing  127964 ( -1.9%)  Spirit 1.37 Int 0.85 mp5 2.74
overheal 40% on direct heals instead of 25%                healing  108784 (-16.6%)  Spirit 1.03 Int 0.62 mp5 1.92
idle blocks of 20 s (more time outside the rule)           healing  133254 ( +2.1%)  Spirit 1.37 Int 0.80 mp5 2.55

### Downranking: healing per mana by rank and healing power (level 60, deep Holy talents, raw heal)
rank             heal at 563    300    563    800   1000   1200
Greater Heal 1          1408   3.81   4.48   5.08   5.59   6.10
Greater Heal 2          1772   3.94   4.58   5.16   5.65   6.13
Greater Heal 3          2110   4.02   4.56   5.04   5.44   5.85
Greater Heal 4          2507   4.06   4.50   4.91   5.24   5.58
Greater Heal 5          2687   4.04   4.45   4.82   5.13   5.45
Flash Heal 4             636   2.53   2.96   3.35   3.68   4.01
Flash Heal 5             842   2.71   3.18   3.60   3.95   4.31
Flash Heal 6             994   2.76   3.16   3.51   3.81   4.11
Flash Heal 7            1192   2.81   3.14   3.43   3.68   3.93
Renew 6                  800   3.00   4.19   5.27   6.18   7.09
Renew 7                 1078   3.33   4.63   5.81   6.81   7.80
Renew 8                 1239   3.30   4.37   5.33   6.15   6.96
Renew 9                 1424   3.30   4.20   5.00   5.68   6.36
Renew 10                1609   3.42   4.22   4.94   5.54   6.15
Heal 4                  1033   3.46   3.98   4.46   4.86   5.26

### Flash Heal with Holy Binding (half of it also heals him, if he is hurt), level 60, 25% overheal
Greater Heal 5: 3.68 per mana, 835 per second, 2.5 s cast
Flash Heal 7, self-heal 0% useful: 2.56 per mana, 617 per second
Flash Heal 7, self-heal 50% useful: 3.43 per mana, 827 per second
Flash Heal 7, self-heal 100% useful: 4.30 per mana, 1036 per second

### Penance ranks 1-4 against Greater Heal 5 (level 60, hybrid 21/30; costs and bolts from the simulator)
Greater Heal 5: 3.68 effective healing per mana, 835 per second
Penance 1:  1099 a cast (  854 effective) in 2 s for 120 mana: 7.12 per mana, 427 per second, coefficient share kept 0.55
Penance 2:  1779 a cast ( 1383 effective) in 2 s for 176 mana: 7.86 per mana, 691 per second, coefficient share kept 1.00
Penance 3:  2258 a cast ( 1754 effective) in 2 s for 216 mana: 8.12 per mana, 877 per second, coefficient share kept 1.00
Penance 4:  3302 a cast ( 2565 effective) in 2 s for 308 mana: 8.33 per mana, 1283 per second, coefficient share kept 1.00
```

## New model output: `python3 model/shadow_model.py` (Dec 25, 2026, after the changes)

```
Shadow kill model.  Kill XP only (Well Fed +5% in, rested out unless stated).  fight = seconds from first
cast to death; cycle = seconds per kill with looting, walking and rests; mana = spent per kill; rest% =
share of time sitting to drink or eat; kills/h includes rests, no-rest = kills/h if rests took no time.
Inputs and their grades: see the docstring.  Mob health varies +-15% from pull to pull.

Level 53: mana pool 4140, spell power 160, Spirit 215, wand 62.5 dps after talent
Damage and mana per cast in Shadowform at that spell power (expected, with crit and miss):
  Mind Blast r8                             641 dmg    155 mana   4.14 dmg/mana     427 dmg per cast-second     367 over the wand
  SW:Pain r7 (18 s)                        1042 dmg    192 mana   5.41 dmg/mana     695 dmg per cast-second     635 over the wand
  Mind Flay r5 (3 s, improved)              701 dmg     82 mana   8.49 dmg/mana     234 dmg per cast-second     174 over the wand
  Devouring Plague r5 (24 s, Contagion)    1056 dmg    202 mana   5.21 dmg/mana     704 dmg per cast-second     644 over the wand
  SW:Death r3                               650 dmg    125 mana   5.20 dmg/mana     433 dmg per cast-second     373 over the wand
  Holy Fire r6                              366 dmg    200 mana   1.83 dmg/mana     105 dmg per cast-second      45 over the wand
  Wand (Glowstar Rod, Wand Spec)           60.0 dps, free
  PW:Shield r8                            699.5 absorbed for 355 mana (not a Shadow spell: full price); r9 from 54: 801 for 425
Regeneration: 33.1 mana/s outside the five-second rule; with Spirit Tap 60.0/s outside and 30.0/s while casting; a full 15 s Tap outside the rule = 900 mana
Mob at level 53: 3317 health (game table, B-sim; the creature's own multiplier assumed 1), hits him for 39 dps after armor and Shadowform (table dps 62.8); kill XP 310

### 1. Rotations, level 53 vs level 53 mob, his pace (30 s between kills), no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   64.5   702   3.5%   55.8    57.8   18161
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   54.6   785   0.8%   66.0    66.5   21480
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   48.0   868   0.0%   74.9    74.9   24394
a9  Shield, MB, SWP, Flay/MB to the end                 14.2   44.2  1003   0.0%   81.5    81.5   26532
a9v Shield, MB, SWP, VE, Flay/MB to the end             14.7   44.7  1080   0.0%   80.6    80.6   26224
n0  no Shield: MB, SWP, VE, wand                        32.3   69.1   368   9.8%   52.1    57.8   16964
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   57.0   450   5.4%   63.2    66.8   20563
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   52.0   532   2.8%   69.2    71.2   22529
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.6   44.6   747   0.0%   80.8    80.8   26291
b1  heavy wand: SWP, VE, wand                           41.5   81.5   212  12.4%   44.1    50.4   14370
b2  heavy wand: Shield, SWP, wand                       41.5   77.2   548   7.4%   46.7    50.4   15185
b3  heavy wand: Shield, MB, wand                        48.2   85.5   510   8.5%   42.1    46.0   13698
c1  Shield, MB, SWP, DP, Flay/MB to end                 13.3   43.3  1183   0.0%   83.1    83.1   27049
c2  no Shield: MB, SWP, DP, Flay/MB to end              13.0   43.0   880   0.0%   83.8    83.8   27269
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.5   44.5   894   0.0%   80.9    80.9   26325
c3  no Shield: MB, SWP, DP, wand                        20.3   50.3   550   0.0%   71.6    71.6   23293
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.7   49.2  1208  11.1%   73.2    82.4   23825  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 16.5   46.5  1138   0.0%   77.4    77.4   25201
d2  Holy Fire, SWP, VE, wand                            38.9   77.0   412  10.6%   46.7    52.3   15214

### 1. Rotations, level 53 vs level 53 mob, dense camp (12 s between kills), no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   46.5   702   4.8%   77.4    81.3   25190
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   36.6   785   1.2%   98.4    99.6   32042
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   30.0   868   0.0%  119.9   119.9   39012
a9  Shield, MB, SWP, Flay/MB to the end                 16.7   28.9   943   0.6%  124.7   125.5   40597
a9v Shield, MB, SWP, VE, Flay/MB to the end             19.0   31.0   966   0.0%  116.2   116.2   37812
n0  no Shield: MB, SWP, VE, wand                        32.3   51.1   368  13.3%   70.5    81.3   22940
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   39.0   450   7.9%   92.4   100.2   30061
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   33.9   532   4.1%  106.0   110.6   34516
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.6   26.6   747   0.0%  135.5   135.5   44102
b1  heavy wand: SWP, VE, wand                           42.5   64.5   214  16.6%   55.8    66.9   18160  deaths 2
b2  heavy wand: Shield, SWP, wand                       41.5   59.2   548   9.6%   60.8    67.3   19805
b3  heavy wand: Shield, MB, wand                        48.2   67.5   510  10.8%   53.3    59.8   17353
c1  Shield, MB, SWP, DP, Flay/MB to end                 17.8   29.8  1021   0.0%  120.8   120.8   39317
c2  no Shield: MB, SWP, DP, Flay/MB to end              13.5   25.5   835   0.0%  141.2   141.2   45963
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.7   26.7   837   0.0%  134.7   134.7   43845
c3  no Shield: MB, SWP, DP, wand                        20.3   32.3   550   0.0%  111.4   111.4   36270
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.7   31.2  1208  17.5%  115.4   140.0   37577  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 19.3   31.4  1076   0.3%  114.6   115.0   37316
d2  Holy Fire, SWP, VE, wand                            38.9   59.1   412  13.9%   60.9    70.8   19835

### 2. Dense camp, humanoid or undead corpses (Cannibalize on cooldown)
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   46.7   702   0.0%   77.1    77.1   25086
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   36.6   785   0.0%   98.4    98.4   32036
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   30.0   868   0.0%  119.9   119.9   39012
a9  Shield, MB, SWP, Flay/MB to the end                 14.2   28.1  1003   0.0%  128.1   128.1   41696
a9v Shield, MB, SWP, VE, Flay/MB to the end             14.7   28.7  1080   0.0%  125.5   125.5   40852
n0  no Shield: MB, SWP, VE, wand                        32.3   51.3   368   7.9%   70.2    76.3   22854
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   39.0   450   2.7%   92.2    94.8   30018
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   34.1   532   0.0%  105.7   105.7   34402
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.6   26.6   747   0.0%  135.5   135.5   44102
b1  heavy wand: SWP, VE, wand                           41.5   63.8   212  10.5%   56.4    63.0   18353
b2  heavy wand: Shield, SWP, wand                       41.5   59.3   548   5.1%   60.7    64.0   19757
b3  heavy wand: Shield, MB, wand                        48.2   67.9   510   5.4%   53.1    56.1   17269
c1  Shield, MB, SWP, DP, Flay/MB to end                 14.1   28.1  1152   0.0%  128.1   128.1   41712
c2  no Shield: MB, SWP, DP, Flay/MB to end              13.0   26.1   880   0.0%  137.9   137.9   44902
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.3   27.4   884   0.0%  131.4   131.4   42760
c3  no Shield: MB, SWP, DP, wand                        20.3   32.3   550   0.0%  111.4   111.4   36270
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.7   31.2  1208  11.1%  115.4   129.9   37577  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 16.5   30.5  1138   0.0%  118.0   118.0   38422
d2  Holy Fire, SWP, VE, wand                            38.9   59.4   412   9.0%   60.7    66.6   19743

### 2b. Dense camp, mobs hit 60% harder, no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   51.2   702  13.5%   70.3    81.3   22887
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   39.0   785   7.4%   92.2    99.6   30025
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   30.5   868   1.4%  118.2   119.9   38468
a9  Shield, MB, SWP, Flay/MB to the end                 16.3   29.0   958   2.4%  124.1   127.1   40384
a9v Shield, MB, SWP, VE, Flay/MB to the end             19.0   31.0   966   0.0%  116.2   116.2   37812
n0  no Shield: MB, SWP, VE, wand                        40.1   63.7   387  27.1%   56.6    77.5   18409  deaths 10
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   42.4   450  15.2%   85.0   100.2   27662
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   36.8   532  11.5%   97.9   110.6   31854
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.6   26.6   747   0.0%  135.5   135.5   44102
b1  heavy wand: SWP, VE, wand                           41.5   70.6   212  24.3%   51.0    67.3   16591
b2  heavy wand: Shield, SWP, wand                       53.7   77.4   584  26.5%   46.5    63.3   15133  deaths 14
b3  heavy wand: Shield, MB, wand                        76.9  103.5   600  32.5%   34.8    51.5   11322  deaths 26
c1  Shield, MB, SWP, DP, Flay/MB to end                 17.8   29.8  1021   0.0%  120.8   120.8   39317
c2  no Shield: MB, SWP, DP, Flay/MB to end              13.5   25.5   835   0.0%  141.2   141.2   45963
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.7   26.7   837   0.0%  134.7   134.7   43845
c3  no Shield: MB, SWP, DP, wand                        20.3   33.5   550   3.5%  107.5   111.4   35004
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.7   31.2  1208  17.5%  115.4   140.0   37577  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 18.4   31.0  1097   2.2%  116.0   118.6   37760
d2  Holy Fire, SWP, VE, wand                            63.5   89.3   478  34.7%   40.3    61.7   13127  deaths 24

### 2c. Dense camp, mobs hit 60% harder, Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   51.4   702   8.1%   70.1    76.3   22803
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   39.0   785   2.5%   92.2    94.5   30011
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   30.5   868   0.0%  118.1   118.1   38452
a9  Shield, MB, SWP, Flay/MB to the end                 14.2   28.1  1003   0.0%  128.1   128.1   41696
a9v Shield, MB, SWP, VE, Flay/MB to the end             14.7   28.7  1080   0.0%  125.5   125.5   40852
n0  no Shield: MB, SWP, VE, wand                        39.9   63.6   384  22.0%   56.6    72.6   18436  deaths 9
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   42.5   450   9.4%   84.7    93.6   27584
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   36.8   532   5.8%   97.8   103.8   31821
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.6   26.6   747   0.0%  135.5   135.5   44102
b1  heavy wand: SWP, VE, wand                           86.5  115.8   274  36.7%   31.1    49.1   10115  deaths 40
b2  heavy wand: Shield, SWP, wand                       50.9   75.2   580  19.3%   47.8    59.3   15574  deaths 10
b3  heavy wand: Shield, MB, wand                        62.9   90.1   555  21.4%   40.0    50.9   13011  deaths 14
c1  Shield, MB, SWP, DP, Flay/MB to end                 14.1   28.1  1152   0.0%  128.1   128.1   41712
c2  no Shield: MB, SWP, DP, Flay/MB to end              13.0   26.1   880   0.0%  137.9   137.9   44902
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 14.3   27.4   884   0.0%  131.4   131.4   42760
c3  no Shield: MB, SWP, DP, wand                        20.3   33.5   550   0.0%  107.5   107.5   34984
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.7   31.2  1208  11.1%  115.4   129.9   37577  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 16.5   30.5  1138   0.0%  118.0   118.0   38422
d2  Holy Fire, SWP, VE, wand                            57.3   83.4   462  27.1%   43.2    59.2   14054  deaths 19

### 2d. Dense camp, Spirit regeneration half of the guide formula, no Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   46.5   702   4.8%   77.4    81.3   25190
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   37.2   785   2.8%   96.8    99.6   31524
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   32.7   868   8.2%  110.0   119.9   35801
a9  Shield, MB, SWP, Flay/MB to the end                 25.2   38.4   810   3.2%   93.7    96.8   30514
a9v Shield, MB, SWP, VE, Flay/MB to the end             30.5   42.6   761   0.2%   84.6    84.8   27528
n0  no Shield: MB, SWP, VE, wand                        32.3   51.1   368  13.3%   70.5    81.3   22940
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   39.0   450   7.9%   92.4   100.2   30061
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   33.9   532   4.1%  106.0   110.6   34516
n9  no Shield: MB, SWP, VE, Flay/MB to end              18.5   31.5   635   3.3%  114.3   118.1   37204
b1  heavy wand: SWP, VE, wand                           42.5   64.5   214  16.6%   55.8    66.9   18160  deaths 2
b2  heavy wand: Shield, SWP, wand                       41.5   59.2   548   9.6%   60.8    67.3   19805
b3  heavy wand: Shield, MB, wand                        48.2   67.5   510  10.8%   53.3    59.8   17353
c1  Shield, MB, SWP, DP, Flay/MB to end                 17.5   33.8  1039  12.8%  106.4   122.0   34626
c2  no Shield: MB, SWP, DP, Flay/MB to end              18.4   30.4   597   0.0%  118.4   118.4   38548
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 20.0   32.0   600   0.0%  112.6   112.6   36642
c3  no Shield: MB, SWP, DP, wand                        20.3   32.3   550   0.0%  111.4   111.4   36270
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              14.0   32.1  1191  18.9%  112.1   138.3   36501  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 25.5   39.9   977   6.0%   90.2    96.0   29359
d2  Holy Fire, SWP, VE, wand                            38.9   59.1   412  13.9%   60.9    70.8   19835

### 2e. Dense camp, Spirit regeneration half of the guide formula, Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
a0  Shield, MB, SWP, wand                               32.3   46.7   702   0.0%   77.1    77.1   25086
a1  Shield, MB, SWP, 1 Flay, wand                       24.1   37.1   785   0.0%   96.9    96.9   31551
a2  Shield, MB, SWP, 2 Flay, wand                       18.0   32.2   868   0.0%  111.7   111.7   36364
a9  Shield, MB, SWP, Flay/MB to the end                 19.7   34.0   904   0.0%  105.9   105.9   34472
a9v Shield, MB, SWP, VE, Flay/MB to the end             21.9   36.3   934   0.0%   99.1    99.1   32254
n0  no Shield: MB, SWP, VE, wand                        32.3   51.3   368   7.9%   70.2    76.3   22854
n1  no Shield: MB, SWP, VE, 1 Flay, wand                23.9   39.0   450   2.7%   92.2    94.8   30018
n2  no Shield: MB, SWP, VE, 2 Flay, wand                20.6   34.1   532   0.0%  105.7   105.7   34402
n9  no Shield: MB, SWP, VE, Flay/MB to end              14.7   28.7   741   0.0%  125.4   125.4   40824
b1  heavy wand: SWP, VE, wand                           41.5   63.8   212  10.5%   56.4    63.0   18353
b2  heavy wand: Shield, SWP, wand                       41.5   59.3   548   5.1%   60.7    64.0   19757
b3  heavy wand: Shield, MB, wand                        48.2   67.9   510   5.4%   53.1    56.1   17269
c1  Shield, MB, SWP, DP, Flay/MB to end                 18.5   33.7  1011   3.0%  106.8   110.1   34757
c2  no Shield: MB, SWP, DP, Flay/MB to end              14.8   28.8   783   0.0%  124.8   124.8   40627
c2v no Shield: MB, SWP, DP, VE, Flay/MB                 16.2   30.2   790   0.0%  119.0   119.0   38740
c3  no Shield: MB, SWP, DP, wand                        20.3   32.3   550   0.0%  111.4   111.4   36270
f1  Shield, MB, SW:Death, SWP, DP, Flay/MB              13.9   31.7  1203  11.8%  113.5   128.6   36939  backlashes 180
d1  Holy Fire, Shield, MB, SWP, Flay/MB                 23.3   37.8  1020   0.0%   95.3    95.3   31017
d2  Holy Fire, SWP, VE, wand                            38.9   59.4   412   9.0%   60.7    66.6   19743

### 3. Multi-mob pulls, his pace (30 s per mob between pulls)
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB   12.4   42.4   863   0.0%   85.0    85.0   27651
e2  2 mobs: no Shield, same                             13.4   44.1   758   1.8%   81.5    83.0   26542
e3  2 mobs: Shield, SWP both, DP 1st, wand only         29.6   62.7   476   6.3%   57.4    61.3   18689  deaths 3
e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB        12.4   42.4   768   0.0%   84.9    84.9   27635
e5  3 mobs: Shield, SWP all, DP 1st, wand only          48.0   89.7   513  25.0%   40.1    53.5   13060  deaths 73

### 3b. Multi-mob pulls, dense camp
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB   13.6   25.6   823   0.0%  140.6   140.6   45762
e2  2 mobs: no Shield, same                             13.4   26.2   758   3.1%  137.6   142.0   44801
e3  2 mobs: Shield, SWP both, DP 1st, wand only         29.6   44.5   476   8.9%   80.8    88.7   26315  deaths 3
e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB        12.6   24.6   758   0.0%  146.4   146.4   47649
e5  3 mobs: Shield, SWP all, DP 1st, wand only          48.0   65.3   513  34.4%   55.1    84.0   17940  deaths 73

### 3c. Multi-mob pulls, dense camp, mobs hit 60% harder, Cannibalize
rotation                                               fight  cycle  mana  rest%  kills/h  no-rest   XP/h
e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB   13.3   27.0   898   0.0%  133.6   133.6   43479
e2  2 mobs: no Shield, same                             13.4   29.0   758   7.8%  124.1   134.5   40390
e3  2 mobs: Shield, SWP both, DP 1st, wand only         63.5   81.9   598  39.9%   44.0    73.1   14309  deaths 77
e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB        12.8   28.2   787   6.2%  127.7   136.2   41574
e5  3 mobs: Shield, SWP all, DP 1st, wand only         103.8  133.3   833  54.2%   27.0    58.9    8793  deaths 145

### 4. Best rotation by mob level (he is 53), with SW:Death as the killing blow
 mob  XP/kill  his pace: best                                 XP/h  kills/h  dense camp: best                               XP/h  kills/h
  50      248  c2  no Shield: MB, SWP, DP, Flay/MB to end    21843     88.1  c2  no Shield: MB, SWP, DP, Flay/MB to end    39589    159.8
  51      273  c2  no Shield: MB, SWP, DP, Flay/MB to end    23857     87.4  c2  no Shield: MB, SWP, DP, Flay/MB to end    42633    156.2
  52      299  c2  no Shield: MB, SWP, DP, Flay/MB to end    25937     86.8  c2  no Shield: MB, SWP, DP, Flay/MB to end    45815    153.3
  53      326  c2  no Shield: MB, SWP, DP, Flay/MB to end    28055     86.2  c2  no Shield: MB, SWP, DP, Flay/MB to end    47977    147.4
  54      347  c2  no Shield: MB, SWP, DP, Flay/MB to end    29785     85.8  c2  no Shield: MB, SWP, DP, Flay/MB to end    49548    142.7
  55      370  c2  no Shield: MB, SWP, DP, Flay/MB to end    31184     84.4  c2  no Shield: MB, SWP, DP, Flay/MB to end    50969    137.9

### 5. By his level (mob at his level; ranks as trained: Shield r9 at 54, SW:Death r4 at 56, Mind Blast r9
    and SW:Pain r8 at 58), same gear, SW:Death finisher on
  53:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28055 XP/h  86.2 kills/h  c2  no Shield: MB, SWP, DP, Flay/MB to end    47977 XP/h 147.4 kills/h
  54:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28375 XP/h  85.8 kills/h  c2  no Shield: MB, SWP, DP, Flay/MB to end    47207 XP/h 142.7 kills/h
  55:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28478 XP/h  84.8 kills/h  c2  no Shield: MB, SWP, DP, Flay/MB to end    46717 XP/h 139.0 kills/h
  56:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28630 XP/h  83.9 kills/h (SW:Death r3 28483)  c2  no Shield: MB, SWP, DP, Flay/MB to end    45806 XP/h 134.2 kills/h (SW:Death r3 46333)
  57:  c2  no Shield: MB, SWP, DP, Flay/MB to end    28664 XP/h  82.7 kills/h (SW:Death r3 28565)  c2  no Shield: MB, SWP, DP, Flay/MB to end    45246 XP/h 130.6 kills/h (SW:Death r3 45765)
  58:  c2  no Shield: MB, SWP, DP, Flay/MB to end    29351 XP/h  83.4 kills/h (old ranks 28775) (SW:Death r3 29274)  c2  no Shield: MB, SWP, DP, Flay/MB to end    45670 XP/h 129.8 kills/h (old ranks 44206) (SW:Death r3 46047)
  59:  c2  no Shield: MB, SWP, DP, Flay/MB to end    29532 XP/h  82.7 kills/h (old ranks 28995) (SW:Death r3 29431)  c2  no Shield: MB, SWP, DP, Flay/MB to end    45381 XP/h 127.1 kills/h (old ranks 43954) (SW:Death r3 45536)

### 6. What each thing is worth (level 53, mob 53; the base rotation is held fixed)

  his pace (30 s between kills). Base: c2  no Shield: MB, SWP, DP, Flay/MB to end: 27269 XP/h, 83.8 kills/h, cycle 43.0 s, rest 0.0%
    +16 spell damage (Lesser Wizard Oil)                            +126 XP/h ( +0.5%)  rest 0%
    +24 spell damage, +0% crit (Wizard Oil)                         +195 XP/h ( +0.7%)  rest 0%
    +15 spell damage (Lesser Arcane Elixir)                         +110 XP/h ( +0.4%)  rest 0%
    +20 spell damage (Arcane Elixir)                                +153 XP/h ( +0.6%)  rest 0%
    +35 spell damage (Greater Arcane Elixir)                        +286 XP/h ( +1.1%)  rest 0%
    +40 Shadow damage (Elixir of Shadow Power)                      +322 XP/h ( +1.2%)  rest 0%
    +22 spell damage (Spotted Yellowtail)                           +167 XP/h ( +0.6%)  rest 0%
    +28 spell damage (Lobster Stew)                                 +241 XP/h ( +0.9%)  rest 0%
    +12 Shadow net (Umbral Crystal for his scepter)                  +89 XP/h ( +0.3%)  rest 0%
    +13 damage (Earthenweave Leggings)                               +94 XP/h ( +0.3%)  rest 0%
    +26 Shadow (Felcloth Pants)                                     +215 XP/h ( +0.8%)  rest 0%
    +30 damage, +1% crit, -10 Spirit (Grove Subjugator's Blade)     +308 XP/h ( +1.1%)  rest 0%
    kit: oil 16 + Lesser Arcane 15 + Shadow Power 40 + food 22      +625 XP/h ( +2.3%)  rest 0%
    +100 spell damage (for the slope)                               +655 XP/h ( +2.4%)  rest 0%
    Wand 56.8 dps (Torch of Austen)                                   +6 XP/h ( +0.0%)  rest 0%
    Wand 58.4 dps (Satyr's Touch)                                     +7 XP/h ( +0.0%)  rest 0%
    Wand 59.6 dps (Brilliant Wand, level 55)                          +7 XP/h ( +0.0%)  rest 0%
    +25 Spirit                                                        +0 XP/h ( +0.0%)  rest 0%
    +25 Intellect (Elixir of Greater Intellect)                      +18 XP/h ( +0.1%)  rest 0%
    +1% spell crit                                                   +65 XP/h ( +0.2%)  rest 0%
    +450 armor (Elixir of Greater Defense)                            +0 XP/h ( +0.0%)  rest 0%
    Meditation 3/3                                                    +0 XP/h ( +0.0%)  rest 0%
    Twin Disciplines 5/5 (+5% SW:Pain, Flay, Plague, SW:Death)      +233 XP/h ( +0.9%)  rest 0%
    Improved Mind Flay at the first pass's value (x1.25 a channel)    -250 XP/h ( -0.9%)  rest 0%
    No Well Fed (lose the 5% kill XP)                              -1299 XP/h ( -4.8%)  rest 0%
    Rested (kill XP doubled)                                      +27269 XP/h (+100.0%)  rest 0%
    2 s less walking or looting per kill                           +1331 XP/h ( +4.9%)  rest 0%
    Mobs with 10% less health                                       +622 XP/h ( +2.3%)  rest 0%
    Mobs one level higher (54)                                     +1493 XP/h ( +5.5%)  rest 0%
    Mobs one level lower (52)                                      -1943 XP/h ( -7.1%)  rest 0%
    SW:Death r3 as the killing blow                                 +786 XP/h ( +2.9%)  backlashes 0
    SW:Death in the opener as well (f1; 990 health each pull)      -3444 XP/h (-12.6%)  rest 11%  deaths 0

  dense camp (12 s between kills). Base: c2  no Shield: MB, SWP, DP, Flay/MB to end: 45963 XP/h, 141.2 kills/h, cycle 25.5 s, rest 0.0%
    +16 spell damage (Lesser Wizard Oil)                            +548 XP/h ( +1.2%)  rest 0%
    +24 spell damage, +0% crit (Wizard Oil)                         +992 XP/h ( +2.2%)  rest 0%
    +15 spell damage (Lesser Arcane Elixir)                         +347 XP/h ( +0.8%)  rest 0%
    +20 spell damage (Arcane Elixir)                                +814 XP/h ( +1.8%)  rest 0%
    +35 spell damage (Greater Arcane Elixir)                       +1270 XP/h ( +2.8%)  rest 0%
    +40 Shadow damage (Elixir of Shadow Power)                     +1274 XP/h ( +2.8%)  rest 0%
    +22 spell damage (Spotted Yellowtail)                           +745 XP/h ( +1.6%)  rest 0%
    +28 spell damage (Lobster Stew)                                +1079 XP/h ( +2.3%)  rest 0%
    +12 Shadow net (Umbral Crystal for his scepter)                 +348 XP/h ( +0.8%)  rest 0%
    +13 damage (Earthenweave Leggings)                              +362 XP/h ( +0.8%)  rest 0%
    +26 Shadow (Felcloth Pants)                                    +1049 XP/h ( +2.3%)  rest 0%
    +30 damage, +1% crit, -10 Spirit (Grove Subjugator's Blade)     +874 XP/h ( +1.9%)  rest 0%
    kit: oil 16 + Lesser Arcane 15 + Shadow Power 40 + food 22     +2581 XP/h ( +5.6%)  rest 0%
    +100 spell damage (for the slope)                              +2702 XP/h ( +5.9%)  rest 0%
    Wand 56.8 dps (Torch of Austen)                                 +124 XP/h ( +0.3%)  rest 0%
    Wand 58.4 dps (Satyr's Touch)                                   +110 XP/h ( +0.2%)  rest 0%
    Wand 59.6 dps (Brilliant Wand, level 55)                        +212 XP/h ( +0.5%)  rest 0%
    +25 Spirit                                                      +962 XP/h ( +2.1%)  rest 0%
    +25 Intellect (Elixir of Greater Intellect)                     +156 XP/h ( +0.3%)  rest 0%
    +1% spell crit                                                  +353 XP/h ( +0.8%)  rest 0%
    +450 armor (Elixir of Greater Defense)                            +0 XP/h ( +0.0%)  rest 0%
    Meditation 3/3                                                  +962 XP/h ( +2.1%)  rest 0%
    Twin Disciplines 5/5 (+5% SW:Pain, Flay, Plague, SW:Death)     +1130 XP/h ( +2.5%)  rest 0%
    Improved Mind Flay at the first pass's value (x1.25 a channel)    -738 XP/h ( -1.6%)  rest 0%
    No Well Fed (lose the 5% kill XP)                              -2189 XP/h ( -4.8%)  rest 0%
    Rested (kill XP doubled)                                      +45963 XP/h (+100.0%)  rest 0%
    2 s less walking or looting per kill                           +4050 XP/h ( +8.8%)  rest 1%
    Mobs with 10% less health                                      +2536 XP/h ( +5.5%)  rest 0%
    Mobs one level higher (54)                                     +2133 XP/h ( +4.6%)  rest 0%
    Mobs one level lower (52)                                      -2538 XP/h ( -5.5%)  rest 0%
    SW:Death r3 as the killing blow                                +2014 XP/h ( +4.4%)  backlashes 0
    SW:Death in the opener as well (f1; 990 health each pull)      -8386 XP/h (-18.2%)  rest 18%  deaths 0

### 7. Does the answer hold if an assumed input is wrong? (best rotation and XP/h; SW:Death finisher off)
  base                                                       c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45963 rest  0% |
  spell power 200 (neck, rings, cloak are damage-and-healing) c2  no Shield: MB, SWP, DP, Flay/MB to e  27591 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  47237 rest  0% |
  spell power 130                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  26998 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45212 rest  0% |
  Spirit 180                                                 c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  44211 rest  0% |
  Spirit 260                                                 c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  46925 rest  0% |
  Spirit regeneration half the formula                       c2  no Shield: MB, SWP, DP, Flay/MB to e  26277 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  38548 rest  0% |
  mob health +20%                                            c1  Shield, MB, SWP, DP, Flay/MB to end   25883 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  41667 rest  0% |
  mob health -20%                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  28359 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  50643 rest  0% |
  mobs hit 60% harder                                        c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45963 rest  0% |
  no pushback penalty                                        c2  no Shield: MB, SWP, DP, Flay/MB to e  28019 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  48368 rest  0% |
  pushback of the first pass (Flay 0.67, Blast +1.0 s)       c2  no Shield: MB, SWP, DP, Flay/MB to e  27108 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45928 rest  0% |
  every unshielded Flay loses its third tick (0.56)          c2  no Shield: MB, SWP, DP, Flay/MB to e  27106 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45637 rest  0% |
  Darkness and Shadow Weaving absent                         c2  no Shield: MB, SWP, DP, Flay/MB to e  26190 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  42756 rest  0% |
  mana pool 3,500                                            c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45884 rest  0% |
  mana pool 4,400 (the first pass)                           c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45954 rest  0% |
  mob health and damage of the first pass (-7%, -7%)         c2  no Shield: MB, SWP, DP, Flay/MB to e  27743 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  48118 rest  0% |
  Improved Mind Flay x1.25 a channel (the first pass)        c2  no Shield: MB, SWP, DP, Flay/MB to e  27019 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  45225 rest  0% |
  Twin Disciplines 5/5                                       c2  no Shield: MB, SWP, DP, Flay/MB to e  27502 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  47093 rest  0% |
  Meditation 3/3                                             c2  no Shield: MB, SWP, DP, Flay/MB to e  27269 rest  0% | c2  no Shield: MB, SWP, DP, Flay/MB to e  46925 rest  0% |

### 8. Check against his own log
  Level 52, 12 s between kills: a1 34.3 s per kill, a0 43.4 s per kill
  Level 52, 20 s between kills: a1 42.3 s per kill, a0 51.4 s per kill
  Level 52, 30 s between kills: a1 52.3 s per kill, a0 61.4 s per kill
  Level 52, 40 s between kills: a1 62.3 s per kill, a0 71.4 s per kill
  His loot log at 52 (Azshara, Hinterlands, Searing Gorge): median 53.5 s, mean 71 s between loots (102 gaps
  under 4 minutes). 30 s between kills reproduces the median with a one-Flay rotation.
```

## Sources

- wowsims/forever at 81ff9b7: `sim/priest/*.go`, `sim/priest/spell_data_auto_gen.go`,
  `sim/core/spelldata/spells_auto_gen.go`, `sim/core/spelldata/{effect,ladder,spell,attributes}.go`,
  `sim/core/{mana,base_stats,base_stats_auto_gen,target,target_ai,aura_helpers,spell_resistances,expected_stat_mods_auto_gen}.go`,
  `sim/encounters/{onyxia_ai,umbrinoth_ai}.go`, `docs/evidence/EV-0091, 0240, 0242, 0243, 0246, 0253, 0255, 0287,
  0294, 0303, 0317`, `docs/rulings/R-0015, R-0032, R-0036`.
- First-run outputs kept at `/tmp/mm/13/first/` (scratch); the originals are pasted at the end of notes 03 and 04.
